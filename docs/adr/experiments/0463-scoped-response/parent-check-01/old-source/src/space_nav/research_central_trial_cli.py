"""One admitted E24 command proposal, independent checks and nominal trial.

The native factory is byte-pinned and loaded only by the physical phase. Tests
inject that data/evaluator boundary through the identical cold entry.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import importlib.util
from pathlib import Path
import signal
import sys
import time
from typing import Any
import zipfile

from . import research_central_response_cli as response
from . import research_sensitivity as sensitivity
from . import research_sensitivity_archive as archive
from . import research_sensitivity_cli as cli
from .research_sensitivity_lineage import _closed

MODULE = 'space_nav.research_central_trial_cli'
_GENERATION_METHOD = 'central-slsqp-interior-two-block-v1'
_PHASES = ('construct', 'proposal-audit', 'native', 'result-audit')
_CAPS = {'construct': 60., 'proposal-audit': 60., 'native': 180., 'result-audit': 60., 'total': 420.}
_FILES = dict(zip(_PHASES, ('proposal.json', 'proposal-audit.json', 'result.json', 'result-audit.json')))
_ERRORS = (ValueError, TypeError, KeyError, ArithmeticError, OSError, ImportError, RuntimeError, zipfile.BadZipFile)
_same = response._same
_deadline = response._deadline
_require = response._require


def _sources(request: dict[str, Any]) -> None:
    _same(request['source_sha256'], archive._sources(), 'current source inventory')
    factory = request['native_factory']
    _same(cli._digest(Path(factory['path'])), factory['sha256'], 'native factory pin')


def _request(path: Path, *, verify_sources: bool = True) -> dict[str, Any]:
    value = cli._read(path)
    fields = {'schema', 'capsules', 'native_factory', 'source_sha256', 'output', 'start_s', 'deadline_s'}
    _require(set(value) in (fields, fields | {'generation_method'})
             and value['schema'] == 'ariadna-e24-request-v1', 'central trial request schema')
    if 'generation_method' in value:
        _require(value['generation_method'] == _GENERATION_METHOD, 'unknown generation method')
    _require(set(value['capsules']) == set(response._SCHEMAS) | {'central'}, 'four capsule roles required')
    for role, record in [*value['capsules'].items(), ('native factory', value['native_factory'])]:
        _require(isinstance(record, dict) and set(record) == {'path', 'sha256'}
                 and isinstance(record['path'], str) and Path(record['path']).is_absolute()
                 and str(Path(record['path']).resolve()) == record['path']
                 and isinstance(record['sha256'], str) and len(record['sha256']) == 64
                 and all(c in '0123456789abcdef' for c in record['sha256']), role+' identity')
    _require(isinstance(value['output'], str) and Path(value['output']).is_absolute()
             and str(Path(value['output']).resolve()) == value['output'], 'canonical output required')
    start, deadline = (sensitivity.number(value[k], k) for k in ('start_s', 'deadline_s'))
    _require(0 <= start <= time.monotonic() < deadline and deadline-start <= 420, 'original E24 clock')
    if verify_sources:
        _sources(value)
    return value


def _central_proof(root: zipfile.Path, request: dict[str, Any], bundle: dict[str, Any]) -> dict[str, Any]:
    """Authenticate the consumed E23 receipts; never rerun its prediction/audit."""
    _require(not (root/'episode/episode-veto.json').exists()
             and all(not (root/f'episode/{phase}-veto.json').exists() for phase in ('produce', 'audit')),
             'E23 vetoed evidence cannot be promoted')
    old = cli._read(root/'request.json')
    _same(old['capsules'], {k: request['capsules'][k] for k in response._SCHEMAS}, 'E23 input capsules')
    request_pin = cli._digest(root/'request.json')
    report, checked = cli._read(root/'episode/report.json'), cli._read(root/'episode/audit.json')
    _require(report['schema'] == 'ariadna-e23-response-report-v1'
             and report['model_choice'] == {'profile': 'nominal', 'factor': '1', 'columns': 6}
             and report['primary']['id'] == 'e21-mixed'
             and report['primary']['central_progress_screen'] is True
             and report['model_adopted'] is False and report['scientific_acceptance'] is False
             and len(report['rows']) == 13
             and checked['schema'] == 'ariadna-e23-response-audit-v1'
             and checked['status'] == 'passed-retrospective-evidence-only'
             and checked['rows_checked'] == 13 and checked['columns_checked'] == 6,
             'verified fixed central result required')
    _same(report['context'], bundle['context'], 'E23 context')
    _same(report['provenance'], bundle['provenance'], 'E23 source capsule/member joins')
    end = cli._read(root/'episode/episode-completion.json')
    claim = cli._read(root/'episode/episode-claim.json')
    _require(end['schema'] == 'ariadna-e23-episode-v1' and end['passed'] is True
             and end['first_error'] is None and end['request_sha256'] == request_pin
             and end['start_s'] <= end['finished_s'] < end['deadline_s'] == old['deadline_s']
             and end['deadline_s']-end['start_s'] <= 150
             and end['new_native_calls'] == end['new_spice_queries'] == end['optimizer_calls'] == 0,
             'successful E23 episode required')
    _same(end['source_sha256'], old['source_sha256'], 'E23 final source joins')
    _same(claim['request_sha256'], request_pin, 'E23 episode claim')
    _same([claim['start_s'], claim['deadline_s']], [end['start_s'], end['deadline_s']], 'E23 episode clock')
    _same(claim['output'], old['output'], 'E23 canonical location')
    for phase in ('produce', 'audit'):
        receipt = cli._read(root/f'episode/{phase}-completion.json')
        parent = cli._read(root/f'episode/{phase}-parent.json')
        child = cli._read(root/f'episode/{phase}-claim.json')
        filename = 'report.json' if phase == 'produce' else 'audit.json'
        _require(receipt['schema'] == 'ariadna-e23-phase-v1' and receipt['phase'] == phase
                 and receipt['passed'] is True and receipt['first_error'] is None
                 and receipt['request_sha256'] == request_pin
                 and old['start_s'] <= parent['start_s'] <= receipt['start_s'] <= receipt['finished_s']
                 <= parent['finished_s'] < parent['deadline_s'] <= old['deadline_s']
                 and receipt['finished_s'] < receipt['deadline_s'] <= old['deadline_s']
                 and receipt['deadline_s']-receipt['start_s'] <= 60
                 and type(parent['process']['exit_code']) is int and parent['process']['exit_code'] == 0
                 and parent['completion_sha256'] == cli._digest(root/f'episode/{phase}-completion.json')
                 and parent['report_sha256'] == receipt['report_sha256'] == cli._digest(root/f'episode/{filename}'),
                 'successful E23 phase/parent required')
        _same(child, {'schema': 'ariadna-e23-claim-v1', 'phase': phase, 'request_sha256': request_pin,
                      'start_s': receipt['start_s'], 'deadline_s': receipt['deadline_s']}, 'E23 phase claim')
        _same(receipt['source_sha256'], old['source_sha256'], 'E23 archived source joins')
        _same(cli._read(root/f'episode/{phase}.stdout.log'), receipt, 'E23 actual stdout')
    finalized = cli._read(root/'caller-finalized.json')
    caller = cli._read(root/'caller-return.json')
    _same(cli._read(root/'caller.stdout.log'), caller, 'E23 caller stdout')
    _require(finalized['within_external_limit'] is True
             and finalized['start_s'] == old['start_s']
             and finalized['finished_s'] < old['deadline_s']
             and finalized['elapsed_s'] == finalized['finished_s']-finalized['start_s']
             and finalized['caller_return_sha256'] == cli._digest(root/'caller-return.json')
             and end['finished_s'] <= caller['returned_s'] <= finalized['finished_s']
             and caller['request_sha256'] == request_pin and caller['passed'] is True
             and type(caller['exit_code']) is int and caller['exit_code'] == 0
             and caller['source_and_inputs_unchanged'] is True
             and caller['episode_sha256'] == cli._digest(root/'episode/episode-completion.json'),
             'successful E23 caller finalization required')
    return {'capsule_sha256': request['capsules']['central']['sha256'],
            'report_sha256': cli._digest(root/'episode/report.json'),
            'audit_sha256': cli._digest(root/'episode/audit.json'), 'request_sha256': request_pin}


def load_bundle(request_path: Path) -> dict[str, Any]:
    """Join four closed archives without optimizer/native work; units are SI/TDB/J2000."""
    request = _request(request_path)
    shared = dict(request, capsules={k: request['capsules'][k] for k in response._SCHEMAS})
    bundle = response._load_bundle(shared)
    original = request['capsules']['original']
    with _closed(Path(original['path']), original['sha256'], response._SCHEMAS['original']) as stream:
        raw = cli._read(zipfile.Path(stream)/'episode/episode/raw.json')
    record = request['capsules']['central']
    with _closed(Path(record['path']), record['sha256'], 'ariadna-e233-closed-response-evidence-v1') as stream:
        proof = _central_proof(zipfile.Path(stream), request, bundle)
    observed = [row['controls_hex'] for row in raw['rows']]
    observed.extend(row['controls_hex'] for row in raw['inputs']['historical_nominal'])
    result = {'schema': 'ariadna-e24-input-v1', 'response': bundle, 'inputs': raw['inputs'],
              'observed_controls_hex': observed, 'e23_provenance': proof}
    if 'generation_method' in request:
        result['generation_method'] = request['generation_method']
    _sources(request)
    cli._check(request['deadline_s'])
    return deepcopy(result)


def _previous(phase: str, request: dict[str, Any], request_pin: str, output: Path, now: float) -> None:
    for earlier in _PHASES[:_PHASES.index(phase)]:
        value = cli._read(output/f'{earlier}-completion.json')
        began, finished, cap = (sensitivity.number(value[k], k) for k in ('start_s', 'finished_s', 'deadline_s'))
        _require(value['schema'] == 'ariadna-e24-phase-v1' and value['phase'] == earlier
                 and value['passed'] is True and value['first_error'] is None
                 and value['request_sha256'] == request_pin
                 and request['start_s'] <= began <= finished < cap <= request['deadline_s']
                 and cap-began <= _CAPS[earlier] and finished <= now
                 and value['episode_deadline_s'] == request['deadline_s']
                 and value['report_sha256'] == cli._digest(output/_FILES[earlier])
                 and not (output/f'{earlier}-veto.json').exists(), 'successful prior phase required')
        _same(value['source_sha256'], request['source_sha256'], 'prior source pins')
        _same(cli._read(output/f'{earlier}-claim.json'),
              {'schema': 'ariadna-e24-claim-v1', 'phase': earlier, 'request_sha256': request_pin,
               'start_s': began, 'deadline_s': cap}, 'prior claim/completion join')
        if (output/'episode-claim.json').exists():
            parent = cli._read(output/f'{earlier}-parent.json')
            _require(parent['phase'] == earlier and type(parent['process']['exit_code']) is int
                     and parent['process']['exit_code'] == 0
                     and parent['start_s'] <= began <= finished <= parent['finished_s'] < parent['deadline_s']
                     and parent['completion_sha256'] == cli._digest(output/f'{earlier}-completion.json')
                     and parent['report_sha256'] == value['report_sha256'], 'prior parent process required')
    _require(not (output/'episode-veto.json').exists(), 'failed episode veto cannot be promoted')
    if (output/'episode-completion.json').exists():
        _require(cli._read(output/'episode-completion.json')['passed'] is True, 'failed episode cannot be promoted')


def _factory(request: dict[str, Any]) -> Any:
    record = request['native_factory']
    path = Path(record['path'])
    _same(cli._digest(path), record['sha256'], 'factory before import')
    if path == Path(__file__).with_name('research_sensitivity_native.py').resolve():
        from .research_sensitivity_native import prepare_trial
        return prepare_trial
    spec = importlib.util.spec_from_file_location('_e24_admitted_factory', path)
    _require(spec is not None and spec.loader is not None, 'factory import specification')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _same(cli._digest(path), record['sha256'], 'factory after import')
    return module.prepare_trial


def _execute(phase: str, bundle: dict[str, Any], output: Path,
             request: dict[str, Any], deadline: float) -> dict[str, Any]:
    if phase == 'construct':
        from .research_central_trial import construct
        return construct(bundle)
    proposal = cli._read(output/'proposal.json')
    _require(proposal['status'] == 'ready' and proposal['first_error'] is None, 'ready frozen proposal required')
    if phase == 'proposal-audit':
        from .research_central_trial_audit import audit_proposal
        return audit_proposal(bundle, proposal)
    checked = cli._read(output/'proposal-audit.json')
    _require(checked['schema'] == 'ariadna-e24-proposal-audit-v1'
             and checked['status'] == 'passed-proposal-evidence-only' and checked['passed'] is True,
             'independent proposal admission required')
    if phase == 'native':
        from .research_central_trial_native import collect
        def prepare(inputs: dict[str, Any], preparation_deadline_s: float) -> Any:
            return _factory(request)(inputs, preparation_deadline_s)
        return collect(bundle, proposal, factory=prepare, deadline_s=deadline)
    from .research_central_trial_audit import audit_result
    return audit_result(bundle, proposal, cli._read(output/'result.json'))


def run_phase(phase: str, request_path: Path, output: Path) -> dict[str, Any]:
    """Consume an exclusive subordinate phase; failed evidence remains consumed."""
    _require(phase in _PHASES, 'unknown E24 phase')
    start = time.monotonic()
    request = _request(request_path)
    deadline = min(_deadline(start, _CAPS[phase]), request['deadline_s'])
    _same(str(output.resolve()), request['output'], 'canonical output')
    request_pin = cli._digest(request_path)
    if phase == 'construct' and output.exists():
        names = {p.name for p in output.iterdir()} if output.is_dir() else {'invalid'}
        allowed = {'episode-claim.json', 'construct.stdout.log', 'construct.stderr.log'}
        _require(not names or names <= allowed and 'episode-claim.json' in names, 'fresh construction output required')
        if names:
            parent = cli._read(output/'episode-claim.json')
            _require(parent['schema'] == 'ariadna-e24-episode-claim-v1'
                     and parent['request_sha256'] == request_pin and parent['output'] == request['output'], 'parent claim')
    output.mkdir(parents=False, exist_ok=True)
    cli._write(output/f'{phase}-claim.json', {'schema': 'ariadna-e24-claim-v1', 'phase': phase,
               'request_sha256': request_pin, 'start_s': start, 'deadline_s': deadline})
    try:
        _previous(phase, request, request_pin, output, start)
        bundle = load_bundle(request_path)
        result = _execute(phase, bundle, output, request, deadline)
        # Preserve returned refusals/partial native evidence before late vetoes.
        cli._write(output/_FILES[phase], result)
        _sources(request)
        _same(cli._digest(request_path), request_pin, 'phase request pin')
        cli._check(deadline)
        _same(cli._read(output/_FILES[phase]), result, 'phase output readback')
        _sources(request)
        cli._check(deadline)
        completion = {'schema': 'ariadna-e24-phase-v1', 'phase': phase, 'passed': True,
                      'first_error': None, 'request_sha256': request_pin,
                      'report_sha256': cli._digest(output/_FILES[phase]), 'start_s': start,
                      'finished_s': time.monotonic(), 'deadline_s': deadline,
                      'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256']}
    except _ERRORS as exc:
        completion = {'schema': 'ariadna-e24-phase-v1', 'phase': phase, 'passed': False,
                      'first_error': f'{type(exc).__name__}: {exc}', 'request_sha256': request_pin,
                      'report_sha256': None, 'start_s': start, 'finished_s': time.monotonic(),
                      'deadline_s': deadline, 'episode_deadline_s': request['deadline_s'],
                      'source_sha256': request['source_sha256']}
    cli._write(output/f'{phase}-completion.json', completion)
    try:
        _sources(request)
        _same(cli._digest(request_path), request_pin, 'request after receipt')
        cli._check(deadline)
    except _ERRORS as exc:
        cli._write(output/f'{phase}-veto.json', {'first_error': f'{type(exc).__name__}: {exc}',
                                              'finished_s': time.monotonic()})
        raise
    return completion


def run_episode(request_path: Path, output: Path, *, limits: dict[str, float] | None = None) -> dict[str, Any]:
    """Run four cold phases under inclusive watchdogs before reads through readback."""
    from .research_sensitivity_derived import _episode_watchdog
    start = time.monotonic()
    caps = dict(_CAPS)
    for key, raw in (limits or {}).items():
        value = sensitivity.number(raw, 'phase cap')
        _require(key in caps and 0 < value <= caps[key], 'only smaller phase caps permitted')
        caps[key] = value
    state: dict[str, Any] = {'deadline_s': _deadline(start, caps['total']), 'claimed': False}
    try:
        with _episode_watchdog(state['deadline_s']):
            return _run_episode(request_path, output, start, caps, state)
    finally:
        if state['claimed'] and time.monotonic() >= state['deadline_s']:
            marker = output/'episode-veto.json'
            if not marker.exists():
                cli._write(marker, {'first_error': 'parent episode deadline exhausted', 'observed_s': time.monotonic()})


def _run_episode(request_path: Path, output: Path, start: float,
                 caps: dict[str, float], state: dict[str, Any]) -> dict[str, Any]:
    request = _request(request_path, verify_sources=False)
    deadline = min(state['deadline_s'], request['deadline_s'])
    state['deadline_s'] = deadline
    signal.setitimer(signal.ITIMER_REAL, max(1e-9, deadline-time.monotonic()))
    request_pin = cli._digest(request_path)
    _same(str(output.resolve()), request['output'], 'canonical output')
    _require(not output.exists() or output.is_dir() and not any(output.iterdir()), 'fresh exclusive episode required')
    output.mkdir(parents=False, exist_ok=True)
    cli._write(output/'episode-claim.json', {'schema': 'ariadna-e24-episode-claim-v1',
               'request_sha256': request_pin, 'output': request['output'], 'start_s': start, 'deadline_s': deadline})
    state['claimed'] = True
    phases: list[dict[str, Any]] = []
    first_error = None
    try:
        _sources(request)
        cli._check(deadline)
        for phase in _PHASES:
            phase_start = time.monotonic()
            phase_deadline = min(_deadline(phase_start, caps[phase]), deadline)
            observed: dict[str, Any] = {'phase': phase, 'start_s': phase_start, 'deadline_s': phase_deadline, 'process': None}
            phases.append(observed)
            signal.setitimer(signal.ITIMER_REAL, max(1e-9, phase_deadline-time.monotonic()))
            try:
                stdout, stderr = (output/f'{phase}.{stream}.log' for stream in ('stdout', 'stderr'))
                stdout.touch(exist_ok=False)
                stderr.touch(exist_ok=False)
                command = [sys.executable, '-I', '-B', '-m', MODULE, phase, str(request_path.resolve()), str(output.resolve())]
                observation = cli._watch_worker(command, stdout, stderr, phase_deadline, cli._Logs())
                observed['process'] = observation
                cli._check(phase_deadline)
                _require(type(observation['exit_code']) is int and observation['exit_code'] == 0, f'{phase} child failure')
                completion = cli._read(output/f'{phase}-completion.json')
                began, finished, cap = (sensitivity.number(completion[k], k) for k in ('start_s', 'finished_s', 'deadline_s'))
                _require(completion['schema'] == 'ariadna-e24-phase-v1' and completion['phase'] == phase
                         and completion['passed'] is True and completion['first_error'] is None
                         and completion['request_sha256'] == request_pin
                         and phase_start <= began <= finished < cap <= request['deadline_s']
                         and finished < phase_deadline and cap-began <= _CAPS[phase]
                         and completion['episode_deadline_s'] == request['deadline_s']
                         and completion['report_sha256'] == cli._digest(output/_FILES[phase])
                         and not (output/f'{phase}-veto.json').exists(), 'successful on-time child receipt')
                _same(cli._read(output/f'{phase}-claim.json'), {'schema': 'ariadna-e24-claim-v1', 'phase': phase,
                      'request_sha256': request_pin, 'start_s': began, 'deadline_s': cap}, 'phase claim join')
                _same(completion['source_sha256'], request['source_sha256'], 'child source pins')
                _same(cli._read(stdout), completion, 'actual child stdout/receipt')
                _sources(request)
                _same(cli._digest(request_path), request_pin, 'episode request pin')
                observed.update(finished_s=time.monotonic(), completion_sha256=cli._digest(output/f'{phase}-completion.json'),
                                report_sha256=completion['report_sha256'])
                receipt_path = output/f'{phase}-parent.json'
                cli._write(receipt_path, observed)
                _same(cli._read(receipt_path), observed, 'final parent readback')
                cli._check(phase_deadline)
                if phase == 'native':
                    raw = cli._read(output/'result.json')
                    _require(raw['status'] == 'completed' and raw['first_error'] is None,
                             f"native stopped; retained first error: {raw['first_error']}")
                if phase == 'construct':
                    proposal = cli._read(output/'proposal.json')
                    _require(proposal['status'] == 'ready' and proposal['first_error'] is None, 'proposal refused; native not dispatched')
            finally:
                signal.setitimer(signal.ITIMER_REAL, max(0., deadline-time.monotonic()))
                if time.monotonic() >= phase_deadline:
                    marker = output/f'{phase}-veto.json'
                    if not marker.exists():
                        cli._write(marker, {'first_error': 'parent phase deadline exhausted', 'observed_s': time.monotonic()})
        cli._check(deadline)
    except _ERRORS as exc:
        first_error = f'{type(exc).__name__}: {exc}'
    result = {'schema': 'ariadna-e24-episode-v1', 'passed': first_error is None,
              'status': 'passed-trial-evidence-only' if first_error is None else 'failed',
              'first_error': first_error, 'request_sha256': request_pin, 'phases': phases,
              'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
              'source_sha256': request['source_sha256'], 'scientific_acceptance': False, 'model_adopted': False}
    cli._write(output/'episode-completion.json', result)
    try:
        _same(cli._read(output/'episode-completion.json'), result, 'final episode readback')
        _sources(request)
        _same(cli._digest(request_path), request_pin, 'request after final receipt')
        cli._check(deadline)
    except _ERRORS as exc:
        cli._write(output/'episode-veto.json', {'first_error': f'{type(exc).__name__}: {exc}', 'finished_s': time.monotonic()})
        raise
    return result


def main(argv: list[str] | None = None) -> int:
    """Private E24 cold-process entry; help and audit import no native backend."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('run', *_PHASES))
    parser.add_argument('request', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    try:
        result = (run_episode(args.request, args.output) if args.mode == 'run'
                  else run_phase(args.mode, args.request, args.output))
    except _ERRORS as exc:
        print(f'{type(exc).__name__}: {exc}', file=sys.stderr)
        return 2
    print(cli._bytes(result).decode(), end='')
    return 0 if result['passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())

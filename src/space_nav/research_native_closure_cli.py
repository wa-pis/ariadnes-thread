"""Cold E26 native targeting and independent audit under one bounded caller.

Only the solve phase loads a pinned evaluator factory. Admission and the offline
phase use saved JSON evidence; SI states are SSB/J2000, TDB seconds since J2000.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import importlib.metadata
import importlib.util
import os
from pathlib import Path
import signal
import sys
import time
from typing import Any
import zipfile

from . import research_sensitivity as sensitivity
from . import research_sensitivity_archive as archive
from . import research_sensitivity_cli as cli
from .research_sensitivity_lineage import _closed

MODULE = 'space_nav.research_native_closure_cli'
METHOD = 'native-trf-central-full-v1'
_PHASES = ('solve', 'audit')
_CAPS = {'solve': 1320., 'audit': 60., 'total': 1500.}
_FILES = {'solve': 'result.json', 'audit': 'audit.json'}
_ERRORS = (ValueError, TypeError, KeyError, ArithmeticError, OSError, ImportError,
           RuntimeError, zipfile.BadZipFile)


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError('E26 ' + label)


def _same(left: Any, right: Any, label: str) -> None:
    _require(cli._bytes(left) == cli._bytes(right), label + ' differs')


def _scipy_sources() -> dict[str, str]:
    distribution = importlib.metadata.distribution('scipy')
    _require(distribution.version == '1.17.1', 'pinned SciPy version required')
    return {str(path.resolve()): cli._digest(path) for name in ('least_squares.py', 'trf.py', 'common.py')
            for path in [Path(distribution.locate_file('scipy/optimize/_lsq/' + name))]}


def _sources(request: dict[str, Any]) -> None:
    _same(request['source_sha256'], archive._sources(), 'current source inventory')
    _same(request['scipy_source_sha256'], _scipy_sources(), 'installed SciPy source inventory')
    factory = request['native_factory']
    _same(cli._digest(Path(factory['path'])), factory['sha256'], 'native factory pin')


def _request(path: Path, *, verify_sources: bool = True) -> dict[str, Any]:
    value = cli._read(path)
    _require(set(value) == {'schema', 'method', 'capsules', 'native_factory', 'source_sha256',
                           'scipy_source_sha256', 'output', 'start_s', 'deadline_s'}
             and value['schema'] == 'ariadna-e26-request-v1' and value['method'] == METHOD,
             'request schema/method')
    _require(type(value['capsules']) is dict and set(value['capsules']) == {'original', 'seed'},
             'two capsule roles required')
    for role, record in [*value['capsules'].items(), ('native factory', value['native_factory'])]:
        _require(type(record) is dict and set(record) == {'path', 'sha256'}
                 and type(record['path']) is str and Path(record['path']).is_absolute()
                 and str(Path(record['path']).resolve()) == record['path']
                 and type(record['sha256']) is str and len(record['sha256']) == 64
                 and all(c in '0123456789abcdef' for c in record['sha256']), role + ' identity')
    _require(type(value['output']) is str and Path(value['output']).is_absolute()
             and str(Path(value['output']).resolve()) == value['output'], 'canonical output required')
    start, deadline = (sensitivity.number(value[key], key) for key in ('start_s', 'deadline_s'))
    _require(0 <= start <= time.monotonic() < deadline and 0 < deadline-start <= 1500,
             'original campaign clock')
    if verify_sources:
        _sources(value)
    return value


def _seed(root: zipfile.Path, request: dict[str, Any], inputs: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    directory = root/'episode/episode/'
    _require(not (directory/'episode-veto.json').exists()
             and all(not (directory/f'{phase}-veto.json').exists() for phase in (
                 'construct', 'proposal-audit', 'native', 'result-audit')), 'vetoed seed evidence')
    old = cli._read(root/'episode/request.json')
    manifest = cli._read(root/'evidence-manifest.json')
    _require(old['schema'] == 'ariadna-e24-request-v1'
             and old['generation_method'] == 'central-slsqp-interior-two-block-v1', 'seed method identity')
    original_pin = request['capsules']['original']['sha256']
    _same(old['capsules']['original']['sha256'], original_pin, 'seed original capsule')
    _same(manifest['input_capsule_sha256'], {key: record['sha256'] for key, record in old['capsules'].items()},
          'seed manifest input capsules')
    request_pin = cli._digest(root/'episode/request.json')
    proposal, result, checked, proposed = [cli._read(directory/name) for name in (
        'proposal.json', 'result.json', 'result-audit.json', 'proposal-audit.json')]
    _require(proposal['schema'] == 'ariadna-e24-proposal-v1' and proposal['status'] == 'ready'
             and proposal['first_error'] is None
             and proposal['generation_method'] == old['generation_method']
             and result['schema'] == 'ariadna-e24-trial-result-v1' and result['status'] == 'completed'
             and result['first_error'] is None and result['profile'] == 'nominal'
             and result['final_resources_verified'] is True
             and proposed['schema'] == 'ariadna-e24-proposal-audit-v1'
             and proposed['status'] == 'passed-proposal-evidence-only' and proposed['passed'] is True
             and checked['schema'] == 'ariadna-e24-result-audit-v1'
             and checked['status'] == 'passed-prospective-evidence-only' and checked['passed'] is True
             and checked['progress_passed'] is True, 'completed audited E25 seed required')
    _same(result['proposal'], proposal, 'embedded seed proposal')
    _same(result['proposal_sha256'], cli._digest(directory/'proposal.json'), 'seed raw proposal pin')
    _same(checked['proposal_sha256'], cli._digest(directory/'proposal.json'), 'seed audited proposal pin')
    _same(checked['result_sha256'], cli._digest(directory/'result.json'), 'seed audited result pin')
    _same(proposal['context'], inputs['context'], 'seed proposal context')
    _same(result['context'], inputs['context'], 'seed native context')
    _same(result['input_provenance'], inputs['provenance'], 'seed original input provenance')
    _same(result['expected_integrator_settings'], inputs['settings']['nominal'], 'seed nominal settings')
    _same(proposal['model']['x0_hex'], inputs['model']['x0_hex'], 'seed original center')
    _same(proposal['provenance']['response']['original']['sha256'], original_pin, 'seed response original join')
    _same(proposal['provenance']['e23'], result['e23_provenance'], 'seed E23 provenance join')
    native = inputs.get('native', {})
    for key, expected in (
        ('source_sha256', native.get('prior', {}).get('source_sha256', {})),
        ('resource_sha256', native.get('preflight', {}).get('resource_sha256', {})),
        ('conda_record_sha256', native.get('preflight', {}).get('conda_record_sha256', {})),
    ):
        _same(result[key], expected, 'seed original ' + key)
    _require(len(result['rows']) == 3 and len(result['plan']) == 3, 'three seed rows required')
    for key, expected in (('objective_evaluations', 3), ('control_attempts', 3),
                          ('attempted_arcs', 9), ('completed_arcs', 9)):
        _require(type(result[key]) is int and result[key] == expected, 'seed counters')
    for row, point in zip(result['rows'], result['plan']):
        sensitivity._validate_row(inputs, row, point)
    first, seed, last = result['rows']
    _same([row['role'] for row in result['rows']], ['baseline-first', 'candidate', 'baseline-last'], 'seed row order')
    for key in ('parameters_hex', 'controls_hex'):
        _same(seed[key], proposal['candidate'][key], 'delivered seed ' + key)
    sensitivity._check_replay(last, first)
    sensitivity._check_replay(last, inputs['nominal_baseline'])
    end, claim = [cli._read(directory/name) for name in ('episode-completion.json', 'episode-claim.json')]
    _require(end['schema'] == 'ariadna-e24-episode-v1' and end['passed'] is True and end['first_error'] is None
             and end['request_sha256'] == request_pin
             and old['start_s'] <= end['start_s'] <= end['finished_s'] < end['deadline_s'] == old['deadline_s']
             and end['deadline_s']-old['start_s'] <= 420, 'seed episode receipt')
    _same(end['source_sha256'], old['source_sha256'], 'seed final source join')
    _same(claim, {'schema': 'ariadna-e24-episode-claim-v1', 'request_sha256': request_pin,
                  'output': old['output'], 'start_s': end['start_s'], 'deadline_s': end['deadline_s']}, 'seed episode claim')
    parents = []
    for phase, filename, limit in (('construct', 'proposal.json', 60), ('proposal-audit', 'proposal-audit.json', 60),
                                    ('native', 'result.json', 180), ('result-audit', 'result-audit.json', 60)):
        receipt, parent, child = [cli._read(directory/f'{phase}-{name}.json') for name in ('completion', 'parent', 'claim')]
        _require(receipt['schema'] == 'ariadna-e24-phase-v1' and receipt['phase'] == phase
                 and receipt['passed'] is True and receipt['first_error'] is None
                 and receipt['request_sha256'] == request_pin
                 and end['start_s'] <= parent['start_s'] <= receipt['start_s'] <= receipt['finished_s']
                 <= parent['finished_s'] < parent['deadline_s'] <= old['deadline_s']
                 and receipt['finished_s'] < receipt['deadline_s'] <= old['deadline_s']
                 and 0 < receipt['deadline_s']-receipt['start_s'] <= limit
                 and type(parent['process']['exit_code']) is int and parent['process']['exit_code'] == 0
                 and parent['completion_sha256'] == cli._digest(directory/f'{phase}-completion.json')
                 and parent['report_sha256'] == receipt['report_sha256'] == cli._digest(directory/filename),
                 'seed successful phase/parent')
        _same(child, {'schema': 'ariadna-e24-claim-v1', 'phase': phase, 'request_sha256': request_pin,
                      'start_s': receipt['start_s'], 'deadline_s': receipt['deadline_s']}, 'seed phase claim')
        _same(receipt['source_sha256'], old['source_sha256'], 'seed phase sources')
        _same(cli._read(directory/f'{phase}.stdout.log'), receipt, 'seed actual stdout')
        parents.append(parent)
    _same(end['phases'], parents, 'seed terminal parent joins')
    caller, finalized = [cli._read(root/'episode'/name) for name in ('caller-return.json', 'caller-finalized.json')]
    observation = cli._read(root/'launcher/process-observation.json')
    _same(cli._read(root/'launcher/stdout.log'), caller, 'seed caller stdout')
    _require(caller['schema'] == 'ariadna-e25-caller-v1' and caller['passed'] is True
             and caller['first_error'] is None and caller['source_and_inputs_unchanged'] is True
             and caller['within_external_limit'] is True and caller['request_sha256'] == request_pin
             and caller['episode_sha256'] == cli._digest(directory/'episode-completion.json')
             and finalized['schema'] == 'ariadna-e25-finalized-v1' and finalized['passed'] is True
             and finalized['within_external_limit'] is True
             and finalized['start_s'] == caller['start_s'] == old['start_s']
             and end['finished_s'] <= caller['returned_s'] <= finalized['finished_s'] < old['deadline_s']
             and caller['elapsed_s'] == caller['returned_s']-caller['start_s']
             and finalized['elapsed_s'] == finalized['finished_s']-finalized['start_s']
             and finalized['caller_return_sha256'] == cli._digest(root/'episode/caller-return.json')
             and observation['schema'] == 'ariadna-e25-external-process-observation-v1'
             and type(observation['observed_exit_code']) is int and observation['observed_exit_code'] == 0
             and observation['stdout_matches_caller_return'] is True, 'seed caller finalization')
    review = cli._read(root/'review/saved-review.json')
    _require(review['schema'] == 'ariadna-e25-saved-review-v1' and review['status'] == 'consistent-complete-evidence'
             and review['first_error'] is None and review['originals_unchanged'] is True
             and review['episode_passed'] is True and review['generation_method'] == old['generation_method'],
             'independent seed saved review')
    for name, pin in review['original_sha256'].items():
        _same(cli._digest(root/'episode'/name), pin, 'independent seed original pin')
    return deepcopy(seed), {
        'seed_request_sha256': request_pin, 'seed_proposal_sha256': cli._digest(directory/'proposal.json'),
        'seed_result_sha256': cli._digest(directory/'result.json'),
        'seed_audit_sha256': cli._digest(directory/'result-audit.json'),
        'seed_episode_sha256': cli._digest(directory/'episode-completion.json'),
        'seed_caller_return_sha256': cli._digest(root/'episode/caller-return.json'),
        'seed_caller_finalized_sha256': cli._digest(root/'episode/caller-finalized.json'),
    }


def load_bundle(request_path: Path) -> dict[str, Any]:
    """Authenticate original inputs and the exact E25 command without old code execution."""
    request = _request(request_path)
    original, seed = request['capsules']['original'], request['capsules']['seed']
    raw, proof = archive._admit_archive(Path(original['path']), original['sha256'])
    inputs = raw['inputs']
    sensitivity._validate_inputs(inputs)
    with _closed(Path(seed['path']), seed['sha256'], 'ariadna-e25-closed-trial-evidence-v1') as stream:
        command, seed_proof = _seed(zipfile.Path(stream), request, inputs)
    result = {'schema': 'ariadna-e26-input-v1', 'inputs': deepcopy(inputs), 'seed': command,
              'provenance': {'original_capsule_sha256': original['sha256'], 'seed_capsule_sha256': seed['sha256'],
                             'original_raw_sha256': proof['raw_sha256'], **seed_proof}}
    _sources(request)
    cli._check(request['deadline_s'])
    return result


def _snapshot(path: Path, value: dict[str, Any]) -> None:
    pending = path.with_suffix('.pending')
    cli._write(pending, value)
    try:
        os.link(pending, path)
    finally:
        pending.unlink()


def _factory(request: dict[str, Any]) -> Any:
    record = request['native_factory']
    path = Path(record['path'])
    _same(cli._digest(path), record['sha256'], 'factory before import')
    if path == Path(__file__).with_name('research_sensitivity_native.py').resolve():
        from .research_sensitivity_native import prepare_trial
        return prepare_trial
    spec = importlib.util.spec_from_file_location('_e26_admitted_factory', path)
    _require(spec is not None and spec.loader is not None, 'factory import specification')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _same(cli._digest(path), record['sha256'], 'factory after import')
    return module.prepare_trial


def _previous(request: dict[str, Any], pin: str, output: Path, now: float) -> None:
    receipt, claim, parent = [cli._read(output/name) for name in (
        'solve-completion.json', 'solve-claim.json', 'solve-parent.json')]
    _require(receipt['schema'] == 'ariadna-e26-phase-v1' and receipt['phase'] == 'solve'
             and receipt['passed'] is True and receipt['first_error'] is None
             and receipt['request_sha256'] == pin
             and request['start_s'] <= parent['start_s'] <= receipt['start_s'] <= receipt['finished_s']
             <= parent['finished_s'] < parent['deadline_s'] <= request['deadline_s']
             and receipt['finished_s'] < receipt['deadline_s'] <= request['deadline_s']
             and receipt['deadline_s']-receipt['start_s'] <= _CAPS['solve']
             and parent['finished_s'] <= now
             and type(parent['process']['exit_code']) is int and parent['process']['exit_code'] == 0
             and parent['completion_sha256'] == cli._digest(output/'solve-completion.json')
             and parent['report_sha256'] == receipt['report_sha256'] == cli._digest(output/'result.json')
             and not (output/'solve-veto.json').exists() and not (output/'episode-veto.json').exists(),
             'successful solve process required before audit')
    _same(claim, {'schema': 'ariadna-e26-claim-v1', 'phase': 'solve', 'request_sha256': pin,
                  'start_s': receipt['start_s'], 'deadline_s': receipt['deadline_s']}, 'solve claim join')
    _same(receipt['source_sha256'], request['source_sha256'], 'solve source join')
    _same(cli._read(output/'solve.stdout.log'), receipt, 'solve stdout join')


def run_phase(phase: str, request_path: Path, output: Path) -> dict[str, Any]:
    """Write one exclusive solve or offline audit result, preserving returned partials."""
    _require(phase in _PHASES, 'unknown phase')
    start = time.monotonic()
    request = _request(request_path)
    deadline = min(start+_CAPS[phase], request['deadline_s'])
    _same(str(output.resolve()), request['output'], 'canonical output')
    pin = cli._digest(request_path)
    if phase == 'solve':
        names = {path.name for path in output.iterdir()} if output.is_dir() else set()
        _require(output.is_dir() and names <= {'episode-claim.json', 'solve.stdout.log', 'solve.stderr.log'}
                 and 'episode-claim.json' in names, 'current parent claim required')
        claim = cli._read(output/'episode-claim.json')
        _require(claim['schema'] == 'ariadna-e26-episode-claim-v1' and claim['request_sha256'] == pin
                 and claim['output'] == request['output'], 'current episode identity')
    cli._write(output/f'{phase}-claim.json', {'schema': 'ariadna-e26-claim-v1', 'phase': phase,
               'request_sha256': pin, 'start_s': start, 'deadline_s': deadline})
    try:
        if phase == 'audit':
            _previous(request, pin, output, start)
        bundle = load_bundle(request_path)
        if phase == 'solve':
            from .research_native_closure import solve
            snapshots = output/'snapshots'
            snapshots.mkdir(exist_ok=False)
            sequence = 0

            def persist(value: dict[str, Any]) -> None:
                nonlocal sequence
                _snapshot(snapshots/f'{sequence:06d}.json', value)
                sequence += 1

            def prepare(inputs: dict[str, Any], preparation_deadline_s: float) -> Any:
                return _factory(request)(inputs, preparation_deadline_s)

            result = solve(bundle, factory=prepare, deadline_s=deadline, persist=persist)
        else:
            from .research_native_closure_audit import audit
            result = audit(bundle, cli._read(output/'result.json'))
        cli._write(output/_FILES[phase], result)
        _sources(request)
        _same(cli._digest(request_path), pin, 'phase request pin')
        _same(cli._read(output/_FILES[phase]), result, 'phase output readback')
        cli._check(deadline)
        completion = {'schema': 'ariadna-e26-phase-v1', 'phase': phase, 'passed': True,
                      'first_error': None, 'request_sha256': pin, 'report_sha256': cli._digest(output/_FILES[phase]),
                      'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
                      'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256']}
    except _ERRORS as exc:
        completion = {'schema': 'ariadna-e26-phase-v1', 'phase': phase, 'passed': False,
                      'first_error': f'{type(exc).__name__}: {exc}', 'request_sha256': pin, 'report_sha256': None,
                      'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
                      'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256']}
    cli._write(output/f'{phase}-completion.json', completion)
    try:
        _sources(request)
        _same(cli._digest(request_path), pin, 'phase final request pin')
        cli._check(deadline)
    except _ERRORS as exc:
        cli._write(output/f'{phase}-veto.json', {'first_error': f'{type(exc).__name__}: {exc}',
                                              'finished_s': time.monotonic()})
        raise
    return completion


def run_episode(request_path: Path, output: Path, *, limits: dict[str, float] | None = None) -> dict[str, Any]:
    """Run the cold native solve and offline audit with before-read watchdogs."""
    from .research_sensitivity_derived import _episode_watchdog
    start = time.monotonic()
    caps = dict(_CAPS)
    for key, raw in (limits or {}).items():
        value = sensitivity.number(raw, 'phase cap')
        _require(key in caps and 0 < value <= caps[key], 'only smaller phase caps permitted')
        caps[key] = value
    state: dict[str, Any] = {'deadline_s': start+caps['total'], 'claimed': False}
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
    pin = cli._digest(request_path)
    _same(str(output.resolve()), request['output'], 'canonical output')
    _require(not output.exists() or output.is_dir() and not any(output.iterdir()), 'fresh exclusive episode required')
    output.mkdir(parents=False, exist_ok=True)
    cli._write(output/'episode-claim.json', {'schema': 'ariadna-e26-episode-claim-v1',
               'request_sha256': pin, 'output': request['output'], 'start_s': start, 'deadline_s': deadline})
    state['claimed'] = True
    phases: list[dict[str, Any]] = []
    first_error = None
    try:
        _sources(request)
        for phase in _PHASES:
            phase_start = time.monotonic()
            phase_deadline = min(phase_start+caps[phase], deadline)
            observed: dict[str, Any] = {'phase': phase, 'start_s': phase_start, 'deadline_s': phase_deadline, 'process': None}
            phases.append(observed)
            signal.setitimer(signal.ITIMER_REAL, max(1e-9, phase_deadline-time.monotonic()))
            try:
                stdout, stderr = (output/f'{phase}.{stream}.log' for stream in ('stdout', 'stderr'))
                stdout.touch(exist_ok=False)
                stderr.touch(exist_ok=False)
                command = [sys.executable, '-I', '-B', '-m', MODULE, phase, str(request_path.resolve()), str(output.resolve())]
                observed['process'] = cli._watch_worker(command, stdout, stderr, phase_deadline, cli._Logs())
                cli._check(phase_deadline)
                _require(type(observed['process']['exit_code']) is int and observed['process']['exit_code'] == 0,
                         phase + ' child failure')
                receipt = cli._read(output/f'{phase}-completion.json')
                began, finished, cap = [sensitivity.number(receipt[key], key) for key in ('start_s', 'finished_s', 'deadline_s')]
                _require(receipt['schema'] == 'ariadna-e26-phase-v1' and receipt['phase'] == phase
                         and receipt['passed'] is True and receipt['first_error'] is None
                         and receipt['request_sha256'] == pin and phase_start <= began <= finished < cap <= request['deadline_s']
                         and finished < phase_deadline and cap-began <= _CAPS[phase]
                         and receipt['episode_deadline_s'] == request['deadline_s']
                         and receipt['report_sha256'] == cli._digest(output/_FILES[phase])
                         and not (output/f'{phase}-veto.json').exists(), 'successful on-time child receipt')
                _same(cli._read(output/f'{phase}-claim.json'), {'schema': 'ariadna-e26-claim-v1', 'phase': phase,
                      'request_sha256': pin, 'start_s': began, 'deadline_s': cap}, 'phase claim join')
                _same(receipt['source_sha256'], request['source_sha256'], 'child source pins')
                _same(cli._read(stdout), receipt, 'actual child stdout')
                _sources(request)
                _same(cli._digest(request_path), pin, 'episode request pin')
                observed.update(finished_s=time.monotonic(), completion_sha256=cli._digest(output/f'{phase}-completion.json'),
                                report_sha256=receipt['report_sha256'])
                cli._write(output/f'{phase}-parent.json', observed)
                _same(cli._read(output/f'{phase}-parent.json'), observed, 'parent receipt readback')
                cli._check(phase_deadline)
            finally:
                signal.setitimer(signal.ITIMER_REAL, max(0., deadline-time.monotonic()))
                if time.monotonic() >= phase_deadline:
                    marker = output/f'{phase}-veto.json'
                    if not marker.exists():
                        cli._write(marker, {'first_error': 'parent phase deadline exhausted', 'observed_s': time.monotonic()})
        raw = cli._read(output/'result.json')
        checked = cli._read(output/'audit.json')
        expected_audit = ('passed-complete-evidence-only' if raw['status'] == 'completed'
                          else 'passed-partial-evidence-only')
        _require(checked['schema'] == 'ariadna-e26-native-closure-audit-v1'
                 and checked['status'] == expected_audit
                 and checked['passed'] is True, 'independent evidence audit required')
        _require(raw['status'] == 'completed' and raw['first_error'] is None,
                 raw.get('first_error') or 'partial native attempt retained without retry')
        cli._check(deadline)
    except _ERRORS as exc:
        first_error = f'{type(exc).__name__}: {exc}'
    result = {'schema': 'ariadna-e26-episode-v1', 'status': 'passed-evidence-only' if first_error is None else 'failed',
              'passed': first_error is None, 'first_error': first_error, 'request_sha256': pin,
              'phases': phases, 'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
              'source_sha256': request['source_sha256'], 'scientific_acceptance': False, 'model_adopted': False}
    cli._write(output/'episode-completion.json', result)
    try:
        _same(cli._read(output/'episode-completion.json'), result, 'episode readback')
        _sources(request)
        _same(cli._digest(request_path), pin, 'request after final receipt')
        cli._check(deadline)
    except _ERRORS as exc:
        cli._write(output/'episode-veto.json', {'first_error': f'{type(exc).__name__}: {exc}', 'finished_s': time.monotonic()})
        raise
    return result


def main(argv: list[str] | None = None) -> int:
    """Private cold entry: run, solve or audit; no native imports on help/admission."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('run', *_PHASES))
    parser.add_argument('request', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    try:
        result = run_episode(args.request, args.output) if args.mode == 'run' else run_phase(args.mode, args.request, args.output)
    except _ERRORS as exc:
        print(f'{type(exc).__name__}: {exc}', file=sys.stderr)
        return 2
    print(cli._bytes(result).decode(), end='')
    return 0 if result['passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())

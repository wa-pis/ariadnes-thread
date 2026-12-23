"""Reproduce the separate review-only E23/E24 deadline patch on artificial data."""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from collections.abc import Iterator, Sequence
from contextlib import ExitStack, contextmanager
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
import math
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
DOCUMENTS = Path(__file__).resolve().parent
PATCH_NAME = '0003-e23-e24-parent-phase-deadlines.patch'
RECORD_NAME = 'parent-phase-deadline-source-hashes.json'
# Dynamic values are confined to serialized requests, receipts and proof records.
JsonRecord = dict[str, Any]
SourceHashes = dict[str, dict[str, str]]


def _utilities() -> ModuleType:
    spec = importlib.util.spec_from_file_location('_existing_followup_utilities', DOCUMENTS/'prove-production-followups.py')
    if spec is None or spec.loader is None:
        raise ValueError('follow-up proof utilities unavailable')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _protected_sources() -> dict[str, str]:
    names = subprocess.check_output(['git', 'ls-files', '-z', '--', 'src/space_nav'], cwd=REPO).decode().split('\0')
    return {name: sha256((REPO/name).read_bytes()).hexdigest() for name in names if name}


def _prepare(root: Path, records: SourceHashes, utilities: ModuleType) -> None:
    text = (DOCUMENTS/PATCH_NAME).read_text()
    assert {line[6:] for line in text.splitlines() if line.startswith('--- a/')} == set(records)
    assert {line[6:] for line in text.splitlines() if line.startswith('+++ b/')} == set(records)
    for name in records:
        path = root/utilities._relative_path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((REPO/name).read_bytes())
    subprocess.run(['git', 'apply', '--unidiff-zero', '--', str(DOCUMENTS/PATCH_NAME)],
                   cwd=root, env=utilities._git_environment(), check=True)
    utilities._verify_hashes(root, records, 'candidate_sha256')
    for name in records:
        original = ast.parse((REPO/name).read_text())
        candidate = ast.parse((root/name).read_text())
        def guards(tree: ast.AST) -> Counter[str]:
            return Counter(ast.dump(node) for node in ast.walk(tree)
                           if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                           and node.func.id == '_require')
        assert guards(original) == guards(candidate), 'admission guard changed: '+name


def _request(root: Path, fixture: ModuleType, cli: ModuleType, kind: str) -> tuple[Path, JsonRecord]:
    root.mkdir()
    path, _ = fixture._fixtures(root, 'zero')
    value = cli._read(path)
    value.update(start_s=500., deadline_s=650.)
    if kind == 'E24':
        factory = root/'never-import-factory.py'
        factory.write_text('raise AssertionError("protocol fixture factory must never execute")\n')
        value.update(schema='ariadna-e24-request-v1', deadline_s=920.,
                     native_factory={'path': str(factory), 'sha256': cli._digest(factory)})
        # The parent unit checks identities/sources; it never claims full bundle admission.
        value['capsules']['central'] = dict(value['capsules']['original'])
    path.write_bytes(cli._bytes(value))
    return path, value


@contextmanager
def _clocks(modules: Sequence[ModuleType], cli: ModuleType, derived: ModuleType,
            value: list[float]) -> Iterator[None]:
    clock = SimpleNamespace(monotonic=lambda: value[0])
    with ExitStack() as stack:
        for module in [*modules, cli, derived]:
            stack.enter_context(patch.object(module, 'time', clock))
        yield


def _phase_pair(module: ModuleType, root: Path, fixture: ModuleType, cli: ModuleType,
                derived: ModuleType, budget: float = 150.,
                tamper: bool = False) -> tuple[JsonRecord, JsonRecord]:
    path, value = _request(root, fixture, cli, 'E23')
    start = 500.000000014
    value.update(start_s=start, deadline_s=fixture.bounded_deadline(start, budget))
    path.write_bytes(cli._bytes(value))
    clock = [start]
    with _clocks([module], cli, derived, clock):
        produced = module.run_phase('produce', path, Path(value['output']))
        assert produced['passed'], produced
        if tamper:
            cap = produced['deadline_s']
            while cap-start <= 60 or Fraction(cap)-Fraction(start) <= 60:
                cap = math.nextafter(cap, math.inf)
            produced['deadline_s'] = cap
            output = Path(value['output'])
            (output/'produce-completion.json').write_bytes(cli._bytes(produced))
            claim = cli._read(output/'produce-claim.json')
            claim['deadline_s'] = cap
            (output/'produce-claim.json').write_bytes(cli._bytes(claim))
        clock[0] = start+1.
        audited = module.run_phase('audit', path, Path(value['output']))
    return produced, audited


def _trial_phase(module: ModuleType, root: Path, fixture: ModuleType, cli: ModuleType,
                 derived: ModuleType) -> tuple[JsonRecord, str | None]:
    path, request = _request(root, fixture, cli, 'E24')
    output = Path(request['output'])
    clock = [500.000000014]
    with _clocks([module], cli, derived, clock), \
            patch.object(module, 'load_bundle', return_value={'fixture': 'protocol-only'}), \
            patch.object(module, '_execute', return_value={'status': 'ready', 'first_error': None,
                                                          'fixture': 'artificial-phase-data-boundary'}):
        completed = module.run_phase('construct', path, output)
        assert completed['passed'], completed
        clock[0] += 1.
        try:
            module._previous('proposal-audit', request, cli._digest(path), output, clock[0])
        except ValueError as exc:
            refusal = str(exc)
        else:
            refusal = None
    return completed, refusal


def _parent(module: ModuleType, kind: str, root: Path, fixture: ModuleType, cli: ModuleType,
            derived: ModuleType) -> tuple[JsonRecord, list[str], list[float], float]:
    path, request = _request(root, fixture, cli, kind)
    output = Path(request['output'])
    clock = [500.000000014]
    phases = ('produce', 'audit') if kind == 'E23' else module._PHASES
    files = {'produce': 'report.json', 'audit': 'audit.json'} if kind == 'E23' else module._FILES
    dispatched, watchdogs = [], []
    actual_watchdog = derived._episode_watchdog

    @contextmanager
    def recorded_watchdog(deadline: float) -> Iterator[None]:
        watchdogs.append(deadline)
        with actual_watchdog(deadline):
            yield

    def worker(command: list[str], stdout: Path, stderr: Path, deadline: float,
               logs: object) -> JsonRecord:
        current = command[5]
        assert command == [sys.executable, '-I', '-B', '-m', module.MODULE, current,
                           str(path.resolve()), str(output.resolve())]
        assert current == phases[len(dispatched)]
        assert signal.getitimer(signal.ITIMER_REAL)[0] > 0
        dispatched.append(current)
        report = {'status': 'ready' if current == 'construct' else 'completed', 'first_error': None,
                  'fixture': 'artificial-worker-receipt-boundary'}
        (output/files[current]).write_bytes(cli._bytes(report))
        schema = 'ariadna-e23' if kind == 'E23' else 'ariadna-e24'
        pin = cli._digest(path)
        claim = {'schema': schema+'-claim-v1', 'phase': current, 'request_sha256': pin,
                 'start_s': clock[0], 'deadline_s': deadline}
        completion = {'schema': schema+'-phase-v1', 'phase': current, 'passed': True, 'first_error': None,
                      'request_sha256': pin, 'start_s': clock[0], 'finished_s': clock[0],
                      'deadline_s': deadline, 'episode_deadline_s': request['deadline_s'],
                      'source_sha256': request['source_sha256'], 'report_sha256': cli._digest(output/files[current])}
        (output/f'{current}-claim.json').write_bytes(cli._bytes(claim))
        (output/f'{current}-completion.json').write_bytes(cli._bytes(completion))
        stdout.write_bytes(cli._bytes(completion))
        return {'exit_code': 0, 'artificial_worker_boundary': True}

    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    with _clocks([module], cli, derived, clock), patch.object(cli, '_watch_worker', worker), \
            patch.object(derived, '_episode_watchdog', recorded_watchdog):
        result = module.run_episode(path, output)
    assert (signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)) == previous
    return result, dispatched, watchdogs, clock[0]


def _exercise(root: Path, utilities: ModuleType) -> JsonRecord:
    sys.path.insert(0, str(REPO/'tests'))
    import space_nav
    import test_research_central_response_cli as fixture
    from space_nav import research_central_response_cli as original_response
    from space_nav import research_central_trial_cli as original_trial
    from space_nav import research_sensitivity_cli as cli
    from space_nav import research_sensitivity_derived as derived
    assert Path(space_nav.__file__).resolve().is_relative_to(REPO/'src')
    response = utilities._load('_candidate_e23_parent_deadlines', root/'src/space_nav/research_central_response_cli.py')
    with patch.object(space_nav, 'research_central_response_cli', response):
        trial = utilities._load('_candidate_e24_parent_deadlines', root/'src/space_nav/research_central_trial_cli.py')
    assert trial.response is response and trial._deadline is response._deadline
    cases = root/'proof-cases'
    cases.mkdir()
    old, refused = _phase_pair(original_response, cases/'original-e23', fixture, cli, derived)
    assert old['deadline_s']-old['start_s'] == 60.00000000000006
    assert Fraction(old['deadline_s'])-Fraction(old['start_s']) > 60
    assert refused['first_error'] == 'ValueError: E23 successful producer evidence required'
    produced, checked = _phase_pair(response, cases/'candidate-e23', fixture, cli, derived)
    assert checked['passed'] and produced['deadline_s']-produced['start_s'] <= 60
    assert Fraction(produced['deadline_s'])-Fraction(produced['start_s']) <= 60
    _, tampered = _phase_pair(response, cases/'tampered-e23', fixture, cli, derived, tamper=True)
    assert tampered['first_error'] == refused['first_error']
    old_trial, trial_refusal = _trial_phase(original_trial, cases/'original-e24', fixture, cli, derived)
    new_trial, trial_positive = _trial_phase(trial, cases/'candidate-e24', fixture, cli, derived)
    assert trial_refusal == 'E23 successful prior phase required' and trial_positive is None
    assert old_trial['deadline_s']-old_trial['start_s'] > 60
    assert Fraction(new_trial['deadline_s'])-Fraction(new_trial['start_s']) <= 60
    parents: dict[str, JsonRecord] = {}
    for kind, original, candidate, cap in [('E23', original_response, response, 150.),
                                            ('E24', original_trial, trial, 420.)]:
        prior, old_dispatch, old_watchdogs, began = _parent(original, kind, cases/(kind+'-original-parent'), fixture, cli, derived)
        current, dispatch, watchdogs, began = _parent(candidate, kind, cases/(kind+'-candidate-parent'), fixture, cli, derived)
        expected = ('ValueError: E23 produce successful on-time receipt' if kind == 'E23'
                    else 'ValueError: E23 successful on-time child receipt')
        assert not prior['passed'] and prior['first_error'] == expected, (kind, prior['first_error'])
        assert current['passed'] and len(dispatch) == (2 if kind == 'E23' else 4)
        assert Fraction(watchdogs[0])-Fraction(began) <= Fraction(cap)
        parents[kind] = {'original_refusal': prior['first_error'], 'original_dispatched': old_dispatch,
                         'candidate_dispatched': dispatch, 'candidate_parent_passed': current['passed'],
                         'original_outer_exact_cap_s': str(Fraction(old_watchdogs[0])-Fraction(began)),
                         'candidate_outer_exact_cap_s': str(Fraction(watchdogs[0])-Fraction(began))}
    constructors = 0
    for start in [0., 500., 500.000000014, math.nextafter(500., -math.inf),
                  math.nextafter(500., math.inf), math.nextafter(512., -math.inf), 1e6]:
        for cap in [60., 150., 180., 420.]:
            end = response._deadline(start, cap)
            assert 0 < end-start <= cap and 0 < Fraction(end)-Fraction(start) <= Fraction(cap)
            above = math.nextafter(end, math.inf)
            assert above-start > cap or Fraction(above)-Fraction(start) > Fraction(cap)
            constructors += 1
    negative_inputs = 0
    for start, cap in [(math.inf, 60.), (0., math.nan), (-1., 60.), (0., 0.), (0., -1.), (1e300, 60.)]:
        try:
            response._deadline(start, cap)
        except ValueError:
            negative_inputs += 1
        else:
            raise AssertionError('invalid constructor input admitted')
    return {'original_producer_start_s': old['start_s'], 'original_producer_deadline_s': old['deadline_s'],
            'original_producer_float_cap_s': old['deadline_s']-old['start_s'],
            'original_exact_overflow_refusal': refused['first_error'],
            'candidate_actual_e23_producer_auditor_passed': checked['passed'],
            'tampered_outward_receipt_still_refused': tampered['first_error'],
            'original_e24_actual_previous_guard_refusal': trial_refusal,
            'candidate_e24_phase_data_boundary_previous_guard_passed': trial_positive is None,
            'parents_with_artificial_worker_receipts': parents, 'constructor_cases': constructors,
            'invalid_constructor_inputs_refused': negative_inputs,
            'unchanged_admission_guards_ast': True, 'scientific_imports': [],
            'source_mutations': False, 'editable_install': False, 'full_qualification': False,
            'boundary': 'Only clocks and explicitly marked protocol/worker data are artificial; actual E23 predictor/auditor and E24 previous-receipt guards, parent source/hash/claim/stdout joins, timers and durable parent writes execute.'}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    output = args.output.expanduser().resolve()
    if output.is_relative_to(REPO):
        parser.error('--output must be outside the checkout, including symlink aliases')
    sys.dont_write_bytecode = True
    utilities = _utilities()
    sys.meta_path.insert(0, utilities._RejectScience())
    records: SourceHashes = json.loads((DOCUMENTS/RECORD_NAME).read_bytes())
    assert set(records) == {'src/space_nav/research_central_response_cli.py', 'src/space_nav/research_central_trial_cli.py'}
    utilities._verify_hashes(REPO, records, 'before_sha256')
    before, sources = utilities._checkout_state(), _protected_sources()
    output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix='parent-phase-candidate-', dir=output) as name:
        root = Path(name)
        _prepare(root, records, utilities)
        result = _exercise(root, utilities)
    result['elapsed_s'] = time.perf_counter()-started
    assert result['elapsed_s'] < 5., result
    assert not any(name.split('.')[0] in utilities.SCIENTIFIC_MODULES for name in sys.modules)
    assert sources == _protected_sources() and utilities._checkout_state() == before
    result['protected_source_files_unchanged'] = len(sources)
    result['checkout_head'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip()
    with (output/'parent-phase-deadline-proof.json').open('x') as stream:
        stream.write(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

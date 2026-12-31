"""E24 qualification uses the complete cold path and an artificial native boundary."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import signal
import subprocess
import sys
import time
from typing import Any

import pytest
from artificial_clock import ARTIFICIAL_COLD_BUDGET_S, bounded_deadline
from space_nav import research_central_response_cli as response
from space_nav import research_central_trial_cli as trial
from space_nav import research_sensitivity_archive as archive
from space_nav import research_sensitivity_cli as cli
from test_research_central_response_cli import _fixtures, _put, _read, _zip

_FACTORY = '''from fractions import Fraction
import time

def prepare_trial(inputs, deadline_s):
    if time.monotonic() >= deadline_s: raise TimeoutError('preparation')
    def evaluate(row, collection_deadline_s):
        if time.monotonic() >= collection_deadline_s: raise TimeoutError('collection')
        x0 = [float.fromhex(w) for w in inputs['model']['x0_hex']]
        x = [float.fromhex(w) for w in row['parameters_hex']]
        scaled = [base+(a-b) for base,a,b in zip(inputs['nominal_baseline']['scaled_residual'],x,x0)]
        scales = [1000.,1000.,1000.,.01,.01,.01]
        residual = [a*b for a,b in zip(scaled,scales)]
        final = [a+b for a,b in zip(inputs['target_state_si'],residual)]
        controls = [float.fromhex(w) for w in row['controls_hex']]
        initial, rate = inputs['initial_mass_kg'], inputs['mass_rate_kg_s']
        first = initial-rate*controls[2]
        mass = initial-rate*(controls[2]+controls[5])
        row.update(outcome='completed',settings=inputs['settings']['nominal'],control_attempts=1,
                   attempted_arcs=3,completed_arcs=3,final_state_si=final,residual_si=residual,
                   scaled_residual=[a/b for a,b in zip(residual,scales)],final_mass_kg=mass,
                   boundary_masses_kg=[initial,first,first,mass])
    def finalize(deadline_s):
        if time.monotonic() >= deadline_s: raise TimeoutError('final resources')
    return evaluate,finalize
'''


def _episode_fixture(tmp_path: Path, generation_method: str | None = None) -> tuple[Path, dict[str, bytes]]:
    old_request_path, _ = _fixtures(tmp_path, history_count=107)
    old_request = _read(old_request_path)
    saved = Path(old_request['output'])
    completed = response.run_episode(old_request_path, saved)
    producer = saved / 'produce-completion.json'
    producer_clock = ({key: _read(producer)[key]
                       for key in ('start_s', 'finished_s', 'deadline_s', 'episode_deadline_s')}
                      if producer.exists() else {'producer_receipt': 'absent'})
    assert completed['passed'], (completed['first_error'], producer_clock)
    members = {f'episode/{p.name}': p.read_bytes() for p in saved.iterdir()}
    members['request.json'] = old_request_path.read_bytes()
    returned = {'schema': 'ariadna-e233-caller-v1', 'returned_s': time.monotonic(), 'request_sha256': cli._digest(old_request_path), 'passed': True, 'exit_code': 0,
                'source_and_inputs_unchanged': True, 'episode_sha256': cli._digest(saved/'episode-completion.json')}
    _put(members, 'caller-return.json', returned)
    _put(members, 'caller.stdout.log', returned)
    finished = time.monotonic()
    _put(members, 'caller-finalized.json', {'within_external_limit': True, 'start_s': old_request['start_s'],
         'finished_s': finished, 'elapsed_s': finished-old_request['start_s'],
         'caller_return_sha256': sha256(members['caller-return.json']).hexdigest()})
    central = tmp_path/'central.zip'
    pin = _zip(central, members, 'ariadna-e233-closed-response-evidence-v1')
    factory = tmp_path/'artificial_factory.py'
    factory.write_text(_FACTORY)
    start = time.monotonic()
    request = {'schema': 'ariadna-e24-request-v1',
               'capsules': dict(old_request['capsules'], central={'path': str(central), 'sha256': pin}),
               'native_factory': {'path': str(factory), 'sha256': cli._digest(factory)},
               'source_sha256': archive._sources(), 'output': str(tmp_path/'trial'),
               'start_s': start, 'deadline_s': bounded_deadline(start, ARTIFICIAL_COLD_BUDGET_S)}
    if generation_method is not None:
        request['generation_method'] = generation_method
    path = tmp_path/'trial-request.json'
    path.write_bytes(cli._bytes(request))
    return path, members


def _invoke(mode: str, request_path: Path, *, verbose: bool = False) -> subprocess.CompletedProcess[str]:
    request = _read(request_path)
    return subprocess.run([sys.executable, '-I', '-B', *(['-v'] if verbose else []), '-m', trial.MODULE,
                           mode, str(request_path), request['output']], capture_output=True, text=True, timeout=30)


@pytest.mark.parametrize('method', [None, trial._GENERATION_METHOD])
def test_full_cold_three_row_nine_arc_proposal_and_audits(tmp_path: Path, method: str | None) -> None:
    path, _ = _episode_fixture(tmp_path, method)
    request = _read(path)
    before = {k: Path(v['path']).read_bytes() for k,v in request['capsules'].items()}
    actual = _invoke('run', path)
    assert actual.returncode == 0, actual.stdout+actual.stderr
    result = json.loads(actual.stdout)
    assert result['passed'] is True and len(result['phases']) == 4
    output = Path(request['output'])
    raw, audit = _read(output/'result.json'), _read(output/'result-audit.json')
    assert raw['objective_evaluations'] == 3 and raw['attempted_arcs'] == raw['completed_arcs'] == 9
    assert raw['final_resources_verified'] is True
    assert audit['passed'] is True and audit['progress_passed'] is True
    assert len(trial.load_bundle(path)['observed_controls_hex']) == 159
    assert all(Path(request['capsules'][k]['path']).read_bytes() == v for k,v in before.items())
    repeated = _invoke('run', path)
    assert repeated.returncode == 2 and 'fresh exclusive' in repeated.stderr


@pytest.mark.parametrize('damage', ['pin', 'factory', 'source', 'audit', 'claim', 'parent', 'stdout', 'context', 'caller', 'caller-status'])
def test_closed_admission_rejects_reidentified_corruption(tmp_path: Path, damage: str) -> None:
    path, members = _episode_fixture(tmp_path)
    request = _read(path)
    if damage in ('pin', 'factory', 'source'):
        if damage == 'pin':
            request['capsules']['central']['sha256'] = '0'*64
        elif damage == 'factory':
            request['native_factory']['sha256'] = '0'*64
        else:
            request['source_sha256'][next(iter(request['source_sha256']))] = '0'*64
    else:
        name = {'audit':'episode/audit.json', 'claim':'episode/produce-claim.json',
                'parent':'episode/produce-parent.json', 'stdout':'episode/audit.stdout.log',
                'context':'episode/report.json', 'caller':'caller-finalized.json', 'caller-status':'caller-return.json'}[damage]
        value = json.loads(members[name])
        if damage == 'audit':
            value['columns_checked'] = 5
        elif damage == 'claim':
            value['request_sha256'] = '0'*64
        elif damage == 'parent':
            value['process']['exit_code'] = 2
        elif damage == 'stdout':
            value['passed'] = False
        elif damage == 'context':
            value['context']['origin'] = 'Earth'
        elif damage == 'caller':
            value['within_external_limit'] = False
        elif damage == 'caller-status':
            value['passed'] = False
        _put(members, name, value)
        if damage == 'caller-status':
            _put(members, 'caller.stdout.log', value)
            final = json.loads(members['caller-finalized.json'])
            final['caller_return_sha256'] = sha256(members[name]).hexdigest()
            _put(members, 'caller-finalized.json', final)
        request['capsules']['central']['sha256'] = _zip(Path(request['capsules']['central']['path']), members,
                                                       'ariadna-e233-closed-response-evidence-v1')
    path.write_bytes(cli._bytes(request))
    with pytest.raises((ValueError, KeyError)):
        trial.load_bundle(path)
    assert not Path(request['output']).exists()


@pytest.mark.parametrize('damage', ['first-baseline', 'partial', 'final-resources', 'import'])
def test_actual_cold_native_failure_keeps_first_error_without_retry(tmp_path: Path, damage: str) -> None:
    path, _ = _episode_fixture(tmp_path)
    request = _read(path)
    factory = Path(request['native_factory']['path'])
    source = factory.read_text()
    if damage == 'first-baseline':
        source = source.replace("row.update(outcome=", "final[0] += 1.\n        row.update(outcome=")
    elif damage == 'partial':
        source = source.replace("x0 = [", "if row['index'] == 1: raise RuntimeError('manufactured first native error')\n        x0 = [")
    elif damage == 'final-resources':
        source = source.replace("def finalize(deadline_s):", "def finalize(deadline_s):\n        raise ValueError('manufactured final resource mismatch')")
    else:
        source = "raise ImportError('manufactured cold import')\n"
    factory.write_text(source)
    request['native_factory']['sha256'] = cli._digest(factory)
    path.write_bytes(cli._bytes(request))
    result = _invoke('run', path)
    assert result.returncode == 2, result.stdout+result.stderr
    output = Path(request['output'])
    end = _read(output/'episode-completion.json')
    assert not end['passed'] and len(end['phases']) == 3
    assert not (output/'result-audit-claim.json').exists()
    if damage != 'import':
        raw = _read(output/'result.json')
        expected = 1 if damage == 'first-baseline' else 2 if damage == 'partial' else 3
        assert raw['objective_evaluations'] == expected
        assert raw['first_error'] is not None and not raw['final_resources_verified']
    else:
        raw = _read(output/'result.json')
        assert raw['objective_evaluations'] == 0 and 'manufactured cold import' in raw['first_error']


@pytest.mark.parametrize('method', [None, trial._GENERATION_METHOD])
def test_cold_audit_imports_neither_optimizer_nor_native_factory(tmp_path: Path, method: str | None) -> None:
    path, _ = _episode_fixture(tmp_path, method)
    assert _invoke('construct', path).returncode == 0
    checked = _invoke('proposal-audit', path, verbose=True)
    assert checked.returncode == 0, checked.stdout+checked.stderr
    for name in ('space_nav.research_central_trial', 'space_nav.research_central_trial_native',
                 'space_nav.research_sensitivity_native', 'tudatpy', 'scipy.optimize', '_e24_admitted_factory'):
        assert f"import '{name}'" not in checked.stderr
    assert "import 'space_nav.research_central_trial_audit'" in checked.stderr


def test_watchdog_is_active_before_first_request_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    handler = signal.getsignal(signal.SIGALRM)
    timer = signal.getitimer(signal.ITIMER_REAL)
    mask = signal.pthread_sigmask(signal.SIG_BLOCK, set())
    entered: list[bool] = []
    assert timer == (0.0, 0.0)
    assert signal.SIGALRM not in signal.sigpending()

    def sentinel(signum: int, frame: Any) -> None:
        raise AssertionError('the caller sentinel must not handle the watchdog signal')

    def armed_request(*args: Any, **kwargs: Any) -> Any:
        remaining, interval = signal.getitimer(signal.ITIMER_REAL)
        assert 0 < remaining <= trial._CAPS['total'] and interval == 0
        active = signal.getsignal(signal.SIGALRM)
        assert callable(active) and active is not sentinel
        assert signal.SIGALRM not in signal.pthread_sigmask(signal.SIG_BLOCK, set())
        entered.append(True)
        # Deliver only to this process; host scheduling latency is not the oracle.
        signal.raise_signal(signal.SIGALRM)
        raise AssertionError('watchdog signal handler did not interrupt the request')

    monkeypatch.setattr(trial, '_request', armed_request)
    try:
        signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
        signal.signal(signal.SIGALRM, sentinel)
        with pytest.raises(TimeoutError, match='outer derived phase/episode deadline exhausted'):
            trial.run_episode(tmp_path/'absent', tmp_path/'out')
        assert entered == [True]
        assert not (tmp_path/'out').exists()
        assert signal.getitimer(signal.ITIMER_REAL) == timer
        assert signal.getsignal(signal.SIGALRM) is sentinel
        assert signal.pthread_sigmask(signal.SIG_BLOCK, set()) == mask | {signal.SIGALRM}
        assert signal.SIGALRM not in signal.sigpending()
    finally:
        # Restore the test-owned state safely even after a broken watchdog assertion.
        signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
        signal.setitimer(signal.ITIMER_REAL, 0)
        if signal.SIGALRM in signal.sigpending():
            signal.sigwait({signal.SIGALRM})
        signal.signal(signal.SIGALRM, handler)
        signal.pthread_sigmask(signal.SIG_SETMASK, mask)


@pytest.mark.parametrize('phase', trial._PHASES)
def test_parent_phase_receipt_readback_is_inside_cap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, phase: str) -> None:
    path, _ = _episode_fixture(tmp_path)
    request = _read(path)
    original = trial.cli._read
    seen: list[bool] = []
    dispatched: list[str] = []

    def artificial_worker(command: list[str], stdout: Path, stderr: Path,
                          deadline_s: float, logs: Any) -> dict[str, Any]:
        """Provide worker receipts only; the actual parent alarm/readback stays armed."""
        current = command[5]
        output = Path(request['output'])
        assert command == [sys.executable, '-I', '-B', '-m', trial.MODULE, current,
                           str(path.resolve()), str(output.resolve())]
        assert current == trial._PHASES[len(dispatched)]
        assert stdout == output / f'{current}.stdout.log'
        assert stderr == output / f'{current}.stderr.log'
        assert signal.getitimer(signal.ITIMER_REAL)[0] > 0
        began = time.monotonic()
        assert began < deadline_s <= request['deadline_s']
        dispatched.append(current)
        report = {'status': 'ready' if current == 'construct' else 'completed',
                  'first_error': None, 'fixture': 'artificial-worker-receipt-boundary'}
        (output / trial._FILES[current]).write_bytes(trial.cli._bytes(report))
        (output / f'{current}-claim.json').write_bytes(trial.cli._bytes({
            'schema': 'ariadna-e24-claim-v1', 'phase': current,
            'request_sha256': trial.cli._digest(path), 'start_s': began, 'deadline_s': deadline_s}))
        completion = {'schema': 'ariadna-e24-phase-v1', 'phase': current, 'passed': True,
            'first_error': None, 'request_sha256': trial.cli._digest(path), 'start_s': began,
            'finished_s': time.monotonic(), 'deadline_s': deadline_s,
            'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256'],
            'report_sha256': trial.cli._digest(output / trial._FILES[current])}
        (output / f'{current}-completion.json').write_bytes(trial.cli._bytes(completion))
        stdout.write_bytes(trial.cli._bytes(completion))
        return {'exit_code': 0, 'artificial_worker_boundary': True}

    def slow_read(p: Any) -> Any:
        if str(p).endswith(f'{phase}-parent.json'):
            seen.append(True)
            assert signal.getitimer(signal.ITIMER_REAL)[0] > 0
            time.sleep(.7)
        return original(p)
    monkeypatch.setattr(trial.cli, '_watch_worker', artificial_worker)
    monkeypatch.setattr(trial.cli, '_read', slow_read)
    # Other phases keep ordinary caps; this exact phase must reach parent readback.
    result = trial.run_episode(path, Path(request['output']), limits={phase: .5})
    assert seen == [True], result
    assert dispatched == list(trial._PHASES[:trial._PHASES.index(phase) + 1])
    assert not result['passed'] and 'deadline' in result['first_error']
    assert (Path(request['output'])/f'{phase}-veto.json').exists()
    assert not (Path(request['output'])/'episode-veto.json').exists()
    assert signal.getitimer(signal.ITIMER_REAL)[0] == 0


def test_caps_cannot_be_extended(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='only smaller'):
        trial.run_episode(tmp_path/'missing', tmp_path/'missing-out', limits={'native': 181})


def test_returned_raw_artifact_survives_late_source_veto(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path, _ = _episode_fixture(tmp_path)
    request = _read(path)
    output = Path(request['output'])
    returned = {'status': 'refused', 'first_error': 'manufactured original refusal', 'solver': {'calls': 1}}
    original_sources = trial._sources
    done = False
    def execute(*args: Any, **kwargs: Any) -> dict[str, Any]:
        nonlocal done
        done = True
        return returned
    def sources(value: dict[str, Any]) -> None:
        if done:
            raise ValueError('manufactured late source veto')
        original_sources(value)
    monkeypatch.setattr(trial, '_execute', execute)
    monkeypatch.setattr(trial, '_sources', sources)
    with pytest.raises(ValueError, match='late source veto'):
        trial.run_phase('construct', path, output)
    assert _read(output/'proposal.json') == returned
    assert _read(output/'construct-completion.json')['passed'] is False
    assert (output/'construct-veto.json').exists()


def test_factory_import_is_lazy_inside_collect_preparation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from space_nav import research_central_trial_native as native
    output = tmp_path/'output'
    output.mkdir()
    cli._write(output/'proposal.json', {'status': 'ready', 'first_error': None})
    cli._write(output/'proposal-audit.json', {'schema': 'ariadna-e24-proposal-audit-v1',
               'status': 'passed-proposal-evidence-only', 'passed': True})
    order: list[str] = []
    def factory(request: dict[str, Any]) -> Any:
        order.append('import')
        return lambda inputs, deadline: ('evaluate', 'finalize')
    def collect(bundle: dict[str, Any], proposal: dict[str, Any], *, factory: Any, deadline_s: float) -> dict[str, Any]:
        order.append('preparation-start')
        assert factory({}, deadline_s) == ('evaluate', 'finalize')
        return {'manufactured': True}
    monkeypatch.setattr(trial, '_factory', factory)
    monkeypatch.setattr(native, 'collect', collect)
    assert trial._execute('native', {}, output, {}, time.monotonic()+1) == {'manufactured': True}
    assert order == ['preparation-start', 'import']


@pytest.mark.parametrize('unknown', [None, False, 'unrecognized', {'method': 'unrecognized'}])
def test_unknown_or_null_method_never_falls_back_to_legacy(tmp_path: Path, unknown: Any) -> None:
    path, _ = _episode_fixture(tmp_path)
    request = _read(path)
    request['generation_method'] = unknown
    path.write_bytes(cli._bytes(request))
    result = _invoke('run', path)
    assert result.returncode == 2 and 'unknown generation method' in result.stderr
    assert not Path(request['output']).exists()


def test_authenticated_method_reaches_bundle_and_frozen_proposal(tmp_path: Path) -> None:
    path, _ = _episode_fixture(tmp_path, trial._GENERATION_METHOD)
    request = _read(path)
    assert trial.load_bundle(path)['generation_method'] == trial._GENERATION_METHOD
    constructed = _invoke('construct', path)
    assert constructed.returncode == 0, constructed.stdout+constructed.stderr
    proposal = _read(Path(request['output'])/'proposal.json')
    assert proposal['generation_method'] == trial._GENERATION_METHOD
    assert proposal['solver']['position_target'] == '0.00000002'
    assert proposal['solver']['position_reserve'] == '0.00000001'
    assert proposal['solver']['velocity_target'] == '0.00002'
    assert proposal['solver']['velocity_reserve'] == '0.00001'
    assert proposal['prediction']['velocity_reserve_met'] is True

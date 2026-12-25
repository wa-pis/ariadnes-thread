"""Cold ADR0402 entry uses authenticated artificial evidence and real OS children."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import signal
import subprocess
import sys
import time
from typing import Any

import pytest
from space_nav import research_continuous_cli as continuous
from space_nav import research_orbit_cli as orbit
from space_nav import research_sensitivity_cli as saved

from test_research_orbit_continuation_cli import latest as _latest
from test_research_orbit_epoch_span_cli import empirical as _empirical
from test_research_orbit_locality_cli import put
from test_research_orbit_padded_exact_cli import _request as _padded_request
from test_research_orbit_restart import _close
from portable_artificial_inputs import continuous_command

_SOLVER = '''
def qualification_solver(fun, initial, **kw):
    import sys
    import numpy as np
    from types import SimpleNamespace
    from scipy.optimize._lsq.common import (CL_scaling_vector, find_active_constraints,
                                           make_strictly_feasible)
    assert kw['max_nfev'] == sys.maxsize
    assert kw['tr_solver'] == 'exact' and kw['tr_options'] == {}
    assert kw['ftol'] == kw['xtol'] == 1e-12 and kw['gtol'] == 1e-8
    lower, upper = [np.asarray(value, dtype=float) for value in kw['bounds']]
    x = make_strictly_feasible(np.asarray(initial, dtype=float), lower, upper)
    for index in range(21):
        residual = np.asarray(fun(x))
        matrix = np.asarray(kw['jac'](x))
        assert residual.shape == (7,) and matrix.shape == (7, 7)
        assert residual[6].hex() == float(0.).hex()
        assert all(value.hex() == float(0.).hex() for value in matrix[6])
    gradient = matrix.T.dot(residual)
    v = CL_scaling_vector(x, gradient, lower, upper)[0]
    kw['callback'](SimpleNamespace(x=x, fun=residual, cost=np.dot(residual, residual)/2))
    return SimpleNamespace(x=x, fun=residual, grad=gradient,
                           active_mask=find_active_constraints(x, lower, upper, rtol=kw['xtol']),
                           cost=np.dot(residual, residual)/2,
                           optimality=np.max(np.abs(gradient*v)), nfev=21, njev=21,
                           status=3, success=True, message='explicit artificial nonroot xtol return')
'''

_FACTORY = '''
from pathlib import Path
import os
import sys
import time
Path(IMPORT_MARKER).write_text('actual cold evaluator import')
_original_prepare = prepare_trial

def prepare_trial(inputs, deadline_s):
    assert deadline_s == sys.float_info.max
    assert not Path(OLD_OUTPUT).exists(), 'old science entry must not run'
    os.write(1, b'continuous native stdout\\n')
    os.write(2, b'continuous native stderr\\n')
    evaluate, verify = _original_prepare(inputs, deadline_s)
    def wrapped(row, collection_deadline_s):
        assert collection_deadline_s == sys.float_info.max
        if MODE == 'native' and row['id'] == 1:
            raise RuntimeError('first continuous artificial native failure')
        if MODE == 'terminate' and row['id'] == 1:
            os.kill(os.getpid(), 15)
        if MODE == 'wait' and row['id'] == 1:
            Path(WAIT_MARKER).write_text('native row entered')
            time.sleep(120)
        if MODE == 'mutate' and row['id'] == 1:
            with Path(__file__).open('a') as stream:
                stream.write('\\n# actual changed evaluator bytes\\n')
        evaluate(row, collection_deadline_s)
    def final(collection_deadline_s):
        assert collection_deadline_s == sys.float_info.max
        verify(collection_deadline_s)
    return wrapped, final
'''


@pytest.fixture(scope='module')
def empirical(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    return _empirical.__wrapped__(tmp_path_factory)


@pytest.fixture(scope='module')
def latest(tmp_path_factory: pytest.TempPathFactory, empirical: dict[str, Any]) -> dict[str, Any]:
    return _latest.__wrapped__(tmp_path_factory, empirical)


def request(tmp_path: Path, latest: dict[str, Any], *, mode: str = 'complete',
            continuation: dict[str, str] | None = None) -> tuple[Path, Path, Path]:
    admission = _padded_request(tmp_path, latest['basis'], continuation=continuation or latest['record'], capped=True)
    value = saved._read(admission)
    factory = Path(value['native_factory']['path'])
    source = factory.read_text()
    source = source[:source.rindex('def qualification_solver(')]
    marker, wait = tmp_path / 'factory-imported', tmp_path / 'native-waiting'
    source += ('\nMODE = ' + repr(mode) + '\nIMPORT_MARKER = ' + repr(str(marker))
               + '\nWAIT_MARKER = ' + repr(str(wait)) + '\nOLD_OUTPUT = ' + repr(value['output']) + '\n')
    source += _FACTORY + _SOLVER
    if mode == 'import':
        source += "\nraise ImportError('actual artificial factory import refusal')\n"
    factory.write_text(source)
    value['native_factory']['sha256'] = saved._digest(factory)
    put(admission, value)
    wrapper = tmp_path / 'continuous-request.json'
    put(wrapper, {'schema': continuous.SCHEMA, 'method': continuous.METHOD,
                  'admission_request': {'path': str(admission), 'sha256': saved._digest(admission)}})
    return wrapper, tmp_path / 'continuous', marker


def invoke(path: Path, output: Path) -> subprocess.CompletedProcess[str]:
    command = continuous_command(output.parent / 'synthetic-locks', path, output)
    actual = subprocess.run(command, capture_output=True, text=True)
    sequence = len(list(output.parent.glob('actual-outer-*-process.json'))) + 1
    put(output.parent / f'actual-outer-{sequence:02d}-process.json', {'argv': command, 'exit_code': actual.returncode})
    (output.parent / f'actual-outer-{sequence:02d}.stdout.log').write_text(actual.stdout)
    (output.parent / f'actual-outer-{sequence:02d}.stderr.log').write_text(actual.stderr)
    return actual


def test_cold_import_stays_without_native_or_scientific_imports() -> None:
    actual = subprocess.run([sys.executable, '-I', '-B', '-c',
        'import sys; import space_nav.research_continuous_cli; '
        'assert not any(n.startswith(("tudatpy", "spiceypy", "scipy.optimize")) for n in sys.modules)'],
        capture_output=True, text=True, timeout=30.)
    assert actual.returncode == 0, actual.stderr


def test_authoritative_three_arc_budget_accepts_finite_maximum_without_spice() -> None:
    from space_nav.research import _ResearchBudget
    budget = _ResearchBudget('d0001-t0035', sys.float_info.max, monotonic=lambda: 123.)
    assert budget.deadline_monotonic_s == sys.float_info.max
    assert budget.max_arcs_per_evaluation == 3
    assert budget.control_attempts == budget.native_arc_propagations == 0


def test_cold_continuous_crosses_old_objective_and_native_quotas(
    tmp_path: Path, latest: dict[str, Any],
) -> None:
    path, output, marker = request(tmp_path, latest)
    wrapper_bytes = path.read_bytes()
    admission = Path(saved._read(path)['admission_request']['path'])
    admission_bytes = admission.read_bytes()
    actual = invoke(path, output)
    worker_stderr = output / 'worker.stderr.log'
    assert actual.returncode == 0, actual.stdout + actual.stderr + (worker_stderr.read_text() if worker_stderr.exists() else '')
    owner = saved._read(output / 'owner-completion.json')
    assert owner['passed'] and owner['child_exit_code'] == 0 and owner['frozen_checkout_unchanged']
    assert owner['first_error'] is None and owner['interrupted_signal'] is None
    assert marker.exists()
    assert (output / 'request.json').read_bytes() == wrapper_bytes
    assert (output / 'admission-request.json').read_bytes() == admission_bytes
    bundle = saved._read(output / 'admission-bundle.json')
    assert bundle['method'] == orbit.PADDED_EXACT_EPOCH_SPAN_METHOD
    assert saved._read(output / 'science/input.json') == bundle
    plan = saved._read(output / 'science/plan.json')
    import numpy as np
    from scipy.optimize._lsq.common import make_strictly_feasible
    incoming = bundle['seed']['parameters_hex'] + [float(0.).hex()]
    bounds = [np.asarray([float.fromhex(word) for word in plan['q_bounds'][key]])
              for key in ('lower_hex', 'upper_hex')]
    expected_center = make_strictly_feasible(np.asarray([float.fromhex(word) for word in incoming]), *bounds)
    assert plan['incoming_q_hex'] == incoming
    assert plan['center_q_hex'] == [value.hex() for value in expected_center]
    assert plan['admission_method'] == bundle['method']
    result = saved._read(output / 'science/result.json')
    assert result['status'] == 'completed' and result['first_error'] is None
    counters = result['counters']
    assert counters['objective_requests'] == 21 and counters['jacobians'] == 21
    assert counters['native_evaluations'] > 239 and counters['attempted_arcs'] > 717
    assert counters['solver_calls'] == 1 and result['final_resources_verified']
    assert not result['confirmed_closure']
    checked = saved._read(output / 'independent-audit.json')
    assert checked['passed'] and checked['complete'] and not checked['confirmed_closure']
    for flag in ('scientific_acceptance', 'model_adopted', 'continuous_safety_verified'):
        assert result[flag] is checked[flag] is owner[flag] is False
    assert b'continuous native stdout' in (output / 'worker.stdout.log').read_bytes()
    assert b'continuous native stderr' in (output / 'worker.stderr.log').read_bytes()
    assert saved._read(output / 'child-invocation.json')['timeout_s'] is None
    assert saved._read(output / 'input-before.json') == saved._read(output / 'input-after.json')
    assert saved._read(output / 'frozen-before.json') == saved._read(output / 'frozen-after.json')
    again = invoke(path, output)
    assert again.returncode == 2
    assert saved._read(output / 'owner-completion.json') == owner


@pytest.mark.parametrize('mode', ['native', 'import', 'terminate', 'mutate'])
def test_cold_failures_preserve_actual_process_and_first_error(
    tmp_path: Path, latest: dict[str, Any], mode: str,
) -> None:
    path, output, marker = request(tmp_path, latest, mode=mode)
    actual = invoke(path, output)
    assert actual.returncode == 2, actual.stdout + actual.stderr
    owner = saved._read(output / 'owner-completion.json')
    assert not owner['passed'] and owner['first_error'] and marker.exists()
    assert owner['child_exit_code'] == (-signal.SIGTERM if mode == 'terminate' else 2 if mode in ('native', 'import') else 0)
    if mode == 'native':
        assert owner['first_error'] == 'RuntimeError: first continuous artificial native failure'
        result = saved._read(output / 'science/result.json')
        assert result['status'] == 'partial-failed' and result['counters']['native_evaluations'] == 2
        assert saved._read(output / 'independent-audit.json')['complete'] is False
    elif mode == 'import':
        assert 'ImportError: actual artificial factory import refusal' in owner['first_error']
        assert not (output / 'science').exists()
    elif mode == 'terminate':
        assert not (output / 'worker-completion.json').exists()
        assert not (output / 'science/result.json').exists()
        assert (output / 'science/checkpoint.json').exists()
    else:
        assert not owner['frozen_checkout_unchanged']
        assert saved._read(output / 'input-before.json') != saved._read(output / 'input-after.json')
    assert owner['scientific_acceptance'] is False


def test_cold_supervisor_forwards_user_interrupt_without_restart(
    tmp_path: Path, latest: dict[str, Any],
) -> None:
    path, output, _ = request(tmp_path, latest, mode='wait')
    command = continuous_command(output.parent / 'synthetic-locks', path, output)
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    waiting = tmp_path / 'native-waiting'
    try:
        deadline = time.monotonic() + 60.
        while not waiting.exists() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(.05)
        assert waiting.exists(), process.communicate(timeout=10.)
        process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=60.)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    put(tmp_path / 'actual-outer-process.json', {'argv': command, 'exit_code': process.returncode})
    (tmp_path / 'actual-outer.stdout.log').write_text(stdout)
    (tmp_path / 'actual-outer.stderr.log').write_text(stderr)
    assert process.returncode == 130
    owner = saved._read(output / 'owner-completion.json')
    assert owner['interrupted_signal'] == signal.SIGINT and not owner['passed']
    assert owner['child_exit_code'] != 0 and owner['first_error']
    assert saved._read(output / 'science/checkpoint.json')
    assert owner['frozen_checkout_unchanged']


@pytest.mark.parametrize('damage', ['hash', 'method', 'sources', 'expired'])
def test_invalid_admission_refuses_before_factory(
    tmp_path: Path, latest: dict[str, Any], damage: str,
) -> None:
    path, output, marker = request(tmp_path, latest)
    wrapper = saved._read(path)
    admission = Path(wrapper['admission_request']['path'])
    old = saved._read(admission)
    if damage == 'hash':
        wrapper['admission_request']['sha256'] = '0' * 64
    else:
        if damage == 'method':
            old['method'] = orbit.EPOCH_SPAN_METHOD
        elif damage == 'sources':
            name = next(iter(old['source_sha256']))
            old['source_sha256'][name] = '0' * 64
        else:
            old['start_s'] = time.monotonic() - 1501.
            old['deadline_s'] = time.monotonic() - 1.
        put(admission, old)
        wrapper['admission_request']['sha256'] = saved._digest(admission)
    put(path, wrapper)
    actual = invoke(path, output)
    assert actual.returncode == 2 and not marker.exists()
    assert not (output / 'science').exists()
    owner = saved._read(output / 'owner-completion.json')
    assert not owner['passed'] and owner['first_error']


def test_signalled_parent_without_return_refuses_before_factory(
    tmp_path: Path, latest: dict[str, Any],
) -> None:
    members = deepcopy(latest['members'])
    prefix = 'episode/episode/'
    for name in list(members):
        if name in (prefix + 'orbit-result.json', prefix + 'orbit-native-completion.json',
                    prefix + 'orbit-native-parent.json') or name.startswith(prefix + 'orbit-audit'):
            del members[name]
    end = json.loads(members[prefix + 'episode-completion.json'])
    phase = {key: value for key, value in end['phases'][0].items()
             if key not in ('finished_s', 'completion_sha256', 'report_sha256')}
    phase['process'] = {**phase['process'], 'exit_code': -15}
    error = 'ValueError: E29 handled preflight child exit'
    end.update(status='failed', passed=False, first_error=error, phases=[phase])
    members[prefix + 'episode-completion.json'] = members['episode/entry-call.json'] = saved._bytes(end)
    members['episode/entry.stdout.log'] = saved._bytes(end)
    members[prefix + 'orbit-native.stdout.log'] = b''
    owner = json.loads(members['episode/owner-completion.json'])
    owner.pop('entry_exit_code')
    owner.update(schema='ariadna-e29-campaign-block-owner-v1', entry_call_succeeded=False,
                 first_error='ValueError: E29 campaign block process failed: ' + error)
    members['episode/owner-completion.json'] = saved._bytes(owner)
    record = _close(tmp_path / 'failed-parent.zip', members, schema='ariadna-e29-campaign-block-closed-evidence-v1')
    path, output, marker = request(tmp_path, latest, continuation=record)
    actual = invoke(path, output)
    assert actual.returncode == 2 and not marker.exists()
    assert not (output / 'science').exists()
    owner = saved._read(output / 'owner-completion.json')
    assert not owner['passed'] and "orbit-result.json" in owner['first_error']

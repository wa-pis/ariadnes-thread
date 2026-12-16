"""ADR0400 cold transport keeps source identities and the genuine padded return."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

import pytest
from space_nav import research_native_closure_cli as maintained
from space_nav import research_orbit_audit as checker
from space_nav import research_orbit_cli as entry
from space_nav import research_orbit_closure as producer
from space_nav import research_sensitivity_cli as cli

from test_research_orbit_cli import _STRESS_SOLVER
from test_research_orbit_continuation_cli import (
    _CAP_SOLVER,
    _request as _continuation_request,
    latest as _latest,
)
from test_research_orbit_epoch_span_cli import empirical as _empirical, _request as _epoch_request
from test_research_orbit_locality_cli import invoke, put
from test_research_orbit_restart import _close
from test_research_orbit_span_cli import _failure

METHOD = 'native-trf-padded-exact-epoch-span-v1'

_PADDED_SOLVER = """
def qualification_solver(fun, initial, **kw):
    from fractions import Fraction
    from types import SimpleNamespace
    assert kw['tr_solver'] == 'exact' and kw['tr_options'] == {}
    x = list(initial)
    stationary = STOP_AFTER_SEED is not None and [v.hex() for v in x[:6]] != STOP_AFTER_SEED
    count = 2 if stationary else 18
    for index in range(count):
        residual = fun(x)
        matrix = kw['jac'](x)
        assert len(residual) == len(matrix) == 7
        assert all(len(row) == 7 for row in matrix)
        assert float(residual[6]).hex() == float(0.).hex()
        assert all(float(v).hex() == float(0.).hex() for v in matrix[6])
        if index == 0:
            x = [float(Fraction(x[axis])-Fraction(residual[axis])/DIVISOR)
                 for axis in range(6)]+[x[6]]
    RETURN_DAMAGE
    return SimpleNamespace(x=x, fun=residual, grad=[0.]*7, active_mask=[0]*7,
                           cost=sum(v*v for v in residual)/2, optimality=0.,
                           nfev=count, njev=count, status=3 if stationary else 0,
                           success=stationary, message='manufactured verified seven-row transport')
"""


@pytest.fixture(scope='module')
def empirical(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    return _empirical.__wrapped__(tmp_path_factory)


@pytest.fixture(scope='module')
def latest(tmp_path_factory: pytest.TempPathFactory, empirical: dict[str, Any]) -> dict[str, Any]:
    return _latest.__wrapped__(tmp_path_factory, empirical)


def _request(tmp_path: Path, basis: dict[str, Any], *, continuation: dict[str, str] | None = None,
             stop_after_seed: list[str] | None = None, failure: str = '',
             return_damage: str = '', capped: bool = False) -> Path:
    """Use the real admission and explicitly inspect every seven-row solver seam."""
    tmp_path.mkdir(exist_ok=True)
    if not capped:
        path = _epoch_request(tmp_path, basis, failure=failure)
        old_solver, divisor = _STRESS_SOLVER, 1000
    else:
        path = _continuation_request(tmp_path, basis, continuation=continuation,
                                     stop_after_seed=stop_after_seed)
        old_solver, divisor = _CAP_SOLVER, 8000
    request = cli._read(path)
    request['method'] = METHOD
    if continuation is not None:
        request['continuation'] = continuation
    factory = Path(request['native_factory']['path'])
    source = factory.read_text()
    assert source.endswith(old_solver)
    padding = _PADDED_SOLVER.replace('DIVISOR', str(divisor)).replace('RETURN_DAMAGE', return_damage or 'pass')
    factory.write_text(source[:-len(old_solver)] + '\nSTOP_AFTER_SEED = ' + repr(stop_after_seed) + '\n' + padding)
    request['native_factory']['sha256'] = cli._digest(factory)
    put(path, request)
    return path


@pytest.fixture(scope='module')
def padded_chain(tmp_path_factory: pytest.TempPathFactory, latest: dict[str, Any]) -> dict[str, Any]:
    root = tmp_path_factory.mktemp('synthetic-padded-exact-campaign').resolve()
    seed = latest['raw']['rows'][latest['raw']['verification']['returned_repeat_id']]
    campaign = root / 'campaign'
    path = _request(root, latest['basis'], continuation=latest['record'], stop_after_seed=seed['parameters_hex'], capped=True)
    request = cli._read(path)
    request['output'] = str(campaign / 'block-000001' / 'episode')
    put(path, request)
    began = time.monotonic()
    actual = subprocess.run([sys.executable, '-I', '-B', '-m', maintained.MODULE,
                             'orbit-campaign', str(path), str(campaign)],
                            capture_output=True, text=True, timeout=1500.)
    (root / 'campaign-process.stdout.log').write_text(actual.stdout)
    (root / 'campaign-process.stderr.log').write_text(actual.stderr)
    put(root / 'campaign-process.json', {'exit_code': actual.returncode, 'elapsed_s': time.monotonic()-began,
                                        'command': actual.args})
    assert actual.returncode == 0, actual.stdout + '\n' + actual.stderr
    assert cli._read(campaign / 'campaign-outcome.json')['blocks'] == 2
    return {'latest': latest, 'root': root, 'campaign': campaign, 'path': path, 'process': actual}


def test_actual_cold_old_to_padded_to_padded_chain_preserves_source_methods_and_anchor(
    padded_chain: dict[str, Any],
) -> None:
    latest = padded_chain['latest']
    campaign = padded_chain['campaign']
    previous_raw, previous_bundle = latest['raw'], latest['bundle']
    previous_report = latest['report']
    assert previous_raw['solver_settings']['tr_solver'] == 'lsmr'
    assert len(previous_raw['optimizer']['fun']) == 6
    previous_seed = previous_raw['rows'][previous_raw['verification']['returned_repeat_id']]
    for number in (1, 2):
        directory = campaign / f'block-{number:06d}'
        bundle = cli._read(directory / 'bundle.json')
        request = cli._read(directory / 'request.json')
        raw = cli._read(directory / 'episode/orbit-result.json')
        audited = cli._read(directory / 'episode/orbit-audit.json')
        proof = bundle['provenance']['continuation_source']
        expected_source_method = entry.EPOCH_SPAN_METHOD if number == 1 else METHOD
        assert request['method'] == bundle['method'] == raw['method'] == audited['method'] == METHOD
        assert previous_bundle['method'] == previous_raw['method'] == proof['research_eligibility']['method'] == expected_source_method
        assert proof['research_eligibility'] == previous_report
        assert proof['result_sha256'] == sha256(cli._bytes(previous_raw)).hexdigest()
        assert proof['bundle_sha256'] == sha256(cli._bytes(previous_bundle)).hexdigest()
        assert bundle['seed'] == previous_seed
        assert proof['anchor_seed'] == latest['bundle']['seed']
        assert proof['seed_row_sha256'] == sha256(cli._bytes(previous_seed)).hexdigest()
        assert proof['phase_hex'] == previous_report['returned_phase_hex']
        assert raw['rows'][0]['final_state_si'] == previous_seed['final_state_si']
        assert raw['rows'][0]['final_mass_kg'] == previous_seed['final_mass_kg']
        assert raw['seed_parameters_hex'][:6] == previous_seed['parameters_hex']
        assert raw['seed_parameters_hex'][-1] == (0.).hex()
        assert raw['solver_settings'] == producer.solver_settings(METHOD)
        assert raw['solver_settings']['tr_solver'] == 'exact' and raw['solver_settings']['tr_options'] == {}
        assert len(raw['optimizer']['fun']) == 7 and raw['optimizer']['fun'][6].hex() == (0.).hex()
        assert raw['optimizer']['fun'][:6] == raw['observations'][raw['selected_row_id']]['scaled_residual']
        assert all(len(observation['scaled_residual']) == 6 for observation in raw['observations'])
        assert all(len(batch['matrix']) == 6 and all(len(row) == 7 for row in batch['matrix']) for batch in raw['jacobians'])
        assert audited['passed'] and audited['complete'] and audited['timely']
        report = checker.check_continuation(bundle, raw)
        assert report == producer.research_continuation(bundle, raw)
        assert report['eligible'] is (number == 1)
        assert report['reason'] == (None if number == 1 else 'not-solver-limit')
        assert raw['native_evaluations'] <= 239 and raw['attempted_arcs'] == raw['completed_arcs'] <= 717
        assert raw['objective_requests'] == (18 if number == 1 else 2)
        assert raw['nominal_closure'] is False and raw['tighter_closure'] is None
        assert raw['scientific_acceptance'] is raw['model_adopted'] is False
        assert bundle['provenance']['restart_capsule_sha256'] == latest['bundle']['provenance']['restart_capsule_sha256']
        assert bundle['provenance']['locality_basis'] == latest['bundle']['provenance']['locality_basis']
        assert raw['preparation_deadline_s'] <= maintained._deadline(request['start_s'], 120.)
        assert raw['deadline_s'] <= maintained._deadline(request['start_s'], 1320.)
        previous_raw, previous_bundle, previous_report = raw, bundle, report
        previous_seed = raw['rows'][raw['verification']['returned_repeat_id']]
    assert not (campaign / 'block-000003').exists()
    put(padded_chain['root'] / 'cold-paths.json', {
        'schema': 'ariadna-e29-padded-exact-cold-paths-v1', 'source_capsule': latest['record'],
        'campaign_root': str(campaign), 'process_stdout': str(padded_chain['root'] / 'campaign-process.stdout.log'),
        'process_stderr': str(padded_chain['root'] / 'campaign-process.stderr.log'),
        'process': str(padded_chain['root'] / 'campaign-process.json')})
    Path('/private/tmp/ariadna-e29-padded-exact-cold-paths-20261216.txt').write_text(str(padded_chain['root'] / 'cold-paths.json') + '\n')


@pytest.mark.parametrize('failure', ['', 'native', 'finalizer', 'collection-deadline'])
def test_actual_cold_padded_full239_717_and_retained_partial(
    tmp_path: Path, latest: dict[str, Any], failure: str,
) -> None:
    path = _request(tmp_path, latest['basis'], continuation=latest['record'], failure=failure)
    request = cli._read(path)
    actual = invoke(path)
    output = Path(request['output'])
    raw = cli._read(output / entry.FILES['orbit-native'])
    audited = cli._read(output / entry.FILES['orbit-audit'])
    end = cli._read(output / 'episode-completion.json')
    assert raw['method'] == audited['method'] == METHOD, _failure(actual, output)
    assert raw['numerical_policy'] == producer.span_policy(method=entry.EPOCH_SPAN_METHOD)
    assert raw['solver_settings'] == producer.solver_settings(METHOD)
    assert audited['passed'] and audited['timely'] and audited['qualification_only']
    seed = latest['raw']['rows'][latest['raw']['verification']['returned_repeat_id']]
    assert raw['rows'][0]['parameters_hex'] == seed['parameters_hex']
    assert raw['rows'][0]['final_state_si'] == seed['final_state_si']
    assert raw['preparation_deadline_s'] <= maintained._deadline(request['start_s'], 120.)
    assert raw['deadline_s'] <= maintained._deadline(request['start_s'], 1320.)
    assert end['deadline_s'] <= maintained._deadline(request['start_s'], 1500.)
    assert raw['scientific_acceptance'] is raw['model_adopted'] is raw['closure_candidate'] is False
    if failure == 'native':
        assert raw['native_evaluations'] == 3 and raw['attempted_arcs'] == 8 and raw['completed_arcs'] == 7
    else:
        assert raw['native_evaluations'] == 239 and raw['attempted_arcs'] == raw['completed_arcs'] == 717
        assert raw['objective_requests'] == len(raw['jacobians']) == 18
        assert len(raw['optimizer']['fun']) == 7 and raw['optimizer']['fun'][6].hex() == (0.).hex()
    if not failure:
        assert actual.returncode == 0, _failure(actual, output)
        assert raw['status'] == 'completed' and audited['complete'] and end['passed']
        assert raw['nominal_closure'] is raw['tighter_closure'] is True
        assert raw['numerical_agreement'] is False and len(raw['boundary_agreement']) == 4
        assert raw['boundary_agreement'][-1]['position_m'] == 11.
    else:
        assert actual.returncode == 2, _failure(actual, output)
        assert raw['status'] == 'partial-failed' and not audited['complete'] and not end['passed']
        assert raw['first_error'] and end['first_error']
    entry._data_budget(output)
    Path('/private/tmp/ariadna-e29-padded-exact-cold-' + (failure or 'complete') + '-path.txt').write_text(str(output) + '\n')


@pytest.mark.parametrize('damage', ["residual = residual[:6]", "residual = list(residual); residual[6] = -0.",
                                    "residual = list(residual); residual[6] = 1."])
def test_actual_cold_invalid_padded_return_is_retained_and_failed(
    tmp_path: Path, latest: dict[str, Any], damage: str,
) -> None:
    path = _request(tmp_path, latest['basis'], continuation=latest['record'], return_damage=damage)
    actual = invoke(path)
    output = Path(cli._read(path)['output'])
    raw = cli._read(output / entry.FILES['orbit-native'])
    end = cli._read(output / 'episode-completion.json')
    assert actual.returncode == 2, _failure(actual, output)
    assert raw['method'] == METHOD and raw['status'] == 'partial-failed'
    assert raw['first_error'] and not end['passed'] and end['first_error']
    assert raw['optimizer'] is not None
    assert raw['scientific_acceptance'] is raw['model_adopted'] is False
    if '[:6]' in damage:
        assert len(raw['optimizer']['fun']) == 6
    else:
        assert len(raw['optimizer']['fun']) == 7
        if '-0.' in damage:
            assert raw['optimizer']['fun'][6].hex() == (-0.).hex()
        else:
            assert raw['optimizer']['fun'][6] == 1.


@pytest.mark.parametrize('method', [entry.METHOD, entry.SPAN_METHOD, entry.LOCALITY_METHOD,
                                   'native-trf-exact-epoch-span-v1', METHOD + '-changed'])
def test_legacy_or_unknown_continuation_request_refuses_before_factory(
    tmp_path: Path, latest: dict[str, Any], method: str,
) -> None:
    path = _request(tmp_path, latest['basis'], continuation=latest['record'])
    request = cli._read(path)
    request['method'] = method
    factory = Path(request['native_factory']['path'])
    marker = tmp_path / 'factory-was-imported'
    factory.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\nraise AssertionError('forbidden factory')\n")
    request['native_factory']['sha256'] = cli._digest(factory)
    put(path, request)
    actual = invoke(path)
    assert actual.returncode == 2 and not marker.exists() and not Path(request['output']).exists()


@pytest.mark.parametrize('role', ['episode/request.json', 'episode/bundle.json',
                                 'episode/episode/orbit-result.json', 'episode/episode/orbit-audit.json'])
def test_original_source_method_disagreement_refuses_before_factory(
    tmp_path: Path, latest: dict[str, Any], role: str,
) -> None:
    members = deepcopy(latest['members'])
    value = json.loads(members[role])
    value['method'] = METHOD
    members[role] = cli._bytes(value)
    record = _close(tmp_path / 'reidentified.zip', members, schema='ariadna-e29-epoch-span-fit-closed-evidence-v1')
    path = _request(tmp_path, latest['basis'], continuation=record)
    with pytest.raises(ValueError, match='original source method joins'):
        entry.load_bundle(path)
    assert not Path(cli._read(path)['output']).exists()


def test_reverse_padded_to_old_transition_refuses_original_complete_parent(
    tmp_path: Path, padded_chain: dict[str, Any],
) -> None:
    source = padded_chain['campaign'] / 'block-000001.zip'
    path = _request(tmp_path, padded_chain['latest']['basis'], continuation={'path': str(source), 'sha256': cli._digest(source)})
    request = cli._read(path)
    request['method'] = entry.EPOCH_SPAN_METHOD
    put(path, request)
    with pytest.raises(ValueError, match='continuation method and data profile'):
        entry.load_bundle(path)
    assert not Path(request['output']).exists()


def test_coherent_signalled_failed_parent_without_return_refuses_before_factory(
    tmp_path: Path, latest: dict[str, Any],
) -> None:
    members = deepcopy(latest['members'])
    prefix = 'episode/episode/'
    for role in list(members):
        if role in (prefix + 'orbit-result.json', prefix + 'orbit-native-completion.json', prefix + 'orbit-native-parent.json') or role.startswith(prefix + 'orbit-audit'):
            del members[role]
    end = json.loads(members[prefix + 'episode-completion.json'])
    phase = end['phases'][0]
    phase = {key: value for key, value in phase.items() if key not in ('finished_s', 'completion_sha256', 'report_sha256')}
    phase['process'] = {**phase['process'], 'exit_code': -15}
    error = 'ValueError: E29 handled preflight child exit'
    end.update(status='failed', passed=False, first_error=error, phases=[phase])
    members[prefix + 'episode-completion.json'] = members['episode/entry-call.json'] = cli._bytes(end)
    members['episode/entry.stdout.log'] = cli._bytes(end)
    members[prefix + 'orbit-native.stdout.log'] = b''
    owner = json.loads(members['episode/owner-completion.json'])
    owner.pop('entry_exit_code')
    owner.update(schema='ariadna-e29-campaign-block-owner-v1', entry_call_succeeded=False,
                 first_error='ValueError: E29 campaign block process failed: ' + error)
    members['episode/owner-completion.json'] = cli._bytes(owner)
    record = _close(tmp_path / 'signalled-failed-parent.zip', members,
                    schema='ariadna-e29-campaign-block-closed-evidence-v1')
    path = _request(tmp_path, latest['basis'], continuation=record)
    request = cli._read(path)
    factory = Path(request['native_factory']['path'])
    marker = tmp_path / 'factory-was-imported'
    factory.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\nraise AssertionError('forbidden factory')\n")
    request['native_factory']['sha256'] = cli._digest(factory)
    put(path, request)
    began = time.monotonic()
    actual = invoke(path)
    (tmp_path / 'outer-process.stdout.log').write_text(actual.stdout)
    (tmp_path / 'outer-process.stderr.log').write_text(actual.stderr)
    put(tmp_path / 'outer-process.json', {'exit_code': actual.returncode, 'command': actual.args,
                                        'elapsed_s': time.monotonic()-began})
    output = Path(request['output'])
    assert actual.returncode == 2, _failure(actual, output)
    assert not marker.exists() and not (output / entry.ADMISSION).exists()
    assert not (output / 'orbit-audit-claim.json').exists()
    # The saved parent is refused in load_bundle, before solve can create a raw
    # result or snapshots. The actual failed phase receipt is the evidence.
    assert not (output / entry.FILES['orbit-native']).exists() and not (output / 'snapshots').exists()
    receipt = cli._read(output / 'orbit-native-completion.json')
    assert receipt['schema'] == 'ariadna-e29-phase-v1' and receipt['phase'] == 'orbit-native'
    assert receipt['passed'] is False and receipt['report_sha256'] is None
    assert receipt['first_error'] == "KeyError: 'episode/episode/orbit-result.json'"
    assert receipt['request_sha256'] == sha256(path.read_bytes()).hexdigest()
    assert cli._read(output / 'orbit-native.stdout.log') == receipt
    end = cli._read(output / 'episode-completion.json')
    assert end['status'] == 'failed' and end['passed'] is False and end['first_error']
    assert end['request_sha256'] == receipt['request_sha256']
    assert len(end['phases']) == 1 and end['phases'][0]['phase'] == 'orbit-native'
    assert end['phases'][0]['process']['exit_code'] == 2


def test_actual_cold_padded_parent_deadline_is_smaller_only_and_preserves_error(
    tmp_path: Path, latest: dict[str, Any],
) -> None:
    path = _request(tmp_path, latest['basis'], continuation=latest['record'])
    output = Path(cli._read(path)['output'])
    script = ('import json,sys\nfrom pathlib import Path\n'
              'from space_nav import research_orbit_cli as entry\n'
              'result=entry.run_episode(Path(sys.argv[1]),Path(sys.argv[2]),'
              "limits={'orbit-native':.2,'orbit-audit':.2,'total':1.})\n"
              'print(json.dumps(result));raise SystemExit(0 if result["passed"] else 2)\n')
    actual = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(path), str(output)],
                            capture_output=True, text=True, timeout=30.)
    assert actual.returncode == 2, _failure(actual, output)
    end = cli._read(output / 'episode-completion.json')
    assert not end['passed'] and end['first_error']
    assert not (output / 'orbit-audit-claim.json').exists()


def test_padded_request_requires_explicit_continuation_before_factory(
    tmp_path: Path, latest: dict[str, Any],
) -> None:
    path = _request(tmp_path, latest['basis'], continuation=latest['record'])
    request = cli._read(path)
    del request['continuation']
    put(path, request)
    with pytest.raises(ValueError, match='padded exact requires explicit continuation'):
        entry._request(path)
    assert not Path(request['output']).exists()


def test_fixed_caps_and_method_constants_match_producer_and_checker() -> None:
    assert entry.PADDED_EXACT_EPOCH_SPAN_METHOD == producer.PADDED_EXACT_EPOCH_SPAN_METHOD == METHOD
    assert entry.EPOCH_SPAN_METHODS == producer.EPOCH_SPAN_METHODS
    assert maintained._orbit_caps(METHOD) == {'orbit-native': 1320., 'orbit-audit': 60., 'total': 1500.}
    with pytest.raises(ValueError):
        maintained._orbit_caps('native-trf-exact-epoch-span-v1')

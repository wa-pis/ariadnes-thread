"""E29 qualifies the actual isolated entry on manufactured, closed data only."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import signal
import subprocess
import sys
import time
import tomllib
from typing import Any

import pytest
from space_nav import research_native_closure_cli as maintained
from space_nav import research_orbit_cli as entry
from space_nav import research_sensitivity_cli as cli

from _e29_archives import _ORIGINAL_TOML, _R1_TOML, closed_evidence, metadata, request_for


@pytest.fixture(scope='module')
def evidence(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, str], dict[str, bytes], dict[str, str]]:
    return closed_evidence(tmp_path_factory.mktemp('synthetic-e29-closed').resolve())


def _read(path: Path) -> dict[str, Any]:
    return cli._read(path)


def _update(path: Path, value: dict[str, Any]) -> None:
    path.write_bytes(cli._bytes(value))


def _invoke(path: Path) -> subprocess.CompletedProcess[str]:
    request = _read(path)
    return subprocess.run([sys.executable, '-I', '-B', '-m', maintained.MODULE,
                           'orbit-run', str(path), request['output']],
                          capture_output=True, text=True, timeout=1500)


def _failure(actual: subprocess.CompletedProcess[str], output: Path) -> str:
    errors = [actual.stderr]
    for path in sorted(output.glob('*completion.json')):
        value = _read(path)
        errors.append(path.name+': '+str(value.get('first_error')))
    errors.extend(path.read_text()[-2000:] for path in output.glob('*.stderr.log'))
    return '\n'.join(errors)



def test_distinct_scenario_bytes_preserve_the_same_artificial_mission(
    tmp_path: Path, evidence: Any,
) -> None:
    path = request_for(tmp_path, evidence)
    reference = _read(Path(_read(path)['references']['r1']['path']))
    prior = metadata()[0]
    assert _ORIGINAL_TOML != _R1_TOML
    assert _ORIGINAL_TOML.splitlines()[1:] == _R1_TOML.splitlines()[1:]
    assert tomllib.loads(_ORIGINAL_TOML) == tomllib.loads(_R1_TOML) == prior['scenario']
    assert sha256(_ORIGINAL_TOML.encode()).hexdigest() == prior['scenario_sha256']
    assert sha256(_R1_TOML.encode()).hexdigest() == reference['provenance']['manifest']['scenario_sha256']
    assert reference['provenance']['manifest']['scenario_sha256'] != prior['scenario_sha256']
    assert entry.load_bundle(path)['goal']['semi_major_axis_m'] == 1000.



@pytest.mark.parametrize('snapshot', ['top', 'provenance', 'run'])
@pytest.mark.parametrize('damage', ['missing-identity', 'missing-map', 'non-map', 'missing-fixture',
                                    'missing-template', 'malformed', 'fixture', 'template', 'swapped'])
def test_reidentified_scenario_identity_damage_refuses_before_factory(
    tmp_path: Path, evidence: Any, snapshot: str, damage: str,
) -> None:
    path = request_for(tmp_path, evidence)
    request = _read(path)
    record = request['references']['r1']
    source = Path(record['path'])
    reference = _read(source)
    selected = {'top': reference, 'provenance': reference['provenance'],
                'run': reference['runs'][0]['provenance']}[snapshot]
    files = selected['identity']['file_sha256']
    fixture, template = 'examples/r1_m2_reserve_reference.toml', 'examples/m3_feasible_mission.toml'
    if damage == 'missing-identity':
        selected.pop('identity')
    elif damage == 'missing-map':
        selected['identity'].pop('file_sha256')
    elif damage == 'non-map':
        selected['identity']['file_sha256'] = []
    elif damage == 'missing-fixture':
        files.pop(fixture)
    elif damage == 'missing-template':
        files.pop(template)
    elif damage == 'malformed':
        files[fixture] = 'Z'*64
    elif damage == 'fixture':
        files[fixture] = '0'*64
    elif damage == 'template':
        files[template] = '0'*64
    elif damage == 'swapped':
        files[fixture], files[template] = files[template], files[fixture]
    _update(source, reference)
    record['sha256'] = cli._digest(source)
    factory = Path(request['native_factory']['path'])
    factory.write_text('raise AssertionError("identity refusal must precede factory import")\n')
    request['native_factory']['sha256'] = cli._digest(factory)
    _update(path, request)
    with pytest.raises((ValueError, KeyError)):
        entry.load_bundle(path)
    assert not Path(request['output']).exists()


@pytest.mark.parametrize('snapshot', ['provenance', 'run'])
def test_cold_role_refusal_preserves_first_error_before_scientific_work(
    tmp_path: Path, evidence: Any, snapshot: str,
) -> None:
    path = request_for(tmp_path, evidence)
    request = _read(path)
    record = request['references']['r1']
    reference = _read(Path(record['path']))
    selected = reference['provenance'] if snapshot == 'provenance' else reference['runs'][0]['provenance']
    # Matching damage in a manifest and its own identity must still fail the top-level join.
    selected['manifest']['scenario_sha256'] = '0'*64
    selected['identity']['file_sha256']['examples/r1_m2_reserve_reference.toml'] = '0'*64
    _update(Path(record['path']), reference)
    record['sha256'] = cli._digest(Path(record['path']))
    sentinel = tmp_path/'factory-imported'
    factory = Path(request['native_factory']['path'])
    factory.write_text('from pathlib import Path\nPath('+repr(str(sentinel))+').touch()\n')
    request['native_factory']['sha256'] = cli._digest(factory)
    _update(path, request)
    actual = _invoke(path)
    output = Path(request['output'])
    assert actual.returncode == 2, _failure(actual, output)
    child = _read(output/'orbit-native-completion.json')
    assert child['first_error'] == 'ValueError: E26 R1 scenario role identity differs'
    assert child['passed'] is False and child['report_sha256'] is None
    assert json.loads(actual.stdout)['passed'] is False
    assert not sentinel.exists()
    assert not any((output/name).exists() for name in (
        'snapshots', entry.ADMISSION, entry.FILES['orbit-native'],
        'orbit-audit-claim.json', entry.FILES['orbit-audit']))


@pytest.mark.parametrize('snapshot', ['provenance', 'run'])
def test_reidentified_manifest_cannot_use_template_instead_of_fixture(
    tmp_path: Path, evidence: Any, snapshot: str,
) -> None:
    path = request_for(tmp_path, evidence)
    request = _read(path)
    record = request['references']['r1']
    reference = _read(Path(record['path']))
    selected = reference['provenance'] if snapshot == 'provenance' else reference['runs'][0]['provenance']
    selected['manifest']['scenario_sha256'] = metadata()[0]['scenario_sha256']
    _update(Path(record['path']), reference)
    record['sha256'] = cli._digest(Path(record['path']))
    _update(path, request)
    with pytest.raises(ValueError, match='R1 fixture scenario digest'):
        entry.load_bundle(path)


def test_actual_closed_admission_binds_goal_without_importing_evaluator(
    tmp_path: Path, evidence: Any,
) -> None:
    path = request_for(tmp_path, evidence)
    request = _read(path)
    factory = Path(request['native_factory']['path'])
    factory.write_text('raise AssertionError("must not import during admission")\n')
    request['native_factory']['sha256'] = cli._digest(factory)
    _update(path, request)
    bundle = entry.load_bundle(path)
    assert bundle['schema'] == 'ariadna-e29-input-v1'
    assert bundle['seed']['id'] == 126
    assert bundle['goal']['body_state_si'] == [-1000., 0., 0., 0., -1., 0.]
    assert bundle['goal']['semi_major_axis_m'] == 1000.
    assert bundle['provenance']['data_profile'] == 'synthetic-qualification'
    assert bundle['provenance']['qualification_only'] is True
    assert Fraction(bundle['provenance']['preparation_deadline_s'])-Fraction(request['start_s']) <= 120


def test_cold_admission_is_independent_of_new_producer_import(tmp_path: Path, evidence: Any) -> None:
    path = request_for(tmp_path, evidence)
    code = '''import importlib.abc
import sys
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'space_nav.research_orbit_closure':
            raise ImportError('manufactured absent producer')
sys.meta_path.insert(0,Block())
from pathlib import Path
from space_nav.research_orbit_cli import load_bundle
value = load_bundle(Path(sys.argv[1]))
assert value['seed']['id'] == 126
assert 'space_nav.research_orbit_closure' not in sys.modules
print('admission passed')
'''
    actual = subprocess.run([sys.executable, '-I', '-B', '-c', code, str(path)],
                            capture_output=True, text=True, timeout=30)
    assert actual.returncode == 0, actual.stdout+actual.stderr
    assert actual.stdout.strip() == 'admission passed'


def test_real_cold_entry_uses_actual_seven_variable_solver_and_independent_audit(
    tmp_path: Path, evidence: Any,
) -> None:
    path = request_for(tmp_path, evidence)
    request = _read(path)
    reference = _read(Path(request['references']['r1']['path']))
    assert reference['provenance']['manifest']['scenario_sha256'] != metadata()[0]['scenario_sha256']
    actual = _invoke(path)
    output = Path(request['output'])
    assert actual.returncode == 0, _failure(actual, output)
    receipt = json.loads(actual.stdout)
    assert receipt['passed'] is True and receipt['qualification_only'] is True
    assert [row['phase'] for row in receipt['phases']] == list(entry.PHASES)
    raw, checked = _read(output/entry.FILES['orbit-native']), _read(output/entry.FILES['orbit-audit'])
    assert raw['schema'] == 'ariadna-e29-native-result-v1' and raw['status'] == 'completed'
    assert checked['schema'] == 'ariadna-e29-audit-v1' and checked['passed'] is True
    assert raw['qualification_only'] is checked['qualification_only'] is True
    assert len(raw['optimizer']['x']) == 7
    assert raw['native_evaluations'] <= 239 and raw['attempted_arcs'] <= 717
    assert raw['solver_calls'] == 1 and raw['objective_requests'] <= 18
    assert not raw['scientific_acceptance'] and not raw['continuous_safety_verified']
    assert len(raw['initializer']['visits']) >= 4096
    entry._data_budget(output)
    snapshots = sorted((output/'snapshots').glob('*.json'))
    assert snapshots
    assert all(_read(p)['schema'] == 'ariadna-e29-checkpoint-v1' for p in snapshots)
    assert not (output/'episode-veto.json').exists()


@pytest.mark.parametrize('damage', ['method', 'extra', 'profile', 'output', 'deadline', 'factory', 'source', 'scipy',
                                    'capsule-role', 'reference-role', 'retained-pin', 'native-qualification'])
def test_request_refuses_bad_admission_before_factory(
    tmp_path: Path, evidence: Any, damage: str,
) -> None:
    path = request_for(tmp_path, evidence)
    request = _read(path)
    if damage == 'method':
        request['method'] = 'native-trf-central-continuation-v1'
    elif damage == 'extra':
        request['solver_restart'] = 1
    elif damage == 'profile':
        request['data_profile'] = True
    elif damage == 'output':
        request['output'] = 'relative'
    elif damage == 'deadline':
        request['deadline_s'] = request['start_s']+1501
    elif damage == 'factory':
        request['native_factory']['sha256'] = '0'*64
    elif damage == 'source':
        request['source_sha256'] = {}
    elif damage == 'scipy':
        request['scipy_source_sha256'] = {}
    elif damage == 'capsule-role':
        request['capsules']['seed'] = request['capsules'].pop('e27')
    elif damage == 'reference-role':
        request['references'].pop('boundary')
    elif damage == 'retained-pin':
        request['data_profile'] = 'retained'
    elif damage == 'native-qualification':
        request['native_factory']['path'] = str(Path(maintained.__file__).with_name('research_sensitivity_native.py'))
    _update(path, request)
    with pytest.raises((ValueError, KeyError)):
        entry._request(path)
    assert not Path(request['output']).is_dir() if damage != 'output' else True


@pytest.mark.parametrize('damage', ['kernel', 'scenario', 'candidate', 'epoch', 'body', 'stored-body', 'orbit',
                                    'radius', 'gm', 'target', 'nonfinite'])
def test_reidentified_reference_damage_faces_semantic_joins(
    tmp_path: Path, evidence: Any, damage: str,
) -> None:
    path = request_for(tmp_path, evidence)
    request = _read(path)
    role = 'boundary' if damage in ('stored-body', 'orbit', 'radius', 'gm', 'target') else 'r1'
    record = request['references'][role]
    source = Path(record['path'])
    value = _read(source)
    if damage == 'kernel':
        value['runs'][0]['provenance']['manifest']['spice']['kernels'] = ['wrong-kernel']
    elif damage == 'scenario':
        value['normalized_scenario']['limits'] = {'seed': 999}
    elif damage == 'candidate':
        value['runs'][0]['selected']['candidate_id'] = 'different'
    elif damage == 'epoch':
        value['runs'][0]['endpoints']['arrival']['body_state']['epoch_tdb_s'] += 1
    elif damage == 'body':
        value['runs'][0]['endpoints']['arrival']['body_state']['body'] = 'Sun'
    elif damage == 'stored-body':
        value['rows'][1]['stored_body']['position_m'][0] += 1
    elif damage == 'orbit':
        value['rows'][1]['orbit']['eccentricity'] = .1
    elif damage == 'radius':
        value['rows'][1]['shape_radius_m'] = 900.
    elif damage == 'gm':
        value['rows'][1]['gm_m3_s2'] = 10.
    elif damage == 'target':
        value['rows'][1]['stored_endpoint']['position_m'][0] += 1
    elif damage == 'nonfinite':
        source.write_text('{"bad":1e999}')
    if damage != 'nonfinite':
        _update(source, value)
    request['references'][role]['sha256'] = cli._digest(source)
    _update(path, request)
    with pytest.raises((ValueError, KeyError)):
        entry.load_bundle(path)


def test_audit_admission_does_not_reset_or_reapply_expired_native_preparation(
    tmp_path: Path, evidence: Any,
) -> None:
    path = request_for(tmp_path, evidence)
    request = _read(path)
    request['start_s'] = time.monotonic()-121.
    request['deadline_s'] = maintained._deadline(request['start_s'],1500.)
    _update(path, request)
    with pytest.raises(TimeoutError):
        entry.load_bundle(path)
    bundle = entry.load_bundle(path, audit_deadline_s=time.monotonic()+10.)
    assert bundle['provenance']['campaign_start_s'] == request['start_s']
    assert bundle['provenance']['preparation_deadline_s'] < time.monotonic()


def test_qualification_factory_requires_explicit_marker_and_preserves_laziness(
    tmp_path: Path, evidence: Any,
) -> None:
    path = request_for(tmp_path, evidence)
    request = _read(path)
    factory = Path(request['native_factory']['path'])
    factory.write_text('def prepare_trial(inputs, deadline_s):\n    return None\n')
    request['native_factory']['sha256'] = cli._digest(factory)
    _update(path, request)
    entry.load_bundle(path)
    with pytest.raises(ValueError, match='qualification-only'):
        entry._factory(request)


def test_compact_checkpoint_retains_changed_records_without_full_history() -> None:
    value = {'status': 'partial-failed', 'rows': [{'id': i} for i in range(239)],
             'observations': [{'source_row_id': i} for i in range(239)],
             'jacobians': [{'id': i} for i in range(18)],
             'initializer': {'status': 'completed', 'visits': [{'id': i} for i in range(8192)]}}
    frozen = deepcopy(value)
    snap = entry._checkpoint(value, 999)
    assert snap['rows_count'] == 239 and snap['rows_last'] == {'id': 238}
    assert snap['observations_last'] == {'source_row_id': 238}
    assert snap['initializer']['visits_count'] == 8192
    assert snap['initializer']['visits_last'] == {'id': 8191}
    assert len(cli._bytes(snap)) < 1024
    assert value == frozen


def test_data_budget_refuses_large_and_symlinked_evidence(tmp_path: Path) -> None:
    path = tmp_path/'log'
    with path.open('wb') as stream:
        stream.truncate(entry.EXTRA_BYTES+1)
    with pytest.raises(ValueError, match='byte ceiling'):
        entry._data_budget(tmp_path)
    path.unlink()
    (tmp_path/'link').symlink_to(tmp_path/'missing')
    with pytest.raises(ValueError, match='symlink'):
        entry._data_budget(tmp_path)


def test_parent_limits_only_reduce_and_alarm_is_restored(tmp_path: Path) -> None:
    before = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    with pytest.raises(ValueError, match='smaller'):
        entry.run_episode(tmp_path/'missing', tmp_path/'out', limits={'total':1501.})
    assert signal.getsignal(signal.SIGALRM) == before[0]
    assert signal.getitimer(signal.ITIMER_REAL)[0] == before[1][0]


_STRESS_SOLVER = '''
def qualification_solver(fun, initial, **kw):
    from fractions import Fraction
    from types import SimpleNamespace
    x = list(initial)
    for index in range(18):
        residual = fun(x)
        kw['jac'](x)
        if index == 0:
            x = [float(Fraction(a)-Fraction(b)/1000) for a,b in zip(x[:6],residual)]+[x[6]]
    return SimpleNamespace(x=x, fun=residual, grad=[0.]*7, active_mask=[0]*7,
                           cost=sum(v*v for v in residual)/2, optimality=0.,
                           nfev=18, njev=18, status=0, success=False,
                           message='manufactured exact full-volume qualification')
'''


def test_actual_cold_maximum239_evaluations717_arcs_and18_batches(
    tmp_path: Path, evidence: Any,
) -> None:
    path = request_for(tmp_path, evidence)
    request = _read(path)
    factory = Path(request['native_factory']['path'])
    with factory.open('a') as stream:
        stream.write(_STRESS_SOLVER)
    request['native_factory']['sha256'] = cli._digest(factory)
    _update(path, request)
    actual = _invoke(path)
    output = Path(request['output'])
    assert actual.returncode == 0, _failure(actual, output)
    receipt = json.loads(actual.stdout)
    raw, checked = _read(output/entry.FILES['orbit-native']), _read(output/entry.FILES['orbit-audit'])
    assert receipt['passed'] is True and checked['passed'] is True
    assert raw['native_evaluations'] == 239 and raw['attempted_arcs'] == raw['completed_arcs'] == 717
    assert raw['objective_requests'] == len(raw['jacobians']) == 18
    assert raw['nominal_closure'] is raw['tighter_closure'] is True
    assert raw['qualification_only'] is True
    assert not raw['scientific_acceptance'] and not raw['model_adopted']
    assert all(value is not None for value in raw['verification'].values())
    entry._data_budget(output)
    assert sum(p.stat().st_size for p in (output/'snapshots').glob('*.json')) < entry.SNAPSHOT_BYTES


def test_actual_native_failure_retains_first_error_and_partial_arcs(tmp_path: Path, evidence: Any) -> None:
    path = request_for(tmp_path, evidence, fail='native')
    request = _read(path)
    reference = _read(Path(request['references']['r1']['path']))
    assert reference['provenance']['manifest']['scenario_sha256'] != metadata()[0]['scenario_sha256']
    actual = _invoke(path)
    output = Path(request['output'])
    assert actual.returncode == 2
    raw = _read(output/entry.FILES['orbit-native'])
    assert raw['status'] == 'partial-failed'
    assert 'manufactured second-arc failure' in raw['first_error']
    assert raw['rows'][2]['attempted_arcs'] == 2 and raw['rows'][2]['completed_arcs'] == 1
    assert raw['native_evaluations'] == 3
    assert not raw['closure_candidate']
    assert _read(output/'episode-completion.json')['passed'] is False


def test_actual_parent_short_deadline_stops_before_audit_and_restores_alarm(
    tmp_path: Path, evidence: Any,
) -> None:
    path = request_for(tmp_path, evidence, fail='stall-prepare')
    request = _read(path)
    output = Path(request['output'])
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    result = entry.run_episode(path, output, limits={'orbit-native':.2, 'orbit-audit':.2, 'total':1.})
    assert result['passed'] is False
    assert len(result['phases']) == 1
    assert not (output/'orbit-audit-claim.json').exists()
    assert signal.getsignal(signal.SIGALRM) == previous[0]
    assert signal.getitimer(signal.ITIMER_REAL)[0] == previous[1][0]


def _padding(path: Path, size: int) -> None:
    with path.open('wb') as stream:
        stream.truncate(size)


@pytest.mark.parametrize('remaining', [8191, 8192])
def test_guard_log_chunk_is_preflighted_before_any_bytes(tmp_path: Path, remaining: int) -> None:
    _padding(tmp_path/'padding.bin', entry.EXTRA_BYTES-entry.META_BYTES-remaining)
    log = tmp_path/'native.stderr.log'
    log.touch()
    writer = entry._Logs(tmp_path)
    if remaining < 8192:
        with pytest.raises(ValueError, match='prospective'):
            writer.write(log, b'a'*8192)
        assert log.stat().st_size == 0
    else:
        writer.write(log, b'a'*8192)
        assert log.stat().st_size == 8192
    entry._data_budget(tmp_path)
    entry._write_evidence(tmp_path/'orbit-native-completion.json', {'passed': False, 'first_error': 'retained'})
    assert _read(tmp_path/'orbit-native-completion.json')['first_error'] == 'retained'


def test_guard_result_payload_exact_remaining_and_next_refusal(tmp_path: Path) -> None:
    value = {'status': 'partial-failed', 'first_error': 'original'}
    size = len(cli._bytes(value))
    _padding(tmp_path/'padding.bin', entry.EXTRA_BYTES-entry.META_BYTES-size)
    entry._write_evidence(tmp_path/'orbit-result.json', value)
    assert _read(tmp_path/'orbit-result.json') == value
    with pytest.raises(ValueError, match='prospective'):
        entry._write_evidence(tmp_path/'too-much.json', {})
    assert not (tmp_path/'too-much.json').exists()
    assert _read(tmp_path/'orbit-result.json')['first_error'] == 'original'
    entry._write_evidence(tmp_path/'episode-completion.json', {'passed': False, 'first_error': 'byte refusal'})
    entry._data_budget(tmp_path)


@pytest.mark.parametrize('extra', [0, 1])
def test_guard_snapshot_namespace_preflights_atomic_publication(tmp_path: Path, extra: int) -> None:
    snapshots = tmp_path/'snapshots'
    snapshots.mkdir()
    value = {'schema': 'ariadna-e29-checkpoint-v1', 'sequence': 0}
    size = len(cli._bytes(value))
    # Multiple bounded sparse files represent an almost exhausted namespace.
    left = entry.SNAPSHOT_BYTES-size+extra
    index = 0
    while left:
        part = min(left, entry.EXTRA_BYTES)
        _padding(snapshots/f'prior{index}.json', part)
        index += 1
        left -= part
    path = snapshots/'000000.json'
    if extra:
        with pytest.raises(ValueError, match='prospective'):
            entry._write_evidence(path, value)
        assert not path.exists() and not path.with_suffix('.pending').exists()
    else:
        entry._write_evidence(path, value)
        assert _read(path) == value
        entry._data_budget(tmp_path)


def test_guard_concurrent_parent_chunks_share_one_remaining_allowance(tmp_path: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor
    _padding(tmp_path/'padding.bin', entry.EXTRA_BYTES-entry.META_BYTES-16383)
    paths = [tmp_path/'phase.stdout.log', tmp_path/'phase.stderr.log']
    for path in paths:
        path.touch()

    def write(path: Path) -> bool:
        try:
            entry._Logs(tmp_path).write(path, b'x'*8192)
        except ValueError:
            return False
        return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(write, paths))
    assert sorted(outcomes) == [False, True]
    assert sum(path.stat().st_size for path in paths) == 8192
    entry._data_budget(tmp_path)


def test_guard_metadata_has_a_separate_bounded_reserve(tmp_path: Path) -> None:
    value = {'passed': False, 'first_error': 'budget'}
    size = len(cli._bytes(value))
    _padding(tmp_path/'old-completion.json', entry.META_BYTES-size)
    entry._write_evidence(tmp_path/'episode-completion.json', value)
    with pytest.raises(ValueError, match='metadata prospective'):
        entry._write_evidence(tmp_path/'episode-veto.json', value)
    assert not (tmp_path/'episode-veto.json').exists()
    entry._data_budget(tmp_path)



def _preparation_request(tmp_path: Path, *, remaining_s: float = 30.) -> tuple[Path, dict[str, Any]]:
    """Protocol-only data: no retained archive, initializer, evaluator or solver."""
    start = time.monotonic()-120.+remaining_s
    request = {'method': entry.METHOD, 'start_s': start, 'deadline_s': maintained._deadline(start, 1500.),
               'output': str(tmp_path/'e29'), 'source_sha256': {'manufactured-source': 'a'*64},
               'data_profile': 'synthetic-qualification'}
    path = tmp_path/'protocol-request.json'
    _update(path, request)
    return path, request


def _admission_record(request: dict[str, Any], pin: str, phase_start: float) -> dict[str, Any]:
    return {'schema': 'ariadna-e29-admission-v1', 'phase': 'orbit-native',
            'request_sha256': pin, 'source_sha256': request['source_sha256'], 'bundle_sha256': 'b'*64,
            'campaign_start_s': request['start_s'], 'start_s': phase_start, 'finished_s': time.monotonic(),
            'preparation_deadline_s': min(maintained._deadline(request['start_s'],120.), request['deadline_s']),
            'deadline_s': min(maintained._deadline(request['start_s'],1320.), request['deadline_s']),
            'episode_deadline_s': request['deadline_s'], 'qualification_only': True}


def test_preparation_child_installs_original_alarm_before_blocking_source_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path, request = _preparation_request(tmp_path, remaining_s=.1)
    calls: list[object] = []

    def read(path: Path, *, verify_sources: bool = True) -> dict[str, Any]:
        calls.append(verify_sources)
        return request

    def blocking_hash(request: dict[str, Any]) -> None:
        calls.append(signal.getitimer(signal.ITIMER_REAL)[0])
        time.sleep(2.)

    monkeypatch.setattr(entry, '_request', read)
    monkeypatch.setattr(entry, '_sources', blocking_hash)
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    began = time.monotonic()
    with pytest.raises(TimeoutError):
        entry.run_phase('orbit-native', path, Path(request['output']))
    # Guarded method selection is followed by an identity-bound reread.
    assert calls[:2] == [False, False] and len(calls) == 3 and 0 < calls[2] <= .1
    assert time.monotonic()-began < 1.
    assert not Path(request['output']).exists()
    assert signal.getsignal(signal.SIGALRM) == previous[0]
    assert signal.getitimer(signal.ITIMER_REAL) == previous[1]


def test_preparation_parent_keeps_original_alarm_across_worker_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path, request = _preparation_request(tmp_path, remaining_s=.15)
    observed: list[float] = []
    monkeypatch.setattr(entry, '_request', lambda *args, **kwargs: request)
    monkeypatch.setattr(entry, '_sources', lambda request: None)
    # Protocol-only metadata must not spend the worker-start alarm on durable fsync.
    # Keep the actual watchdog and original preparation deadline untouched.
    monkeypatch.setattr(entry, '_write_evidence', _update)

    def blocked_start(command: Any, stdout: Path, stderr: Path, deadline_s: float,
                      logs: Any, *, deadline_provider: Any) -> dict[str, Any]:
        observed.extend((signal.getitimer(signal.ITIMER_REAL)[0], deadline_provider()))
        assert deadline_provider() < deadline_s
        time.sleep(2.)
        raise AssertionError('original preparation alarm did not interrupt startup')

    monkeypatch.setattr(cli, '_watch_worker', blocked_start)
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    result = entry.run_episode(path, Path(request['output']))
    assert result['passed'] is False and 'TimeoutError' in result['first_error']
    assert len(result['phases']) == 1 and result['phases'][0]['process'] is None
    assert 0 < observed[0] <= .15
    assert observed[1] == maintained._deadline(request['start_s'],120.)
    assert not (Path(request['output'])/'orbit-audit-claim.json').exists()
    assert signal.getsignal(signal.SIGALRM) == previous[0]
    assert signal.getitimer(signal.ITIMER_REAL) == previous[1]


def test_preparation_ready_receipt_atomically_releases_only_the_original_native_window(
    tmp_path: Path,
) -> None:
    from space_nav.research_sensitivity_derived import _episode_watchdog
    path, request = _preparation_request(tmp_path)
    output = Path(request['output'])
    output.mkdir()
    start = time.monotonic()
    pin = cli._digest(path)
    native_deadline = min(start+100., maintained._deadline(request['start_s'],1320.))
    preparation_deadline = maintained._deadline(request['start_s'],120.)
    provider = entry._native_admission_deadline(request, pin, output, start, native_deadline)
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    with _episode_watchdog(preparation_deadline):
        assert provider() == preparation_deadline
        assert signal.getitimer(signal.ITIMER_REAL)[0] <= 30.
        entry._write_evidence(output/entry.ADMISSION, _admission_record(request, pin, start))
        assert not (output/entry.ADMISSION).with_suffix('.pending').exists()
        assert provider() == native_deadline
        assert 90. < signal.getitimer(signal.ITIMER_REAL)[0] <= 100.
        assert provider() == native_deadline  # No new native clock at the second poll.
    assert signal.getsignal(signal.SIGALRM) == previous[0]
    assert signal.getitimer(signal.ITIMER_REAL) == previous[1]


@pytest.mark.parametrize('damage', ['request', 'source', 'profile', 'schema', 'late', 'reset', 'future', 'extra'])
def test_preparation_ready_receipt_cannot_extend_alarm_on_bad_or_late_admission(
    tmp_path: Path, damage: str,
) -> None:
    from space_nav.research_sensitivity_derived import _episode_watchdog
    path, request = _preparation_request(tmp_path)
    output = Path(request['output'])
    output.mkdir()
    start, pin = time.monotonic(), cli._digest(path)
    record = _admission_record(request, pin, start)
    if damage == 'request':
        record['request_sha256'] = '0'*64
    elif damage == 'source':
        record['source_sha256'] = {}
    elif damage == 'profile':
        record['qualification_only'] = False
    elif damage == 'schema':
        record['schema'] = 'ariadna-e26-phase-v1'
    elif damage == 'late':
        record['finished_s'] = record['preparation_deadline_s']
    elif damage == 'reset':
        record['preparation_deadline_s'] = start+120.
    elif damage == 'future':
        record['finished_s'] = start+1.
    else:
        record['reset_clock'] = True
    entry._write_evidence(output/entry.ADMISSION, record)
    prep = maintained._deadline(request['start_s'],120.)
    provider = entry._native_admission_deadline(request, pin, output, start, start+100.)
    with _episode_watchdog(prep):
        before = signal.getitimer(signal.ITIMER_REAL)[0]
        with pytest.raises(ValueError):
            provider()
        assert 0 < signal.getitimer(signal.ITIMER_REAL)[0] <= before <= 30.


def test_preparation_original_cutoff_refuses_even_an_already_published_marker(tmp_path: Path) -> None:
    path, request = _preparation_request(tmp_path, remaining_s=-.01)
    output = Path(request['output'])
    output.mkdir()
    phase_start = request['start_s']+1.
    record = _admission_record(request, cli._digest(path), phase_start)
    record['finished_s'] = record['preparation_deadline_s']-.001
    entry._write_evidence(output/entry.ADMISSION, record)
    provider = entry._native_admission_deadline(request, cli._digest(path), output, phase_start,
                                               request['deadline_s'])
    with pytest.raises(TimeoutError):
        provider()
    assert signal.getitimer(signal.ITIMER_REAL)[0] == 0.


def test_preparation_failed_child_admission_retains_first_error_without_ready_signal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path, request = _preparation_request(tmp_path)
    output = Path(request['output'])
    output.mkdir()
    entry._write_evidence(output/'episode-claim.json', {'schema': 'ariadna-e29-episode-claim-v1',
        'request_sha256': cli._digest(path), 'output': request['output']})
    monkeypatch.setattr(entry, '_request', lambda *args, **kwargs: request)
    monkeypatch.setattr(entry, '_sources', lambda request: None)

    def refuse(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise ValueError('manufactured admission failure')

    monkeypatch.setattr(entry, 'load_bundle', refuse)
    monkeypatch.setattr(entry, '_factory', lambda request: pytest.fail('must not prepare evaluator'))
    result = entry.run_phase('orbit-native', path, output)
    assert result['passed'] is False and result['first_error'] == 'ValueError: manufactured admission failure'
    assert _read(output/'orbit-native-completion.json') == result
    assert not (output/entry.ADMISSION).exists() and not (output/'snapshots').exists()



@pytest.mark.parametrize('stall_initializer', [False, True])
def test_preparation_ready_signal_follows_initializer_and_callable_factory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stall_initializer: bool,
) -> None:
    # This is a protocol seam test, not optimizer/initializer qualification.
    from space_nav import research_orbit_closure as producer
    path, request = _preparation_request(tmp_path, remaining_s=.1 if stall_initializer else 5.)
    output = Path(request['output'])
    output.mkdir()
    entry._write_evidence(output/'episode-claim.json', {'schema': 'ariadna-e29-episode-claim-v1',
        'request_sha256': cli._digest(path), 'output': request['output']})
    bundle = {'manufactured': 'protocol boundary only'}
    history: list[str] = []
    monkeypatch.setattr(entry, '_request', lambda *args, **kwargs: request)
    monkeypatch.setattr(entry, '_sources', lambda request: None)
    monkeypatch.setattr(entry, 'load_bundle', lambda *args, **kwargs: bundle)

    def prepare(inputs: Any, deadline_s: float) -> tuple[Any, Any]:
        history.append('factory-ready')
        assert not (output/entry.ADMISSION).exists()
        assert 0 < signal.getitimer(signal.ITIMER_REAL)[0] <= 5.
        return lambda *args: None, lambda *args: None

    def solve(bundle: Any, *, factory: Any, **kwargs: Any) -> dict[str, Any]:
        history.append('initializer')
        assert not (output/entry.ADMISSION).exists()
        assert 0 < signal.getitimer(signal.ITIMER_REAL)[0] <= 5.
        if stall_initializer:
            time.sleep(2.)
            pytest.fail('original preparation alarm must interrupt initializer')
        factory({}, maintained._deadline(request['start_s'],120.))
        history.append('ready-signal')
        record = _read(output/entry.ADMISSION)
        assert record['bundle_sha256'] == sha256(cli._bytes(bundle)).hexdigest()
        assert record['finished_s'] < record['preparation_deadline_s']
        assert signal.getitimer(signal.ITIMER_REAL)[0] > 1000.
        return {'qualification_only': True, 'manufactured_protocol_only': True}

    monkeypatch.setattr(entry, '_factory', lambda request: prepare)
    monkeypatch.setattr(producer, 'solve', solve)
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    result = entry.run_phase('orbit-native', path, output)
    if stall_initializer:
        assert result['passed'] is False and 'TimeoutError' in result['first_error']
        assert history == ['initializer'] and not (output/entry.ADMISSION).exists()
    else:
        assert result['passed'] is True
        assert history == ['initializer','factory-ready','ready-signal']
        entry._data_budget(output)
    assert signal.getsignal(signal.SIGALRM) == previous[0]
    assert signal.getitimer(signal.ITIMER_REAL) == previous[1]



def _lsmr_admission_request(tmp_path: Path) -> Path:
    """Manufacture request pins only, without archive admission or scientific execution."""
    from space_nav import research_sensitivity_archive as archive
    identities = {}
    for role in ('original', 'e27', 'r1', 'boundary', 'factory'):
        path = tmp_path/(role+'.json')
        path.write_text('{"manufactured_request_only":true}\n')
        identities[role] = {'path': str(path), 'sha256': cli._digest(path)}
    start = time.monotonic()
    request = {'schema': 'ariadna-e29-request-v1', 'method': 'native-trf-lsmr-free-mars-phase-v1',
               'data_profile': 'synthetic-qualification',
               'capsules': {role: identities[role] for role in ('original','e27')},
               'references': {role: identities[role] for role in ('r1','boundary')},
               'native_factory': identities['factory'], 'source_sha256': archive._sources(),
               'scipy_source_sha256': entry._scipy_sources(), 'output': str(tmp_path/'e29'),
               'start_s': start, 'deadline_s': maintained._deadline(start,1500.)}
    path = tmp_path/'lsmr-request.json'
    _update(path, request)
    return path


def test_lsmr_admission_exact_method_seven_source_files_and_unchanged_protocol(tmp_path: Path) -> None:
    path = _lsmr_admission_request(tmp_path)
    before = path.read_bytes()
    request = entry._request(path)
    sources = request['scipy_source_sha256']
    expected = maintained._scipy_sources()
    distribution = entry.importlib.metadata.distribution('scipy')
    for name in ('scipy/optimize/_optimize.py','scipy/sparse/linalg/_isolve/lsmr.py',
                 'scipy/sparse/linalg/_interface.py'):
        source = Path(distribution.locate_file(name)).resolve()
        expected[str(source)] = cli._digest(source)
    assert entry.METHOD == request['method'] == 'native-trf-lsmr-free-mars-phase-v1'
    assert sources == expected and len(sources) == 7
    assert {Path(name).name for name in sources} == {
        'least_squares.py','trf.py','common.py','_differentiable_functions.py','_optimize.py','lsmr.py','_interface.py'}
    assert path.read_bytes() == before and not Path(request['output']).exists()
    assert entry.CAPS == {'orbit-native':1320.,'orbit-audit':60.,'total':1500.}
    assert entry.EXTRA_BYTES == 16*1024*1024 and entry.SNAPSHOT_BYTES == 256*1024*1024
    assert entry.PHASES == ('orbit-native','orbit-audit')


@pytest.mark.parametrize('damage', ['old-exact-method','missing-lsmr','missing-interface',
                                    'drifting-lsmr','drifting-interface','extra-source'])
def test_lsmr_admission_refuses_old_method_missing_or_drifting_source_pin(
    tmp_path: Path, damage: str,
) -> None:
    path = _lsmr_admission_request(tmp_path)
    request = _read(path)
    if damage == 'old-exact-method':
        request['method'] = 'native-trf-free-mars-phase-v1'
    elif damage == 'extra-source':
        request['scipy_source_sha256']['/manufactured/unexpected.py'] = '0'*64
    else:
        name = 'lsmr.py' if damage.endswith('lsmr') else '_interface.py'
        key = next(key for key in request['scipy_source_sha256'] if Path(key).name == name)
        if damage.startswith('missing'):
            request['scipy_source_sha256'].pop(key)
        else:
            request['scipy_source_sha256'][key] = '0'*64
    _update(path, request)
    with pytest.raises(ValueError, match='schema/method|installed solver sources'):
        entry._request(path)
    assert not Path(request['output']).exists()


@pytest.mark.parametrize('name', ['lsmr.py','_interface.py'])
def test_lsmr_admission_refuses_changed_installed_file_without_loading_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str,
) -> None:
    path = _lsmr_admission_request(tmp_path)
    request = _read(path)
    changed = next(key for key in request['scipy_source_sha256'] if Path(key).name == name)
    digest = cli._digest

    def drift(source: Path) -> str:
        return '0'*64 if str(source) == changed else digest(source)

    monkeypatch.setattr(cli, '_digest', drift)
    with pytest.raises(ValueError, match='installed solver sources'):
        entry._request(path)
    assert not Path(request['output']).exists()


def test_admitted_child_can_finish_after_its_preparation_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Advance only the monotonic clock after readiness; run the real watchdog."""
    from space_nav import research_orbit_closure as producer
    path, request = _preparation_request(tmp_path, remaining_s=120.)
    output = Path(request['output'])
    output.mkdir()
    entry._write_evidence(output/'episode-claim.json', {'schema': 'ariadna-e29-episode-claim-v1',
        'request_sha256': cli._digest(path), 'output': request['output']})
    real_clock = time.monotonic
    advanced_s = [0.]
    monkeypatch.setattr(time, 'monotonic', lambda: real_clock()+advanced_s[0])
    monkeypatch.setattr(entry, '_request', lambda *args, **kwargs: request)
    monkeypatch.setattr(entry, '_sources', lambda request: None)
    monkeypatch.setattr(entry, 'load_bundle', lambda *args, **kwargs: {'manufactured': True})
    monkeypatch.setattr(entry, '_factory', lambda request: lambda *args: (lambda *a: None, lambda *a: None))

    def solve(bundle: Any, *, factory: Any, **kwargs: Any) -> dict[str, Any]:
        factory({}, maintained._deadline(request['start_s'],120.))
        assert (output/entry.ADMISSION).exists()
        advanced_s[0] = 121.
        assert time.monotonic() > request['start_s']+120.
        assert time.monotonic() < kwargs['deadline_s']
        return {'qualification_only': True, 'manufactured_protocol_only': True}

    monkeypatch.setattr(producer, 'solve', solve)
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    result = entry.run_phase('orbit-native', path, output)
    assert result['passed'] is True and result['first_error'] is None
    assert result['finished_s'] > request['start_s']+120.
    assert result['finished_s'] < result['deadline_s']
    assert _read(output/'orbit-native-completion.json') == result
    assert signal.getsignal(signal.SIGALRM) == previous[0]
    assert signal.getitimer(signal.ITIMER_REAL) == previous[1]


def test_admitted_parent_can_finish_both_phases_after_its_preparation_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise the actual parent loop and receipt joins with protocol-only workers."""
    path, request = _preparation_request(tmp_path, remaining_s=120.)
    output = Path(request['output'])
    pin = cli._digest(path)
    real_clock = time.monotonic
    advanced_s = [0.]
    monkeypatch.setattr(time, 'monotonic', lambda: real_clock()+advanced_s[0])
    monkeypatch.setattr(entry, '_request', lambda *args, **kwargs: request)
    monkeypatch.setattr(entry, '_sources', lambda request: None)

    def worker(command: Any, stdout: Path, stderr: Path, deadline_s: float,
               logs: Any, *, deadline_provider: Any = None) -> dict[str, Any]:
        phase = command[-3]
        start = time.monotonic()
        if phase == 'orbit-native':
            assert deadline_provider() == maintained._deadline(request['start_s'],120.)
            entry._write_evidence(output/entry.ADMISSION, _admission_record(request, pin, start))
            assert deadline_provider() == deadline_s
            advanced_s[0] = 121.
            assert deadline_provider() == deadline_s
            raw = {'schema': 'ariadna-e29-native-result-v1', 'status': 'completed',
                   'first_error': None, 'qualification_only': True}
        else:
            assert phase == 'orbit-audit' and deadline_provider is None
            entry._previous(request, pin, output, start)
            raw = {'schema': 'ariadna-e29-audit-v1', 'passed': True, 'qualification_only': True}
        entry._write_evidence(output/entry.FILES[phase], raw)
        entry._write_evidence(output/(phase+'-claim.json'), {'schema': 'ariadna-e29-claim-v1',
            'phase': phase, 'request_sha256': pin, 'start_s': start, 'deadline_s': deadline_s})
        receipt = {'schema': 'ariadna-e29-phase-v1', 'phase': phase, 'passed': True,
                   'first_error': None, 'request_sha256': pin,
                   'report_sha256': cli._digest(output/entry.FILES[phase]), 'start_s': start,
                   'finished_s': time.monotonic(), 'deadline_s': deadline_s,
                   'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256'],
                   'qualification_only': True}
        entry._write_evidence(output/(phase+'-completion.json'), receipt)
        stdout.write_bytes(cli._bytes(receipt))
        return {'exit_code': 0, 'elapsed_s': time.monotonic()-start}

    monkeypatch.setattr(cli, '_watch_worker', worker)
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    result = entry.run_episode(path, output)
    assert result['passed'] is True and result['first_error'] is None
    assert [record['phase'] for record in result['phases']] == list(entry.PHASES)
    assert result['finished_s'] > request['start_s']+120.
    assert result['finished_s'] < result['deadline_s']
    assert _read(output/'episode-completion.json') == result
    assert signal.getsignal(signal.SIGALRM) == previous[0]
    assert signal.getitimer(signal.ITIMER_REAL) == previous[1]


@pytest.mark.parametrize('parent', [False, True])
def test_preparation_watchdog_precedes_even_a_blocked_request_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, parent: bool,
) -> None:
    """Shorten the preparation duration only; no request is successfully read."""
    original_deadline = maintained._deadline
    monkeypatch.setattr(maintained, '_deadline',
                        lambda start, duration: original_deadline(start, .1 if duration == 120. else duration))
    observed: list[float] = []

    def blocked_request(*args: Any, **kwargs: Any) -> dict[str, Any]:
        observed.append(signal.getitimer(signal.ITIMER_REAL)[0])
        time.sleep(2.)
        pytest.fail('initial preparation alarm must interrupt the first request read')

    monkeypatch.setattr(entry, '_request', blocked_request)
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        if parent:
            entry.run_episode(tmp_path/'unread', tmp_path/'unused')
        else:
            entry.run_phase('orbit-native', tmp_path/'unread', tmp_path/'unused')
    assert 0 < observed[0] <= .1
    assert time.monotonic()-started < 1.
    assert not (tmp_path/'unused').exists()
    assert signal.getsignal(signal.SIGALRM) == previous[0]
    assert signal.getitimer(signal.ITIMER_REAL) == previous[1]

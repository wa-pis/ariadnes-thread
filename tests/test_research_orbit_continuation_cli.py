"""ADR0398 cold serial continuation admits latest returns, never a new anchor."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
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
from test_research_orbit_epoch_span_cli import empirical as _empirical, _request as _epoch_request
from test_research_orbit_locality_cli import invoke, put
from test_research_orbit_restart import _close, _members
from test_research_orbit_span_cli import _failure

@pytest.fixture(scope='module')
def empirical(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    return _empirical.__wrapped__(tmp_path_factory)


_CAP_SOLVER = """
def qualification_solver(fun, initial, **kw):
    from fractions import Fraction
    from types import SimpleNamespace
    x = list(initial)
    stationary = STOP_AFTER_SEED is not None and [v.hex() for v in x[:6]] != STOP_AFTER_SEED
    count = 2 if stationary else 18
    for index in range(count):
        residual = fun(x)
        kw['jac'](x)
        if index == 0:
            x = [float(Fraction(a)-Fraction(b)/8000) for a,b in zip(x[:6],residual)]+[x[6]]
    return SimpleNamespace(x=x, fun=residual, grad=[0.]*7, active_mask=[0]*7,
                           cost=sum(v*v for v in residual)/2, optimality=0.,
                           nfev=count, njev=count, status=3 if stationary else 0,
                           success=stationary, message='manufactured genuine capped or stationary return')
"""


def _request(tmp_path: Path, basis: dict[str, Any], *, continuation: dict[str, str] | None = None,
             stop_after_seed: list[str] | None = None) -> Path:
    tmp_path.mkdir(exist_ok=True)
    path = _epoch_request(tmp_path, basis)
    request = cli._read(path)
    if continuation is not None:
        request['continuation'] = continuation
    factory = Path(request['native_factory']['path'])
    source = factory.read_text()
    # The span fixture inspects one fixed output snapshot. A reusable campaign
    # relocates each output, so retain only the globally affine evaluator source.
    source = 'qualification_only = True\n' + source[source.index('import time\nSEED ='):]
    assert source.endswith(_STRESS_SOLVER)
    source = source[:-len(_STRESS_SOLVER)] + '\nSTOP_AFTER_SEED = ' + repr(stop_after_seed) + '\n' + _CAP_SOLVER
    factory.write_text(source)
    request['native_factory']['sha256'] = cli._digest(factory)
    put(path, request)
    return path


def _closed_members(path: Path, bundle: dict[str, Any], actual: subprocess.CompletedProcess[str],
                    ) -> dict[str, bytes]:
    members = _members(path, bundle, actual)
    members['episode/bundle.json'] = members.pop('saved-audit/bundle.json')
    members.pop('saved-audit/audit.json')
    owner = json.loads(members['episode/owner-completion.json'])
    owner.update(schema='ariadna-e29-epoch-span-owner-v1', first_error=None)
    members['episode/owner-completion.json'] = cli._bytes(owner)
    return members


@pytest.fixture(scope='module')
def latest(tmp_path_factory: pytest.TempPathFactory, empirical: dict[str, Any]) -> dict[str, Any]:
    root = tmp_path_factory.mktemp('synthetic-e29-latest-return').resolve()
    path = _request(root, empirical)
    request = cli._read(path)
    bundle = entry.load_bundle(path)
    actual = invoke(path)
    output = Path(request['output'])
    assert actual.returncode == 0, _failure(actual, output)
    raw = cli._read(output / entry.FILES['orbit-native'])
    report = producer.research_continuation(bundle, raw)
    assert checker.check_continuation(bundle, raw) == report and report['eligible']
    assert raw['objective_requests'] == 18 and raw['optimizer']['status'] == 0
    assert raw['native_evaluations'] == 238 and raw['attempted_arcs'] == raw['completed_arcs'] == 714
    assert not raw['nominal_closure'] and raw['tighter_closure'] is None
    assert raw['progress']['joint_progress_passed'] is raw['progress']['command_progress_passed'] is False
    members = _closed_members(path, bundle, actual)
    record = _close(root / 'manufactured-0397.zip', members,
                    schema='ariadna-e29-epoch-span-fit-closed-evidence-v1')
    Path('/private/tmp/ariadna-e29-continuation-artificial-source-path.txt').write_text(record['path'] + '\n')
    return {'basis': empirical, 'path': path, 'bundle': bundle, 'raw': raw,
            'members': members, 'record': record, 'report': report}


def test_actual_cold_campaign_chains_distinct_latest_seeds_and_stops_at_stationarity(
    tmp_path: Path, latest: dict[str, Any],
) -> None:
    first_seed = latest['raw']['rows'][latest['raw']['verification']['returned_repeat_id']]
    campaign = tmp_path / 'campaign'
    path = _request(tmp_path, latest['basis'], continuation=latest['record'],
                    stop_after_seed=first_seed['parameters_hex'])
    request = cli._read(path)
    request['output'] = str(campaign / 'block-000001' / 'episode')
    put(path, request)
    started = time.monotonic()
    actual = subprocess.run([sys.executable, '-I', '-B', '-m', maintained.MODULE,
                             'orbit-campaign', str(path), str(campaign)],
                            capture_output=True, text=True, timeout=1500.)
    (tmp_path / 'campaign-process.stdout.log').write_text(actual.stdout)
    (tmp_path / 'campaign-process.stderr.log').write_text(actual.stderr)
    put(tmp_path / 'campaign-process.json', {'exit_code': actual.returncode,
        'elapsed_s': time.monotonic()-started, 'command': actual.args})
    assert actual.returncode == 0, actual.stdout + '\n' + actual.stderr
    blocks = sorted(path for path in campaign.glob('block-*') if path.is_dir())
    assert len(blocks) == 2, actual.stdout + '\n' + actual.stderr
    previous = first_seed
    phases = []
    for index, block in enumerate(blocks):
        bundle = cli._read(block / 'bundle.json')
        raw = cli._read(block / 'episode' / entry.FILES['orbit-native'])
        checked = cli._read(block / 'episode' / entry.FILES['orbit-audit'])
        proof = bundle['provenance']['continuation_source']
        assert bundle['seed'] == previous
        assert proof['anchor_seed'] == latest['bundle']['seed']
        assert proof['seed_row_sha256'] == sha256(cli._bytes(previous)).hexdigest()
        assert proof['research_eligibility']['eligible'] is True
        assert raw['rows'][0]['final_state_si'] == previous['final_state_si']
        assert raw['rows'][0]['final_mass_kg'] == previous['final_mass_kg']
        assert raw['seed_parameters_hex'][:6] == previous['parameters_hex']
        assert raw['seed_parameters_hex'][-1] == (0.).hex()
        assert raw['provenance']['restart_capsule_sha256'] == latest['bundle']['provenance']['restart_capsule_sha256']
        assert raw['provenance']['locality_basis'] == latest['bundle']['provenance']['locality_basis']
        assert checked['passed'] and checked['complete'] and checked['timely']
        assert not raw['nominal_closure'] and raw['tighter_closure'] is None
        assert raw['scientific_acceptance'] is raw['model_adopted'] is False
        assert raw['preparation_deadline_s'] <= maintained._deadline(bundle['provenance']['campaign_start_s'], 120.)
        assert raw['native_evaluations'] <= 239 and raw['completed_arcs'] <= 717
        report = checker.check_continuation(bundle, raw)
        assert report == producer.research_continuation(bundle, raw)
        assert report['eligible'] is (index == 0)
        assert report['reason'] == (None if index == 0 else 'not-solver-limit')
        phases.append((proof['phase_hex'], raw['phase0_hex']))
        previous = raw['rows'][raw['verification']['returned_repeat_id']]
        assert previous['parameters_hex'] != bundle['seed']['parameters_hex']
    assert phases[0][0] == latest['report']['returned_phase_hex']
    assert all(0 <= float.fromhex(a) < 7 and 0 <= float.fromhex(b) < 7 for a, b in phases)
    assert Fraction(latest['report']['reduction_fraction']) > 0
    stationary_source = {'path': str(campaign / 'block-000002.zip'),
                         'sha256': cli._digest(campaign / 'block-000002.zip')}
    refused = _request(tmp_path / 'stationary-refusal', latest['basis'], continuation=stationary_source)
    with pytest.raises(ValueError, match='research continuation ineligible: not-solver-limit'):
        entry.load_bundle(refused)
    assert not Path(cli._read(refused)['output']).exists()
    Path('/private/tmp/ariadna-e29-continuation-cold-campaign-path.txt').write_text(str(campaign) + '\n')
    evidence = {'schema': 'ariadna-e29-continuation-cold-paths-v1',
        'source_capsule': latest['record'], 'campaign_root': str(campaign),
        'block_capsules': [str(p) for p in sorted(campaign.glob('block-*.zip'))],
        'process_stdout': str(tmp_path / 'campaign-process.stdout.log'),
        'process_stderr': str(tmp_path / 'campaign-process.stderr.log'),
        'process': str(tmp_path / 'campaign-process.json')}
    artifact = Path('/private/tmp/ariadna-0398-cold-artificial-paths-20261216.json')
    suffix = 2
    while artifact.exists():
        artifact = Path(f'/private/tmp/ariadna-0398-cold-artificial-paths-20261216-{suffix:02}.json')
        suffix += 1
    put(artifact, evidence)


@pytest.mark.parametrize('damage', [
    'schema', 'missing-bundle', 'old-role-only', 'partial', 'probe', 'unrepeated',
    'inputs', 'goal', 'policy', 'anchor', 'source', 'frozen', 'audit', 'native-receipt',
    'owner-exit', 'owner-first-error', 'owner-cleanup', 'owner-finalization',
    'owner-bundle-join', 'phase', 'declared-continuation',
])
def test_latest_closed_evidence_damage_refuses_without_factory(
    tmp_path: Path, latest: dict[str, Any], damage: str,
) -> None:
    members = deepcopy(latest['members'])
    role = 'episode/episode/orbit-result.json'
    value = json.loads(members[role])
    if damage == 'schema':
        pass
    elif damage == 'missing-bundle':
        members.pop('episode/bundle.json')
    elif damage == 'old-role-only':
        members['saved-audit/bundle.json'] = members.pop('episode/bundle.json')
    elif damage == 'partial':
        value.update(status='partial-failed', first_error='manufactured refusal')
    elif damage == 'probe':
        value['selected_row_id'] = value['jacobians'][0]['probe_ids'][0]
    elif damage == 'unrepeated':
        value['verification']['returned_repeat_id'] = None
    elif damage in ('inputs', 'goal', 'policy', 'anchor'):
        role = 'episode/bundle.json'
        value = json.loads(members[role])
        if damage == 'inputs':
            value['inputs']['initial_mass_kg'] += 1.
        elif damage == 'goal':
            value['goal']['inclination_rad'] += .1
        elif damage == 'policy':
            value['numerical_policy']['epoch_guard_ulps_hex'] = (2.).hex()
        else:
            value['provenance']['locality_basis']['source_row_sha256'] = '0' * 64
    elif damage == 'source':
        role = 'episode/request.json'
        value = json.loads(members[role])
        value['source_sha256']['/manufactured/changed-reader.py'] = '0' * 64
    elif damage == 'frozen':
        role = 'episode/frozen-after.json'
        value = json.loads(members[role])
        value['status'] = ' M changed.py'
    elif damage == 'audit':
        role = 'episode/episode/orbit-audit.json'
        value = json.loads(members[role])
        value['passed'] = False
    elif damage == 'native-receipt':
        role = 'episode/episode/orbit-native-completion.json'
        value = json.loads(members[role])
        value['report_sha256'] = '0' * 64
    elif damage in ('owner-first-error', 'owner-cleanup', 'owner-finalization', 'owner-bundle-join'):
        role = 'episode/owner-completion.json'
        value = json.loads(members[role])
        field = {'owner-first-error': 'owner_first_error', 'owner-cleanup': 'cleanup_error',
                 'owner-finalization': 'finalization_error', 'owner-bundle-join': 'bundle_join_error'}[damage]
        value[field] = 'manufactured outer owner failure'
    elif damage == 'owner-exit':
        role = 'episode/owner-completion.json'
        value = json.loads(members[role])
        value['entry_exit_code'] = 2
    elif damage == 'phase':
        value['observations'][value['verification']['returned_repeat_id']]['phase_hex'] = (1.).hex()
    else:
        role = 'episode/request.json'
        value = json.loads(members[role])
        value['continuation'] = {'path': '/synthetic/missing.zip', 'sha256': '0' * 64}
    if damage not in ('schema', 'missing-bundle', 'old-role-only'):
        members[role] = cli._bytes(value)
    record = _close(tmp_path / 'changed.zip', members,
                    schema='wrong' if damage == 'schema' else 'ariadna-e29-epoch-span-fit-closed-evidence-v1')
    request = cli._read(latest['path'])
    request['continuation'] = record
    with pytest.raises((ValueError, KeyError, TypeError)):
        entry._continuation_seed(request, latest['bundle'], time.monotonic() + 60.)
    assert not (tmp_path / 'episode').exists()


@pytest.mark.parametrize('method', [entry.METHOD, entry.SPAN_METHOD, entry.LOCALITY_METHOD])
def test_optional_continuation_is_epoch_only(tmp_path: Path, latest: dict[str, Any], method: str) -> None:
    path = _request(tmp_path, latest['basis'], continuation=latest['record'])
    request = cli._read(path)
    request['method'] = method
    put(path, request)
    with pytest.raises(ValueError):
        entry._request(path)
    assert not Path(request['output']).exists()


def test_latest_capsule_remains_in_final_source_checks(tmp_path: Path, latest: dict[str, Any]) -> None:
    record = _close(tmp_path / 'copy.zip', latest['members'],
                    schema='ariadna-e29-epoch-span-fit-closed-evidence-v1')
    request = cli._read(latest['path'])
    request['continuation'] = record
    entry._sources(request)
    Path(record['path']).write_bytes(b'changed after admission')
    with pytest.raises(ValueError, match='saved input unchanged'):
        entry._sources(request)


@pytest.mark.parametrize('damage', ['failed-call', 'invented-exit', 'first-error', 'failed-phase'])
def test_truthful_campaign_owner_requires_successful_call_and_both_observed_children(
    latest: dict[str, Any], damage: str,
) -> None:
    members = deepcopy(latest['members'])
    def read(name: str) -> dict[str, Any]:
        return json.loads(members[name])
    owner = read('episode/owner-completion.json')
    owner.pop('entry_exit_code')
    owner.update(schema='ariadna-e29-campaign-block-owner-v1', entry_call_succeeded=True)
    if damage == 'failed-call':
        owner['entry_call_succeeded'] = False
    elif damage == 'invented-exit':
        owner['entry_exit_code'] = 0
    elif damage == 'first-error':
        owner['first_error'] = 'manufactured owner error'
    else:
        role = 'episode/episode/orbit-audit-parent.json'
        changed = read(role)
        changed['process']['exit_code'] = 2
        members[role] = cli._bytes(changed)
    members['episode/owner-completion.json'] = cli._bytes(owner)
    with pytest.raises(ValueError):
        entry._restart_process(members, read, read('episode/request.json'), latest['raw'],
            sha256(members['episode/episode/orbit-result.json']).hexdigest(),
            sha256(members['episode/bundle.json']).hexdigest(), continuation=True)

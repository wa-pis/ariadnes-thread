"""Cold synthetic campaign orchestration, with independent artificial row data."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from typing import Any
import zipfile

import pytest
from space_nav import research_precision_campaign as campaign
from space_nav.research_precision_profiles import EXPLICIT_PROFILE_IDS
from space_nav.research_sensitivity_native import expected_settings
from test_research_precision_audit import _campaign, _put, _raw, _zip, _recipe

REPO = Path(campaign.__file__).resolve().parents[2]


def _reference(path: Path) -> dict[str, str]:
    return {'path': str(path), 'sha256': sha256(path.read_bytes()).hexdigest()}


def artificial_request(tmp_path: Path, *, case: str = 'success', p3: bool = False) -> Path:
    """Use independently authored checker row data and real source bytes, never dynamics."""
    directory, records, _ = _campaign(tmp_path/'independent')
    data = json.loads((directory/'input.json').read_bytes())
    rows = [deepcopy(records[index]['payload']['row']) for index in (1, 4, 8)]
    bundle, selected = data['bundle'], data['selected']
    inputs = bundle['inputs']
    inputs['flight_time_s'] = 10.
    inputs['settings'] = expected_settings()
    inputs['native']['repository'] = str(REPO)
    old_meta = json.loads((REPO/'docs/adr/experiments/0402-qualification.json').read_bytes())
    with zipfile.ZipFile(REPO/'docs/adr/experiments/0403-continuous-retained-evidence.zip') as archive:
        ancestry = json.loads(archive.read('run/science/input.json'))['inputs']['native']['prior']['source_sha256']
    inputs['native']['prior']['source_sha256'] = ancestry
    physical = {str(REPO/'src/space_nav'/name): digest for name, digest in ancestry.items()}
    inputs['native']['preflight']['physical_source_sha256'] = physical
    selected['row']['id'] = selected['row']['index'] = 7
    selected['row']['role'] = 'objective'
    current = campaign._runtime_sources(REPO)
    qualification = data['qualification']
    qualification.update(runtime_source_sha256=current,
        qualified_scipy_source_sha256=old_meta['qualified_scipy_source_sha256'],
        ancestral_runtime_source_sha256=old_meta['runtime_source_sha256'],
        numerical_source_sha256={path: digest for path, digest in current.items()
            if Path(path).name in ('research.py', 'research_propagation.py')},
        p3_qualified=p3, qualified_profile_ids=list(EXPLICIT_PROFILE_IDS if p3 else EXPLICIT_PROFILE_IDS[:3]))
    qualification['required_full']['runtime_source_sha256'] = current
    qualification['native_qualification'] = {'p3_qualified': p3, 'qualified_profile_ids': qualification['qualified_profile_ids']}
    evidence = _zip(tmp_path/'qualification-evidence.zip', {'artificial-only.json': {'qualification_only': True}})
    qualification['evidence'] = {**evidence, 'bytes': Path(evidence['path']).stat().st_size, 'members': 2}
    qpath = tmp_path/'qualification.json'
    _put(qpath, qualification)
    members: dict[str, Any] = {}
    def add(name: str, value: dict[str, Any]) -> dict[str, str]:
        members[name] = value
        return {'path': name.removeprefix('run/science/').removeprefix('run/'), 'sha256': sha256(_raw(value)).hexdigest()}
    selected_record = {'schema': 'ariadna-continuous-shooting-record-v1', 'sequence': 0,
        'kind': 'native-completed', 'previous_sha256': None, 'payload': selected}
    selected_ref = add('run/science/records/000000000000.json', selected_record)
    returned = {'selected': selected_ref, 'q_hex': selected['observation']['q_hex'],
        'raw_z_hex': selected['observation']['raw_z_hex'], 'optimizer': {'x_hex': selected['observation']['raw_z_hex']}}
    returned_record = {'schema': 'ariadna-continuous-shooting-record-v1', 'sequence': 1,
        'kind': 'optimizer-return', 'previous_sha256': selected_ref['sha256'], 'payload': returned}
    returned_ref = add('run/science/records/000000000001.json', returned_record)
    add('run/science/input.json', bundle)
    add('run/science/plan.json', {'center_q_hex': selected['observation']['q_hex']})
    source_result = {'selected': selected_ref, 'optimizer': returned_ref, 'status': 'completed',
        'first_error': None, 'qualification_only': True, 'records': 2, 'last_record_sha256': returned_ref['sha256']}
    result_ref = add('run/science/result.json', source_result)
    audit_ref = add('run/independent-audit.json', {'passed': True, 'complete': True, 'first_error': None,
        'records': 2, 'input_sha256': sha256(_raw(bundle)).hexdigest(),
        'plan_sha256': sha256(_raw(members['run/science/plan.json'])).hexdigest(), 'result_sha256': result_ref['sha256']})
    worker_ref = add('run/worker-completion.json', {'passed': True, 'first_error': None, 'pid': 2, 'parent_pid': 1,
        'producer_result': result_ref, 'independent_audit': audit_ref})
    owner = {'passed': True, 'child_exit_code': 0, 'first_error': None, 'child_pid': 2, 'pid': 1, 'worker_completion': worker_ref}
    add('run/owner-completion.json', owner)
    add('run/admission-request.json', {'source_sha256': qualification['ancestral_runtime_source_sha256'],
        'scipy_source_sha256': qualification['qualified_scipy_source_sha256']})
    continuous_ref = _zip(tmp_path/'continuous.zip', members)
    archived = deepcopy(data['saved_p0'])
    archived['settings'] = expected_settings()['tighter']
    pair_row_ref = {'path': 'row.json', 'sha256': sha256(_raw(archived)).hexdigest()}
    pair = {'process_passed': True, 'first_error': None, 'qualification_only': True, 'tighter_repeat_exact': True,
        'checkout_unchanged': True, 'pinned_bytes_verified_after': True, 'final_native_resources_verified': True,
        'parent_owner_sha256': sha256(_raw(owner)).hexdigest(), 'rows': [pair_row_ref, pair_row_ref]}
    paired_ref = _zip(tmp_path/'paired.zip', {'run/result.json': pair, 'run/row.json': archived})
    if case in ('floor', 'p3', 'noncontraction'):
        gap = 20. if case in ('floor', 'p3') else 200.
        for state in rows[2]['boundary_states_si'][1:]:
            state[0] += gap-1.
        rows[2]['final_state_si'] = deepcopy(rows[2]['boundary_states_si'][-1])
        rows[2]['residual_si'] = [a-b for a, b in zip(rows[2]['final_state_si'], inputs['target_state_si'])]
        rows[2]['scaled_residual'] = [v/s for v, s in zip(rows[2]['residual_si'], [1000.]*3+[.01]*3)]
    if p3:
        last = deepcopy(rows[2])
        last['profile'] = last['actual_profile'] = EXPLICIT_PROFILE_IDS[3]
        settings = deepcopy(_recipe(2))
        for arc, value in settings.items():
            value['relative_tolerance'] = 1e-15
            value['absolute_tolerances_si'] = [1e-7]*3+[1e-10]*3+[1e-13]
            value['initial_step_s'] /= 2
            value['maximum_step_s'] /= 2
        last['settings'] = settings
        for state in last['boundary_states_si'][1:]:
            state[0] += 1.
        last['final_state_si'] = deepcopy(last['boundary_states_si'][-1])
        last['residual_si'] = [a-b for a, b in zip(last['final_state_si'], inputs['target_state_si'])]
        last['scaled_residual'] = [v/s for v, s in zip(last['residual_si'], [1000.]*3+[.01]*3)]
        rows.append(last)
    fixture = tmp_path/'independent-evaluator.py'
    fixture.write_text('''from copy import deepcopy
import sys
qualification_only = True
ROWS = '''+repr(rows)+'''
CASE = '''+repr(case)+'''
def prepare_precision_trial(inputs, deadline_s, *, numerical_source_sha256):
    assert deadline_s == sys.float_info.max
    assert not any(name.startswith(('tudatpy','spiceypy','scipy','numpy')) for name in sys.modules)
    print('artificial prepare', file=sys.stderr, flush=True)
    if CASE == 'prepare-fail':
        raise RuntimeError('artificial preparation failure')
    calls = 0
    def evaluate(row, deadline):
        nonlocal calls
        index = calls
        calls += 1
        print('artificial evaluate '+str(index), file=sys.stderr, flush=True)
        if CASE in ('eval-fail','interrupt','bad-counter') and index == 1:
            row.update(control_attempts=1, attempted_arcs='malformed' if CASE == 'bad-counter' else 2, completed_arcs=1)
            if CASE == 'interrupt':
                raise KeyboardInterrupt('artificial interruption')
            raise RuntimeError('original artificial evaluator failure')
        profile_index = int(row['profile'].rsplit('-r', 1)[1].split('-')[0])
        payload = deepcopy(ROWS[profile_index])
        row.update(payload)
        if CASE == 'p0-mismatch' and index == 0:
            row['final_mass_kg'] += 1e-7
            row['boundary_masses_kg'][-1] = row['final_mass_kg']
        if CASE == 'repeat-mismatch' and index == 2:
            row['boundary_states_si'][1][0] += 1.
    def verify(deadline):
        print('artificial verify', file=sys.stderr, flush=True)
        if CASE == 'verify-fail':
            raise RuntimeError('artificial verification failure')
    return evaluate, verify
''')
    request = {'schema': 'ariadna-precision-campaign-request-v1', 'data_profile': 'synthetic-qualification',
        'repository': str(REPO), 'continuous_source': continuous_ref, 'paired_source': paired_ref,
        'qualification': _reference(qpath), 'synthetic_factory': _reference(fixture)}
    path = tmp_path/'request.json'
    _put(path, request)
    return path


def cold(tmp_path: Path, *, case: str = 'success', p3: bool = False) -> tuple[subprocess.CompletedProcess[bytes], Path]:
    request = artificial_request(tmp_path, case=case, p3=p3)
    output = tmp_path/'actual-cold-output'
    process = subprocess.run([sys.executable, '-I', '-B', '-m', 'space_nav.research_precision_campaign',
        str(request), '--output', str(output)], capture_output=True, timeout=30)
    return process, output


@pytest.mark.parametrize('case,termination,rows', [('success','point-consistency',5), ('floor','qualified-floor',5),
    ('noncontraction','noncontraction',5), ('p3','point-consistency',7)])
def test_actual_cold_entry_scientific_stops(tmp_path: Path, case: str, termination: str, rows: int) -> None:
    process, output = cold(tmp_path, case=case, p3=case == 'p3')
    result = json.loads((output/'result.json').read_bytes())
    assert process.returncode == 0, (result, (output/'stderr.log').read_text())
    audit = json.loads((output/'audit.json').read_bytes())
    assert audit['passed'] and audit['complete'], audit
    assert result['status'] == 'completed' and result['termination'] == termination
    assert result['counters']['evaluations_attempted'] == rows
    assert result['counters']['completed_arcs'] == 3*rows
    assert result['point_consistency_established'] is (termination == 'point-consistency')
    assert result['qualification_only'] and result['final_resources_verified'] and result['checkout_unchanged']
    assert all(result[key] is False for key in ('scientific_acceptance','model_adopted','continuous_safety_verified'))


@pytest.mark.parametrize('case,count', [('prepare-fail',0),('eval-fail',2),('interrupt',2),('bad-counter',2),
    ('verify-fail',5),('p0-mismatch',1),('repeat-mismatch',3)])
def test_actual_cold_failures_preserve_first_tail(tmp_path: Path, case: str, count: int) -> None:
    process, output = cold(tmp_path, case=case)
    result = json.loads((output/'result.json').read_bytes())
    assert process.returncode == 2 and result['status'] == 'failed' and result['first_error']
    checked = json.loads((output/'audit.json').read_bytes())
    assert checked['passed'] and not checked['complete'], checked
    assert result['counters']['evaluations_attempted'] == count and len(result['rows']) == count
    assert not result['point_consistency_established'] and result['checkout_unchanged']
    if case == 'bad-counter':
        tail = json.loads((output/result['rows'][-1]['path']).read_bytes())['payload']
        assert tail['row']['attempted_arcs'] == 'malformed'
        assert 'original artificial evaluator failure' in result['first_error']
        assert result['counters']['attempted_arcs'] is None
    assert 'Traceback' in (output/'stderr.log').read_text()


@pytest.mark.parametrize('change', ['full', 'lanes', 'cold', 'native', 'ancestry', 'p3', 'source'])
def test_incomplete_qualification_refused_before_factory(tmp_path: Path, change: str) -> None:
    path = artificial_request(tmp_path)
    request = json.loads(path.read_bytes())
    qpath = Path(request['qualification']['path'])
    value = json.loads(qpath.read_bytes())
    if change == 'full':
        value['required_full']['exit_code'] = 1
    elif change == 'lanes':
        value['lane_counts']['live'] = 0
    elif change == 'cold':
        value['checks']['cold'] = False
    elif change == 'native':
        value['native_qualification']['qualified_profile_ids'] = []
    elif change == 'ancestry':
        value['ancestral_runtime_source_sha256'][next(iter(value['ancestral_runtime_source_sha256']))] = '0'*64
    elif change == 'p3':
        value['p3_qualified'] = True
    else:
        value['runtime_source_sha256'][next(iter(value['runtime_source_sha256']))] = '0'*64
        value['required_full']['runtime_source_sha256'] = value['runtime_source_sha256']
    qpath.write_bytes(_raw(value))
    request['qualification'] = _reference(qpath)
    with pytest.raises(ValueError):
        campaign.admit(request)


def test_cold_help_is_lightweight() -> None:
    process = subprocess.run([sys.executable, '-I', '-B', '-m', 'space_nav.research_precision_campaign','--help'], capture_output=True, timeout=10)
    assert process.returncode == 0 and b'--output' in process.stdout


def test_exact_contraction_uses_unresolved_groups_without_p0_gate() -> None:
    a = {'boundary_states_si': [[0.]*6 for _ in range(4)], 'boundary_masses_kg': [2000.]*4}
    b = deepcopy(a)
    c = deepcopy(a)
    for index in range(1,4):
        b['boundary_states_si'][index][0] = 100.
        c['boundary_states_si'][index][0] = 105.
    old, new = campaign.differences(a,b), campaign.differences(b,c)
    assert not all(row['passed'] for row in old)
    assert all(row['passed'] for row in new) and campaign.contracting(old,new)
    new[0]['position_squared_fraction'] = str(Fraction(101))
    assert not campaign.contracting(old,new)


def test_actual_cold_bad_qualification_stops_before_factory(tmp_path: Path) -> None:
    path = artificial_request(tmp_path)
    request = json.loads(path.read_bytes())
    qualification = Path(request['qualification']['path'])
    value = json.loads(qualification.read_bytes())
    value['checks']['cold'] = False
    qualification.write_bytes(_raw(value))
    request['qualification'] = _reference(qualification)
    path.write_bytes(_raw(request))
    output = tmp_path/'refused-cold-output'
    process = subprocess.run([sys.executable, '-I', '-B', '-m', 'space_nav.research_precision_campaign',
        str(path), '--output', str(output)], capture_output=True, timeout=30)
    result = json.loads((output/'result.json').read_bytes())
    assert process.returncode == 2 and result['counters']['evaluations_attempted'] == 0
    assert 'complete qualification checks' in result['first_error']
    assert 'artificial prepare' not in (output/'stderr.log').read_text()
    checked = json.loads((output/'audit.json').read_bytes())
    assert checked['passed'] and not checked['complete'], checked

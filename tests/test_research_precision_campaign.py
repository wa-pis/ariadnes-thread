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
from portable_artificial_inputs import source_snapshot
from precision_test_checkout import cold_command, create_checkout

REPO = Path(campaign.__file__).resolve().parents[2]


def _reference(path: Path) -> dict[str, str]:
    return {'path': str(path), 'sha256': sha256(path.read_bytes()).hexdigest()}


def _legacy_artificial_request(tmp_path: Path, *, case: str = 'success', p3: bool = False,
                              repository: Path | None = None) -> Path:
    """Use independently authored checker row data and real source bytes, never dynamics."""
    repo = REPO if repository is None else repository
    directory, records, _ = _campaign(tmp_path/'independent')
    data = json.loads((directory/'input.json').read_bytes())
    rows = [deepcopy(records[index]['payload']['row']) for index in (1, 4, 8)]
    bundle, selected = data['bundle'], data['selected']
    inputs = bundle['inputs']
    inputs['flight_time_s'] = 10.
    inputs['settings'] = expected_settings()
    inputs['native']['repository'] = str(repo)
    with zipfile.ZipFile(REPO/'docs/adr/experiments/0403-continuous-retained-evidence.zip') as archive:
        physical_roles = json.loads(archive.read('run/science/input.json'))['inputs']['native']['prior']['source_sha256']
    # Reuse only the declared role names, never historical bytes or identities.
    current = source_snapshot(repo, [path.relative_to(repo).as_posix()
        for path in sorted((repo/'src/space_nav').glob('*.py'))])
    new_modules = {'research_precision_profiles.py', 'research_precision_campaign.py', 'research_precision_audit.py'}
    old = {name: digest for name, digest in current.items() if Path(name).name not in new_modules}
    for name in old:
        if Path(name).name in {'research.py', 'research_propagation.py', 'research_sensitivity_native.py',
                               'trajectory.py', '_owner_endpoint_run.py'}:
            old[name] = sha256(('artificial prior source '+Path(name).relative_to(repo).as_posix()).encode()).hexdigest()
    physical_paths = source_snapshot(repo, ['src/space_nav/'+name for name in physical_roles])
    physical = {name: old[name] for name in physical_paths}
    inputs['native']['prior']['source_sha256'] = {Path(name).relative_to(repo/'src/space_nav').as_posix(): digest
                                                for name, digest in physical.items()}
    inputs['native']['preflight']['physical_source_sha256'] = physical
    selected['row']['id'] = selected['row']['index'] = 7
    selected['row']['role'] = 'objective'
    qualification = data['qualification']
    qualification['artificial_provenance'] = 'fresh portable fixture; no historical machine or qualification claim'
    qualification.update(runtime_source_sha256=current,
        ancestral_runtime_source_sha256=old,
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
        'repository': str(repo), 'continuous_source': continuous_ref, 'paired_source': paired_ref,
        'qualification': _reference(qpath), 'synthetic_factory': _reference(fixture)}
    path = tmp_path/'request.json'
    _put(path, request)
    return path



def artificial_request(tmp_path: Path, *, case: str = 'success', p3: bool = False,
                       repository: Path | None = None) -> Path:
    import ast
    from space_nav.research_precision_profiles import FIXED_ORIGIN_PROFILE_IDS
    repo = REPO if repository is None else repository
    path = _legacy_artificial_request(tmp_path, case=case, p3=False, repository=repo)
    request = json.loads(path.read_bytes())
    factory = Path(request['synthetic_factory']['path'])
    parsed = ast.parse(factory.read_text())
    ssb = next(ast.literal_eval(node.value) for node in parsed.body if isinstance(node, ast.Assign)
               and any(isinstance(target, ast.Name) and target.id == 'ROWS' for target in node.targets))
    current = campaign._runtime_sources(repo)
    qpath = Path(request['qualification']['path'])
    qualification = json.loads(qpath.read_bytes())
    prior_path = tmp_path/'artificial-prior-qualification.json'
    prior = deepcopy(qualification)
    prior['artificial_provenance'] = 'fresh artificial prior; no historical machine or qualification claim'
    _put(prior_path, prior)
    qualification.update(method=campaign.TRANSLATED_METHOD, origin_mode=campaign.ORIGIN_MODE,
        prior_qualification=_reference(prior_path), prior_qualified_runtime_source_sha256=prior['runtime_source_sha256'],
        numerical_source_sha256={name: digest for name, digest in current.items()
            if Path(name).name in ('trajectory.py', 'research.py', 'research_propagation.py')},
        engineering_source_sha256={name: digest for name, digest in current.items()
            if Path(name).name == '_owner_endpoint_run.py'},
        qualified_profile_ids=list(FIXED_ORIGIN_PROFILE_IDS), p3_qualified=p3)
    qualification['native_qualification'] = {'p3_qualified': p3, 'qualified_profile_ids': list(FIXED_ORIGIN_PROFILE_IDS)}
    _put(qpath, qualification)
    saved_rows = [deepcopy(ssb[1]), deepcopy(ssb[1]), deepcopy(ssb[2]), deepcopy(ssb[2])]
    members = {}
    refs = []
    for i, row in enumerate(saved_rows):
        name = f'records/{2*i+2:012d}.json'
        members['run/science/'+name] = {'payload': {'attempt': {}, 'error': None, 'row': row}}
        refs.append({'path': name, 'sha256': sha256(_raw(members['run/science/'+name])).hexdigest()})
    saved_result = {'status': 'completed', 'first_error': None, 'rows': refs}
    result_sha = sha256(_raw(saved_result)).hexdigest()
    saved_audit = {'passed': True, 'complete': True, 'result_sha256': result_sha}
    saved_completion = {'passed': True, 'first_error': None, 'result_sha256': result_sha,
                        'audit_sha256': sha256(_raw(saved_audit)).hexdigest()}
    members.update({'run/owner-completion.json': {'passed': True, 'child_exit_code': 0, 'first_error': None,
            'completion_sha256': sha256(_raw(saved_completion)).hexdigest()},
        'run/science/completion.json': saved_completion, 'run/science/audit.json': saved_audit,
        'run/science/result.json': saved_result,
        'run/science/plan.json': {'imported_p0_fields': ssb[0], 'q_hex': [*ssb[0]['parameters_hex'], ssb[0]['phase_hex']],
            'phase_hex': ssb[0]['phase_hex'], 'controls_hex': ssb[0]['controls_hex']}})
    request.update(method=campaign.TRANSLATED_METHOD, origin_mode=campaign.ORIGIN_MODE,
                   ssb_source=_zip(tmp_path/'ssb-source.zip', members, manifest_key='members',
                       manifest_schema='ariadna-0405-remaining-precision-evidence-v1'),
                   qualification=_reference(qpath))
    rows = deepcopy(ssb)
    for i, row in enumerate(rows):
        row['profile'] = row['actual_profile'] = FIXED_ORIGIN_PROFILE_IDS[i]
        row['origin_mode'] = campaign.ORIGIN_MODE
        arcs = []
        for j, arc in enumerate(('departure-burn', 'coast', 'arrival-burn')):
            incoming, outgoing = row['boundary_states_si'][j:j+2]
            arcs.append({'arc': arc, 'origin_name': f'AriadnaResearchOrigin{j}',
                'origin_position_m_hex': [v.hex() for v in incoming[:3]],
                'initial_epoch_tdb_s_hex': row['boundary_epochs_tdb_s'][j].hex(),
                'initial_local_state_si_hex': [v.hex() for v in [0., 0., 0., *incoming[3:], row['boundary_masses_kg'][j]]],
                'terminal_local_state_si_hex': [v.hex() for v in [*[outgoing[k]-incoming[k] for k in range(3)], *outgoing[3:], row['boundary_masses_kg'][j+1]]],
                'terminal_epoch_tdb_s_hex': row['boundary_epochs_tdb_s'][j+1].hex()})
        row['origin_ledger'] = {'mode': campaign.ORIGIN_MODE, 'origin_rule': 'incoming-canonical-ssb-position-v1',
                              'global_origin': 'SSB', 'orientation': 'J2000', 'arcs': arcs}
    factory.write_text("""from copy import deepcopy
import sys
qualification_only = True
ROWS = """+repr(rows)+"""
CASE = """+repr(case)+"""
def prepare_precision_trial(inputs, deadline_s, *, numerical_source_sha256, engineering_source_sha256, origin_mode):
    assert origin_mode == 'arc-start-constant-inertial' and deadline_s == sys.float_info.max
    assert len(numerical_source_sha256) == 3 and len(engineering_source_sha256) == 1
    assert next(iter(engineering_source_sha256)).endswith('/_owner_endpoint_run.py')
    assert not any(name.startswith(('tudatpy','spiceypy','scipy','numpy')) for name in sys.modules)
    print('artificial prepare', file=sys.stderr, flush=True)
    if CASE == 'prepare-fail':
        raise RuntimeError('artificial preparation failure')
    calls = 0
    def evaluate(row, deadline):
        nonlocal calls
        index = calls
        calls += 1
        if CASE in ('eval-fail','interrupt','bad-counter') and index == 1:
            row.update(control_attempts=1, attempted_arcs='malformed' if CASE == 'bad-counter' else 2, completed_arcs=1)
            if CASE == 'interrupt':
                raise KeyboardInterrupt('artificial interruption')
            raise RuntimeError('original artificial evaluator failure')
        profile_index = int(row['profile'].rsplit('-t', 1)[1].split('-')[0])
        row.update(deepcopy(ROWS[profile_index]))
        if CASE.startswith('partial-') and index == 0:
            row['partial_tuple_evidence'] = (1.0, {'nested': ('Moon', 'Mars')})
            attempted = 1 if CASE == 'partial-first' else 2
            accepted = 0 if attempted == 1 else 1
            row.update(outcome='aborted', reason='artificial native failure', attempted_arcs=attempted,
                completed_arcs=accepted, checked_arc_count=accepted, boundary_states_si=[], boundary_masses_kg=[])
            row['progress'] = {'attempted_arcs': attempted, 'completed_arcs': accepted, 'continuous_safety_verified': False}
            row['event_coverage']['checked_arc_count'] = accepted
            row['event_coverage']['complete'] = False
            for field in ('final_state_si', 'final_mass_kg', 'residual_si', 'scaled_residual'):
                row.pop(field, None)
            row['origin_ledger']['arcs'] = row['origin_ledger']['arcs'][:attempted]
            if CASE != 'partial-terminal':
                row['origin_ledger']['arcs'][-1]['terminal_local_state_si_hex'] = None
                row['origin_ledger']['arcs'][-1].pop('terminal_epoch_tdb_s_hex')
            raise RuntimeError('original artificial partial failure')
        if CASE == 'p0-mismatch' and index == 0:
            row['boundary_masses_kg'][-1] += 1e-7
            row['final_mass_kg'] = row['boundary_masses_kg'][-1]
        if CASE == 'repeat-mismatch' and index == 1:
            row['boundary_states_si'][1][0] += 1.
        if CASE == 'origin' and index == 0:
            row['origin_ledger']['arcs'][0]['origin_position_m_hex'][0] = 0.0.hex()
        if CASE == 'frame' and index == 0:
            row['origin_ledger']['orientation'] = 'ECLIPJ2000'
        if CASE == 'missing-ledger' and index == 0:
            row.pop('origin_ledger')
        if CASE == 'phase' and index == 0:
            row['phase_hex'] = 1.0.hex()
        if CASE == 'settings' and index == 0:
            row['settings']['coast']['relative_tolerance'] = 1e-8
    def verify(deadline):
        print('artificial verify', file=sys.stderr, flush=True)
        if CASE == 'verify-fail':
            raise RuntimeError('artificial verification failure')
    return evaluate, verify
""")
    request['synthetic_factory'] = _reference(factory)
    _put(path, request)
    return path

def cold_request(tmp_path: Path, *, case: str = 'success', p3: bool = False) -> Path:
    """Keep direct admission fixtures on REPO; bound only cold synthetic work."""
    repo = create_checkout(tmp_path/'checkout', REPO)
    return artificial_request(tmp_path, case=case, p3=p3, repository=repo)


def cold(tmp_path: Path, *, case: str = 'success', p3: bool = False) -> tuple[subprocess.CompletedProcess[bytes], Path]:
    request = cold_request(tmp_path, case=case, p3=p3)
    output = tmp_path/'actual-cold-output'
    repo = Path(json.loads(request.read_bytes())['repository'])
    process = subprocess.run(cold_command(repo, request, output), capture_output=True, timeout=30)
    return process, output


@pytest.mark.parametrize('case,termination,rows', [('success','point-consistency',6), ('floor','qualified-floor',6),
    ('noncontraction','noncontraction',6)])
def test_actual_cold_entry_scientific_stops(tmp_path: Path, case: str, termination: str, rows: int) -> None:
    process, output = cold(tmp_path, case=case, p3=case == 'p3')
    result = json.loads((output/'result.json').read_bytes())
    assert process.returncode == 0, (result, (output/'stderr.log').read_text())
    audit = json.loads((output/'audit.json').read_bytes())
    assert audit['passed'] and audit['complete'], audit
    assert result['status'] == 'completed' and result['termination'] == termination
    assert result['method'] == audit['method'] == json.loads((output/'completion.json').read_bytes())['method'] == campaign.TRANSLATED_METHOD
    assert set(result['repeats_exact']) == set(campaign.profiles.FIXED_ORIGIN_PROFILE_IDS)
    assert len(result['ssb_comparisons']) == 3 and not result['p0_parity']
    assert result['counters']['evaluations_attempted'] == rows
    assert result['counters']['completed_arcs'] == 3*rows
    sources = json.loads((output/'input.json').read_bytes())['sources']
    assert len(sources['unchanged_original_source_sha256']) == 40
    assert len(sources['qualified_numerical_extensions']) == 3
    assert len(sources['qualified_engineering_extensions']) == 1
    assert result['point_consistency_established'] is (termination == 'point-consistency')
    assert result['qualification_only'] and result['final_resources_verified'] and result['checkout_unchanged']
    assert all(result[key] is False for key in ('scientific_acceptance','model_adopted','continuous_safety_verified'))


@pytest.mark.parametrize('case,count', [('prepare-fail',0),('eval-fail',2),('interrupt',2),('bad-counter',2),
    ('verify-fail',6),('p0-mismatch',1),('repeat-mismatch',2),
    ('partial-first',1),('partial-second',1),('partial-terminal',1),
    ('origin',1),('frame',1),('missing-ledger',1),('phase',1),('settings',1)])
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
    if case.startswith('partial-'):
        partial = json.loads((output/result['rows'][-1]['path']).read_bytes())['payload']['row']
        assert partial['boundary_states_si'] == partial['boundary_masses_kg'] == []
        assert partial['partial_tuple_evidence'] == [1.0, {'nested': ['Moon', 'Mars']}]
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
    path = cold_request(tmp_path)
    request = json.loads(path.read_bytes())
    qualification = Path(request['qualification']['path'])
    value = json.loads(qualification.read_bytes())
    value['checks']['cold'] = False
    qualification.write_bytes(_raw(value))
    request['qualification'] = _reference(qualification)
    path.write_bytes(_raw(request))
    output = tmp_path/'refused-cold-output'
    process = subprocess.run(cold_command(Path(request['repository']), path, output), capture_output=True, timeout=30)
    result = json.loads((output/'result.json').read_bytes())
    assert process.returncode == 2 and result['counters']['evaluations_attempted'] == 0
    assert 'complete qualification checks' in result['first_error']
    assert 'artificial prepare' not in (output/'stderr.log').read_text()
    checked = json.loads((output/'audit.json').read_bytes())
    assert checked['passed'] and not checked['complete'], checked


def test_old_two_extension_current_trajectory_refuses_before_factory(tmp_path: Path) -> None:
    repo = create_checkout(tmp_path/'checkout', REPO)
    request = _legacy_artificial_request(tmp_path, repository=repo)
    output = tmp_path/'old-refusal'
    process = subprocess.run(cold_command(repo, request, output), capture_output=True, timeout=30)
    result = json.loads((output/'result.json').read_bytes())
    assert process.returncode == 2 and result['counters']['evaluations_attempted'] == 0
    assert 'source' in result['first_error'] or 'changes' in result['first_error']
    assert 'artificial prepare' not in (output/'stderr.log').read_text()


def test_rehashed_translated_ledger_only_repeat_cannot_continue(tmp_path: Path) -> None:
    import math
    from space_nav.research_precision_audit import audit
    process, output = cold(tmp_path)
    assert process.returncode == 0
    result = json.loads((output/'result.json').read_bytes())
    previous = None
    for index, path in enumerate(sorted((output/'records').iterdir())):
        record = json.loads(path.read_bytes())
        if index == 3:
            record['payload']['row']['origin_ledger']['arcs'][0]['terminal_epoch_tdb_s_hex'] = math.nextafter(.1, math.inf).hex()
        record['previous_sha256'] = previous
        if record['kind'] == 'row':
            record['payload']['attempt']['sha256'] = sha256((output/record['payload']['attempt']['path']).read_bytes()).hexdigest()
        _put(path, record)
        previous = sha256(path.read_bytes()).hexdigest()
        for ref in result['rows']+result['decisions']:
            if ref['path'] == 'records/'+path.name:
                ref['sha256'] = previous
    result['last_record_sha256'] = previous
    result['repeats_exact'][campaign.profiles.FIXED_ORIGIN_PROFILE_IDS[0]] = False
    result['point_consistency_established'] = False
    _put(output/'result.json', result)
    assert not audit(output)['passed']


@pytest.mark.parametrize('field,value', [('method', 'unsupported-method'), ('origin_mode', 'moving-origin')])
def test_unsupported_method_and_origin_retains_exact_preflight_request(tmp_path: Path, field: str, value: str) -> None:
    path = cold_request(tmp_path)
    request = json.loads(path.read_bytes())
    request[field] = value
    _put(path, request)
    output = tmp_path/'unsupported-output'
    process = subprocess.run(cold_command(Path(request['repository']), path, output), capture_output=True, timeout=30)
    result = json.loads((output/'result.json').read_bytes())
    assert process.returncode == 2 and result['counters']['evaluations_attempted'] == 0
    assert json.loads((output/'request.json').read_bytes()) == request
    assert 'artificial prepare' not in (output/'stderr.log').read_text()
    checked = json.loads((output/'audit.json').read_bytes())
    assert checked['passed'] and not checked['complete']


@pytest.mark.parametrize('change', ['missing', 'extra', 'wrong', 'numerical'])
def test_cold_engineering_qualification_refused_before_factory(tmp_path: Path, change: str) -> None:
    path = cold_request(tmp_path)
    request = json.loads(path.read_bytes())
    qpath = Path(request['qualification']['path'])
    qualification = json.loads(qpath.read_bytes())
    engineering = qualification['engineering_source_sha256']
    if change == 'missing':
        qualification.pop('engineering_source_sha256')
    elif change == 'extra':
        engineering['not-allowed.py'] = '0'*64
    elif change == 'wrong':
        engineering[next(iter(engineering))] = '0'*64
    else:
        qualification['numerical_source_sha256'].update(engineering)
        engineering.clear()
    _put(qpath, qualification)
    request['qualification'] = _reference(qpath)
    _put(path, request)
    output = tmp_path/'engineering-refusal'
    process = subprocess.run(cold_command(Path(request['repository']), path, output), capture_output=True, timeout=30)
    result = json.loads((output/'result.json').read_bytes())
    assert process.returncode == 2 and result['counters']['evaluations_attempted'] == 0
    assert 'artificial prepare' not in (output/'stderr.log').read_text()
    checked = json.loads((output/'audit.json').read_bytes())
    assert checked['passed'] and not checked['complete'], checked


@pytest.mark.parametrize('change', ['none', 'extra', 'wrong', 'numerical', 'overlap', 'historical', 'qualification-join'])
def test_independent_engineering_source_inventory_is_not_self_asserted(tmp_path: Path, change: str) -> None:
    from space_nav.research_precision_audit import _anchors, _sources
    path = artificial_request(tmp_path)
    data, _ = campaign.admit(json.loads(path.read_bytes()))
    source = data['sources']
    counts = _sources(source, translated=True)
    assert counts['unchanged_original_source_sha256'] == 40
    assert counts['qualified_numerical_extensions'] == 3
    assert counts['qualified_engineering_extensions'] == 1
    engineering = source['qualified_engineering_extensions']
    owner = next(iter(engineering))
    if change == 'none':
        source.pop('qualified_engineering_extensions')
    elif change == 'extra':
        engineering['not-allowed.py'] = '0'*64
    elif change in ('wrong', 'qualification-join'):
        engineering[owner] = '0'*64
    elif change == 'numerical':
        engineering.clear()
        engineering[next(iter(source['qualified_numerical_extensions']))] = '0'*64
    elif change == 'overlap':
        source['unchanged_original_source_sha256'].pop(next(iter(source['unchanged_original_source_sha256'])))
        source['unchanged_original_source_sha256'][owner] = source['original_physical_source_sha256'][owner]
    else:
        source['original_physical_source_sha256'][owner] = engineering[owner]
    with pytest.raises((ValueError, KeyError)):
        (_anchors(data) if change == 'qualification-join' else _sources(source, translated=True))


def test_actual_published_ssb_unit_domain_joins_without_current_qualification(monkeypatch: pytest.MonkeyPatch) -> None:
    """Saved-domain joins only: old Q1 is immutable and is not qualified for new source bytes."""
    from space_nav import research_precision_audit as independent
    attempted = []
    def forbidden(*args: Any, **kwargs: Any) -> None:
        attempted.append(True)
        raise AssertionError('saved-domain unit must not prepare native science')
    monkeypatch.setattr(campaign.native, '_dependencies', forbidden)
    monkeypatch.setattr(campaign.native, 'prepare_precision_trial', forbidden)
    exp = REPO/'docs/adr/experiments'
    request = {'repository': str(REPO), 'data_profile': 'retained',
        'method': campaign.TRANSLATED_METHOD, 'origin_mode': campaign.ORIGIN_MODE,
        'ssb_source': {'path': str(exp/'0405-remaining-precision-evidence.zip'),
            'sha256': '7402727780d0418cca58881a3927a5f394f8b336d32170fce4223a33e25e8a4b'}}
    continuous_ref = {'path': str(exp/'0403-continuous-retained-evidence.zip'),
        'sha256': '8f4cb7467eab4c9773c6cd3d2974beacbca9706375437e8300102cf6d0421df3'}
    paired_ref = {'path': str(exp/'0404-profile-comparison-evidence.zip'),
        'sha256': 'fca46087d2af1b003c9e34146b16cc89a2330257fa7d3bdf03ad718f3d46afa2'}
    pins = {}
    continuous = campaign._capsule(continuous_ref, pins)
    result = campaign._member(continuous, 'run/science/result.json')
    selected = campaign._member_ref(continuous, 'run/science/', result['selected'])['payload']
    paired = campaign._capsule(paired_ref, pins)
    pair = campaign._member(paired, 'run/result.json')
    archived = campaign._member_ref(paired, 'run/', pair['rows'][0])
    qpath = exp/'0406-fixed-origin-qualification.json'
    assert sha256(qpath.read_bytes()).hexdigest() == '7e05fce2be93f135e6e6bf97906d5538dbce071a4b03d6f8b9308dbefb1e6152'
    qualification = json.loads(qpath.read_bytes())
    prior = qualification['prior_qualification']
    portable_prior = exp / '0404-precision-qualification.json'
    assert sha256(portable_prior.read_bytes()).hexdigest() == prior['sha256']
    qualification['prior_qualification'] = {**prior, 'path': str(portable_prior)}
    values = campaign._saved_ssb(request, selected, archived, pins)
    data = {'request': request, 'selected': selected, 'saved_p0': archived, 'ssb_profiles': values}
    independent._translated_anchors(data, qualification)
    members = campaign._capsule(request['ssb_source'], pins)
    manifest = campaign._member(members, 'manifest.json')
    assert set(manifest) == {'schema', 'members'}
    assert manifest['schema'] == 'ariadna-0405-remaining-precision-evidence-v1'
    saved_result = campaign._member(members, 'run/science/result.json')
    assert [ref['path'] for ref in saved_result['rows']] == [f'records/{i:012d}.json' for i in (2, 4, 6, 8)]
    assert list(values) == list(campaign.profiles.FIXED_ORIGIN_PROFILE_IDS)
    assert all(len(row['boundary_states_si']) == len(row['boundary_masses_kg']) == 4
        and row['phase_hex'] == selected['observation']['phase_hex'] for row in values.values())
    assert not attempted

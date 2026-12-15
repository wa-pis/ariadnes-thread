"""Manufactured closed E27 evidence for the real E29 admission chain."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import time
import tomllib
from typing import Any

import pytest
from space_nav import research_native_closure as native
from space_nav import research_native_closure_audit as native_audit
from space_nav import research_native_closure_cli as entry
from space_nav import research_orbit_cli as orbit_entry
from space_nav import research_sensitivity as sensitivity
from space_nav import research_sensitivity_archive as archive
from space_nav import research_sensitivity_cli as cli
from test_research_native_closure import fit
import test_research_native_closure_cli as native_fixtures
from test_research_native_closure_cli import _close, _continuation_fixture, _deadline, _fill, _pin, _put, _read


_ORIGINAL_TOML = """# Original synthetic M3 template
[departure_orbit]
[target_orbit]
central_body = "Mars"
periapsis_altitude_m = 0.0
apoapsis_altitude_m = 0.0
eccentricity = 0.0
inclination_rad = 0.0
raan_rad = 0.0
argument_of_periapsis_rad = 0.0
true_anomaly_rad = 0.0
[search]
[spacecraft]
[tracking]
[limits]
"""
_R1_TOML = _ORIGINAL_TOML.replace('# Original synthetic M3 template', '# Separate synthetic R1 copy')


def metadata() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    scenario = tomllib.loads(_ORIGINAL_TOML)
    candidate = {'candidate_id': 'synthetic-only', 'arrival_epoch_tdb_s': 1000.}
    prior = {'scenario': scenario, 'candidate': candidate, 'scenario_sha256': sha256(_ORIGINAL_TOML.encode()).hexdigest(),
             'runtime': {'spice': {'kernel_source': 'synthetic', 'kernels': []}},
             'environment': {'final_epoch_tdb_s': 1000., 'harmonic_fields': [{
                 'body': 'Mars', 'orbit_shape_radius_m': 1000., 'normalization_radius_m': 900.,
                 'gravitational_parameter_m3_s2': 1000.}]}}
    body = {'body': 'Mars', 'epoch_utc': 'synthetic', 'epoch_tdb_s': 1000.,
            'origin': 'SSB', 'orientation': 'J2000', 'position_m': [-1000., 0., 0.],
            'velocity_m_s': [0., -1., 0.]}
    endpoint = {'epoch_utc': 'synthetic', 'epoch_tdb_s': 1000., 'label': 'synthetic-cutoff',
                'origin': 'SSB', 'orientation': 'J2000', 'position_m': [0., 0., 0.],
                'velocity_m_s': [0., 0., 0.]}
    return prior, body, endpoint


def closed_evidence(tmp_path: Path) -> tuple[dict[str, str], dict[str, bytes], dict[str, str]]:
    """Produce the complete 142-row/10-J/18-request shape without physics."""
    original_case = native_fixtures._case
    prior_data, _, _ = metadata()

    def manufactured_case() -> tuple[dict[str, Any], dict[str, Any]]:
        data, proposal = original_case()
        data['inputs']['native'] = {
            'prior': {**prior_data, 'source_sha256': {f'/manufactured/physics/source_{i:02}.py': 'a'*64 for i in range(44)}},
            'preflight': {
                'resource_sha256': {f'/manufactured/kernels/resource_{i:02}.bsp': 'b'*64 for i in range(15)},
                'conda_record_sha256': {f'/manufactured/conda/package_{i:02}.json': 'c'*64 for i in range(4)}}}
        data['inputs']['context'].update(candidate=prior_data['candidate'], target_state=metadata()[2])
        proposal['context'] = deepcopy(data['inputs']['context'])
        return data, proposal

    with pytest.MonkeyPatch.context() as factory_patch:
        factory_patch.setattr(native_fixtures, '_case', manufactured_case)
        path, _ = _continuation_fixture(tmp_path)
    old = _read(path)
    data = entry.load_bundle(path)
    seed = data['seed']

    def prepare(inputs: dict[str, Any], deadline_s: float) -> tuple[Any, Any]:
        def evaluate(row: dict[str, Any], deadline_s: float) -> None:
            if row['parameters_hex'] == seed['parameters_hex']:
                final = list(seed['final_state_si'])
            else:
                x = sensitivity.decode(row['parameters_hex'])
                x0 = sensitivity.decode(seed['parameters_hex'])
                scaled = [base+1000*(a-b) for base, a, b in
                          zip(seed['scaled_residual'], x, x0)]
                final = [target+r*unit for target, r, unit in
                         zip(inputs['target_state_si'], scaled, sensitivity.SCALES)]
            _fill(inputs, row, final)
        return evaluate, lambda _: None

    def solver(fun: Any, x: Any, **kw: Any) -> Any:
        for _ in range(9):
            residual = fun(x)
            kw['jac'](x)
        for _ in range(8):
            residual = fun(x)
        residual = fun(x)
        kw['jac'](x)
        return fit(x, residual, nfev=18, njev=10, status=0)

    raw = native.solve(data, factory=prepare, solver=solver, deadline_s=time.monotonic()+60.)
    assert raw['status'] == 'completed', raw['first_error']
    assert len(raw['rows']) == 142 and raw['selected_row_id'] == 126
    assert raw['jacobians'][-1]['center_id'] == 126
    assert raw['jacobians'][-1]['probe_ids'] == list(range(127, 139))
    checked = native_audit.audit(data, raw)
    assert checked['passed'] is True, checked
    base = raw['started_monotonic_s']-1.
    old.update(start_s=base, deadline_s=_deadline(base,1500.))
    prefix = 'episode/episode/'
    members: dict[str, bytes] = {}
    _put(members, 'episode/request.json', old)
    _put(members, prefix+'result.json', raw)
    _put(members, prefix+'audit.json', checked)
    parents = []
    at = raw['started_monotonic_s']-.2
    for phase, filename, limit in (('solve', 'result.json', 1320.), ('audit', 'audit.json', 60.)):
        finished = raw['finished_monotonic_s']+.1 if phase == 'solve' else at+.1
        receipt = {'schema': 'ariadna-e26-phase-v1', 'phase': phase, 'passed': True,
                   'first_error': None, 'request_sha256': _pin(old),
                   'report_sha256': sha256(members[prefix+filename]).hexdigest(),
                   'start_s': at, 'finished_s': finished, 'deadline_s': _deadline(at,limit),
                   'episode_deadline_s': old['deadline_s'], 'source_sha256': old['source_sha256']}
        claim = {'schema': 'ariadna-e26-claim-v1', 'phase': phase, 'request_sha256': _pin(old),
                 'start_s': at, 'deadline_s': _deadline(at,limit)}
        parent = {'phase': phase, 'start_s': at-.1, 'finished_s': finished+.1,
                  'deadline_s': _deadline(at,limit), 'process': {'exit_code': 0},
                  'completion_sha256': _pin(receipt), 'report_sha256': receipt['report_sha256']}
        for suffix, value in (('completion.json', receipt), ('claim.json', claim), ('parent.json', parent)):
            _put(members, prefix+phase+'-'+suffix, value)
        _put(members, prefix+phase+'.stdout.log', receipt)
        members[prefix+phase+'.stderr.log'] = b''
        parents.append(parent)
        at = finished+.3
    end = {'schema': 'ariadna-e26-episode-v1', 'status': 'passed-evidence-only', 'passed': True,
           'first_error': None, 'request_sha256': _pin(old), 'start_s': base+.1,
           'finished_s': at, 'deadline_s': old['deadline_s'], 'source_sha256': old['source_sha256'],
           'phases': parents, 'scientific_acceptance': False, 'model_adopted': False}
    _put(members, prefix+'episode-claim.json', {'schema': 'ariadna-e26-episode-claim-v1',
         'request_sha256': _pin(old), 'output': old['output'],
         'start_s': end['start_s'], 'deadline_s': end['deadline_s']})
    _put(members, prefix+'episode-completion.json', end)
    _put(members, 'episode/launcher.stdout.log', end)
    members['episode/launcher.stderr.log'] = b''
    caller = {'schema': 'ariadna-e27-caller-v1', 'passed': True, 'process': {'exit_code': 0},
              'episode': end, 'actual_stdout_matches_episode': True,
              'source_and_inputs_unchanged': True, 'within_external_limit': True,
              'within_user_window': True, 'request_sha256': _pin(old), 'episode_sha256': _pin(end),
              'start_s': base, 'returned_s': at+.1, 'elapsed_s': at+.1-base}
    _put(members, 'episode/caller-return.json', caller)
    _put(members, 'launcher/caller.stdout.log', caller)
    members['launcher/caller.stderr.log'] = b''
    _put(members, 'episode/caller-finalized.json', {'schema': 'ariadna-e27-finalized-v1',
         'passed': True, 'within_external_limit': True, 'within_user_window': True,
         'start_s': base, 'finished_s': at+.2, 'elapsed_s': at+.2-base,
         'caller_return_sha256': _pin(caller)})
    _put(members, 'launcher/process-observation.json',
         {'schema': 'ariadna-e27-external-process-observation-v1', 'observed_exit_code': 0,
          'stdout_sha256': _pin(caller), 'stderr_sha256': sha256(b'').hexdigest(),
          'started_s': base-.1, 'finished_s': at+.3, 'elapsed_s': at+.3-(base-.1),
          'command': ['manufactured-caller']})
    _put(members, 'episode/preflight.json', {'schema': 'ariadna-e27-preflight-v1', 'status': 'passed',
         'source_and_inputs_unchanged': True, 'no_new_scientific_work': True,
         'request_sha256': _pin(old), 'provenance': raw['provenance'],
         'native_factory_sha256': old['native_factory']['sha256']})
    members['review/saved-review.py'] = b'raise AssertionError("archived reviewer must never execute")\n'
    for index in range(3):
        members[f'sources/space_nav/artificial_{index}.py'] = b'raise AssertionError("archived source")\n'
    # Full historical member count and shape, with inert snapshots never interpreted.
    for index in range(320):
        _put(members, prefix+f'snapshots/{index:06}.json', raw)
    _put(members, 'review/saved-review.json', {'schema': 'ariadna-e27-saved-review-v1',
         'status': 'consistent-complete-evidence', 'first_error': None, 'originals_unchanged': True,
         'source_and_inputs_unchanged': True, 'episode_passed': True,
         'complete_external_success': True, 'confirmed_closure': False,
         'request_sha256': _pin(old), 'result_sha256': _pin(raw), 'audit_sha256': _pin(checked),
         'bundle_sha256': raw['bundle_sha256'],
         'preflight_sha256': sha256(members['episode/preflight.json']).hexdigest(),
         'review_source_sha256': sha256(members['review/saved-review.py']).hexdigest(),
         'outer_original_sha256': {'/manufactured/e27-0380-'+name: sha256(members['launcher/'+name]).hexdigest()
                                  for name in ('caller.stdout.log', 'caller.stderr.log', 'process-observation.json')},
         'original_sha256': {name.removeprefix('episode/'): sha256(value).hexdigest()
                            for name, value in members.items() if name.startswith('episode/')}})
    assert len(members) == 348
    capsule = tmp_path/'closed-e27.zip'
    pin = _close(capsule, members, 'ariadna-e27-closed-native-evidence-v1',
                 input_capsule_sha256={role: record['sha256'] for role, record in old['capsules'].items()})
    return {'path': str(capsule), 'sha256': pin}, members, old['capsules']['original']


def request_for(tmp_path: Path, evidence: tuple[dict[str, str], dict[str, bytes], dict[str, str]],
                *, fail: str = '') -> Path:
    capsule, members, original = evidence
    raw = json.loads(members['episode/episode/result.json'])
    prior, body, endpoint = metadata()
    manifest = {'scenario_sha256': sha256(_R1_TOML.encode()).hexdigest(), 'spice': prior['runtime']['spice']}
    provenance = {'normalized_scenario': prior['scenario'], 'manifest': manifest,
                  'identity': {'file_sha256': {
                      'examples/r1_m2_reserve_reference.toml': manifest['scenario_sha256'],
                      'examples/m3_feasible_mission.toml': prior['scenario_sha256']}}}
    r1 = {'reference_id': 'r1-m2-reserve-reference', 'status': 'passed',
          'normalized_scenario': prior['scenario'], 'identity': deepcopy(provenance['identity']),
          'provenance': provenance,
          'runs': [{'selected': prior['candidate'], 'provenance': provenance,
                    'endpoints': {'arrival': {'body_state': body}}}]}
    boundary = {'status': 'passed', 'rows': [{'body': 'Moon'}, {'body': 'Mars',
                'stored_body': body, 'stored_endpoint': endpoint,
                'orbit': prior['scenario']['target_orbit'], 'shape_radius_m': 1000., 'gm_m3_s2': 1000.}]}
    records = {}
    for role, value in (('r1', r1), ('boundary', boundary)):
        path = tmp_path/(role+'.json')
        path.write_bytes(cli._bytes(value))
        records[role] = {'path': str(path), 'sha256': cli._digest(path)}
    factory = tmp_path/'synthetic_factory.py'
    source = native_fixtures._FACTORY.replace('__SEED__', repr(raw['rows'][126])).replace('__FAIL__', repr(fail))
    factory.write_text('qualification_only = True\n'+source)
    started = time.monotonic()
    request = {'schema': 'ariadna-e29-request-v1', 'method': orbit_entry.METHOD,
               'data_profile': 'synthetic-qualification', 'capsules': {'original': original, 'e27': capsule},
               'references': records, 'native_factory': {'path': str(factory), 'sha256': cli._digest(factory)},
               'source_sha256': archive._sources(), 'scipy_source_sha256': orbit_entry._scipy_sources(),
               'output': str(tmp_path/'e29'), 'start_s': started, 'deadline_s': _deadline(started,1500.)}
    path = tmp_path/'orbit-request.json'
    path.write_bytes(cli._bytes(request))
    return path

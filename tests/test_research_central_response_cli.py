"""Full-shape artificial E23 archives and actual isolated command qualification."""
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
from typing import Any
import zipfile

import pytest
from artificial_clock import ARTIFICIAL_COLD_BUDGET_S, bounded_deadline
from space_nav import research_central_response_cli as response
from space_nav import research_sensitivity as sensitivity
from space_nav import research_sensitivity_archive as archive
from space_nav import research_sensitivity_cli as cli


def _put(members: dict[str, bytes], path: str, value: Any) -> None:
    members[path] = cli._bytes(value)


def _zip(path: Path, members: dict[str, bytes], schema: str) -> str:
    manifest = {'schema': schema, 'base_revision': 'manufactured-only',
                'member_sha256': {name: sha256(value).hexdigest() for name, value in members.items()}}
    with zipfile.ZipFile(path, 'w') as stream:
        for name, value in members.items():
            stream.writestr(name, value)
        stream.writestr('evidence-manifest.json', cli._bytes(manifest))
    return cli._digest(path)


def _unzip(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as stream:
        return {name: stream.read(name) for name in stream.namelist() if name != 'evidence-manifest.json'}


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def _row(inputs: dict[str, Any], point: dict[str, Any], variant: str) -> dict[str, Any]:
    row = deepcopy(point)
    center = sensitivity.decode(inputs['model']['x0_hex'])
    delta = [a-b for a, b in zip(sensitivity.decode(point['parameters_hex']), center)]
    baseline = inputs['nominal_baseline']['scaled_residual']
    if variant == 'zero':
        scaled = [0.] * 6
    elif variant == 'cancellation':
        scaled = [float(Fraction(base) + Fraction(1e14)*Fraction(d)) for base, d in zip(baseline, delta)]
    elif variant == 'coupled':
        scaled = [base+d+delta[(i+1) % 6]*delta[(i+2) % 6] for i, (base, d) in enumerate(zip(baseline, delta))]
    else:
        scaled = [base+d+(d*d if variant == 'quadratic' else 0.) for base, d in zip(baseline, delta)]
    final = [a*b for a, b in zip(scaled, sensitivity.SCALES)]
    controls = sensitivity.decode(point['controls_hex'])
    row.update(outcome='completed', control_attempts=1, attempted_arcs=3, completed_arcs=3,
               settings=inputs['settings'][point['profile']], start_s=1., end_s=2.,
               final_state_si=final, residual_si=final,
               scaled_residual=[a/b for a, b in zip(final, sensitivity.SCALES)],
               final_mass_kg=inputs['initial_mass_kg']-inputs['mass_rate_kg_s']*(controls[2]+controls[5]))
    return row


def _fixtures(tmp_path: Path, variant: str = 'affine', *, history_count: int = 0) -> tuple[Path, dict[str, dict[str, bytes]]]:
    x0 = [.1, .2, .4, -.2, .1, .5]
    residual = [0.] * 6 if variant in ('zero', 'cancellation') else [1., 2., 3., 4., 5., 6.]
    final = [a*b for a, b in zip(residual, sensitivity.SCALES)]
    old_gain = 0. if variant == 'zero' else 1e14 if variant == 'cancellation' else 1.
    model = {'x0_hex': sensitivity.words(x0), 'h_hex': sensitivity.words([.01]*6), 'u16_hex': .005.hex(),
             'B_hex': [sensitivity.words([old_gain if i == j else 0. for j in range(6)]) for i in range(6)]}
    target = {'position_m': [0.]*3, 'velocity_m_s': [0.]*3,
              'epoch_tdb_s': 10000., 'origin': 'SSB', 'orientation': 'J2000'}
    context = {'origin': 'SSB', 'orientation': 'J2000', 'time_scale': 'TDB seconds since J2000',
               'candidate': {'candidate_id': 'manufactured', 'flight_time_s': 10000.},
               'environment': {'model_id': 'manufactured-only'}, 'initial_state': deepcopy(target),
               'target_state': target}
    inputs = {'schema': 'ariadna-e22-input-v1', 'model': model, 'maximum_burn_s': 500.,
              'flight_time_s': 10000., 'initial_mass_kg': 1000., 'dry_mass_kg': 500., 'mass_rate_kg_s': 1.,
              'target_state_si': [0.]*6, 'context': context,
              'nominal_baseline': {'final_state_si': final, 'residual_si': final,
                                   'scaled_residual': [a/b for a, b in zip(final, sensitivity.SCALES)],
                                   'final_mass_kg': 800.},
              'historical_nominal': [], 'settings': {p: {'manufactured': p} for p in sensitivity.PROFILES},
              'provenance': {}}
    inputs['historical_nominal'] = [
        {'controls_hex': sensitivity.words([.7+i*.001, .1, 200., .2, .1, 150.]),
         'final_state_si': list(final), 'final_mass_kg': 650.}
        for i in range(history_count)
    ]
    plan = sensitivity.build_plan(inputs)
    rows = [_row(inputs, point, variant) for point in plan]
    physical_context = dict(context, units='SI', scenario={'spacecraft': {'initial_mass_kg': 1000., 'dry_mass_kg': 500.}},
                            mass_rate_kg_s=1., source_sha256={'old.py': '0'*64}, scenario_sha256='1'*64,
                            reference_sha256='2'*64, runtime={'scope': 'manufactured-only'})
    full_model = dict(model, context=physical_context,
                      units={'chart': ['rad', 'rad', '1', 'rad', 'rad', '1'],
                             'residual': 'position/1000m; velocity/0.01m/s'})
    mixed_parameters = [float(Fraction(v)-Fraction(.002)) for v in x0]
    mixed_point = dict(plan[0], parameters_hex=sensitivity.words(mixed_parameters),
                       controls_hex=sensitivity.words(sensitivity.controls(mixed_parameters, 500.)), role='candidate')
    mixed = _row(inputs, mixed_point, variant)
    delta = [a-b for a, b in zip(mixed_parameters, x0)]
    candidate = {'parameters': mixed_parameters, 'parameters_hex': mixed['parameters_hex'],
                 'controls': sensitivity.decode(mixed['controls_hex']), 'controls_hex': mixed['controls_hex'],
                 'actual_delta': delta, 'actual_delta_hex': sensitivity.words(delta)}
    proposal = {'schema': 'ariadna-fixed-step-proposal-v1', 'status': 'ready', 'first_error': None,
                'model': full_model, 'context': physical_context, 'candidate': candidate, 'baseline_first': rows[0]}
    result = {'schema': 'ariadna-fixed-step-trial-v1', 'status': 'completed', 'first_error': None,
              'profile': 'nominal', 'model': full_model, 'context': physical_context, 'proposal': proposal,
              'trials': [rows[0], mixed, rows[25]], 'proposal_raw_sha256': sha256(cli._bytes(proposal)).hexdigest()}
    challenge: dict[str, bytes] = {}
    _put(challenge, response._ROLES['proposal'], proposal)
    _put(challenge, response._ROLES['result'], result)
    _put(challenge, response._ROLES['audit'],
         {'schema': 'ariadna-fixed-step-result-audit-v1', 'status': 'passed-result-evidence-only', 'first_error': None,
          'proposal_sha256': sha256(cli._bytes(proposal)).hexdigest(), 'result_sha256': sha256(cli._bytes(result)).hexdigest()})
    for role in ('prior', 'nominal', 'sixteenth', 'preflight', 'staging'):
        _put(challenge, response._ROLES[role], physical_context if role == 'prior' else {'manufactured': role})
    paths = {role: tmp_path / f'{role}.zip' for role in response._SCHEMAS}
    challenge_pin = _zip(paths['challenge'], challenge, response._SCHEMAS['challenge'])
    inputs['provenance'] = {'retained_capsule_sha256': challenge_pin,
                            'member_sha256': {role: sha256(challenge[name]).hexdigest() for role, name in response._ROLES.items()}}
    raw = {'schema': 'ariadna-e22-result-v1', 'status': 'complete-comparison-only', 'first_error': None,
           'inputs': inputs, 'plan': plan, 'rows': rows, 'objective_calls': 52, 'attempted_arcs': 156,
           'completed_arcs': 156, 'model_adopted': False, 'scientific_acceptance': False,
           'diagnostics': sensitivity.diagnostics(inputs, rows)}
    source = b'raise AssertionError("archived code must never execute")\n'
    old_request = {'schema': 'ariadna-e22-request-v1', 'inputs': inputs,
                   'input_sha256': sha256(cli._bytes(inputs)).hexdigest(),
                   'source_sha256': {'/historical/old.py': sha256(source).hexdigest()},
                   'evaluator': '/historical/old.py', 'evaluator_sha256': sha256(source).hexdigest()}
    original = {'episode/episode/raw.json': cli._bytes(raw), 'episode/episode/request.json': cli._bytes(old_request),
                'sources/space_nav/old.py': source}
    original_pin = _zip(paths['original'], original, response._SCHEMAS['original'])
    derived_report = {'schema': 'ariadna-e22-derived-diagnostics-v1', 'status': 'derived-comparison-only',
                      'context': context, 'units': response._UNITS, 'row_ids': list(range(52)),
                      'lineage': {'raw_sha256': sha256(cli._bytes(raw)).hexdigest(), 'capsule_sha256': original_pin},
                      'old_diagnostics_sha256': sha256(cli._bytes(raw['diagnostics'])).hexdigest(),
                      'diagnostics': raw['diagnostics'], 'changed_leaves': [],
                      'model_adopted': False, 'scientific_acceptance': False}
    derived: dict[str, bytes] = {}
    _put(derived, 'episode/derived-report.json', derived_report)
    report_pin = sha256(derived['episode/derived-report.json']).hexdigest()
    _put(derived, 'episode/audit.json', {'schema': 'ariadna-e22-audit-v1', 'status': 'passed-comparison-evidence-only',
         'first_error': None, 'derived_diagnostics_verified': True, 'report_sha256': report_pin,
         'raw_sha256': sha256(cli._bytes(raw)).hexdigest(), 'rows_checked': 52, 'columns_checked': 24,
         'attempted_arcs_checked': 156, 'new_native_calls': 0, 'new_spice_queries': 0,
         'model_adopted': False, 'scientific_acceptance': False})
    _put(derived, 'grant.json', {'capsule_sha256': original_pin, 'scope': 'manufactured-only'})
    _put(derived, 'episode/episode-request.json', {'grant': json.loads(derived['grant.json']),
         'grant_sha256': sha256(derived['grant.json']).hexdigest(), 'start_s': 10., 'deadline_s': 160.})
    request_pin = sha256(derived['episode/episode-request.json']).hexdigest()
    for i, phase in enumerate(('derive', 'audit')):
        start = 11.+i
        pin = report_pin if phase == 'derive' else sha256(derived['episode/audit.json']).hexdigest()
        _put(derived, f'episode/{phase}-claim.json', {'request_sha256': request_pin, 'start_s': start, 'deadline_s': start+60})
        _put(derived, f'episode/{phase}-completion.json', {'schema': 'ariadna-e22-derived-phase-v1', 'phase': phase,
             'passed': True, 'exit_code': 0, 'first_error': None, 'request_sha256': request_pin,
             'report_sha256': pin, 'start_s': start, 'finished_s': start+.1, 'deadline_s': start+60})
    _put(derived, 'episode/episode-completion.json', {'schema': 'ariadna-e22-derived-episode-v1',
         'status': 'passed-derived-comparison-only', 'passed': True, 'first_error': None,
         'start_s': 10., 'finished_s': 13., 'deadline_s': 160.})
    derived_pin = _zip(paths['derived'], derived, response._SCHEMAS['derived'])
    now = time.monotonic()
    request = {'schema': 'ariadna-e23-request-v1', 'capsules': {
               role: {'path': str(path.resolve()), 'sha256': pin} for role, path, pin in (
                   ('original', paths['original'], original_pin), ('derived', paths['derived'], derived_pin),
                   ('challenge', paths['challenge'], challenge_pin))},
               'source_sha256': archive._sources(), 'output': str((tmp_path / 'output').resolve()),
               'start_s': now, 'deadline_s': bounded_deadline(now, ARTIFICIAL_COLD_BUDGET_S)}
    request_path = tmp_path / 'request.json'
    request_path.write_bytes(cli._bytes(request))
    return request_path, {'original': original, 'derived': derived, 'challenge': challenge}


def _invoke(mode: str, request: Path, output: Path, *, verbose: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, '-I', '-B', *(['-v'] if verbose else []), '-m', response.MODULE,
                           mode, str(request), str(output)], text=True, capture_output=True, timeout=30)


@pytest.mark.parametrize('variant', ['affine', 'zero', 'quadratic', 'coupled', 'cancellation'])
def test_actual_cold_producer_and_auditor_accept_full_artificial_archives(tmp_path: Path, variant: str) -> None:
    request_path, _ = _fixtures(tmp_path, variant)
    request = _read(request_path)
    output = Path(request['output'])
    before = {role: Path(value['path']).read_bytes() for role, value in request['capsules'].items()}
    produced = _invoke('produce', request_path, output)
    assert produced.returncode == 0, produced.stderr + produced.stdout
    checked = _invoke('audit', request_path, output)
    producer_clock = {key: _read(output / 'produce-completion.json')[key]
                      for key in ('start_s', 'finished_s', 'deadline_s', 'episode_deadline_s')}
    assert checked.returncode == 0, checked.stderr + checked.stdout + repr(producer_clock)
    assert _read(output / 'produce-completion.json')['passed'] is True
    assert _read(output / 'audit-completion.json')['passed'] is True
    bundle = response.load_bundle(request_path)
    assert len(bundle['training']['plus']) == len(bundle['training']['minus']) == 6
    assert len(bundle['challenges']) == 13
    assert bundle['challenges'][-1]['id'] == 'e21-mixed'
    assert all(Path(request['capsules'][role]['path']).read_bytes() == value for role, value in before.items())


@pytest.mark.parametrize('damage', ['hash', 'manifest', 'derived-report', 'derived-raw', 'context', 'delta', 'controls', 'source', 'alias', 'receipt'])
def test_admission_rejects_reidentified_corruption_before_prediction(tmp_path: Path, damage: str) -> None:
    request_path, members = _fixtures(tmp_path)
    request = _read(request_path)
    if damage == 'hash':
        request['capsules']['original']['sha256'] = '0'*64
    elif damage == 'source':
        key = next(iter(request['source_sha256']))
        request['source_sha256'][key] = '0'*64
    elif damage in ('derived-report', 'derived-raw', 'receipt'):
        name = 'episode/audit.json' if damage != 'receipt' else 'episode/derive-completion.json'
        value = json.loads(members['derived'][name])
        value['report_sha256' if damage == 'derived-report' else 'raw_sha256' if damage == 'derived-raw' else 'passed'] = False if damage == 'receipt' else '0'*64
        _put(members['derived'], name, value)
        request['capsules']['derived']['sha256'] = _zip(Path(request['capsules']['derived']['path']), members['derived'], response._SCHEMAS['derived'])
    elif damage == 'manifest':
        with zipfile.ZipFile(Path(request['capsules']['original']['path']), 'a') as stream:
            stream.writestr('unlisted.json', '{}')
        request['capsules']['original']['sha256'] = cli._digest(Path(request['capsules']['original']['path']))
    else:
        proposal = json.loads(members['challenge'][response._ROLES['proposal']])
        result = json.loads(members['challenge'][response._ROLES['result']])
        if damage == 'context':
            proposal['context']['environment']['model_id'] = 'wrong'
        elif damage == 'delta':
            proposal['candidate']['actual_delta_hex'][0] = 0.0.hex()
        elif damage == 'controls':
            proposal['candidate']['controls_hex'][0] = 0.0.hex()
        elif damage == 'alias':
            original = json.loads(members['original']['episode/episode/raw.json'])
            fit = original['rows'][1]
            result['trials'][1] = fit
            proposal['candidate']['parameters_hex'] = fit['parameters_hex']
            proposal['candidate']['controls_hex'] = fit['controls_hex']
            delta = [a-b for a, b in zip(sensitivity.decode(fit['parameters_hex']), sensitivity.decode(proposal['model']['x0_hex']))]
            proposal['candidate']['actual_delta'] = delta
            proposal['candidate']['actual_delta_hex'] = sensitivity.words(delta)
        result['proposal'] = proposal
        _put(members['challenge'], response._ROLES['proposal'], proposal)
        result['proposal_raw_sha256'] = sha256(members['challenge'][response._ROLES['proposal']]).hexdigest()
        _put(members['challenge'], response._ROLES['result'], result)
        audit = json.loads(members['challenge'][response._ROLES['audit']])
        audit.update(proposal_sha256=result['proposal_raw_sha256'], result_sha256=sha256(members['challenge'][response._ROLES['result']]).hexdigest())
        _put(members['challenge'], response._ROLES['audit'], audit)
        request['capsules']['challenge']['sha256'] = _zip(Path(request['capsules']['challenge']['path']), members['challenge'], response._SCHEMAS['challenge'])
        # Preserve every upstream hash so rejection must enforce the semantic join.
        original = json.loads(members['original']['episode/episode/raw.json'])
        original['inputs']['provenance']['retained_capsule_sha256'] = request['capsules']['challenge']['sha256']
        original['inputs']['provenance']['member_sha256'] = {role: sha256(members['challenge'][name]).hexdigest() for role, name in response._ROLES.items()}
        _put(members['original'], 'episode/episode/raw.json', original)
        old_request = json.loads(members['original']['episode/episode/request.json'])
        old_request.update(inputs=original['inputs'], input_sha256=sha256(cli._bytes(original['inputs'])).hexdigest())
        _put(members['original'], 'episode/episode/request.json', old_request)
        request['capsules']['original']['sha256'] = _zip(Path(request['capsules']['original']['path']), members['original'], response._SCHEMAS['original'])
        derived_report = json.loads(members['derived']['episode/derived-report.json'])
        derived_report['lineage'].update(raw_sha256=sha256(members['original']['episode/episode/raw.json']).hexdigest(), capsule_sha256=request['capsules']['original']['sha256'])
        _put(members['derived'], 'episode/derived-report.json', derived_report)
        derived_audit = json.loads(members['derived']['episode/audit.json'])
        derived_audit.update(raw_sha256=derived_report['lineage']['raw_sha256'], report_sha256=sha256(members['derived']['episode/derived-report.json']).hexdigest())
        _put(members['derived'], 'episode/audit.json', derived_audit)
        grant = json.loads(members['derived']['grant.json'])
        grant['capsule_sha256'] = request['capsules']['original']['sha256']
        _put(members['derived'], 'grant.json', grant)
        episode_request = json.loads(members['derived']['episode/episode-request.json'])
        episode_request.update(grant=grant, grant_sha256=sha256(members['derived']['grant.json']).hexdigest())
        _put(members['derived'], 'episode/episode-request.json', episode_request)
        for phase in ('derive', 'audit'):
            claim = json.loads(members['derived'][f'episode/{phase}-claim.json'])
            completion = json.loads(members['derived'][f'episode/{phase}-completion.json'])
            claim['request_sha256'] = completion['request_sha256'] = sha256(members['derived']['episode/episode-request.json']).hexdigest()
            completion['report_sha256'] = sha256(members['derived'][f'episode/{"derived-report" if phase == "derive" else "audit"}.json']).hexdigest()
            _put(members['derived'], f'episode/{phase}-claim.json', claim)
            _put(members['derived'], f'episode/{phase}-completion.json', completion)
        request['capsules']['derived']['sha256'] = _zip(Path(request['capsules']['derived']['path']), members['derived'], response._SCHEMAS['derived'])
    request_path.write_bytes(cli._bytes(request))
    output = Path(request['output'])
    process = _invoke('produce', request_path, output)
    assert process.returncode == 2, process.stdout
    assert not (output / 'report.json').exists()


def test_output_pin_and_consumed_claim_prevent_replay(tmp_path: Path) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    moved = _invoke('produce', request_path, tmp_path / 'relocated')
    assert moved.returncode == 2 and 'canonical output' in moved.stderr
    first = _invoke('produce', request_path, output)
    assert first.returncode == 0, first.stderr+first.stdout
    before = {p.name: p.read_bytes() for p in output.iterdir()}
    again = _invoke('produce', request_path, output)
    assert again.returncode == 2
    assert before == {p.name: p.read_bytes() for p in output.iterdir()}


def test_cold_auditor_does_not_import_producer_or_native_modules(tmp_path: Path) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    produced = _invoke('produce', request_path, output)
    assert produced.returncode == 0, produced.stderr+produced.stdout
    audited = _invoke('audit', request_path, output, verbose=True)
    assert audited.returncode == 0, audited.stderr+audited.stdout
    for name in ('space_nav.research_central_response', 'tudatpy', 'spiceypy', 'scipy.optimize'):
        assert f"import '{name}'" not in audited.stderr
    assert "import 'space_nav.research_central_response_audit'" in audited.stderr


def test_cold_auditor_refuses_modified_report_and_retains_failure(tmp_path: Path) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    produced = _invoke('produce', request_path, output)
    assert produced.returncode == 0, produced.stderr+produced.stdout
    report = _read(output / 'report.json')
    report['context']['environment']['model_id'] = 'forged'
    (output / 'report.json').write_bytes(cli._bytes(report))
    audited = _invoke('audit', request_path, output)
    assert audited.returncode == 2
    failure = _read(output / 'audit-completion.json')
    assert failure['passed'] is False and failure['first_error']
    assert not (output / 'audit.json').exists()


def test_actual_cold_run_preserves_both_process_and_evidence_outcomes(tmp_path: Path) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    process = _invoke('run', request_path, output)
    assert process.returncode == 0, process.stderr+process.stdout
    result = _read(output / 'episode-completion.json')
    assert result['passed'] is True and result['first_error'] is None
    assert [row['phase'] for row in result['phases']] == ['produce', 'audit']
    assert all(type(row['process']['exit_code']) is int and row['process']['exit_code'] == 0
               for row in result['phases'])
    assert all(row['finished_s'] < row['deadline_s'] for row in result['phases'])
    assert result['finished_s'] < result['deadline_s']
    assert result['model_adopted'] is result['scientific_acceptance'] is False
    assert result['new_native_calls'] == result['new_spice_queries'] == result['optimizer_calls'] == 0
    before = {path.name: path.read_bytes() for path in output.iterdir()}
    repeated = _invoke('run', request_path, output)
    assert repeated.returncode == 2
    assert before == {path.name: path.read_bytes() for path in output.iterdir()}


def test_actual_cold_run_stops_after_failed_producer(tmp_path: Path) -> None:
    request_path, members = _fixtures(tmp_path)
    request = _read(request_path)
    value = json.loads(members['derived']['episode/audit.json'])
    value['report_sha256'] = '0'*64
    _put(members['derived'], 'episode/audit.json', value)
    request['capsules']['derived']['sha256'] = _zip(Path(request['capsules']['derived']['path']), members['derived'], response._SCHEMAS['derived'])
    request_path.write_bytes(cli._bytes(request))
    output = Path(request['output'])
    process = _invoke('run', request_path, output)
    assert process.returncode == 2
    result = _read(output / 'episode-completion.json')
    assert result['passed'] is False and result['first_error']
    assert [row['phase'] for row in result['phases']] == ['produce']
    assert not (output / 'audit-claim.json').exists()
    assert not (output / 'report.json').exists()


def test_existing_other_output_is_refused_before_any_claim(tmp_path: Path) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    output.mkdir()
    (output / 'user-owned.txt').write_text('preserve me')
    for mode in ('produce', 'run'):
        refused = _invoke(mode, request_path, output)
        assert refused.returncode == 2
    assert {path.name for path in output.iterdir()} == {'user-owned.txt'}


def test_invalid_phase_is_refused_before_claim(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='phase must be'):
        response.run_phase('invalid', tmp_path / 'absent.json', tmp_path / 'output')
    assert not (tmp_path / 'output').exists()


@pytest.mark.parametrize('field,value', [('schema', 'wrong'), ('phase', 'audit'), ('source_sha256', {}),
                                        ('start_s', -1.), ('finished_s', 1e30), ('request_sha256', '0'*64)])
def test_audit_rejects_reidentified_producer_receipt(tmp_path: Path, field: str, value: Any) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    produced = _invoke('produce', request_path, output)
    assert produced.returncode == 0, produced.stderr+produced.stdout
    receipt = _read(output / 'produce-completion.json')
    receipt[field] = value
    (output / 'produce-completion.json').write_bytes(cli._bytes(receipt))
    audited = _invoke('audit', request_path, output)
    assert audited.returncode == 2
    assert _read(output / 'audit-completion.json')['passed'] is False
    assert not (output / 'audit.json').exists()


def test_parent_original_deadline_blocks_cold_pair_without_reset(tmp_path: Path) -> None:
    request_path, _ = _fixtures(tmp_path)
    request = _read(request_path)
    now = time.monotonic()
    request.update(start_s=now, deadline_s=now+.01)
    request_path.write_bytes(cli._bytes(request))
    output = Path(request['output'])
    try:
        result = response.run_episode(request_path, output)
    except TimeoutError:
        # The final return/readback can also cross this deliberately tiny cap.
        assert not (output / 'episode-completion.json').exists() or (output / 'episode-veto.json').exists()
    else:
        assert result['passed'] is False
    assert not (output / 'audit-claim.json').exists()


def test_cold_audit_cannot_promote_saved_success_after_parent_failure(tmp_path: Path) -> None:
    request_path, _ = _fixtures(tmp_path)
    request = _read(request_path)
    output = Path(request['output'])
    produced = _invoke('produce', request_path, output)
    assert produced.returncode == 0, produced.stderr+produced.stdout
    (output / 'episode-claim.json').write_bytes(cli._bytes({'schema': 'ariadna-e23-episode-claim-v1'}))
    receipt = _read(output / 'produce-completion.json')
    (output / 'produce-parent.json').write_bytes(cli._bytes({
        'phase': 'produce', 'process': {'exit_code': 2}, 'start_s': receipt['start_s'],
        'finished_s': receipt['finished_s'], 'deadline_s': receipt['deadline_s'],
        'completion_sha256': cli._digest(output / 'produce-completion.json'),
        'report_sha256': receipt['report_sha256']}))
    audited = _invoke('audit', request_path, output)
    assert audited.returncode == 2
    assert 'successful producer parent required' in _read(output / 'audit-completion.json')['first_error']
    assert not (output / 'audit.json').exists()


def test_cold_audit_rejects_late_veto_even_with_success_receipt(tmp_path: Path) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    produced = _invoke('produce', request_path, output)
    assert produced.returncode == 0, produced.stderr+produced.stdout
    (output / 'produce-veto.json').write_bytes(cli._bytes({'first_error': 'saved late finalization'}))
    audited = _invoke('audit', request_path, output)
    assert audited.returncode == 2
    assert _read(output / 'audit-completion.json')['passed'] is False
    assert not (output / 'audit.json').exists()


def test_active_parent_timer_interrupts_first_request_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    read = cli._read
    handler = signal.getsignal(signal.SIGALRM)

    def block_request(path: Path) -> dict[str, Any]:
        if path == request_path:
            time.sleep(2)
        return read(path)

    monkeypatch.setattr(cli, '_read', block_request)
    start = time.monotonic()
    with pytest.raises(TimeoutError, match='outer'):
        response.run_episode(request_path, output, limits={'total': .02})
    assert time.monotonic()-start < .5
    assert not output.exists()
    assert signal.getsignal(signal.SIGALRM) == handler
    assert signal.getitimer(signal.ITIMER_REAL) == (0., 0.)


def test_active_parent_timer_interrupts_claimed_source_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    sources = archive._sources
    write = cli._write
    calls = 0
    source_guard: tuple[float, float] | None = None

    def write_claim_metadata(path: Path, value: object) -> None:
        if path == output / 'episode-claim.json':
            # This protocol fixture uses nondurable temporary claim metadata so
            # fsync latency cannot consume the source-read timer before entry.
            # Preserve canonical bytes/exclusive creation; all other writes stay durable.
            with path.open('xb') as stream:
                stream.write(cli._bytes(value))
        else:
            write(path, value)

    def block_source() -> dict[str, str]:
        nonlocal calls, source_guard
        calls += 1
        if calls == 1:
            source_guard = signal.getitimer(signal.ITIMER_REAL)
            time.sleep(2)
        return sources()

    monkeypatch.setattr(cli, '_write', write_claim_metadata)
    monkeypatch.setattr(archive, '_sources', block_source)
    start = time.monotonic()
    with pytest.raises(TimeoutError):
        response.run_episode(request_path, output, limits={'total': .03})
    assert time.monotonic()-start < .5
    assert calls >= 1
    assert source_guard is not None and source_guard[0] > 0. and source_guard[1] == 0.
    assert (output / 'episode-claim.json').exists()
    assert _read(output / 'episode-completion.json')['passed'] is False
    assert (output / 'episode-veto.json').exists()
    assert not (output / 'produce-claim.json').exists()
    assert signal.getitimer(signal.ITIMER_REAL) == (0., 0.)


def test_active_phase_timer_covers_parent_receipt_readback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    read = cli._read

    def block_parent_readback(path: Path) -> dict[str, Any]:
        if path.name == 'produce-parent.json':
            time.sleep(2)
        return read(path)

    monkeypatch.setattr(cli, '_read', block_parent_readback)
    start = time.monotonic()
    result = response.run_episode(request_path, output, limits={'produce': .4, 'total': 3.})
    assert time.monotonic()-start < 1.5
    assert result['passed'] is False and 'outer' in result['first_error']
    assert (output / 'report.json').exists()
    assert (output / 'produce-veto.json').exists()
    assert not (output / 'audit-claim.json').exists()
    assert signal.getitimer(signal.ITIMER_REAL) == (0., 0.)


def test_active_parent_timer_covers_final_episode_readback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    read = cli._read

    def block_final_readback(path: Path) -> dict[str, Any]:
        if path.name == 'episode-completion.json':
            time.sleep(2)
        return read(path)

    monkeypatch.setattr(cli, '_read', block_final_readback)
    start = time.monotonic()
    with pytest.raises(TimeoutError, match='outer'):
        response.run_episode(request_path, output, limits={'total': .7})
    assert time.monotonic()-start < 1.5
    assert (output / 'audit.json').exists()
    assert (output / 'episode-veto.json').exists()
    assert signal.getitimer(signal.ITIMER_REAL) == (0., 0.)


@pytest.mark.parametrize('receipt', ['produce-parent.json', 'episode-completion.json'])
def test_parent_rejects_receipt_changed_by_artificial_writer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                           receipt: str) -> None:
    request_path, _ = _fixtures(tmp_path)
    output = Path(_read(request_path)['output'])
    write = cli._write

    def corrupt_writer(path: Path, value: object) -> None:
        write(path, value)
        if path.name == receipt:
            changed = _read(path)
            changed['forged'] = True
            path.write_bytes(cli._bytes(changed))

    monkeypatch.setattr(cli, '_write', corrupt_writer)
    if receipt == 'episode-completion.json':
        with pytest.raises(ValueError, match='final episode readback'):
            response.run_episode(request_path, output)
        assert (output / 'episode-veto.json').exists()
    else:
        result = response.run_episode(request_path, output)
        assert result['passed'] is False
        assert 'final parent receipt readback' in result['first_error']
        assert not (output / 'audit-claim.json').exists()
    assert signal.getitimer(signal.ITIMER_REAL) == (0., 0.)


@pytest.mark.parametrize('boundary', ['thread', 'existing-timer'])
def test_actual_cold_parent_rejects_unsupported_timer_caller(boundary: str) -> None:
    code = """
from pathlib import Path
import signal
import threading
from space_nav.research_central_response_cli import run_episode
errors = []
def call():
    try:
        run_episode(Path('/does/not/exist.json'), Path('/does/not/exist-output'))
    except ValueError as exc:
        errors.append(str(exc))
"""
    if boundary == 'thread':
        code += "thread = threading.Thread(target=call)\nthread.start()\nthread.join()\n"
        code += "assert signal.getitimer(signal.ITIMER_REAL) == (0., 0.)\n"
    else:
        code += "signal.setitimer(signal.ITIMER_REAL, 10.)\ncall()\n"
        code += "assert signal.getitimer(signal.ITIMER_REAL)[0] > 9.\nsignal.setitimer(signal.ITIMER_REAL, 0.)\n"
    code += "assert len(errors) == 1 and 'main thread without an existing real timer' in errors[0]\n"
    process = subprocess.run([sys.executable, '-I', '-B', '-c', code], text=True, capture_output=True, timeout=5)
    assert process.returncode == 0, process.stderr

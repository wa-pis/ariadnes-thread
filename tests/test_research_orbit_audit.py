"""Independent E29 evidence checks use artificial goals and archived-free data."""
from copy import deepcopy
from decimal import Decimal, localcontext
import math
from typing import Any

import numpy as np
import pytest

from space_nav import research_orbit_audit as audit
from space_nav import research_orbit_goal as orbit
from space_nav.research_orbit_closure import svd_report, endpoint_diagnostics


def goal() -> orbit.OrbitGoal:
    return orbit.OrbitGoal(123., (0.,)*6, 1e7, .2, .3, .2, .4, 4e13)


def observation(phase: float = .7) -> tuple[dict[str, Any], list[float], dict[str, Any]]:
    target = goal()
    endpoint, _ = orbit.target(target, phase)
    endpoint[0] += 321.
    endpoint[4] -= .002
    record = {'phase_rad': phase, 'phase_hex': phase.hex(), **orbit.residual(target, endpoint, phase)}
    return target.to_record(), endpoint, record


def test_decimal_oracle_circular_exact_axes() -> None:
    data = orbit.OrbitGoal(0., (0.,)*6, 1e7, 0., 0., 0., 0., 4e13).to_record()
    state, derivative = audit.oracle_target(data, 0.)
    assert state[:3] == [Decimal(10000000), Decimal(0), Decimal(0)]
    assert state[3] == 0 and state[5] == 0
    assert derivative[:3] == [Decimal(0), Decimal(10000000), Decimal(0)]
    assert derivative[4] == 0 and derivative[5] == 0
    with localcontext() as context:
        context.prec = 90
        assert abs(state[4]-Decimal(4000000).sqrt()) < Decimal('1e-80')


def test_independent_state_derivative_and_word_checks() -> None:
    data, endpoint, record = observation()
    audit.check_observation(data, endpoint, record)
    low, low_d = audit.oracle_target(data, .7, precision=80)
    high, high_d = audit.oracle_target(data, .7, precision=100)
    with localcontext() as context:
        context.prec = 100
        assert max(abs(a-b) for a, b in zip(low+low_d, high+high_d)) < Decimal('1e-65')


@pytest.mark.parametrize('field,index', [('target_state_si', 0), ('derivative_si_per_rad', 4),
                                        ('residual_si', 0), ('scaled_residual', 5)])
def test_one_ulp_tampering_is_not_hidden_by_parity_tolerance(field: str, index: int) -> None:
    data, endpoint, record = observation()
    record[field][index] = math.nextafter(record[field][index], math.inf)
    with pytest.raises(ValueError):
        audit.check_observation(data, endpoint, record)


def test_mixed_position_velocity_phase_refuses() -> None:
    data, endpoint, record = observation()
    wrong, _ = orbit.target(goal(), .9)
    record['target_state_si'][3:] = wrong[3:]
    with pytest.raises(ValueError, match='target binary words'):
        audit.check_observation(data, endpoint, record)


@pytest.fixture(scope='module')
def initialized() -> tuple[dict[str, Any], list[float], dict[str, Any]]:
    target = goal()
    endpoint, _ = orbit.target(target, .7)
    return target.to_record(), endpoint, orbit.initialize(target, endpoint)


def test_independent_initializer_replay(initialized: tuple[Any, Any, Any]) -> None:
    data, endpoint, trace = initialized
    audit.check_initializer(data, endpoint, trace)


def test_initializer_selected_phase_tamper(initialized: tuple[Any, Any, Any]) -> None:
    data, endpoint, trace = initialized
    corrupt = deepcopy(trace)
    corrupt['selected_visit'] = 1
    with pytest.raises(ValueError, match='best evaluated point'):
        audit.check_initializer(data, endpoint, corrupt)


def test_initializer_missing_first_visit_refuses(initialized: tuple[Any, Any, Any]) -> None:
    data, endpoint, trace = initialized
    corrupt = deepcopy(trace)
    corrupt['visits'] = corrupt['visits'][1:]
    with pytest.raises(ValueError, match='append order'):
        audit.check_initializer(data, endpoint, corrupt)


def test_initializer_partial_trace_preserves_failure_without_selection(initialized: tuple[Any, Any, Any]) -> None:
    data, endpoint, trace = initialized
    partial = deepcopy(trace)
    partial.update(status='failed', attempts=3, visits=partial['visits'][:3], brackets=[], refinements=[],
                   selected_visit=None, selected_phase_rad=None, selected_phase_hex=None, first_error='manufactured stop')
    audit.check_initializer(data, endpoint, partial)
    partial['selected_visit'] = 0
    with pytest.raises(ValueError, match='partial initializer promotion'):
        audit.check_initializer(data, endpoint, partial)


@pytest.mark.parametrize('width,rank', [(6, 6), (7, 6), (6, 3), (7, 0)])
def test_full_svd_self_consistency_and_rank(width: int, rank: int) -> None:
    matrix = np.zeros((6, width))
    for index in range(rank):
        matrix[index, index] = index+1.
    residual = [1., 2., 3., 4., 5., 6.]
    scales = [.25, .25, .1, .25, .25, .1, .25][:width]
    report = svd_report(matrix.tolist(), residual, scales)
    audit.check_svd(matrix.tolist(), residual, report, width)
    assert report['numerical_rank'] == rank
    if width == 7:
        assert len(report['vh']) == 7


@pytest.mark.parametrize('tamper', ['u', 'rank', 'scale', 'singular', 'projection'])
def test_svd_fabrication_rejected(tamper: str) -> None:
    matrix = [[float(i == j) for j in range(7)] for i in range(6)]
    report = svd_report(matrix, [1.]*6, [.25, .25, .1, .25, .25, .1, .25])
    if tamper == 'u':
        report['u'][0][0] += .01
    elif tamper == 'rank':
        report['numerical_rank'] = 3
    elif tamper == 'scale':
        report['matrix_scaled'][0][0] *= 1000
    elif tamper == 'singular':
        report['singular_values'][0] *= 2
    else:
        report['projected_residual'][0] += .1
    with pytest.raises(ValueError):
        audit.check_svd(matrix, [1.]*6, report, 7)


def test_endpoint_diagnostics_and_degenerate_reasons() -> None:
    target = goal()
    endpoint, _ = orbit.target(target, .7)
    inputs = {'dry_mass_kg': 500., 'native': {'prior': {'scenario': {'spacecraft': {'isp_s': 300.}}}}}
    row = {'final_state_si': endpoint, 'final_mass_kg': 600., 'residual_si': [1.]*6}
    report = endpoint_diagnostics(target, row, inputs)
    audit.check_endpoint(target.to_record(), inputs, row, report)
    row['final_state_si'] = [0.]*6
    report = endpoint_diagnostics(target, row, inputs)
    audit.check_endpoint(target.to_record(), inputs, row, report)
    report['specific_energy_m2_s2'] = 0.
    with pytest.raises(ValueError, match='undefined endpoint'):
        audit.check_endpoint(target.to_record(), inputs, row, report)


def test_audit_deadline_checked_before_saved_arithmetic() -> None:
    with pytest.raises(TimeoutError):
        audit.audit({}, {}, deadline_s=10., clock=lambda: 10.)


@pytest.fixture(scope='module')
def complete_trace() -> tuple[dict[str, Any], dict[str, Any]]:
    from test_research_orbit_closure import bundle, Toy, one_batch
    from space_nav.research_orbit_closure import solve
    data = bundle()
    result = solve(data, factory=Toy(data), solver=one_batch, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    return data, result


def test_complete_native_trace_separates_evidence_and_science(complete_trace: tuple[Any, Any]) -> None:
    data, result = complete_trace
    checked = audit.audit(data, result, deadline_s=60., clock=lambda: 0.)
    assert checked['passed'] and checked['complete'] and checked['qualification_only'] is True
    assert checked['native_evaluations'] == 16 and checked['attempted_arcs'] == 48
    assert checked['confirmed_closure'] is False
    assert checked['joint_progress_passed'] is False and checked['command_progress_passed'] is False
    assert checked['scientific_acceptance'] is False


@pytest.mark.parametrize('tamper', ['target', 'phase', 'matrix', 'source', 'selected', 'progress', 'count',
                                    'goal', 'plan', 'svd', 'endpoint', 'profile'])
def test_full_trace_rejects_specific_fabrications(complete_trace: tuple[Any, Any], tamper: str) -> None:
    data, original = complete_trace
    result = deepcopy(original)
    if tamper == 'target':
        value = result['observations'][1]['target_state_si'][0]
        result['observations'][1]['target_state_si'][0] = math.nextafter(value, math.inf)
    elif tamper == 'phase':
        result['observations'][1]['offset_hex'] = .1.hex()
    elif tamper == 'matrix':
        result['jacobians'][0]['matrix_hex'][0][0] = .125.hex()
    elif tamper == 'source':
        result['observations'][1]['source_row_id'] = 0
    elif tamper == 'selected':
        result['selected_row_id'] = 2  # A probe is never an optimizer return.
    elif tamper == 'progress':
        result['progress']['command_progress_passed'] = True
    elif tamper == 'count':
        result['attempted_arcs'] = 718
    elif tamper == 'goal':
        result['goal']['gm_m3_s2'] *= 1.01
    elif tamper == 'plan':
        result['observation_plans'][1]['phase_rad'] += .1
    elif tamper == 'svd':
        result['jacobians'][0]['diagnostics']['seven']['numerical_rank'] = 0
    elif tamper == 'endpoint':
        result['endpoint_diagnostics']['selected']['plane_miss_m'] += 2.
    else:
        result['qualification_only'] = False
    with pytest.raises(ValueError):
        audit.audit(data, result, deadline_s=60., clock=lambda: 0.)


def test_full_239_evaluation_volume_and_tighter_confirmation_audited() -> None:
    from test_research_orbit_closure import bundle, Toy, fit
    from space_nav.research_orbit_closure import solve
    data = bundle(zero=True)

    def full(fun: Any, x: Any, **settings: Any) -> Any:
        for _ in range(18):
            residual = fun(x)
            settings['jac'](x)
        return fit(x, residual, nfev=18, njev=18)

    result = solve(data, factory=Toy(data), solver=full, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    checked = audit.audit(data, result, deadline_s=60., clock=lambda: 0.)
    assert checked['native_evaluations'] == 239 and checked['attempted_arcs'] == 717
    assert checked['jacobian_batches'] == 18 and checked['confirmed_closure'] is True
    assert checked['command_progress_passed'] is False


def test_failed_initializer_audits_partial_evidence_without_native_dispatch(complete_trace: tuple[Any, Any]) -> None:
    data, original = complete_trace
    result = deepcopy(original)
    result.update(status='preflight-refused', first_error='manufactured initializer failure',
                  rows=[], observations=[], observation_plans=[], jacobians=[], callbacks=[],
                  solver_calls=0, objective_requests=0, native_evaluations=0, control_attempts=0,
                  attempted_arcs=0, completed_arcs=0, optimizer=None, selected_row_id=None,
                  phase0_rad=None, phase0_hex=None, closure_candidate=False, final_resources_verified=False,
                  collection_started_monotonic_s=None, collection_finished_monotonic_s=None, collection_elapsed_s=None)
    result['initializer'].update(status='failed', attempts=3, visits=result['initializer']['visits'][:3],
                                 brackets=[], refinements=[], selected_visit=None, selected_phase_rad=None,
                                 selected_phase_hex=None, first_error='manufactured initializer failure')
    checked = audit.audit(data, result, deadline_s=60., clock=lambda: 0.)
    assert checked['passed'] and not checked['complete'] and checked['qualification_only'] is True and checked['native_evaluations'] == 0
    assert checked['confirmed_closure'] is False


@pytest.mark.parametrize('failure', ['native', 'settings', 'mass', 'final'])
def test_first_native_or_final_failure_can_only_validate_partial_evidence(failure: str) -> None:
    from test_research_orbit_closure import bundle, Toy, one_batch
    from space_nav.research_orbit_closure import solve
    data = bundle()
    result = solve(data, factory=Toy(data, failure=failure), solver=one_batch, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'partial-failed'
    checked = audit.audit(data, result, deadline_s=60., clock=lambda: 0.)
    assert checked['passed'] and checked['complete'] is False
    assert checked['confirmed_closure'] is False and checked['scientific_acceptance'] is False


def test_repeat_disagreement_refuses_scientific_audit_even_for_partial_process() -> None:
    from test_research_orbit_closure import bundle, Toy, one_batch
    from space_nav.research_orbit_closure import solve
    data = bundle()
    result = solve(data, factory=Toy(data, failure='repeat'), solver=one_batch, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'partial-failed' and result['closure_candidate'] is False
    with pytest.raises(ValueError, match='original replay gates'):
        audit.audit(data, result, deadline_s=60., clock=lambda: 0.)


def lsmr_recipe() -> dict[str, Any]:
    return {'method': 'trf', 'tr_solver': 'lsmr', 'loss': 'linear',
            'x_scale': [.25, .25, .1, .25, .25, .1, .25],
            'ftol': 1e-8, 'xtol': 1e-8, 'gtol': 1e-8, 'max_nfev': 18,
            'verbose': 0, 'workers': None,
            'tr_options': {'regularize': True, 'damp': 0.0, 'atol': 1e-12, 'btol': 1e-12,
                           'conlim': 1e8, 'maxiter': 7, 'show': False}}


def test_independent_lsmr_recipe_accepts_only_explicit_adopted_settings() -> None:
    audit.check_solver_recipe(lsmr_recipe())


@pytest.mark.parametrize('field,value', [('regularize', False), ('regularize', 1), ('damp', .1),
    ('damp', 0), ('atol', 1e-8), ('btol', 1e-8), ('conlim', 1e12), ('maxiter', 8), ('maxiter', True),
    ('show', True), ('show', 0), ('extra', 1)])
def test_lsmr_recipe_rejects_tampered_inner_options(field: str, value: Any) -> None:
    settings = lsmr_recipe()
    settings['tr_options'][field] = value
    with pytest.raises(ValueError, match='pinned TRF[+]LSMR recipe'):
        audit.check_solver_recipe(settings)


@pytest.mark.parametrize('damage', ['exact', 'implicit-options', 'extra-settings', 'more-requests', 'changed-scale'])
def test_lsmr_recipe_does_not_relabel_or_retune_prior_exact_method(damage: str) -> None:
    settings = lsmr_recipe()
    if damage == 'exact':
        settings['tr_solver'] = 'exact'
        settings.pop('tr_options')
    elif damage == 'implicit-options':
        settings.pop('tr_options')
    elif damage == 'extra-settings':
        settings['jac_sparsity'] = None
    elif damage == 'more-requests':
        settings['max_nfev'] = 19
    else:
        settings['x_scale'][-1] = .5
    with pytest.raises(ValueError, match='pinned TRF[+]LSMR recipe'):
        audit.check_solver_recipe(settings)


def test_old_exact_method_identity_is_not_silently_adopted(complete_trace: tuple[Any, Any]) -> None:
    data, original = complete_trace
    for field in ('bundle', 'result'):
        bundle, result = deepcopy(data), deepcopy(original)
        (bundle if field == 'bundle' else result)['method'] = 'native-trf-free-mars-phase-v1'
        with pytest.raises(ValueError, match='schema/method'):
            audit.audit(bundle, result, deadline_s=60., clock=lambda: 0.)

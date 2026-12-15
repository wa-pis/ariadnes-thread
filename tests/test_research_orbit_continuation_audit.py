"""Independent ADR0398 continuation checks; manufactured endpoints only."""
from __future__ import annotations

from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
import math
from typing import Any

import pytest
from space_nav import research_orbit_audit as audit
from space_nav import research_orbit_closure as producer
from space_nav import research_orbit_goal as orbit
from space_nav import research_sensitivity as sensitivity
from test_research_native_closure import Toy
from test_research_native_closure_cli import _fill
from test_research_orbit_continuation import block, successor
from test_research_orbit_closure import one_batch
from test_research_orbit_epoch_span import bundle as epoch_bundle
from test_research_orbit_span import repin


@pytest.fixture(scope='module')
def complete() -> tuple[dict[str, Any], dict[str, Any]]:
    data, result = block()
    checked = audit.audit(data, result, deadline_s=60., clock=lambda: 0.)
    assert checked['passed'] and checked['complete'] and not checked['confirmed_closure']
    return data, result


def test_decimal_exact_cost_oracle_and_false_old_progress(complete: tuple[Any, Any]) -> None:
    data, result = complete
    saved = deepcopy(data), deepcopy(result)
    report = audit.check_continuation(data, result)
    observations = [result['observations'][report[key]] for key in ('baseline_row_id', 'returned_repeat_id')]
    with localcontext() as context:
        context.prec = 200
        costs = [sum((Decimal.from_float(value)**2 for value in observation['scaled_residual']), Decimal())/2
                 for observation in observations]
    assert Fraction(report['baseline_cost_fraction']) == Fraction(costs[0])
    assert Fraction(report['returned_cost_fraction']) == Fraction(costs[1])
    assert Fraction(report['reduction_fraction']) == Fraction(costs[0])-Fraction(costs[1]) > 0
    assert report['eligible'] and report['reason'] is None
    assert report['baseline_row_id'] == 1 and report['baseline_phase_hex'] == result['phase0_hex']
    assert report['returned_position_miss_m'] > report['baseline_position_miss_m']
    assert report['returned_velocity_miss_m_s'] < report['baseline_velocity_miss_m_s']
    assert not result['progress']['joint_progress_passed'] and not result['progress']['command_progress_passed']
    assert not report['scientific_acceptance'] and not report['model_adopted']
    assert producer.research_continuation(data, result) == report
    assert (data, result) == saved


def test_optional_source_preserves_anchor_and_uses_latest_seed(complete: tuple[Any, Any]) -> None:
    data, result = complete
    updated = successor(data, result)
    old = deepcopy(updated)
    audit._span_input(updated)
    assert updated['seed']['parameters_hex'] != updated['provenance']['continuation_source']['anchor_seed']['parameters_hex']
    assert updated['provenance']['restart_seed_row_sha256'] == audit._pin(data['seed'])
    assert updated['provenance']['locality_basis']['source_row_sha256'] == audit._pin(data['seed'])
    assert updated == old


@pytest.mark.parametrize('damage', [
    'extra', 'schema', 'capsule-pin', 'request-pin', 'bundle-pin', 'result-pin', 'audit-pin',
    'seed-pin', 'seed-id-bool', 'selected-id-bool', 'selected-id', 'phase', 'process',
    'anchor-state', 'anchor-id', 'anchor-pin', 'working-id', 'working-parent', 'working-role',
    'report-extra', 'report-schema', 'report-bundle', 'report-result', 'report-selected', 'report-repeat',
    'report-phase', 'report-component-bool', 'report-component-infinite', 'report-component-noncanonical',
    'report-cost', 'report-cost-noncanonical', 'report-reduction', 'report-eligible', 'report-reason',
    'report-status-bool', 'report-count-bool', 'report-mass', 'report-mission', 'report-returned-norm',
])
def test_source_anchor_working_seed_and_report_tampering_refuse(complete: tuple[Any, Any], damage: str) -> None:
    data, result = complete
    updated = successor(data, result)
    proof = updated['provenance']['continuation_source']
    report = proof['research_eligibility']
    if damage == 'extra':
        proof['unknown'] = True
    elif damage == 'schema':
        proof['schema'] = 'future'
    elif damage in ('capsule-pin', 'request-pin', 'audit-pin', 'seed-pin'):
        key = 'seed_row_sha256' if damage == 'seed-pin' else damage.removesuffix('-pin')+'_sha256'
        proof[key] = 'z'*64
    elif damage in ('bundle-pin', 'result-pin'):
        proof[damage.removesuffix('-pin')+'_sha256'] = 'e'*64
    elif damage in ('seed-id-bool', 'selected-id-bool'):
        proof['seed_row_id' if damage.startswith('seed') else 'selected_row_id'] = False
    elif damage == 'selected-id':
        proof['selected_row_id'] -= 1
    elif damage == 'phase':
        proof['phase_hex'] = math.nextafter(float.fromhex(proof['phase_hex']), math.inf).hex()
    elif damage == 'process':
        proof['process_passed'] = False
    elif damage in ('anchor-state', 'anchor-id'):
        if damage == 'anchor-state':
            proof['anchor_seed']['final_state_si'][0] += 1.
        else:
            proof['anchor_seed']['id'] = True
    elif damage == 'anchor-pin':
        updated['provenance']['restart_seed_row_sha256'] = 'd'*64
    elif damage.startswith('working-'):
        key = damage.removeprefix('working-')
        updated['seed'][key] = 'probe' if key == 'role' else 0
        proof['seed_row_sha256'] = audit._pin(updated['seed'])
    elif damage == 'report-extra':
        report['future'] = True
    elif damage == 'report-schema':
        report['schema'] = 'future'
    elif damage in ('report-bundle', 'report-result'):
        report[damage.removeprefix('report-')+'_sha256'] = 'e'*64
    elif damage in ('report-selected', 'report-repeat'):
        report['selected_row_id' if damage.endswith('selected') else 'returned_repeat_id'] -= 1
    elif damage == 'report-phase':
        report['returned_phase_hex'] = (.1).hex()
    elif damage.startswith('report-component-'):
        report['returned_scaled_residual_hex'][0] = {
            'report-component-bool': False, 'report-component-infinite': 'inf',
            'report-component-noncanonical': '0x1p+0'}[damage]
    elif damage in ('report-cost', 'report-cost-noncanonical'):
        report['returned_cost_fraction'] = '0' if damage == 'report-cost' else '02/2'
    elif damage == 'report-reduction':
        report['reduction_fraction'] = '0'
    elif damage == 'report-eligible':
        report['eligible'] = False
    elif damage == 'report-reason':
        report['reason'] = 'not-solver-limit'
    elif damage == 'report-status-bool':
        report['optimizer_status'] = False
    elif damage == 'report-count-bool':
        report['objective_requests'] = True
    elif damage == 'report-mass':
        report['nominal_mass_margin_kg'] += 1.
    elif damage == 'report-mission':
        report['scientific_acceptance'] = True
    else:
        report['returned_position_miss_m'] += 1.
    with pytest.raises(ValueError):
        audit._span_input(updated)


@pytest.mark.parametrize('damage', [
    'partial', 'no-return', 'probe-selection', 'repeat-state', 'repeat-mass', 'repeat-control',
    'repeat-parent-bool', 'selected-bool', 'baseline-offset', 'baseline-physical-seed', 'phase-origin',
    'component-bool', 'component-infinite', 'component-rounded', 'target', 'parameter-noncanonical',
    'nfev-mismatch', 'count-bool', 'status-bool', 'status-success', 'raw-bundle', 'raw-bound',
])
def test_corrupt_or_unreturned_source_is_not_a_research_decision(complete: tuple[Any, Any], damage: str) -> None:
    data, original = complete
    result = deepcopy(original)
    selected, repeated = result['selected_row_id'], result['verification']['returned_repeat_id']
    baseline = result['observations'][1]
    if damage == 'partial':
        result.update(status='partial-failed', first_error='manufactured failed arc')
    elif damage == 'no-return':
        result['optimizer'] = None
    elif damage == 'probe-selection':
        result['selected_row_id'] = result['jacobians'][0]['probe_ids'][0]
    elif damage == 'repeat-state':
        result['rows'][repeated]['final_state_si'][0] += .001
    elif damage == 'repeat-mass':
        result['rows'][repeated]['final_mass_kg'] += 1e-8
    elif damage == 'repeat-control':
        result['rows'][repeated]['controls_hex'][0] = (.1).hex()
    elif damage == 'repeat-parent-bool':
        result['rows'][repeated]['parent'] = True
    elif damage == 'selected-bool':
        result['selected_row_id'] = True
    elif damage == 'baseline-offset':
        baseline['offset_hex'] = (.1).hex()
    elif damage == 'baseline-physical-seed':
        baseline['parameters_hex'][0] = (.1).hex()
    elif damage == 'phase-origin':
        result['phase0_hex'] = (.1).hex()
    elif damage in ('component-bool', 'component-infinite', 'component-rounded'):
        result['observations'][selected]['scaled_residual'][0] = {
            'component-bool': False, 'component-infinite': math.inf,
            'component-rounded': round(result['observations'][selected]['scaled_residual'][0], 3)}[damage]
    elif damage == 'target':
        result['observations'][selected]['target_state_si'][0] += 1.
    elif damage == 'parameter-noncanonical':
        result['observations'][selected]['parameters_hex'][0] = '0x1p+0'
    elif damage == 'nfev-mismatch':
        result['optimizer']['nfev'] -= 1
    elif damage == 'count-bool':
        result['objective_requests'] = True
    elif damage == 'status-bool':
        result['optimizer']['status'] = False
    elif damage == 'status-success':
        result['optimizer']['success'] = True
    elif damage == 'raw-bundle':
        result['bundle_sha256'] = '0'*64
    else:
        result['bounds']['lower_hex'][0] = (-1.).hex()
    with pytest.raises(ValueError):
        audit.check_continuation(data, result)


@pytest.mark.parametrize(('move', 'status', 'count', 'zero', 'reason'), [
    ('same', 0, 18, False, 'identical-six-controls'),
    ('flat', 0, 18, False, 'nonpositive-weighted-cost-reduction'),
    ('increase', 0, 18, False, 'nonpositive-weighted-cost-reduction'),
    ('tradeoff', 1, 18, False, 'not-solver-limit'),
    ('same', 0, 1, False, 'not-solver-limit'),
    ('boundary', 0, 18, False, 'outside-strict-interior'),
    ('same', 0, 18, True, 'nominal-closure'),
])
def test_authentic_ineligible_source_matches_independent_stop_reason(
        move: str, status: int, count: int, zero: bool, reason: str) -> None:
    data, result = block(move=move, status=status, count=count, zero=zero)
    saved = deepcopy(data), deepcopy(result)
    report = audit.check_continuation(data, result)
    assert not report['eligible'] and report['reason'] == reason
    assert producer.research_continuation(data, result) == report
    assert (data, result) == saved


def test_ordinary_audit_has_no_new_research_report_field(complete: tuple[Any, Any]) -> None:
    data, result = complete
    report = audit.audit(data, result, deadline_s=60., clock=lambda: 0.)
    assert report['schema'] == 'ariadna-e29-span-audit-v1'
    assert not any('continuation' in key for key in report)


@pytest.mark.parametrize('damage', ['physical-parameters', 'controls', 'state', 'mass', 'historical-phase'])
def test_coherent_baseline_substitution_still_requires_exact_incoming_seed(
        complete: tuple[Any, Any], damage: str) -> None:
    data, original = complete
    result = deepcopy(original)
    baseline, row = result['observations'][1], result['rows'][1]
    if damage == 'physical-parameters':
        baseline['parameters'][0] += .001
        baseline['parameters_hex'] = [value.hex() for value in baseline['parameters']]
        row['parameters'] = baseline['parameters'][:6]
        row['parameters_hex'] = baseline['parameters_hex'][:6]
        controls = sensitivity.controls(row['parameters'], data['inputs']['maximum_burn_s'])
        row.update(controls=controls, controls_hex=[value.hex() for value in controls])
    elif damage == 'controls':
        row['controls'][0] += .001
        row['controls_hex'] = [value.hex() for value in row['controls']]
    elif damage == 'state':
        row['final_state_si'][0] += .001
        row['boundary_states_si'][-1] = list(row['final_state_si'])
    elif damage == 'mass':
        row['final_mass_kg'] = math.nextafter(row['final_mass_kg'], math.inf)
        row['boundary_masses_kg'][-1] = row['final_mass_kg']
    else:
        baseline['parameters'][-1] = .25
        baseline['parameters_hex'][-1] = (.25).hex()
        baseline['offset_hex'] = (.25).hex()
        total = result['phase0_rad']+.25
        baseline['sum_hex'] = total.hex()
        phase = total % math.tau
        baseline.update(phase_rad=phase, phase_hex=phase.hex())
    baseline.update(orbit.residual(orbit.from_record(data['goal']), row['final_state_si'], baseline['phase_rad']))
    # The target, derivative and rounded residuals remain internally consistent.
    audit.check_observation(data['goal'], row['final_state_si'], baseline)
    with pytest.raises(ValueError):
        audit.check_continuation(data, result)


@pytest.mark.parametrize('method', ['native-trf-lsmr-free-mars-phase-v1',
                                  'native-trf-lsmr-measured-span-v1',
                                  'native-fixed-center-secant-locality-v1'])
def test_continuation_proof_is_rejected_by_non_epoch_audit_methods(complete: tuple[Any, Any], method: str) -> None:
    data, result = complete
    changed = deepcopy(data)
    changed['method'] = method
    changed['provenance']['continuation_source'] = successor(data, result)['provenance']['continuation_source']
    with pytest.raises(ValueError, match='requires epoch method'):
        audit.audit(changed, result, deadline_s=60., clock=lambda: 0.)


@pytest.mark.parametrize(('point', 'lower', 'upper'), [
    ([0.], [-1.], [1.]),
    ([math.nextafter(-1., math.inf)], [-1.], [1.]),
    ([math.nextafter(1., -math.inf)], [-1.], [1.]),
    ([-1.+1e-10], [-1.], [1.]),
    ([1.-1e-10], [-1.], [1.]),
    ([math.nextafter(-math.pi, math.inf), math.nextafter(math.pi, -math.inf)], [-math.pi]*2, [math.pi]*2),
    ([7.5e-11], [0.], [1.5e-10]),  # Both active: the second, upper mask wins.
    ([0.], [-1e-12], [1e-12]),  # The prescribed adjustment needs midpoint fallback.
    ([1.], [1.], [math.nextafter(1., math.inf)]),
    ([-0., 0.], [-1., -math.inf], [1., math.inf]),
])
def test_pinned_scipy_first_point_is_an_independent_binary64_oracle(
        point: list[float], lower: list[float], upper: list[float]) -> None:
    import numpy as np
    import scipy
    from scipy.optimize._lsq.common import make_strictly_feasible
    assert scipy.__version__ == '1.17.1'
    oracle = make_strictly_feasible(np.array(point), np.array(lower), np.array(upper))
    assert [value.hex() for value in audit._continuation_start(point, lower, upper)] == [float(value).hex() for value in oracle]


def _near_bound_bundle() -> dict[str, Any]:
    data = epoch_bundle(zero=False)
    _, _, _, _, upper = producer._validate(data)
    point = sensitivity.decode(data['seed']['parameters_hex'])
    point[2] = math.nextafter(upper[2], -math.inf)
    controls = sensitivity.controls(point, data['inputs']['maximum_burn_s'])
    data['seed'].update(parameters=point, parameters_hex=[value.hex() for value in point],
                        controls=controls, controls_hex=[value.hex() for value in controls])
    _fill(data['inputs'], data['seed'], list(data['seed']['final_state_si']))
    repin(data)
    return data


def test_genuine_pinned_trf_first_fun_can_adjust_strictly_interior_incoming_seed() -> None:
    from scipy.optimize import least_squares
    data = _near_bound_bundle()
    starts = []

    def solver(fun: Any, point: Any, **settings: Any) -> Any:
        def capture(actual: Any) -> Any:
            starts.append(list(actual))
            return fun(actual)
        return least_squares(capture, point, **settings)

    result = producer.solve(data, factory=Toy(data), solver=solver, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    baseline = result['observations'][1]
    incoming = sensitivity.decode(data['seed']['parameters_hex'])+[0.]
    lower, upper = [[float.fromhex(word) for word in result['bounds'][name]] for name in ('lower_hex', 'upper_hex')]
    predicted = audit._continuation_start(incoming, lower, upper)
    assert baseline['parameters_hex'] == [value.hex() for value in starts[0]] == [value.hex() for value in predicted]
    assert baseline['parameters_hex'][:6] != data['seed']['parameters_hex']
    assert result['rows'][0]['final_state_si'] == data['seed']['final_state_si']
    assert result['rows'][1]['final_state_si'] != data['seed']['final_state_si']
    assert result['rows'][1]['final_mass_kg'] != data['seed']['final_mass_kg']
    assert baseline['phase_hex'] == result['phase0_hex']
    assert audit.check_continuation(data, result) == producer.research_continuation(data, result)


def test_unadjusted_arbitrary_first_fun_refuses_when_pinned_trf_would_adjust() -> None:
    data = _near_bound_bundle()
    result = producer.solve(data, factory=Toy(data), solver=one_batch, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    with pytest.raises(ValueError, match='prescribed first fresh-phase TRF objective'):
        audit.check_continuation(data, result)


@pytest.mark.parametrize('damage', ['parameters', 'controls', 'state', 'mass'])
def test_incoming_seed_first_replay_always_remains_exact(complete: tuple[Any, Any], damage: str) -> None:
    data, original = complete
    result = deepcopy(original)
    row = result['rows'][0]
    if damage in ('parameters', 'controls'):
        row[damage+'_hex'][0] = math.nextafter(float.fromhex(row[damage+'_hex'][0]), math.inf).hex()
    elif damage == 'state':
        row['final_state_si'][0] = math.nextafter(row['final_state_si'][0], math.inf)
    else:
        row['final_mass_kg'] = math.nextafter(row['final_mass_kg'], math.inf)
    with pytest.raises(ValueError, match='exact incoming replay'):
        audit.check_continuation(data, result)

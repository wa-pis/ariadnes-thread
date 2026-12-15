"""Manufactured continuation qualification; no saved mission or native data."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import math
from typing import Any

import pytest
from space_nav import research_central_trial_native as ledger
from space_nav import research_orbit_closure as producer
from space_nav import research_orbit_goal as goal
from space_nav import research_sensitivity as sensitivity
from test_research_native_closure import Toy
from test_research_orbit_closure import fit, one_batch
from test_research_orbit_epoch_span import bundle


def block(*, move: str = 'tradeoff', count: int = 18, status: int = 0,
          zero: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    data = bundle(zero=zero)

    def solver(fun: Any, x: list[float], **settings: Any) -> Any:
        residual = fun(x)
        settings['jac'](x)
        trial = list(x)
        if move != 'same':
            trial[0] += math.copysign(.001, residual[0])
        if move == 'tradeoff':
            axis = max(range(3, 6), key=lambda index: abs(residual[index]))
            trial[axis] -= math.copysign(.001, residual[axis])
        if move == 'boundary':
            trial[0] = settings['bounds'][0][0]
        for _ in range(count-1):
            residual = fun(trial)
        return fit(trial, residual, nfev=count, njev=1, status=status)

    result = producer.solve(data, factory=Toy(data, slope=0. if move == 'flat' else 100.),
                            solver=solver, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    return data, result


@pytest.fixture(scope='module')
def complete() -> tuple[dict[str, Any], dict[str, Any]]:
    return block()


def successor(data: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    report = producer.research_continuation(data, result)
    updated = deepcopy(data)
    row_id = result['verification']['returned_repeat_id']
    updated['seed'] = deepcopy(result['rows'][row_id])
    updated['provenance']['continuation_source'] = {
        'schema': 'ariadna-e29-continuation-source-v1', 'capsule_sha256': 'a'*64,
        'request_sha256': 'b'*64, 'bundle_sha256': ledger._pin(data),
        'result_sha256': ledger._pin(result), 'audit_sha256': 'c'*64,
        'seed_row_sha256': ledger._pin(updated['seed']), 'seed_row_id': row_id,
        'selected_row_id': result['selected_row_id'], 'phase_hex': report['returned_phase_hex'],
        'process_passed': True, 'anchor_seed': deepcopy(data['seed']), 'research_eligibility': report}
    return updated


def near_bound_data() -> dict[str, Any]:
    """Place an artificial valid saved seed inside TRF's initial adjustment band."""
    data = bundle(zero=True)
    _, point, _, _, upper = producer._validate(data)
    point[2] = math.nextafter(upper[2], -math.inf)
    commands = sensitivity.controls(point, data['inputs']['maximum_burn_s'])
    initial, rate = data['inputs']['initial_mass_kg'], data['inputs']['mass_rate_kg_s']
    first, last = initial-rate*commands[2], initial-rate*(commands[2]+commands[5])
    data['seed'].update(parameters_hex=sensitivity.words(point), controls_hex=sensitivity.words(commands),
                        final_mass_kg=last, boundary_masses_kg=[initial, first, first, last])
    pin = ledger._pin(data['seed'])
    data['provenance']['restart_seed_row_sha256'] = pin
    data['provenance']['locality_basis']['source_row_sha256'] = pin
    return data


@pytest.mark.parametrize(('value', 'lower', 'upper'), [
    (0., 0., 1.), (1., 0., 1.), (math.nextafter(0., math.inf), 0., 1.),
    (1e-10, 0., 1.), (math.nextafter(1e-10, math.inf), 0., 1.), (.5, 0., 1.),
    (1000.+5e-8, 1000., 1001.), (1001.-5e-8, 1000., 1001.),
    (5e-13, 0., 1e-12), (2e-13, 0., 1e-12),
    (-1000.-5e-8, -1001., -1000.),
])
def test_pinned_initial_point_words_match_actual_scipy_masks_ties_and_midpoint(
        value: float, lower: float, upper: float) -> None:
    import numpy as np
    from scipy.optimize._lsq.common import make_strictly_feasible
    seed, lo, hi = [value]*7, [lower]*7, [upper]*7
    expected = make_strictly_feasible(np.array(seed), np.array(lo), np.array(hi))
    assert sensitivity.words(producer._initial_point(seed, lo, hi)) == [float(v).hex() for v in expected]
    assert seed == [value]*7 and lo == [lower]*7 and hi == [upper]*7


def test_actual_pinned_first_fun_near_bound_is_distinct_from_exact_saved_seed() -> None:
    from space_nav.research_orbit_audit import check_continuation
    data = near_bound_data()
    _, point, _, lower, upper = producer._validate(data)
    expected = producer._initial_point(point+[0.], lower+[-math.tau], upper+[math.tau])
    assert expected[:6] != point and expected[-1].hex() == 0.0.hex()
    result = producer.solve(data, factory=Toy(data), deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    first = next(item for item in result['observations'] if item['role'] == 'objective')
    assert first['parameters_hex'] == sensitivity.words(expected)
    assert result['rows'][first['id']]['final_state_si'] != data['seed']['final_state_si']
    for key in ('parameters_hex', 'controls_hex', 'final_state_si', 'final_mass_kg'):
        assert result['rows'][0][key] == data['seed'][key]
    actual = producer.research_continuation(data, result)
    assert actual == check_continuation(data, result)
    assert not actual['eligible'] and actual['reason'] == 'nominal-closure'


def test_arbitrary_near_bound_first_objective_adjustment_is_refused() -> None:
    data = near_bound_data()
    result = producer.solve(data, factory=Toy(data), solver=one_batch,
                            deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    with pytest.raises(ValueError, match='first pinned TRF objective'):
        producer.research_continuation(data, result)


def test_joint_exact_cost_tradeoff_is_independent_of_strict_progress_flags(
        complete: tuple[dict[str, Any], dict[str, Any]]) -> None:
    data, result = complete
    original = deepcopy(data), deepcopy(result)
    report = producer.research_continuation(data, result)
    assert set(report) == producer.CONTINUATION_REPORT_KEYS
    assert report['eligible'] and report['reason'] is None
    assert not result['progress']['joint_progress_passed']
    assert not result['progress']['command_progress_passed']
    assert report['returned_position_miss_m'] > report['baseline_position_miss_m']
    assert report['returned_velocity_miss_m_s'] < report['baseline_velocity_miss_m_s']
    costs = [sum((Fraction(float.fromhex(word))**2 for word in report[key]), Fraction())/2
             for key in ('baseline_scaled_residual_hex', 'returned_scaled_residual_hex')]
    assert [str(value) for value in (*costs, costs[0]-costs[1])] == [report[key] for key in
        ('baseline_cost_fraction', 'returned_cost_fraction', 'reduction_fraction')]
    assert report['result_sha256'] == ledger._pin(result)
    assert not report['scientific_acceptance'] and not report['model_adopted']
    assert (data, result) == original


def test_new_working_seed_keeps_the_immutable_anchor_and_fresh_phase(
        complete: tuple[dict[str, Any], dict[str, Any]]) -> None:
    data, result = complete
    updated = successor(data, result)
    original = deepcopy(updated)
    producer._validate(updated)
    assert updated['seed']['id'] != updated['provenance']['restart_seed_row_id']
    assert updated['provenance']['locality_basis'] == data['provenance']['locality_basis']
    new = producer.solve(updated, factory=Toy(updated), solver=one_batch,
                         deadline_s=1320., clock=lambda: 0.)
    assert new['status'] == 'completed', new['first_error']
    assert new['seed_parameters_hex'][:6] == updated['seed']['parameters_hex']
    assert new['seed_parameters_hex'][-1] == (0.).hex()
    assert new['initializer']['selected_phase_hex'] == new['phase0_hex']
    assert updated['provenance']['continuation_source']['phase_hex'] == result['observations'][
        result['verification']['returned_repeat_id']]['phase_hex']
    assert updated == original


def test_independent_checker_reconstructs_the_same_exact_decision(
        complete: tuple[dict[str, Any], dict[str, Any]]) -> None:
    from space_nav.research_orbit_audit import _span_input, check_continuation
    data, result = complete
    assert check_continuation(data, result) == producer.research_continuation(data, result)
    updated = successor(data, result)
    _, _, _, lower, upper = producer._validate(updated)
    assert _span_input(updated)[2:] == (lower, upper)


@pytest.mark.parametrize(('move', 'status', 'count', 'reason'), [
    ('same', 0, 18, 'identical-six-controls'),
    ('flat', 0, 18, 'nonpositive-weighted-cost-reduction'),
    ('increase', 0, 18, 'nonpositive-weighted-cost-reduction'),
    ('tradeoff', 1, 18, 'not-solver-limit'),
    ('tradeoff', 0, 2, 'not-solver-limit'),
    ('boundary', 0, 18, 'outside-strict-interior'),
])
def test_authentic_ineligible_returns_stop_without_rewriting_old_flags(
        move: str, status: int, count: int, reason: str) -> None:
    data, result = block(move=move, status=status, count=count)
    old = deepcopy(result)
    report = producer.research_continuation(data, result)
    assert not report['eligible'] and report['reason'] == reason
    assert result == old


def test_exact_zero_nominal_root_stops_fitting_without_second_confirmation() -> None:
    data, result = block(move='same', zero=True)
    report = producer.research_continuation(data, result)
    assert not report['eligible'] and report['reason'] == 'nominal-closure'
    assert report['baseline_cost_fraction'] == report['returned_cost_fraction'] == '0'
    assert report['reduction_fraction'] == '0'
    assert sum(row['role'] == 'returned-tighter' for row in result['rows']) == 1


@pytest.mark.parametrize('mutation', [
    'partial', 'probe', 'repeat-parent', 'repeat-state', 'repeat-mass', 'phase',
    'operand', 'nfev', 'objective-count', 'native-count', 'bool-id', 'science',
])
def test_missing_corrupt_or_probe_return_is_integrity_refusal(
        complete: tuple[dict[str, Any], dict[str, Any]], mutation: str) -> None:
    data, source = complete
    result = deepcopy(source)
    repeat = result['verification']['returned_repeat_id']
    selected = result['selected_row_id']
    if mutation == 'partial':
        result.update(status='partial-failed', first_error='manufactured failed arc')
    elif mutation == 'probe':
        result['selected_row_id'] = next(row['id'] for row in result['rows'] if row['role'] == 'probe')
    elif mutation == 'repeat-parent':
        result['rows'][repeat]['parent'] = repeat
    elif mutation == 'repeat-state':
        result['rows'][repeat]['final_state_si'][0] = math.nextafter(result['rows'][repeat]['final_state_si'][0], math.inf)
    elif mutation == 'repeat-mass':
        result['rows'][repeat]['final_mass_kg'] = math.nextafter(result['rows'][repeat]['final_mass_kg'], math.inf)
    elif mutation == 'phase':
        result['observations'][repeat]['phase_hex'] = (0.).hex()
    elif mutation == 'operand':
        result['observations'][selected]['scaled_residual'][0] += 1.
    elif mutation == 'nfev':
        result['optimizer']['nfev'] = 17
    elif mutation == 'objective-count':
        result['objective_requests'] = 17
    elif mutation == 'native-count':
        result['native_evaluations'] = True
    elif mutation == 'bool-id':
        result['selected_row_id'] = True
    elif mutation == 'science':
        result['scientific_acceptance'] = True
    with pytest.raises(ValueError):
        producer.research_continuation(data, result)


@pytest.mark.parametrize('mutation', ['state', 'mass', 'local-phase'])
def test_coherent_baseline_substitutions_cannot_replace_the_fresh_incoming_seed(
        complete: tuple[dict[str, Any], dict[str, Any]], mutation: str) -> None:
    data, original = complete
    result = deepcopy(original)
    index = next(row['id'] for row in result['rows'] if row['role'] == 'objective')
    row, observed = result['rows'][index], result['observations'][index]
    if mutation == 'state':
        row['final_state_si'][0] += 1.
        row['boundary_states_si'][-1] = list(row['final_state_si'])
        row['residual_si'] = [a-b for a, b in zip(row['final_state_si'], data['inputs']['target_state_si'])]
        row['scaled_residual'] = [value/unit for value, unit in zip(row['residual_si'], sensitivity.SCALES)]
    elif mutation == 'mass':
        # Preserve the physical mass ledger; replace only the authenticated seed
        # mass so the same-control baseline can no longer join it exactly.
        data = deepcopy(data)
        data['seed']['final_mass_kg'] = math.nextafter(data['seed']['final_mass_kg'], math.inf)
        result['bundle_sha256'] = ledger._pin(data)
    else:
        observed['parameters'][-1] = .001
        observed['parameters_hex'][-1] = (.001).hex()
        observed.update(offset_hex=(.001).hex(), sum_hex=(result['phase0_rad']+.001).hex(),
                        phase_rad=goal.canonical_phase(result['phase0_rad'], .001))
        observed['phase_hex'] = observed['phase_rad'].hex()
    observed.update(goal.residual(goal.from_record(data['goal']), row['final_state_si'], observed['phase_rad']))
    with pytest.raises(ValueError):
        producer.research_continuation(data, result)


@pytest.mark.parametrize('mutation', [
    'anchor', 'seed', 'seed-bool-id', 'source-bool-id', 'report-bool-id', 'pin', 'phase',
    'cost', 'word', 'eligibility', 'process', 'extra', 'method', 'mass-margin',
    'anchor-bool-id', 'seed-role', 'seed-profile', 'seed-parent-bool', 'legacy-method',
])
def test_source_proof_refuses_anchor_replacement_and_invalid_joins(
        complete: tuple[dict[str, Any], dict[str, Any]], mutation: str) -> None:
    updated = successor(*complete)
    proof = updated['provenance']['continuation_source']
    if mutation == 'anchor':
        proof['anchor_seed'] = deepcopy(updated['seed'])
    elif mutation == 'anchor-bool-id':
        proof['anchor_seed']['id'] = False
    elif mutation == 'seed':
        updated['seed']['final_state_si'][0] += 1.
    elif mutation == 'seed-bool-id':
        updated['seed']['id'] = True
    elif mutation == 'source-bool-id':
        proof['selected_row_id'] = True
    elif mutation == 'report-bool-id':
        proof['research_eligibility']['baseline_row_id'] = True
    elif mutation == 'pin':
        proof['result_sha256'] = 'f'*64
    elif mutation == 'phase':
        proof['phase_hex'] = '-0x0.0p+0'
    elif mutation == 'cost':
        proof['research_eligibility']['reduction_fraction'] = '0'
    elif mutation == 'word':
        proof['research_eligibility']['returned_scaled_residual_hex'][0] = '0x1p0'
    elif mutation == 'eligibility':
        proof['research_eligibility']['eligible'] = False
    elif mutation == 'process':
        proof['process_passed'] = 1
    elif mutation == 'extra':
        proof['parent_source'] = {}
    elif mutation == 'method':
        updated.update(method=producer.SPAN_METHOD, numerical_policy=producer.span_policy())
    elif mutation == 'legacy-method':
        updated.update(method=producer.METHOD, schema='ariadna-e29-input-v1')
        updated.pop('numerical_policy')
    elif mutation == 'seed-role':
        updated['seed']['role'] = 'probe'
    elif mutation == 'seed-profile':
        updated['seed']['profile'] = 'tighter'
    elif mutation == 'seed-parent-bool':
        updated['seed']['parent'] = True
    elif mutation == 'mass-margin':
        proof['research_eligibility']['nominal_mass_margin_kg'] = 0.
    with pytest.raises(ValueError):
        producer._validate(updated)


def test_absent_optional_source_preserves_old_span_validation() -> None:
    data = bundle(zero=False)
    original = deepcopy(data)
    producer._validate(data)
    assert data == original and 'continuation_source' not in data['provenance']

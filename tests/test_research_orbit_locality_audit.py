"""Independent E29.9 checks use artificial endpoints, never saved/native science."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
import math
from typing import Any

import pytest

from space_nav import research_orbit_audit as audit
from space_nav import research_orbit_closure as producer
from test_research_orbit_closure import bundle as orbit_bundle, Toy


def bundle() -> dict[str, Any]:
    data = orbit_bundle(zero=True)
    data['seed']['id'] = 0
    data.update(schema='ariadna-e29-locality-input-v1', method='native-fixed-center-secant-locality-v1',
                phase_hex=(.7).hex())
    seed_pin = sha256((json.dumps(data['seed'], sort_keys=True, allow_nan=False)+'\n').encode()).hexdigest()
    data['provenance'].update(restart_capsule_sha256='1'*64, restart_result_sha256='2'*64,
        restart_audit_sha256='3'*64, restart_seed_row_sha256=seed_pin, restart_seed_row_id=0,
        restart_process_passed=True, restart_phase_hex=data['phase_hex'])
    return data


class Polynomial(Toy):
    def __init__(self, data: dict[str, Any], *, curvature: int = 0, cubic: int = 0,
                 noise: Fraction = Fraction(), profile_difference: bool = False) -> None:
        super().__init__(data)
        self.curvature, self.cubic, self.noise = curvature, cubic, noise
        self.profile_difference = profile_difference

    def evaluate(self, row: dict[str, Any], deadline: float) -> None:
        super().evaluate(row, deadline)
        center = [Fraction(float.fromhex(word)) for word in self.data['seed']['parameters_hex']]
        point = [Fraction(float.fromhex(word)) for word in row['parameters_hex']]
        gain = 2 if self.profile_difference and row['profile'] == 'tighter' else 1
        final = []
        for index, (value, origin) in enumerate(zip(point, center)):
            delta = value-origin
            response = gain*((index+1)*delta+self.curvature*delta**2+self.cubic*delta**3)
            if index == 0 and row['role'] == 'locality-probe' and row['axis'] == 0:
                response += self.noise*(1 if row['sign'] == '+' else -1)
            final.append(float(Fraction(self.data['seed']['final_state_si'][index])+response))
        if self.profile_difference and row['profile'] == 'tighter':
            final[5] += .002
            row['boundary_states_si'][1][3] += .001
            row['boundary_states_si'][2][4] += .0015
        row['final_state_si'] = final
        row['boundary_states_si'][-1] = list(final)
        target = self.data['inputs']['target_state_si']
        row['residual_si'] = [float(Fraction(a)-Fraction(b)) for a, b in zip(final, target)]
        row['scaled_residual'] = [float(Fraction(value)/Fraction(unit)) for value, unit in
                                  zip(row['residual_si'], (1000., 1000., 1000., .01, .01, .01))]


def collect(data: dict[str, Any], factory: Any | None = None) -> dict[str, Any]:
    result = producer.collect_locality(data, factory=factory or Polynomial(data), deadline_s=7200., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    return result


def checked(data: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    return audit.audit(data, result, deadline_s=60., clock=lambda: 0.)


@pytest.fixture(scope='module')
def complete_trace() -> tuple[dict[str, Any], dict[str, Any]]:
    data = bundle()
    return data, collect(data)


def test_full172_rows_pass_only_as_locality_evidence(complete_trace: tuple[Any, Any]) -> None:
    data, result = complete_trace
    before = deepcopy(data), deepcopy(result)
    report = checked(data, result)
    assert report['schema'] == 'ariadna-e29-locality-audit-v1'
    assert report['method'] == 'native-fixed-center-secant-locality-v1'
    assert report['passed'] and report['complete'] and report['qualification_only'] and report['timely']
    assert report['native_evaluations'] == 172 and report['attempted_arcs'] == 516
    assert report['scientific_acceptance'] is report['model_adopted'] is report['continuous_safety_verified'] is False
    assert 'confirmed_closure' not in report
    assert (data, result) == before
    assert len(result['diagnostics']['columns']) == 84
    assert len(result['diagnostics']['profile_contrasts']) == 42
    assert len(result['diagnostics']['profile_boundary_comparisons']) == 86


def test_affine_secants_have_independent_diagonal_oracle(complete_trace: tuple[Any, Any]) -> None:
    _, result = complete_trace
    for column in result['diagnostics']['columns']:
        wanted = [float(index+1) if index == column['axis'] else 0. for index in range(6)]
        for name in ('forward_si', 'backward_si', 'central_si'):
            assert column[name] == wanted
        assert column['one_sided_difference']['difference_si'] == [0.]*6
        for block in ('position', 'velocity'):
            contrast = column['one_sided_difference'][block]
            nonzero = (column['axis'] < 3) == (block == 'position')
            assert contrast['relative'] == (0. if nonzero else None)
            assert contrast['reason'] == (None if nonzero else 'zero-reference')


def test_quadratic_cubic_oracle_and_quarter_span_convergence() -> None:
    data = bundle()
    result = collect(data, Polynomial(data, curvature=8, cubic=16))
    assert checked(data, result)['complete']
    for column in result['diagnostics']['columns']:
        axis, level = column['axis'], column['level']
        delta = Fraction(1, 2**10*4**level)
        assert column['central_si'][axis] == float(axis+1+16*delta**2)
        assert column['forward_si'][axis] == float(axis+1+8*delta+16*delta**2)
        assert column['backward_si'][axis] == float(axis+1-8*delta+16*delta**2)
        assert column['one_sided_difference']['difference_si'][axis] == float(16*delta)
        if level:
            assert column['successive_level_difference']['difference_si'][axis] == float(-240*delta**2)


def test_unequal_actual_offsets_use_endpoint_chord_not_rounded_residuals() -> None:
    data = bundle()
    data['inputs']['model']['h_hex'][0] = (1.2e-7).hex()
    result = collect(data, Polynomial(data, curvature=8, cubic=16))
    assert checked(data, result)['complete']
    column = result['diagnostics']['columns'][0]
    center, plus, minus = [result['rows'][index] for index in (0, 1, 2)]
    origin = Fraction(float.fromhex(center['parameters_hex'][0]))
    p = Fraction(float.fromhex(plus['parameters_hex'][0]))
    m = Fraction(float.fromhex(minus['parameters_hex'][0]))
    assert p-origin != origin-m
    wanted = float((Fraction(plus['final_state_si'][0])-Fraction(minus['final_state_si'][0]))/(p-m))
    assert column['central_si'][0] == wanted
    rounded_residual_chord = float((Fraction(result['observations'][1]['residual_si'][0])-
        Fraction(result['observations'][2]['residual_si'][0]))/(p-m))
    assert rounded_residual_chord != wanted


def test_manufactured_odd_noise_grows_as_inverse_span() -> None:
    data = bundle()
    noise = Fraction(1, 2**40)
    result = collect(data, Polynomial(data, noise=noise))
    assert checked(data, result)['complete']
    columns = [column for column in result['diagnostics']['columns'] if column['profile'] == 'nominal' and column['axis'] == 0]
    for column in columns:
        delta = Fraction(1, 2**10*4**column['level'])
        assert column['central_si'][0] == float(1+noise/delta)
    assert columns[-1]['central_si'][0]-1 == (columns[0]['central_si'][0]-1)*4096


def test_complete_profile_discrepancies_remain_visible_without_rejecting_evidence() -> None:
    data = bundle()
    result = collect(data, Polynomial(data, profile_difference=True))
    report = checked(data, result)
    assert report['passed'] and report['complete']
    assert any(not item['agreement_passed'] for item in result['diagnostics']['profile_boundary_comparisons'])
    first = result['diagnostics']['profile_boundary_comparisons'][0]
    assert len(first['boundaries']) == 4
    assert first['boundaries'][0]['velocity_m_s'] == 0.
    assert first['boundaries'][1]['velocity_m_s'] == .001
    assert first['boundaries'][2]['velocity_m_s'] == .0015
    assert first['boundaries'][3]['velocity_m_s'] == .002
    assert all(item['agreement_passed'] for item in result['diagnostics']['center_replays'])
    assert any(item['central_difference']['position']['relative'] == .5
               for item in result['diagnostics']['profile_contrasts'])


@pytest.mark.parametrize('damage', ['factor', 'offset-ratio', 'collapse', 'controls', 'profile', 'h', 'bounds',
    'phase', 'source', 'seed', 'plan-pin', 'counts', 'initializer', 'solver', 'column', 'zero-reason',
    'contrast', 'boundary', 'target-column', 'units', 'resource-claim', 'claim-closure'])
def test_specific_saved_fabrications_refuse(complete_trace: tuple[Any, Any], damage: str) -> None:
    data, original = complete_trace
    result = deepcopy(original)
    if damage == 'factor':
        result['plan'][1]['factor_hex'] = (.5).hex()
    elif damage == 'offset-ratio':
        result['plan'][1]['actual_offset_ratio'][0] = '0'
    elif damage == 'collapse':
        result['plan'][1]['parameters_hex'] = list(result['plan'][0]['parameters_hex'])
    elif damage == 'controls':
        result['rows'][1]['controls_hex'][2] = (1.).hex()
    elif damage == 'profile':
        result['rows'][86]['profile'] = 'nominal'
    elif damage == 'h':
        result['h_hex'][0] = (.1).hex()
    elif damage == 'bounds':
        result['bounds']['upper_hex'][2] = (1.).hex()
    elif damage == 'phase':
        result['observations'][0]['phase_hex'] = (.8).hex()
    elif damage == 'source':
        result['provenance']['restart_seed_row_sha256'] = 'f'*64
    elif damage == 'seed':
        result['seed_replay']['position_m'] = 1.
    elif damage == 'plan-pin':
        result['plan_sha256'] = 'f'*64
    elif damage == 'counts':
        result['attempted_arcs'] = 517
    elif damage == 'initializer':
        result['initializer_calls'] = 1
    elif damage == 'solver':
        result['solver_calls'] = 1
    elif damage == 'column':
        result['diagnostics']['columns'][0]['central_hex'][0] = (2.).hex()
    elif damage == 'zero-reason':
        result['diagnostics']['columns'][0]['one_sided_difference']['velocity'].update(relative=0., reason=None)
    elif damage == 'contrast':
        result['diagnostics']['profile_contrasts'][0]['central_difference']['position']['relative'] = .01
    elif damage == 'boundary':
        result['diagnostics']['profile_boundary_comparisons'][0]['boundaries'][1]['mass_kg'] = 1.
    elif damage == 'target-column':
        result['target_phase_column_hex'][0] = (1.).hex()
    elif damage == 'units':
        result['coordinate_units'][2] = 's'
    elif damage == 'resource-claim':
        result['final_resources_verified'] = 'true'
    else:
        result['closure_candidate'] = True
    with pytest.raises(ValueError):
        checked(data, result)


def test_true_zero_ratios_are_null_without_hidden_epsilon() -> None:
    zero = [Fraction()]*6
    report = audit._locality_contrast(zero, zero)
    for block in ('position', 'velocity'):
        assert report[block] == {'difference_norm': 0., 'reference_norm': 0., 'relative': None, 'reason': 'zero-reference'}


def test_subnormal_norm_and_ratio_use_exact_nonzero_reference() -> None:
    tiny = Fraction(1, 2**1074)
    left, right = [tiny, Fraction(), Fraction(), tiny, Fraction(), Fraction()], [Fraction()]*6
    report = audit._locality_contrast(left, right)
    for block in ('position', 'velocity'):
        assert report[block]['reference_norm'] == float(tiny)
        assert report[block]['relative'] == 1.
        assert report[block]['reason'] is None


@pytest.mark.parametrize('magnitude', [Fraction(1, 2**1200), Fraction(2**1100)])
def test_unrepresentable_nonzero_diagnostics_refuse(magnitude: Fraction) -> None:
    with pytest.raises((ValueError, OverflowError), match='finite|represent|underflow|overflow|float'):
        audit._locality_contrast([magnitude]+[Fraction()]*5, [Fraction()]*6)


def test_partial_first_failure_preserves_raw_attempt_without_invented_column() -> None:
    data = bundle()
    toy = Toy(data, failure='native')
    result = producer.collect_locality(data, factory=toy, deadline_s=7200., clock=lambda: 0.)
    assert result['status'] == 'partial-failed' and 'manufactured incomplete arc' in result['first_error']
    assert len(result['rows']) == 1 and not result['observations']
    report = checked(data, result)
    assert report['passed'] and not report['complete']
    assert report['attempted_arcs'] == 2
    assert result['diagnostics'] == {'columns': [], 'profile_contrasts': [], 'center_replays': [], 'profile_boundary_comparisons': []}


def test_locality_deadline_checked_before_saved_arithmetic() -> None:
    with pytest.raises(TimeoutError):
        audit.audit_locality({}, {}, deadline_s=10., clock=lambda: 10.)


def test_locality_large_clock_envelope_is_separate_from_legacy() -> None:
    result = {'started_monotonic_s': 0., 'preparation_started_monotonic_s': 0.,
        'finished_monotonic_s': 6000., 'deadline_s': 7200., 'preparation_deadline_s': 120.,
        'elapsed_s': 6000., 'preparation_finished_monotonic_s': 100., 'preparation_elapsed_s': 100.,
        'collection_started_monotonic_s': 100., 'collection_finished_monotonic_s': 6000.,
        'collection_deadline_s': 7180., 'collection_elapsed_s': 5900.}
    assert audit._locality_clocks(result, True)[2]
    with pytest.raises(ValueError, match='native declared clocks'):
        audit.native._clocks(result, True)
    result['collection_deadline_s'] = 7181.
    with pytest.raises(ValueError, match='ordered physical collection'):
        audit._locality_clocks(result, True)


def test_manufactured_source_cannot_claim_retained_identity() -> None:
    data = bundle()
    data['provenance']['data_profile'] = 'retained'
    with pytest.raises(ValueError, match='retained ADR0391 source'):
        audit._locality_plan(data)


@pytest.mark.parametrize('damage', ['pin', 'id', 'bool-id', 'bool-seed-id', 'phase', 'process', 'malformed-pin'])
def test_source_row_and_delivered_phase_are_independently_joined(damage: str) -> None:
    data = bundle()
    proof = data['provenance']
    if damage == 'pin':
        proof['restart_seed_row_sha256'] = 'f'*64
    elif damage == 'id':
        proof['restart_seed_row_id'] = 1
    elif damage == 'bool-id':
        proof['restart_seed_row_id'] = False
    elif damage == 'bool-seed-id':
        data['seed']['id'] = False
        proof['restart_seed_row_sha256'] = sha256((json.dumps(data['seed'], sort_keys=True)+'\n').encode()).hexdigest()
    elif damage == 'phase':
        proof['restart_phase_hex'] = (.8).hex()
    elif damage == 'process':
        proof['restart_process_passed'] = False
    else:
        proof['restart_capsule_sha256'] = 'z'*64
    with pytest.raises(ValueError):
        audit._locality_plan(data)


def boundary_rows(state: list[float], mass: float = 0.) -> tuple[dict[str, Any], dict[str, Any]]:
    return ({'boundary_states_si': [list(state) for _ in range(4)], 'boundary_masses_kg': [mass]*4},
            {'boundary_states_si': [[0.]*6 for _ in range(4)], 'boundary_masses_kg': [0.]*4})


@pytest.mark.parametrize('component,limit', [(0, 10.), (3, .0001), (6, 1e-6)])
@pytest.mark.parametrize('direction,agreed', [(-math.inf, True), (math.inf, False)])
def test_four_boundary_flags_respect_exact_one_ulp_thresholds(component: int, limit: float,
                                                           direction: float, agreed: bool) -> None:
    value = math.nextafter(limit, direction)
    state, mass = [0.]*6, 0.
    if component == 6:
        mass = value
    else:
        state[component] = value
    first, second = boundary_rows(state, mass)
    assert audit._locality_boundaries(first, second)[1] is agreed
    assert producer._locality_boundaries(first, second)[1] is agreed


@pytest.mark.parametrize('component,limit,tiny', [(0, 10., 2**-24), (3, .0001, 2**-43)])
def test_four_boundary_flags_cannot_pass_after_norm_rounds_to_threshold(component: int, limit: float,
                                                                     tiny: float) -> None:
    state = [0.]*6
    state[component], state[component+1] = limit, tiny
    assert math.hypot(limit, tiny) == limit
    first, second = boundary_rows(state)
    display, agreed = audit._locality_boundaries(first, second)
    assert not agreed
    assert not producer._locality_boundaries(first, second)[1]
    label = 'position_m' if component == 0 else 'velocity_m_s'
    assert all(item[label] == limit for item in display)

"""Manufactured one-solve E24 proposal checks; no retained or native science."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import math
import subprocess
import sys
from types import SimpleNamespace
from typing import Any

import pytest
from space_nav import research_central_trial as trial
from space_nav import research_sensitivity as sensitivity
from test_research_central_response import bundle as response_bundle


def bundle(*, zero: bool = False) -> dict[str, Any]:
    data = response_bundle(zero=zero)
    center = sensitivity.decode(data['x0_hex'])
    for row in [data['baseline'], *data['mixed_baselines'].values(),
                *data['training']['plus'], *data['training']['minus'], *data['challenges']]:
        x = sensitivity.decode(row['parameters_hex'])
        command = sensitivity.controls(x, 500.)
        row.update(controls_hex=sensitivity.words(command), final_state_si=list(row['residual_si']),
                   final_mass_kg=1000.-command[2]-command[5])
    base = data['baseline']
    inputs = {'schema': 'ariadna-e22-input-v1',
              'model': {'x0_hex': list(data['x0_hex']), 'h_hex': sensitivity.words([2**-10]*6),
                        'u16_hex': (2**-10).hex(), 'B_hex': deepcopy(data['old_B_hex'])},
              'maximum_burn_s': 500., 'flight_time_s': 10000., 'initial_mass_kg': 1000.,
              'dry_mass_kg': 500., 'mass_rate_kg_s': 1., 'target_state_si': [0.]*6,
              'nominal_baseline': {key: deepcopy(base[key]) for key in ('final_state_si', 'residual_si', 'scaled_residual', 'final_mass_kg')},
              'historical_nominal': [], 'context': deepcopy(data['context']),
              'settings': {profile: {'manufactured': profile} for profile in sensitivity.PROFILES},
              'provenance': {'scope': 'manufactured-only'}}
    assert center[2] == .5
    inputs['historical_nominal'] = [{key: deepcopy(base[key]) for key in ('controls_hex', 'final_state_si', 'final_mass_kg')}
                                    for _ in range(107)]
    controls = [base['controls_hex']]
    for axis in range(6):
        controls.extend([data['training']['plus'][axis]['controls_hex'], data['training']['minus'][axis]['controls_hex'],
                         data['challenges'][2*axis]['controls_hex'], data['challenges'][2*axis+1]['controls_hex']])
    controls.append(base['controls_hex'])
    observed = [list(row) for row in controls*2] + [list(row['controls_hex']) for row in inputs['historical_nominal']]
    return {'schema': 'ariadna-e24-input-v1', 'response': data, 'inputs': inputs,
            'observed_controls_hex': observed, 'e23_provenance': {'scope': 'manufactured-only'}}


def fit(z: list[float] | None = None, **changes: Any) -> SimpleNamespace:
    values = {'x': [-.5]*6 if z is None else z, 'success': True, 'status': 0,
              'message': 'manufactured one return', 'nit': 1, 'nfev': 1, 'njev': 1}
    values.update(changes)
    return SimpleNamespace(**values)


def test_exact_analytic_callbacks_and_fixed_single_dispatch() -> None:
    data = bundle()
    before = deepcopy(data)
    calls = []

    def solve(fun: Any, x0: list[float], **kwargs: Any) -> SimpleNamespace:
        calls.append(kwargs)
        assert x0 == [0.]*6
        assert kwargs['method'] == 'SLSQP' and kwargs['bounds'] == [(-1., 1.)]*6
        assert kwargs['options'] == {'ftol': 1e-10, 'maxiter': 100, 'disp': False}
        z = [-.25, .125, -.5, .25, -.125, -.25]
        step = Fraction(1, 4096)
        residual = [Fraction(i+1)*(1+step*Fraction(value)) for i, value in enumerate(z)]
        expected = float(sum(v*v for v in residual)/91)
        assert fun(z) == pytest.approx(expected, rel=1e-14, abs=1e-14)
        expected_gradient = [float(2*Fraction(i+1)*step*value/91) for i, value in enumerate(residual)]
        assert kwargs['jac'](z) == pytest.approx(expected_gradient, rel=1e-13, abs=1e-15)
        position, velocity = kwargs['constraints']
        assert position['type'] == velocity['type'] == 'ineq'
        assert position['fun'](z) == pytest.approx(float((14-sum(v*v for v in residual[:3]))/14)-1e-8, abs=2e-16)
        assert velocity['fun'](z) == pytest.approx(float((77-sum(v*v for v in residual[3:]))/77), abs=2e-16)
        position_gradient = [float(-2*Fraction(i+1)*step*residual[i]/14) if i < 3 else 0. for i in range(6)]
        velocity_gradient = [float(-2*Fraction(i+1)*step*residual[i]/77) if i >= 3 else 0. for i in range(6)]
        assert position['jac'](z) == pytest.approx(position_gradient, rel=1e-13, abs=1e-15)
        assert velocity['jac'](z) == pytest.approx(velocity_gradient, rel=1e-13, abs=1e-15)
        return fit()

    result = trial.construct(data, solver=solve)
    assert result['status'] == 'ready', result
    assert len(calls) == result['solver']['calls'] == 1
    assert result['first_error'] is None
    assert data == before
    assert result['candidate']['parameters_hex'][2] == float(Fraction(.5)-Fraction(1, 8192)).hex()
    assert result['model']['A'][2][2] == 3./4096
    assert result['prediction']['position_reserve_met'] is True
    assert result['prediction']['ready'] is True
    assert result['native_authorized'] is result['scientific_acceptance'] is result['model_adopted'] is False


def test_actual_pinned_scipy_solve_on_independent_diagonal_toy() -> None:
    result = trial.construct(bundle())
    assert result['status'] == 'ready', result
    assert result['solver']['calls'] == 1 and result['solver']['raw']['success'] is True
    assert all(-1 <= value <= 0 for value in result['solver']['raw']['z'])
    assert result['prediction']['predicted_reduction'] > .001
    assert result['prediction']['position_nonregression'] is result['prediction']['velocity_nonregression'] is True


@pytest.mark.parametrize('method', [None, 'central-slsqp-interior-two-block-v1'])
def test_zero_total_stops_before_solver_and_preserves_model(method: str | None) -> None:
    def forbidden(*args: Any, **kwargs: Any) -> None:
        raise AssertionError('zero total must not dispatch')

    data = bundle(zero=True)
    if method is not None:
        data['generation_method'] = method
    result = trial.construct(data, solver=forbidden)
    assert result['status'] == 'refused' and 'already-zero' in result['first_error']
    assert result['model'] is not None and result['solver']['calls'] == 0
    assert result['solver']['C0'] == 0
    assert result['solver']['raw'] is result['candidate'] is result['prediction'] is None


@pytest.mark.parametrize('part', [slice(0, 3), slice(3, 6)])
def test_zero_residual_block_requires_exact_zero_without_epsilon(part: slice) -> None:
    data = bundle()
    for row in [data['response']['baseline'], *data['response']['mixed_baselines'].values(),
                *data['response']['training']['plus'], *data['response']['training']['minus'],
                *data['response']['challenges']]:
        row['scaled_residual'][part] = [0.]*3
        row['residual_si'][part] = [0.]*3
        row['final_state_si'][part] = [0.]*3
    for key in ('scaled_residual', 'residual_si', 'final_state_si'):
        data['inputs']['nominal_baseline'][key][part] = [0.]*3

    def solve(fun: Any, x0: Any, **kwargs: Any) -> SimpleNamespace:
        constraint = kwargs['constraints'][0 if part.start == 0 else 1]
        assert constraint['fun']([-.5]*6) == 0.
        assert constraint['jac']([-.5]*6) == [0.]*6
        return fit()

    result = trial.construct(data, solver=solve)
    assert result['status'] == 'ready', result
    key = 'position_gain' if part.start == 0 else 'velocity_gain'
    assert result['prediction'][key] is None
    assert result['prediction']['position_reserve_met'] is True


@pytest.mark.parametrize('method', [None, 'central-slsqp-interior-two-block-v1'])
def test_rank_deficient_but_useful_map_is_not_rejected_by_a_new_rank_gate(method: str | None) -> None:
    data = bundle()
    if method is not None:
        data['generation_method'] = method
    for axis, (plus, minus) in enumerate(zip(data['response']['training']['plus'], data['response']['training']['minus'])):
        for row in (plus, minus):
            x = sensitivity.decode(row['parameters_hex'])
            delta = x[0]-float.fromhex(data['response']['x0_hex'][0])
            row['scaled_residual'] = [(i+1.)*(1+delta) for i in range(6)]
            row['residual_si'] = [v*s for v, s in zip(row['scaled_residual'], sensitivity.SCALES)]
            row['final_state_si'] = list(row['residual_si'])
    result = trial.construct(data, solver=lambda *args, **kwargs: fit([-.5, 0., 0., 0., 0., 0.]))
    assert result['status'] == 'ready', result
    assert all(row[1:] == [0.]*5 for row in result['model']['J_chart'])


@pytest.mark.parametrize('method', [None, 'central-slsqp-interior-two-block-v1'])
def test_unrounded_central_intermediates_survive_cancelling_large_columns(method: str | None) -> None:
    data = bundle()
    if method is not None:
        data['generation_method'] = method
    for axis in (0, 1):
        plus, minus = data['response']['training']['plus'][axis], data['response']['training']['minus'][axis]
        plus['scaled_residual'][0] = math.nextafter(1e12, math.inf) if axis == 0 else 1e12
        minus['scaled_residual'][0] = -1e12
        for row in (plus, minus):
            row['residual_si'][0] = row['scaled_residual'][0]*1000
            row['final_state_si'][0] = row['residual_si'][0]
    result = trial.construct(data, solver=lambda *args, **kwargs: fit([.5, -.5, 0., 0., 0., 0.]))
    assert result['candidate'] is not None and result['prediction'] is not None
    x = [Fraction(float.fromhex(word)) for word in result['candidate']['parameters_hex']]
    x0 = [Fraction(float.fromhex(word)) for word in data['response']['x0_hex']]
    expected = Fraction()
    for axis in (0, 1):
        plus, minus = data['response']['training']['plus'][axis], data['response']['training']['minus'][axis]
        span = Fraction(float.fromhex(plus['parameters_hex'][axis]))-Fraction(float.fromhex(minus['parameters_hex'][axis]))
        column = (Fraction(plus['scaled_residual'][0])-Fraction(minus['scaled_residual'][0]))/span
        expected += column*(x[axis]-x0[axis])
    assert result['prediction']['response_scaled'][0] == float(expected)
    assert expected != 0
    rounded = sum(Fraction(result['model']['J_chart'][0][i])*(x[i]-x0[i]) for i in range(6))
    assert rounded == 0


@pytest.mark.parametrize('method', [None, 'central-slsqp-interior-two-block-v1'])
@pytest.mark.parametrize('z', [[math.nextafter(1., math.inf)]*6, [float('nan')]*6, [True]*6, [0.]*5])
def test_invalid_solver_coordinate_is_retained_and_refused_without_retry(z: list[float], method: str | None) -> None:
    calls = 0

    def solve(*args: Any, **kwargs: Any) -> SimpleNamespace:
        nonlocal calls
        calls += 1
        return fit(z)

    data = bundle()
    if method is not None:
        data['generation_method'] = method
    result = trial.construct(data, solver=solve)
    assert result['status'] == 'refused' and result['first_error']
    assert calls == result['solver']['calls'] == 1
    assert result['solver']['raw']['z'] is not None
    assert result['candidate'] is None
    import json
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize('change', [{'success': False}, {'status': True}, {'nit': True}, {'nit': 101},
                                    {'nfev': -1}, {'message': None}])
def test_unsuccessful_or_malformed_solver_metadata_never_admits(change: dict[str, Any]) -> None:
    result = trial.construct(bundle(), solver=lambda *args, **kwargs: fit(**change))
    assert result['status'] == 'refused'
    assert result['solver']['raw'] is not None and result['solver']['calls'] == 1
    assert result['candidate'] is None


def test_solver_exception_consumes_the_single_call() -> None:
    def solve(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError('manufactured solver failure')

    result = trial.construct(bundle(), solver=solve)
    assert result['status'] == 'refused' and 'manufactured solver failure' in result['first_error']
    assert result['solver']['calls'] == 1 and result['solver']['raw'] is None


def test_literal_endpoint_rounding_and_actual_delta_words() -> None:
    data = bundle()
    result = trial.construct(data, solver=lambda *args, **kwargs: fit([-1.]*6))
    assert result['status'] == 'ready', result
    assert result['candidate']['parameters_hex'] == result['model']['lower_hex']
    x0 = [Fraction(float.fromhex(word)) for word in result['model']['x0_hex']]
    scales = [Fraction(float.fromhex(word)) for word in result['model']['s_hex']]
    assert result['model']['lower_hex'] == [float(a-b).hex() for a, b in zip(x0, scales)]
    assert result['candidate']['actual_delta_hex'] == [float(-value).hex() for value in scales]


def test_axis_one_uses_sixteenth_scale_and_never_600_second_scaling() -> None:
    data = bundle()
    data['inputs']['model']['u16_hex'] = (2**-12).hex()
    result = trial.construct(data, solver=lambda *args, **kwargs: fit())
    assert result['model']['s_hex'][1] == (2**-14).hex()
    assert result['model']['s_hex'][2] == result['model']['s_hex'][5] == (2**-12).hex()
    assert result['model']['A'][2][2] == 3.*2**-12


@pytest.mark.parametrize('damage', ['physical-box', 'coast', 'span', 'count'])
def test_invalid_preflight_performs_zero_solver_calls(damage: str) -> None:
    data = bundle()
    if damage == 'physical-box':
        data['inputs']['model']['h_hex'][2] = (4.).hex()
    elif damage == 'coast':
        data['inputs']['flight_time_s'] = 200.
    elif damage == 'span':
        data['inputs']['model']['h_hex'][0] = (0.).hex()
    else:
        data['observed_controls_hex'].pop()

    def forbidden(*args: Any, **kwargs: Any) -> None:
        raise AssertionError('invalid preflight dispatched solver')

    result = trial.construct(data, solver=forbidden)
    assert result['status'] == 'refused' and result['first_error']
    assert result['solver']['calls'] == 0


def test_collapsed_or_historical_command_refuses_with_available_prediction() -> None:
    data = bundle()
    collapsed = trial.construct(data, solver=lambda *args, **kwargs: fit([0.]*6))
    assert collapsed['status'] == 'refused' and 'collapsed' in collapsed['first_error']
    assert collapsed['candidate'] is not None and collapsed['prediction'] is not None
    first = trial.construct(data, solver=lambda *args, **kwargs: fit())
    data['observed_controls_hex'][-1] = first['candidate']['controls_hex']
    data['inputs']['historical_nominal'][-1]['controls_hex'] = first['candidate']['controls_hex']
    repeated = trial.construct(data, solver=lambda *args, **kwargs: fit())
    assert repeated['status'] == 'refused' and 'repeats observed' in repeated['first_error']
    assert repeated['prediction']['ready'] is True


def test_mapped_reserve_and_decrease_are_exact_scientific_gates() -> None:
    data = bundle()
    result = trial.construct(data, solver=lambda *args, **kwargs: fit([-1e-10]*6))
    assert result['status'] == 'refused' and result['candidate'] is not None
    assert result['prediction']['position_reserve_met'] is False
    assert result['prediction']['predicted_reduction'] < .001
    assert result['prediction']['ready'] is False


def test_module_import_is_lazy_and_does_not_load_optimizer_or_native() -> None:
    code = "import sys; import space_nav.research_central_trial; assert not any(n.split('.')[0] in {'scipy','tudatpy','spiceypy'} for n in sys.modules)"
    process = subprocess.run([sys.executable, '-I', '-B', '-c', code], text=True, capture_output=True, timeout=5)
    assert process.returncode == 0, process.stderr


def test_mutated_input_during_solver_return_is_refused_with_raw_return() -> None:
    data = bundle()

    def solve(*args: Any, **kwargs: Any) -> SimpleNamespace:
        data['inputs']['flight_time_s'] += 1.
        return fit()

    result = trial.construct(data, solver=solve)
    assert result['status'] == 'refused' and 'input changed during solve' in result['first_error']
    assert result['solver']['raw'] is not None and result['candidate'] is None


def test_nonfinite_provenance_is_refused_before_solver() -> None:
    data = bundle()
    data['e23_provenance']['bad'] = float('nan')
    result = trial.construct(data, solver=lambda *args, **kwargs: fit())
    assert result['status'] == 'refused' and result['solver']['calls'] == 0


def test_reidentified_history_omission_cannot_hide_a_known_command() -> None:
    data = bundle()
    data['observed_controls_hex'][-1] = data['response']['training']['plus'][0]['controls_hex']
    result = trial.construct(data, solver=lambda *args, **kwargs: fit())
    assert result['status'] == 'refused' and result['solver']['calls'] == 0
    assert 'observed control schedule' in result['first_error']


def interior_bundle(*, scale: float = 4.) -> dict[str, Any]:
    """Independent larger diagonal toy leaves informative costs at tiny gains."""
    data = bundle()
    data['generation_method'] = 'central-slsqp-interior-two-block-v1'
    response = data['response']
    rows = [response['baseline'], *response['mixed_baselines'].values(),
            *response['training']['plus'], *response['training']['minus'], *response['challenges']]
    for row in {id(row): row for row in rows}.values():
        row['scaled_residual'] = [value*scale for value in row['scaled_residual']]
        row['residual_si'] = [value*unit for value, unit in zip(row['scaled_residual'], sensitivity.SCALES)]
        row['final_state_si'] = list(row['residual_si'])
    base = response['baseline']
    for key in ('final_state_si', 'residual_si', 'scaled_residual'):
        data['inputs']['nominal_baseline'][key] = list(base[key])
    for row in data['inputs']['historical_nominal']:
        row['final_state_si'] = list(base['final_state_si'])
    return data


def test_legacy_proposal_fieldsets_and_values_remain_unchanged() -> None:
    result = trial.construct(bundle(), solver=lambda *args, **kwargs: fit())
    assert set(result) == {'schema', 'status', 'first_error', 'context', 'provenance', 'model',
                           'solver', 'candidate', 'prediction', 'scientific_acceptance',
                           'model_adopted', 'native_authorized'}
    assert result['solver'] == {'method': 'SLSQP', 'ftol': 1e-10, 'maxiter': 100, 'disp': False,
        'z0_hex': [0.0.hex()]*6, 'bounds': [[-1., 1.]]*6, 'C0': 91., 'P0': 14., 'V0': 77.,
        'position_reserve': '0.00000001', 'calls': 1,
        'raw': {'success': True, 'status': 0, 'message': 'manufactured one return',
                'nit': 1, 'nfev': 1, 'njev': 1, 'z': [-.5]*6, 'z_hex': [(-.5).hex()]*6}}
    assert set(result['prediction']) == {'response_scaled', 'predicted_scaled', 'predicted_si',
        'predicted_reduction', 'position_gain', 'velocity_gain', 'position_nonregression',
        'velocity_nonregression', 'position_reserve_met', 'ready'}


def test_interior_method_uses_fixed_targets_with_unchanged_objective_jacobians_and_bounds() -> None:
    data = interior_bundle(scale=1.)
    calls = []

    def solve(fun: Any, x0: list[float], **kwargs: Any) -> SimpleNamespace:
        calls.append(kwargs)
        assert x0 == [0.]*6
        assert kwargs['method'] == 'SLSQP' and kwargs['bounds'] == [(-1., 1.)]*6
        assert kwargs['options'] == {'ftol': 1e-10, 'maxiter': 100, 'disp': False}
        assert fun(x0) == 1.
        expected_gradient = [2.*(index+1)**2/4096/91 for index in range(6)]
        assert kwargs['jac'](x0) == pytest.approx(expected_gradient, rel=1e-14)
        position, velocity = kwargs['constraints']
        assert position['fun'](x0) == -2e-8
        assert velocity['fun'](x0) == -2e-5
        assert position['jac'](x0) == pytest.approx([-2.*(i+1)**2/4096/14 if i < 3 else 0. for i in range(6)])
        assert velocity['jac'](x0) == pytest.approx([-2.*(i+1)**2/4096/77 if i >= 3 else 0. for i in range(6)])
        return fit()

    result = trial.construct(data, solver=solve)
    assert result['status'] == 'ready', result
    assert len(calls) == result['solver']['calls'] == 1
    assert result['generation_method'] == data['generation_method']
    assert result['solver']['position_reserve'] == '0.00000001'
    assert result['solver']['position_target'] == '0.00000002'
    assert result['solver']['velocity_target'] == '0.00002'
    assert result['solver']['velocity_reserve'] == '0.00001'
    assert result['prediction']['velocity_reserve_met'] is True
    legacy = trial.construct(bundle(), solver=lambda *args, **kwargs: fit())
    assert result['model'] == legacy['model']
    assert result['candidate'] == legacy['candidate']


def test_near_target_rounded_words_pass_lower_floors_without_target_readmission() -> None:
    data = interior_bundle()
    z = [-.000040959999]*3 + [-.0409602]*3
    calls = 0

    def solve(fun: Any, x0: Any, **kwargs: Any) -> SimpleNamespace:
        nonlocal calls
        calls += 1
        # A successful floating return may sit just below its solver targets.
        assert all(-1e-10 < constraint['fun'](z) < 0 for constraint in kwargs['constraints'])
        return fit(z)

    result = trial.construct(data, solver=solve)
    assert result['status'] == 'ready', result
    assert calls == result['solver']['calls'] == 1
    predicted = result['prediction']
    assert 1e-8 <= predicted['position_gain'] < 2e-8
    assert 1e-5 <= predicted['velocity_gain'] < 2e-5
    assert predicted['position_reserve_met'] is predicted['velocity_reserve_met'] is True
    assert predicted['ready'] is True
    assert predicted['predicted_reduction'] > .001
    x0 = [Fraction(float.fromhex(word)) for word in result['model']['x0_hex']]
    step = [Fraction(float.fromhex(word)) for word in result['model']['s_hex']]
    assert result['candidate']['parameters_hex'] == [float(a+b*Fraction(c)).hex() for a, b, c in zip(x0, step, z)]


@pytest.mark.parametrize('block', ['position', 'velocity'])
def test_interior_exact_delivered_floor_refusal_is_distinct_from_nonregression(block: str) -> None:
    z = [-1e-5]*3 + [-.5]*3 if block == 'position' else [-.5]*3 + [-.01]*3
    result = trial.construct(interior_bundle(), solver=lambda *args, **kwargs: fit(z))
    assert result['status'] == 'refused' and result['solver']['calls'] == 1
    predicted = result['prediction']
    assert predicted['predicted_reduction'] > .001
    assert predicted['position_nonregression'] is predicted['velocity_nonregression'] is True
    assert predicted[block+'_reserve_met'] is False
    assert predicted['ready'] is False


@pytest.mark.parametrize('part', [slice(0, 3), slice(3, 6)])
def test_interior_zero_blocks_require_exact_zero_instead_of_targets_or_epsilon(part: slice) -> None:
    data = interior_bundle()
    response = data['response']
    for row in [response['baseline'], *response['mixed_baselines'].values(),
                *response['training']['plus'], *response['training']['minus'], *response['challenges']]:
        for key in ('scaled_residual', 'residual_si', 'final_state_si'):
            row[key][part] = [0.]*3
    for key in ('scaled_residual', 'residual_si', 'final_state_si'):
        data['inputs']['nominal_baseline'][key][part] = [0.]*3
    for row in data['inputs']['historical_nominal']:
        row['final_state_si'][part] = [0.]*3

    def solve(fun: Any, x0: Any, **kwargs: Any) -> SimpleNamespace:
        constraint = kwargs['constraints'][0 if part.start == 0 else 1]
        assert constraint['fun']([-.5]*6) == 0.
        assert constraint['jac']([-.5]*6) == [0.]*6
        return fit()

    result = trial.construct(data, solver=solve)
    assert result['status'] == 'ready', result
    assert result['prediction']['position_reserve_met'] is result['prediction']['velocity_reserve_met'] is True
    gain = 'position_gain' if part.start == 0 else 'velocity_gain'
    assert result['prediction'][gain] is None


@pytest.mark.parametrize('method', [None, False, 1, {}, 'central-slsqp-interior-two-block-v2', 'legacy'])
def test_explicit_unknown_or_null_generation_method_never_dispatches(method: Any) -> None:
    data = bundle()
    data['generation_method'] = method

    def forbidden(*args: Any, **kwargs: Any) -> None:
        raise AssertionError('unrecognized method dispatched')

    result = trial.construct(data, solver=forbidden)
    assert result['status'] == 'refused' and 'generation method' in result['first_error']
    assert result['solver']['calls'] == 0 and result['candidate'] is None


def test_numeric_reserve_configuration_is_not_an_input_option() -> None:
    data = interior_bundle()
    data['velocity_reserve'] = 1e-7
    result = trial.construct(data, solver=lambda *args, **kwargs: fit())
    assert result['status'] == 'refused' and result['solver']['calls'] == 0
    assert 'input fields' in result['first_error']


def test_generation_identity_mutation_during_single_solve_is_retained_and_refused() -> None:
    data = interior_bundle()

    def solve(*args: Any, **kwargs: Any) -> SimpleNamespace:
        data.pop('generation_method')
        return fit()

    result = trial.construct(data, solver=solve)
    assert result['status'] == 'refused' and 'input changed during solve' in result['first_error']
    assert result['generation_method'] == 'central-slsqp-interior-two-block-v1'
    assert result['solver']['calls'] == 1 and result['solver']['raw'] is not None
    assert result['candidate'] is None


def test_actual_pinned_scipy_interior_solve_uses_only_manufactured_data() -> None:
    result = trial.construct(interior_bundle())
    assert result['status'] == 'ready', result
    assert result['solver']['calls'] == 1
    assert result['prediction']['position_reserve_met'] is result['prediction']['velocity_reserve_met'] is True

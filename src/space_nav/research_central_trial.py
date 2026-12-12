"""One E24 affine proposal construction in radians/fractions, without physics.

The central response is reconstructed from authenticated training operands. A
successful solver return still requires exact delivered-word admission.
"""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
import itertools
import json
import math
from numbers import Integral, Real
from typing import Any

from . import research_central_response as response
from . import research_sensitivity as sensitivity

_RESERVE = Fraction(1, 100000000)
_INTERIOR_METHOD = 'central-slsqp-interior-two-block-v1'
_POSITION_TARGET = Fraction(1, 50000000)
_VELOCITY_TARGET = Fraction(1, 50000)
_VELOCITY_RESERVE = Fraction(1, 100000)
_SETTINGS = {'method': 'SLSQP', 'ftol': 1e-10, 'maxiter': 100, 'disp': False}


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError(f'E24 {label}')


def _same(left: Any, right: Any, label: str) -> None:
    if left != right:
        raise ValueError(f'E24 {label} differs')


def _squared(values: list[Fraction]) -> Fraction:
    return sum((value*value for value in values), Fraction())


def _validate(bundle: dict[str, Any]) -> None:
    _require(isinstance(bundle, dict) and set(bundle) - {'generation_method'} == {
        'schema', 'response', 'inputs', 'observed_controls_hex', 'e23_provenance'}, 'input fields')
    _require(bundle['schema'] == 'ariadna-e24-input-v1', 'input schema')
    if 'generation_method' in bundle:
        _require(bundle['generation_method'] == _INTERIOR_METHOD, 'recognized fixed generation method required')
    json.dumps(bundle, sort_keys=True, allow_nan=False)
    data, inputs = bundle['response'], bundle['inputs']
    response._validate(data)
    sensitivity._validate_inputs(inputs)
    _same(data['context'], inputs['context'], 'response context')
    _same(data['x0_hex'], inputs['model']['x0_hex'], 'response center')
    _same(data['old_B_hex'], inputs['model']['B_hex'], 'old comparator')
    _same(data['baseline']['scaled_residual'], inputs['nominal_baseline']['scaled_residual'], 'baseline residual')
    _require(isinstance(bundle['e23_provenance'], dict), 'authenticated E23 provenance')
    observed = bundle['observed_controls_hex']
    _require(isinstance(observed, list) and len(observed) == 159, 'all 159 observed controls required')
    for row in observed:
        sensitivity.decode(row, 'observed control words')
    _require(len(inputs['historical_nominal']) == 107, 'all 107 historical controls required')
    nominal = [data['baseline']['controls_hex']]
    for axis in range(6):
        nominal.extend([data['training']['plus'][axis]['controls_hex'], data['training']['minus'][axis]['controls_hex'],
                        data['challenges'][2*axis]['controls_hex'], data['challenges'][2*axis+1]['controls_hex']])
    nominal.append(data['baseline']['controls_hex'])
    expected = nominal*2 + [row['controls_hex'] for row in inputs['historical_nominal']]
    _same(observed, expected, '52 plus 107 observed control schedule')


def _model(bundle: dict[str, Any]) -> tuple[dict[str, Any], list[list[Fraction]], list[Fraction], list[Fraction]]:
    data = bundle['response']
    x0 = response._words(data['x0_hex'])
    r0 = response._numbers(data['baseline']['scaled_residual'])
    effective = [abs(value) for value in response._words(bundle['inputs']['model']['h_hex'])]
    effective[1] = abs(response._words([bundle['inputs']['model']['u16_hex']]*6)[0])
    _require(all(value > 0 for value in effective), 'positive effective spans')
    scales = [value/4 for value in effective]
    _require(all(Fraction(response._float(value)) == value and value > 0 for value in scales),
             'representable nonzero quarter spans')
    lower = [response._float(value-scale) for value, scale in zip(x0, scales)]
    upper = [response._float(value+scale) for value, scale in zip(x0, scales)]
    columns = []
    for axis, (plus, minus) in enumerate(zip(data['training']['plus'], data['training']['minus'])):
        span = response._words(plus['parameters_hex'])[axis]-response._words(minus['parameters_hex'])[axis]
        columns.append([(a-b)/span for a, b in zip(response._numbers(plus['scaled_residual']),
                                                 response._numbers(minus['scaled_residual']))])
    central = [list(row) for row in zip(*columns)]
    matrix = [[value*scale for value, scale in zip(row, scales)] for row in central]
    shown_central = [[response._float(value) for value in row] for row in central]
    shown_matrix = [[response._float(value) for value in row] for row in matrix]
    model = {'x0_hex': list(data['x0_hex']), 'r0_hex': sensitivity.words([response._float(v) for v in r0]),
             'h_hex': sensitivity.words([response._float(v) for v in effective]),
             's_hex': sensitivity.words([response._float(v) for v in scales]),
             'lower_hex': sensitivity.words(lower), 'upper_hex': sensitivity.words(upper),
             'J_chart': shown_central, 'A': shown_matrix,
             'J_chart_hex': [sensitivity.words(row) for row in shown_central],
             'A_hex': [sensitivity.words(row) for row in shown_matrix]}
    return model, central, r0, scales


def _physical(parameters: list[float], inputs: dict[str, Any]) -> list[float]:
    command = sensitivity.controls(parameters, inputs['maximum_burn_s'])
    _require(all(-math.pi <= command[index] < math.pi for index in (0, 3)), 'canonical azimuth box')
    duration = Fraction(command[2])+Fraction(command[5])
    mass = Fraction(inputs['initial_mass_kg'])-Fraction(inputs['mass_rate_kg_s'])*duration
    _require(command[2] > 0 and command[5] > 0 and duration < Fraction(inputs['flight_time_s'])
             and mass > Fraction(inputs['dry_mass_kg']), 'positive coast/fuel/mass domain')
    candidate = inputs['context'].get('candidate', {})
    if 'departure_epoch_tdb_s' in candidate and 'arrival_epoch_tdb_s' in candidate:
        departure, arrival = candidate['departure_epoch_tdb_s'], candidate['arrival_epoch_tdb_s']
        _require(departure < departure+command[2] < arrival-command[5] < arrival,
                 'representable burn/coast epochs')
    return command


def _box(model: dict[str, Any], inputs: dict[str, Any]) -> None:
    lower = sensitivity.decode(model['lower_hex'])
    upper = sensitivity.decode(model['upper_hex'])
    center = sensitivity.decode(model['x0_hex'])
    _require(all(lo < value < hi for lo, value, hi in zip(lower, center, upper)), 'noncollapsed literal box')
    for point in itertools.product(*zip(lower, upper)):
        _physical(list(point), inputs)


def _callbacks(matrix: list[list[float]], residual: list[float], total: float,
               position: float, velocity: float, *, interior: bool = False) -> tuple[Callable[..., Any], ...]:
    def mapped(z: Any) -> list[float]:
        values = [float(value) for value in z]
        _require(len(values) == 6 and all(math.isfinite(value) for value in values), 'finite solver coordinates')
        return [base+math.fsum(a*b for a, b in zip(row, values)) for base, row in zip(residual, matrix)]

    def objective(z: Any) -> float:
        values = mapped(z)
        return math.fsum(value*value for value in values)/total

    def gradient(z: Any) -> list[float]:
        values = mapped(z)
        return [2*math.fsum(row[j]*value for row, value in zip(matrix, values))/total for j in range(6)]

    def block(z: Any, start: int, cost: float, reserve: float) -> float:
        values = mapped(z)[start:start+3]
        squared = math.fsum(value*value for value in values)
        return (cost-squared)/cost-reserve if cost else -squared

    def block_gradient(z: Any, start: int, cost: float) -> list[float]:
        values = mapped(z)[start:start+3]
        return [-2*math.fsum(row[j]*value for row, value in zip(matrix[start:start+3], values))
                /(cost if cost else 1.) for j in range(6)]

    return (objective, gradient,
            lambda z: block(z, 0, position, float(_POSITION_TARGET if interior else _RESERVE)),
            lambda z: block_gradient(z, 0, position),
            lambda z: block(z, 3, velocity, float(_VELOCITY_TARGET) if interior else 0.),
            lambda z: block_gradient(z, 3, velocity))


def _snapshot(value: Any) -> Any:
    if value is None or type(value) in (str, bool):
        return value
    if isinstance(value, Integral):
        return int(value)
    if isinstance(value, Real):
        number = float(value)
        return number if math.isfinite(number) else {'nonfinite': number.hex()}
    return {'unsupported_type': type(value).__name__}


def _returned(fit: Any) -> tuple[dict[str, Any], list[float]]:
    raw = {key: _snapshot(getattr(fit, key, None)) for key in ('success', 'status', 'message', 'nit', 'nfev', 'njev')}
    try:
        values = list(getattr(fit, 'x'))
    except (AttributeError, TypeError) as exc:
        raw.update(z=None, z_hex=None)
        raise ValueError('E24 solver returned no coordinate vector', raw) from exc
    raw['z'] = [_snapshot(value) for value in values]
    raw['z_hex'] = [float(value).hex() if isinstance(value, Real) and not isinstance(value, bool)
                    and math.isfinite(float(value)) else None for value in values]
    return raw, values


def _prediction(central: list[list[Fraction]], r0: list[Fraction], delta: list[Fraction], *,
                interior: bool = False) -> dict[str, Any]:
    change = [sum((value*step for value, step in zip(row, delta)), Fraction()) for row in central]
    predicted = [base+value for base, value in zip(r0, change)]
    before = [_squared(r0[:3]), _squared(r0[3:])]
    after = [_squared(predicted[:3]), _squared(predicted[3:])]
    gains = [(a-b)/a if a else None for a, b in zip(before, after)]
    nonregression = [a >= b for a, b in zip(before, after)]
    reserve = gains[0] >= _RESERVE if gains[0] is not None else after[0] == 0
    reduction = (_squared(r0)-_squared(predicted))/2
    result = {'response_scaled': [response._float(value) for value in change],
            'predicted_scaled': [response._float(value) for value in predicted],
            'predicted_si': [response._float(value*Fraction(scale)) for value, scale in zip(predicted, sensitivity.SCALES)],
            'predicted_reduction': response._float(reduction),
            'position_gain': response._float(gains[0]) if gains[0] is not None else None,
            'velocity_gain': response._float(gains[1]) if gains[1] is not None else None,
            'position_nonregression': nonregression[0], 'velocity_nonregression': nonregression[1],
            'position_reserve_met': reserve,
            'ready': reduction > Fraction(1, 1000) and all(nonregression) and reserve}
    if interior:
        velocity_reserve = gains[1] >= _VELOCITY_RESERVE if gains[1] is not None else after[1] == 0
        result['velocity_reserve_met'] = velocity_reserve
        result['ready'] = result['ready'] and velocity_reserve
    return result


def construct(bundle: dict[str, Any], *, solver: Callable[..., Any] | None = None) -> dict[str, Any]:
    """Try exactly one fixed affine solve and retain refusal diagnostics.

    ``solver`` replaces only the final SciPy ``minimize`` call for manufactured
    qualification. No propagation, profile selection or new physical model occurs.
    """
    result: dict[str, Any] = {'schema': 'ariadna-e24-proposal-v1', 'status': 'refused', 'first_error': None,
        'context': None, 'provenance': None, 'model': None,
        'solver': {**_SETTINGS, 'z0_hex': sensitivity.words([0.]*6), 'bounds': [[-1., 1.] for _ in range(6)],
                   'C0': None, 'P0': None, 'V0': None, 'position_reserve': '0.00000001', 'calls': 0, 'raw': None},
        'candidate': None, 'prediction': None, 'scientific_acceptance': False,
        'model_adopted': False, 'native_authorized': False}
    try:
        _validate(bundle)
        interior = 'generation_method' in bundle
        if interior:
            result['generation_method'] = _INTERIOR_METHOD
            result['solver'].update(position_target='0.00000002', velocity_target='0.00002',
                                    velocity_reserve='0.00001')
        frozen = json.dumps(bundle, sort_keys=True, allow_nan=False)
        result['context'] = deepcopy(bundle['response']['context'])
        result['provenance'] = {'response': deepcopy(bundle['response']['provenance']),
                                'e23': deepcopy(bundle['e23_provenance'])}
        model, central, r0, scales = _model(bundle)
        result['model'] = model
        fixed_model = deepcopy(model)
        _box(model, bundle['inputs'])
        costs = [_squared(r0), _squared(r0[:3]), _squared(r0[3:])]
        for key, value in zip(('C0', 'P0', 'V0'), costs):
            result['solver'][key] = response._float(value)
        _require(costs[0] > 0, 'already-zero total residual; no proposal')
        callbacks = _callbacks(model['A'], [response._float(v) for v in r0],
                               *[result['solver'][key] for key in ('C0', 'P0', 'V0')], interior=interior)
        if solver is None:
            import scipy
            from scipy.optimize import minimize
            _require(scipy.__version__ == '1.17.1', 'pinned SciPy 1.17.1 required')
            solve = minimize
        else:
            solve = solver
        result['solver']['calls'] = 1
        fit = solve(callbacks[0], [0.]*6, method='SLSQP', jac=callbacks[1],
                    bounds=[(-1., 1.)]*6,
                    constraints=({'type': 'ineq', 'fun': callbacks[2], 'jac': callbacks[3]},
                                 {'type': 'ineq', 'fun': callbacks[4], 'jac': callbacks[5]}),
                    options={'ftol': 1e-10, 'maxiter': 100, 'disp': False})
        try:
            raw, z_values = _returned(fit)
        except ValueError as exc:
            if len(exc.args) > 1:
                result['solver']['raw'] = exc.args[1]
            raise
        result['solver']['raw'] = raw
        _same(json.dumps(bundle, sort_keys=True, allow_nan=False), frozen, 'input changed during solve')
        _same(model, fixed_model, 'model changed during solve')
        _require(type(raw['success']) is bool and raw['success'] is True
                 and type(raw['status']) is int and raw['status'] == 0
                 and isinstance(raw['message'], str), 'successful finite solver status')
        _require(all(type(raw[key]) is int and raw[key] >= 0 for key in ('nit', 'nfev', 'njev'))
                 and raw['nit'] <= 100, 'solver work counts')
        _require(len(z_values) == 6 and all(isinstance(value, Real) and not isinstance(value, bool)
                 and math.isfinite(float(value)) and -1 <= value <= 1 for value in z_values),
                 'finite solver return within exact bounds')
        z = [Fraction(float(value)) for value in z_values]
        x0 = response._words(model['x0_hex'])
        parameters = [response._float(value+scale*coordinate) for value, scale, coordinate in zip(x0, scales, z)]
        lower, upper = response._words(model['lower_hex']), response._words(model['upper_hex'])
        _require(all(lo <= Fraction(value) <= hi for value, lo, hi in zip(parameters, lower, upper)),
                 'delivered literal parameter box')
        commands = _physical(parameters, bundle['inputs'])
        delta = [Fraction(value)-center for value, center in zip(parameters, x0)]
        result['candidate'] = {'parameters': parameters, 'parameters_hex': sensitivity.words(parameters),
                               'controls': commands, 'controls_hex': sensitivity.words(commands),
                               'actual_delta': [response._float(value) for value in delta],
                               'actual_delta_hex': sensitivity.words([response._float(value) for value in delta])}
        result['prediction'] = _prediction(central, r0, delta, interior=interior)
        _require(any(delta), 'collapsed proposed parameters')
        _require(result['candidate']['controls_hex'] not in bundle['observed_controls_hex'], 'proposal repeats observed controls')
        _require(result['prediction']['ready'], 'actual-word prediction/reserve gates failed')
        result['status'] = 'ready'
    except (ValueError, KeyError, TypeError, ArithmeticError, RuntimeError, ImportError) as exc:
        result['first_error'] = f'{type(exc).__name__}: {exc}'
    return result

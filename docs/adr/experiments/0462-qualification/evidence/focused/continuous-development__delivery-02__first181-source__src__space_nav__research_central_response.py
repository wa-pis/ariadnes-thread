"""E23 fixed central-model prediction on excluded saved command responses.

Pure arithmetic: SI states, SSB/J2000, TDB seconds since J2000. Model columns
use chart radians/fractions, never the older duration/trust scaling.
"""
from __future__ import annotations

from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
import math
from typing import Any

_SCALES = (1000.0, 1000.0, 1000.0, 0.01, 0.01, 0.01)


def _numbers(value: Any) -> list[Fraction]:
    if not isinstance(value, list) or len(value) != 6:
        raise ValueError('six finite binary64 operands required')
    result = []
    for number in value:
        if type(number) not in (int, float):
            raise ValueError('finite binary64 operand required')
        try:
            number = float(number)
        except OverflowError as exc:
            raise ValueError('finite binary64 operand required') from exc
        if not math.isfinite(number):
            raise ValueError('finite binary64 operand required')
        result.append(Fraction(number))
    return result


def _words(value: Any) -> list[Fraction]:
    if not isinstance(value, list) or len(value) != 6:
        raise ValueError('six canonical parameter words required')
    numbers = []
    for word in value:
        if not isinstance(word, str):
            raise ValueError('canonical parameter word required')
        number = float.fromhex(word)
        if not math.isfinite(number) or number.hex() != word:
            raise ValueError('canonical parameter word required')
        numbers.append(number)
    return _numbers(numbers)


def _float(value: Fraction) -> float:
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError('nonfinite derived result') from exc
    if not math.isfinite(result):
        raise ValueError('nonfinite derived result')
    return result


def _sqrt(value: Fraction) -> float:
    with localcontext() as context:
        context.prec = 90
        result = float((Decimal(value.numerator) / Decimal(value.denominator)).sqrt())
    if not math.isfinite(result):
        raise ValueError('nonfinite derived norm')
    return result


def _norm(values: list[Fraction]) -> float:
    return _sqrt(sum((v * v for v in values), Fraction()))


def _cost(values: list[Fraction]) -> Fraction:
    return sum((v * v for v in values), Fraction()) / 2


def _validate(bundle: dict[str, Any]) -> None:
    if not isinstance(bundle, dict) or set(bundle) != {
        'schema', 'context', 'x0_hex', 'old_B_hex', 'baseline', 'training',
        'challenges', 'mixed_baselines', 'provenance',
    } or bundle['schema'] != 'ariadna-e23-input-v1':
        raise ValueError('E23 bundle schema differs')
    if not isinstance(bundle['context'], dict) or any(
        bundle['context'].get(k) != v for k, v in (
            ('origin', 'SSB'), ('orientation', 'J2000'),
            ('time_scale', 'TDB seconds since J2000'),
        )
    ) or not isinstance(bundle['provenance'], dict):
        raise ValueError('E23 context/provenance differs')
    x0 = _words(bundle['x0_hex'])
    if _words(bundle['baseline']['parameters_hex']) != x0:
        raise ValueError('baseline parameters differ')
    if not isinstance(bundle['old_B_hex'], list) or len(bundle['old_B_hex']) != 6:
        raise ValueError('six old matrix rows required')
    for row in bundle['old_B_hex']:
        _words(row)
    training = bundle['training']
    if not isinstance(training, dict) or set(training) != {'plus', 'minus'}:
        raise ValueError('signed training rows required')
    for sign, rows in training.items():
        if not isinstance(rows, list) or len(rows) != 6:
            raise ValueError('six training rows per sign required')
        for axis, row in enumerate(rows):
            x = _words(row['parameters_hex'])
            if any(x[j] != x0[j] for j in range(6) if j != axis):
                raise ValueError('training changes another parameter')
            if (sign == 'plus' and x[axis] <= x0[axis]) or (
                sign == 'minus' and x[axis] >= x0[axis]
            ):
                raise ValueError('training sign/span differs')
            _numbers(row['scaled_residual'])
    rows = bundle['challenges']
    if (not isinstance(rows, list) or len(rows) != 13
            or len({row['id'] for row in rows}) != 13
            or rows[-1]['id'] != 'e21-mixed'):
        raise ValueError('thirteen distinct fixed challenges required')
    if set(bundle['mixed_baselines']) != {'first', 'last'}:
        raise ValueError('two mixed baseline rows required')
    fitting = {tuple(r['parameters_hex']) for side in training.values() for r in side}
    for row in [bundle['baseline'], *bundle['mixed_baselines'].values(), *rows]:
        _words(row['parameters_hex'])
        _numbers(row['scaled_residual'])
        _numbers(row['residual_si'])
    if any(tuple(row['parameters_hex']) in fitting for row in rows):
        raise ValueError('challenge aliases a fitting point')


def _model_response(
    matrix: list[list[Fraction]], delta: list[Fraction], r0: list[Fraction],
    observed: list[Fraction], reductions: list[Fraction], nonregression: bool,
) -> dict[str, Any]:
    response = [sum((a * b for a, b in zip(row, delta)), Fraction()) for row in matrix]
    predicted = [a + b for a, b in zip(r0, response)]
    defect = [a - b for a, b in zip(observed, response)]
    reduction = _cost(r0) - _cost(predicted)
    ratios = [v / reduction for v in reductions] if reduction > 0 else None
    observed_squared = sum((v * v for v in observed), Fraction())
    denominator = _sqrt(observed_squared)
    scales = [Fraction(s) for s in _SCALES]
    return {
        'response_scaled': [_float(v) for v in response],
        'predicted_residual_scaled': [_float(v) for v in predicted],
        'defect_scaled': [_float(v) for v in defect],
        'relative_response_defect': {
            'value': _sqrt(sum((v * v for v in defect), Fraction()) / observed_squared)
            if observed_squared else None,
            'denominator': denominator,
            'reason': None if observed_squared else 'zero observed response',
        },
        'position_defect_m': _norm([v * s for v, s in zip(defect[:3], scales[:3])]),
        'velocity_defect_m_s': _norm([v * s for v, s in zip(defect[3:], scales[3:])]),
        'predicted_position_m': _norm([v * s for v, s in zip(predicted[:3], scales[:3])]),
        'predicted_velocity_m_s': _norm([v * s for v, s in zip(predicted[3:], scales[3:])]),
        'predicted_reduction': _float(reduction),
        'quality_ratios': [_float(v) for v in ratios] if ratios else [None, None],
        'prediction_reason': None if reduction > 0 else 'nonpositive predicted reduction',
        'progress_screen': bool(
            ratios and nonregression and all(v > Fraction(1, 1000) for v in reductions)
            and all(v >= Fraction(1, 4) for v in ratios)
        ),
    }


def predict(bundle: dict[str, Any]) -> dict[str, Any]:
    """Predict all13 excluded responses with one fixed nominal/full matrix.

    This reports retrospective usefulness only; no model, commands or physical
    accuracy are adopted. Numeric operands are exact binary64 rationals.
    """
    _validate(bundle)
    x0 = _words(bundle['x0_hex'])
    r0 = _numbers(bundle['baseline']['scaled_residual'])
    columns = []
    for axis, (plus, minus) in enumerate(zip(
        bundle['training']['plus'], bundle['training']['minus'],
    )):
        span = _words(plus['parameters_hex'])[axis] - _words(minus['parameters_hex'])[axis]
        columns.append([(a - b) / span for a, b in zip(
            _numbers(plus['scaled_residual']), _numbers(minus['scaled_residual']),
        )])
    central = [list(row) for row in zip(*columns)]
    old = [_words(row) for row in bundle['old_B_hex']]
    baselines = [bundle['mixed_baselines'][key] for key in ('first', 'last')]
    baseline_r = [_numbers(row['scaled_residual']) for row in baselines]
    baseline_si = [_numbers(row['residual_si']) for row in baselines]
    rows = []
    for challenge in bundle['challenges']:
        delta = [a - b for a, b in zip(_words(challenge['parameters_hex']), x0)]
        residual = _numbers(challenge['scaled_residual'])
        si = _numbers(challenge['residual_si'])
        observed = [a - b for a, b in zip(residual, r0)]
        reductions = [_cost(base) - _cost(residual) for base in baseline_r]
        nonregression = all(
            _cost(si[part]) <= _cost(base[part])
            for base in baseline_si for part in (slice(0, 3), slice(3, 6))
        )
        models = {name: _model_response(matrix, delta, r0, observed, reductions, nonregression)
                  for name, matrix in (('old_B', old), ('central', central))}
        rows.append({
            'id': challenge['id'], 'parameters_hex': list(challenge['parameters_hex']),
            'delta_hex': [_float(v).hex() for v in delta],
            'observed_response_scaled': [_float(v) for v in observed],
            'actual': {
                'reductions': [_float(v) for v in reductions],
                'position_m': _norm(si[:3]), 'velocity_m_s': _norm(si[3:]),
                'nonregression_both': nonregression,
                'closure': _cost(si[:3]) * 2 <= Fraction(1000)**2
                and _cost(si[3:]) * 2 <= Fraction(0.01)**2,
            },
            'models': models,
        })
    return {
        'schema': 'ariadna-e23-response-report-v1',
        'status': 'retrospective-comparison-only',
        'context': deepcopy(bundle['context']), 'provenance': deepcopy(bundle['provenance']),
        'units': {'state': 'SI', 'parameters': ['rad', 'rad', 'fraction', 'rad', 'rad', 'fraction'],
                  'residual_scales_si': list(_SCALES)},
        'model_choice': {'profile': 'nominal', 'factor': '1', 'columns': 6},
        'central_chart': [[_float(v) for v in row] for row in central],
        'rows': rows,
        'primary': {'id': 'e21-mixed',
                    'central_progress_screen': rows[-1]['models']['central']['progress_screen'],
                    'old_B_progress_screen': rows[-1]['models']['old_B']['progress_screen']},
        'scientific_acceptance': False, 'model_adopted': False,
    }

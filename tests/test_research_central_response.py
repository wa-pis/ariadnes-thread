"""Manufactured E23 maps; no retained archives or native science."""
from copy import deepcopy
from fractions import Fraction
import math

import pytest

from space_nav.research_central_response import predict


def bundle(*, nonlinear: bool = False, zero: bool = False) -> dict:
    x0 = [0.125, 0.25, 0.5, -0.25, -0.125, 0.5]
    h = 2**-10
    scales = [1000., 1000., 1000., .01, .01, .01]

    def row(x: list[float], name: str) -> dict:
        d = [v - a for v, a in zip(x, x0)]
        r = [0. if zero else i + 1. + d[i] * (i + 1)
             + (d[(i + 1) % 6] * d[i] * 100 if nonlinear else 0)
             for i in range(6)]
        si = [a * b for a, b in zip(r, scales)]
        return {'id': name, 'parameters_hex': [v.hex() for v in x],
                'scaled_residual': r, 'residual_si': si}

    plus, minus, challenges = [], [], []
    for i in range(6):
        for sign, target in ((1, plus), (-1, minus)):
            x = x0.copy()
            x[i] += sign * h
            target.append(row(x, 'fit'))
            x[i] = x0[i] + sign * h / 2
            challenges.append(row(x, f'e22-half-axis{i}-{sign}'))
    challenges.append(row([x - h / 4 for x in x0], 'e21-mixed'))
    base = row(x0, 'baseline')
    matrix = [[float(i + 1 if i == j and not zero else 0).hex()
               for j in range(6)] for i in range(6)]
    return {'schema': 'ariadna-e23-input-v1',
            'context': {'origin': 'SSB', 'orientation': 'J2000',
                        'time_scale': 'TDB seconds since J2000'},
            'x0_hex': [v.hex() for v in x0], 'old_B_hex': matrix,
            'baseline': base, 'training': {'plus': plus, 'minus': minus},
            'challenges': challenges, 'mixed_baselines': {'first': base, 'last': deepcopy(base)},
            'provenance': {'artificial': True}}


def test_affine_map_predicts_every_excluded_response_exactly() -> None:
    data = bundle()
    before = deepcopy(data)
    report = predict(data)
    assert data == before
    assert report['primary']['central_progress_screen']
    assert report['primary']['old_B_progress_screen']
    assert report['model_adopted'] is report['scientific_acceptance'] is False
    assert len(report['rows']) == 13
    for row in report['rows']:
        for model in row['models'].values():
            assert model['defect_scaled'] == [0.] * 6
            assert model['relative_response_defect']['value'] == 0.
            if model['predicted_reduction'] > 0:
                assert model['quality_ratios'] == [1., 1.]
            else:
                assert model['quality_ratios'] == [None, None]
                assert model['prediction_reason'] == 'nonpositive predicted reduction'


def test_multiaxis_coupling_remains_a_visible_prediction_defect() -> None:
    result = predict(bundle(nonlinear=True))
    for row in result['rows'][:-1]:
        assert row['models']['central']['defect_scaled'] == [0.] * 6
    mixed = result['rows'][-1]
    assert mixed['models']['central']['position_defect_m'] > 0
    assert mixed['models']['central']['velocity_defect_m_s'] > 0
    assert mixed['models']['central']['relative_response_defect']['value'] > 0


def test_zero_observation_has_reason_not_epsilon() -> None:
    result = predict(bundle(zero=True))
    for row in result['rows']:
        assert row['actual']['closure']
        model = row['models']['central']
        assert model['relative_response_defect'] == {
            'value': None, 'denominator': 0., 'reason': 'zero observed response'}
        assert model['quality_ratios'] == [None, None]
        assert model['progress_screen'] is False


def test_small_nonzero_response_is_not_a_zero_classification() -> None:
    data = bundle(zero=True)
    data['challenges'][-1]['scaled_residual'][0] = 1e-200
    result = predict(data)['rows'][-1]['models']['central']['relative_response_defect']
    assert result['denominator'] == 1e-200
    assert result['value'] == 1.
    assert result['reason'] is None


def test_chart_fraction_columns_do_not_get_duration_scaling() -> None:
    data = bundle()
    data['old_B_hex'][2][2] = (1800.).hex()
    result = predict(data)
    assert result['central_chart'][2][2] == 3.
    row = result['rows'][-1]
    assert row['models']['central']['defect_scaled'] == [0.] * 6
    assert row['models']['old_B']['defect_scaled'][2] != 0.


def test_both_baselines_gate_progress_independently() -> None:
    data = bundle()
    last = data['mixed_baselines']['last']
    last['scaled_residual'] = [0.] * 6
    last['residual_si'] = [0.] * 6
    result = predict(data)['rows'][-1]
    assert result['actual']['reductions'][0] > .001
    assert result['actual']['reductions'][1] < 0
    assert result['actual']['nonregression_both'] is False
    assert result['models']['central']['progress_screen'] is False


def test_exact_intermediate_central_column_matches_literal_fraction_oracle() -> None:
    data = bundle()
    data['training']['plus'][0]['scaled_residual'][0] = math.nextafter(1e12, math.inf)
    data['training']['minus'][0]['scaled_residual'][0] = 1e12
    plus, minus = data['training']['plus'][0], data['training']['minus'][0]
    expected = ((Fraction(plus['scaled_residual'][0]) - Fraction(minus['scaled_residual'][0]))
                / (Fraction(float.fromhex(plus['parameters_hex'][0]))
                   - Fraction(float.fromhex(minus['parameters_hex'][0]))))
    assert predict(data)['central_chart'][0][0] == float(expected)


@pytest.mark.parametrize('bad', [True, float('nan'), float('inf'), '1', 10**400])
def test_invalid_residual_is_rejected(bad: object) -> None:
    data = bundle()
    data['challenges'][0]['scaled_residual'][0] = bad
    with pytest.raises(ValueError):
        predict(data)


@pytest.mark.parametrize('where,value', [
    ('schema', 'wrong'), ('context', {}), ('old_B_hex', []),
    ('x0_hex', ['0x0p+0'] * 6), ('provenance', None),
])
def test_invalid_bundle_contract_is_rejected(where: str, value: object) -> None:
    data = bundle()
    data[where] = value
    with pytest.raises(ValueError):
        predict(data)


def test_training_must_move_only_the_intended_axis_with_correct_sign() -> None:
    data = bundle()
    data['training']['plus'][0]['parameters_hex'][1] = (.251).hex()
    with pytest.raises(ValueError, match='another parameter'):
        predict(data)
    data = bundle()
    data['training']['plus'][0]['parameters_hex'] = data['x0_hex'].copy()
    with pytest.raises(ValueError, match='sign/span'):
        predict(data)


def test_challenge_cannot_alias_a_fitting_point() -> None:
    data = bundle()
    data['challenges'][-1]['parameters_hex'] = data['training']['plus'][0]['parameters_hex']
    with pytest.raises(ValueError, match='aliases'):
        predict(data)


def test_duplicate_challenges_and_missing_baseline_are_rejected() -> None:
    data = bundle()
    data['challenges'][0]['id'] = data['challenges'][1]['id']
    with pytest.raises(ValueError, match='thirteen distinct'):
        predict(data)
    data = bundle()
    del data['mixed_baselines']['last']
    with pytest.raises(ValueError, match='two mixed'):
        predict(data)

"""ADR0400 artificial algebra and producer boundaries; no SPICE or real forces."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from space_nav import research_orbit_closure as producer
from space_nav import research_sensitivity as sensitivity
from test_research_native_closure import Toy
from test_research_orbit_closure import fit
from test_research_orbit_continuation import block, successor
from test_research_orbit_epoch_span import bundle as epoch_bundle
from test_research_orbit_span import near_bound_case


METHOD = 'native-trf-padded-exact-epoch-span-v1'


def bundle(*, zero: bool = True) -> dict[str, Any]:
    data = epoch_bundle(zero=zero)
    data['method'] = METHOD
    return data


def one_batch(fun: Any, point: Any, **settings: Any) -> Any:
    residual = fun(point)
    matrix = settings['jac'](point)
    assert len(residual) == len(matrix) == 7
    assert residual[-1].hex() == (0.).hex()
    assert sensitivity.words(matrix[-1]) == [(0.).hex()]*7
    return fit(point, residual, nfev=1, njev=1)


@pytest.fixture(scope='module')
def parent() -> tuple[dict[str, Any], dict[str, Any]]:
    return block()


def test_padded_recipe_is_separate_and_fresh_without_relabeling_old_methods() -> None:
    assert producer.PADDED_EXACT_EPOCH_SPAN_METHOD == METHOD
    assert producer.EPOCH_SPAN_METHODS == (producer.EPOCH_SPAN_METHOD, METHOD)
    before = deepcopy(producer.SETTINGS)
    expected = {**before, 'ftol': 1e-12, 'xtol': 1e-12, 'tr_solver': 'exact', 'tr_options': {}}
    assert producer.solver_settings(METHOD) == expected
    assert producer.solver_settings(producer.METHOD) == before
    assert producer.solver_settings(producer.EPOCH_SPAN_METHOD) == {**before, 'ftol': 1e-12, 'xtol': 1e-12}
    fresh = producer.solver_settings(METHOD)
    fresh['x_scale'][0] = 100.
    fresh['tr_options']['maxiter'] = 999
    assert producer.solver_settings(METHOD) == expected and producer.SETTINGS == before
    with pytest.raises(ValueError, match='known orbit solver method'):
        producer.solver_settings('native-trf-exact-epoch-span-v1')


@pytest.mark.parametrize('bad', [[0.]*6, [0.]*8, [0.]*6+[-0.], [0.]*6+[1e-300],
                               [0.]*6+[False], [0.]*6+[0], [0.]*6+[math.inf]])
def test_only_genuine_seven_residuals_and_float_positive_zero_are_extracted(bad: list[Any]) -> None:
    with pytest.raises(ValueError):
        producer._solver_residual(METHOD, bad)


def test_method_aware_residual_validation_never_trims_the_raw_return() -> None:
    value = [.25, -.5, .125, 1., -2., 4., 0.]
    before = deepcopy(value)
    assert producer._solver_residual(METHOD, value) == value[:6]
    assert value == before and len(value) == 7
    assert producer._solver_residual(producer.EPOCH_SPAN_METHOD, value[:6]) == value[:6]
    with pytest.raises(ValueError):
        producer._solver_residual(producer.EPOCH_SPAN_METHOD, value)


def test_zero_seam_calls_once_and_preserves_exact_normal_equations() -> None:
    residual = [.25, -.5, .125, 1., -2., 4.]
    matrix = [[float(i == j)+(.125 if j == 6 else 0.) for j in range(7)] for i in range(6)]
    original = deepcopy(residual), deepcopy(matrix)
    calls = {'fun': 0, 'jac': 0}

    def fun(point: Any) -> list[float]:
        calls['fun'] += 1
        return residual

    def jac(point: Any) -> list[list[float]]:
        calls['jac'] += 1
        return matrix

    run: Any = SimpleNamespace(fun=fun, jac=jac)
    padded_f = producer._padded_fun(run, [0.]*7)
    padded_j = producer._padded_jac(run, [0.]*7)
    assert calls == {'fun': 1, 'jac': 1}
    assert padded_f == residual+[0.] and padded_j == matrix+[[0.]*7]
    assert padded_f[-1].hex() == (0.).hex()
    assert sensitivity.words(padded_j[-1]) == [(0.).hex()]*7
    assert (residual, matrix) == original

    def cost(values: list[float]) -> Fraction:
        return sum((Fraction(value)**2 for value in values), Fraction())/2

    def gradient(rows: list[list[float]], values: list[float]) -> list[Fraction]:
        return [sum((Fraction(row[j])*Fraction(value) for row, value in zip(rows, values)), Fraction())
                for j in range(7)]

    def normal(rows: list[list[float]]) -> list[list[Fraction]]:
        return [[sum((Fraction(row[i])*Fraction(row[j]) for row in rows), Fraction())
                 for j in range(7)] for i in range(7)]

    assert cost(padded_f) == cost(residual)
    assert gradient(padded_j, padded_f) == gradient(matrix, residual)
    assert normal(padded_j) == normal(matrix)


def test_padded_m7_analytic_regression_returns_the_actual_interior_gn_optimum() -> None:
    import numpy as np
    from scipy.optimize._lsq.common import solve_lsq_trust_region
    epsilon = 1e-3
    root_half = math.sqrt(.5)
    singular = np.array([math.sqrt(3.)]+[math.sqrt(2.)]*5+[1.])
    vectors = np.zeros((7, 7))
    vectors[0, 0] = vectors[0, 6] = vectors[6, 0] = root_half
    vectors[6, 6] = -root_half
    for axis in range(1, 6):
        vectors[axis, axis] = 1.
    projected = np.array([epsilon*math.sqrt(2./3.)]+[0.]*6)
    actual, alpha, iterations = solve_lsq_trust_region(7, 7, projected, singular, vectors, 1.)
    expected = [-epsilon/3]+[0.]*5+[-epsilon/3]
    assert math.dist(actual.tolist(), expected) <= 1e-10
    assert math.hypot(*actual) < 1. and alpha == 0. and iterations == 0
    # Independent J=[I6,e0], D=I7 stationary equations and objective, not helper metadata.
    point = [Fraction(float(value)) for value in actual]
    residual = [*point[:6]]
    residual[0] += point[6]+Fraction(epsilon)
    gradient = [2*value for value in point]
    gradient[0] = 2*point[0]+point[6]+Fraction(epsilon)
    gradient[6] = point[0]+2*point[6]+Fraction(epsilon)
    objective = (sum(value**2 for value in residual)+sum(value**2 for value in point))/2
    assert abs(float(objective)-epsilon**2/6) <= 1e-10
    assert math.hypot(*(float(value) for value in gradient)) <= 1e-10


def affine_case(case: str) -> tuple[Any, dict[str, Any]]:
    """Run one bounded artificial case and reconstruct its actual equations independently."""
    import importlib.metadata
    import numpy as np
    from scipy.optimize import least_squares
    assert importlib.metadata.version('scipy') == '1.17.1'
    matrix = [[float(i == j or (i == 0 and j == 6)) for j in range(7)] for i in range(6)]
    target = [.125, -.0625, .03125, -.125, .0625, -.03125]
    initial, lower, upper = [0.]*7, [-2.]*7, [2.]*7
    if case == 'exterior':
        matrix[0][6] = 0.
        target[0] = 2.
        upper[0] = .25
    elif case == 'rank-deficient':
        matrix[3:] = [[0.]*7 for _ in range(3)]
        target[3:] = [0.]*3
    elif case == 'zero-gradient':
        initial = target+[0.]
    array, destination = np.array(matrix), np.array(target)
    calls = {'fun': 0, 'jac': 0}

    def fun(point: Any) -> list[float]:
        calls['fun'] += 1
        assert calls['fun'] <= 18
        return [*array.dot(point)-destination, 0.]

    def jac(point: Any) -> list[list[float]]:
        calls['jac'] += 1
        assert calls['jac'] <= 18
        return matrix+[[0.]*7]

    result = least_squares(fun, initial, jac=jac, bounds=(lower, upper), **producer.solver_settings(METHOD))
    assert result.nfev == calls['fun'] <= 18 and result.njev == calls['jac'] <= 18
    assert len(result.fun) == 7 and result.fun[-1].hex() == (0.).hex()
    assert result.jac.shape == (7, 7) and np.array_equal(result.jac[-1], [0.]*7)
    actual = [Fraction(float(value)) for value in result.x]
    residual = [sum((Fraction(a)*x for a, x in zip(row, actual)), Fraction())-Fraction(t)
                for row, t in zip(matrix, target)]
    gradient = [sum((Fraction(row[j])*value for row, value in zip(matrix, residual)), Fraction())
                for j in range(7)]
    eta = max(abs(value*(Fraction(hi)-x if value < 0 else x-Fraction(lo) if value > 0 else 1))
              for value, x, lo, hi in zip(gradient, actual, lower, upper))
    oracle = sum((value*value for value in residual), Fraction())/2
    normal = [[sum((Fraction(row[i])*Fraction(row[j]) for row in matrix), Fraction())
               for j in range(7)] for i in range(7)]
    projected = [sum((Fraction(row[j])*Fraction(t) for row, t in zip(matrix, target)), Fraction())
                 for j in range(7)]
    assert gradient == [sum((entry*x for entry, x in zip(row, actual)), Fraction())-rhs
                        for row, rhs in zip(normal, projected)]
    assert math.dist(result.fun[:6].tolist(), [float(value) for value in residual]) <= 1e-10
    assert math.dist(result.grad.tolist(), [float(value) for value in gradient]) <= 1e-10
    assert abs(float(Fraction(float(result.cost))-oracle)) <= 1e-10
    assert all(math.isfinite(float(value)) for value in [*result.x, *result.fun, *result.grad, result.cost, result.optimality])
    return result, {'case': case, 'matrix': matrix, 'target': target, 'initial': initial,
        'lower': lower, 'upper': upper, 'residual_fraction': [str(value) for value in residual],
        'gradient_fraction': [str(value) for value in gradient], 'eta_fraction': str(eta),
        'cost_fraction': str(oracle), 'calls': calls}


@pytest.mark.parametrize('case', ['interior', 'zero-gradient'])
def test_actual_pinned_padded_solver_known_feasible_root_satisfies_box_kkt(case: str) -> None:
    result, oracle = affine_case(case)
    assert result.status == 1 and result.success
    assert Fraction(oracle['eta_fraction']) < Fraction(1e-8)
    assert math.hypot(*(float(Fraction(value)) for value in oracle['residual_fraction'])) <= 1e-7
    if case == 'zero-gradient':
        assert result.nfev == result.njev == 1


@pytest.mark.parametrize('case', ['exterior', 'rank-deficient'])
def test_padded_rank_or_exterior_case_retains_unconverged_cap_and_fails_kkt(
        case: str, tmp_path: Path) -> None:
    # First qualification's unconditional-stationarity hypothesis failed for
    # these unchanged fixtures. Retain the actual negative numerical outcome;
    # padding is not a universal remedy for the genuinely singular secular path.
    result, oracle = affine_case(case)
    record = {'schema': 'ariadna-e29-padded-exact-negative-artificial-v1',
        'method': METHOD, 'solver_settings': producer.solver_settings(METHOD), 'oracle': oracle,
        'status': int(result.status), 'success': bool(result.success), 'message': result.message,
        'nfev': int(result.nfev), 'njev': int(result.njev), 'x': result.x.tolist(),
        'fun': result.fun.tolist(), 'grad': result.grad.tolist(), 'cost': float(result.cost),
        'optimality': float(result.optimality), 'active_mask': result.active_mask.tolist(),
        'root_verified': False, 'kkt_verified': False, 'trajectory_eligibility_assessed': False,
        'scientific_acceptance': False, 'model_adopted': False,
        'source_sha256': {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in (Path(producer.__file__), Path(__file__))}}
    artifact = tmp_path/'negative-outcome.json'
    with artifact.open('x') as stream:
        json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')
    print('ADR0400 negative artificial outcome:', artifact)
    assert result.status == 0 and result.success is False
    assert result.nfev == oracle['calls']['fun'] == 18
    assert Fraction(oracle['eta_fraction']) > Fraction(1e-8)
    assert Fraction(oracle['cost_fraction']) > 0
    assert math.hypot(*result.grad) > 0
    assert not record['root_verified'] and not record['kkt_verified'] and not record['trajectory_eligibility_assessed']



def test_actual_pinned_near_bound_physical_root_uses_only_the_padded_solver_seam() -> None:
    data, factory, proof = near_bound_case()
    data.update(method=METHOD, numerical_policy=producer.span_policy(METHOD))
    data['inputs']['context']['candidate'] = {'departure_epoch_tdb_s': 2.**29, 'arrival_epoch_tdb_s': 2.**30}
    before = deepcopy(data)
    result = producer.solve(data, factory=factory, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    assert result['nominal_closure'] and result['tighter_closure'] and result['numerical_agreement']
    assert result['closure_candidate'] and result['optimizer']['status'] == -2
    assert len(result['optimizer']['fun']) == 7 and result['optimizer']['fun'][-1].hex() == (0.).hex()
    assert all(len(item['scaled_residual']) == 6 for item in result['observations'])
    assert all(len(item['matrix']) == 6 and all(len(row) == 7 for row in item['matrix'])
               for item in result['jacobians'])
    assert float.fromhex(result['rows'][result['selected_row_id']]['parameters_hex'][2]) > float.fromhex(proof['old_upper_hex'])
    assert not result['scientific_acceptance'] and not result['model_adopted'] and data == before


def test_full_239_by_717_padded_path_keeps_all_confirmation_reserves() -> None:
    data = bundle()

    def full(fun: Any, point: Any, **settings: Any) -> Any:
        for _ in range(18):
            residual = fun(point)
            matrix = settings['jac'](point)
            assert len(residual) == len(matrix) == 7
        return fit(point, residual, nfev=18, njev=18)

    result = producer.solve(data, factory=Toy(data), solver=full, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    assert result['objective_requests'] == len(result['jacobians']) == 18
    assert result['native_evaluations'] == 239 and result['attempted_arcs'] == result['completed_arcs'] == 717
    assert all(value is not None for value in result['verification'].values())
    assert len(result['optimizer']['fun']) == 7 and result['numerical_policy'] == data['numerical_policy']


@pytest.mark.parametrize('failure', ['native', 'repeat', 'final'])
def test_padded_failures_preserve_actual_work_and_do_not_retry(failure: str) -> None:
    data = bundle(zero=False)
    toy = Toy(data, failure=failure)
    result = producer.solve(data, factory=toy, solver=one_batch, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'partial-failed' and result['first_error']
    assert result['native_evaluations'] <= 239 and result['attempted_arcs'] <= 717
    assert toy.roles.count('returned-repeat') <= 1 and not result['closure_candidate']


@pytest.mark.parametrize('damage', ['drop', 'negative-zero', 'integer-zero', 'nonzero', 'more-requests'])
def test_padded_optimizer_tamper_or_nineteenth_objective_is_retained_before_selection(damage: str) -> None:
    data = bundle(zero=False)

    def wrong(fun: Any, point: Any, **settings: Any) -> Any:
        if damage == 'more-requests':
            for _ in range(19):
                fun(point)
            raise AssertionError('the nineteenth request must refuse before evaluator entry')
        result = one_batch(fun, point, **settings)
        if damage == 'drop':
            result.fun.pop()
        else:
            result.fun[-1] = {'negative-zero': -0., 'integer-zero': 0, 'nonzero': 1e-300}[damage]
        return result

    result = producer.solve(data, factory=Toy(data), solver=wrong, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'partial-failed' and result['first_error']
    assert result['selected_row_id'] is None
    assert result['objective_requests'] <= 18 and result['native_evaluations'] <= 239
    if damage == 'more-requests':
        assert result['objective_requests'] == 18
        assert sum(row['role'] == 'objective' for row in result['rows']) == 18


def test_lsmr_source_identity_is_preserved_in_first_padded_child(parent: tuple[dict[str, Any], dict[str, Any]]) -> None:
    data, raw = parent
    updated = successor(data, raw)
    updated['method'] = METHOD
    original = deepcopy(updated)
    producer._validate(updated)
    assert updated['provenance']['continuation_source']['research_eligibility']['method'] == producer.EPOCH_SPAN_METHOD
    result = producer.solve(updated, factory=Toy(updated), solver=one_batch, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    report = producer.research_continuation(updated, result)
    assert report['method'] == METHOD and not report['eligible'] and report['reason'] == 'not-solver-limit'
    assert len(result['optimizer']['fun']) == 7 and updated == original


@pytest.mark.parametrize(('parent_method', 'child_method', 'accepted'), [
    (producer.EPOCH_SPAN_METHOD, producer.EPOCH_SPAN_METHOD, True),
    (producer.EPOCH_SPAN_METHOD, METHOD, True), (METHOD, METHOD, True),
    (METHOD, producer.EPOCH_SPAN_METHOD, False),
    ('native-trf-exact-epoch-span-v1', METHOD, False), (producer.SPAN_METHOD, METHOD, False),
])
def test_pure_source_proof_enforces_directed_method_pairs(
        parent: tuple[dict[str, Any], dict[str, Any]], parent_method: str, child_method: str, accepted: bool) -> None:
    data, raw = parent
    updated = successor(data, raw)
    updated['method'] = child_method
    updated['provenance']['continuation_source']['research_eligibility']['method'] = parent_method
    if accepted:
        producer._validate(updated)
    else:
        with pytest.raises(ValueError, match='declared directed epoch continuation'):
            producer._validate(updated)


def test_unpadded_exact_identity_still_refuses_before_factory() -> None:
    data = bundle()
    data['method'] = 'native-trf-exact-epoch-span-v1'
    result = producer.solve(data, factory=lambda *_: pytest.fail('factory forbidden'),
                            solver=one_batch, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'preflight-refused' and result['native_evaluations'] == 0
    assert result['first_error'] and not result['initializer']

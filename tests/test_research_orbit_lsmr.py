"""ADR0386's bounded algebra qualification, without trajectory or archive work."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from copy import deepcopy
from dataclasses import dataclass
from fractions import Fraction
import importlib.metadata
import math
import time
from typing import Any

import numpy as np
import pytest

_RECIPE = {'method': 'trf', 'tr_solver': 'lsmr', 'loss': 'linear',
           'x_scale': [.25, .25, .1, .25, .25, .1, .25],
           'ftol': 1e-8, 'xtol': 1e-8, 'gtol': 1e-8, 'max_nfev': 18,
           'verbose': 0, 'workers': None,
           'tr_options': {'regularize': True, 'damp': 0.0, 'atol': 1e-12,
                          'btol': 1e-12, 'conlim': 1e8, 'maxiter': 7, 'show': False}}


@dataclass(slots=True)
class _Budget:
    started_s: float
    calls: int = 0
    exact_calls: int = 0
    lsmr_calls: int = 0

    def check(self) -> None:
        assert self.calls+3 <= 32, '32-invocation total includes the consumed first three calls'
        assert time.monotonic()-self.started_s < 60., '60-second inclusive algebra-stage ceiling'

    def invoke(self, kind: str, function: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        self.check()
        assert self.calls < 29
        self.calls += 1
        if kind == 'exact':
            self.exact_calls += 1
        else:
            assert kind == 'lsmr'
            self.lsmr_calls += 1
        try:
            return function(*args, **kwargs)
        finally:
            self.check()


@pytest.fixture(scope='module', autouse=True)
def budget() -> Iterator[_Budget]:
    counter = _Budget(time.monotonic())
    assert importlib.metadata.version('scipy') == '1.17.1'
    yield counter
    counter.check()
    print(f'ADR0386 corrected algebra invocations={counter.calls} exact={counter.exact_calls} lsmr={counter.lsmr_calls} prior_consumed=3 total={counter.calls+3} elapsed_s={time.monotonic()-counter.started_s:.6f}')


def _matvec(matrix: list[list[float]], point: list[float]) -> list[Fraction]:
    return [sum((Fraction(a)*Fraction(x) for a, x in zip(row, point)), Fraction()) for row in matrix]


def _norm(values: list[Fraction]) -> float:
    return math.hypot(*(float(value) for value in values))


def test_original_exact_dimension_branch_reproduces_nonoptimal_boundary_step(budget: _Budget) -> None:
    from scipy.optimize._lsq.common import solve_lsq_trust_region
    epsilon = 1e-3
    # J=[I6,e0], D=I7. The augmented normal matrix is J.T@J+I7.
    # Its eigenvalues are3,2,2,2,2,2,1. Independent optimum:
    # p0=p6=-epsilon/3, others0, norm=sqrt(2)*epsilon/3 < Delta.
    root_half = math.sqrt(.5)
    singular = np.array([math.sqrt(3.)]+[math.sqrt(2.)]*5+[1.])
    vectors = np.zeros((7, 7))
    vectors[0, 0] = vectors[0, 6] = vectors[6, 0] = root_half
    vectors[6, 6] = -root_half
    for axis in range(1, 6):
        vectors[axis, axis] = 1.
    projected = np.array([epsilon*math.sqrt(2./3.)]+[0.]*6)
    radius = 1.
    old, alpha, iterations = budget.invoke('exact', solve_lsq_trust_region,
                                           7, 6, projected, singular, vectors, radius)
    control, control_alpha, control_iterations = budget.invoke('exact', solve_lsq_trust_region,
                                                              7, 13, projected, singular, vectors, radius)
    expected = [-epsilon/3]+[0.]*5+[-epsilon/3]
    assert all(math.isfinite(v) for v in [*old, alpha, *control, control_alpha])
    assert math.hypot(*old) == pytest.approx(radius, rel=1e-12)
    assert iterations == 10 and alpha < 0
    assert math.dist(control.tolist(), expected) <= 1e-10
    assert control_alpha == 0 and control_iterations == 0
    # A direct independent objective and stationary equation, not the helper's output cost.
    def objective(point: Any) -> float:
        residual = [Fraction(float(point[i])) for i in range(6)]
        residual[0] += Fraction(float(point[6]))+Fraction(epsilon)
        return float((sum(v*v for v in residual)+sum(Fraction(float(v))**2 for v in point))/2)

    assert objective(old) > objective(expected)
    assert abs(objective(control)-epsilon**2/6) <= 1e-10
    gradient = [2.*control[i] for i in range(7)]
    gradient[0] = 2.*control[0]+control[6]+epsilon
    gradient[6] = control[0]+2.*control[6]+epsilon
    assert math.hypot(*gradient) <= 1e-10


@pytest.mark.parametrize('case', ['interior', 'exterior', 'rank-deficient', 'zero-gradient', 'near-boundary'])
def test_pinned_lsmr_known_root_or_box_kkt(case: str, budget: _Budget) -> None:
    from scipy.optimize import least_squares
    matrix = [[float(i == j) for j in range(7)] for i in range(6)]
    target = [.125, -.0625, .03125, -.125, .0625, -.03125]
    initial = [0.]*6+[.2]
    lower, upper = [-2.]*7, [2.]*7
    expected = target+[initial[-1]]
    identified = list(range(6))
    if case == 'exterior':
        target = [2.]+[0.]*5
        upper[0] = .25
        expected = [.25]+[0.]*5+[initial[-1]]
    elif case == 'rank-deficient':
        matrix[3:] = [[0.]*7 for _ in range(3)]
        target[3:] = [0.]*3
        expected = target+[initial[-1]]
        identified = list(range(3))
    elif case == 'zero-gradient':
        initial = target+[.2]
    elif case == 'near-boundary':
        upper[0] = 1.
        target = [1.-1e-6]+[0.]*5
        initial = [1.-.5e-6]+[0.]*5+[.2]
        expected = target+[initial[-1]]
    array = np.array(matrix)
    destination = np.array(target)
    calls = {'fun': 0, 'jac': 0}
    callbacks: list[dict[str, Any]] = []

    def residual(point: Any) -> Any:
        budget.check()
        calls['fun'] += 1
        assert calls['fun'] <= 18
        assert np.all(np.isfinite(point)) and np.all(np.array(lower) <= point) and np.all(point <= np.array(upper))
        return array@point-destination

    def jacobian(point: Any) -> Any:
        budget.check()
        calls['jac'] += 1
        return array.copy()

    def callback(intermediate_result: Any) -> None:
        callbacks.append({'x': intermediate_result.x.copy(), 'fun': intermediate_result.fun.copy(),
                          'nfev': intermediate_result.nfev, 'nit': intermediate_result.nit})

    result = budget.invoke('lsmr', least_squares, residual, np.array(initial),
                           jac=jacobian, bounds=(np.array(lower), np.array(upper)),
                           callback=callback, **deepcopy(_RECIPE))
    print(f'case={case} status={result.status} nfev={result.nfev} njev={result.njev} optimality={result.optimality:.17g}')
    assert result.nfev == calls['fun'] <= 18 and result.njev == calls['jac']
    assert result.success is True and result.status in (1, 2, 3, 4)
    assert all(math.isfinite(float(v)) for v in [*result.x, *result.fun, *result.grad, result.cost, result.optimality])
    assert len(result.x) == 7 and len(result.fun) == 6 and result.jac.shape == (6, 7)
    assert all(a <= v <= b for a, v, b in zip(lower, result.x, upper))
    assert [entry['nit'] for entry in callbacks] == list(range(1, len(callbacks)+1))
    assert all(1 <= entry['nfev'] <= result.nfev for entry in callbacks)
    if callbacks:
        assert np.array_equal(callbacks[-1]['x'], result.x)
        assert np.array_equal(callbacks[-1]['fun'], result.fun)
    actual = [float(v) for v in result.x]
    oracle_residual = [a-Fraction(b) for a, b in zip(_matvec(matrix, actual), target)]
    expected_residual = [a-Fraction(b) for a, b in zip(_matvec(matrix, expected), target)]
    oracle_cost = sum(v*v for v in oracle_residual)/2
    optimum_cost = sum(v*v for v in expected_residual)/2
    scale = max(1., math.hypot(*(expected[i] for i in identified)))
    normalized_root_error = math.hypot(*(actual[i]-expected[i] for i in identified))/scale
    # The1e-10 threshold checks independent equation reconstruction, not
    # coordinate accuracy that the unchanged gtol1e-8 never promised.
    gradient = [sum((Fraction(matrix[i][j])*oracle_residual[i] for i in range(6)), Fraction()) for j in range(7)]
    directional = []
    for value, point, lo, hi in zip(gradient, actual, lower, upper):
        directional.append(Fraction(hi)-Fraction(point) if value < 0 else
                           Fraction(point)-Fraction(lo) if value > 0 else Fraction(1))
    eta = max(abs(g*v) for g, v in zip(gradient, directional))
    residual_scale = max(1., math.hypot(*target), _norm(oracle_residual))
    gradient_scale = max(1., _norm(gradient))
    residual_reconstruction = _norm([Fraction(float(v))-q for v, q in zip(result.fun, oracle_residual)])/residual_scale
    gradient_reconstruction = _norm([Fraction(float(v))-q for v, q in zip(result.grad, gradient)])/gradient_scale
    cost_reconstruction = abs(float(Fraction(float(result.cost))-oracle_cost))/max(1., abs(float(oracle_cost)))
    metric_reconstruction = abs(float(Fraction(float(result.optimality))-eta))/max(1., float(eta))
    print(f'case={case} root_error={normalized_root_error:.17g} oracle_eta={float(eta):.17g} '
          f'cost_gap={float(oracle_cost-optimum_cost):.17g} '
          f'reconstruction=residual:{residual_reconstruction:.17g},gradient:{gradient_reconstruction:.17g},'
          f'cost:{cost_reconstruction:.17g},metric:{metric_reconstruction:.17g} '
          f'returned_x={actual!r} returned_fun={result.fun.tolist()!r} returned_grad={result.grad.tolist()!r}')
    assert max(residual_reconstruction, gradient_reconstruction,
               cost_reconstruction, metric_reconstruction) <= 1e-10
    # Every callback keeps its actual point and residual; verify those returned
    # quantities using the same independent affine equations without new calls.
    for entry in callbacks:
        callback_residual = [a-Fraction(b) for a, b in zip(_matvec(matrix, entry['x'].tolist()), target)]
        error = _norm([Fraction(float(v))-q for v, q in zip(entry['fun'], callback_residual)])
        assert error/max(1., _norm(callback_residual), math.hypot(*target)) <= 1e-10
    assert result.status == 1, 'known-root fixtures require verified stationarity, not stagnation'
    fixed_gtol = Fraction(_RECIPE['gtol'])
    assert eta < fixed_gtol
    observed_bounds, fixed_bounds = [], []
    for index in identified:
        if target[index] > upper[index]:
            divisor = Fraction(target[index])-Fraction(upper[index])
        elif target[index] < lower[index]:
            divisor = Fraction(lower[index])-Fraction(target[index])
        else:
            divisor = directional[index]
        assert divisor > 0
        observed_bounds.append(eta/divisor)
        fixed_bounds.append(fixed_gtol/divisor)
    errors = [Fraction(actual[i])-Fraction(expected[i]) for i in identified]
    # These are exact derived inequalities, with no selected replacement
    # coordinate tolerance and no assertion of null-space uniqueness.
    assert sum(v*v for v in errors) <= sum(v*v for v in observed_bounds)
    assert sum(v*v for v in errors) < sum(v*v for v in fixed_bounds)
    print(f'case={case} stationarity=verified-fixed-gtol '
          f'observed_eta_root_bound={_norm(observed_bounds)/scale:.17g} '
          f'fixed_gtol_root_bound={_norm(fixed_bounds)/scale:.17g} '
          f'identified_coordinates={identified!r} null_coordinate_uniqueness=not-claimed')
    assert np.array_equal(result.active_mask, [0.]*7) if case != 'exterior' else result.active_mask[0] == 1
    if case == 'zero-gradient':
        assert result.nfev == result.njev == 1 and not callbacks

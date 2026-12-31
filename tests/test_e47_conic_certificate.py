"""Independent exact one-cone primal/dual oracles, including invalid squaring."""
from fractions import Fraction
from typing import Any

import pytest

from space_nav.research_e47 import pareto as p


def scalar_problem(scale: Fraction = Fraction(1)) -> dict[str, Any]:
    """Minimize -scale*g: |2+x| <= 2-g, -1<=x<=1, 0<=g<=2.

    The constraint implies g<=-x<=1. Thus (-1,1) attains the exact
    lower bound -scale. A single Lorentz multiplier scale proves it.
    """
    zero = Fraction()
    return {"dimension": 2, "bounds": ((Fraction(-1), Fraction(1)), (zero, Fraction(2))),
            "rows": (), "limits": (), "linear": (zero, -scale),
            "quadratic": (zero, zero), "cones": [{
                "base": (Fraction(2), zero, zero),
                "matrix": ((Fraction(1), zero), (zero, zero), (zero, zero)),
                "cap": Fraction(2), "slope": (zero, Fraction(-1))}]}


@pytest.mark.parametrize("scale", [Fraction(1, 4096), Fraction(1), Fraction(4096)])
def test_exact_scalar_bound_and_multiplier(scale: Fraction) -> None:
    certificate = p._certificate(scalar_problem(scale), (Fraction(-1), Fraction(1)), (scale,))
    assert certificate["passed"] and certificate["feasible"]
    assert p._fraction(certificate["objective_fraction"]) == -scale
    assert p._fraction(certificate["lower_bound_fraction"]) == -scale
    assert p._fraction(certificate["gap_fraction"]) == 0


def test_squaring_a_negative_cone_cap_cannot_prove_feasibility() -> None:
    problem = scalar_problem()
    problem["cones"][0]["cap"] = Fraction()
    certificate = p._certificate(problem, (Fraction(-1), Fraction(1)), (Fraction(1),))
    assert certificate["cone_checks"][0]["squared_feasible"]
    assert not certificate["cone_checks"][0]["cap_nonnegative"]
    assert not certificate["feasible"] and not certificate["passed"]


def test_zero_dual_does_not_certify_an_optimal_primal_point() -> None:
    certificate = p._certificate(scalar_problem(), (Fraction(-1), Fraction(1)), (Fraction(),))
    assert certificate["feasible"]
    assert p._fraction(certificate["gap_fraction"]) == 1
    assert not certificate["passed"]


def test_feasible_suboptimal_point_keeps_a_nonzero_gap() -> None:
    certificate = p._certificate(scalar_problem(), (Fraction(), Fraction()), (Fraction(1),))
    assert certificate["feasible"]
    assert p._fraction(certificate["gap_fraction"]) == 1
    assert not certificate["passed"]


def test_negative_multiplier_is_rejected() -> None:
    with pytest.raises(ValueError, match="multipliers differ"):
        p._certificate(scalar_problem(), (Fraction(-1), Fraction(1)), (Fraction(-1),))


def test_dual_direction_must_stay_inside_the_unit_ball(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(p, "_supports", lambda problem, x: [(Fraction(2), Fraction(), Fraction())])
    certificate = p._certificate(scalar_problem(), (Fraction(-1), Fraction(1)), (Fraction(1),))
    assert not certificate["cone_checks"][0]["dual_ball_feasible"]
    assert not certificate["passed"]


@pytest.mark.parametrize("exponent", [-2000, -100, 0, 100, 2000])
def test_norm_square_scaling_avoids_float_overflow_and_underflow(exponent: int) -> None:
    # All roots are representable finite floats; their squares need not be.
    root = Fraction(2) ** (exponent // 2)
    assert p._sqrt_bounds(Fraction(2) ** exponent) == (root, root)


def test_constant_infeasible_cone_cannot_pass_a_zero_objective() -> None:
    problem = scalar_problem()
    problem["linear"] = (Fraction(), Fraction())
    problem["cones"][0]["matrix"] = ((Fraction(), Fraction()),) * 3
    problem["cones"][0]["slope"] = (Fraction(), Fraction())
    problem["cones"][0]["cap"] = Fraction(1)
    certificate = p._certificate(problem, (Fraction(), Fraction()), (Fraction(),))
    assert certificate["gap"] == 0
    assert not certificate["feasible"] and not certificate["passed"]


def test_unattainable_gain_floor_has_an_independent_separating_bound() -> None:
    problem = scalar_problem()
    problem["linear"] = (Fraction(), Fraction())
    problem["bounds"] = ((Fraction(-1), Fraction(1)), (Fraction(3, 2), Fraction(2)))
    # The cone requires x+g<=0. The box and requested beta=3/2 instead give
    # x+g>=1/2. Unit support1 and multiplier1 expose the exact contradiction.
    certificate = p._certificate(problem, (Fraction(-1), Fraction(3, 2)), (Fraction(1),))
    assert p._fraction(certificate["lower_bound_fraction"]) == Fraction(1, 2)
    assert not certificate["feasible"] and not certificate["passed"]


@pytest.mark.parametrize("square", [Fraction(2), Fraction(2, 3), Fraction(17, 256)])
def test_nonperfect_root_enclosures_are_adjacent_and_outward(square: Fraction) -> None:
    import math

    lower, upper = p._sqrt_bounds(square)
    assert lower * lower < square < upper * upper
    assert math.nextafter(float(lower), math.inf) == float(upper)


def test_implied_cap_row_certifies_a_near_zero_norm_without_radial_instability() -> None:
    zero, one = Fraction(), Fraction(1)
    problem = scalar_problem()
    problem["cones"][0]["base"] = (zero, zero, zero)
    problem["cones"][0]["cap"] = one
    # |x|<=1-g already implies g<=1. Adding that affine row changes no
    # feasible point. It gives a direction-independent lower bound f*>=-1.
    problem["rows"], problem["limits"] = ((zero, one),), (one,)
    epsilon = Fraction(1, 2**40)
    point = (epsilon, one - epsilon)
    certificate = p._certificate(problem, point, (one, zero))
    assert certificate["passed"] and certificate["feasible"]
    assert p._fraction(certificate["lower_bound_fraction"]) == -one
    assert p._fraction(certificate["gap_fraction"]) == epsilon
    problem["rows"], problem["limits"] = (), ()
    radial_only = p._certificate(problem, point, (one,))
    assert radial_only["feasible"] and not radial_only["passed"]

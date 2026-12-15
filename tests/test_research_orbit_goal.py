"""Independent artificial E29 orbital/derivative and initializer qualification."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from decimal import Decimal, localcontext
from fractions import Fraction
import math
from types import SimpleNamespace
from typing import Any

import pytest
from space_nav import research_orbit_goal as orbit


def goal(**changes: Any) -> orbit.OrbitGoal:
    values = {"epoch_tdb_s": 100., "body_state_si": (0.,) * 6,
              "semi_major_axis_m": 1e7, "eccentricity": .2, "inclination_rad": .3,
              "raan_rad": .2, "argument_of_periapsis_rad": .4, "gm_m3_s2": 4e13}
    values.update(changes)
    return orbit.OrbitGoal(**values)


def decimal_sincos(value: Decimal) -> tuple[Decimal, Decimal]:
    """Independent convergent Taylor series; no production trigonometry."""
    sine, cosine = value, Decimal(1)
    sin_term, cos_term = value, Decimal(1)
    threshold = Decimal("1e-130")
    for index in range(1, 200):
        sin_term *= -value * value / ((2 * index) * (2 * index + 1))
        cos_term *= -value * value / ((2 * index - 1) * (2 * index))
        sine += sin_term
        cosine += cos_term
        if abs(sin_term) < threshold and abs(cos_term) < threshold:
            return sine, cosine
    raise AssertionError("independent trigonometric oracle did not converge")


def decimal_target(data: orbit.OrbitGoal, phase: Decimal, precision: int) -> list[Decimal]:
    """Decimal orbital conversion with independent sequential Euler rotations."""
    with localcontext() as context:
        context.prec = precision
        a, e, gm = (Decimal.from_float(value) for value in (
            data.semi_major_axis_m, data.eccentricity, data.gm_m3_s2))
        sp, cp = decimal_sincos(phase)
        so, co = decimal_sincos(Decimal.from_float(data.raan_rad))
        si, ci = decimal_sincos(Decimal.from_float(data.inclination_rad))
        sw, cw = decimal_sincos(Decimal.from_float(data.argument_of_periapsis_rad))
        p = a * (1 - e * e)
        distance = p / (1 + e * cp)
        speed = (gm / p).sqrt()
        result: list[Decimal] = []
        for x, y in ((distance * cp, distance * sp), (-speed * sp, speed * (e + cp))):
            wx, wy = cw * x - sw * y, sw * x + cw * y
            ix, iy, iz = wx, ci * wy, si * wy
            result.extend((co * ix - so * iy, so * ix + co * iy, iz))
        return [Decimal.from_float(base) + value for base, value in zip(data.body_state_si, result)]


def decimal_derivative(data: orbit.OrbitGoal, phase: float, precision: int,
                       mesh: str) -> list[Decimal]:
    with localcontext() as context:
        context.prec = precision
        value, step = Decimal.from_float(phase), Decimal(mesh)
        plus = decimal_target(data, value + step, precision)
        minus = decimal_target(data, value - step, precision)
        return [(a - b) / (2 * step) for a, b in zip(plus, minus)]


def norm(values: list[Decimal]) -> Decimal:
    with localcontext() as context:
        context.prec = 100
        return sum((value * value for value in values), Decimal()).sqrt()


@pytest.mark.parametrize("eccentricity,inclination,phase", [
    (0., 0., 0.), (.2, .3, .7), (.8, 2.4, math.pi),
    (.2, .3, math.nextafter(math.tau, 0.)), (.2, .3, 1e-12),
])
def test_state_and_derivative_against_independently_converged_decimal(
    eccentricity: float, inclination: float, phase: float,
) -> None:
    data = goal(eccentricity=eccentricity, inclination_rad=inclination,
                body_state_si=(1.1e11, -9e10, 4e9, 10000., -20000., 200.))
    state, derivative = orbit.target(data, phase)
    first = decimal_target(data, Decimal.from_float(phase), 80)
    second = decimal_target(data, Decimal.from_float(phase), 100)
    d1 = decimal_derivative(data, phase, 80, "1e-14")
    d2 = decimal_derivative(data, phase, 100, "5e-15")
    for start, bound in ((0, Decimal("0.001")), (3, Decimal("0.000001"))):
        selection = slice(start, start + 3)
        assert norm([a - b for a, b in zip(first[selection], second[selection])]) < bound / 10
        assert norm([a - b for a, b in zip(d1[selection], d2[selection])]) < bound / 10
        assert norm([Decimal.from_float(a) - b for a, b in zip(state[selection], second[selection])]) <= bound
        assert norm([Decimal.from_float(a) - b for a, b in zip(derivative[selection], d2[selection])]) <= bound


def cross(a: list[float], b: list[float]) -> list[float]:
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def test_prograde_energy_angular_momentum_and_same_phase() -> None:
    data = goal(inclination_rad=0., raan_rad=0., argument_of_periapsis_rad=0.)
    for phase in (0., .3, math.pi, 6.):
        state, derivative = orbit.target(data, phase)
        r, v = state[:3], state[3:]
        radius = math.hypot(*r)
        energy = sum(value * value for value in v) / 2 - data.gm_m3_s2 / radius
        h = cross(r, v)
        assert energy == pytest.approx(-data.gm_m3_s2 / (2 * data.semi_major_axis_m), rel=1e-13)
        assert h[2] > 0
        assert sum(value * value for value in h) == pytest.approx(
            data.gm_m3_s2 * data.semi_major_axis_m * (1 - data.eccentricity ** 2), rel=1e-13)
        assert all(math.isfinite(value) for value in derivative)
    right = orbit.residual(data, orbit.target(data, .3)[0], .3)
    mixed = orbit.target(data, .3)[0][:3] + orbit.target(data, .4)[0][3:]
    wrong = orbit.residual(data, mixed, .3)
    assert orbit.exact_cost(right["scaled_residual"]) == 0
    assert math.hypot(*wrong["residual_si"][3:]) > .01


def test_goal_record_strict_labels_frozen_and_roundtrip() -> None:
    data = goal()
    assert orbit.from_record(data.to_record()) == data
    with pytest.raises(FrozenInstanceError):
        data.eccentricity = .5
    for key, value in (("origin", "Mars"), ("position_unit", "km"), ("time_scale", "UTC")):
        changed = data.to_record()
        changed[key] = value
        with pytest.raises(ValueError):
            orbit.from_record(changed)
    changed = data.to_record()
    changed["unexpected"] = 1
    with pytest.raises(ValueError):
        orbit.from_record(changed)


@pytest.mark.parametrize("field,value", [
    ("semi_major_axis_m", -1.), ("semi_major_axis_m", True), ("gm_m3_s2", 0.),
    ("eccentricity", -1.), ("eccentricity", 1.), ("inclination_rad", -1.),
    ("inclination_rad", 4.), ("raan_rad", math.tau), ("argument_of_periapsis_rad", -1.),
    ("epoch_tdb_s", float("nan")), ("body_state_si", (0.,) * 5),
    ("body_state_si", (0., 0., 0., 0., 0., True)),
])
def test_invalid_scientific_operands_fail_at_construction(field: str, value: Any) -> None:
    with pytest.raises(ValueError):
        goal(**{field: value})


def test_phase_binary_sum_modulo_signed_zero_and_seam() -> None:
    for origin, offset in ((0., -0.), (-0., -0.), (0., math.tau), (0., -math.tau),
                           (0., -math.ulp(0.))):
        assert orbit.canonical_phase(origin, offset).hex() == (0.).hex()
    assert orbit.canonical_phase(math.tau - .01, .02) == (math.tau - .01 + .02) % math.tau
    for phase in (-1., math.tau, -0., True, float("nan")):
        with pytest.raises(ValueError):
            orbit.target(goal(), phase)
    with pytest.raises(ValueError):
        orbit.canonical_phase(math.tau, 0.)


def test_residual_rounding_and_exact_cost_use_delivered_scaled_words() -> None:
    data = goal()
    endpoint = orbit.target(data, .7)[0]
    endpoint[0] += 1e-7
    observed = orbit.residual(data, endpoint, .7)
    expected = [float(a - b) for a, b in zip(endpoint, observed["target_state_si"])]
    assert [value.hex() for value in observed["residual_si"]] == [value.hex() for value in expected]
    scaled = [value / scale for value, scale in zip(expected, orbit.SCALES)]
    assert observed["scaled_residual"] == scaled
    assert orbit.exact_cost(scaled) == sum((Fraction(value) ** 2 for value in scaled), Fraction()) / 2
    assert orbit.exact_cost(scaled) != sum((Fraction(value) ** 2 / Fraction(scale) ** 2
                                         for value, scale in zip(expected, orbit.SCALES)), Fraction()) / 2


@pytest.mark.parametrize("phase", [.7, math.tau - .00001])
def test_complete_initializer_finds_between_grid_and_across_seam(phase: float) -> None:
    data = goal()
    endpoint = orbit.target(data, phase)[0]
    records: list[int] = []
    trace = orbit.initialize(data, endpoint, persist=lambda value: records.append(value["attempts"]))
    assert trace["status"] == "completed" and trace["first_error"] is None
    assert trace["attempts"] == len(trace["visits"]) <= 8192
    assert sum(row["stage"] == "grid" for row in trace["visits"]) == 4096
    assert len(trace["brackets"]) == len(trace["refinements"]) <= 32
    selected = trace["visits"][trace["selected_visit"]]
    assert selected["phase_hex"] == trace["selected_phase_hex"]
    assert abs(math.remainder(selected["phase_rad"] - phase, math.tau)) < 1e-6
    assert Fraction(selected["cost_fraction"]) <= min(Fraction(row["cost_fraction"]) for row in trace["visits"][:4096])
    assert records[-1] == trace["attempts"]


def fake_observation(cost_value: float) -> dict[str, Any]:
    return {"target_state_si": [0.] * 6, "derivative_si_per_rad": [0.] * 6,
            "residual_si": [cost_value] + [0.] * 5,
            "scaled_residual": [cost_value] + [0.] * 5}


def test_flat_initializer_preserves_entire_grid_and_selects_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(orbit, "residual", lambda *args: fake_observation(1.))
    trace = orbit.initialize(goal(), [0.] * 6)
    assert trace["attempts"] == 4096 and not trace["refinements"] and not trace["brackets"]
    assert trace["selected_visit"] == 0 and trace["selected_phase_hex"] == (0.).hex()


def test_cyclic_equal_plateau_uses_smallest_index_and_external_neighbors() -> None:
    visits = [{"cost_fraction": "1" if index in (4095, 0) else "2",
               "phase_rad": math.tau * index / 4096} for index in range(4096)]
    result = orbit._brackets(visits)
    assert len(result) == 1 and result[0]["grid_index"] == 0
    assert result[0]["plateau_indices"] == [4095, 0]
    assert result[0]["lower_rad"] < 0 < result[0]["upper_rad"]


def test_excess_minima_refuse_before_scalar_work(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(orbit, "residual", lambda data, final, phase: fake_observation(math.sin(100 * phase)))
    trace: dict[str, Any] = {}
    with pytest.raises(ValueError, match="32 initializer bracket"):
        orbit.initialize(goal(), [0.] * 6, trace=trace)
    assert trace["status"] == "failed" and trace["attempts"] == 4096
    assert len(trace["brackets"]) > 32 and trace["refinements"] == []


def test_8192_attempt_guard_preserves_every_completed_visit(monkeypatch: pytest.MonkeyPatch) -> None:
    import scipy.optimize

    def excessive(fun: Any, **kwargs: Any) -> None:
        for _ in range(4097):
            fun(.7)

    monkeypatch.setattr(scipy.optimize, "minimize_scalar", excessive)
    trace: dict[str, Any] = {}
    with pytest.raises(ValueError, match="8192 initializer attempt"):
        orbit.initialize(goal(), orbit.target(goal(), .7)[0], trace=trace)
    assert trace["status"] == "failed" and trace["attempts"] == len(trace["visits"]) == 8192
    assert trace["selected_visit"] is None


def test_scalar_failure_is_retained_without_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    import scipy.optimize

    def failure(fun: Any, **kwargs: Any) -> SimpleNamespace:
        cost = fun(.7)
        return SimpleNamespace(x=.7, fun=cost, success=False, status=1, message="manufactured limit", nfev=1, nit=1)

    monkeypatch.setattr(scipy.optimize, "minimize_scalar", failure)
    trace: dict[str, Any] = {}
    with pytest.raises(ValueError, match="completed scalar refinement"):
        orbit.initialize(goal(), orbit.target(goal(), .7)[0], trace=trace)
    assert trace["attempts"] == 4097
    assert trace["refinements"][0]["message"] == "manufactured limit"
    assert trace["selected_visit"] is None


def test_clock_failure_and_bad_endpoint_preserve_first_failure() -> None:
    trace: dict[str, Any] = {}

    def tick() -> None:
        if trace["attempts"] >= 5:
            raise TimeoutError("manufactured shared preparation deadline")

    with pytest.raises(TimeoutError):
        orbit.initialize(goal(), [0.] * 6, tick=tick, trace=trace)
    assert trace["status"] == "failed" and trace["attempts"] == 5
    assert "manufactured shared preparation deadline" in trace["first_error"]
    other: dict[str, Any] = {}
    with pytest.raises(ValueError):
        orbit.initialize(goal(), [True] * 6, trace=other)
    assert other["status"] == "failed" and other["attempts"] == 0
    with pytest.raises(ValueError, match="fresh initializer trace"):
        orbit.initialize(goal(), [0.] * 6, trace=other)


def test_underflowed_prograde_speed_refuses_instead_of_fabricating_static_orbit() -> None:
    data = goal(gm_m3_s2=math.ulp(0.), semi_major_axis_m=1e300)
    with pytest.raises(ValueError, match="positive radius and speed"):
        orbit.target(data, 0.)


def test_initializer_finalization_failure_never_promotes_selected_point(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(orbit, "residual", lambda *args: fake_observation(1.))
    trace: dict[str, Any] = {}

    def persist(value: dict[str, Any]) -> None:
        if value["status"] == "completed":
            raise OSError("manufactured final durable write failure")

    with pytest.raises(OSError, match="final durable"):
        orbit.initialize(goal(), [0.] * 6, trace=trace, persist=persist)
    assert trace["status"] == "failed" and trace["attempts"] == 4096
    assert trace["selected_visit"] is trace["selected_phase_rad"] is trace["selected_phase_hex"] is None

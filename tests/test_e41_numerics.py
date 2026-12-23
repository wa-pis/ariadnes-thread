"""Independent analytic and represented-boundary qualification for E41 numerics."""

from copy import deepcopy
import math

import pytest
from scipy.optimize import OptimizeResult

from space_nav.research_e41 import numerics as n


def row(values: tuple[float, ...], *, mass_kg: float = 0.0) -> dict:
    """Manufacture SI signed operands without using the production affine model."""
    signed = tuple(v * n.PROFILE_GATES[i // 3] for i, v in enumerate(values)) + (mass_kg,)
    left = (*signed[:6], 1000.0 + mass_kg)
    right = (0.0,) * 6 + (1000.0,)
    return {"status": "complete", "eligible": True, "cutoff_reserve_kg": 100.0,
            "left_state_hex": [v.hex() for v in left],
            "right_state_hex": [v.hex() for v in right],
            "residual": {"signed_rL_minus_rR_vL_minus_vR_mass_kg_hex": [v.hex() for v in signed],
                         "position_m": math.hypot(*signed[:3]),
                         "speed_m_s": math.hypot(*signed[3:6]), "mass_kg": abs(mass_kg)}}


def make_domain(*, elevation: float = 0.0, fuel: bool = False,
                azimuth: float = 0.0) -> n.Domain:
    duration = 20.0 if fuel else 10.0
    controls = (azimuth, elevation, duration, math.pi - 0.001, 0.0, duration, math.pi)
    base = {"seed": {"initial_mass_kg_hex": (100.0 if fuel else 1000.0).hex(),
                     "dry_mass_kg_hex": (50.0 if fuel else 500.0).hex()},
            "mass_rate": (1.0).hex()}
    epochs = (0.0, duration, 100.0, 200.0 - duration, 200.0)
    return n.domain(n.words(controls), base, n.words(epochs))


def model(*, coefficient: float = 10.0, noise: float = 1e-8) -> dict:
    matrix = [[coefficient if i == j else 0.0 for j in range(7)] for i in range(6)]
    return {"admitted": True, "fine": matrix, "coarse": deepcopy(matrix),
            "noise": [noise, noise]}


def manufactured(dom: n.Domain, *, nonlinear: bool = False) -> tuple[dict, list[dict], list[float]]:
    stencil = n.plan(dom)
    rows = []
    for probe in stencil["trials"]:
        z = probe.offset
        values = tuple(20.0 + 100.0 * z[i] + (50.0 * z[6] if i in (0, 3) else 0.0)
                       + (4000.0 * z[0] ** 3 if nonlinear and i == 0 else 0.0)
                       for i in range(6))
        rows.append(row(values))
    zero = {"position_m": 1e-10, "speed_m_s": 1e-14}
    return {"states": {"T2": rows[0]}, "left_profile_spread": zero,
            "right_profile_spread": zero}, rows, stencil["widths"]


def test_shared_stencil_shrinks_all_axes_and_preserves_continuous_chart() -> None:
    dom = make_domain(elevation=math.pi / 2.0 - n.D[1] * 0.2)
    stencil = n.plan(dom)
    assert stencil["admitted"] and stencil["widths"] == [0.125, 0.0625]
    assert len(stencil["trials"]) == 29
    assert all(m["feasible"] for m in stencil["margins"])
    azimuth = stencil["trials"][1 + 3 * 4].controls(n.words(dom.center))[3]
    assert azimuth > math.pi
    assert stencil["trials"][1].offset == (0.125, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    collapsed = n.plan(make_domain(azimuth=1e20))
    assert not collapsed["admitted"] and collapsed["trials"] == ()
    assert collapsed["reason"] == "represented-stencil-collapse"


def test_fresh_matrices_and_actual_width_noise_floor_match_analytic_oracle() -> None:
    dom = make_domain()
    anchor, rows, widths = manufactured(dom)
    response = n.diagnostics(anchor, rows, widths)
    assert response["admitted"] and response["effective_rank"] == 6
    assert response["fine"][0] == pytest.approx([100.0, 0, 0, 0, 0, 0, 50.0])
    assert response["singular_values"] == pytest.approx([math.sqrt(15000), 100, 100, 100, 100, 100])
    expected_floor = math.sqrt(14.0) * max(response["noise"]) / widths[1]
    assert response["empirical_svd_floor"] == pytest.approx(expected_floor, rel=1e-14)
    narrow = make_domain(elevation=math.pi / 2.0 - n.D[1] * 0.2)
    small_anchor, small_rows, small_widths = manufactured(narrow)
    smaller = n.diagnostics(small_anchor, small_rows, small_widths)
    assert smaller["empirical_svd_floor"] == pytest.approx(2.0 * expected_floor)
    bad_anchor, bad_rows, selected = manufactured(dom, nonlinear=True)
    assert not n.diagnostics(bad_anchor, bad_rows, selected)["admitted"]


def test_unconstrained_known_solution_and_independent_audit_without_optimizer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scipy import optimize

    dom = make_domain()
    response = model(coefficient=100.0)
    baseline = row((20.0, 30.0, -40.0, 4.0, -3.0, 2.0))
    proposed = n.solve(response, baseline, dom, 1.0)
    assert proposed["admitted"] and proposed["action"] == "dispatch"
    assert n.decode(proposed["original_offset_hex"], 7) == pytest.approx(
        (-0.2, -0.3, 0.4, -0.04, 0.03, -0.02, 0.0), abs=1e-7)
    assert max(proposed["fine_norms"]) < 1e-4

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("independent audit invoked an optimizer")

    monkeypatch.setattr(optimize, "minimize", forbidden)
    assert n.audit_prediction(response, baseline, proposed, dom) == proposed
    changed = deepcopy(proposed)
    changed["solver_returns"][0]["constraint_values_hex"][0] = (1.0).hex()
    with pytest.raises(ValueError, match="arithmetic receipt"):
        n.audit_prediction(response, baseline, changed, dom)
    changed = proposed | {"ray_factor_hex": (0.3).hex()}
    with pytest.raises(ValueError, match="dyadic"):
        n.audit_prediction(response, baseline, changed, dom)


def test_coupled_fuel_is_inside_qp_with_independent_active_set_solution() -> None:
    dom = make_domain(fuel=True)
    baseline = row((0.0, 0.0, -8.0, 0.0, 0.0, -8.0))
    proposed = n.solve(model(), baseline, dom, 1.0)
    original = n.decode(proposed["original_offset_hex"], 7)
    # Projection of (0.8,0.8) onto z2+z5<=1 is (0.5,0.5),
    # independently of the optimizer or production constraint arithmetic.
    assert original[2] == pytest.approx(0.5, abs=1e-7)
    assert original[5] == pytest.approx(0.5, abs=1e-7)
    assert original[2] + original[5] <= 1.0 + 1e-12
    assert proposed["admitted"] and proposed["domain_margins"]["analytic_reserve_kg"] > 0.0
    assert proposed["domain_margins"]["represented_reserve_kg"] > 0.0
    selected = n.decode(proposed["offset_hex"], 7)
    factor = float.fromhex(proposed["ray_factor_hex"])
    assert selected == tuple(factor * v for v in original)
    assert "coupled-total-propellant" in dom.linear()[2]


def test_elevation_constraint_and_strict_dyadic_ray_keep_original_point() -> None:
    dom = make_domain(elevation=math.pi / 2.0 - n.D[1] * 0.2)
    baseline = row((0.0, -8.0, 0.0, 0.0, 0.0, 0.0))
    proposed = n.solve(model(), baseline, dom, 1.0)
    assert proposed["admitted"]
    assert n.decode(proposed["original_offset_hex"], 7)[1] == pytest.approx(0.2, abs=1e-7)
    assert proposed["domain_margins"]["elevation_margins_rad"][0] >= 0.0
    seen: list[tuple[float, ...]] = []

    def shorter(z: tuple[float, ...]) -> bool:
        seen.append(z)
        return max(map(abs, z)) < 0.11

    shortened = n.solve(model(), baseline, dom, 1.0, shorter)
    assert shortened["admitted"] and len(seen) == 2
    assert shortened["original_offset_hex"] == proposed["original_offset_hex"]
    assert shortened["ray_factor_hex"] == (0.5).hex()


def solver_return(fun: object, jac: object, x: tuple[float, ...], status: int,
                  success: bool | None = None) -> OptimizeResult:
    return OptimizeResult(x=x, jac=jac(x), fun=fun(x), status=status,
                          success=status == 0 if success is None else success,
                          message="manufactured return", nit=1, nfev=2, njev=1)


def test_status9_batches_double_only_after_independent_32ulp_progress(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scipy import optimize

    calls: list[tuple[int, tuple[float, ...]]] = []

    def fake(fun: object, x: object, **kwargs: object) -> OptimizeResult:
        calls.append((kwargs["options"]["maxiter"], tuple(x)))
        value = (0.2, 0.0, 0.0, 0.2, 0.0, 0.0, 0.0) if len(calls) == 1 else (
            0.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0)
        return solver_return(fun, kwargs["jac"], value, 9 if len(calls) == 1 else 0)

    monkeypatch.setattr(optimize, "minimize", fake)
    response, baseline, dom = model(), row((-5.0, 0.0, 0.0, -5.0, 0.0, 0.0)), make_domain()
    proposed = n.solve(response, baseline, dom, 1.0, initial_batch=1)
    assert proposed["admitted"] and len(proposed["solver_returns"]) == 2
    assert [c[0] for c in calls] == [1, 2]
    assert calls[1][1] == (0.2, 0.0, 0.0, 0.2, 0.0, 0.0, 0.0)
    assert proposed["solver_returns"][0]["continue"] is True
    assert n.audit_prediction(response, baseline, proposed, dom) == proposed


@pytest.mark.parametrize("status,success,reason", [(9, False, "solver-representable-stall"),
                                                 (4, False, "solver-failure"),
                                                 (0, False, "solver-failure")])
def test_failed_or_stalled_raw_returns_are_never_projected_to_success(
    monkeypatch: pytest.MonkeyPatch, status: int, success: bool, reason: str,
) -> None:
    from scipy import optimize

    count = 0

    def fake(fun: object, x: object, **kwargs: object) -> OptimizeResult:
        nonlocal count
        count += 1
        tiny = (1e-18, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
        return solver_return(fun, kwargs["jac"], tiny, status, success)

    monkeypatch.setattr(optimize, "minimize", fake)
    proposed = n.solve(model(), row((-5.0, 0.0, 0.0, -5.0, 0.0, 0.0)), make_domain(), 1.0)
    assert count == 1 and not proposed["admitted"] and proposed["action"] == "stop"
    assert proposed["reason"] == reason
    assert proposed["solver_returns"][0]["x_hex"][0] == (1e-18).hex()


def test_nonfinite_raw_return_is_preserved_and_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    from scipy import optimize

    def fake(*args: object, **kwargs: object) -> OptimizeResult:
        return OptimizeResult(x=(math.nan,) + (0.0,) * 6, jac=(math.inf,) * 7,
                              fun=math.nan, status=4, success=False, message="not finite",
                              nit=1, nfev=1, njev=1)

    monkeypatch.setattr(optimize, "minimize", fake)
    response, baseline, dom = model(), row((-5.0,) * 6), make_domain()
    proposed = n.solve(response, baseline, dom, 1.0)
    assert proposed["reason"] == "solver-nonfinite" and proposed["action"] == "stop"
    assert proposed["solver_returns"][0]["x_hex"][0] == "nan"
    assert n.audit_prediction(response, baseline, proposed, dom) == proposed


def test_supplied_objective_and_all_linear_constraints_have_analytic_derivatives(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scipy import optimize

    def fake(fun: object, x: object, **kwargs: object) -> OptimizeResult:
        z = (0.1, -0.1, 0.2, -0.2, 0.1, 0.1, 0.0)
        jac = kwargs["jac"](z)
        constraint = kwargs["constraints"]
        derivative = constraint["jac"](z)
        for axis in range(7):
            h = 1e-5
            plus, minus = list(z), list(z)
            plus[axis] += h
            minus[axis] -= h
            assert (fun(plus) - fun(minus)) / (2.0 * h) == pytest.approx(jac[axis], abs=1e-10)
            observed = (constraint["fun"](plus) - constraint["fun"](minus)) / (2.0 * h)
            assert observed == pytest.approx(derivative[:, axis], abs=1e-10)
        return solver_return(fun, kwargs["jac"], tuple(x), 9)

    monkeypatch.setattr(optimize, "minimize", fake)
    proposed = n.solve(model(), row((-5.0,) * 6), make_domain(fuel=True), 1.0)
    assert not proposed["admitted"]


def test_closure_precedes_noise_and_closed_blocks_may_move_inside_same_gate() -> None:
    response = model(noise=0.141)
    initial = row((1.3, 0.0, 0.0, 0.9, 0.0, 0.0))
    proposed = {"admitted": True, "fine_reductions": [0.5, -0.09]}
    actual = row((0.8, 0.0, 0.0, 0.99, 0.0, 0.0))
    accepted = n.step_result(initial, actual, response, proposed)
    assert accepted["confirmed"] and accepted["seam_closed"]
    reopened = n.step_result(initial, row((0.8, 0.0, 0.0, 1.001, 0.0, 0.0)), response, proposed)
    assert not reopened["confirmed"]
    mass = n.step_result(initial, row((0.8, 0.0, 0.0, 0.99, 0.0, 0.0), mass_kg=2e-6),
                         response, proposed)
    assert not mass["confirmed"] and not mass["mass_gate_pass"]
    assert not n.step_result(initial, actual | {"eligible": False}, response, proposed)["confirmed"]
    assert not n.step_result(initial, actual | {"cutoff_reserve_kg": 0.0}, response, proposed)["confirmed"]


def test_actual_open_blocks_require_both_noise_progress_and_prediction_fraction() -> None:
    baseline = row((10.0, 0.0, 0.0, 10.0, 0.0, 0.0))
    proposed = {"admitted": True, "fine_reductions": [4.0, 4.0]}
    response = model(noise=0.01)
    assert n.step_result(baseline, row((8.0, 0.0, 0.0, 8.0, 0.0, 0.0)), response, proposed)["confirmed"]
    assert not n.step_result(baseline, row((8.0, 0.0, 0.0, 9.5, 0.0, 0.0)), response, proposed)["confirmed"]
    stopped = n.step_result(baseline, {"status": "tnw-refused"}, response, proposed)
    assert stopped["action"] == "stop" and not stopped["confirmed"]


def test_prediction_checks_closed_blocks_and_closure_below_five_noise() -> None:
    dom = make_domain()
    baseline = row((1.3, 0.0, 0.0, 0.9, 0.0, 0.0))
    response = model(noise=0.141)
    proposed = n.solve(response, baseline, dom, 1.0)
    assert proposed["admitted"] and max(proposed["fine_norms"]) <= 1.0
    response["coarse"][3][0] = -1000.0
    refused = n.audit_prediction(response, baseline, proposed, dom)
    assert not refused["admitted"] and refused["block_predictions_pass"] == [True, False]


def test_radius_growth_contraction_retention_and_representability_stop() -> None:
    dom = make_domain()
    proposed = {"offset_hex": n.words((0.95,) + (0.0,) * 6), "fine_reductions": [4.0, 4.0]}
    accepted = {"confirmed": True, "initial_norms": [10.0, 10.0],
                "scaled_actual_reductions": [3.0, 3.1]}
    assert n.update_radius(1.0, proposed, accepted, dom)["radius"] == 2.0
    weak = accepted | {"scaled_actual_reductions": [2.99, 3.1]}
    assert n.update_radius(1.0, proposed, weak, dom)["radius"] == 1.0
    assert n.update_radius(1.0, proposed, {"confirmed": False}, dom)["radius"] == 0.5
    collapsed = n.update_radius(1.0, proposed, {"confirmed": False}, make_domain(azimuth=1e20))
    assert collapsed["action"] == "stop" and collapsed["radius"] == 1.0
    one_open = accepted | {"initial_norms": [0.9, 10.0], "scaled_actual_reductions": [-0.05, 3.1]}
    assert n.update_radius(1.0, proposed, one_open, dom)["radius"] == 2.0


@pytest.mark.parametrize("bad", [True, False, math.nan, math.inf, 0.0, -1.0, "1"])
def test_radius_values_fail_closed(bad: object) -> None:
    with pytest.raises(ValueError):
        n.solve(model(), row((-5.0,) * 6), make_domain(), bad)


def test_boolean_nonfinite_boundary_and_epoch_values_fail_closed() -> None:
    with pytest.raises(ValueError):
        n.Probe("boolean", (True,) + (0.0,) * 6)
    with pytest.raises(ValueError):
        n.Probe("nonfinite", (math.inf,) + (0.0,) * 6)
    dom = make_domain()
    with pytest.raises(ValueError, match="epochs differ"):
        n.Domain(dom.center, (0.0, 11.0, 100.0, 190.0, 200.0), 1000.0, 500.0, 1.0)
    with pytest.raises(ValueError):
        n.Domain(dom.center, dom.epochs_tdb_s, True, 500.0, 1.0)
    with pytest.raises(ValueError):
        n.diagnostics({}, [], (True, 0.125))
    with pytest.raises(ValueError):
        n.solve(model() | {"noise": [math.nan, 0.0]}, row((-5.0,) * 6), dom, 1.0)
    with pytest.raises(ValueError):
        n.solve(model(), row((-5.0,) * 6), dom, 1.0, lambda _: 1)
    changed = tuple(-dom.center[2] / n.D[2] if i == 2 else 0.0 for i in range(7))
    assert not dom.feasible(changed)
    assert not make_domain(fuel=True).feasible((0.0, 0.0, 0.5, 0.0, 0.0, 0.5, 0.0))


def test_exact_32ulp_continuation_threshold_and_violation_first_rule() -> None:
    zero = (0.0,) * 7
    moved = (0.1,) + (0.0,) * 6
    unit_ulp = 2.0 ** -52
    assert not n._progress(zero, moved, 0.0, 0.0, 1.0, 1.0 - 32.0 * unit_ulp)
    assert n._progress(zero, moved, 0.0, 0.0, 1.0, 1.0 - 33.0 * unit_ulp)
    assert n._progress(zero, moved, 2.0, 2.0 - 33.0 * 2.0 * unit_ulp, 1.0, 2.0)
    assert not n._progress(zero, moved, 0.0, unit_ulp, 1.0, 0.5)
    assert not n._progress(zero, zero, 1.0, 0.0, 1.0, 0.0)


def test_rejected_exact_ray_cannot_dispatch_when_it_rounds_back_to_center() -> None:
    proposed = n.solve(model(), row((0.5, 0.0, 0.0, 0.5, 0.0, 0.0)),
                       make_domain(), 1.0, lambda _: False)
    assert not proposed["admitted"] and proposed["action"] == "stop"
    assert proposed["reason"] == "represented-command-stall"
    assert proposed["solver_returns"][0]["domain_margins"]["controls_and_phase_hex"]


@pytest.mark.parametrize("a_hex,b_hex,physical_hex,expected", [
    ("0x1.7fffffffffff7p+2", "0x1.0000000000004p+3", "0x1.4000000000001p+3", False),
    ("0x1.8000000000008p+2", "0x1.ffffffffffffbp+2", "0x1.4000000000000p+3", True),
])
def test_original_physical_gate_controls_binary64_boundary_closure(
    a_hex: str, b_hex: str, physical_hex: str, expected: bool,
) -> None:
    from decimal import Decimal, localcontext

    a, b = float.fromhex(a_hex), float.fromhex(b_hex)
    with localcontext() as context:
        context.prec = 100
        physical = float((Decimal(a) ** 2 + Decimal(b) ** 2).sqrt())
    assert physical.hex() == physical_hex
    assert (math.hypot(a / 10.0, b / 10.0) <= 1.0) is not expected
    actual = row((0.0,) * 6)
    signed = (a, b, 0.0, 0.0, 0.0, 0.0, 0.0)
    actual["residual"]["signed_rL_minus_rR_vL_minus_vR_mass_kg_hex"] = n.words(signed)
    actual["residual"]["position_m"] = physical
    actual["left_state_hex"] = n.words((*signed[:6], 1000.0))
    initial = row((1.3, 0.0, 0.0, 0.0, 0.0, 0.0))
    proposed = {"admitted": True, "fine_reductions": [0.5, 0.0]}
    result = n.step_result(initial, actual, model(noise=0.141), proposed)
    assert result["confirmed"] is expected
    assert result["actual_block_closed"] == [expected, True]
    assert result["seam_closed"] is expected


def test_completed_solver_batch_is_recorded_before_later_interruption(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scipy import optimize

    retained: list[dict] = []
    calls = 0

    def interrupted(fun: object, x: object, **kwargs: object) -> OptimizeResult:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise KeyboardInterrupt("manufactured interruption during doubled batch")
        return solver_return(fun, kwargs["jac"], (0.2, 0.0, 0.0, 0.2, 0.0, 0.0, 0.0), 9)

    monkeypatch.setattr(optimize, "minimize", interrupted)
    with pytest.raises(KeyboardInterrupt, match="doubled batch"):
        n.solve(model(), row((-5.0, 0.0, 0.0, -5.0, 0.0, 0.0)), make_domain(), 1.0,
                initial_batch=1, record_return=retained.append)
    assert calls == 2 and len(retained) == 1
    assert retained[0]["status"] == 9 and retained[0]["continue"] is True
    assert retained[0]["x_hex"][0] == (0.2).hex()
    assert retained[0]["maxiter"] == 1


def test_solver_return_recorder_cannot_mutate_the_retained_proposal() -> None:
    seen: list[dict] = []

    def mutate(value: dict) -> None:
        seen.append(deepcopy(value))
        value["status"] = 4
        value["x_hex"][0] = (123.0).hex()

    proposed = n.solve(model(), row((-5.0, 0.0, 0.0, -5.0, 0.0, 0.0)), make_domain(), 1.0,
                       record_return=mutate)
    assert proposed["admitted"] and seen == proposed["solver_returns"]

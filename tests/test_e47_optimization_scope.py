"""Analytic and adversarial witnesses for measured coordinate-only proposals."""
from copy import deepcopy
import builtins
import math
from typing import Any

import pytest

from space_nav.research_e41 import numerics as n
from space_nav.research_e47 import optimization as o

Record = dict[str, Any]


def baseline(values: tuple[float, ...] = (20.0, 0, 0, 20.0, 0, 0)) -> Record:
    signed = tuple(value * n.PROFILE_GATES[i // 3] for i, value in enumerate(values)) + (0.0,)
    return {"status": "complete", "eligible": True, "cutoff_reserve_kg": 100.0,
        "residual": {"signed_rL_minus_rR_vL_minus_vR_mass_kg_hex": n.words(signed),
            "position_m": math.hypot(*signed[:3]), "speed_m_s": math.hypot(*signed[3:6]), "mass_kg": 0.0}}


def domain() -> n.Domain:
    return n.Domain((0.0, 0.0, 20.0, 0.0, 0.0, 20.0, 0.0),
        (0.0, 20.0, 100.0, 980.0, 1000.0), 2000.0, 500.0, 1.0)


def scoped(row: Record, *, axes: list[int] | None = None) -> Record:
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][3] = matrix[3][3] = -10.0
    matrix[1][4] = matrix[4][6] = 10.0
    return {"fine": matrix, "coarse": deepcopy(matrix), "noise": [0.0, 0.0], "admitted": True,
        "baseline_scaled": list(n.scaled(row)), "physical_rank": None, "widths": [2.0, 1.0],
        "scope": {"kind": "coordinate", "axes": [3, 4, 6] if axes is None else axes,
            "unmeasured_columns": "undefined", "radius_cap_normalized": 1.0}}


def test_coordinate_box_optimum_has_closed_form_and_exactly_fixed_complement() -> None:
    row = baseline()
    value = scoped(row)
    proposal = o.solve_legacy(value, row, domain(), 1.0)
    assert proposal["admitted"], proposal
    offset = n.decode(proposal["offset_hex"], 7)
    # Min .5*((20-10*z3)/20)^2 twice, with z3<=1. Columns4/6
    # add independent nonnegative squares; undefined axes are exactly fixed.
    assert offset == pytest.approx((0, 0, 0, 1, 0, 0, 0), abs=2e-12)
    assert all(offset[j] == 0.0 for j in (0, 1, 2, 5))
    assert proposal["fine_norms"] == pytest.approx([10.0, 10.0], abs=2e-12)
    certificate = proposal["certificate"]
    assert certificate["passed"] and certificate["gap"] < 1e-10
    assert certificate["method"] == "exact-rational-convex-scoped-box-lower-bound-v1"
    assert certificate["response_scope"] == value["scope"]
    assert certificate["box_halfwidths_hex"] == n.words((0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 1.0))
    assert certificate["full_seven_control_optimality_claim"] is False
    assert proposal["conditioning"]["physical_rank"] is None
    assert o._problem(value, row, domain(), 1.0)["rows"] == n._constraints(domain(), 1.0)[0]


def test_dual_box_bound_ignores_only_mathematically_fixed_coordinates() -> None:
    scope = {"kind": "coordinate", "axes": [3], "unmeasured_columns": "undefined",
             "radius_cap_normalized": 1.0}
    # Independent exact example: f=.5*(z3-2)^2, g=z0+z3-1<=0,
    # z0=0, |z3|<=1. At z3=1, lambda=1 proves f*=.5. The full
    # Lagrangian gradient is e0, but projected stationarity is zero.
    problem = {"scope": scope, "axes": (3,), "radius": 1.0,
        "box_halfwidths": (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0),
        "objective_matrix": ((0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0),),
        "objective_base": (-2.0,), "rows": ((1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0),),
        "limits": (1.0,), "constraints": []}
    point = (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0)
    certificate = o._exact_certificate(problem, point, (1.0,))
    assert certificate["objective"] == certificate["lower_bound"] == 0.5
    assert certificate["passed"] and certificate["gap_fraction"] == ["0", "1"]
    assert certificate["stationarity_inf"] == 0.0
    assert certificate["full_gradient_stationarity_inf"] == 1.0
    problem["box_halfwidths"] = (1.0,) * 7
    assert o._exact_certificate(problem, point, (1.0,))["gap"] == 1.0
    problem["box_halfwidths"] = (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0)
    escaped = (1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    assert not o._exact_certificate(problem, escaped, (0.0,))["feasible"]


@pytest.mark.parametrize("closed_block", [0, 1])
def test_closed_block_both_resolutions_remain_explicit_in_scoped_solve(closed_block: int) -> None:
    values = [0.0] * 6
    values[3 * (1 - closed_block)], values[3 * closed_block] = 10.0, 0.1
    row = baseline(tuple(values))
    value = scoped(row)
    value["fine"] = [[0.0] * 7 for _ in range(6)]
    value["fine"][3 * (1 - closed_block)][3] = -1.0
    value["fine"][3 * closed_block][3] = 0.1
    value["coarse"] = deepcopy(value["fine"])
    value["coarse"][3 * closed_block][3] = 2.0
    value["noise"] = [0.001, 0.001]
    proposal = o.solve_legacy(value, row, domain(), 2.0)
    assert proposal["admitted"], proposal
    # Coarse cap .995 controls z3: .1+2*z3<=.995.
    assert n.decode(proposal["offset_hex"], 7)[3] == pytest.approx((0.995 - 0.1) / 2, abs=1e-6)
    assert proposal["coarse_norms"][closed_block] <= 0.995
    assert proposal["fine_norms"][1 - closed_block] < 10.0
    assert all(n.decode(proposal["offset_hex"], 7)[j] == 0.0 for j in (0, 1, 2, 5))


@pytest.mark.parametrize("axes", [[], [3, 3], [4, 3], [True], [7], list(range(7))])
def test_malformed_scope_is_refused_before_numerical_work(axes: list[Any]) -> None:
    row = baseline()
    value = scoped(row)
    value["scope"]["axes"] = axes
    with pytest.raises(ValueError, match="validated response axes"):
        o._problem(value, row, domain(), 1.0)


def test_unmeasured_complement_and_baseline_cannot_masquerade_as_observed() -> None:
    row = baseline()
    value = scoped(row)
    value["fine"][0][0] = 1.0
    with pytest.raises(ValueError, match="computational extension"):
        o._problem(value, row, domain(), 1.0)
    value = scoped(row)
    value["baseline_scaled"][0] += 1.0
    with pytest.raises(ValueError, match="scoped response baseline"):
        o._problem(value, row, domain(), 1.0)
    value = scoped(row)
    value["physical_rank"] = 3
    with pytest.raises(ValueError, match="claims physical rank"):
        o._problem(value, row, domain(), 1.0)


def test_cold_scope_audit_rejects_complement_transform_and_scope_tampering(monkeypatch: pytest.MonkeyPatch) -> None:
    row = baseline()
    value = scoped(row)
    proposal = o.solve_legacy(value, row, domain(), 1.0)
    original = builtins.__import__

    def guarded(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.split(".")[0] in ("numpy", "scipy", "tudatpy", "spiceypy"):
            raise AssertionError("cold imported " + name)
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    assert o.audit_prediction(value, row, proposal, domain()) == proposal
    tampered = deepcopy(proposal)
    tampered["offset_hex"][0] = (1e-100).hex()
    with pytest.raises(ValueError, match="offset leaves"):
        o.audit_prediction(value, row, tampered, domain())
    tampered = deepcopy(proposal)
    tampered["coordinate_transform_hex"][0][3] = (1.0).hex()
    with pytest.raises(ValueError, match="transform leaves"):
        o.audit_prediction(value, row, tampered, domain())
    tampered = deepcopy(proposal)
    tampered["constraint_operands"]["box_halfwidths_hex"][0] = (1.0).hex()
    with pytest.raises(ValueError, match="constraint operands"):
        o.audit_prediction(value, row, tampered, domain())
    tampered = deepcopy(proposal)
    tampered.pop("response_scope")
    with pytest.raises(ValueError, match="proposal response scope"):
        o.audit_prediction(value, row, tampered, domain())


def test_only_measured_uncertainty_columns_may_be_used() -> None:
    row = baseline()
    value = scoped(row)
    columns = [[0.0, 0.0] if j in (3, 4, 6) else [None, None] for j in range(7)]
    value["reference"] = {"column_uncertainty": {side: deepcopy(columns) for side in ("left", "right")}}
    proposal = o.solve_legacy(value, row, domain(), 1.0)
    assert proposal["admitted"]
    value["reference"]["column_uncertainty"]["right"][0] = [0.0, 0.0]
    with pytest.raises(ValueError, match="undefined uncertainty complement"):
        o.audit_prediction(value, row, proposal, domain())


def test_projection_does_not_authorize_motion_in_the_undefined_complement() -> None:
    projected = o._represented_box((3.0,) * 7, 1.0, axes=(3, 4, 6))
    assert projected == (0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 1.0)


@pytest.mark.parametrize("global_radius,effective", [(1.5, 0.125), (0.0625, 0.0625)])
def test_measured_fine_width_caps_local_box_without_rewriting_global_radius(
    global_radius: float, effective: float,
) -> None:
    row = baseline()
    value = scoped(row)
    value["widths"] = [0.25, 0.125]
    value["scope"]["radius_cap_normalized"] = 0.125
    proposal = o.solve_legacy(value, row, domain(), global_radius)
    assert proposal["admitted"], proposal
    assert proposal["radius"] == global_radius
    assert n.decode(proposal["offset_hex"], 7) == pytest.approx(
        (0, 0, 0, effective, 0, 0, 0), abs=2e-12)
    assert proposal["fine_norms"] == pytest.approx([20.0 - 10.0 * effective] * 2, abs=2e-12)
    box = (0.0, 0.0, 0.0, effective, effective, 0.0, effective)
    assert proposal["certificate"]["box_halfwidths_hex"] == n.words(box)
    assert proposal["constraint_operands"]["box_halfwidths_hex"] == n.words(box)
    transform = tuple(n.decode(row, 7) for row in proposal["coordinate_transform_hex"])
    assert all(transform[j][j] == effective for j in (3, 4, 6))
    problem = o._problem(value, row, domain(), global_radius)
    assert problem["rows"] == n._constraints(domain(), effective)[0]
    assert problem["limits"] == n._constraints(domain(), effective)[1]
    assert problem["active_radius"] == effective
    tampered = deepcopy(proposal)
    tampered["response_scope"]["radius_cap_normalized"] = global_radius
    with pytest.raises(ValueError, match="proposal response scope"):
        o.audit_prediction(value, row, tampered, domain())


@pytest.mark.parametrize("cap", [0.0, -0.125, 0.25, True, math.inf, math.nan])
def test_scope_cap_must_equal_positive_measured_fine_width(cap: Any) -> None:
    row = baseline()
    value = scoped(row)
    value["widths"] = [0.25, 0.125]
    value["scope"]["radius_cap_normalized"] = cap
    with pytest.raises(ValueError, match="scope radius cap"):
        o._problem(value, row, domain(), 1.5)


def test_scope_representability_uses_only_active_axes_and_their_local_cap() -> None:
    row = baseline()
    value = scoped(row)
    dom = domain()
    center = list(dom.center)
    center[0] = 1e100  # An undefined angle must not enter a stencil test.
    shifted = n.Domain(tuple(center), dom.epochs_tdb_s, dom.initial_mass_kg, dom.dry_mass_kg, dom.mass_rate_kg_s)
    problem = o._problem(value, row, shifted, 1.5)
    assert not n._distinct(shifted, 1.5)
    assert o._represented_scope(problem, shifted)
    value["widths"] = [2e-300, 1e-300]
    value["scope"]["radius_cap_normalized"] = 1e-300
    center[3] = 1.0
    shifted = n.Domain(tuple(center), dom.epochs_tdb_s, dom.initial_mass_kg, dom.dry_mass_kg, dom.mass_rate_kg_s)
    assert not o._represented_scope(o._problem(value, row, shifted, 1.5), shifted)

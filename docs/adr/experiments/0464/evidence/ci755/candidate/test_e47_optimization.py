"""Independent analytic and adversarial oracles for E47 affine proposals."""
from copy import deepcopy
import builtins
from decimal import Decimal, localcontext
from fractions import Fraction
import math
from typing import Any

import pytest

from space_nav.research_e41 import numerics as n
from space_nav.research_e47 import optimization as o


def row(values: tuple[float, ...]) -> dict[str, Any]:
    signed = tuple(v * n.PROFILE_GATES[i // 3] for i, v in enumerate(values)) + (0.0,)
    return {"status": "complete", "eligible": True, "cutoff_reserve_kg": 100.0,
            "residual": {"signed_rL_minus_rR_vL_minus_vR_mass_kg_hex": n.words(signed),
                         "position_m": math.hypot(*signed[:3]),
                         "speed_m_s": math.hypot(*signed[3:6]), "mass_kg": 0.0}}


def domain() -> n.Domain:
    return n.Domain((0.0, 0.0, 20.0, 0.0, 0.0, 20.0, 0.0),
                    (0.0, 20.0, 100.0, 980.0, 1000.0), 2000.0, 500.0, 1.0)


def model(matrix: list[list[float]], *, noise: tuple[float, float] = (0.0, 0.0)) -> dict[str, Any]:
    return {"fine": matrix, "coarse": deepcopy(matrix), "noise": list(noise), "admitted": True}


def diagonal(value: float = 10.0) -> list[list[float]]:
    return [[value if i == j else 0.0 for j in range(7)] for i in range(6)]


def test_box_quadratic_optimum_has_independent_exact_oracle() -> None:
    baseline = row((20.0, 0.0, 0.0, 20.0, 0.0, 0.0))
    proposal = o.solve(model(diagonal()), baseline, domain(), 1.0)
    assert proposal["admitted"], proposal
    # Six independent diagonal columns: the unique relevant optimum clips
    # each unconstrained root -r_i/10 to the trust box [-1,1].
    assert n.decode(proposal["offset_hex"], 7)[:6] == pytest.approx((-1.0, 0, 0, -1.0, 0, 0), abs=2e-12)
    assert proposal["certificate"]["gap"] < 1e-10
    assert proposal["fine_norms"] == pytest.approx([10.0, 10.0], abs=2e-12)


@pytest.mark.parametrize("closed_block", [0, 1])
def test_closed_block_is_an_explicit_symmetric_constraint(closed_block: int) -> None:
    # A single shared control makes the balanced objective prefer reducing an
    # already closed block; E47 must allow that block to rise inside its cap.
    matrix = [[0.0] * 7 for _ in range(6)]
    open_block = 1 - closed_block
    matrix[3 * open_block][0] = -1.0
    matrix[3 * closed_block][0] = 0.5
    values = [0.0] * 6
    values[3 * open_block], values[3 * closed_block] = 10.0, 0.1
    baseline = row(tuple(values))
    proposal = o.solve(model(matrix, noise=(0.01, 0.01)), baseline, domain(), 2.0)
    assert proposal["admitted"], proposal
    # Independent scalar interval oracle: .1+.5*z <= .95 => z<=1.7.
    assert n.decode(proposal["offset_hex"], 7)[0] == pytest.approx(1.7, abs=1e-6)
    assert proposal["fine_norms"][closed_block] <= 0.95
    assert proposal["fine_norms"][open_block] < 8.31
    assert proposal["constraint_operands"]["regime"] == ("velocity-open" if closed_block == 0 else "position-open")


def test_coarse_model_cannot_reopen_closed_speed() -> None:
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][0], matrix[3][0] = -1.0, 0.1
    value = model(matrix, noise=(0.0, 0.001))
    value["coarse"][3][0] = 2.0
    proposal = o.solve(value, row((10.0, 0, 0, 0.1, 0, 0)), domain(), 2.0)
    assert proposal["admitted"], proposal
    # Coarse speed, rather than fine speed, is the active independent cap.
    assert n.decode(proposal["offset_hex"], 7)[0] == pytest.approx((0.995 - 0.1) / 2, abs=1e-6)
    assert proposal["coarse_norms"][1] <= 0.995


def test_joint_open_objective_cannot_purchase_speed_worsening() -> None:
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][0], matrix[3][0] = -10.0, 1.0
    matrix[0][1], matrix[3][1] = 0.1, -0.1
    baseline = row((20.0, 0, 0, 20.0, 0, 0))
    proposal = o.solve(model(matrix), baseline, domain(), 1.0)
    # The legacy relative optimum spends speed; new explicit joint caps force
    # a different face, while the independent exact certificate bounds loss.
    assert proposal["admitted"], proposal
    assert all(value > 0.0 for value in proposal["fine_reductions"])
    assert proposal["certificate"]["passed"]


def test_noise_that_consumes_closed_cap_refuses_without_optimizer(monkeypatch: pytest.MonkeyPatch) -> None:
    import scipy.optimize

    monkeypatch.setattr(scipy.optimize, "minimize", lambda *args, **kwargs: pytest.fail("optimizer called"))
    proposal = o.solve(model(diagonal(), noise=(0.0, 0.2)), row((20.0, 0, 0, 0.1, 0, 0)), domain(), 2.0)
    assert not proposal["admitted"]
    assert proposal["classification"] == "unreliable-linear-model"
    assert proposal["solver_returns"] == []


def test_cold_replay_uses_no_scientific_imports_and_rejects_tampering(monkeypatch: pytest.MonkeyPatch) -> None:
    value, baseline, dom = model(diagonal()), row((20.0, 0, 0, 20.0, 0, 0)), domain()
    proposal = o.solve(value, baseline, dom, 1.0)
    original = builtins.__import__

    def guarded(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.split(".")[0] in ("numpy", "scipy", "tudatpy", "spiceypy"):
            raise AssertionError("cold imported " + name)
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    assert o.audit_prediction(value, baseline, proposal, dom) == proposal
    changed = deepcopy(proposal)
    changed["arithmetic"]["gradient_hex"][0] = (123.0).hex()
    with pytest.raises(ValueError, match="arithmetic receipt"):
        o.audit_prediction(value, baseline, changed, dom)
    changed = deepcopy(proposal)
    changed["dual_multipliers_hex"] = [(-1.0).hex()] * len(changed["dual_multipliers_hex"])
    with pytest.raises(ValueError, match="dual multipliers"):
        o.audit_prediction(value, baseline, changed, dom)


def test_false_success_without_kkt_certificate_is_not_admitted(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace
    import scipy.optimize

    monkeypatch.setattr(scipy.optimize, "minimize", lambda *args, **kwargs: SimpleNamespace(
        x=[0.0] * 7, jac=[0.0] * 7, fun=0.0, status=0, success=True,
        message="false success", nit=1, nfev=1, njev=1))
    proposal = o.solve(model(diagonal()), row((20.0, 0, 0, 20.0, 0, 0)), domain(), 1.0)
    assert not proposal["admitted"]
    assert not proposal["certificate"]["passed"]
    assert proposal["classification"] == "numerical-error"


def test_raw_returns_published_before_certification() -> None:
    records: list[dict[str, Any]] = []
    proposal = o.solve(model(diagonal()), row((20.0, 0, 0, 20.0, 0, 0)), domain(), 1.0,
                       record_return=records.append)
    assert records == proposal["solver_returns"]


def test_independent_decimal_objective_and_constraint_derivatives() -> None:
    matrix = diagonal()
    matrix[0][1], matrix[3][0] = 2.0, -3.0
    value, baseline = model(matrix), row((20.0, 0, 0, 10.0, 0, 0))
    problem = o._problem(value, baseline, domain(), 1.0)
    z = (0.125, -0.25, 0.0, 0.0625, 0.0, 0.0, 0.0)
    objective, gradient, _, derivatives = o._values(problem, z)
    # Decimal independently differentiates sum of the two block squares,
    # including cross terms absent from the diagonal box oracle.
    with localcontext() as context:
        context.prec = 70
        coordinates = tuple(map(Decimal, z))
        residual = [Decimal(20 if i == 0 else 10 if i == 3 else 0)
                    + sum((Decimal(a) * b for a, b in zip(row_, coordinates, strict=True)), Decimal())
                    for i, row_ in enumerate(matrix)]
        scales = [Decimal(20)] * 3 + [Decimal(10)] * 3
        expected_objective = sum(((r / s) ** 2 for r, s in zip(residual, scales, strict=True)), Decimal()) / 2
        expected_gradient = [sum((Decimal(matrix[i][j]) * residual[i] / scales[i] ** 2 for i in range(6)), Decimal())
                             for j in range(7)]
        expected_constraint = [Decimal(matrix[0][j]) * residual[0] / Decimal(400)
                               + Decimal(matrix[1][j]) * residual[1] / Decimal(400)
                               + Decimal(matrix[2][j]) * residual[2] / Decimal(400) for j in range(7)]
    assert objective == pytest.approx(float(expected_objective), abs=2e-15)
    assert gradient == pytest.approx(list(map(float, expected_gradient)), abs=2e-15)
    assert derivatives[len(problem["rows"])] == pytest.approx(list(map(float, expected_constraint)), abs=2e-15)


def test_closed_directional_error_requires_validation_without_radius_contraction() -> None:
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][0], matrix[3][0] = -1.0, 0.5
    value = model(matrix, noise=(0.01, 0.01))
    uncertainty = {side: [[0.0, 0.0] for _ in range(7)] for side in ("left", "right")}
    uncertainty["left"][0][1] = 0.1
    value["reference"] = {"column_uncertainty": uncertainty}
    proposal = o.solve(value, row((10.0, 0, 0, 0.1, 0, 0)), domain(), 2.0)
    assert proposal["certificate"]["passed"]
    assert not proposal["admitted"]
    assert proposal["classification"] == "unreliable-linear-model"
    assert proposal["reason"] == "closed-block-uncertainty-margin"
    assert proposal["radius"] == 2.0
    assert proposal["uncertainty_screen"]["column_envelope_gate_units"][1] == pytest.approx(0.17, abs=1e-8)


def test_closed_speed_normal_null_coordinates_resolve_large_derivative() -> None:
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][0], matrix[3][0], matrix[0][1] = -1.0, 1e8, -1.0
    proposal = o.solve(model(matrix, noise=(0.0, 0.001)), row((10.0, 0, 0, 0.1, 0, 0)), domain(), 2.0)
    assert proposal["admitted"], proposal
    z = n.decode(proposal["offset_hex"], 7)
    assert z[1] == pytest.approx(2.0, abs=2e-12)
    assert abs(z[0]) < 1e-8
    assert proposal["fine_norms"][1] <= 0.995
    assert proposal["certificate"]["gap"] < 1e-7


@pytest.mark.parametrize("field", ["maxiter", "nit", "nfev", "njev", "continue", "coordinate_hex"])
def test_cold_ledger_rejects_tampering(field: str) -> None:
    value, baseline, dom = model(diagonal()), row((20.0, 0, 0, 20.0, 0, 0)), domain()
    proposal = o.solve(value, baseline, dom, 1.0)
    changed = deepcopy(proposal)
    if field == "coordinate_hex":
        changed["solver_returns"][0][field][0] = (0.5).hex()
    elif field == "continue":
        changed["solver_returns"][0][field] = True
    else:
        changed["solver_returns"][0][field] = True
    with pytest.raises(ValueError, match="E47"):
        o.audit_prediction(value, baseline, changed, dom)


def _assert_diagonal_analytic_certificate(proposal: dict[str, Any]) -> None:
    """Check this exact fixture independently of optimizer arithmetic."""
    z = tuple(Fraction(float.fromhex(word)) for word in proposal["offset_hex"])
    assert len(z) == 7 and all(abs(value) <= 1 for value in z)
    # Throughout this box the manufactured Domain has durations10..30s,
    # strictly ordered epochs, elevation<=1degree and reserve>=1440kg.
    residual = tuple(Fraction(20 if j in (0, 3) else 0) + 10 * z[j]
                     for j in range(6))
    squared = tuple(sum((value * value for value in residual[k:k + 3]), Fraction())
                    for k in (0, 3))
    cap = Fraction(20.0 - 4096.0 * math.ulp(20.0))
    assert all(100 <= value <= cap * cap for value in squared)
    delta0, delta3 = z[0] + 1, z[3] + 1
    true_gap = ((delta0 + delta3) / 4
                + (delta0**2 + z[1]**2 + z[2]**2
                   + delta3**2 + z[4]**2 + z[5]**2) / 8)
    objective = sum(squared, Fraction()) / 800
    assert objective - Fraction(1, 4) == true_gap
    certificate = proposal["certificate"]
    gap = Fraction(*map(int, certificate["gap_fraction"]))
    # The analytic primal/dual optimum is1/4. Retain the existing1e-10
    # objective requirement and independently verify the claimed lower bound.
    assert 0 <= true_gap <= gap < Fraction(1, 10**10)
    assert certificate["feasible"] is certificate["passed"] is True
    assert certificate["primal_violation"] == 0.0
    assert certificate["objective"] == float(objective)
    assert certificate["lower_bound"] == float(objective - gap)
    # Each diagonal affine component uses one rounded product and one rounded
    # addition. Python3.12 hypot has error below one ulp. Neighbor squares
    # reconcile the reported norms without a point-to-optimum tolerance.
    rounded = tuple((20.0 if j in (0, 3) else 0.0) + 10.0 * float(z[j])
                    for j in range(6))
    for key in ("fine_norms", "coarse_norms"):
        norms = proposal[key]
        assert len(norms) == 2
        for block, norm in enumerate(norms):
            assert math.isfinite(norm) and norm > 0.0
            actual_squared = sum((Fraction(value)**2
                                  for value in rounded[3 * block:3 * block + 3]), Fraction())
            lower = Fraction(math.nextafter(norm, -math.inf))**2
            upper = Fraction(math.nextafter(norm, math.inf))**2
            assert lower <= actual_squared <= upper


@pytest.mark.parametrize("objective_scale", [1.0 / 256.0, 1.0, 256.0, 4096.0])
def test_equivalent_objective_scaling_preserves_certified_physical_optimum(
    monkeypatch: pytest.MonkeyPatch, objective_scale: float,
) -> None:
    monkeypatch.setattr(o, "SOLVER_OBJECTIVE_SCALE", objective_scale)
    proposal = o.solve(model(diagonal()), row((20.0, 0, 0, 20.0, 0, 0)), domain(), 1.0)
    assert proposal["admitted"], proposal
    _assert_diagonal_analytic_certificate(proposal)


def test_projection_retains_original_words_and_rechecks_other_constraints() -> None:
    # Projection is a selected-command operation, never a claim that the raw
    # optimizer return was feasible. Other constraints need independent proof.
    original = (math.nextafter(1.0, math.inf), -2.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    assert o._represented_box(original, 1.0) == (1.0, -1.0, 0.0, 0.0, 0.0, 0.0, 0.0)


def test_retained_observed_matrix_joint_progress_without_native_imports() -> None:
    from pathlib import Path
    import hashlib
    import json

    path = Path(__file__).resolve().parents[1] / "docs/adr/experiments/0460/observed-e46.json"
    inputs = json.loads(path.read_bytes())
    assert inputs["provenance"]["native_integrations_for_extraction"] == 0
    # The compact projection itself is a versioned test input. Its complete
    # original event/observation custody is independently recorded in provenance.
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "88288ba6d7719e9d6db0c2e7c1e45521ed645328caf4de90c3325d7b8e4f6b63"
    dom = n.domain(inputs["center_hex"], inputs["base"], inputs["baseline"]["trial"]["epochs"])
    old = n.solve(inputs["model"], inputs["baseline"], dom, 0.03125, balance_blocks=True)
    new = o.solve(inputs["model"], inputs["baseline"], dom, 0.03125)
    assert old["fine_reductions"][0] < 0.0
    assert new["admitted"], new
    assert new["fine_reductions"][0] > 5.0 * inputs["model"]["noise"][0]
    assert new["fine_reductions"][1] > 0.0


@pytest.mark.parametrize("field,value", [("x", math.nan), ("x", math.inf),
                                        ("jac", -math.inf), ("jac", math.nan), ("fun", math.nan)])
def test_nonfinite_raw_return_is_published_before_numerical_refusal(
    monkeypatch: pytest.MonkeyPatch, field: str, value: float,
) -> None:
    from types import SimpleNamespace
    import scipy.optimize

    result = SimpleNamespace(x=[0.0] * 7, jac=[0.0] * 7, fun=1.0, status=0, success=True,
                             message="manufactured nonfinite return", nit=1, nfev=1, njev=1)
    if field == "fun":
        result.fun = value
    else:
        getattr(result, field)[0] = value
    monkeypatch.setattr(scipy.optimize, "minimize", lambda *args, **kwargs: result)
    monkeypatch.setattr(scipy.optimize, "nnls", lambda *args, **kwargs: pytest.fail("dual after nonfinite"))
    monkeypatch.setattr(scipy.optimize, "linprog", lambda *args, **kwargs: pytest.fail("dual after nonfinite"))
    saved: list[dict[str, Any]] = []
    value_model, baseline, dom = model(diagonal()), row((20.0, 0, 0, 20.0, 0, 0)), domain()
    proposal = o.solve(value_model, baseline, dom, 1.0, record_return=saved.append)
    assert saved == proposal["solver_returns"] and len(saved) == 1
    assert saved[0]["finite"] is False
    raw_field = "coordinate_hex" if field == "x" else "raw_jac_hex" if field == "jac" else "raw_fun_hex"
    assert value.hex() == (saved[0][raw_field] if field == "fun" else saved[0][raw_field][0])
    assert proposal["classification"] == "numerical-error" and not proposal["admitted"]
    assert proposal["action"] == "stop" and proposal["radius"] == 1.0
    assert proposal["numerical_refusal"] == "solver-nonfinite-or-malformed"
    assert proposal["dual_returns"] == []
    original = builtins.__import__

    def guarded(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.split(".")[0] in ("numpy", "scipy", "tudatpy", "spiceypy"):
            raise AssertionError("cold imported " + name)
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    assert o.audit_prediction(value_model, baseline, proposal, dom) == proposal


@pytest.mark.parametrize("coordinate,cause", [(1e308, "coordinate"), (1e200, "affine")])
def test_finite_huge_return_is_durable_before_coordinate_or_affine_overflow(
    monkeypatch: pytest.MonkeyPatch, coordinate: float, cause: str,
) -> None:
    from types import SimpleNamespace
    import scipy.optimize

    saved: list[dict[str, Any]] = []
    result = SimpleNamespace(x=[coordinate] + [0.0] * 6, jac=[0.0] * 7, fun=1.0,
                             status=0, success=True, message="finite huge manufactured return",
                             nit=1, nfev=1, njev=1)
    monkeypatch.setattr(scipy.optimize, "minimize", lambda *args, **kwargs: result)
    monkeypatch.setattr(scipy.optimize, "nnls", lambda *args, **kwargs: pytest.fail("dual after overflow"))
    monkeypatch.setattr(scipy.optimize, "linprog", lambda *args, **kwargs: pytest.fail("dual after overflow"))
    original_trace = o._numerical_trace

    def trace(*args: Any, **kwargs: Any) -> dict[str, Any]:
        assert len(saved) == 1, "derived numerical arithmetic preceded raw publication"
        return original_trace(*args, **kwargs)

    monkeypatch.setattr(o, "_numerical_trace", trace)
    value_model, baseline, dom = model(diagonal()), row((20.0, 0, 0, 20.0, 0, 0)), domain()
    proposal = o.solve(value_model, baseline, dom, 2.0, record_return=saved.append)
    assert saved == proposal["solver_returns"] and saved[0]["finite"] is True
    assert saved[0]["coordinate_hex"][0] == coordinate.hex()
    assert proposal["numerical_refusal"] == f"solver-{cause}-overflow"
    assert proposal["numerical_trace"][0]["phase"] == cause
    assert proposal["numerical_trace"][0]["offset_hex"] is None
    assert proposal["point_scope"] == "refused-receipt-safe-workview"
    assert not proposal["admitted"] and proposal["classification"] == "numerical-error"
    assert proposal["action"] == "stop" and proposal["radius"] == 2.0
    assert proposal["dual_returns"] == []
    original_import = builtins.__import__

    def guarded(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.split(".")[0] in ("numpy", "scipy", "tudatpy", "spiceypy"):
            raise AssertionError("cold imported " + name)
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    assert o.audit_prediction(value_model, baseline, proposal, dom) == proposal


@pytest.mark.parametrize("mutation", ["outside-box", "objective-gap", "reported-norm"])
def test_diagonal_oracle_rejects_invalid_or_unresolved_points(mutation: str) -> None:
    proposal = o.solve(model(diagonal()), row((20.0, 0, 0, 20.0, 0, 0)), domain(), 1.0)
    _assert_diagonal_analytic_certificate(proposal)
    changed = deepcopy(proposal)
    if mutation == "outside-box":
        changed["offset_hex"][0] = math.nextafter(-1.0, -math.inf).hex()
    elif mutation == "objective-gap":
        changed["offset_hex"][0] = (-0.999).hex()
    else:
        changed["fine_norms"][0] = 10.000000001
    with pytest.raises(AssertionError):
        _assert_diagonal_analytic_certificate(changed)

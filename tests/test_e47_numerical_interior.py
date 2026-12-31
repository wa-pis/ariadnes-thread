"""Saved actual arithmetic and independent scalar oracles; no native dispatch."""
from copy import deepcopy
from decimal import Decimal, ROUND_FLOOR, localcontext
from fractions import Fraction
import builtins
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_e41 import numerics as n
from space_nav.research_e47 import optimization as o
from test_e47_optimization import domain, model, row


def saved_operands() -> tuple[dict[str, Any], dict[str, Any], n.Domain, dict[str, Any]]:
    path = Path(__file__).parent / "fixtures/scoped01-numeric-input.json"
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "b151376e9e0088024fbd2276eab5fac9c2ce01cf644dbad8b4f041473e2bab5b"
    value = json.loads(raw)
    data = value["domain"]
    dom = n.Domain(n.decode(data["center_hex"], 7), n.decode(data["epochs_tdb_s_hex"], 5),
                   data["initial_mass_kg"], data["dry_mass_kg"], data["mass_rate_kg_s"])
    assert value["provenance"]["native_integrations_for_projection"] == 0
    return value["model"], value["baseline"], dom, value["actual_proposal"]


def test_saved_scoped_high_multiplier_floor_and_exact_unchanged_problem(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    value, baseline, dom, actual = saved_operands()
    # Authenticate the historical receipt separately: optimizer words can differ
    # between BLAS/platforms. The saved native outcome is not a new solve oracle.
    certificate = actual["certificate"]
    assert certificate["feasible"] and not certificate["passed"]
    gap = Fraction(*map(int, certificate["gap_fraction"]))
    assert gap > Fraction(certificate["tolerance"])
    assert certificate["complementarity_inf"] > certificate["tolerance"]
    frozen = deepcopy(o._problem(value, baseline, dom, 1.5))
    with monkeypatch.context() as context:
        context.setattr(o, "SOLVER_INTERIOR", 1e-10)
        assert o._problem(value, baseline, dom, 1.5) == frozen
    ledger: list[dict[str, Any]] = []
    new = o.solve_legacy(value, baseline, dom, 1.5, record_return=ledger.append)
    assert new["solver_returns"] == ledger and ledger
    assert new["admitted"], new
    assert new["certificate"]["feasible"] and new["certificate"]["passed"]
    assert new["certificate"]["tolerance"] == certificate["tolerance"] == 1e-7
    assert o._problem(value, baseline, dom, 1.5) == frozen
    assert new["block_predictions_pass"] == [True, True]
    assert new["domain_margins"]["feasible"] and new["radius"] == 1.5
    assert all(word == 0.0.hex() for i, word in enumerate(new["offset_hex"]) if i not in (3, 4, 6))
    assert max(abs(float.fromhex(new["offset_hex"][i])) for i in (3, 4, 6)) <= 0.125
    assert all(gain > 5.0 * noise for gain, noise in zip(new["fine_reductions"], value["noise"], strict=True))
    original = builtins.__import__

    def guarded(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.split(".")[0] in ("numpy", "scipy", "tudatpy", "spiceypy"):
            raise AssertionError("cold imported " + name)
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    assert o.audit_prediction(value, baseline, new, dom) == new


def test_high_multiplier_has_independent_scalar_quadratic_root() -> None:
    # Position norm /20 is sqrt((1-e*x)^2+(b*x)^2); speed/20 is 1-5*x.
    # Its upper position cap root binds before the objective stationary point.
    epsilon, beta = 0.001, math.sqrt(0.1)
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][3], matrix[1][3], matrix[3][3] = -20.0 * epsilon, 20.0 * beta, -100.0
    value, baseline, dom = model(matrix), row((20.0, 0, 0, 20.0, 0, 0)), domain()
    problem = o._problem(value, baseline, dom, 1.0)
    with localcontext() as context:
        context.prec = 80
        # Independently solve the scalar original cap using exact binary64 inputs.
        e = -Decimal(problem["constraints"][0]["matrix"][0][3])
        b = Decimal(problem["constraints"][0]["matrix"][1][3])
        cap = Decimal(problem["constraints"][0]["cap"])
        quadratic = e * e + b * b
        upper = (e + (e * e - quadratic * (1 - cap * cap)).sqrt()) / quadratic
        lower = Fraction(upper.quantize(Decimal("1e-60"), rounding=ROUND_FLOOR))
        upper_bound = lower + Fraction(1, 10**60)
    # Certify the algebraic upper root by exact sign checks, independently of
    # Decimal rounding. The objective decreases throughout this feasible branch.
    exact_e, exact_b, exact_cap = map(Fraction, (e, b, cap))
    quadratic_exact = exact_e * exact_e + exact_b * exact_b

    def constraint(x: Fraction) -> Fraction:
        return quadratic_exact * x * x - 2 * exact_e * x + 1 - exact_cap**2

    def objective(x: Fraction) -> Fraction:
        return ((1 - exact_e * x)**2 + (exact_b * x)**2 + (1 - 5 * x)**2) / 2

    assert lower >= exact_e / quadratic_exact
    assert constraint(lower) <= 0 <= constraint(upper_bound)
    assert -exact_e + quadratic_exact * upper_bound - 5 * (1 - 5 * upper_bound) < 0
    proposal = o.solve_legacy(value, baseline, dom, 1.0)
    assert proposal["admitted"], proposal
    assert proposal["certificate"]["passed"]
    x = Fraction(float.fromhex(proposal["offset_hex"][3]))
    assert 0 <= x <= upper_bound < 1 and constraint(x) <= 0
    gap = Fraction(*map(int, proposal["certificate"]["gap_fraction"]))
    # f(upper_bound) is a certified lower enclosure of the known optimum.
    # Check the reported weak bound against it, without a point tolerance.
    assert 0 <= gap <= Fraction(proposal["certificate"]["tolerance"])
    assert objective(x) - gap <= objective(upper_bound)


def test_closed_coarse_cap_and_inactive_offsets_remain_independently_enforced() -> None:
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][0], matrix[3][0] = -1.0, 0.1
    value = model(matrix, noise=(0.0, 0.001))
    value["coarse"][3][0] = 2.0
    baseline, dom = row((10.0, 0, 0, 0.1, 0, 0)), domain()
    proposal = o.solve_legacy(value, baseline, dom, 2.0)
    assert o.CLOSED_SOLVER_INTERIOR == 1e-8
    assert proposal["admitted"] and proposal["certificate"]["feasible"]
    assert proposal["certificate"]["passed"]
    assert proposal["fine_norms"][1] <= 0.995 and proposal["coarse_norms"][1] <= 0.995
    offsets = n.decode(proposal["offset_hex"], 7)
    assert offsets[1:] == (0.0,) * 6
    assert offsets[0] == pytest.approx((0.995 - 0.1) / 2.0, abs=1e-6)

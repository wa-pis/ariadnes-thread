"""Independent scalar tradeoff and adversarial oracles for the new E47 recipe."""
from copy import deepcopy
from fractions import Fraction
import builtins
import math
from typing import Any

import pytest

from space_nav.research_e41 import numerics as n
from space_nav.research_e47 import optimization as o
from test_e47_optimization import diagonal, domain, model, row


def tradeoff(*, position: float = 1e6, coarse: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    """Two positive scalar residuals: gains 4x+2y and -4x+2y, |x|,|y|<=1."""
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][0], matrix[0][1] = -4.0, -2.0
    matrix[3][0], matrix[3][1] = 4.0, -2.0
    value = model(matrix)
    if coarse:
        value["coarse"][0][0], value["coarse"][3][0] = -3.0, 3.0
    return value, row((position, 0.0, 0.0, 20.0, 0.0, 0.0))


def scalar_gains(proposal: dict[str, Any]) -> tuple[Fraction, Fraction]:
    """Exact scalar gains, independent of production norm/subtraction helpers."""
    z = tuple(Fraction(float.fromhex(word)) for word in proposal["offset_hex"])
    return 4 * z[0] + 2 * z[1], -4 * z[0] + 2 * z[1]


def test_joint_default_prevents_starvation_on_analytic_scalar_tradeoff() -> None:
    value, baseline = tradeoff()
    legacy = o.solve_legacy(value, baseline, domain(), 1.0)
    current = o.solve(value, baseline, domain(), 1.0)
    assert legacy["admitted"] and current["admitted"], (legacy, current)
    assert current["objective_kind"] == o.PARETO_RECIPE
    old_position, old_speed = scalar_gains(legacy)
    position, speed = scalar_gains(current)
    # Gains sum to4*y<=4. Endpoint gains are within one original ULP-progress
    # cap of4. Equal regret shares that total close to2 each. These deliberately
    # wide inequalities distinguish starvation from numerical rounding; they
    # do not change a scientific admission tolerance.
    assert position + speed <= 4
    assert min(position, speed) > Fraction(19, 10)
    assert old_position < Fraction(1, 1000) and old_speed > Fraction(39, 10)
    assert current["certificate"]["passed"]
    assert o.audit_prediction(value, baseline, current, domain()) == current


@pytest.mark.parametrize("coarse", [False, True])
def test_worst_resolution_preserves_both_independent_scalar_gains(coarse: bool) -> None:
    value, baseline = tradeoff(position=100.0, coarse=coarse)
    proposal = o.solve(value, baseline, domain(), 1.0)
    assert proposal["admitted"], proposal
    x, y = (Fraction(float.fromhex(proposal["offset_hex"][j])) for j in (0, 1))
    for coefficient in ((4, 3) if coarse else (4,)):
        assert min(coefficient * x + 2 * y, -coefficient * x + 2 * y) > Fraction(19, 10)
    assert max(map(abs, n.decode(proposal["offset_hex"], 7))) <= 1.0


def test_separable_diagonal_has_independent_attainable_ideal() -> None:
    value, baseline = model(diagonal()), row((20.0, 0.0, 0.0, 20.0, 0.0, 0.0))
    proposal = o.solve(value, baseline, domain(), 1.0)
    assert proposal["admitted"], proposal
    z = tuple(Fraction(float.fromhex(word)) for word in proposal["offset_hex"])
    # First residual components are at least10 in the box. Extra components
    # only increase norms, proving each squared norm is at least100.
    for block in (0, 1):
        components = [20 + 10 * z[3 * block], 10 * z[3 * block + 1], 10 * z[3 * block + 2]]
        squared = sum((component * component for component in components), Fraction())
        assert 100 <= squared < Fraction(10001, 100)
    assert all(abs(z[j]) < Fraction(1, 1000) for j in (1, 2, 4, 5, 6))


def test_old_joint_receipt_replays_but_cannot_be_a_new_native_proposal() -> None:
    value, baseline = tradeoff()
    proposal = o.solve_legacy(value, baseline, domain(), 1.0)
    assert o.audit_prediction(value, baseline, proposal, domain()) == proposal
    with pytest.raises(ValueError, match="requires the Pareto proposal recipe"):
        o.require_current_proposal(value, baseline, proposal, domain())


@pytest.mark.parametrize("closed_block", [0, 1])
def test_closed_block_keeps_the_original_recipe_and_exact_auditor(closed_block: int) -> None:
    values = [20.0, 0.0, 0.0, 20.0, 0.0, 0.0]
    values[3 * closed_block] = 0.1
    value, baseline = model(diagonal()), row(tuple(values))
    current = o.solve(value, baseline, domain(), 1.0)
    legacy = o.solve_legacy(value, baseline, domain(), 1.0)
    assert current == legacy and current["objective_kind"] == o.RECIPE
    o.require_current_proposal(value, baseline, current, domain())


def test_joint_cold_replay_imports_no_scientific_or_optimizer_modules(
        monkeypatch: pytest.MonkeyPatch) -> None:
    value, baseline = tradeoff()
    proposal = o.solve(value, baseline, domain(), 1.0)
    assert proposal["admitted"], proposal
    original = builtins.__import__

    def guarded(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.split(".")[0] in {"numpy", "scipy", "tudatpy", "spiceypy"}:
            raise AssertionError("cold imported " + name)
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    assert o.audit_prediction(value, baseline, proposal, domain()) == proposal
    changed = deepcopy(proposal)
    changed["offset_hex"][0] = math.nextafter(1.0, math.inf).hex()
    with pytest.raises(ValueError):
        o.audit_prediction(value, baseline, changed, domain())


def test_saved_scoped_default_stays_measured_and_improves_both_blocks() -> None:
    import json
    from pathlib import Path

    saved = json.loads((Path(__file__).parent / "fixtures/scoped01-numeric-input.json").read_bytes())
    fields = saved["domain"]
    dom = n.Domain(n.decode(fields["center_hex"], 7), n.decode(fields["epochs_tdb_s_hex"], 5),
                   fields["initial_mass_kg"], fields["dry_mass_kg"], fields["mass_rate_kg_s"])
    proposal = o.solve(saved["model"], saved["baseline"], dom, 1.5)
    assert proposal["admitted"], proposal
    z = n.decode(proposal["offset_hex"], 7)
    assert all(z[j] == 0.0 for j in (0, 1, 2, 5))
    assert all(abs(z[j]) <= 0.125 for j in (3, 4, 6))
    assert proposal["radius"] == 1.5
    assert min(proposal["fine_reductions"][0], proposal["coarse_reductions"][0]) * 10 > 1000
    assert min(proposal["fine_reductions"][1], proposal["coarse_reductions"][1]) * 1e-4 > 0.01
    assert proposal["uncertainty_screen"]["formal_physical_bound"] is False

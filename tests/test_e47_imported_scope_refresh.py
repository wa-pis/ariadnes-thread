"""An imported measured coordinate response cannot silently buy full coverage."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_e41 import continuation as c, numerics as n
from space_nav.research_e47 import optimization, policy
from test_e47_policy import EndpointStore
from test_e47_validation import _scoped

Record = dict[str, Any]


@pytest.mark.parametrize("continuing_transition", [False, True])
def test_rejected_imported_scoped_t2_never_authorizes_unselected_full_refresh(
        tmp_path: Path, continuing_transition: bool) -> None:
    response, center, _ = _scoped()
    base = {"seed": {"initial_mass_kg_hex": (2000.0).hex(), "dry_mass_kg_hex": (500.0).hex()},
            "mass_rate": (1.0).hex()}
    bundle = {"anchor": {"epochs_tdb_s_hex": n.words((0.0, 100.0, 1000.0, 9900.0, 10000.0))}}
    store = EndpointStore(center, bundle, base)
    store.records["baseline-T3"]["frozen"] = store.records["baseline-T2"]["row"]["cutoff"]
    store.records["baseline-T3"]["row"]["cutoff"] = store.records["baseline-T2"]["row"]["cutoff"]
    initial = {"center_hex": center, "t2": "baseline-T2", "t3": "baseline-T3",
               "model": response, "radius_hex": (1.5).hex()}
    baseline = deepcopy(store.row("baseline-T2"))
    original = store.observe
    def observe(raw: list[str], role: str, frozen: list[str] | None = None) -> str:
        assert not store.calls, "unselected second physical observation/full stencil"
        ref = original(raw, role, frozen)
        # Artificial physical law: no endpoint improvement despite a valid
        # measured affine proposal; preserve trial/clock/cutoff metadata.
        row = store.records[ref]["row"]
        for key in ("left_state_hex", "right_state_hex", "residual"):
            row[key] = deepcopy(baseline[key])
        return ref
    store.observe = observe

    class Selected(policy.Policy):
        def transition(self, radius: float, proposed: Record, actual: Record,
                       domain: n.Domain) -> Record:
            value = super().transition(radius, proposed, actual, domain)
            if continuing_transition and proposed["admitted"] and not actual["confirmed"]:
                # Explicit controller-unit branch injection, never a claim
                # that production measured trust continues a rejected T2.
                return value | {"radius": radius, "radius_hex": radius.hex(), "changed": False,
                                "action": "continue", "reason": None}
            return value

    solves = 0
    def solver(value: Record, current: Record, domain: n.Domain, radius: float) -> Record:
        nonlocal solves
        solves += 1
        assert value == response and radius == 1.5
        result = optimization.solve(value, current, domain, radius)
        assert result["admitted"]
        if solves == 2:
            (tmp_path / "cancel.request").write_text("artificial stop after proving reuse of scoped response")
        return result
    result = c.drive(tmp_path, bundle, base, store, initial, solver=solver, policy=Selected())
    events = [c.read(path) for path in sorted((tmp_path / "events").iterdir())]
    assert all(event["kind"] == "attempt" for event in events)
    assert not events[0]["result"]["confirmed"] and events[0]["candidate"] == "case-00000000"
    assert events[0]["t3"] is None and len(store.calls) == 1
    assert solves == (2 if continuing_transition else 1)
    assert result["outcome"] == ("cancelled" if continuing_transition else "directional-validation-required")
    assert not (tmp_path / "validation-plans").exists()
    store.observe = lambda *args: pytest.fail("cold replay dispatched")
    assert c.audit(tmp_path, bundle, base, store, policy=Selected()) == result


def test_scoped_refresh_requires_explicit_selection_even_if_currently_admitted() -> None:
    value, _, _ = _scoped()
    selected = policy.Policy()
    assert selected.initial_current_response({"model": value})
    assert selected.refresh_refusal(value) == "explicit-new-validation-selection-required"

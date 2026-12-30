"""Prospective coverage handoff: manufactured old-process facts, real admission.

No native qualification or scientific refusal is claimed by these fixtures.
The saved parent/evaluator are artificial; the common model, custody, selected
refresh and replay checks execute unchanged.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e41 import continuation as c
from space_nav.research_e41.storage import files
from space_nav.research_e47 import policy, seed, validation
from test_e47_continuous_bridge import E47Parent, put
from test_e47_coordinate_handoff import _parent_model
from test_e47_parent_check import process_fixture

Record = dict[str, Any]


def _parent(monkeypatch: pytest.MonkeyPatch, root: Path, *, fault: str | None = None
            ) -> tuple[E47Parent, seed.SeededObservations, Record]:
    f = E47Parent(monkeypatch, root)
    response = _parent_model(f, "coordinate-observed")
    f.value["model"] = f.prefix["last_state"]["model"] = response
    f.prefix["last_state_sha256"] = digest(f.prefix["last_state"])
    f.prefix["committed_events"] = 2
    proposal = {"admitted": False, "classification": "restricted-subspace-refusal",
        "reason": "no-robust-two-block-prediction", "numerical_refusal": None,
        "certificate": {"passed": True}, "response_scope": deepcopy(response["scope"])}
    event: Record = {"kind": "attempt", "state_sha256": f.prefix["last_state_sha256"],
        "proposal": proposal, "candidate": None, "t3": None, "profile": None,
        "next_model": None, "result": {"confirmed": False}, "outcome": proposal["reason"]}
    if fault == "numerical-error":
        proposal.update(classification="numerical-error", numerical_refusal="uncertified-solution")
    elif fault == "certificate":
        proposal["certificate"]["passed"] = False
    elif fault == "radius-collapse":
        proposal["reason"] = event["outcome"] = "represented-radius-collapse"
    elif fault == "candidate":
        event["candidate"] = "case-00000000"
    elif fault == "state":
        event["state_sha256"] = "0" * 64
    elif fault == "scope":
        proposal["response_scope"]["radius_cap_normalized"] = 1.5
    elif fault == "kind":
        event["kind"] = "refresh-stop"
    put(f.parent.root / "events/event-00000001.json", event)
    facts = root / "explicitly-manufactured-coverage-process-facts"
    process_fixture(f.parent, f.prefix, f.old_repo, facts)
    f.check_path = facts / "receipt.json"
    f.value["provenance"]["parent_check"] = {
        "path": str(f.check_path), "sha256": file_sha256(f.check_path)}
    f.persist()
    store = f.open({})
    return f, store, seed.initial(f.value, store)


def _plan(f: E47Parent, store: seed.SeededObservations, initial: Record) -> Record:
    return validation.starting_plan(initial, store.bundle, f.base, store,
        axes=list(range(7)), purpose="coverage-expansion",
        refusal=validation.coverage_refusal(store, initial),
        rationale="The checked restricted affine solve did not supply a useful joint correction",
        cheaper_scope_inadequacy="The certified right-only refusal leaves the four other controls unmeasured")


def test_checked_refusal_selects_full_coverage_without_faking_model_invalidation(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    f, store, initial = _parent(monkeypatch, tmp_path)
    before = files(f.parent.root)
    calls = len(f.original.physical.events)
    refusal = validation.coverage_refusal(store, initial)
    assert refusal["parent_state_sha256"] != digest(initial)  # Alias refs differ.
    assert refusal["event"]["path"].endswith("event-00000001.json")
    plan = _plan(f, store, initial)
    assert initial["model"]["admitted"] and not initial["model"]["validation_required"]
    assert plan["purpose"] == "coverage-expansion" and plan["scope"] is None
    assert plan["prior_scope"] == initial["model"]["scope"] == refusal["prior_scope"]
    assert plan["unresolved_axes"] == [0, 1, 2, 5]
    assert plan["axes"] == list(range(7)) and plan["new_observations"] == 28
    assert plan["radius_hex"] == initial["radius_hex"] == (0.75).hex()
    assert plan["noise_floor"] == initial["model"]["noise"]
    assert validation.audit_starting_plan(plan, initial, store.bundle, f.base, store) == plan
    assert policy.Policy(plan).initial_refresh(initial)
    assert not policy.Policy().initial_refresh(initial)
    with pytest.raises(ValueError, match="both physically closed profiles"):
        c._initial(initial, store, policy.Policy(terminal_confirmation=True))
    with pytest.raises(ValueError, match="terminal action"):
        policy.Policy(plan, terminal_confirmation=True)
    with pytest.raises(ValueError, match="terminal action"):
        policy.Policy(terminal_confirmation=1)
    assert files(f.parent.root) == before and len(f.original.physical.events) == calls
    assert not store.cache and not list((store.root / "observations").iterdir())
    for key, value in (("purpose", "model-validation"), ("radius_hex", (2.0).hex()),
                       ("noise_floor", [99.0, 99.0]), ("prior_scope", None)):
        altered = deepcopy(plan)
        altered[key] = value
        with pytest.raises(ValueError):
            validation.audit_starting_plan(altered, initial, store.bundle, f.base, store)
    changed = deepcopy(initial)
    changed["radius_hex"] = (1.0).hex()
    with pytest.raises(ValueError, match="another full refresh"):
        validation.refresh_plan(changed, c._domain(changed["center_hex"], store.bundle, f.base), plan)


@pytest.mark.parametrize("fault", ["numerical-error", "certificate", "radius-collapse", "candidate",
                                   "state", "scope", "kind"])
def test_resealed_other_stops_are_not_scientific_coverage_authority(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fault: str) -> None:
    f, store, initial = _parent(monkeypatch, tmp_path, fault=fault)
    calls = len(f.original.physical.events)
    with pytest.raises(ValueError, match="certified unchanged restricted-subspace refusal"):
        validation.coverage_refusal(store, initial)
    assert len(f.original.physical.events) == calls


def test_checked_event_custody_is_rechecked_before_returning_coverage_binding(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    f, store, initial = _parent(monkeypatch, tmp_path)
    path = f.parent.root / "events/event-00000001.json"
    path.write_bytes(path.read_bytes() + b" ")
    calls = len(f.original.physical.events)
    with pytest.raises(ValueError, match="custody changed"):
        validation.coverage_refusal(store, initial)
    assert len(f.original.physical.events) == calls


def test_admitted_parent_forces_retained_full_stencil_and_same_cold_refresh_replay(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    f, store, initial = _parent(monkeypatch, tmp_path)
    plan = _plan(f, store, initial)
    # The evaluator boundary now executes under the fresh metadata/context;
    # original parent stores retain their own immutable base objects.
    f.original.physical.base = store.base
    run = tmp_path / "controller"
    original = store.observe
    calls: list[list[str]] = []
    def observe(raw: list[str], role: str, frozen: list[str] | None = None) -> str:
        retained = c.read(run / "validation-plans/refresh-00000000.json")
        expected = deepcopy(plan)
        expected.pop("accepted_profile_sha256")
        assert encode(retained) == encode(expected)
        assert initial["model"]["admitted"] and not initial["model"]["validation_required"]
        calls.append(raw)
        return original(raw, role, frozen)
    store.observe = observe
    def no_solver(*args: Any, **kwargs: Any) -> Record:
        pytest.fail("artificial constant-response full refresh cannot admit a correction")
    result = c.drive(run, store.bundle, f.base, store, initial,
                     solver=no_solver, policy=policy.Policy(plan))
    event = c.read(run / "events/event-00000000.json")
    assert event["kind"] == "refresh" and len(event["refs"]) == 29 and len(calls) == 28
    assert event["model"]["kind"] == "observed" and event["model"].get("scope") is None
    assert result["outcome"] == "unresolved-current-response" and result["accepted_steps"] == 0
    assert c.read(run / "initial.json")["model"]["admitted"]
    store.observe = lambda *args, **kwargs: pytest.fail("cold dispatched")
    assert c.audit(run, store.bundle, f.base, store, policy=policy.Policy(plan)) == result
    retained_path = run / event["validation_plan"]["path"]
    altered = c.read(retained_path)
    altered["refusal"]["proposal_sha256"] = "0" * 64
    retained_path.write_bytes(encode(altered))
    with pytest.raises(ValueError, match="validation plan"):
        c.audit(run, store.bundle, f.base, store, policy=policy.Policy(plan))

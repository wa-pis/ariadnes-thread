"""Pure, explicitly selected E47 validation plans; dispatch stays in the shared controller."""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from ..research_e31.tnw_refusal_contract import encode
from ..research_e36.trial import digest
from ..research_e41 import continuation, continuation_model as legacy, numerics as n
from ..research_e41.storage import Observations
from . import model

Record = dict[str, Any]
SCHEMA = "ariadna-e47-starting-validation-plan-v1"
RIGHT_AXES = (3, 4, 6)


def _axes(values: object) -> tuple[int, ...]:
    n.need(type(values) in (list, tuple) and all(type(v) is int for v in values),
           "E47 validation axes differ")
    result = tuple(values)
    n.need(result in (RIGHT_AXES, tuple(range(7))), "E47 validation scope is not qualified")
    return result


def _stencil(state: Record, domain: n.Domain, axes: tuple[int, ...]) -> Record:
    """Admit only selected represented points, without testing unrelated axes."""
    coarse, fine = n.WIDTHS
    while True:
        probes = [n.Probe("baseline", (0.0,) * 7)]
        for axis in axes:
            for level, width in enumerate((coarse, fine)):
                for sign in (1.0, -1.0):
                    probes.append(n.Probe(f"d{axis}-{level}-{'plus' if sign > 0 else 'minus'}",
                        tuple(sign * width if j == axis else 0.0 for j in range(7))))
        margins = [domain.margins(probe.offset) for probe in probes]
        words = [n.words(probe.controls(state["center_hex"])) for probe in probes]
        offsets = [legacy.secant_resolution(state["center_hex"], raw) for raw in words[1:]]
        resolved = all(item["resolved"] for item in offsets)
        if not resolved:
            return {"admitted": False, "reason": "represented-stencil-collapse", "axes": list(axes),
                    "widths": [coarse, fine], "trials": (), "margins": margins}
        if all(value["feasible"] for value in margins):
            return {"admitted": True, "reason": None, "axes": list(axes),
                    "widths": [coarse, fine], "trials": tuple(probes), "margins": margins,
                    "controls_hex": words,
                    "represented_offsets": [[0.0] * 7] + [item["offset"] for item in offsets]}
        new = coarse / 2.0, fine / 2.0
        if not (0.0 < new[1] < fine and new[0] < coarse):
            return {"admitted": False, "reason": "represented-stencil-collapse", "axes": list(axes),
                    "widths": [coarse, fine], "trials": (), "margins": margins}
        coarse, fine = new


def coverage_refusal(store: Observations, initial: Record) -> Record:
    """Bind expansion to the actual checked parent's certified scoped refusal."""
    from . import parent_check, seed

    n.need(isinstance(store, seed.SeededObservations)
           and store.seed_review.get("parent_kind") == "E47",
           "E47 coverage expansion requires an authenticated E47 parent")
    store._validate_seed()
    declaration = store.seed_record["provenance"]["parent_check"]
    checked = parent_check.load(declaration)
    prefix = parent_check.validate(checked, parent=store.parent.root)
    n.need(encode(prefix) == encode(seed._pinned(*store.pinned_inputs[0])),
           "E47 coverage parent prefix differs")
    events = parent_check.events(checked, store.parent.root)
    n.need(bool(events), "E47 coverage requires a committed restricted refusal")
    event_path = store.parent.root / "events" / f"event-{len(events) - 1:08d}.json"
    event = parent_check.bound_json(checked, store.parent.root, event_path)
    state = prefix["last_state"]
    response = model.audit(state["model"])
    scope = response.get("scope")
    proposal = event.get("proposal")
    n.need(response["kind"] == "coordinate-observed" and response["admitted"] is True
           and response["observed_current_response"] is True
           and response["validation_required"] is False
           and scope is not None and scope["axes"] == list(RIGHT_AXES)
           and event["kind"] == "attempt" and type(proposal) is dict
           and proposal.get("admitted") is False
           and proposal.get("classification") == "restricted-subspace-refusal"
           and proposal.get("reason") == "no-robust-two-block-prediction"
           and proposal.get("numerical_refusal") is None
           and proposal.get("certificate", {}).get("passed") is True
           and encode(proposal.get("response_scope")) == encode(scope)
           and all(event.get(key) is None for key in ("candidate", "t3", "next_model", "profile"))
           and event.get("result", {}).get("confirmed") is False
           and event.get("state_sha256") == digest(state)
           and event.get("outcome") == proposal["reason"],
           "E47 coverage requires a certified unchanged restricted-subspace refusal")
    n.need(initial["center_hex"] == state["center_hex"]
           and initial["radius_hex"] == state["radius_hex"]
           and encode(initial["model"]) == encode(seed._model_projection(response)),
           "E47 coverage changes the checked accepted state")
    t2, t3, profile = continuation._checked_pair(store, initial)
    n.need(continuation._pair_failure(t2, t3, profile) is None
           and not continuation.campaign.closed(t2),
           "E47 coverage requires a physically admitted open accepted pair")
    custody = parent_check.load(checked["before"])["parent_custody"]["files"]
    return {"parent_check": deepcopy(declaration), "parent_prefix_sha256": digest(prefix),
            "event": {"path": str(event_path),
                      "sha256": custody[str(event_path.relative_to(store.parent.root))]},
            "parent_state_sha256": event["state_sha256"], "proposal_sha256": digest(proposal),
            "prior_scope": deepcopy(scope), "classification": proposal["classification"],
            "reason": proposal["reason"]}


def _record(state: Record, domain: n.Domain, axes: tuple[int, ...], rationale: str,
            cheaper_scope_inadequacy: str | None, *, purpose: str = "model-validation",
            refusal: Record | None = None) -> tuple[Record, Record]:
    model.audit(state["model"])
    n.need(purpose in ("model-validation", "coverage-expansion"), "E47 validation purpose differs")
    expansion = purpose == "coverage-expansion"
    if expansion:
        n.need(state["model"]["kind"] == "coordinate-observed"
               and state["model"]["admitted"] is True
               and state["model"]["observed_current_response"] is True
               and state["model"]["validation_required"] is False
               and state["model"]["scope"]["axes"] == list(RIGHT_AXES)
               and axes == tuple(range(7)) and type(refusal) is dict
               and encode(refusal["prior_scope"]) == encode(state["model"]["scope"]),
               "E47 coverage expansion requires an admitted coordinate response and refusal")
    else:
        n.need(not state["model"]["admitted"] and state["model"]["validation_required"] is True
               and refusal is None, "E47 validation requires an unresolved accepted-center model")
    n.need(type(rationale) is str and bool(rationale.strip()), "E47 validation rationale missing")
    n.need(n.decode([state["radius_hex"]], 1)[0] > 0.0, "E47 validation radius differs")
    stored_center = state["model"]["inputs"].get("center_hex",
        state["model"]["inputs"].get("current_hex"))
    n.need(stored_center is None or stored_center == state["center_hex"],
           "E47 validation model center differs")
    scope = state["model"].get("scope")
    unresolved = ([axis for axis in range(7) if axis not in scope["axes"]] if expansion
                  else state["model"]["validation_plan"]["axes"])
    if scope is None:
        n.need(unresolved == list(range(7)), "E47 initial validation does not resolve all-seven refusal")
    else:
        n.need(scope["axes"] == list(axes) or (len(axes) == 7
            and type(cheaper_scope_inadequacy) is str and bool(cheaper_scope_inadequacy.strip())),
            "E47 validation changed the measured coordinate scope without full-refresh rationale")
    if len(axes) == 7:
        n.need(type(cheaper_scope_inadequacy) is str and bool(cheaper_scope_inadequacy.strip()),
               "E47 full refresh requires explicit cheaper-scope inadequacy")
    plan = _stencil(state, domain, axes)
    record: Record = {"schema": SCHEMA, "purpose": purpose,
        "prior_scope": deepcopy(scope) if expansion else None, "refusal": deepcopy(refusal),
        "state_sha256": digest(state),
        "center_hex": list(state["center_hex"]), "radius_hex": state["radius_hex"],
        "t2": state["t2"], "t3": state["t3"], "model_sha256": digest(state["model"]),
        "unresolved_axes": list(unresolved), "axes": list(axes), "rationale": rationale,
        "cheaper_scope_inadequacy": cheaper_scope_inadequacy,
        "scope": None if len(axes) == 7 else {"kind": "coordinate", "axes": list(axes),
                                                 "unmeasured_columns": "undefined",
                                                 "radius_cap_normalized": plan["widths"][1]},
        "admitted": plan["admitted"], "reason": plan["reason"], "widths": plan["widths"],
        "noise_floor": list(state["model"]["noise"]),
        "new_observations": 4 * len(axes), "physical_rank": None,
        "empirical_local_response_only": True,
        "global_radius_unchanged": True,
        "scoped_local_radius_cap_normalized": None if len(axes) == 7 else plan["widths"][1],
        "local_cap_is_curvature_bound": False,
        "restrictions": {"inactive_offsets_exact_zero": len(axes) != 7,
                         "accepted_step_requires_revalidation_at_new_center": len(axes) != 7,
                         "no_cross_context_forward_reuse": True},
        "cost": {"forward_families_fresh_alias_episode": 1 if axes == RIGHT_AXES else 17,
                 "reverse_arrival_arcs": 4 * len(axes), "count_is_conditional_on_complete_rows": True},
        "probes": [{"name": probe.name, "offset_hex": n.words(probe.offset),
                    "controls_hex": raw, "represented_offset_hex": n.words(tuple(offset)),
                    "margins": margin} for probe, raw, offset, margin in zip(
            plan["trials"], plan.get("controls_hex", []), plan.get("represented_offsets", []),
            plan["margins"], strict=False)]}
    return record, plan


def starting_plan(initial: Record, bundle: Record, base: Record, store: Observations, *,
                  axes: object = RIGHT_AXES, rationale: str,
                  cheaper_scope_inadequacy: str | None = None,
                  purpose: str = "model-validation", refusal: Record | None = None) -> Record:
    """Bind a pure selected stencil to an already checked, accepted T2/T3 pair."""
    continuation._initial(initial, store, _AuditPolicy())
    t2, t3, profile = continuation._checked_pair(store, initial)
    n.need(continuation._pair_failure(t2, t3, profile) is None,
           "E47 validation accepted pair/profile refused")
    n.need(not continuation.campaign.closed(t2), "E47 validation after seam closure")
    if purpose == "coverage-expansion":
        rebuilt_refusal = coverage_refusal(store, initial)
        n.need(refusal is not None and encode(refusal) == encode(rebuilt_refusal),
               "E47 coverage refusal binding differs")
    record, _ = _record(initial, continuation._domain(initial["center_hex"], bundle, base),
                        _axes(axes), rationale, cheaper_scope_inadequacy,
                        purpose=purpose, refusal=refusal)
    record["accepted_profile_sha256"] = digest(legacy._anchor(profile["profile_anchor"]))
    return record


def audit_starting_plan(record: Record, initial: Record, bundle: Record, base: Record,
                        store: Observations) -> Record:
    rebuilt = starting_plan(initial, bundle, base, store, axes=record["axes"],
        rationale=record["rationale"], cheaper_scope_inadequacy=record["cheaper_scope_inadequacy"],
        purpose=record.get("purpose", "model-validation"), refusal=record.get("refusal"))
    n.need(encode(record) == encode(rebuilt), "E47 starting validation plan differs")
    return rebuilt


def refresh_plan(state: Record, domain: n.Domain, start: Record) -> Record:
    """Rebuild each current-center plan under the one explicitly selected scope."""
    n.need(start.get("schema") == SCHEMA and start["admitted"] is True,
           "E47 starting validation selection refused")
    is_initial = digest(state) == start["state_sha256"]
    n.need(start.get("purpose", "model-validation") != "coverage-expansion" or is_initial,
           "E47 coverage selection does not authorize another full refresh")
    record, plan = _record(state, domain, _axes(start["axes"]), start["rationale"],
                           start["cheaper_scope_inadequacy"],
                           purpose=start.get("purpose", "model-validation"), refusal=start.get("refusal"))
    if is_initial:
        expected = deepcopy(start)
        expected.pop("accepted_profile_sha256")
        n.need(encode(record) == encode(expected), "E47 initial validation selection changed")
    else:
        n.need(state["model"].get("scope") is not None and start["scope"] is not None
               and all(state["model"]["scope"][key] == start["scope"][key]
                       for key in ("kind", "axes", "unmeasured_columns")),
               "E47 validation selection does not authorize a new full refresh")
    plan["validation_record"] = record
    return plan


class _AuditPolicy:
    audit_model = staticmethod(model.audit)

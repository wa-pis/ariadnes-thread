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


def _record(state: Record, domain: n.Domain, axes: tuple[int, ...], rationale: str,
            cheaper_scope_inadequacy: str | None) -> tuple[Record, Record]:
    model.audit(state["model"])
    n.need(not state["model"]["admitted"] and state["model"]["validation_required"] is True,
           "E47 validation requires an unresolved accepted-center model")
    n.need(type(rationale) is str and bool(rationale.strip()), "E47 validation rationale missing")
    n.need(n.decode([state["radius_hex"]], 1)[0] > 0.0, "E47 validation radius differs")
    stored_center = state["model"]["inputs"].get("center_hex",
        state["model"]["inputs"].get("current_hex"))
    n.need(stored_center is None or stored_center == state["center_hex"],
           "E47 validation model center differs")
    scope = state["model"].get("scope")
    unresolved = state["model"]["validation_plan"]["axes"]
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
    record: Record = {"schema": SCHEMA, "state_sha256": digest(state),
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
                  cheaper_scope_inadequacy: str | None = None) -> Record:
    """Bind a pure selected stencil to an already checked, accepted T2/T3 pair."""
    continuation._initial(initial, store, _AuditPolicy())
    t2, t3, profile = continuation._checked_pair(store, initial)
    n.need(continuation._pair_failure(t2, t3, profile) is None,
           "E47 validation accepted pair/profile refused")
    n.need(not continuation.campaign.closed(t2), "E47 validation after seam closure")
    record, _ = _record(initial, continuation._domain(initial["center_hex"], bundle, base),
                        _axes(axes), rationale, cheaper_scope_inadequacy)
    record["accepted_profile_sha256"] = digest(legacy._anchor(profile["profile_anchor"]))
    return record


def audit_starting_plan(record: Record, initial: Record, bundle: Record, base: Record,
                        store: Observations) -> Record:
    rebuilt = starting_plan(initial, bundle, base, store, axes=record["axes"],
        rationale=record["rationale"], cheaper_scope_inadequacy=record["cheaper_scope_inadequacy"])
    n.need(encode(record) == encode(rebuilt), "E47 starting validation plan differs")
    return rebuilt


def refresh_plan(state: Record, domain: n.Domain, start: Record) -> Record:
    """Rebuild each current-center plan under the one explicitly selected scope."""
    n.need(start.get("schema") == SCHEMA and start["admitted"] is True,
           "E47 starting validation selection refused")
    record, plan = _record(state, domain, _axes(start["axes"]), start["rationale"],
                           start["cheaper_scope_inadequacy"])
    if digest(state) == start["state_sha256"]:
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

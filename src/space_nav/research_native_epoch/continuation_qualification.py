"""Pure replay of changed-plan manufactured controls, separate from a mission.

The full fixed-plan package remains authoritative for its complete 8796 arcs.
This adjacent package proves a variable-duration prefix through origin3 and
changed final partials. It never asserts completion of a changed mission.
"""

from __future__ import annotations

from copy import deepcopy
import math
from pathlib import Path

from . import ignition_audit as audit
from .audit import audit_capture
from .continuation_inventory import DYNAMIC_COLLECTOR
from .ignition_contract import CONTINUATION_METHOD_ID, trial_plan, validate_trial_plan
from .ignition_controls_audit import _base, _ballistic, _dependency, _load, _tnw, audit_primitive
from .ignition_qualification import saved_pack
from ..research_e36.trial import CaseData, digest
from ..research_e37.inputs import require

STOP = "manufactured dynamic-prefix stop after admitted endpoint"


def manufactured_plan(bundle: CaseData) -> CaseData:
    """Qualification-only 5000/1000 s burns cross the original hour boundary."""
    trial = deepcopy(bundle["trial"])
    controls = list(map(float.fromhex, trial["controls_hex"]))
    controls[2], controls[5] = 5000.0, 1000.0
    epochs = list(map(float.fromhex, trial["epochs"]))
    epochs[1], epochs[3] = epochs[0]+controls[2], epochs[-1]-controls[5]
    trial["controls_hex"], trial["epochs"] = [x.hex() for x in controls], [x.hex() for x in epochs]
    trial["time_margins_s"] = [b-a for a, b in zip(epochs, epochs[1:], strict=False)]
    trial["elevation_margins_rad"] = [math.pi/2-abs(controls[k]) for k in (1, 4)]
    craft = bundle["native_control_inputs"]["fixture"]["spacecraft"]
    rate = float.fromhex(craft["max_thrust_n"]["binary64"])/(9.80665*float.fromhex(craft["isp_s"]["binary64"]))
    trial["analytic_reserve_kg"] = (float.fromhex(craft["initial_mass_kg"]["binary64"])
        - float.fromhex(craft["dry_mass_kg"]["binary64"])-rate*(controls[2]+controls[5]))
    return trial_plan(trial)


def _profile(root: Path, manifest: CaseData, profile_item: CaseData, bundle: CaseData,
             expected: CaseData, authority: CaseData, plan: CaseData, count: int,
             reference: list[list[str]], seen: set[str]) -> int:
    profile = profile_item["profile"]
    data, sources = bundle["native_control_inputs"], expected["inputs"]["sources"]
    base, previous, origins, boundaries, burn = _base(data), None, {}, [], None
    invocation = {"stage": "E45.2", "kind": data["fixture"]["model_id"], "profile": profile,
        "frozen_inputs_sha256": bundle["native_control_inputs_sha256"], "source_sha256": sources,
        "clock": bundle["clock"], "plan_sha256": digest(plan),
        "terminal_bridge_sha256": authority["canonical_record_sha256"],
        "method_id": CONTINUATION_METHOD_ID}
    require(profile_item["identity"] == invocation and len(profile_item["observations"]) == count,
            "E46 dynamic prefix identity/count differs")
    for index, descriptor in enumerate(profile_item["observations"]):
        require(type(descriptor["index"]) is int and descriptor["index"] == index,
                "E46 dynamic observation order differs")
        item = _load(root, manifest, descriptor, seen)
        segment, arc = plan["segments"][index], item["arc"]
        require(item["identity"] == invocation and item["segment"] == segment and item["profile"] == profile,
                "E46 dynamic native scope differs")
        audit.audit_arc(arc, segment, base, profile, previous, origins, admitted_plan=plan)
        require(arc["complete"] is True and arc["attempted"] is True,
                "E46 dynamic prefix contains a refused arc")
        witnesses = item["epoch_witnesses"]
        require(type(witnesses) is list and len(witnesses) == 3, "E46 dynamic original witnesses missing")
        for offset, (witness, kind, boundary) in enumerate(zip(witnesses,
                ("native-start", "exact-receipt", "exact-receipt"), ("start", "start", "end"), strict=True)):
            scope = audit.scope(segment, profile, arc, origins[segment["origin_slot"]],
                                boundary, method_id=CONTINUATION_METHOD_ID)
            verdict = audit_capture(witness, expected_scope=scope, expected_identity=invocation)
            require(verdict["artifact_valid"] is True and verdict["epoch_gate_passed"] is True
                    and witness["capture"]["status"] == "complete" and witness["kind"] == kind
                    and type(witness["ordinal"]) is int and witness["ordinal"] == 3*index+offset,
                    "E46 dynamic original gate/order refused")
        proof = audit.audit_endpoint(item["capsule"], segment=segment,
            expected_scope=audit.scope(segment, profile, arc, origins[segment["origin_slot"]],
                                       "end", method_id=CONTINUATION_METHOD_ID),
            expected_identity=invocation, expected_history=arc["history"],
            expected_epoch_witness=witnesses[-1], bridge_qualification=authority, admitted_plan=plan)
        require(proof["qualified_for_next_dispatch"] is True, "E46 dynamic endpoint/domain refused")
        _dependency(item["native_dependency"], data, profile, index, arc, witnesses, item["capsule"])
        if index:
            _ballistic(arc, data)
        else:
            burn = arc
            boundaries.append({"label": "departure-ignition", "epoch_tdb_s_hex": segment["start_epoch_tdb_s_hex"],
                "state_si_hex": arc["entry"][:6], "mass_kg_hex": arc["entry"][-1]})
        boundaries.append({"label": "departure-cutoff" if index == 0 else segment["name"],
            "epoch_tdb_s_hex": segment["end_epoch_tdb_s_hex"],
            "state_si_hex": arc["end"][:6], "mass_kg_hex": arc["end"][-1]})
        if profile == plan["profiles"][0]:
            reference.append(list(arc["end"]))
        else:
            require(audit.compare(arc["end"], reference[index])["passed"] is True,
                    "E46 dynamic profile agreement refused")
        previous = audit.compact(arc)
    require(burn is not None, "E46 dynamic burn missing")
    row = profile_item["controller_row"]
    last = plan["segments"][count-1]
    error = {"type": "ValueError", "message": STOP, "stage": last["name"]}
    first = {"profile": profile, "arc": last["name"], "native_arc_started": True,
             "causes": [{"type": "ValueError", "message": STOP}], "partial_boundaries": boundaries}
    require(row["profile"] == profile and row["status"] == "blocked" and row["error"] == error
            and row["publication_errors"] == [] and row["attempted_arcs"] == row["arc_records"] == count,
            "E46 dynamic known stop differs or overclaims completion")
    audit.audit_budget(row, base, plan, count, count-1, count)
    _tnw(row, burn, data, bundle["native_control_inputs_sha256"], plan["trial"], profile,
         sources, expected_first_error=first)
    return count


def audit_dynamic_qualification(repo: Path, descriptor: CaseData, bundle: CaseData,
                                expected: CaseData, authority: CaseData) -> CaseData:
    """Authenticate and reconstruct every changed-plan control without science."""
    result: CaseData = {"schema": "ariadna-e46-dynamic-controls-audit-v1", "artifact_valid": False,
        "qualified": False, "capture_complete": False, "controller_arcs": 0,
        "primitive_controls": 0, "zero_ode_native_calls": 0,
        "physical_validation": False, "target_closure": False,
        "full_mission_claim": False, "direct_internal_observation": False,
        "errors": [], "first_error": None}
    try:
        with saved_pack(repo, descriptor) as (root, manifest):
            plan = validate_trial_plan(manufactured_plan(bundle))
            count = next(s["index"] for s in plan["segments"] if s["origin_slot"] == 3)+1
            require(count-1 != 25 and manifest["schema"] == "ariadna-e46-dynamic-native-pack-v1"
                    and manifest["plan_sha256"] == digest(plan)
                    and manifest["source_sha256"] == expected["inputs"]["sources"]
                    and manifest["collector_source_sha256"] == (expected["collector_source_sha256"]
                        | expected["dynamic_collector_source_sha256"])
                    and set(expected["dynamic_collector_source_sha256"]) == {DYNAMIC_COLLECTOR}
                    and manifest["installed_sha256"] == bundle["native_control_installed_sha256"]
                    and manifest["frozen_inputs_sha256"] == bundle["native_control_inputs_sha256"]
                    and manifest["qualification_only"] is True and manifest["full_mission_claim"] is False,
                    "E46 dynamic current authority/plan differs")
            require(authority["artifact_valid"] is True and authority["qualified"] is True
                    and authority["direct_internal_observation"] is False,
                    "E46 dynamic conditional bridge unqualified")
            seen: set[str] = set()
            process = _load(root, manifest, {"path": "process.json",
                "sha256": manifest["files"]["process.json"]["sha256"]}, seen)
            stop = {"type": "ValueError", "message": STOP, "stage": plan["segments"][count-1]["name"]}
            require(type(process["attempted_native_arcs"]) is int and type(process["returned_native_arcs"]) is int
                    and process["attempted_native_arcs"] == process["returned_native_arcs"] == 2*count
                    and process["dependency_capture_errors"] == [] and process["first_error"] == stop
                    and process["unexpected_error"] is None and process["primitive_controls"] == 4,
                    "E46 dynamic native accounting/known stop differs")
            for key in ("elapsed_s", "cpu_s", "maximum_process_rss_to_date_bytes"):
                require(type(process[key]) in (int, float) and math.isfinite(process[key])
                        and process[key] >= 0, "E46 dynamic resource metric invalid")
            profiles = manifest["profiles"]
            require(type(profiles) is list and [p["profile"] for p in profiles] == plan["profiles"],
                    "E46 dynamic profile order differs")
            reference: list[list[str]] = []
            for profile in profiles:
                result["controller_arcs"] += _profile(root, manifest, profile, bundle,
                    expected, authority, plan, count, reference, seen)
            primitives = manifest["primitive_controls"]
            require(type(primitives) is list and len(primitives) == 4,
                    "E46 dynamic final partial controls missing")
            segment = plan["segments"][-1]
            for row, (profile, kind) in zip(primitives,
                    ((p, k) for p in plan["profiles"] for k in ("time", "zero-ode")), strict=True):
                require(row["profile"] == profile and row["kind"] == kind,
                        "E46 dynamic final control order differs")
                item = _load(root, manifest, row, seen)
                proof = audit_primitive(item, kind=kind, ordinal=0, segment=segment,
                    outside=None, profile=profile, frozen=bundle["native_control_inputs"],
                    frozen_sha256=bundle["native_control_inputs_sha256"],
                    sources=expected["inputs"]["sources"], bridge=authority, admitted_plan=plan)
                require(proof["qualified"] is True, "E46 dynamic final partial refused")
                if kind == "zero-ode":
                    name = (Path(row["path"]).parent / "process-00.json").as_posix()
                    native = _load(root, manifest, {"path": name,
                        "sha256": manifest["files"][name]["sha256"]}, seen)
                    require(native == {"attempted_simulator_calls": 1,
                        "returned_simulator_calls": 1, "first_error": None},
                        "E46 dynamic zero-ODE native call incomplete")
                    result["zero_ode_native_calls"] += 1
                result["primitive_controls"] += 1
            result.update(artifact_valid=True, qualified=True, capture_complete=True,
                          plan_sha256=digest(plan), manifest_sha256=digest(manifest))
    except (KeyError, TypeError, ValueError, OverflowError, StopIteration, OSError) as fault:
        error = {"type": type(fault).__name__, "message": str(fault)}
        result["errors"].append(error)
        result["first_error"] = error
    return result

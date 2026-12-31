"""Independent, saved-only E45 qualification audit over lossless ordinal files.

Manufactured forces are confined to qualification.  SI, SSB/J2000 and TDB
seconds since J2000 apply; neither physical accuracy nor mission closure follows.
"""
from __future__ import annotations

from fractions import Fraction
import gzip
import hashlib
import json
import math
from pathlib import Path
import struct

from .audit import _projection, _scalar, _snapshot, audit_capture
from .ignition_audit import audit_arc, audit_budget, audit_endpoint, compact, compare, scope
from .ignition_contract import PROFILE_IDS, validate_plan, validate_segment
from .ladder_arithmetic import source_domain
from .ladder_controls_audit import _backend_arguments, _epochs, _outside, _view
from .terminal_audit import _control_backend, audit_terminal
from ..research_e31.tnw_refusal_contract import encode, is_sha256
from ..research_e36.trial import CaseData, digest
from ..research_e37 import verify
from ..research_e37.inputs import require

CLOCK_METHOD = "e45-constant-seven-clock-control-v1"


def audit_primitive(item: CaseData, *, kind: str, ordinal: int, segment: CaseData | None,
                    outside: CaseData | None, profile: str, frozen: CaseData,
                    frozen_sha256: str, sources: CaseData, bridge: CaseData,
                    admitted_plan: CaseData | None = None) -> CaseData:
    """Reconstruct one primitive before the next dispatch; never execute native code."""
    require(kind in ("time", "zero-ode") and profile in PROFILE_IDS
            and type(ordinal) is int and ordinal >= 0, "E45 primitive scope invalid")
    require(type(item) is dict and item.get("kind") == kind and item.get("segment") == segment
            and item.get("input") == outside, "E45 primitive input/order differs")
    state = frozen["constant_state_hex"]
    identity = {"stage": "E45.2", "kind": CLOCK_METHOD, "frozen_inputs_sha256": frozen_sha256,
                "source_sha256": sources, "terminal_bridge_sha256": bridge["canonical_record_sha256"]}
    require(item["identity"] == identity, "E45 primitive identity differs")
    if segment is not None:
        if admitted_plan is None:
            validate_segment(segment)
        else:
            from .ignition_contract import validate_trial_segment

            validate_trial_segment(segment, admitted_plan)
        start, stop, index = segment["start_epoch_tdb_s_hex"], segment["end_epoch_tdb_s_hex"], segment["index"]
        name = f"{kind}-{segment['name']}"
        require(outside is None and (admitted_plan is not None or ordinal == index-1),
                "E45 primitive ordinal differs")
    else:
        require(type(outside) is dict and kind == "time" and ordinal == 0, "E45 missing outside input")
        previous = outside["predecessor_constructor"]
        start = float(Fraction(previous["full_hours"]*3600)
                      + Fraction(float.fromhex(previous["seconds_into_hour_hex"]))).hex()
        stop, index, name = outside["scheduled_hex"], None, outside["id"]
    expected_scope = {"arc": name, "arc_ordinal": ordinal, "incoming": state, "origin": [0.0.hex()]*3,
                      "boundary": "end", "metadata": {"index": ordinal, "segment_index": index,
                      "profile": profile, "start_epoch_tdb_s_hex": start, "end_epoch_tdb_s_hex": stop,
                      "method_id": CLOCK_METHOD, "kind": kind}}
    history = item["history"]
    require(type(history) is list and len(history) >= 2, "E45 primitive missing actual rows")
    prior: Fraction | None = None
    for row in history:
        require(type(row) is dict and set(row) == {"epoch_tdb_s_hex", "local_si_hex"}
                and row["local_si_hex"] == state, "E45 auxiliary state changed")
        epoch = Fraction(float.fromhex(row["epoch_tdb_s_hex"]))
        require(prior is None or epoch > prior, "E45 primitive actual row order differs")
        prior = epoch
    require(history[0]["epoch_tdb_s_hex"] == start, "E45 primitive start differs")
    _backend_arguments(item["backend"], frozen, state)
    complete, accepted = _epochs(item, expected_scope, identity, outside is not None)
    require(complete, "E45 primitive original witness incomplete")
    if outside is not None:
        return _outside(item, expected_scope, outside, complete, accepted)
    proof = audit_terminal(item["capsule"], expected_scope=expected_scope, expected_identity=identity,
        expected_history=[{"epoch": r["epoch_tdb_s_hex"], "vehicle": r["local_si_hex"]} for r in history],
        expected_epoch_witness=item["epoch_witness"], bridge_qualification=bridge)
    require(proof["artifact_valid"] is True and proof["capture_complete"] is True,
            "E45 primitive terminal custody incomplete")
    from .ignition_contract import profile_settings
    for side in ("before", "after"):
        require(item["capsule"]["settings"][side]["constructor"]["settings"]
                == profile_settings(profile, coast=True), "E45 primitive settings differ")
    _control_backend(item["backend"], frozen["qualification_backend"], state, item["capsule"])
    require(item["end_native"] == item["capsule"]["saved"]["terminal"]["native"],
            "E45 primitive actual endpoint alias differs")
    if kind == "time":
        require(item["capsule"]["saved"]["count"] == 2
                and item["known_predecessor"] == item["first_native"]
                == item["capsule"]["saved"]["predecessor"]["native"], "E45 known Time predecessor differs")
    else:
        require(item["known_predecessor"] is None, "E45 zero-ODE cannot claim hidden predecessor observation")
    assert segment is not None
    target = segment["target_native"]
    domain = source_domain(target, item["capsule"]["saved"]["predecessor"]["native"],
                           endpoint_kind=segment["endpoint_kind"])
    require(domain["artifact_valid"] is True and domain["domain_valid"] is True
            and accepted and proof["epoch_gate_passed"] is True
            and proof["source_sequence_consistent"] is True
            and proof["conditional_internal_attribution"] is True
            and item["original_error"] is None, "E45 primitive original/domain gate refused")
    for key in ("internal_difference", "scalar_step_hex", "step_time", "inplace_result", "saved_after_copy"):
        require(proof["witnesses"]["source_sequence"][key] == domain["model"][key],
                "E45 primitive source/endpoint reconstruction differs")
    return {"artifact_valid": True, "qualified": True, "capture_complete": True,
            "direct_internal_observation": False}


def _origin(item: CaseData, descriptor: CaseData, frozen: CaseData) -> None:
    require(type(item.get("slot")) is int and type(item.get("allow_transit_origin")) is bool
            and all(item.get(k) == descriptor[k] for k in ("slot", "allow_transit_origin", "id")),
            "E45 native origin challenge differs")
    slot, identifier = descriptor["slot"], descriptor["id"]
    origin = frozen["fixture"]["initial_state_si_hex"][:3]
    require(item["origin_position_m_hex"] == origin, "E45 origin input differs")
    before = _view(item["before"], "E45 origin before")
    state = origin+[0.0.hex()]*3
    require(before["state_si_hex"] == state
            and all(_scalar(before[k], k) is True for k in ("body_is_bound", "ephemeris_is_bound")),
            "E45 actual origin installation differs")
    if identifier == "default-slot3-refused":
        require(slot == 3 and descriptor["allow_transit_origin"] is False
                and item["events"] == ["install", "bind-refusal"] and item["binding"] is None
                and _scalar(item["returned"], "origin result") is None
                and item["original_error"]["type"] == "space_nav.errors.TrajectoryRefinementError"
                and "fixed origin binding requires logical coast index 1" in item["original_error"]["message"]
                and item["after"] == before,
                "E45 default origin3 refusal lost")
        return
    after = _view(item["after"], "E45 origin after")
    binding = {"name": f"AriadnaResearchOrigin{slot}", "index": slot, "origin_position_m_hex": origin,
        "frame_origin": "SSB", "frame_orientation": "J2000", "constant_state_si_hex": state,
        "lineage": "captured-at-installation-before-native-dispatch",
        "body_identity_checked": True, "ephemeris_identity_checked": True}
    require(item["events"] == ["install", "bind", identifier, "reuse-check"] and item["binding"] == binding,
            "E45 native origin binding/events differ")
    if identifier == "stable-native-wrapper-reuse":
        require(before == after and _scalar(item["returned"], "origin result") == binding["name"]
                and item["original_error"] is None, "E45 stable wrapper reuse failed")
    else:
        require(identifier in ("replaced-body", "replaced-ephemeris", "changed-constant-word")
                and _scalar(item["returned"], "origin result") is None, "E45 unknown origin mutation")
        for key in ("body_type", "ephemeris_type"):
            require(before[key] == after[key], "E45 native origin wrapper type changed")
        require(_scalar(after["body_is_bound"], "body identity") is (identifier != "replaced-body")
                and _scalar(after["ephemeris_is_bound"], "ephemeris identity") is (identifier != "replaced-ephemeris"),
                "E45 native origin replacement observations differ")
        expected = list(state)
        if identifier == "changed-constant-word":
            bits, = struct.unpack(">Q", struct.pack(">d", float.fromhex(state[0])))
            expected[0] = struct.unpack(">d", (bits+1).to_bytes(8, "big"))[0].hex()
        reason = {"replaced-body": "body was replaced", "replaced-ephemeris": "ephemeris was replaced",
                  "changed-constant-word": "constant state words changed"}[identifier]
        require(after["state_si_hex"] == expected
                and item["original_error"]["type"] == "space_nav.errors.TrajectoryRefinementError"
                and reason in item["original_error"]["message"], "E45 origin refusal/cause differs")


def _load(root: Path, manifest: CaseData, entry: CaseData, seen: set[str]) -> CaseData:
    name = entry["path"]
    require(type(name) is str and name not in seen and not Path(name).is_absolute()
            and ".." not in Path(name).parts and Path(name).as_posix() == name,
            "E45 reused/unsafe ordinal file")
    path = root/name
    require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve())
            and is_sha256(entry["sha256"]), "E45 ordinal is not a regular pinned file")
    raw = path.read_bytes()
    require(manifest["files"][name] == {"bytes": len(raw), "sha256": entry["sha256"]}
            and hashlib.sha256(raw).hexdigest() == entry["sha256"], "E45 ordinal bytes changed")
    expanded = gzip.decompress(raw) if name.endswith(".gz") else raw
    value = json.loads(expanded)
    require(type(value) is dict and encode(value) == expanded, "E45 noncanonical ordinal JSON")
    seen.add(name)
    return value


def _base(frozen: CaseData) -> CaseData:
    fixture, craft = frozen["fixture"], frozen["fixture"]["spacecraft"]
    return {"seed": {"candidate_id": fixture["candidate_id"], "initial_state_si_hex": fixture["initial_state_si_hex"],
        **{key+"_hex": craft[key]["binary64"] for key in (
            "initial_mass_kg", "dry_mass_kg", "isp_s")}, "thrust_n_hex": craft["max_thrust_n"]["binary64"]},
        "manifest": {"forces": {"collision": {"surfaces": [
            {"body": body, "guard_radius_m": float.fromhex(fixture["collision_radius_m_hex"])}
            for body in fixture["body_states_si_hex"]]}}}}


def _ballistic(arc: CaseData, frozen: CaseData) -> tuple[float, float]:
    start = Fraction(float.fromhex(arc["segment"]["start_epoch_tdb_s_hex"]))
    initial = [Fraction(float.fromhex(v)) for v in arc["entry"]]
    dr = dv = 0.0
    for row in arc["history"]:
        dt = Fraction(float.fromhex(row["epoch"]))-start
        expected = [float(initial[i]+initial[i+3]*dt) for i in range(3)]
        dr = max(dr, math.dist([float.fromhex(v) for v in row["vehicle"][:3]], expected))
        dv = max(dv, math.dist([float.fromhex(v) for v in row["vehicle"][3:6]], list(map(float, initial[3:6]))))
    tolerances = frozen["fixture"]["coast_analytic_tolerances"]
    require(dr <= tolerances["position_m"] and dv <= tolerances["velocity_m_s"],
            "E45 force-free actual segment violates independent uniform motion")
    return dr, dv


def _dependency(item: CaseData, frozen: CaseData, profile: str, index: int,
                arc: CaseData, witnesses: list[CaseData], capsule: CaseData) -> None:
    require(item["profile"] == profile and type(item["index"]) is int and item["index"] == index
            and item["constructor_outputs"] == frozen["fixture"]["environment_dependencies"]["outputs"],
            "E45 original TNW Moon6 constructor association differs")
    keys, rows = item["state_native_keys"], item["history"]
    require(type(keys) is list and type(rows) is list and len(keys) >= 2
            and len(keys) == len(rows) == item["state_history_count"] == len(arc["history"]),
            "E45 native Moon6/state output row counts differ")
    previous: Fraction | None = None
    for key, row, state in zip(keys, rows, arc["history"], strict=True):
        snapshot = _snapshot(key, "E45 native Moon6 key")
        require(row["native"] == key and row["state_si_hex"] == frozen["fixture"]["body_states_si_hex"]["Moon"]
                and _projection(snapshot).word == state["epoch"]
                and (previous is None or snapshot.total > previous), "E45 native Moon6 output words/order differ")
        previous = snapshot.total
    require(keys[0] == witnesses[0]["operands"]["actual"] == witnesses[1]["operands"]["actual"]
            and keys[-1] == witnesses[-1]["operands"]["actual"] == capsule["saved"]["terminal"]["native"]
            and keys[-2] == capsule["saved"]["predecessor"]["native"],
            "E45 original native dependency boundary/adjacent keys differ")


def _tnw(row: CaseData, burn: CaseData, frozen: CaseData, pin: str,
         trial: CaseData, profile: str, sources: CaseData, *,
         expected_first_error: CaseData | None = None) -> None:
    """Original startup attestation bound to the explicit manufactured seed digest."""
    custody = row["capture"]
    require(custody["status"] == "armed" and custody["first_error"] == expected_first_error
            and custody["sidecar_sha256"] is None and len(custody["admissions"]) == 1,
            "E45 original TNW startup attestation missing/refused")
    admission, = custody["admissions"]
    verify._admitted_frame(admission)
    binding = admission["binding"]
    require(admission["schema"] == "ariadna-e33-tnw-admission-v2"
            and admission["profile"] == profile and admission["arc"] == "departure-burn"
            and admission["candidate_id"] == frozen["fixture"]["candidate_id"]
            and admission["inputs_sha256"] == digest({"fixture": frozen["fixture"], "inputs_sha256": pin})
            and admission["command_sha256"] == digest(trial["controls_hex"])
            and admission["guidance_sha256"] == sources["src/space_nav/trajectory.py"]
            and admission["recorder_sha256"] == sources["src/space_nav/research_e33/tnw_capture.py"]
            and binding["qualification_sha256"] == pin
            and binding["epoch_tdb_s_hex"] == trial["epochs"][0]
            and binding["initial_ssb_si_hex"] == burn["entry"][:6]
            and binding["central_reference_si_hex"] == frozen["fixture"]["body_states_si_hex"]["Moon"],
            "E45 original TNW startup scope/command/frame differs")


def audit_controls(root: Path, manifest: CaseData, bundle: CaseData, expected: CaseData,
                   authority: CaseData) -> CaseData:
    """Audit complete full-volume qualification with one-pass ordinal access.

    All raw bytes must first pass ``saved_pack`` custody.  This routine also
    authenticates each referenced file and independently reconstructs its use.
    """
    result: CaseData = {"schema": "ariadna-e45-controlled-native-audit-v1", "artifact_valid": False,
        "qualified": False, "capture_complete": False, "plan_sha256": digest(bundle["plan"]),
        "manifest_sha256": digest(manifest), "controller_arcs": 0, "primitive_controls": 0,
        "origin_controls": 0, "maximum_ballistic_position_m": 0.0, "maximum_ballistic_velocity_m_s": 0.0,
        "maximum_profile_position_m": 0.0, "maximum_profile_velocity_m_s": 0.0,
        "maximum_profile_mass_kg": 0.0, "errors": [], "first_error": None,
        "physical_validation": False, "target_closure": False, "direct_internal_observation": False}
    try:
        plan = validate_plan(bundle["plan"])
        frozen, pin = bundle["native_control_inputs"], bundle["native_control_inputs_sha256"]
        sources = expected["inputs"]["sources"]
        require(manifest["schema"] == "ariadna-e45-controlled-native-pack-v1"
                and manifest["frozen_inputs_sha256"] == pin
                and manifest["plan_sha256"] == digest(plan)
                and manifest["source_sha256"] == sources
                and manifest["installed_sha256"] == bundle["native_control_installed_sha256"]
                and manifest["collector_source_sha256"] == expected["collector_source_sha256"],
                "E45 controlled authority/source/installed pins differ")
        require(frozen["qualification_only"] is True and frozen["retained_executed"] is False
                and frozen["plan_sha256"] == digest(plan), "E45 frozen qualification scope differs")
        require(authority["artifact_valid"] is True and authority["qualified"] is True
                and authority["direct_internal_observation"] is False, "E45 unqualified conditional numeric bridge")
        seen: set[str] = set()
        process = _load(root, manifest, {"path": "process.json",
                        "sha256": manifest["files"]["process.json"]["sha256"]}, seen)
        for field in ("attempted_native_arcs", "returned_native_arcs", "primitive_controls"):
            require(type(process[field]) is int, "E45 process attempt count type differs")
        require(process["attempted_native_arcs"] == process["returned_native_arcs"] == 8796
                and process["primitive_controls"] == 17590 and process["first_error"] is None
                and process["dependency_capture_errors"] == [] and "first-error.json" not in manifest["files"],
                "E45 controlled process failed or lacks exact attempt accounting")
        for field in ("elapsed_s", "cpu_s", "maximum_process_rss_to_date_bytes"):
            require(type(process[field]) in (int, float) and math.isfinite(process[field])
                    and process[field] >= 0, "E45 controlled resource metric invalid")
        primitive = iter(manifest["primitive_controls"])
        for profile in PROFILE_IDS:
            for kind in ("time", "zero-ode"):
                previous = None
                for ordinal, segment in enumerate(plan["segments"][1:]):
                    descriptor = next(primitive)
                    require(descriptor["kind"] == kind and descriptor["profile"] == profile
                            and type(descriptor["index"]) is int and descriptor["index"] == segment["index"],
                            "E45 primitive numeric plan order differs")
                    item = _load(root, manifest, descriptor, seen)
                    proof = audit_primitive(item, kind=kind, ordinal=ordinal, segment=segment, outside=None,
                        profile=profile, frozen=frozen, frozen_sha256=pin, sources=sources, bridge=authority)
                    require(proof["qualified"] is True and (previous is None or previous == item["first_native"]),
                            "E45 primitive exact native handoff differs")
                    previous = item["end_native"]
                    result["primitive_controls"] += 1
        for outside in frozen["outside_time_controls"]:
            descriptor = next(primitive)
            require(descriptor["kind"] == "time" and descriptor["profile"] == PROFILE_IDS[0]
                    and descriptor["index"] is None and descriptor["id"] == outside["id"],
                    "E45 expected-refusal primitive order differs")
            proof = audit_primitive(_load(root, manifest, descriptor, seen), kind="time", ordinal=0,
                segment=None, outside=outside, profile=PROFILE_IDS[0], frozen=frozen,
                frozen_sha256=pin, sources=sources, bridge=authority)
            require(proof["qualified"] is True, "E45 expected native refusal missing")
            result["primitive_controls"] += 1
        require(next(primitive, None) is None, "E45 extra primitive attempt")
        require(len(manifest["origin_controls"]) == len(frozen["origin_challenge_ids"]),
                "E45 native origin challenges missing")
        for descriptor, challenge in zip(manifest["origin_controls"], frozen["origin_challenge_ids"], strict=True):
            require(all(descriptor[k] == v for k, v in challenge.items()), "E45 origin challenge order differs")
            _origin(_load(root, manifest, descriptor, seen), challenge, frozen)
            result["origin_controls"] += 1
        base, references = _base(frozen), []
        require(len(manifest["profiles"]) == 2, "E45 missing fresh controller profiles")
        for profile, group in zip(PROFILE_IDS, manifest["profiles"], strict=True):
            identity = {"stage": "E45.2", "kind": frozen["fixture"]["model_id"], "profile": profile,
                "frozen_inputs_sha256": pin, "source_sha256": sources, "clock": bundle["clock"],
                "plan_sha256": digest(plan), "terminal_bridge_sha256": authority["canonical_record_sha256"]}
            require(group["profile"] == profile and group["identity"] == identity
                    and len(group["observations"]) == len(plan["segments"]), "E45 controller profile scope differs")
            row = group["controller_row"]
            require(row["status"] == "complete" and row["error"] is None and row["publication_errors"] == []
                    and row["attempted_arcs"] == len(plan["segments"]), "E45 controller did not complete")
            audit_budget(row, base, plan, len(plan["segments"]), len(plan["segments"]), len(plan["segments"]))
            previous, origins, burn = None, {}, None
            for segment, descriptor in zip(plan["segments"], group["observations"], strict=True):
                index = segment["index"]
                require(type(descriptor["index"]) is int and descriptor["index"] == index,
                        "E45 controller numeric ordinal differs")
                item = _load(root, manifest, descriptor, seen)
                require(item["profile"] == profile and item["identity"] == identity and item["segment"] == segment,
                        "E45 controlled observation identity differs")
                arc = item["arc"]
                audit_arc(arc, segment, base, profile, previous, origins)
                for sample in arc["history"]:
                    require(sample["positions"] == {body: state[:3] for body, state in
                            frozen["fixture"]["body_states_si_hex"].items()}
                            and sample["moon"] == frozen["fixture"]["body_states_si_hex"]["Moon"]
                            and sample["mars"] == frozen["fixture"]["body_states_si_hex"]["Mars"],
                            "E45 manufactured actual body readbacks differ")
                require(arc["attempted"] is True and arc["complete"] is True, "E45 incomplete native control arc")
                witnesses = item["epoch_witnesses"]
                require(type(witnesses) is list and len(witnesses) == 3, "E45 original epoch witnesses missing")
                for offset, (witness, kind, boundary) in enumerate(zip(witnesses,
                        ("native-start", "exact-receipt", "exact-receipt"), ("start", "start", "end"), strict=True)):
                    expected_scope = scope(segment, profile, arc, origins[segment["origin_slot"]], boundary)
                    verdict = audit_capture(witness, expected_scope=expected_scope, expected_identity=identity)
                    require(verdict["artifact_valid"] is True and verdict["epoch_gate_passed"] is True
                            and witness["capture"]["status"] == "complete" and witness["kind"] == kind
                            and type(witness["ordinal"]) is int and witness["ordinal"] == 3*index+offset,
                            "E45 original epoch verdict/order differs")
                proof = audit_endpoint(item["capsule"], segment=segment,
                    expected_scope=scope(segment, profile, arc, origins[segment["origin_slot"]], "end"),
                    expected_identity=identity, expected_history=arc["history"],
                    expected_epoch_witness=witnesses[-1], bridge_qualification=authority)
                require(proof["qualified_for_next_dispatch"] is True, "E45 original endpoint/domain gate refused")
                _dependency(item["native_dependency"], frozen, profile, index, arc, witnesses, item["capsule"])
                if index:
                    dr, dv = _ballistic(arc, frozen)
                    result["maximum_ballistic_position_m"] = max(result["maximum_ballistic_position_m"], dr)
                    result["maximum_ballistic_velocity_m_s"] = max(result["maximum_ballistic_velocity_m_s"], dv)
                else:
                    burn = arc
                if profile == PROFILE_IDS[0]:
                    references.append(list(arc["end"]))
                else:
                    difference = compare(arc["end"], references[index])
                    require(difference["passed"] is True, "E45 manufactured T2/T3 agreement refused")
                    for key in ("position_m", "velocity_m_s", "mass_kg"):
                        result[f"maximum_profile_{key}"] = max(result[f"maximum_profile_{key}"], difference[key])
                previous = compact(arc)
                result["controller_arcs"] += 1
            require(burn is not None, "E45 missing original burn")
            _tnw(row, burn, frozen, pin, bundle["trial"], profile, sources)
        result.update(artifact_valid=True, qualified=True, capture_complete=True)
    except (KeyError, TypeError, ValueError, OverflowError, StopIteration, OSError) as fault:
        error = {"type": type(fault).__name__, "message": str(fault)}
        result["errors"].append(error)
        result["first_error"] = error
    return result

"""Independent saved-only audit of E44's nonphysical native clock controls.

Epochs are TDB seconds since J2000; auxiliary coordinates have no physical
meaning. Source reconstruction, original gate outcomes and the conditional
saved-key bridge remain separate. This module imports no scientific runtime.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any, Mapping
import struct

from .audit import (
    CaptureAuditError, _CLOCK, _error, _json_value, _map, _normalize,
    _same_json, _scalar, _snapshot, _word, audit_capture,
)
from .ladder_arithmetic import source_domain
from .ladder_contract import (
    DESIGN_SHA256, PROFILE_IDS, TRIAL_SHA256, CheckpointContractError,
    profile_settings, validate_segment,
)
from .terminal_audit import (
    _BACKEND_PATHS, _control_backend, _digest, _qualification_backend, _same_split,
    _sha, _words, audit_terminal, source_sequence,
)

INPUTS_PATH = "docs/adr/experiments/0450-checkpoint-controlled-inputs-v3.json"
INPUTS_SHA256 = "84688bee159fc9ba83f6850a92559a421bcc17302e9842a6bc9b342588fd0d67"
_PRIOR_EXECUTED_SHA256 = "bac75ea3e1017b66d8d7463915f552730697302d6aeb519dc89d24bf3dc949f7"
METHOD_ID = "e44-constant-seven-clock-control-v1"
_SCHEMA = "ariadna-e44-native-controls-v1"
_ORIGIN_IDS = ("stable-native-wrapper-reuse", "replaced-body", "replaced-ephemeris", "changed-constant-word")
_CONTROL_KEYS = {"segment", "input", "kind", "identity", "capsule", "epoch_witness", "epoch_witnesses",
                 "history", "first_native", "end_native", "known_predecessor", "backend", "original_error"}
_SOURCE_PATHS = {f"src/space_nav/research_native_epoch/{name}.py" for name in (
    "audit", "capture", "terminal", "terminal_audit", "ladder_contract", "ladder_arithmetic", "ladder_controls_audit")}
_SOURCE_PATHS |= {"src/space_nav/research_propagation.py", "src/space_nav/trajectory.py",
                  "src/space_nav/research_e37/flight.py"}
_DEPENDENCY_PATHS = {
    "include/tudat/astro/ephemerides/aeordynamicAngleRotationalEphemeris.h",
    "include/tudat/astro/ephemerides/directionBasedRotationalEphemeris.h",
    "include/tudat/astro/propagators/environmentUpdateTypes.h",
    "include/tudat/simulation/environment_setup/createRotationModel.h",
    "include/tudat/simulation/propagation_setup/propagationOutput.h",
    "include/tudat/simulation/propagation_setup/propagationOutputSettings.h",
    "lib/python3.12/site-packages/tudatpy/dynamics/environment_setup/rotation_model/expose_rotation_model.cpp",
    "lib/python3.12/site-packages/tudatpy/dynamics/propagation_setup/dependent_variable/expose_dependent_variable.cpp",
}
_ZERO = "0x0.0p+0"


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise CaptureAuditError(f"E44 controls: {message}")


def _pins(value: Any, expected: Mapping[str, str], field: str) -> dict[str, Any]:
    pins = _map(value, field)
    _need(bool(pins) and _same_json(pins, dict(expected)), f"{field} differs from fresh authority")
    for path, digest in pins.items():
        _need(type(path) is str and bool(path), f"{field}: invalid path")
        _sha(digest, f"{field}.{path}")
    return pins


def _inputs(value: Any, pin: str, installed: dict[str, Any]) -> dict[str, Any]:
    frozen = _map(value, "expected_inputs")
    _need(pin == INPUTS_SHA256 and frozen.get("schema") == "ariadna-e44-frozen-checkpoint-controls-v1",
          "only the final frozen E44 controls can authorize qualification")
    _need(frozen.get("qualification_only") is True and frozen.get("retained_executed") is False
          and frozen.get("design_sha256") == DESIGN_SHA256 and frozen.get("trial_sha256") == TRIAL_SHA256
          and frozen.get("supersedes_unexecuted_draft_sha256") ==
          "8bec76c5d74149d3b0b7da785e4c268d5c8b9ec663b4b17a0c19c266e16dc297",
          "frozen method identity/qualification scope differs")
    _need(frozen.get("supersedes_executed_inputs_sha256") == _PRIOR_EXECUTED_SHA256,
          "executed V2 input ancestry differs")
    dependencies = _map(frozen.get("installed_dependency_sha256"), "installed_dependency_sha256", _DEPENDENCY_PATHS)
    for path, digest in dependencies.items():
        _need(_sha(digest, f"installed_dependency_sha256.{path}") == installed.get(path),
              f"fresh native dependency pin differs: {path}")
    fixture = _map(frozen.get("fixture"), "fixture")
    expected_dependencies = {
        "scope": "full-controller-only", "factory": "multitype.output_variables",
        "outputs": [{"factory": name, "body": "Moon", "relative_body": "SSB"}
                    for name in ("relative_position", "relative_velocity")],
        "purpose": "declare-Moon-current-Cartesian-state-for-original-TNW-callback", "force_change": False}
    _need(_same_json(fixture.get("environment_dependencies"), expected_dependencies),
          "frozen construction-time Moon dependency declaration differs")
    _need(_same_json(fixture.get("forces"), {
        "burn": "thrust_from_engine:departure-main", "coast": "empty-acceleration-models",
        "gravity": False, "srp": False, "relativity": False,
        "tnw": "original-shared-engine-and-startup-attestation",
        "mass": "original-from-thrust-burn-and-zero-rate-coast"}),
        "native dependency declaration must preserve the fixture force inventory")
    state = _words(frozen.get("constant_state_hex"), "constant_state_hex")
    _need(state == [v.hex() for v in (1.0, -2.0, 3.0, -4.0, 5.0, -6.0, 2000.0)],
          "frozen auxiliary coordinates differ")
    segments = frozen.get("constant_controls")
    _need(type(segments) is list and len(segments) == 24, "frozen coast schedule is incomplete")
    for index, segment in enumerate(segments, 1):
        _need(validate_segment(segment)["index"] == index, "frozen coast order differs")
    _need(_same_json(frozen.get("origin_challenge_ids"), list(_ORIGIN_IDS)), "frozen origin challenge order differs")
    _qualification_backend(frozen.get("qualification_backend"), installed)
    outside = frozen.get("outside_time_controls")
    _need(type(outside) is list and len(outside) == 2, "frozen negative controls are incomplete")
    expected = (("tiny-positive-hour", 2.0**-42, 3600.0), ("odd-final-word", 2.0**-53, 1.0 + 2.0**-52))
    for control, (identifier, previous, stop) in zip(outside, expected, strict=True):
        _need(_same_json(control, {"id": identifier, "expected_refusal": "ValueError",
              "predecessor_constructor": {"full_hours": 0, "seconds_into_hour_hex": previous.hex()},
              "scheduled_hex": stop.hex()}), "frozen counterexample words differ")
    return frozen


def _scope(kind: str, ordinal: int, state: list[str], segment: dict[str, Any] | None,
           outside: dict[str, Any] | None) -> dict[str, Any]:
    if segment is not None:
        name, start, stop, index = (f"{kind}-{segment['name']}", segment["start_epoch_tdb_s_hex"],
                                    segment["end_epoch_tdb_s_hex"], segment["index"])
    else:
        assert outside is not None
        name, index = outside["id"], None
        previous = outside["predecessor_constructor"]
        start = float(Fraction(previous["full_hours"] * 3600) +
                      _word(previous["seconds_into_hour_hex"], "outside predecessor").exact).hex()
        stop = outside["scheduled_hex"]
    return {"arc": name, "arc_ordinal": ordinal, "incoming": state, "origin": [_ZERO] * 3,
            "boundary": "end", "metadata": {"index": ordinal, "segment_index": index, "profile": PROFILE_IDS[0],
            "start_epoch_tdb_s_hex": start, "end_epoch_tdb_s_hex": stop, "method_id": METHOD_ID, "kind": kind}}


def _epochs(item: dict[str, Any], scope: dict[str, Any], identity: dict[str, Any],
            outside: bool) -> tuple[bool, bool]:
    checks = item["epoch_witnesses"]
    _need(type(checks) is list and len(checks) == 3, "all three original epoch gates must be retained")
    complete, accepted = True, True
    for index, (check, kind, boundary) in enumerate(zip(checks,
            ("native-start", "exact-receipt", "exact-receipt"), ("start", "start", "end"), strict=True)):
        expected = scope | {"boundary": boundary}
        verdict = audit_capture(check, expected_scope=expected, expected_identity=identity)
        _need(verdict["artifact_valid"] is True, "invalid original epoch witness")
        _need(check["kind"] == kind and type(check["ordinal"]) is int
              and check["ordinal"] == 3 * scope["arc_ordinal"] + index, "original epoch order differs")
        complete = complete and check["capture"]["status"] == "complete"
        accepted = accepted and verdict["epoch_gate_passed"] is True
        if check["capture"]["status"] == "complete":
            _need(check["verdict"] == ("refused" if outside and index == 2 else "passed"),
                  "unexpected original epoch gate outcome")
    _need(_same_json(item["epoch_witness"], checks[-1]), "end witness alias differs")
    if complete:
        _need(_same_json(item["first_native"], checks[0]["operands"]["actual"])
              and _same_json(item["first_native"], checks[1]["operands"]["actual"])
              and _same_json(item["end_native"], checks[2]["operands"]["actual"]),
              "retained key differs from original gate operand")
    return complete, accepted


def _backend_arguments(value: Any, frozen: dict[str, Any], state: list[str]) -> None:
    item = _map(value, "control.backend", {"kind", "factory", "settings_type", "auxiliary_names",
        "mass_rate_models", "initial_state_hex", "set_integrated_result", "clear_numerical_solution",
        "native_names_and_rates_readback", "source_sha256"})
    backend = frozen["qualification_backend"]
    expected = {"kind": backend["argument_receipt_kind"], "factory": backend["factory"],
        "settings_type": backend["native_settings_type"], "auxiliary_names": backend["auxiliary_names"],
        "mass_rate_models": {}, "initial_state_hex": state, "set_integrated_result": False,
        "clear_numerical_solution": False, "native_names_and_rates_readback": "unavailable",
        "source_sha256": backend["source_sha256"]}
    _need(_same_json(item, expected), "actual auxiliary backend arguments/getter words/processing flags differ")


def _outside(item: dict[str, Any], scope: dict[str, Any], outside: dict[str, Any],
             complete: bool, accepted: bool) -> dict[str, Any]:
    _need(item["capsule"] is None, "outside Time control must not claim a terminal/internal replay capsule")
    first, end = _snapshot(item["first_native"], "outside first"), _snapshot(item["end_native"], "outside end")
    _need(_same_json(item["known_predecessor"], item["first_native"])
          and len(item["history"]) == 2, "outside Time control lacks known constructed predecessor/history")
    previous = outside["predecessor_constructor"]
    _need(first.periods == previous["full_hours"] and first.seconds.word == previous["seconds_into_hour_hex"],
          "outside native predecessor differs from frozen constructor")
    model = source_sequence(outside["scheduled_hex"], item["known_predecessor"])
    observed = model["saved_after_copy"]
    _need(end.periods == observed["full_periods"] and end.seconds.word == observed["seconds_into_period_hex"],
          "outside observed native result differs from independent source arithmetic")
    _need(item["history"][-1]["epoch_tdb_s_hex"] == item["epoch_witness"]["results"]["projected"]["hex"],
          "outside history endpoint differs from original projection")
    target = _normalize(0, _word(outside["scheduled_hex"], "outside target"))
    target_input = {"full_periods": target.periods, "seconds_into_period_hex": target.seconds.word}
    domain = source_domain(target_input, item["known_predecessor"], endpoint_kind=(
        "exact-hour" if outside["id"] == "tiny-positive-hour" else "final-same-hour-even"))
    _need(domain["artifact_valid"] is True and domain["domain_valid"] is False
          and domain["modeled_endpoint_matches_target"] is False, "outside counterexample/domain differs")
    error = _error(item["original_error"], "outside original_error")
    _need(not accepted and _same_json(error, item["epoch_witness"]["original_error"])
          and error == {"type": "builtins.ValueError",
                        "message": "actual native boundary differs from the scheduled constructor"},
          "outside control lost the original first refusal")
    return {"kind": "time", "ordinal": 0, "artifact_valid": True, "capture_complete": complete,
            "qualified": complete, "epoch_gate_passed": False, "domain": domain,
            "source_sequence": model, "original_error": error, "direct_internal_observation": False,
            "terminal_capsule_requested": False, "known_constructed_predecessor": True}


def _control(value: Any, kind: str, ordinal: int, frozen: dict[str, Any], sources: dict[str, Any],
             bridge: Mapping[str, Any], segment: dict[str, Any] | None = None,
             outside: dict[str, Any] | None = None) -> dict[str, Any]:
    item = _map(value, "control", _CONTROL_KEYS)
    _need(item["kind"] == kind and _same_json(item["segment"], segment)
          and _same_json(item["input"], outside), "control order/kind/frozen input differs")
    state = frozen["constant_state_hex"]
    scope = _scope(kind, ordinal, state, segment, outside)
    identity = _map(item["identity"], "control.identity")
    expected_identity = {"stage": "E44.2", "kind": METHOD_ID, "frozen_inputs_sha256": INPUTS_SHA256,
                         "source_sha256": sources, "terminal_bridge_sha256": bridge["canonical_record_sha256"]}
    _need(_same_json(identity, expected_identity), "control executable/phase/input/numeric bridge identity differs")
    history = item["history"]
    _need(type(history) is list and len(history) >= 2, "constant native history is missing")
    mapped = []
    for row in history:
        row = _map(row, "control.history", {"epoch_tdb_s_hex", "local_si_hex"})
        _word(row["epoch_tdb_s_hex"], "control.history.epoch")
        _need(_same_json(_words(row["local_si_hex"], "control.history.local_si_hex"), state),
              "one of the seven auxiliary coordinates changed")
        mapped.append({"epoch": row["epoch_tdb_s_hex"], "vehicle": row["local_si_hex"]})
    _need(history[0]["epoch_tdb_s_hex"] == scope["metadata"]["start_epoch_tdb_s_hex"],
          "native history did not start at the frozen constructor")
    _backend_arguments(item["backend"], frozen, state)
    complete, accepted = _epochs(item, scope, identity, outside is not None)
    if outside is not None:
        return _outside(item, scope, outside, complete, accepted)
    audited = audit_terminal(item["capsule"], expected_scope=scope, expected_identity=identity,
                             expected_history=mapped, expected_epoch_witness=item["epoch_witness"],
                             bridge_qualification=bridge)
    _need(audited["artifact_valid"] is True, "invalid terminal control capsule")
    complete = complete and audited["capture_complete"] is True
    if not complete:
        return {"kind": kind, "ordinal": ordinal, "artifact_valid": True, "capture_complete": False,
                "qualified": False, "first_error": audited["first_error"], "terminal_audit": audited}
    capsule = item["capsule"]
    _control_backend(item["backend"], frozen["qualification_backend"], state, capsule)
    for side in ("before", "after"):
        _need(_same_json(capsule["settings"][side]["constructor"]["settings"], profile_settings("T2", coast=True)),
              "native constructor changed original T2 coast settings")
    first, end = _snapshot(item["first_native"], "first_native"), _snapshot(item["end_native"], "end_native")
    _need(first.total == _word(scope["metadata"]["start_epoch_tdb_s_hex"], "start").exact
          and first.total < end.total, "native start/order differs")
    _need(_same_json(item["end_native"], capsule["saved"]["terminal"]["native"]),
          "terminal saved key differs from original actual endpoint")
    if kind == "time":
        known = _snapshot(item["known_predecessor"], "known_predecessor")
        observed = _snapshot(capsule["saved"]["predecessor"]["native"], "saved_predecessor")
        _need(capsule["saved"]["count"] == 2 and _same_split(first, known) and _same_split(known, observed)
              and _same_json(item["known_predecessor"], item["first_native"]),
              "Time control lacks its exact known constructed predecessor")
    else:
        _need(item["known_predecessor"] is None, "full native zero-ODE predecessor is not directly observed internal state")
    model = audited["witnesses"]["source_sequence"]
    _need(audited["source_sequence_consistent"] is True and audited["clone_replay_valid"] is True
          and audited["conditional_internal_attribution"] is True, "control is source/copy/bridge inconsistent")
    target = _normalize(0, _word(scope["metadata"]["end_epoch_tdb_s_hex"], "stop"))
    target_input = {"full_periods": target.periods, "seconds_into_period_hex": target.seconds.word}
    assert segment is not None
    endpoint_kind = segment["endpoint_kind"]
    domain = source_domain(target_input, capsule["saved"]["predecessor"]["native"], endpoint_kind=endpoint_kind)
    _need(domain["artifact_valid"] is True and domain["domain_valid"] is (outside is None),
          "restricted endpoint domain/counterexample differs")
    error = item["original_error"]
    _need(accepted and audited["epoch_gate_passed"] is True and error is None,
          "in-domain original gate refused")
    return {"kind": kind, "ordinal": ordinal, "artifact_valid": True, "capture_complete": True,
            "qualified": True, "epoch_gate_passed": audited["epoch_gate_passed"], "domain": domain,
            "source_sequence": model, "direct_internal_observation": False,
            "first_error": error, "terminal_audit": audited}


def _view(value: Any, field: str) -> dict[str, Any]:
    item = _map(value, field, {"body_type", "ephemeris_type", "global_frame_origin", "global_frame_orientation",
                              "frame_origin", "frame_orientation", "state_si_hex", "body_is_bound", "ephemeris_is_bound"})
    _need(type(item["body_type"]) is str and item["body_type"].startswith("tudatpy.")
          and item["body_type"].endswith(".Body") and type(item["ephemeris_type"]) is str
          and item["ephemeris_type"].startswith("tudatpy.") and item["ephemeris_type"].endswith(".ConstantEphemeris"),
          f"{field}: missing actual installed native wrapper types")
    _need(item["global_frame_origin"] == item["frame_origin"] == "SSB"
          and item["global_frame_orientation"] == item["frame_orientation"] == "J2000", f"{field}: frame differs")
    _need(type(item["state_si_hex"]) is list and len(item["state_si_hex"]) == 6, f"{field}: missing state readback")
    for word in item["state_si_hex"]:
        _word(word, field)
    for key in ("body_is_bound", "ephemeris_is_bound"):
        _need(type(_scalar(item[key], f"{field}.{key}")) is bool, f"{field}: identity result not bool")
    return item


def _origin(value: Any, identifier: str, frozen: dict[str, Any]) -> dict[str, Any]:
    item = _map(value, "origin_challenge", {"id", "origin_position_m_hex", "events", "before", "after",
                                          "binding", "returned", "original_error"})
    origin = frozen["fixture"]["initial_state_si_hex"][:3]
    _need(item["id"] == identifier and _same_json(item["origin_position_m_hex"], origin)
          and item["events"] == ["install", "bind", identifier, "reuse-check"], "origin challenge input/order differs")
    before, after = _view(item["before"], "before"), _view(item["after"], "after")
    _need(all(before[key] == after[key] for key in ("body_type", "ephemeris_type")),
          "native origin wrapper types changed across the challenge")
    state = origin + [_ZERO] * 3
    _need(before["state_si_hex"] == state and all(_scalar(before[k], k) is True for k in (
        "body_is_bound", "ephemeris_is_bound")), "origin installation readback/identity differs")
    binding = {"name": "AriadnaResearchOrigin1", "index": 1, "origin_position_m_hex": origin,
               "frame_origin": "SSB", "frame_orientation": "J2000", "constant_state_si_hex": state,
               "lineage": "captured-at-installation-before-native-dispatch",
               "body_identity_checked": True, "ephemeris_identity_checked": True}
    _need(_same_json(item["binding"], binding), "source-bound origin installation receipt differs")
    body, ephemeris = (_scalar(after[key], key) for key in ("body_is_bound", "ephemeris_is_bound"))
    returned = _scalar(item["returned"], "origin returned")
    error = item["original_error"]
    if identifier == _ORIGIN_IDS[0]:
        _need(body is True and ephemeris is True and _same_json(before, after)
              and returned == "AriadnaResearchOrigin1" and type(returned) is str and error is None,
              "native wrapper reuse/readback did not remain identical")
    else:
        _error(error, "origin original_error")
        _need(returned is None, "refused origin helper returned a value")
        expected_body, expected_ephemeris = identifier != "replaced-body", identifier != "replaced-ephemeris"
        _need(body is expected_body and ephemeris is expected_ephemeris, "origin challenge native identities differ")
        expected_state = list(state)
        if identifier == "changed-constant-word":
            bits = int.from_bytes(struct.pack(">d", float.fromhex(state[0])), "big")
            _need(_word(state[0], "origin x").exact > 0, "origin mutation requires positive frozen x")
            expected_state[0] = struct.unpack(">d", (bits + 1).to_bytes(8, "big"))[0].hex()
        _need(after["state_si_hex"] == expected_state, "origin challenge readback/mutation differs")
        reason = {"replaced-body": "body was replaced", "replaced-ephemeris": "ephemeris was replaced",
                  "changed-constant-word": "constant state words changed"}[identifier]
        _need(reason in error["message"] and error["type"] == "space_nav.errors.TrajectoryRefinementError",
              "original helper refusal/cause differs")
    return {"id": identifier, "qualified": True, "original_error": error,
            "native_wrapper_observations_only": True}


def audit_controls(record: Any, *, expected_inputs: Mapping[str, Any], expected_inputs_sha256: str,
                   expected_source_sha256: Mapping[str, str], expected_installed_sha256: Mapping[str, str],
                   bridge_qualification: Mapping[str, Any]) -> dict[str, Any]:
    """Audit fresh, frozen nonphysical control evidence without native execution.

    Callers authenticate the expected manifest/source/binary pins independently.
    Old E43 bridge evidence supplies only the explicit numeric copy-domain oracle;
    it does not supply E44 execution authority or directly observe hidden C++ state.
    """
    report: dict[str, Any] = {"schema": "ariadna-e44-native-controls-audit-v1", "artifact_valid": False,
        "qualified": False, "capture_complete": False, "canonical_record_sha256": None,
        "inputs_sha256": None, "time_controls": [], "zero_ode_controls": [], "outside_time_controls": [],
        "origin_challenges": [], "first_error": None, "errors": [], "direct_internal_observation": False,
        "target_closure": False, "physical_validation": False}
    try:
        _json_value(record, "record")
        item = _map(record, "record", {"schema", "inputs_sha256", "source_sha256", "installed_sha256",
            "time_controls", "zero_ode_controls", "outside_time_controls", "origin_challenges"})
        report["canonical_record_sha256"] = _digest(item)
        _need(item["schema"] == _SCHEMA and _sha(item["inputs_sha256"], "inputs_sha256") == expected_inputs_sha256,
              "fresh input authority differs")
        sources = _pins(item["source_sha256"], expected_source_sha256, "source_sha256")
        _need(_SOURCE_PATHS <= set(sources), "missing maintained collector/helper/auditor source pins")
        installed = _pins(item["installed_sha256"], expected_installed_sha256, "installed_sha256")
        _need(_BACKEND_PATHS <= set(installed) and installed.get("lib/python3.12/site-packages/tudatpy/kernel.so")
              == _CLOCK["kernel_sha256"] and installed.get("include/tudat/basics/timeType.h") == _CLOCK["time_header_sha256"],
              "incomplete or incompatible native backend pins")
        _json_value(dict(expected_inputs), "expected_inputs")
        frozen = _inputs(expected_inputs, expected_inputs_sha256, installed)
        bridge = _map(dict(bridge_qualification), "bridge_qualification")
        _need(bridge.get("schema") == "ariadna-native-terminal-bridge-audit-v1"
              and bridge.get("artifact_valid") is True and bridge.get("qualified") is True
              and bridge.get("direct_internal_observation") is False, "unqualified numeric bridge")
        _sha(bridge.get("canonical_record_sha256"), "bridge canonical_record_sha256")
        complete = True
        for key, kind in (("time_controls", "time"), ("zero_ode_controls", "zero-ode")):
            controls = item[key]
            _need(type(controls) is list and len(controls) == 24, f"{key}: missing fixed coast controls")
            previous = None
            for ordinal, (value, segment) in enumerate(zip(controls, frozen["constant_controls"], strict=True)):
                verdict = _control(value, kind, ordinal, frozen, sources, bridge, segment=segment)
                report[key].append(verdict)
                complete = complete and verdict["capture_complete"]
                if previous is not None and verdict["capture_complete"]:
                    _need(_same_json(previous, value["first_native"]), "constant ladder native handoff differs")
                previous = value["end_native"]
        controls = item["outside_time_controls"]
        _need(type(controls) is list and len(controls) == 2, "missing expected-refusal Time controls")
        for value, outside in zip(controls, frozen["outside_time_controls"], strict=True):
            verdict = _control(value, "time", 0, frozen, sources, bridge, outside=outside)
            report["outside_time_controls"].append(verdict)
            complete = complete and verdict["capture_complete"]
        _need(type(item["origin_challenges"]) is list and len(item["origin_challenges"]) == len(_ORIGIN_IDS),
              "missing native origin challenges")
        for value, identifier in zip(item["origin_challenges"], _ORIGIN_IDS, strict=True):
            report["origin_challenges"].append(_origin(value, identifier, frozen))
        qualified = complete and all(v["qualified"] for key in (
            "time_controls", "zero_ode_controls", "outside_time_controls", "origin_challenges") for v in report[key])
        report.update(artifact_valid=True, qualified=qualified, capture_complete=complete,
                      inputs_sha256=expected_inputs_sha256)
        if not qualified:
            report["first_error"] = {"type": "IncompleteNativeControls", "message": "retained incomplete control cannot qualify"}
    except (CaptureAuditError, CheckpointContractError, KeyError, TypeError, ValueError, OverflowError) as fault:
        detail = {"type": "CheckpointControlsAuditError", "message": str(fault)}
        report["errors"].append(detail)
        report["first_error"] = detail
    return report

"""Independent scalar-only audit of the pinned native terminal-time sequence.

All modeled values are TDB seconds since J2000.  No modeled intermediate is
an observed integrator member.  Saved-key identity is conditional on a separate
controlled qualification, and never changes the original epoch gate.
"""

from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from math import isfinite
from typing import Any, Mapping, Sequence

from .audit import (
    CaptureAuditError, _Binary64, _CLOCK, _Split, _difference, _equal, _error,
    _integer, _json_value, _map, _normalize, _partial_scalar, _require, _round,
    _same_json, _scalar, _scope, _snapshot, _split_record, _subtract, _word,
    audit_capture,
)


_CAPSULE = "ariadna-native-terminal-capsule-v1"
_BRIDGE = "ariadna-native-terminal-bridge-v1"
_BRIDGE_AUDIT = "ariadna-native-terminal-bridge-audit-v1"

_SAVED_KEYS = {"count", "direction", "order", "ordinals", "adjacent", "terminal_is_epoch_actual",
               "predecessor", "terminal", "ordered_local_rows", "ordered_local_rows_sha256",
               "ordered_ssb_rows_sha256"}
_REPLAY_KEYS = {"kind", "subtraction_kind", "scheduled", "subtraction", "scalar_step", "step_time",
                "clone_before", "returned", "returned_native", "return_is_clone", "clone_after",
                "saved_predecessor_after", "saved_terminal_after"}
_INSTALLED_PATHS = {
    "include/tudat/astro/propagators/integrateEquations.h", "include/tudat/basics/timeType.h",
    "include/tudat/basics/tudatTypeTraits.h", "include/tudat/math/basic/basicMathematicsFunctions.h",
    "include/tudat/math/integrators/rungeKuttaVariableStepSizeIntegrator.h",
    "include/tudat/simulation/propagation_setup/propagationProcessingSettings.h",
    "include/tudat/simulation/propagation_setup/propagationTermination.h", "include/tudatpy/scalarTypes.h",
    "lib/python3.12/site-packages/tudatpy/astro/time_representation/expose_time_representation.cpp",
    "lib/python3.12/site-packages/tudatpy/dynamics/propagation_setup/propagator/expose_propagator.cpp",
    "lib/python3.12/site-packages/tudatpy/dynamics/simulator/expose_simulator.cpp",
    "lib/python3.12/site-packages/tudatpy/kernel.so",
    "lib/python3.12/site-packages/tudatpy/dynamics/propagation_setup/integrator/expose_integrator.cpp",
    "lib/python3.12/site-packages/tudatpy/math/numerical_integrators/expose_numerical_integrators.cpp",
}

_BACKEND_PATHS = {
    "include/tudat/astro/propagators/bodyMassStateDerivative.h",
    "include/tudat/astro/propagators/dynamicsStateDerivativeModel.h",
    "include/tudat/astro/propagators/integrateEquations.h",
    "include/tudat/basics/timeType.h",
    "include/tudat/math/integrators/rungeKuttaVariableStepSizeIntegrator.h",
    "include/tudat/simulation/environment_setup/body.h",
    "include/tudat/simulation/environment_setup/createBodies.h",
    "include/tudat/simulation/estimation_setup/createNumericalSimulator.h",
    "include/tudat/simulation/propagation_setup/createEnvironmentUpdater.h",
    "include/tudat/simulation/propagation_setup/createStateDerivativeModel.h",
    "include/tudat/simulation/propagation_setup/dynamicsSimulator.h",
    "include/tudat/simulation/propagation_setup/environmentUpdater.h",
    "include/tudat/simulation/propagation_setup/propagationProcessingSettings.h",
    "include/tudat/simulation/propagation_setup/propagationSettings.h",
    "include/tudat/simulation/propagation_setup/setNumericallyIntegratedStates.h",
    "include/tudatpy/scalarTypes.h",
    "lib/python3.12/site-packages/tudatpy/dynamics/environment/expose_environment.cpp",
    "lib/python3.12/site-packages/tudatpy/dynamics/environment_setup/expose_environment_setup.cpp",
    "lib/python3.12/site-packages/tudatpy/dynamics/propagation_setup/propagator/expose_propagator.cpp",
}
_INSTALLED_PATHS |= _BACKEND_PATHS


def _digest(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def _sha(value: Any, field: str) -> str:
    _require(type(value) is str and len(value) == 64
             and all(char in "0123456789abcdef" for char in value), f"{field}: invalid SHA256")
    return value


def _add(left: _Binary64, right: _Binary64) -> _Binary64:
    return _round(left.exact + right.exact,
                  negative_zero=left.negative_zero and right.negative_zero)


def _fused_projection(value: _Split) -> _Binary64:
    # The pinned arm64 terminal branch uses fmadd: exactly one rounding.
    return _round(Fraction(value.periods * 3600) + value.seconds.exact,
                  negative_zero=False)


def _internal_difference(left: _Split, right: _Split) -> _Split:
    """One C++ Time constructor, with no Python operator return-copy."""
    return _normalize(_integer(left.periods - right.periods, "difference periods"),
                      _subtract(left.seconds, right.seconds))


def _inplace(left: _Split, step: _Split) -> _Split:
    return _normalize(_integer(left.periods + step.periods, "addition periods"),
                      _add(left.seconds, step.seconds))


def _same_split(left: _Split, right: _Split) -> bool:
    return left.periods == right.periods and left.seconds.word == right.seconds.word


def _components(value: Any, field: str) -> _Split:
    """Read oracle input components without asserting a native observation."""
    item = _map(value, field)
    if item.get("status") == "exact":
        return _snapshot(item, field)
    _require(set(item) in ({"full_periods", "seconds_into_period_hex"},
                           {"full_periods", "seconds_into_period_hex", "total_s_rational"}),
             f"{field}: invalid component input")
    result = _Split(_integer(item["full_periods"], f"{field}.full_periods"),
                    _word(item["seconds_into_period_hex"], f"{field}.seconds"))
    _require(0 <= result.seconds.exact < 3600, f"{field}: input is not normalized")
    if "total_s_rational" in item:
        _require(item["total_s_rational"] == str(result.total), f"{field}: altered rational total")
    return result


def source_sequence(scheduled_hex: str, predecessor: Mapping[str, Any]) -> dict[str, Any]:
    """Model the pinned terminal branch with exact rational binary64 rounding.

    ``predecessor`` is an exact native snapshot or normalized component pair.
    Internal subtraction constructs once; scalarization is one fused rounding;
    scalar += constructs one step Time, adds its components and normalizes once.
    A subsequent returned/saved Time copy is shown separately, not silently
    folded into the in-place result.  Inputs are never changed.
    """
    scheduled_word = _word(scheduled_hex, "scheduled_hex")
    _require(abs(scheduled_word.exact) <= 2**42, "scheduled: outside qualified epoch domain")
    previous = _components(dict(predecessor), "predecessor")
    _require(abs(previous.total) <= 2**42, "predecessor: outside qualified epoch domain")
    target = _normalize(0, scheduled_word)
    difference = _internal_difference(target, previous)
    scalar = _fused_projection(difference)
    step = _normalize(0, scalar)
    added = _inplace(previous, step)
    copied = _normalize(added.periods, added.seconds)
    return {
        "schema": "ariadna-native-terminal-source-sequence-v1",
        "modeled_not_observed": True,
        "scheduled": _split_record(target), "predecessor": _split_record(previous),
        "internal_difference": _split_record(difference), "scalar_step_hex": scalar.word,
        "step_time": _split_record(step), "inplace_result": _split_record(added),
        "saved_after_copy": _split_record(copied),
        "inplace_copy_stable": _same_split(added, copied),
        "saved_copy_stable": _same_split(copied, _normalize(copied.periods, copied.seconds)),
        "bound_difference": _split_record(_difference(target, previous)),
        "mathematical_step_s_rational": str(target.total - previous.total),
        "scalar_rounding_error_s_rational": str(scalar.exact - (target.total - previous.total)),
        "inplace_minus_scheduled_s_rational": str(added.total - target.total),
        "inplace_native_equal_scheduled": _equal(added, target),
    }


def _from_modeled(value: Any, field: str) -> _Split:
    item = _map(value, field, {"full_periods", "seconds_into_period_hex", "total_s_rational"})
    result = _Split(_integer(item["full_periods"], f"{field}.periods"),
                    _word(item["seconds_into_period_hex"], f"{field}.seconds"))
    _require(item["total_s_rational"] == str(result.total), f"{field}: altered rational")
    return result


def _words(value: Any, field: str, length: int = 7) -> list[str]:
    _require(type(value) is list and len(value) == length, f"{field}: wrong row shape")
    for index, word in enumerate(value):
        _word(word, f"{field}[{index}]")
    return value


def _float_scalar(value: Any, field: str) -> _Binary64:
    parsed = _scalar(value, field)
    _require(type(parsed) is float and isfinite(parsed), f"{field}: not a finite Python float")
    return _word(parsed.hex(), field)


def _capture(value: Any) -> tuple[bool, list[dict[str, Any]]]:
    item = _map(value, "capture", {"status", "errors"})
    _require(item["status"] in ("complete", "incomplete"), "capture: invalid status")
    errors = item["errors"]
    _require(type(errors) is list, "capture.errors: expected list")
    for index, error in enumerate(errors):
        detail = _map(error, f"capture.errors[{index}]", {"stage", "type", "message"})
        _require(type(detail["stage"]) is str and bool(detail["stage"]), "capture: error lacks stage")
        _error({"type": detail["type"], "message": detail["message"]}, "capture error")
    complete = item["status"] == "complete"
    _require((not errors) if complete else bool(errors), "capture: status and errors disagree")
    return complete, errors


def _partial(value: Any, field: str) -> None:
    """Validate honest partial values without granting arithmetic evidence."""
    if value is None:
        return
    if type(value) is list:
        for index, child in enumerate(value):
            _partial(child, f"{field}[{index}]")
        return
    if type(value) is not dict:
        _json_value(value, field)
        return
    status = value.get("status")
    if status == "exact":
        _snapshot(value, field)
    elif status == "unavailable":
        _require(type(value.get("type")) is str and bool(value["type"]), f"{field}: missing type")
        _error(value.get("error"), f"{field}.error")
        _require(set(value) <= {"type", "status", "error", "state"}, f"{field}: extra unavailable data")
        state = value.get("state")
        _require(state is None or type(state) is list, f"{field}: malformed unavailable state")
        if state is not None:
            for index, component in enumerate(state):
                _partial_scalar(component, f"{field}.state[{index}]")
    elif status in ("finite", "value", "nonfinite", "unsupported"):
        _partial_scalar(value, field)
    else:
        for key, child in _map(value, field).items():
            _partial(child, f"{field}.{key}")


def _partial_structure(item: dict[str, Any]) -> bool:
    """Return whether any operation lacks an exact operand, checking shape."""
    settings = _map(item["settings"], "settings", {"before", "after"})
    loss = any(settings[side] is None for side in settings)
    for key, fields in (("saved", _SAVED_KEYS), ("replay", _REPLAY_KEYS)):
        if item[key] is None:
            loss = True
        else:
            _map(item[key], key, fields)
    def unavailable(value: Any, field: str) -> bool:
        if type(value) is list:
            return any(unavailable(child, field) for child in value)
        if type(value) is not dict:
            return False
        status = value.get("status")
        if status in ("unavailable", "unsupported"):
            return True
        if status == "nonfinite" and not field.endswith("results_save_frequency_in_seconds"):
            return True
        return any(unavailable(child, f"{field}.{key}") for key, child in value.items())
    for field in ("settings", "saved", "replay"):
        _partial(item[field], field)
        loss = loss or unavailable(item[field], field)
    return loss


def _history(value: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    _require(type(value) in (list, tuple), "expected_history: expected rows")
    result = []
    for index, row in enumerate(value):
        item = _map(row, f"expected_history[{index}]")
        epoch = item.get("epoch", item.get("epoch_tdb_s_hex"))
        _word(epoch, f"expected_history[{index}].epoch")
        result.append({"epoch_tdb_s_hex": epoch,
                       "vehicle": _words(item.get("vehicle", item.get("local_si_hex")), f"expected_history[{index}].vehicle")})
    return result


def _t2_coast_settings(initial_step: float) -> dict[str, Any]:
    # Source-pinned research_precision_profiles.py T2 coast recipe. Controlled
    # initial-step override is separately frozen; mission settings are untouched.
    return {"coefficient_set": "rkdp_87", "relative_tolerance": 1e-14,
            "absolute_tolerances_si": [1e-6] * 3 + [1e-9] * 3 + [1e-12],
            "initial_step_s": initial_step, "minimum_step_s": 1e-5, "maximum_step_s": 5400.0,
            "assess_termination_on_minor_steps": False,
            "minimum_step_handling": "throw_exception_below_minimum",
            "accept_infinity_step": False, "accept_nan_step": False}


def _setting_side(value: Any, field: str, identity: dict[str, Any]) -> None:
    item = _map(value, field, {"coupled_type", "processing_type", "integrator_type",
                              "results_save_frequency_in_steps", "results_save_frequency_in_seconds", "constructor"})
    for key in ("coupled_type", "processing_type", "integrator_type"):
        _require(type(item[key]) is str and bool(item[key]), f"{field}.{key}: missing native type")
    steps = _scalar(item["results_save_frequency_in_steps"], f"{field}.steps")
    _require(type(steps) is int and steps == 1, f"{field}: steps is not literal integer 1")
    seconds = _scalar(item["results_save_frequency_in_seconds"], f"{field}.seconds")
    _require(type(seconds) is float and seconds != seconds,
             f"{field}: seconds-based saving is not typed NaN-disabled")
    constructor = _map(item["constructor"], f"{field}.constructor",
                       {"origin", "native_readback", "builder_source", "builder_sha256", "settings",
                        "assess_termination_on_minor_steps", "integrator_matches_argument"})
    _require(constructor["origin"] == "source-pinned-builder-argument"
             and constructor["native_readback"] == "unavailable"
             and constructor["builder_source"] == "src/space_nav/trajectory.py",
             f"{field}: unqualified minor-step constructor provenance")
    digest = _sha(constructor["builder_sha256"], f"{field}.builder_sha256")
    sources = identity.get("source_sha256", identity.get("sources"))
    if type(sources) is dict and constructor["builder_source"] in sources:
        _require(sources[constructor["builder_source"]] == digest, f"{field}: builder source pin differs")
    builder_settings = _map(constructor["settings"], f"{field}.constructor.settings", set(_t2_coast_settings(1.0)))
    _require(builder_settings["coefficient_set"] == "rkdp_87"
             and builder_settings["minimum_step_handling"] == "throw_exception_below_minimum"
             and builder_settings["accept_infinity_step"] is False
             and builder_settings["accept_nan_step"] is False, f"{field}: unqualified RKDP87 builder settings")
    for key in ("relative_tolerance", "initial_step_s", "minimum_step_s", "maximum_step_s"):
        number = builder_settings[key]
        _require(type(number) is float and isfinite(number) and number != 0.0,
                 f"{field}.{key}: not a finite nonzero float")
        if key != "initial_step_s":
            _require(number > 0, f"{field}.{key}: not positive")
    _require(builder_settings["minimum_step_s"] <= builder_settings["maximum_step_s"],
             f"{field}: minimum step exceeds maximum")
    tolerances = builder_settings["absolute_tolerances_si"]
    _require(type(tolerances) is list and len(tolerances) == 7
             and all(type(number) is float and isfinite(number) and number > 0 for number in tolerances),
             f"{field}: invalid seven-component absolute tolerances")
    _require(builder_settings.get("assess_termination_on_minor_steps") is False,
             f"{field}: original builder settings disagree with False argument")
    _require(digest == "485a03da76665c9e511b3bc345fc5a640b08e3862ace878af32dcfa1e93cb61a",
             f"{field}: builder is not the pinned unchanged source")
    _require(_scalar(constructor["assess_termination_on_minor_steps"], f"{field}.minor_steps") is False,
             f"{field}: minor-step argument is not literally False")
    _require(_scalar(constructor["integrator_matches_argument"], f"{field}.integrator_matches") is True,
             f"{field}: integrator does not match the builder argument")


def _tail(value: Any, field: str, origin: list[str] | None) -> tuple[_Split, dict[str, Any]]:
    item = _map(value, field, {"ordinal", "native", "projected", "local_si_hex", "ssb_si_hex"})
    _integer(item["ordinal"], f"{field}.ordinal", minimum=0)
    native = _snapshot(item["native"], f"{field}.native")
    projected = _float_scalar(item["projected"], f"{field}.projected")
    _require(projected.word == _fused_projection(native).word, f"{field}: projection disagrees")
    local = _words(item["local_si_hex"], f"{field}.local_si_hex")
    ssb = _words(item["ssb_si_hex"], f"{field}.ssb_si_hex")
    restored = list(local)
    if origin is not None:
        for index in range(3):
            restored[index] = _add(_word(local[index], "local"), _word(origin[index], "origin")).word
    _require(restored == ssb, f"{field}: constant-origin SSB add-back differs")
    return native, item


def _replay(value: Any, model: dict[str, Any], predecessor: _Split,
            terminal: _Split, witnesses: dict[str, Any], *, native_type: str) -> None:
    item = _map(value, "replay", _REPLAY_KEYS)
    for name in ("scheduled", "subtraction", "step_time", "clone_before", "clone_after",
                 "saved_predecessor_after", "saved_terminal_after"):
        _require(_map(item[name], f"replay.{name}").get("type") == native_type,
                 f"replay.{name}: native type differs from retained predecessor")
    _require(item["kind"] == "fresh-clone-bound-inplace"
             and item["subtraction_kind"] == "component-constructed-internal-model",
             "replay: unqualified operation path")
    for name, modeled in (("scheduled", "scheduled"), ("subtraction", "internal_difference"), ("step_time", "step_time"),
                          ("clone_after", "inplace_result")):
        observed = _snapshot(item[name], f"replay.{name}")
        oracle = _from_modeled(model[modeled], f"modeled.{modeled}")
        _require(_same_split(observed, oracle), f"replay.{name}: differs from independent source arithmetic")
    scalar = _float_scalar(item["scalar_step"], "replay.scalar_step")
    _require(scalar.word == model["scalar_step_hex"], "replay.scalar_step: differs from fused internal model")
    for name, expected in (("clone_before", predecessor), ("saved_predecessor_after", predecessor),
                           ("saved_terminal_after", terminal)):
        _require(_same_split(_snapshot(item[name], f"replay.{name}"), expected),
                 f"replay.{name}: original key changed or clone differs")
    returned = _scalar(item["returned"], "replay.returned")
    return_is_clone = _scalar(item["return_is_clone"], "replay.return_is_clone")
    _require(type(return_is_clone) is bool, "replay.return_is_clone: not a literal bool")
    # The pinned C++ += overload returns void, unlike an assignment expression.
    _require(returned is None and item["returned_native"] is None and return_is_clone is False,
             "replay.returned: differs from pinned void __iadd__ result")
    witnesses["observed_clone_inplace_matches_model"] = True
    witnesses["observed_iadd_return"] = {"type": "builtins.NoneType", "is_clone": False}
    witnesses["original_saved_keys_unchanged"] = True


def _bridge_authority(value: Mapping[str, Any] | None, identity: dict[str, Any],
                      model: dict[str, Any]) -> bool:
    if value is None:
        return False
    item = _map(dict(value), "bridge_qualification")
    _require(item.get("schema") == _BRIDGE_AUDIT and item.get("artifact_valid") is True
             and item.get("qualified") is True and item.get("direct_internal_observation") is False
             and item.get("inputs_schema") == "ariadna-e43-frozen-native-control-inputs-v2"
             and item.get("qualification_backend") == "seven-auxiliary-mass-coordinates-zero-rate-v1",
             "bridge_qualification: invalid or unqualified authority")
    digest = _sha(item.get("canonical_record_sha256"), "bridge_qualification.sha256")
    _require(identity.get("terminal_bridge_sha256") == digest,
             "bridge_qualification: invocation does not bind raw qualification")
    _require(model["inplace_copy_stable"] is True and model["saved_copy_stable"] is True,
             "bridge_qualification: operand path outside copy-stable lossless domain")
    return True


def audit_terminal(record: Any, *, expected_scope: Mapping[str, Any],
                   expected_identity: Mapping[str, Any],
                   expected_history: Sequence[Mapping[str, Any]] | None = None,
                   expected_epoch_witness: Mapping[str, Any] | None = None,
                   bridge_qualification: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Audit a terminal capsule using JSON only and authenticated outer values.

    Artifact validity does not mean epoch acceptance, a matching reconstruction,
    or direct observation of the rollback operand.  Honest partial capture is
    valid evidence but cannot establish a numerical or identity-bridge claim.
    """
    report: dict[str, Any] = {
        "schema": "ariadna-native-terminal-audit-v1", "artifact_valid": False,
        "receipt_valid": False, "capture_complete": False, "classification": "invalid-capsule",
        "source_sequence_consistent": None, "clone_replay_valid": False,
        "conditional_internal_attribution": False, "direct_internal_observation": False,
        "epoch_gate_passed": None, "first_error": None, "errors": [], "witnesses": {},
        "history_bound": False, "epoch_witness_bound": False,
        "canonical_record_sha256": None,
    }
    try:
        _json_value(record, "record")
        item = _map(record, "record", {"schema", "identity", "clock", "scope", "ordinal", "epoch_witness",
                                       "settings", "saved", "replay", "capture", "bridge"})
        report["canonical_record_sha256"] = _digest(item)
        _require(item["schema"] == _CAPSULE, "schema: unsupported terminal capsule")
        identity = _map(item["identity"], "identity")
        _require(bool(identity) and _same_json(identity, dict(expected_identity)),
                 "identity: differs from authenticated invocation")
        _require(_same_json(item["clock"], _CLOCK), "clock: unqualified ABI/source/binary identity")
        scope = _scope(item["scope"])
        _require(_same_json(scope, dict(expected_scope)) and scope["boundary"] == "end",
                 "scope: differs from authenticated arc end")
        _require(_integer(item["ordinal"], "ordinal", minimum=0) == scope["arc_ordinal"],
                 "ordinal: differs from arc ordinal")
        complete, errors = _capture(item["capture"])
        witness = _map(item["epoch_witness"], "epoch_witness",
                       {"ordinal", "path", "sha256", "verdict", "original_error"})
        ordinal = _integer(witness["ordinal"], "epoch_witness.ordinal", minimum=0)
        _require(witness["path"] == f"epoch-check-{ordinal:08d}.json", "epoch_witness: wrong first-witness path")
        _sha(witness["sha256"], "epoch_witness.sha256")
        _require(witness["verdict"] in ("passed", "refused", "operation-error"), "epoch_witness: invalid verdict")
        if witness["original_error"] is not None:
            report["first_error"] = _error(witness["original_error"], "epoch_witness.original_error")
        epoch = None
        if expected_epoch_witness is not None:
            epoch = dict(expected_epoch_witness)
            audited = audit_capture(epoch, expected_scope=scope, expected_identity=identity)
            _require(audited["artifact_valid"] is True, "epoch_witness: invalid original receipt")
            raw = (json.dumps(epoch, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
            _require(sha256(raw).hexdigest() == witness["sha256"]
                     and epoch["ordinal"] == ordinal and epoch["kind"] == "exact-receipt"
                     and epoch["verdict"] == witness["verdict"]
                     and _same_json(epoch["original_error"], witness["original_error"]),
                     "epoch_witness: first sealed receipt differs")
            report["epoch_gate_passed"] = audited["epoch_gate_passed"]
            report["epoch_witness_bound"] = True
        bridge = _map(item["bridge"], "bridge", {"status", "qualification"})
        _require(bridge == {"status": "unqualified-saved-predecessor", "qualification": None},
                 "bridge: raw capsule overclaims saved/internal identity")
        if not complete:
            loss = _partial_structure(item)
            if not loss:
                # A publication-only error may retain every operand. An
                # incomplete flag cannot hide altered arithmetic in that case.
                full = dict(item)
                full["capture"] = {"status": "complete", "errors": []}
                checked = audit_terminal(full, expected_scope=expected_scope, expected_identity=expected_identity,
                                         expected_history=expected_history, expected_epoch_witness=expected_epoch_witness,
                                         bridge_qualification=bridge_qualification)
                _require(checked["artifact_valid"] is True,
                         "capture: incomplete flag conceals inconsistent complete operands")
            report.update(artifact_valid=True, receipt_valid=True, classification="capture-incomplete")
            if report["first_error"] is None:
                report["first_error"] = dict(errors[0])
            return report
        settings = _map(item["settings"], "settings", {"before", "after"})
        for side in ("before", "after"):
            _setting_side(settings[side], f"settings.{side}", identity)
        _require(_same_json(settings["before"], settings["after"]), "settings: changed during propagation")
        saved = _map(item["saved"], "saved", _SAVED_KEYS)
        count = _integer(saved["count"], "saved.count", minimum=2)
        _require(saved["order"] == "integration-native" and saved["adjacent"] is True
                 and saved["ordinals"] == [count - 2, count - 1]
                 and all(type(value) is int for value in saved["ordinals"]),
                 "saved: tail is not two adjacent actual native keys")
        start = _word(scope["metadata"]["start_epoch_tdb_s_hex"], "start")
        stop = _word(scope["metadata"]["end_epoch_tdb_s_hex"], "stop")
        previous, prev_row = _tail(saved["predecessor"], "saved.predecessor", scope["origin"])
        terminal, end_row = _tail(saved["terminal"], "saved.terminal", scope["origin"])
        _require(prev_row["native"]["type"] == end_row["native"]["type"],
                 "saved: native tail types differ")
        _require([prev_row["ordinal"], end_row["ordinal"]] == saved["ordinals"], "saved: tail row ordinals differ")
        exact_span = stop.exact - start.exact
        if exact_span == 0:
            exact_span = _normalize(0, stop).total - previous.total
        _require(exact_span != 0, "scope: neither projected nor native span has a direction")
        direction = "forward" if exact_span > 0 else "backward"
        _require(type(saved["direction"]) is int and saved["direction"] == (1 if direction == "forward" else -1),
                 "saved: direction differs from arc")
        _require(_scalar(saved["terminal_is_epoch_actual"], "saved.terminal_is_epoch_actual") is True,
                 "saved: tail is not literally the original epoch operand")
        _require((terminal.total > previous.total) if direction == "forward" else
                 (terminal.total < previous.total), "saved: exact native tail order differs")
        for key in ("ordered_local_rows_sha256", "ordered_ssb_rows_sha256"):
            _sha(saved[key], f"saved.{key}")
        local_rows = saved["ordered_local_rows"]
        _require(type(local_rows) is list and len(local_rows) == count
                 and _digest(local_rows) == saved["ordered_local_rows_sha256"],
                 "saved: local full rows digest/count differs")
        restored_rows = []
        for index, raw_row in enumerate(local_rows):
            row = _map(raw_row, f"saved.local_rows[{index}]", {"epoch_tdb_s_hex", "local_si_hex"})
            _word(row["epoch_tdb_s_hex"], "local row epoch")
            local = _words(row["local_si_hex"], "local row")
            restored = list(local)
            if scope["origin"] is not None:
                for component in range(3):
                    restored[component] = _add(_word(local[component], "local"),
                                               _word(scope["origin"][component], "origin")).word
            restored_rows.append({"epoch_tdb_s_hex": row["epoch_tdb_s_hex"], "vehicle": restored})
        _require(_digest(restored_rows) == saved["ordered_ssb_rows_sha256"],
                 "saved: full local-to-SSB add-back digest differs")
        for row, tail in ((local_rows[-2], prev_row), (local_rows[-1], end_row)):
            _require(row == {"epoch_tdb_s_hex": tail["projected"]["hex"], "local_si_hex": tail["local_si_hex"]},
                     "saved: tail does not bind full local rows")
        if expected_history is not None:
            history = _history(expected_history)
            _require(len(history) == count and _digest(history) == saved["ordered_ssb_rows_sha256"],
                     "saved: full SSB history count/order/words differ")
            for row, tail in ((history[-2], prev_row), (history[-1], end_row)):
                _require(row == {"epoch_tdb_s_hex": tail["projected"]["hex"], "vehicle": tail["ssb_si_hex"]},
                         "saved: tail does not bind authenticated scientific rows")
            for left, right in zip(history, history[1:]):
                difference = _word(right["epoch_tdb_s_hex"], "history epoch").exact - _word(
                    left["epoch_tdb_s_hex"], "history epoch").exact
                _require(difference >= 0 if direction == "forward" else difference <= 0,
                         "saved: projected history order differs")
            _require(_same_json(history, restored_rows), "saved: authenticated SSB rows differ from local add-back")
            report["history_bound"] = True
        if epoch is not None:
            _require(epoch["capture"]["status"] == "complete"
                     and _same_split(_snapshot(epoch["operands"]["actual"], "epoch.actual"), terminal)
                     and epoch["operands"]["actual"]["type"] == end_row["native"]["type"],
                     "saved.terminal: differs from first original end-gate operand")
        model = source_sequence(stop.word, prev_row["native"])
        report["witnesses"]["source_sequence"] = model
        _replay(item["replay"], model, previous, terminal, report["witnesses"],
                native_type=prev_row["native"]["type"])
        modeled = _from_modeled(model["saved_after_copy"], "model.saved_after_copy")
        consistent = _same_split(terminal, modeled)
        report["witnesses"].update({
            "observed_terminal": _split_record(terminal),
            "observed_minus_modeled_s_rational": str(terminal.total - modeled.total),
            "local_full_rows_independently_bound": expected_history is not None,
            "saved_predecessor_is_direct_internal_observation": False,
            "conditional_bridge_assumption": (
                "the hidden copy/rollback path remains in the qualified lossless domain; "
                "a saved key is not directly observed internal state"),
        })
        qualified = _bridge_authority(bridge_qualification, identity, model)
        report.update(artifact_valid=True, receipt_valid=True, capture_complete=True,
                      clone_replay_valid=True, source_sequence_consistent=consistent,
                      conditional_internal_attribution=(qualified and consistent and report["history_bound"]
                                                        and report["epoch_witness_bound"]),
                      classification="source-consistent" if consistent else "source-inconsistent")
    except (CaptureAuditError, KeyError, TypeError, ValueError, OverflowError) as error:
        detail = {"type": "TerminalAuditError", "message": str(error)}
        report["errors"].append(detail)
        if report["first_error"] is None:
            report["first_error"] = detail
    return report


def _qualification_backend(value: Any, pins: dict[str, Any]) -> dict[str, Any]:
    item = _map(value, "qualification_backend", {
        "id", "factory", "native_settings_type", "auxiliary_names", "mass_rate_models",
        "argument_receipt_kind", "state_role", "equation", "feasibility_check", "set_integrated_result",
        "clear_numerical_solution", "native_names_and_rates_readback", "source_sha256"})
    for key, expected in (
        ("id", "seven-auxiliary-mass-coordinates-zero-rate-v1"), ("factory", "mass"),
        ("native_settings_type", "MassPropagatorSettings"),
        ("argument_receipt_kind", "source-bound-factory-arguments"),
        ("state_role", "signed-auxiliary-no-physical-meaning"), ("equation", "dy/dt = 0_7"),
        ("feasibility_check", "unmodified-mandatory"), ("native_names_and_rates_readback", "unavailable"),
    ):
        _require(item[key] == expected, f"qualification_backend.{key}: unsupported control method")
    _require(item["auxiliary_names"] == [f"AuxiliaryClock{index}" for index in range(7)]
             and type(item["mass_rate_models"]) is dict and item["mass_rate_models"] == {},
             "qualification_backend: auxiliary order or empty rate arguments changed")
    for key in ("set_integrated_result", "clear_numerical_solution"):
        _require(item[key] is False, f"qualification_backend.{key}: not literally False")
    sources = _map(item["source_sha256"], "qualification_backend.source_sha256", _BACKEND_PATHS)
    for path, digest in sources.items():
        _require(_sha(digest, f"qualification_backend.{path}") == pins[path],
                 f"qualification_backend: source pin differs for {path}")
    return item


def _control_backend(value: Any, backend: dict[str, Any], words: list[str],
                     capsule: dict[str, Any]) -> None:
    item = _map(value, "control.backend", {
        "kind", "factory", "settings_type", "auxiliary_names", "mass_rate_models", "initial_state_hex",
        "set_integrated_result", "clear_numerical_solution", "native_names_and_rates_readback", "source_sha256"})
    _require(item["kind"] == backend["argument_receipt_kind"] and item["factory"] == backend["factory"]
             and item["settings_type"] == backend["native_settings_type"],
             "control.backend: factory/actual settings type differs from qualified method")
    _require(_same_json(item["auxiliary_names"], backend["auxiliary_names"])
             and type(item["mass_rate_models"]) is dict and item["mass_rate_models"] == {}
             and _same_json(item["source_sha256"], backend["source_sha256"]),
             "control.backend: source-bound factory arguments or pins differ")
    _require(_words(item["initial_state_hex"], "control.backend.initial_state_hex") == words,
             "control.backend: actual native initial-state words differ")
    for key in ("set_integrated_result", "clear_numerical_solution"):
        _require(item[key] is False, f"control.backend.{key}: actual processing flag is not literally False")
    _require(item["native_names_and_rates_readback"] == "unavailable",
             "control.backend: fabricated names/rates native readback")
    for side in ("before", "after"):
        actual_type = capsule["settings"][side]["coupled_type"]
        _require(type(actual_type) is str and actual_type.endswith(".MassPropagatorSettings"),
                 "control.backend: capsule actual native settings type differs")


def audit_bridge_qualification(value: Any, *, expected_inputs_sha256: str,
                               expected_installed_sha256: Mapping[str, str],
                               expected_inputs: Sequence[Mapping[str, Any]] | Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Validate controlled evidence for a conditional, lossless saved-key bridge.

    Expected pins/inputs come from an authenticated qualification manifest.
    Controls are observations, not a proof of directly observed C++ internals.
    """
    report: dict[str, Any] = {
        "schema": _BRIDGE_AUDIT, "artifact_valid": False, "qualified": False,
        "classification": "invalid-qualification", "direct_internal_observation": False,
        "canonical_record_sha256": None, "inputs_sha256": None, "installed_sha256": None,
        "controls": [], "errors": [], "inputs_schema": None, "qualification_backend": None,
    }
    try:
        _json_value(value, "qualification")
        item = _map(value, "qualification", {"schema", "status", "direct_internal_observation", "inputs_sha256",
                                             "installed_sha256", "controls"})
        report["canonical_record_sha256"] = _digest(item)
        _require(item["schema"] == _BRIDGE and item["status"] == "conditional-lossless-saved-domain"
                 and item["direct_internal_observation"] is False, "qualification: unsupported bridge claim")
        _require(_sha(item["inputs_sha256"], "inputs_sha256") == _sha(expected_inputs_sha256, "expected_inputs_sha256"),
                 "qualification: frozen input identity differs")
        pins = _map(item["installed_sha256"], "installed_sha256")
        _require(set(pins) == _INSTALLED_PATHS and _same_json(pins, dict(expected_installed_sha256)),
                 "qualification: incomplete or different installed pins")
        for path, digest in pins.items():
            _sha(digest, f"installed_sha256.{path}")
        _require(pins.get("lib/python3.12/site-packages/tudatpy/kernel.so") == _CLOCK["kernel_sha256"]
                 and pins.get("include/tudat/basics/timeType.h") == _CLOCK["time_header_sha256"],
                 "qualification: incompatible clock pins")
        controls = item["controls"]
        _require(type(controls) is list and bool(controls), "qualification: absent controlled evidence")
        expected_by_id = None
        backend = None
        outer_inputs_bound = type(expected_inputs) is dict
        expected_state = [value.hex() for value in (1.0, -2.0, 3.0, -4.0, 5.0, -6.0, 2000.0)]
        _require(expected_inputs is not None, "qualification: authenticated frozen input objects are required")
        if expected_inputs is not None:
            if type(expected_inputs) is dict:
                _require(expected_inputs.get("schema") == "ariadna-e43-frozen-native-control-inputs-v2"
                         and expected_inputs.get("coefficient_set") == "rkdp_87"
                         and expected_inputs.get("minor_step_termination") is False,
                         "expected_inputs: unsupported controlled clock recipe")
                _require(expected_inputs.get("prior_manifest") == {
                    "path": "docs/adr/experiments/0448-native-control-inputs.json",
                    "sha256": "241559e98b85b10c1c558faa905586bc052399e9e943505d954b7b58a23cf3e7"},
                    "expected_inputs: original v1 manifest custody differs")
                _require(expected_inputs.get("failed_qualification") == {
                    "path": "docs/adr/experiments/0448-qualification/controlled-first/retention.json",
                    "sha256": "0912e123c65821585d969bd7e06b2624918f4bfb169def64b30a95add8d5c569"},
                    "expected_inputs: first failed qualification custody differs")
                backend = _qualification_backend(expected_inputs.get("qualification_backend"), pins)
                expected_state = _words(expected_inputs.get("constant_state_hex"), "expected_inputs.constant_state_hex")
                expected_inputs = expected_inputs.get("controls")
            _require(type(expected_inputs) in (list, tuple), "expected_inputs: invalid list")
            expected_by_id = {}
            for control in expected_inputs:
                frozen = _map(control, "expected input")
                _require(type(frozen.get("id")) is str and frozen["id"] not in expected_by_id,
                         "expected_inputs: duplicate or invalid id")
                expected_by_id[frozen["id"]] = frozen
        seen: set[str] = set()
        zero_directions: set[str] = set()
        time_count = 0
        for index, raw in enumerate(controls):
            control = _map(raw, f"controls[{index}]", {"id", "kind", "input", "capsule", "epoch_witness",
                                                       "known_predecessor", "constant_state_hex", "history", "backend"})
            identifier = control["id"]
            _require(type(identifier) is str and bool(identifier) and identifier not in seen,
                     "controls: duplicate or missing id")
            seen.add(identifier)
            frozen = _map(control["input"], "control.input")
            if expected_by_id is not None:
                _require(identifier in expected_by_id and _same_json(frozen, expected_by_id[identifier]),
                         "controls: words differ from frozen input")
            _require(control["kind"] in ("time", "zero-ode"), "controls: unsupported kind")
            capsule = _map(control["capsule"], "control.capsule")
            audited = audit_terminal(capsule, expected_scope=capsule["scope"], expected_identity=capsule["identity"],
                                     expected_history=control["history"], expected_epoch_witness=control["epoch_witness"])
            _require(audited["artifact_valid"] is True and audited["capture_complete"] is True
                     and audited["clone_replay_valid"] is True and audited["source_sequence_consistent"] is True,
                     f"controls.{identifier}: incomplete or inconsistent native control")
            model = audited["witnesses"]["source_sequence"]
            _require(model["inplace_copy_stable"] is True and model["saved_copy_stable"] is True,
                     "controls: copy-unstable saved-key path")
            _require(frozen.get("id") == identifier and frozen.get("kind") == control["kind"],
                     "controls: frozen input identity/kind differs")
            _require(frozen.get("scheduled_hex") == capsule["scope"]["metadata"]["end_epoch_tdb_s_hex"],
                     "controls: scheduled word differs from frozen input")
            constructor = _components(frozen.get("predecessor_constructor"), "control.predecessor_constructor")
            known = _snapshot(control["known_predecessor"], "control.known_predecessor")
            observed = _snapshot(capsule["saved"]["predecessor"]["native"], "control.saved_predecessor")
            _require(_same_split(known, constructor) and _same_split(known, observed)
                     and control["known_predecessor"]["type"] == capsule["saved"]["predecessor"]["native"]["type"],
                     "controls: known predecessor differs from frozen constructor or saved key")
            words = _words(control["constant_state_hex"], "control.constant_state_hex")
            _require(words == expected_state, "controls: state words differ from frozen outer input")
            if backend is not None:
                _control_backend(control["backend"], backend, words, capsule)
            else:
                # A bare input list can audit consistency only; it has no
                # authenticated outer backend and can never grant authority.
                _map(control["backend"], "control.backend")
            actual_settings = capsule["settings"]["before"]["constructor"]["settings"]
            initial = _word(frozen.get("first_step_s_hex", 18.75.hex()), "control.initial_step")
            _require(_same_json(actual_settings, _t2_coast_settings(float.fromhex(initial.word))),
                     "controls: actual constructor settings differ from frozen T2 manufactured recipe")
            history = _history(control["history"])
            _require(all(row["vehicle"] == words for row in history), "controls: constant state words changed")
            if control["kind"] == "zero-ode":
                known = _snapshot(control["known_predecessor"], "control.known_predecessor")
                observed = _snapshot(capsule["saved"]["predecessor"]["native"], "control.saved_predecessor")
                _require(_same_split(known, observed) and capsule["saved"]["count"] == 2,
                         "controls: first-step overshoot has no known rollback predecessor")
                first_step = _word(frozen.get("first_step_s_hex"), "control.first_step_s_hex")
                target = _normalize(0, _word(frozen["scheduled_hex"], "control.scheduled_hex"))
                span = target.total - known.total
                _require(span != 0 and first_step.exact * span > 0
                         and abs(first_step.exact) > abs(span), "controls: first step does not force known rollback overshoot")
                zero_directions.add("forward" if capsule["saved"]["direction"] == 1 else "backward")
            else:
                time_count += 1

            report["controls"].append({"id": identifier, "kind": control["kind"], "passed": True,
                                       "direction": capsule["saved"]["direction"],
                                       "source_sequence": model, "backend_bound": backend is not None})
        _require(zero_directions == {"forward", "backward"} and time_count > 0,
                 "qualification: both known-rollback directions and Time controls are required")
        if expected_by_id is not None:
            _require(seen == set(expected_by_id), "qualification: missing frozen controls")
        report.update(artifact_valid=True, qualified=outer_inputs_bound,
                      classification=("conditional-lossless-saved-domain" if outer_inputs_bound
                                      else "unbound-frozen-outer-inputs"),
                      inputs_sha256=item["inputs_sha256"], installed_sha256=pins,
                      inputs_schema=("ariadna-e43-frozen-native-control-inputs-v2" if outer_inputs_bound else None),
                      qualification_backend=(backend["id"] if backend is not None else None))
    except (CaptureAuditError, KeyError, TypeError, ValueError, OverflowError) as error:
        report["errors"].append({"type": "TerminalAuditError", "message": str(error)})
    return report

"""Independent artificial E44 native-control authority and tamper challenges."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from math import floor, nextafter, inf
from pathlib import Path
from typing import Any, Mapping

import pytest

from space_nav.research_native_epoch.ladder_controls_audit import (
    INPUTS_PATH, INPUTS_SHA256, METHOD_ID, audit_controls,
)
from space_nav.research_native_epoch.ladder_contract import PROFILE_IDS
from test_research_checkpoint_contract import _endpoint, _native, _scalar, _digest, _encoded

ROOT = Path(__file__).resolve().parents[1]


def _read(name: str) -> dict[str, Any]:
    return json.loads((ROOT / name).read_bytes())


def _at(value: float) -> dict[str, Any]:
    # Closed exact constructor oracle for these frozen representable words.
    hours = floor(value / 3600.0)
    return _native(hours, value - hours * 3600.0)


def _total(value: Mapping[str, Any]) -> Fraction:
    return Fraction(value["full_periods"] * 3600) + Fraction(float.fromhex(value["seconds_into_period_hex"]))


def _gate(scope: dict[str, Any], identity: dict[str, Any], ordinal: int, actual: dict[str, Any],
          scheduled: float, *, native_start: bool = False, refusal: bool = False) -> dict[str, Any]:
    exemplar = deepcopy(_endpoint(1)["expected_epoch_witness"])
    exemplar.update(identity=identity, scope=scope, ordinal=ordinal, scheduled=_scalar(scheduled))
    expected = _at(scheduled)
    # Both expected negative controls have a zero or positive bound-return
    # difference: the negative sub-ULP alias normalizes to native zero on copy.
    amount = float(_total(actual) - _total(expected))
    difference = _native(0, amount if amount >= 0 else 0.0)
    exemplar["operands"] = {"actual": actual, "expected": expected, "difference": difference}
    exemplar["results"] = {"equal": _scalar(not refusal), "not_equal": None,
                           "offset": _scalar(amount if amount >= 0 else 0.0),
                           "projected": _scalar(float(_total(actual)))}
    exemplar["predicates"] = {"equal_is_not_true": _scalar(refusal)}
    if not refusal:
        exemplar["predicates"].update({k: _scalar(False) for k in (
            "offset_is_not_zero", "projected_not_float", "projected_word_differs")})
    exemplar["verdict"] = "refused" if refusal else "passed"
    exemplar["original_error"] = None if not refusal else {
        "type": "builtins.ValueError", "message": "actual native boundary differs from the scheduled constructor"}
    if native_start:
        exemplar.update(kind="native-start", stages=["history", "constructor", "inequality", "predicates"])
        exemplar["operands"]["difference"] = None
        exemplar["results"] = {"equal": None, "not_equal": _scalar(False), "offset": None, "projected": None}
        exemplar["predicates"] = {"native_history_empty": _scalar(False), "native_start_differs": _scalar(False)}
    return exemplar


def _backend(data: dict[str, Any]) -> dict[str, Any]:
    backend = data["qualification_backend"]
    return {"kind": backend["argument_receipt_kind"], "factory": "mass", "settings_type": "MassPropagatorSettings",
            "auxiliary_names": backend["auxiliary_names"], "mass_rate_models": {},
            "initial_state_hex": data["constant_state_hex"], "set_integrated_result": False,
            "clear_numerical_solution": False, "native_names_and_rates_readback": "unavailable",
            "source_sha256": backend["source_sha256"]}


def _control(data: dict[str, Any], kind: str, ordinal: int, sources: dict[str, str], bridge: dict[str, Any],
             *, segment: dict[str, Any] | None = None, outside: dict[str, Any] | None = None) -> dict[str, Any]:
    identity = {"stage": "E44.2", "kind": METHOD_ID, "frozen_inputs_sha256": INPUTS_SHA256,
                "source_sha256": sources, "terminal_bridge_sha256": bridge["canonical_record_sha256"]}
    if outside is None:
        assert segment is not None
        start, stop = [float.fromhex(segment[k]) for k in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex")]
        actual, expected, first = _at(stop), _at(stop), _at(start)
        arc, segment_index = f'{kind}-{segment["name"]}', segment["index"]
    else:
        previous = outside["predecessor_constructor"]
        first = _native(previous["full_hours"], float.fromhex(previous["seconds_into_hour_hex"]))
        start, stop = float(_total(first)), float.fromhex(outside["scheduled_hex"])
        expected = _at(stop)
        # Analytic counterexamples, independent of production arithmetic.
        actual = _native(1, 2**-42) if outside["id"] == "tiny-positive-hour" else _native(0, 1.0)
        arc, segment_index = outside["id"], None
    scope = {"arc": arc, "arc_ordinal": ordinal, "incoming": data["constant_state_hex"],
             "origin": [0.0.hex()] * 3, "boundary": "end", "metadata": {
             "index": ordinal, "segment_index": segment_index, "profile": PROFILE_IDS[0],
             "start_epoch_tdb_s_hex": start.hex(), "end_epoch_tdb_s_hex": stop.hex(), "method_id": METHOD_ID, "kind": kind}}
    gates = [_gate(scope | {"boundary": "start"}, identity, 3*ordinal, first, start, native_start=True),
             _gate(scope | {"boundary": "start"}, identity, 3*ordinal+1, first, start),
             _gate(scope, identity, 3*ordinal+2, actual, stop, refusal=outside is not None)]
    state = data["constant_state_hex"]
    if outside is not None:
        history = [{"epoch_tdb_s_hex": value.hex(), "local_si_hex": state} for value in (start, float(_total(actual)))]
        capsule = None
    else:
        assert segment is not None
        capsule = deepcopy(_endpoint(segment["index"])["record"])
        capsule.update(identity=identity, scope=scope, ordinal=ordinal)
        for side in ("before", "after"):
            capsule["settings"][side]["coupled_type"] = "tudatpy.kernel.dynamics.propagation_setup.propagator.MassPropagatorSettings"
        if kind == "time":
            # Exact whole-hour and frozen first/final spans. This small fixture
            # uses ordinary binary64 only to manufacture observations; tests
            # independently assert the two explicit analytic counterexamples.
            ph, pr = first["full_periods"], float.fromhex(first["seconds_into_period_hex"])
            eh, er = expected["full_periods"], float.fromhex(expected["seconds_into_period_hex"])
            dh, dr = eh-ph, er-pr
            if dr < 0 or dr >= 3600:
                shift = floor(dr/3600.0)
                dr, dh = dr-3600.0*shift, dh+shift
            scalar_step = float(Fraction(dh*3600) + Fraction(dr))
            capsule["replay"].update(subtraction=_native(dh, dr), scalar_step=_scalar(scalar_step),
                step_time=_at(scalar_step), clone_before=first, clone_after=actual, saved_predecessor_after=first,
                saved_terminal_after=actual, scheduled=expected)
            native_previous = first
            epochs = [start.hex(), stop.hex()]
        else:
            native_previous = capsule["saved"]["predecessor"]["native"]
            epochs = [start.hex(), float(_total(native_previous)).hex(), stop.hex()]
        history = [{"epoch_tdb_s_hex": word, "local_si_hex": state} for word in epochs]
        saved = capsule["saved"]
        count = len(history)
        saved.update(count=count, ordinals=[count-2, count-1], ordered_local_rows=history,
                     ordered_local_rows_sha256=_digest(history), ordered_ssb_rows_sha256=_digest([
                         {"epoch_tdb_s_hex": row["epoch_tdb_s_hex"], "vehicle": state} for row in history]))
        for name, row_index, native in (("predecessor", count-2, native_previous), ("terminal", count-1, actual)):
            saved[name] = {"ordinal": row_index, "native": native, "projected": _scalar(float.fromhex(epochs[row_index])),
                           "local_si_hex": state, "ssb_si_hex": state}
        capsule["epoch_witness"] = {"ordinal": gates[-1]["ordinal"], "path": f'epoch-check-{gates[-1]["ordinal"]:08d}.json',
            "sha256": sha256(_encoded(gates[-1])).hexdigest(), "verdict": "passed", "original_error": None}
    return {"segment": segment, "input": outside, "kind": kind, "identity": identity,
            "capsule": capsule, "epoch_witness": gates[-1], "epoch_witnesses": gates, "history": history,
            "first_native": first, "end_native": actual, "known_predecessor": first if kind == "time" else None,
            "backend": _backend(data), "original_error": gates[-1]["original_error"]}


def controls_fixture(*, source_sha256: Mapping[str, str] | None = None,
                     installed_sha256: Mapping[str, str] | None = None,
                     bridge_qualification: Mapping[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return full-size artificial scalar evidence and explicit injected authority."""
    data = _read(INPUTS_PATH)
    assert sha256((ROOT / INPUTS_PATH).read_bytes()).hexdigest() == INPUTS_SHA256
    paths = [f"src/space_nav/research_native_epoch/{name}.py" for name in (
        "audit", "capture", "terminal", "terminal_audit", "ladder_contract", "ladder_arithmetic", "ladder_controls_audit")]
    paths += ["src/space_nav/research_propagation.py", "src/space_nav/trajectory.py", "src/space_nav/research_e37/flight.py"]
    sources = dict(source_sha256) if source_sha256 is not None else {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
    installed = dict(installed_sha256) if installed_sha256 is not None else (
        _read("docs/adr/experiments/0448-native-terminal-qualification.json")["terminal_installed_sha256"]
        | _read("docs/adr/experiments/0450-exact-hour-coast-design.json")["installed_source_binary_sha256"]
        | data["installed_dependency_sha256"])
    bridge = dict(bridge_qualification) if bridge_qualification is not None else _endpoint(1)["bridge_qualification"]
    raw: dict[str, Any] = {"schema": "ariadna-e44-native-controls-v1", "inputs_sha256": INPUTS_SHA256,
        "source_sha256": sources, "installed_sha256": installed,
        "time_controls": [_control(data, "time", i, sources, bridge, segment=s) for i, s in enumerate(data["constant_controls"])],
        "zero_ode_controls": [_control(data, "zero-ode", i, sources, bridge, segment=s) for i, s in enumerate(data["constant_controls"])],
        "outside_time_controls": [_control(data, "time", 0, sources, bridge, outside=s) for s in data["outside_time_controls"]],
        "origin_challenges": []}
    origin = data["fixture"]["initial_state_si_hex"][:3]
    state = origin + [0.0.hex()] * 3
    for identifier in data["origin_challenge_ids"]:
        before = {"body_type": "tudatpy.kernel.dynamics.environment.Body", "ephemeris_type": "tudatpy.kernel.dynamics.environment.ConstantEphemeris",
            "global_frame_origin": "SSB", "global_frame_orientation": "J2000", "frame_origin": "SSB", "frame_orientation": "J2000",
            "state_si_hex": state, "body_is_bound": _scalar(True), "ephemeris_is_bound": _scalar(True)}
        after = deepcopy(before)
        error = None
        returned = _scalar("AriadnaResearchOrigin1")
        if identifier != "stable-native-wrapper-reuse":
            returned = _scalar(None)
            reason = {"replaced-body": "body was replaced", "replaced-ephemeris": "ephemeris was replaced",
                      "changed-constant-word": "constant state words changed"}[identifier]
            error = {"type": "space_nav.errors.TrajectoryRefinementError", "message": f"fixed origin binding {reason}"}
            if identifier == "replaced-body":
                after["body_is_bound"] = _scalar(False)
            elif identifier == "replaced-ephemeris":
                after["ephemeris_is_bound"] = _scalar(False)
            else:
                after["state_si_hex"][0] = nextafter(float.fromhex(state[0]), inf).hex()
        binding = {"name": "AriadnaResearchOrigin1", "index": 1, "origin_position_m_hex": origin,
            "frame_origin": "SSB", "frame_orientation": "J2000", "constant_state_si_hex": state,
            "lineage": "captured-at-installation-before-native-dispatch", "body_identity_checked": True, "ephemeris_identity_checked": True}
        raw["origin_challenges"].append({"id": identifier, "origin_position_m_hex": origin,
            "events": ["install", "bind", identifier, "reuse-check"], "before": before, "after": after,
            "binding": binding, "returned": returned, "original_error": error})
    kwargs = {"expected_inputs": data, "expected_inputs_sha256": INPUTS_SHA256,
              "expected_source_sha256": sources, "expected_installed_sha256": installed, "bridge_qualification": bridge}
    # Real retained JSON has independent containers; avoid shared-list aliases
    # turning a single-field tamper into several simultaneous changes.
    return json.loads(json.dumps(raw)), json.loads(json.dumps(kwargs))


def test_full_frozen_nonphysical_native_control_fixture_qualifies() -> None:
    raw, kwargs = controls_fixture()
    report = audit_controls(raw, **kwargs)
    assert report["qualified"] is True, report
    assert report["artifact_valid"] is report["capture_complete"] is True
    assert [len(report[k]) for k in ("time_controls", "zero_ode_controls", "outside_time_controls", "origin_challenges")] == [24, 24, 2, 4]
    assert report["direct_internal_observation"] is report["target_closure"] is report["physical_validation"] is False
    assert all(v["epoch_gate_passed"] is False and v["domain"]["domain_valid"] is False for v in report["outside_time_controls"])


@pytest.mark.parametrize("kind", ["time_controls", "zero_ode_controls"])
def test_every_auxiliary_coordinate_is_checked(kind: str) -> None:
    raw, kwargs = controls_fixture()
    raw[kind][2]["history"][1]["local_si_hex"][0] = 9.0.hex()
    report = audit_controls(raw, **kwargs)
    assert report["artifact_valid"] is False
    assert report["qualified"] is False


@pytest.mark.parametrize("change", ["backend-initial", "backend-processing", "backend-source", "missing-gate",
    "type-equality", "native-key", "scope", "settings", "origin-bool", "origin-mutation", "origin-error",
    "outside-capsule", "outside-error", "outside-predecessor", "missing-control", "reordered-control", "sources", "pins", "old-input"])
def test_semantic_custody_and_backend_tampering_fails_closed(change: str) -> None:
    raw, kwargs = controls_fixture()
    row = raw["zero_ode_controls"][3]
    if change == "backend-initial":
        row["backend"]["initial_state_hex"][2] = 7.0.hex()
    elif change == "backend-processing":
        row["backend"]["set_integrated_result"] = 0
    elif change == "backend-source":
        row["backend"]["source_sha256"][next(iter(row["backend"]["source_sha256"]))] = "0" * 64
    elif change == "missing-gate":
        row["epoch_witnesses"].pop(0)
    elif change == "type-equality":
        row["epoch_witnesses"][0]["results"]["not_equal"]["value"] = 0
    elif change == "native-key":
        row["end_native"]["seconds_into_period_hex"] = (2**-42).hex()
    elif change == "scope":
        row["capsule"]["scope"]["metadata"]["index"] = True
    elif change == "settings":
        row["capsule"]["settings"]["after"]["constructor"]["settings"]["initial_step_s"] = 1.0
    elif change == "origin-bool":
        raw["origin_challenges"][0]["binding"]["body_identity_checked"] = 1
    elif change == "origin-mutation":
        raw["origin_challenges"][-1]["after"]["state_si_hex"][0] = raw["origin_challenges"][-1]["before"]["state_si_hex"][0]
    elif change == "origin-error":
        raw["origin_challenges"][1]["original_error"] = None
    elif change == "outside-capsule":
        raw["outside_time_controls"][0]["capsule"] = {}
    elif change == "outside-error":
        raw["outside_time_controls"][0]["original_error"]["message"] = "later invented cause"
    elif change == "outside-predecessor":
        raw["outside_time_controls"][0]["known_predecessor"]["seconds_into_period_hex"] = (2**-41).hex()
    elif change == "missing-control":
        raw["time_controls"].pop()
    elif change == "reordered-control":
        raw["zero_ode_controls"][:2] = reversed(raw["zero_ode_controls"][:2])
    elif change == "sources":
        raw["source_sha256"][next(iter(raw["source_sha256"]))] = "0" * 64
    elif change == "pins":
        raw["installed_sha256"].pop(next(iter(raw["installed_sha256"])))
    elif change == "old-input":
        kwargs["expected_inputs_sha256"] = "8bec76c5d74149d3b0b7da785e4c268d5c8b9ec663b4b17a0c19c266e16dc297"
        raw["inputs_sha256"] = kwargs["expected_inputs_sha256"]
    report = audit_controls(raw, **kwargs)
    assert report["artifact_valid"] is report["qualified"] is False, (change, report)


@pytest.mark.parametrize("field,value", [("stage", "E43.3"), ("kind", "other-method"),
                                        ("frozen_inputs_sha256", "0" * 64)])
def test_coherently_rewritten_control_identity_is_still_refused(field: str, value: str) -> None:
    raw, kwargs = controls_fixture()
    row = raw["time_controls"][0]
    row["identity"][field] = value
    # Keep capsule and all epoch witnesses coherent; the external frozen
    # invocation still must win over self-declared receipt agreement.
    row["capsule"]["identity"][field] = value
    row["epoch_witness"]["identity"][field] = value
    for gate in row["epoch_witnesses"]:
        gate["identity"][field] = value
    row["capsule"]["epoch_witness"]["sha256"] = sha256(_encoded(row["epoch_witness"])).hexdigest()
    report = audit_controls(raw, **kwargs)
    assert report["qualified"] is report["artifact_valid"] is False


def test_honest_incomplete_replay_is_valid_retained_evidence_without_authority() -> None:
    raw, kwargs = controls_fixture()
    capsule = raw["zero_ode_controls"][0]["capsule"]
    capsule["capture"] = {"status": "incomplete", "errors": [
        {"stage": "replay", "type": "builtins.RuntimeError", "message": "unavailable"}]}
    capsule["replay"] = None
    report = audit_controls(raw, **kwargs)
    assert report["artifact_valid"] is True, report
    assert report["capture_complete"] is report["qualified"] is False
    assert report["first_error"]["type"] == "IncompleteNativeControls"


def test_explicit_closed_negative_oracles_and_first_predicate_priority() -> None:
    raw, kwargs = controls_fixture()
    report = audit_controls(raw, **kwargs)
    tiny, odd = report["outside_time_controls"]
    assert tiny["source_sequence"]["scalar_step_hex"] == 3600.0.hex()
    assert tiny["source_sequence"]["inplace_result"]["full_periods"] == 1
    assert tiny["source_sequence"]["inplace_result"]["seconds_into_period_hex"] == (2**-42).hex()
    assert odd["source_sequence"]["scalar_step_hex"] == 1.0.hex()
    assert odd["source_sequence"]["inplace_result"]["full_periods"] == 0
    assert odd["source_sequence"]["inplace_result"]["seconds_into_period_hex"] == 1.0.hex()
    for value in raw["outside_time_controls"]:
        gate = value["epoch_witness"]
        assert gate["predicates"] == {"equal_is_not_true": _scalar(True)}
        assert gate["original_error"] == value["original_error"]
        assert value["capsule"] is None
    assert Fraction(2**-42) > 0
    assert float(Fraction(3600) + Fraction(2**-42)) == 3600.0


@pytest.mark.parametrize("coordinate", range(7))
def test_backend_native_initial_getter_checks_all_seven_words(coordinate: int) -> None:
    raw, kwargs = controls_fixture()
    raw["time_controls"][0]["backend"]["initial_state_hex"][coordinate] = 11.0.hex()
    report = audit_controls(raw, **kwargs)
    assert report["artifact_valid"] is report["qualified"] is False


def test_auditor_does_not_mutate_raw_evidence_or_external_authority() -> None:
    raw, kwargs = controls_fixture()
    before = json.dumps([raw, kwargs], sort_keys=True, allow_nan=False)
    assert audit_controls(raw, **kwargs)["qualified"] is True
    assert json.dumps([raw, kwargs], sort_keys=True, allow_nan=False) == before


def test_import_is_cold_and_scientific_runtime_free() -> None:
    import subprocess
    import sys

    code = """import sys
from importlib.abc import MetaPathFinder
class Guard(MetaPathFinder):
 def find_spec(self, fullname, path=None, target=None):
  if fullname.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy'):
   raise RuntimeError('forbidden scientific import: '+fullname)
sys.meta_path.insert(0, Guard())
from space_nav.research_native_epoch.ladder_controls_audit import audit_controls
assert callable(audit_controls)
assert not any(k.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for k in sys.modules)
"""
    result = subprocess.run([sys.executable, "-IB", "-c", code], capture_output=True, check=False)
    assert result.returncode == 0, result.stderr.decode()


def test_v3_preserves_executed_v2_and_adds_only_declared_native_dependencies() -> None:
    old_path = ROOT / "docs/adr/experiments/0450-checkpoint-controlled-inputs-v2.json"
    old_raw = old_path.read_bytes()
    assert sha256(old_raw).hexdigest() == "bac75ea3e1017b66d8d7463915f552730697302d6aeb519dc89d24bf3dc949f7"
    old, new = json.loads(old_raw), _read(INPUTS_PATH)
    assert new["supersedes_executed_inputs_sha256"] == sha256(old_raw).hexdigest()
    for key in ("constant_controls", "constant_state_hex", "qualification_backend", "outside_time_controls",
                "origin_challenge_ids", "design_sha256", "trial_sha256", "plan_sha256"):
        assert new[key] == old[key]
    fixture = dict(new["fixture"])
    declaration = fixture.pop("environment_dependencies")
    assert fixture == old["fixture"]
    assert declaration["force_change"] is False
    assert len(declaration["outputs"]) == 2
    assert len(new["installed_dependency_sha256"]) == 8
    assert old_path.read_bytes() == old_raw


@pytest.mark.parametrize("change", ["ancestry", "old-draft", "missing-declaration", "zero-gm-force", "force-flag",
    "missing-velocity", "output-order", "wrong-body", "wrong-frame", "late-add-helper", "missing-pin", "wrong-pin"])
def test_v3_dependency_declaration_and_ancestry_are_strict_external_authority(change: str) -> None:
    raw, kwargs = controls_fixture()
    data = kwargs["expected_inputs"]
    dependency = data["fixture"]["environment_dependencies"]
    if change == "ancestry":
        data["supersedes_executed_inputs_sha256"] = "0" * 64
    elif change == "old-draft":
        data["supersedes_unexecuted_draft_sha256"] = "0" * 64
    elif change == "missing-declaration":
        del data["fixture"]["environment_dependencies"]
    elif change == "zero-gm-force":
        data["fixture"]["forces"]["gravity"] = True
    elif change == "force-flag":
        dependency["force_change"] = 0
    elif change == "missing-velocity":
        dependency["outputs"].pop()
    elif change == "output-order":
        dependency["outputs"].reverse()
    elif change == "wrong-body":
        dependency["outputs"][0]["body"] = "Mars"
    elif change == "wrong-frame":
        dependency["outputs"][1]["relative_body"] = "Earth"
    elif change == "late-add-helper":
        dependency["factory"] = "add_dependent_variable_settings"
    elif change == "missing-pin":
        data["installed_dependency_sha256"].pop(next(iter(data["installed_dependency_sha256"])))
    elif change == "wrong-pin":
        data["installed_dependency_sha256"][next(iter(data["installed_dependency_sha256"]))] = "0" * 64
    report = audit_controls(raw, **kwargs)
    assert report["qualified"] is report["artifact_valid"] is False, (change, report)


def test_previously_executed_v2_cannot_supply_new_execution_authority() -> None:
    raw, kwargs = controls_fixture()
    kwargs["expected_inputs"] = _read("docs/adr/experiments/0450-checkpoint-controlled-inputs-v2.json")
    kwargs["expected_inputs_sha256"] = "bac75ea3e1017b66d8d7463915f552730697302d6aeb519dc89d24bf3dc949f7"
    raw["inputs_sha256"] = kwargs["expected_inputs_sha256"]
    report = audit_controls(raw, **kwargs)
    assert report["artifact_valid"] is report["qualified"] is False
    assert "only the final frozen E44 controls" in report["first_error"]["message"]

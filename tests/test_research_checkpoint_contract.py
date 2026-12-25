"""Independent exact E44 scalar controls and frozen saved-input admission."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from math import nextafter
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_native_epoch.audit import _CLOCK
from space_nav.research_native_epoch.ladder_arithmetic import audit_endpoint, source_domain
from space_nav.research_native_epoch.ladder_contract import (
    CheckpointContractError, DESIGN_PATH, DESIGN_SHA256, METHOD_ID, PROFILE_IDS,
    TRIAL_PATH, TRIAL_SHA256, admit_static, plan, profile_settings, validate_segment,
)
from checkpoint_ci_admission import exception_line, checkpoint_installed_refusal, static_checkpoint_bundle


REPO = Path(__file__).resolve().parents[1]
_NATIVE = "tudatpy.kernel.astro.time_representation.Time"
_BUILDER = "485a03da76665c9e511b3bc345fc5a640b08e3862ace878af32dcfa1e93cb61a"
_WORDS = [value.hex() for value in (1.0, -2.0, 3.0, -4.0, 5.0, -6.0, 2000.0)]


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def _trial() -> dict[str, Any]:
    return _read(REPO / TRIAL_PATH)


def _components(periods: int, seconds: float) -> dict[str, Any]:
    return {"full_periods": periods, "seconds_into_period_hex": seconds.hex()}


def _scalar(value: Any) -> dict[str, Any]:
    if type(value) is float:
        return {"type": "builtins.float", "status": "finite", "hex": value.hex()}
    return {"type": f"builtins.{type(value).__name__}", "status": "value", "value": value}


def _native(periods: int, seconds: float) -> dict[str, Any]:
    return {"type": _NATIVE, "status": "exact", **_components(periods, seconds),
            "roundtrip": {"equal": _scalar(True), "zero_native_equal": _scalar(True),
                          "zero_projected": _scalar(0.0)}}


def _digest(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _encoded(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def _settings(profile: str, coast: bool) -> dict[str, Any]:
    return {"coupled_type": "controlled.MultiTypePropagatorSettings", "processing_type": "controlled.Processing",
            "integrator_type": "controlled.Integrator", "results_save_frequency_in_steps": _scalar(1),
            "results_save_frequency_in_seconds": {"type": "builtins.float", "status": "nonfinite", "value": "nan"},
            "constructor": {"origin": "source-pinned-builder-argument", "native_readback": "unavailable",
                            "builder_source": "src/space_nav/trajectory.py", "builder_sha256": _BUILDER,
                            "settings": profile_settings(profile, coast=coast),
                            "assess_termination_on_minor_steps": _scalar(False),
                            "integrator_matches_argument": _scalar(True)}}


def _endpoint(index: int, role: str = "T2", *, refused: bool = False) -> dict[str, Any]:
    # Independent analytic oracle: the final native step is exactly +0.5 s.
    # No production source model is used to manufacture the expected result.
    segment = plan(_trial())["segments"][index]
    target = segment["target_native"]
    hour, seconds = target["full_hours"], float.fromhex(target["seconds_into_hour_hex"])
    previous_hour, previous_seconds = (hour - 1, 3599.5) if seconds == 0 else (hour, seconds - 0.5)
    before, expected = _native(previous_hour, previous_seconds), _native(hour, seconds)
    actual = _native(hour, seconds + 2**-41) if refused else deepcopy(expected)
    actual_seconds = float.fromhex(actual["seconds_into_period_hex"])
    projected = float(Fraction(hour * 3600) + Fraction(actual_seconds))
    previous_projected = float(Fraction(previous_hour * 3600) + Fraction(previous_seconds))
    start = segment["start_epoch_tdb_s_hex"]
    identity = {"stage": "artificial-e44-no-native", "source_sha256": {"src/space_nav/trajectory.py": _BUILDER},
                "terminal_bridge_sha256": "a" * 64}
    scope = {"arc": segment["name"], "arc_ordinal": index, "incoming": list(_WORDS),
             "origin": [0.0.hex()] * 3, "boundary": "end",
             "metadata": {"index": index, "profile": PROFILE_IDS[0 if role == "T2" else 1],
                          "start_epoch_tdb_s_hex": start, "end_epoch_tdb_s_hex": segment["end_epoch_tdb_s_hex"],
                          "logical_arc": segment["logical_arc"], "coast_ordinal": segment["coast_ordinal"],
                          "origin_slot": segment["origin_slot"], "method_id": METHOD_ID}}
    error = None if not refused else {"type": "builtins.ValueError",
        "message": "actual native boundary differs from the scheduled constructor"}
    epoch = {"schema": "ariadna-native-epoch-check-v1", "identity": identity, "clock": deepcopy(_CLOCK),
             "scope": scope, "ordinal": 3 * index + 2, "kind": "exact-receipt",
             "scheduled": _scalar(float.fromhex(segment["end_epoch_tdb_s_hex"])),
             "stages": ["constructor", "equality", "subtraction", "offset", "projection", "predicates"],
             "operation_stage": "predicates", "operands": {"actual": actual, "expected": expected,
                "difference": _native(0, 2**-41 if refused else 0.0)},
             "results": {"equal": _scalar(not refused), "not_equal": None,
                         "offset": _scalar(2**-41 if refused else 0.0), "projected": _scalar(projected)},
             "predicates": {"equal_is_not_true": _scalar(refused)},
             "verdict": "refused" if refused else "passed", "original_error": error,
             "capture": {"status": "complete", "errors": []}}
    if not refused:
        epoch["predicates"].update({key: _scalar(False) for key in (
            "offset_is_not_zero", "projected_not_float", "projected_word_differs")})
    epochs = [start, previous_projected.hex(), projected.hex()]
    local_rows = [{"epoch_tdb_s_hex": word, "local_si_hex": list(_WORDS)} for word in epochs]
    history = [{"epoch": word, "vehicle": list(_WORDS)} for word in epochs]
    def tail(ordinal: int, native: dict[str, Any], projected_word: str) -> dict[str, Any]:
        return {"ordinal": ordinal, "native": native, "projected": _scalar(float.fromhex(projected_word)),
                "local_si_hex": list(_WORDS), "ssb_si_hex": list(_WORDS)}
    replay = {"kind": "fresh-clone-bound-inplace", "subtraction_kind": "component-constructed-internal-model",
              "scheduled": expected, "subtraction": _native(0, 0.5), "scalar_step": _scalar(0.5),
              "step_time": _native(0, 0.5), "clone_before": before, "returned": _scalar(None),
              "returned_native": None, "return_is_clone": _scalar(False), "clone_after": expected,
              "saved_predecessor_after": before, "saved_terminal_after": actual}
    capsule = {"schema": "ariadna-native-terminal-capsule-v1", "identity": identity, "clock": deepcopy(_CLOCK),
               "scope": scope, "ordinal": index, "epoch_witness": {"ordinal": epoch["ordinal"],
                  "path": f"epoch-check-{epoch['ordinal']:08d}.json", "sha256": sha256(_encoded(epoch)).hexdigest(),
                  "verdict": epoch["verdict"], "original_error": error},
               "settings": {"before": _settings(role, index != 0), "after": _settings(role, index != 0)},
               "saved": {"count": 3, "direction": 1, "order": "integration-native", "ordinals": [1, 2],
                  "adjacent": True, "terminal_is_epoch_actual": _scalar(True),
                  "predecessor": tail(1, before, epochs[1]), "terminal": tail(2, actual, epochs[2]),
                  "ordered_local_rows": local_rows, "ordered_local_rows_sha256": _digest(local_rows),
                  "ordered_ssb_rows_sha256": _digest([
                      {"epoch_tdb_s_hex": h["epoch"], "vehicle": h["vehicle"]} for h in history])},
               "replay": replay, "capture": {"status": "complete", "errors": []},
               "bridge": {"status": "unqualified-saved-predecessor", "qualification": None}}
    bridge = {"schema": "ariadna-native-terminal-bridge-audit-v1", "artifact_valid": True, "qualified": True,
              "direct_internal_observation": False, "inputs_schema": "ariadna-e43-frozen-native-control-inputs-v2",
              "qualification_backend": "seven-auxiliary-mass-coordinates-zero-rate-v1",
              "canonical_record_sha256": identity["terminal_bridge_sha256"]}
    return deepcopy({"record": capsule, "segment": segment, "expected_scope": scope,
                     "expected_identity": identity, "expected_history": history,
                     "expected_epoch_witness": epoch, "bridge_qualification": bridge})


def cold_static_admission() -> subprocess.CompletedProcess[bytes]:
    """Keep the original cold native-free admission and constructor assertions."""
    code = """import sys
from importlib.abc import MetaPathFinder
from pathlib import Path
class Guard(MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy'):
   raise AssertionError('forbidden import '+fullname)
sys.meta_path.insert(0,Guard())
from space_nav.research_native_epoch.ladder_contract import admit_static
from space_nav.research_native_epoch.ladder_arithmetic import source_domain
try:
 bundle=admit_static(Path(sys.argv[1]))
 assert len(bundle['plan']['segments'])==25
finally:
 assert not any(k.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for k in sys.modules)
 print('static-science-imports:0',flush=True)
"""
    return subprocess.run([sys.executable, "-IB", "-c", code, str(REPO)], capture_output=True, check=False)


def test_actual_static_admission_is_native_free_and_constructor_complete() -> None:
    bundle = static_checkpoint_bundle(REPO)
    assert len(bundle['plan']['segments']) == 25
    refusal = checkpoint_installed_refusal(bundle)
    result = cold_static_admission()
    assert result.stdout == b'static-science-imports:0\n'
    if refusal is None:
        assert result.returncode == 0, result.stderr.decode()
    else:
        assert result.returncode != 0
        assert result.stderr.decode().splitlines()[-1] == exception_line(refusal)


@pytest.mark.archive
def test_strict_historical_checkpoint_static_admission_positive() -> None:
    result = cold_static_admission()
    assert result.returncode == 0, result.stderr.decode()
    assert result.stdout == b'static-science-imports:0\n'


def test_plan_binds_actual_case39_and_unchanged_profile_words() -> None:
    design = _read(REPO / DESIGN_PATH)
    trial = _trial()
    assert sha256((REPO / DESIGN_PATH).read_bytes()).hexdigest() == DESIGN_SHA256
    assert sha256((REPO / TRIAL_PATH).read_bytes()).hexdigest() == TRIAL_SHA256
    recipe = plan(trial)
    assert recipe["profiles"] == design["profiles"]
    assert len(recipe["segments"]) == 25
    assert [s["ordinal"] for s in recipe["segments"]] == list(range(25))
    assert [s["coast_ordinal"] for s in recipe["segments"]] == list(range(25))
    assert recipe["segments"][-1]["end_epoch_tdb_s_hex"] == trial["epochs"][2]
    assert recipe["segments"][-1]["target_native"] == design["schedule"]["coast_stops"][-1]["native_constructor"]
    for segment in recipe["segments"][1:]:
        stop = design["schedule"]["coast_stops"][segment["ordinal"] - 1]
        assert segment["end_epoch_tdb_s_hex"] == stop["scheduled_tdb_s_hex"]
        assert segment["target_native"] == stop["native_constructor"]
    assert profile_settings("T3", coast=True)["relative_tolerance"] == 1e-14
    assert profile_settings("T3", coast=True)["maximum_step_s"] == 2700.0
    assert recipe["target_closure"] is False and recipe["physical_validation"] is False
    recipe["segments"][1]["target_native"]["full_hours"] = 0
    assert plan(trial)["segments"][1]["target_native"]["full_hours"] == 272554


@pytest.mark.parametrize("field", ["controls_hex", "epochs", "phase_hex"])
def test_reference_or_changed_trial_cannot_substitute(field: str) -> None:
    trial = _trial()
    trial[field] = "wrong" if field == "phase_hex" else ["0x0.0p+0"] * len(trial[field])
    with pytest.raises(ValueError, match="case39"):
        plan(trial)


@pytest.mark.parametrize("field,value", [("ordinal", True), ("index", 2), ("origin_slot", False),
    ("coast_ordinal", 2), ("endpoint_kind", "burn"), ("end_epoch_tdb_s_hex", "nan")])
def test_segment_requires_exact_typed_frozen_record(field: str, value: Any) -> None:
    segment = plan(_trial())["segments"][1]
    segment[field] = value
    with pytest.raises(ValueError):
        validate_segment(segment)


def test_static_admission_refuses_changed_design_or_selected_trial(tmp_path: Path) -> None:
    design = tmp_path / DESIGN_PATH
    design.parent.mkdir(parents=True)
    design.write_bytes(b"{}\n")
    with pytest.raises(CheckpointContractError, match="design digest"):
        admit_static(tmp_path)
    design.write_bytes((REPO / DESIGN_PATH).read_bytes())
    trial = tmp_path / TRIAL_PATH
    trial.parent.mkdir(parents=True)
    trial.write_bytes(b"{}\n")
    with pytest.raises(CheckpointContractError, match="retained input"):
        admit_static(tmp_path)


@pytest.mark.parametrize("p", [0.0, -0.0, 1e-5, 1.0, 1800.0, 3599.5, nextafter(3600.0, 0.0)])
def test_hour_lemma_independent_known_target(p: float) -> None:
    report = source_domain(_components(272554, 0.0), _components(272553, p), endpoint_kind="exact-hour")
    assert report["artifact_valid"] and report["domain_valid"], report
    assert report["modeled_endpoint_matches_target"] is True
    assert report["model"]["saved_after_copy"]["full_periods"] == 272554
    assert report["model"]["saved_after_copy"]["seconds_into_period_hex"] == 0.0.hex()
    assert report["model"]["result_minus_target_s_rational"] == "0"


@pytest.mark.parametrize("p", [0.0, -0.0, 2**-42, 0.5, 1024.0,
    float.fromhex("0x1.2dabd6ab00000p+10"), float.fromhex("0x1.2dabd6ab00000p+11")])
def test_even_final_partial_broad_domain(p: float) -> None:
    target = float.fromhex("0x1.2dabd6ab00000p+11")
    report = source_domain(_components(272576, target), _components(272576, p),
                           endpoint_kind="final-same-hour-even")
    assert report["artifact_valid"] and report["domain_valid"], report
    assert report["modeled_endpoint_matches_target"] is True
    assert report["model"]["saved_after_copy"]["seconds_into_period_hex"] == target.hex()


def test_tiny_hour_and_odd_final_counterexamples_are_not_projected_success() -> None:
    tiny = source_domain(_components(1, 0.0), _components(0, 2**-42), endpoint_kind="exact-hour")
    assert tiny["artifact_valid"] and not tiny["domain_valid"]
    assert tiny["modeled_endpoint_matches_target"] is False
    assert tiny["model"]["internal_difference"]["seconds_into_period_hex"] == 3600.0.hex()
    assert tiny["model"]["saved_after_copy"]["seconds_into_period_hex"] == (2**-42).hex()
    odd = source_domain(_components(0, float.fromhex("0x1.0000000000001p+0")),
                        _components(0, 2**-53), endpoint_kind="final-same-hour-even")
    assert odd["artifact_valid"] and not odd["domain_valid"]
    assert odd["modeled_endpoint_matches_target"] is False
    assert odd["model"]["saved_after_copy"]["seconds_into_period_hex"] == 1.0.hex()
    assert Fraction(odd["model"]["result_minus_target_s_rational"]) == -Fraction(1, 2**52)


@pytest.mark.parametrize("value", [True, -(2**31) - 1, 2**31, 1.0])
def test_domain_rejects_noncanonical_period_types_or_range(value: Any) -> None:
    report = source_domain({"full_periods": value, "seconds_into_period_hex": 0.0.hex()},
                           _components(0, 1.0), endpoint_kind="exact-hour")
    assert report["artifact_valid"] is False and report["domain_valid"] is False


@pytest.mark.parametrize("word", [True, "nan", "inf", "0x1p+0", (-1.0).hex(), 3600.0.hex()])
def test_domain_rejects_invalid_missing_or_noncanonical_words(word: Any) -> None:
    report = source_domain(_components(1, 0.0), {"full_periods": 0, "seconds_into_period_hex": word},
                           endpoint_kind="exact-hour")
    assert report["artifact_valid"] is False and report["domain_valid"] is False


@pytest.mark.parametrize("index", [0, 1, 24])
@pytest.mark.parametrize("role", ["T2", "T3"])
def test_endpoint_qualified_only_after_original_gate_rows_profile_and_bridge(index: int, role: str) -> None:
    kwargs = _endpoint(index, role)
    before = deepcopy(kwargs)
    report = audit_endpoint(**kwargs)
    assert report["artifact_valid"] and report["capture_complete"], report
    assert report["epoch_gate_passed"] and report["domain_valid"]
    assert report["qualified_for_next_dispatch"]
    assert report["conditional_internal_attribution"] and not report["direct_internal_observation"]
    assert kwargs == before


def test_original_refusal_stays_first_even_when_later_profile_proof_is_bad() -> None:
    kwargs = _endpoint(24, refused=True)
    report = audit_endpoint(**kwargs)
    assert report["artifact_valid"] and report["epoch_gate_passed"] is False, report
    assert not report["qualified_for_next_dispatch"]
    assert report["first_error"] == kwargs["expected_epoch_witness"]["original_error"]
    for side in ("before", "after"):
        kwargs["record"]["settings"][side]["constructor"]["settings"]["minimum_step_s"] = 1.0
    bad = audit_endpoint(**kwargs)
    assert not bad["artifact_valid"] and not bad["qualified_for_next_dispatch"]
    assert bad["first_error"] == report["first_error"]


def test_incomplete_capture_and_absent_bridge_cannot_admit_next_segment() -> None:
    kwargs = _endpoint(1)
    kwargs["bridge_qualification"] = None
    report = audit_endpoint(**kwargs)
    assert report["artifact_valid"] and report["epoch_gate_passed"]
    assert not report["qualified_for_next_dispatch"] and not report["conditional_internal_attribution"]
    kwargs = _endpoint(1)
    kwargs["record"]["capture"] = {"status": "incomplete", "errors": [
        {"stage": "replay", "type": "builtins.RuntimeError", "message": "unavailable"}]}
    kwargs["record"]["replay"] = None
    report = audit_endpoint(**kwargs)
    assert report["artifact_valid"] and not report["capture_complete"], report
    assert not report["qualified_for_next_dispatch"] and report["classification"] == "capture-incomplete"


@pytest.mark.parametrize("reason", ["scope", "typed-index", "profile", "settings", "row", "epoch", "bridge"])
def test_endpoint_semantic_tamper_fails_closed(reason: str) -> None:
    kwargs = _endpoint(1)
    if reason == "scope":
        kwargs["expected_scope"]["arc"] = "day-coast"
    elif reason == "typed-index":
        kwargs["expected_scope"]["metadata"]["index"] = True
    elif reason == "profile":
        kwargs["expected_scope"]["metadata"]["profile"] = "T2"
    elif reason == "settings":
        for side in ("before", "after"):
            kwargs["record"]["settings"][side]["constructor"]["settings"]["maximum_step_s"] = 2700.0
    elif reason == "row":
        kwargs["record"]["saved"]["ordered_local_rows"][0]["local_si_hex"][0] = 2.0.hex()
    elif reason == "epoch":
        kwargs["expected_epoch_witness"]["results"]["equal"]["value"] = 1
    else:
        kwargs["bridge_qualification"]["qualified"] = 1
    report = audit_endpoint(**kwargs)
    assert not report["artifact_valid"] and not report["qualified_for_next_dispatch"], report


def test_missing_initial_row_refuses_even_with_consistent_recomputed_row_digests() -> None:
    kwargs = _endpoint(1)
    saved = kwargs["record"]["saved"]
    saved["count"] = 2
    saved["ordinals"] = [0, 1]
    saved["predecessor"]["ordinal"] = 0
    saved["terminal"]["ordinal"] = 1
    saved["ordered_local_rows"] = saved["ordered_local_rows"][1:]
    saved["ordered_local_rows_sha256"] = _digest(saved["ordered_local_rows"])
    kwargs["expected_history"] = kwargs["expected_history"][1:]
    saved["ordered_ssb_rows_sha256"] = _digest([
        {"epoch_tdb_s_hex": row["epoch"], "vehicle": row["vehicle"]} for row in kwargs["expected_history"]])
    report = audit_endpoint(**kwargs)
    assert not report["artifact_valid"] and not report["qualified_for_next_dispatch"], report
    assert "first saved row" in report["errors"][0]["message"]


@pytest.mark.parametrize("kind", [True, None, float("nan"), object()])
def test_invalid_kind_still_returns_honest_json_report(kind: Any) -> None:
    report = source_domain(_components(1, 0.0), _components(0, 1.0), endpoint_kind=kind)
    assert report["artifact_valid"] is False and report["domain_valid"] is False
    json.dumps(report, allow_nan=False)


def test_negative_epoch_period_is_valid_forward_arithmetic_not_invalid_input() -> None:
    report = source_domain(_components(-1, 0.0), _components(-2, 3599.5), endpoint_kind="exact-hour")
    assert report["artifact_valid"] and report["domain_valid"]
    assert report["modeled_endpoint_matches_target"] is True



def test_outside_sufficient_domain_does_not_mean_mathematical_impossibility() -> None:
    report = source_domain(_components(1, 0.0), _components(0, 2**-41), endpoint_kind="exact-hour")
    assert report["artifact_valid"] and report["modeled_endpoint_matches_target"] is True
    assert report["domain_valid"] is False


def test_nonfinite_extra_trial_values_are_not_silently_discarded() -> None:
    trial = _trial()
    trial["analytic_reserve_kg"] = float("nan")
    with pytest.raises(ValueError):
        plan(trial)

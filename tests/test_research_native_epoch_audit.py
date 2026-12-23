"""Artificial independent witnesses for the cold native-epoch auditor."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import math
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_native_epoch import audit


def _scalar(value: Any) -> dict[str, Any]:
    if type(value) is float:
        return {"type": "builtins.float", "status": "finite", "hex": value.hex()}
    return {"type": f"builtins.{type(value).__name__}", "status": "value", "value": value}


def _native(periods: int, seconds: float) -> dict[str, Any]:
    return {"type": "tudatpy.kernel.astro.time_representation.Time", "status": "exact",
            "full_periods": periods, "seconds_into_period_hex": seconds.hex(),
            "roundtrip": {"equal": _scalar(True), "zero_native_equal": _scalar(True),
                          "zero_projected": _scalar(0.0)}}


def _record(*, residual_s: float = 0.0, scheduled_s: float = 979_200_500.0) -> dict[str, Any]:
    # This artificial producer uses host binary64 arithmetic. The independent
    # auditor instead rounds rational significands using explicitly chosen bits.
    periods = math.floor(scheduled_s / 3600.0)
    expected_s = scheduled_s - 3600.0 * periods
    actual_s = expected_s + residual_s
    delta_s = actual_s - expected_s
    delta_periods = math.floor(delta_s / 3600.0)
    native_delta_s = delta_s - 3600.0 * delta_periods
    equal = actual_s == expected_s
    predicates = {"equal_is_not_true": _scalar(not equal)}
    if equal:
        predicates.update(offset_is_not_zero=_scalar(False), projected_not_float=_scalar(False),
                          projected_word_differs=_scalar(False))
    return {
        "schema": "ariadna-native-epoch-check-v1", "identity": {"invocation": "artificial-01"},
        "clock": deepcopy(audit._CLOCK), "ordinal": 0,
        "scope": {"arc": "day-coast", "arc_ordinal": 1,
                  "incoming": [value.hex() for value in (1., 2., 3., 4., 5., 6., 1500.)],
                  "origin": [0.0.hex()] * 3, "metadata": {"profile": "artificial",
                      "start_epoch_tdb_s_hex": (scheduled_s - 1.0).hex(),
                      "end_epoch_tdb_s_hex": scheduled_s.hex()}, "boundary": "end"},
        "kind": "exact-receipt", "scheduled": _scalar(scheduled_s),
        "stages": ["constructor", "equality", "subtraction", "offset", "projection", "predicates"],
        "operation_stage": "predicates",
        "operands": {"actual": _native(periods, actual_s), "expected": _native(periods, expected_s),
                     "difference": _native(delta_periods, native_delta_s)},
        "results": {"equal": _scalar(equal), "not_equal": None,
                    "offset": _scalar(delta_periods * 3600.0 + native_delta_s),
                    "projected": _scalar(periods * 3600.0 + actual_s)},
        "predicates": predicates, "verdict": "passed" if equal else "refused",
        "original_error": None if equal else {"type": "builtins.ValueError",
            "message": "actual native boundary differs from the scheduled constructor"},
        "capture": {"status": "complete", "errors": []},
    }


def _native_start(record: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(record)
    unequal = not result["results"]["equal"]["value"]
    result["kind"] = "native-start"
    result["scope"]["boundary"] = "start"
    result["scope"]["metadata"]["start_epoch_tdb_s_hex"] = result["scheduled"]["hex"]
    result["scope"]["metadata"]["end_epoch_tdb_s_hex"] = (float.fromhex(result["scheduled"]["hex"]) + 1.0).hex()
    result["stages"] = ["history", "constructor", "inequality", "predicates"]
    result["operands"]["difference"] = None
    result["results"] = {"equal": None, "not_equal": _scalar(unequal), "offset": None, "projected": None}
    result["predicates"] = {"native_history_empty": _scalar(False), "native_start_differs": _scalar(unequal)}
    if unequal:
        result["original_error"]["message"] = "native day-coast start differs from the common constructor epoch"
    return result


def test_exact_receipt_and_external_binding_are_distinct_from_epoch_acceptance() -> None:
    record = _record()
    result = audit.audit_capture(record, expected_scope=record["scope"], expected_identity=record["identity"])
    assert result["artifact_valid"] and result["capture_complete"] and result["exact_witness_valid"]
    assert result["epoch_gate_passed"] is True
    assert result["identity_bound"] and result["scope_bound"]
    assert result["witnesses"]["mathematical_actual_minus_expected_s"] == "0"
    assert len(result["canonical_record_sha256"]) == 64
    assert not audit.audit_capture(record, expected_identity={"invocation": "different"})["artifact_valid"]
    wrong_scope = deepcopy(record["scope"])
    wrong_scope["boundary"] = "start"
    assert not audit.audit_capture(record, expected_scope=wrong_scope)["artifact_valid"]


def test_coincident_projected_labels_do_not_certify_native_equality() -> None:
    record = _record(residual_s=2.0**-27)
    assert record["results"]["projected"] == record["scheduled"]
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and result["epoch_gate_passed"] is False
    assert result["first_error"] == record["original_error"]
    assert result["witnesses"]["failed_predicate"] == "equal_is_not_true"
    assert result["witnesses"]["mathematical_actual_minus_expected_s"] == str(Fraction(1, 2**27))


@pytest.mark.parametrize("native_start", [False, True])
def test_signed_zero_components_compare_equal_but_projection_preserves_source_sign_rule(native_start: bool) -> None:
    record = _record(scheduled_s=0.0)
    record["operands"]["actual"]["seconds_into_period_hex"] = (-0.0).hex()
    record["operands"]["difference"]["seconds_into_period_hex"] = (-0.0).hex()
    if native_start:
        record = _native_start(record)
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and result["epoch_gate_passed"] is True
    assert result["witnesses"]["actual"]["seconds_into_period_hex"] == (-0.0).hex()


def test_negative_zero_scheduled_word_refuses_unchanged_projection_gate() -> None:
    record = _record(scheduled_s=-0.0)
    record["operands"]["expected"]["seconds_into_period_hex"] = (-0.0).hex()
    record["results"]["projected"] = _scalar(0.0)
    record["predicates"]["projected_word_differs"] = _scalar(True)
    record["verdict"] = "refused"
    record["original_error"] = {"type": "builtins.ValueError",
        "message": "actual native boundary differs from the scheduled constructor"}
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and result["epoch_gate_passed"] is False
    assert result["witnesses"]["failed_predicate"] == "projected_word_differs"


@pytest.mark.parametrize("member", ["equal", "zero_native_equal"])
def test_lossless_proof_requires_literal_true_not_numeric_one(member: str) -> None:
    record = _record()
    record["operands"]["actual"]["roundtrip"][member] = _scalar(1)
    result = audit.audit_capture(record)
    assert not result["artifact_valid"]
    assert "literally True" in result["errors"][0]["message"]


def test_original_equality_result_type_is_retained_and_refused_as_unsupported_operator() -> None:
    record = _record()
    record["results"]["equal"] = _scalar(1)
    record["predicates"] = {"equal_is_not_true": _scalar(True)}
    record["verdict"] = "refused"
    record["original_error"] = {"type": "builtins.ValueError",
        "message": "actual native boundary differs from the scheduled constructor"}
    result = audit.audit_capture(record)
    assert not result["artifact_valid"]
    assert result["witnesses"]["equal_is_literal_true"] is False


@pytest.mark.parametrize("mutate", [
    lambda r: r["results"].update(offset=_scalar(1.0)),
    lambda r: r["results"].update(projected=_scalar(1.0)),
    lambda r: r["operands"]["difference"].update(seconds_into_period_hex=1.0.hex()),
    lambda r: r["operands"]["expected"].update(full_periods=1),
    lambda r: r["operands"]["actual"].update(full_periods=True),
    lambda r: r["operands"]["actual"].update(seconds_into_period_hex="nan"),
    lambda r: r["clock"].update(long_double_mantissa_bits=64),
    lambda r: r["predicates"].update(equal_is_not_true=_scalar(True)),
    lambda r: r["scope"]["incoming"].__setitem__(0, "0x1p+0"),
    lambda r: r["stages"].reverse(),
    lambda r: r.update(ordinal=True),
    lambda r: r.update(extra="unrecognized"),
])
def test_raw_numeric_type_stage_and_identity_tampering_is_rejected(mutate: Any) -> None:
    record = _record()
    mutate(record)
    assert not audit.audit_capture(record)["artifact_valid"]


def test_predicates_beyond_original_short_circuit_are_rejected() -> None:
    record = _record(residual_s=2.0**-27)
    record["predicates"]["offset_is_not_zero"] = _scalar(True)
    assert not audit.audit_capture(record)["artifact_valid"]


def test_constructor_operation_error_preserves_reached_stage_and_absent_operands() -> None:
    record = _record()
    record.update(stages=[], operation_stage="constructor", verdict="operation-error",
                  original_error={"type": "builtins.RuntimeError", "message": "manufactured constructor error"})
    record["operands"].update(expected=None, difference=None)
    record["results"] = dict.fromkeys(record["results"])
    record["predicates"] = {}
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and result["epoch_gate_passed"] is None
    assert result["first_error"] == record["original_error"]
    assert "expected" not in result["witnesses"]
    record["stages"] = ["constructor"]
    assert not audit.audit_capture(record)["artifact_valid"]


def test_honest_unavailable_components_are_retained_without_exact_witness_claim() -> None:
    record = _record(residual_s=2.0**-27)
    error = {"type": "builtins.ValueError", "message": "lossy native state"}
    record["operands"]["actual"] = {"type": "tudatpy.kernel.astro.time_representation.Time",
        "status": "unavailable", "error": error,
        "state": [_scalar(272000), {"type": "builtins.float", "status": "nonfinite", "value": "nan"}]}
    record["capture"] = {"status": "incomplete", "errors": [{"stage": "actual", **error}]}
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and result["receipt_valid"]
    assert not result["capture_complete"] and not result["exact_witness_valid"]
    assert result["epoch_gate_passed"] is None and result["classification"] == "capture-incomplete"
    record["capture"] = {"status": "complete", "errors": []}
    assert not audit.audit_capture(record)["artifact_valid"]


def test_incomplete_flag_cannot_hide_numeric_tampering_when_operands_available() -> None:
    record = _record()
    record["capture"] = {"status": "incomplete", "errors": [
        {"stage": "publication", "type": "builtins.OSError", "message": "manufactured"}]}
    record["results"]["offset"] = _scalar(1.0)
    assert not audit.audit_capture(record)["artifact_valid"]


@pytest.mark.parametrize("residual", [0.0, 2.0**-27])
def test_native_start_audits_only_original_inequality_without_synthesized_operations(residual: float) -> None:
    record = _native_start(_record(residual_s=residual))
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and result["epoch_gate_passed"] is (residual == 0)
    assert "native_difference" not in result["witnesses"]
    record["results"]["offset"] = _scalar(0.0)
    assert not audit.audit_capture(record)["artifact_valid"]


def test_empty_history_is_not_a_witnessed_native_inequality() -> None:
    record = _native_start(_record())
    record["stages"] = ["history", "predicates"]
    record["operands"] = dict.fromkeys(record["operands"])
    record["results"] = dict.fromkeys(record["results"])
    record["predicates"] = {"native_history_empty": _scalar(True)}
    record["verdict"] = "refused"
    record["original_error"] = {"type": "builtins.ValueError",
        "message": "native day-coast start differs from the common constructor epoch"}
    record["capture"] = {"status": "incomplete", "errors": [
        {"stage": "snapshot:actual", "type": "capture.missing", "message": "no actual native history key was available"}]}
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and result["epoch_gate_passed"] is None
    assert not result["exact_witness_valid"] and not result["capture_complete"]


@pytest.mark.parametrize("value,expected", [
    (Fraction(1) + Fraction(1, 2**53), 1.0.hex()),
    (Fraction(1) + Fraction(3, 2**53), math.nextafter(math.nextafter(1., math.inf), math.inf).hex()),
    (Fraction(1, 2**1075), 0.0.hex()),
    (-Fraction(1, 2**1075), (-0.0).hex()),
    (Fraction(3, 2**1075), math.ldexp(1.0, -1073).hex()),
    (Fraction(2**1024 - 2**971), sys.float_info.max.hex()),
])
def test_integer_significand_oracle_known_ieee_ties_subnormals_and_maximum(value: Fraction, expected: str) -> None:
    assert audit._round(value).word == expected


def test_rounding_oracle_refuses_overflow() -> None:
    with pytest.raises(audit.CaptureAuditError, match="overflow"):
        audit._round(Fraction(2**1024))


def test_rollover_native_subtraction_is_not_the_exact_mathematical_difference() -> None:
    left = audit._Split(272001, audit._word((2.0**-50).hex(), "left"))
    right = audit._Split(272000, audit._word(math.nextafter(3600.0, -math.inf).hex(), "right"))
    actual = audit._difference(left, right)
    # Independent analytic oracle: subtracting the tiny left remainder from
    # the near-3600 member loses it before the source's +3600 normalization.
    assert actual.periods == 0 and actual.seconds.word == (2.0**-41).hex()
    assert actual.total - (left.total - right.total) == -Fraction(1, 2**50)
    assert audit._projection(actual).word == (2.0**-41).hex()


@pytest.mark.parametrize("seconds,periods,remainder", [
    (3600.0, 1, 0.0), (-0.25, -1, 3599.75),
    (math.nextafter(3600.0, -math.inf), 0, math.nextafter(3600.0, -math.inf)),
    (math.nextafter(3600.0, math.inf), 1, 2.0**-41),
])
def test_constructor_normalization_known_hour_boundary_oracles(seconds: float, periods: int, remainder: float) -> None:
    value = audit._normalize(0, audit._word(seconds.hex(), "seconds"))
    assert value.periods == periods and value.seconds.word == remainder.hex()


def test_cold_auditor_imports_no_native_or_scientific_modules() -> None:
    code = """
import sys
from space_nav.research_native_epoch.audit import audit_capture
assert callable(audit_capture)
assert not any(k.startswith(('tudatpy', 'spiceypy', 'numpy', 'scipy')) for k in sys.modules)
"""
    subprocess.run([sys.executable, "-IB", "-c", code], check=True, capture_output=True, text=True)


def test_json_bindings_reject_boolean_integer_equivalence() -> None:
    record = _record()
    record["identity"]["number"] = 1
    assert not audit.audit_capture(record, expected_identity={"invocation": "artificial-01", "number": True})["artifact_valid"]
    record["clock"]["long_double_mantissa_bits"] = 53.0
    assert not audit.audit_capture(record)["artifact_valid"]


def test_scope_role_must_agree_with_original_scheduled_epoch() -> None:
    record = _record()
    record["scope"]["boundary"] = "start"
    assert not audit.audit_capture(record)["artifact_valid"]
    record = _native_start(_record())
    record["scope"]["boundary"] = "end"
    record["scope"]["metadata"]["end_epoch_tdb_s_hex"] = record["scheduled"]["hex"]
    assert not audit.audit_capture(record)["artifact_valid"]


def test_honest_unsupported_original_scalar_is_incomplete_not_a_certified_native_result() -> None:
    record = _record()
    record["results"]["equal"] = {"type": "manufactured.TruthObject", "status": "unsupported"}
    record["predicates"] = {"equal_is_not_true": _scalar(True)}
    record["verdict"] = "refused"
    record["original_error"] = {"type": "builtins.ValueError",
        "message": "actual native boundary differs from the scheduled constructor"}
    record["capture"] = {"status": "incomplete", "errors": [
        {"stage": "scalar:equal", "type": "capture.scalar", "message": "original result has unsupported representation"}]}
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and not result["exact_witness_valid"]
    assert result["epoch_gate_passed"] is None
    record["original_error"]["message"] = "tampered error"
    assert not audit.audit_capture(record)["artifact_valid"]


def test_first_capture_error_is_retained_when_original_gate_passed() -> None:
    record = _record()
    error = {"stage": "publication", "type": "builtins.OSError", "message": "manufactured write failure"}
    record["capture"] = {"status": "incomplete", "errors": [error]}
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and result["first_error"] == error
    assert result["epoch_gate_passed"] is None


def test_bound_subtraction_return_copy_normalizes_a_rounded_full_hour_once() -> None:
    left = audit._Split(272000, audit._word(math.nextafter(1., -math.inf).hex(), "left"))
    right = audit._Split(272000, audit._word(1.0.hex(), "right"))
    first = audit._normalize(0, audit._subtract(left.seconds, right.seconds))
    # The direct C++ constructor leaves the first rounded member at 3600.
    assert first.periods == -1 and first.seconds.word == 3600.0.hex()
    returned = audit._difference(left, right)
    # The Time copy into the pinned Python return object normalizes it again.
    assert returned.periods == 0 and returned.seconds.word == 0.0.hex()
    assert left.total - right.total == -Fraction(1, 2**53)
    assert returned.total - (left.total - right.total) == Fraction(1, 2**53)


def test_false_native_equality_with_zero_rounded_offset_is_a_valid_refused_witness() -> None:
    record = _record(scheduled_s=1.0, residual_s=-2.0**-53)
    record["operands"]["difference"] = _native(0, 0.0)
    record["results"]["offset"] = _scalar(0.0)
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and result["exact_witness_valid"]
    assert result["epoch_gate_passed"] is False
    assert result["witnesses"]["componentwise_native_equal"] is False
    assert result["witnesses"]["native_difference"]["total_s_rational"] == "0"
    assert result["witnesses"]["mathematical_actual_minus_expected_s"] == str(-Fraction(1, 2**53))
    assert result["witnesses"]["native_rounding_error_s"] == str(Fraction(1, 2**53))


@pytest.mark.parametrize("kind", ["exact-receipt", "native-start"])
def test_missing_actual_after_original_operation_error_is_honest_incomplete(kind: str) -> None:
    record = _record()
    if kind == "native-start":
        record = _native_start(record)
    record.update(stages=[], operation_stage="constructor" if kind == "exact-receipt" else "history",
                  verdict="operation-error", original_error={"type": "builtins.TypeError", "message": "manufactured missing actual"})
    record["operands"] = dict.fromkeys(record["operands"])
    record["results"] = dict.fromkeys(record["results"])
    record["predicates"] = {}
    record["capture"] = {"status": "incomplete", "errors": [
        {"stage": "snapshot:actual", "type": "capture.missing", "message": "no actual native history key was available"}]}
    result = audit.audit_capture(record)
    assert result["artifact_valid"] and result["receipt_valid"]
    assert not result["capture_complete"] and not result["exact_witness_valid"]
    assert result["epoch_gate_passed"] is None and result["first_error"] == record["original_error"]
    record["capture"] = {"status": "complete", "errors": []}
    assert not audit.audit_capture(record)["artifact_valid"]

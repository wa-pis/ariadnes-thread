"""Independent E44 endpoint-domain checks over scalar-only saved evidence.

The native source model uses exact rational binary64 rounding.  A saved key
is not a directly observed integrator member; original gates and qualified
conditional bridge evidence remain separate from the arithmetic lemma.
"""

from __future__ import annotations

import struct
from typing import Any, Mapping, Sequence

from .audit import (
    CaptureAuditError, _Split, _equal, _integer, _json_value, _map, _normalize,
    _same_json, _scope, _split_record, _word,
)
from .ladder_contract import (
    CheckpointContractError, METHOD_ID, PROFILE_IDS, profile_settings, validate_segment,
)
from .terminal_audit import (
    _components, _fused_projection, _inplace, _internal_difference, _same_split,
    audit_terminal,
)


_MINIMUM_REMAINDER_HEX = "0x1.4f8b588e368f1p-17"


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise CheckpointContractError(f"E44 endpoint: {message}")


def _native(value: Mapping[str, Any], field: str) -> _Split:
    item = _map(value, field)
    if set(item) == {"full_hours", "seconds_into_hour_hex"}:
        item = {"full_periods": _integer(item["full_hours"], f"{field}.full_hours"),
                "seconds_into_period_hex": item["seconds_into_hour_hex"]}
    result = _components(item, field)
    _need(abs(result.total) <= 2**42, f"{field}: outside qualified clock domain")
    return result


def _even_word(word: str) -> bool:
    bits = int.from_bytes(struct.pack(">d", float.fromhex(word)), "big")
    return not bool(bits & 1)


def source_domain(target_native: Mapping[str, Any], predecessor_native: Mapping[str, Any], *,
                  endpoint_kind: str) -> dict[str, Any]:
    """Audit the restricted hour/even-partial lemma with no native observation.

    Arbitrary artificial normalized targets are accepted as oracle inputs;
    their components are not falsely projected through an absolute float.
    Valid inputs outside a sufficient domain remain valid negative evidence.
    """
    report: dict[str, Any] = {
        "schema": "ariadna-e44-source-domain-v1", "artifact_valid": False,
        "domain_valid": False, "modeled_endpoint_matches_target": None,
        "modeled_not_observed": True, "direct_internal_observation": False,
        "endpoint_kind": endpoint_kind if type(endpoint_kind) is str else None, "reason": None, "model": None, "errors": [],
    }
    try:
        _json_value(target_native, "target")
        _json_value(predecessor_native, "predecessor")
        _need(type(endpoint_kind) is str and endpoint_kind in {"exact-hour", "final-same-hour-even"},
              "unsupported endpoint kind")
        target = _native(target_native, "target")
        previous = _native(predecessor_native, "predecessor")
        p, s = previous.seconds.exact, target.seconds.exact
        if endpoint_kind == "exact-hour":
            domain = (s == 0 and target.periods == previous.periods + 1
                      and (p == 0 or _word(_MINIMUM_REMAINDER_HEX, "minimum remainder").exact <= p < 3600))
            reason = "observed-next-hour-domain" if domain else "outside-next-hour-predecessor-domain"
        else:
            domain = (0 < s < 3600 and previous.periods == target.periods
                      and 0 <= p <= s and _even_word(target.seconds.word))
            reason = "observed-even-same-hour-domain" if domain else "outside-even-same-hour-domain"
        difference = _internal_difference(target, previous)
        scalar = _fused_projection(difference)
        step = _normalize(0, scalar)
        added = _inplace(previous, step)
        copied = _normalize(added.periods, added.seconds)
        exact = _equal(copied, target)
        copy_stable = _same_split(added, copied)
        _need(not domain or exact and copy_stable,
              "restricted source lemma contradicts the rounded source model")
        report.update(artifact_valid=True, domain_valid=domain, reason=reason,
                      modeled_endpoint_matches_target=exact,
                      model={"target": _split_record(target), "predecessor": _split_record(previous),
                             "internal_difference": _split_record(difference),
                             "mathematical_step_s_rational": str(target.total - previous.total),
                             "scalar_step_hex": scalar.word,
                             "scalar_rounding_error_s_rational": str(scalar.exact - (target.total - previous.total)),
                             "step_time": _split_record(step), "inplace_result": _split_record(added),
                             "saved_after_copy": _split_record(copied), "copy_stable": copy_stable,
                             "result_minus_target_s_rational": str(copied.total - target.total),
                             "target_even_significand": _even_word(target.seconds.word),
                             "sterbenz_subdomain": previous.periods == target.periods
                             and s > 0 and s / 2 <= p <= s})
    except (CaptureAuditError, CheckpointContractError, KeyError, TypeError, ValueError, OverflowError) as fault:
        report["errors"].append({"type": "CheckpointArithmeticError", "message": str(fault)})
    return report


def _expected_scope(segment: dict[str, Any], expected_scope: Mapping[str, Any]) -> dict[str, Any]:
    scope = _scope(expected_scope)
    metadata = _map(scope["metadata"], "metadata")
    profile = metadata.get("profile")
    _need(type(profile) is str and profile in PROFILE_IDS,
          "scope profile is not frozen T2/T3")
    expected_metadata = {"index": segment["index"], "profile": profile,
                         "start_epoch_tdb_s_hex": segment["start_epoch_tdb_s_hex"],
                         "end_epoch_tdb_s_hex": segment["end_epoch_tdb_s_hex"],
                         "logical_arc": segment["logical_arc"], "coast_ordinal": segment["coast_ordinal"],
                         "origin_slot": segment["origin_slot"], "method_id": METHOD_ID}
    _need(scope["arc"] == segment["name"] and type(scope["arc_ordinal"]) is int
          and scope["arc_ordinal"] == segment["index"] and scope["boundary"] == "end"
          and _same_json(metadata, expected_metadata), "scope differs from frozen segment/profile")
    return scope


def audit_endpoint(record: Any, *, segment: Mapping[str, Any], expected_scope: Mapping[str, Any],
                   expected_identity: Mapping[str, Any], expected_history: Sequence[Mapping[str, Any]],
                   expected_epoch_witness: Mapping[str, Any],
                   bridge_qualification: Mapping[str, Any] | None) -> dict[str, Any]:
    """Audit one frozen segment after its sealed original native epoch decision.

    A receipt can be artifact-valid yet refused, incomplete, unqualified or
    outside a sufficient domain.  Only qualified_for_next_dispatch admits a
    next segment; this is never physical accuracy or target closure.
    """
    report: dict[str, Any] = {
        "schema": "ariadna-e44-endpoint-audit-v1", "artifact_valid": False,
        "capture_complete": False, "epoch_gate_passed": None, "domain_valid": False,
        "source_sequence_consistent": None, "conditional_internal_attribution": False,
        "direct_internal_observation": False, "qualified_for_next_dispatch": False,
        "classification": "invalid-endpoint", "first_error": None, "errors": [],
        "terminal_audit": None, "domain": None,
    }
    try:
        chosen = validate_segment(segment)
        scope = _expected_scope(chosen, expected_scope)
        original = _map(expected_epoch_witness, "expected_epoch_witness")
        _need(type(original.get("ordinal")) is int and original["ordinal"] == 3 * chosen["index"] + 2,
              "original end witness ordinal differs")
        terminal = audit_terminal(
            record, expected_scope=scope, expected_identity=expected_identity,
            expected_history=expected_history, expected_epoch_witness=original,
            bridge_qualification=bridge_qualification)
        report.update(terminal_audit=terminal, first_error=terminal["first_error"],
                      epoch_gate_passed=terminal["epoch_gate_passed"],
                      source_sequence_consistent=terminal["source_sequence_consistent"],
                      conditional_internal_attribution=terminal["conditional_internal_attribution"])
        _need(terminal["artifact_valid"] is True, "invalid original/terminal custody")
        report["artifact_valid"] = True
        if terminal["capture_complete"] is not True:
            report["classification"] = "capture-incomplete"
            return report
        item = _map(record, "record")
        settings = profile_settings(scope["metadata"]["profile"], coast=chosen["index"] != 0)
        for side in ("before", "after"):
            _need(_same_json(item["settings"][side]["constructor"]["settings"], settings),
                  "actual constructor words differ from frozen profile")
        rows = item["saved"]["ordered_local_rows"]
        _need(rows[0]["epoch_tdb_s_hex"] == chosen["start_epoch_tdb_s_hex"],
              "first saved row differs from segment start")
        history = list(expected_history)
        _need(bool(history) and history[0]["epoch"] == chosen["start_epoch_tdb_s_hex"]
              and _same_json(history[0]["vehicle"], scope["incoming"]),
              "first scientific row differs from the admitted entry")
        if chosen["endpoint_kind"] == "burn":
            domain = {"artifact_valid": True, "domain_valid": True,
                      "reason": "original-burn-no-hour-lemma", "modeled_not_observed": True,
                      "direct_internal_observation": False}
        else:
            domain = source_domain(chosen["target_native"], item["saved"]["predecessor"]["native"],
                                   endpoint_kind=chosen["endpoint_kind"])
            _need(domain["artifact_valid"] is True, "malformed source-domain operands")
            modeled = terminal["witnesses"]["source_sequence"]
            for key in ("internal_difference", "scalar_step_hex", "step_time", "inplace_result", "saved_after_copy"):
                _need(_same_json(modeled[key], domain["model"][key]),
                      "domain source model differs from sealed terminal reconstruction")
        report.update(capture_complete=True, domain=domain, domain_valid=domain["domain_valid"])
        qualified = (terminal["epoch_gate_passed"] is True and domain["domain_valid"] is True
                     and terminal["source_sequence_consistent"] is True
                     and terminal["conditional_internal_attribution"] is True
                     and terminal["history_bound"] is True and terminal["epoch_witness_bound"] is True)
        report["qualified_for_next_dispatch"] = qualified
        report["classification"] = ("qualified-endpoint" if qualified else "original-epoch-refused"
            if terminal["epoch_gate_passed"] is not True else "domain-refused"
            if domain["domain_valid"] is not True else "unqualified-endpoint")
        if not qualified and report["first_error"] is None:
            report["first_error"] = {"type": "CheckpointEndpointRefusal", "message": report["classification"]}
    except (CaptureAuditError, CheckpointContractError, KeyError, TypeError, ValueError, OverflowError) as fault:
        report["artifact_valid"] = False
        error = {"type": "CheckpointEndpointAuditError", "message": str(fault)}
        report["errors"].append(error)
        if report["first_error"] is None:
            report["first_error"] = error
    return report

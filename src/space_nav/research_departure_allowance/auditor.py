"""Independently verify the ADR0420 attribution in exact rational metres."""

from fractions import Fraction
from typing import Any

from .evidence import (
    EMPIRICAL_LIMIT_M,
    LEVEL_M,
    ROLES,
    TARGETS,
    TIMING_LIMIT_M,
    Evidence,
    Profile,
    Row,
)

_ROW_FIELDS = {
    "elapsed_s",
    "directional_norm_m",
    "old_screen_m",
    "refined_screen_m",
    "timing_bound_m",
    "empirical_bound_m",
    "above_headroom_m",
    "allowance_excess_m",
    "status",
    "reason",
    "no_below_certificate",
    "profiles",
}
_PROFILE_FIELDS = {"profile", "operands_m", "maximum_m", "maximum_roles"}


class AllowanceAuditError(ValueError):
    """The report does not match the saved operands or its exact certificates."""


def _require(condition: bool, detail: str) -> None:
    if not condition:
        raise AllowanceAuditError(detail)


def _mapping(value: object, fields: set[str], context: str) -> dict[str, Any]:
    if not isinstance(value, dict) or value.keys() != fields:
        raise AllowanceAuditError(f"{context}: absent or unexpected fields")
    return value


def _rational(value: object, context: str) -> Fraction:
    if not isinstance(value, str) or len(value) > 5000:
        raise AllowanceAuditError(f"{context}: expected a canonical rational word")
    try:
        fraction = Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise AllowanceAuditError(f"{context}: invalid rational word") from error
    _require(str(fraction) == value, f"{context}: noncanonical rational word")
    return fraction


def _audit_profile(source: Profile, value: object, profile: str, second: int) -> Fraction:
    context = f"{second} s {profile}"
    candidate = _mapping(value, _PROFILE_FIELDS, context)
    _require(candidate["profile"] == profile, f"{context}: profile identity/order changed")
    words = _mapping(candidate["operands_m"], set(ROLES), f"{context} operands")
    maximum = _rational(candidate["maximum_m"], f"{context} maximum")
    ties = []
    for role, saved in zip(ROLES, source.operands_m, strict=True):
        _require(words[role] == str(saved), f"{context}: saved {role} operand changed")
        _require(0 <= saved <= maximum, f"{context}: maximum does not dominate {role}")
        if saved == maximum:
            ties.append(role)
    _require(bool(ties), f"{context}: maximum is not attained by any saved role")
    _require(candidate["maximum_roles"] == ties, f"{context}: incomplete or misordered maximum roles")
    return maximum


def _audit_row(source: Row, value: object) -> bool:
    second = source.elapsed_s
    context = f"{second} s"
    candidate = _mapping(value, _ROW_FIELDS, context)
    _require(type(candidate["elapsed_s"]) is int and candidate["elapsed_s"] == second,
             f"{context}: target identity/order changed")
    source_words = {
        "directional_norm_m": list(map(str, source.directional_m)),
        "old_screen_m": list(map(str, source.old_screen_m)),
        "refined_screen_m": list(map(str, source.refined_screen_m)),
        "timing_bound_m": str(source.timing_m),
        "empirical_bound_m": str(source.empirical_m),
        "status": source.status,
        "reason": source.reason,
    }
    for field, expected in source_words.items():
        _require(candidate[field] == expected, f"{context}: saved {field} changed")

    profiles = candidate["profiles"]
    _require(isinstance(profiles, list) and len(profiles) == 2, f"{context}: expected ordered T2 and T3 profiles")
    t2, t3 = (
        _audit_profile(p, claim, identity, second)
        for p, claim, identity in zip(source.profiles, profiles, ("T2", "T3"), strict=True)
    )
    _require(t2 + t3 == source.empirical_m, f"{context}: profile maxima do not sum to saved E")
    _require(0 <= source.timing_m <= TIMING_LIMIT_M and 0 <= source.empirical_m <= EMPIRICAL_LIMIT_M,
             f"{context}: timing or empirical eligibility failed")

    lower, upper = source.directional_m
    old_lower, old_upper = source.old_screen_m
    retained_lower, retained_upper = source.refined_screen_m
    _require(0 <= lower <= upper and 0 <= old_lower <= LEVEL_M <= old_upper
             and 0 <= retained_lower <= retained_upper, f"{context}: invalid saved bounds")
    headroom = _rational(candidate["above_headroom_m"], f"{context} headroom")
    excess = _rational(candidate["allowance_excess_m"], f"{context} allowance excess")
    _require(headroom + LEVEL_M == lower, f"{context}: wrong above-side headroom")
    _require(excess + headroom == source.empirical_m, f"{context}: wrong allowance excess")

    # Verify an attained bound rather than calling the producer's intersection.
    lower_constraints = (Fraction(0), old_lower, lower - source.empirical_m)
    upper_constraints = (old_upper, upper + source.empirical_m)
    _require(retained_lower in lower_constraints and all(retained_lower >= x for x in lower_constraints)
             and retained_upper in upper_constraints and all(retained_upper <= x for x in upper_constraints),
             f"{context}: incorrect saved screen intersection")
    # The old screen straddles the level, so the strict sign depends on the
    # directional endpoints after expansion, with equality unresolved.
    if upper + source.empirical_m < LEVEL_M:
        sign = ("below", None)
    elif LEVEL_M + source.empirical_m < lower:
        sign = ("above", None)
    else:
        sign = ("unresolved", "overlaps-level")
    _require((source.status, source.reason) == sign, f"{context}: incorrect saved strict sign")
    no_below = min(old_upper, upper) >= LEVEL_M
    expected_certificate = "certified" if no_below else "unavailable"
    _require(candidate["no_below_certificate"] == expected_certificate, f"{context}: incorrect no-below certificate")
    return no_below


def audit(source: Evidence, report: object) -> dict[str, Any]:
    """Audit the fixed four-row report without recomputing directional bounds."""
    value = _mapping(report, {"rows"}, "allowance report")
    rows = value["rows"]
    _require(tuple(r.elapsed_s for r in source.rows) == TARGETS, "saved target count/order differs from fixed window")
    _require(isinstance(rows, list) and len(rows) == len(TARGETS), "report target count differs from fixed window")
    certified = sum(_audit_row(r, claim) for r, claim in zip(source.rows, rows, strict=True))
    return {
        "passed": True,
        "checked_rows": len(TARGETS),
        "checked_operands": len(TARGETS) * 2 * len(ROLES),
        "certified_no_below_count": certified,
    }

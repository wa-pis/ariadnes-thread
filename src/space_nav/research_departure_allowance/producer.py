"""Attribute saved empirical bounds at four local J2000 metre comparisons."""

from fractions import Fraction
from typing import Any

from ..research_departure_refinement.evidence import require
from .evidence import LEVEL_M, ROLES, TARGETS, Evidence, Profile, Row


def _profile(name: str, profile: Profile) -> tuple[dict[str, Any], Fraction]:
    operands = dict(zip(ROLES, profile.operands_m, strict=True))
    maximum = max(operands.values())
    return {
        "profile": name,
        "operands_m": {role: str(word) for role, word in operands.items()},
        "maximum_m": str(maximum),
        "maximum_roles": [role for role, word in operands.items() if word == maximum],
    }, maximum


def _row(source: Row) -> dict[str, Any]:
    profiles = [_profile(name, profile) for name, profile in zip(("T2", "T3"), source.profiles, strict=True)]
    empirical_m = sum((maximum for _, maximum in profiles), Fraction())
    require(empirical_m == source.empirical_m, f"saved empirical sum disagrees at {source.elapsed_s} s")

    lo, hi = source.directional_m
    old_lo, old_hi = source.old_screen_m
    saved_lo, saved_hi = source.refined_screen_m
    require(old_lo <= LEVEL_M <= old_hi, "old screen does not overlap the level")
    require((saved_lo, saved_hi) == (max(old_lo, lo - empirical_m, Fraction()), min(old_hi, hi + empirical_m))
            and saved_lo <= saved_hi, "inconsistent saved refined screen")
    headroom_m = lo - LEVEL_M
    above = empirical_m < headroom_m
    below = saved_hi < LEVEL_M
    expected = ("above", None) if above else ("below", None) if below else ("unresolved", "overlaps-level")
    require((source.status, source.reason) == expected, "saved refined sign disagrees")
    return {
        "elapsed_s": source.elapsed_s,
        "directional_norm_m": list(map(str, source.directional_m)),
        "old_screen_m": list(map(str, source.old_screen_m)),
        "refined_screen_m": list(map(str, source.refined_screen_m)),
        "timing_bound_m": str(source.timing_m),
        "empirical_bound_m": str(source.empirical_m),
        "above_headroom_m": str(headroom_m),
        "allowance_excess_m": str(empirical_m - headroom_m),
        "status": source.status,
        "reason": source.reason,
        "no_below_certificate": "certified" if old_hi >= LEVEL_M and hi >= LEVEL_M else "unavailable",
        "profiles": [row for row, _ in profiles],
    }


def report(source: Evidence) -> dict[str, Any]:
    """Describe the stored allowance and strict sign headroom without replacing any label."""
    require(tuple(row.elapsed_s for row in source.rows) == TARGETS, "exact ordered four-row window required")
    return {"rows": [_row(row) for row in source.rows]}

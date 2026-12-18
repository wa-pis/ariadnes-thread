"""Independent exact audit of a saved-only ADR0418 directional screen.

Input positions and bounds are in local J2000 metres. No propagation, time
reconstruction, interpolation or producer arithmetic is used here.
"""

from fractions import Fraction
from itertools import product
from typing import Any

from .evidence import Box, Grid, Screen

_QUANTUM_M = Fraction(1, 10**12)
_LEVEL_M = Fraction(1, 10_000)
_LABEL_FIELDS = {"status", "reason"}
_SAMPLE_FIELDS = _LABEL_FIELDS | {
    "elapsed_s", "directional_norm_m", "old_screen_m", "refined_screen_m",
    "timing_bound_m", "empirical_bound_m",
}


class RefinementAuditError(ValueError):
    """The directional screen receipt is inconsistent with its saved source."""


def _require(condition: bool, detail: str) -> None:
    if not condition:
        raise RefinementAuditError(detail)


def _rational(value: Any) -> Fraction:
    if type(value) is not str:
        raise RefinementAuditError("directional bounds require canonical rational strings")
    try:
        parsed = Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise RefinementAuditError("invalid directional bound") from error
    _require(str(parsed) == value, "directional bounds require canonical rational strings")
    return parsed


def _norm_squares(screen: Screen) -> Box:
    """Clamp the origin into each component and enumerate all eight corners."""
    t2, t3 = screen.profiles
    axes = tuple((right[0] - left[1], right[1] - left[0]) for left, right in
                 zip(t2.position_boxes_m, t3.position_boxes_m, strict=True))
    closest = tuple(min(hi, max(lo, Fraction())) for lo, hi in axes)
    minimum = sum((x*x for x in closest), Fraction())
    maximum = max(sum((x*x for x in corner), Fraction()) for corner in product(*axes))
    return minimum, maximum


def _check_directional_words(words: Any, source: Screen) -> Box:
    _require(type(words) is list and len(words) == 2, "directional norm requires two bound words")
    lo, hi = map(_rational, words)
    _require(0 <= lo <= hi and (lo % _QUANTUM_M) == 0 and (hi % _QUANTUM_M) == 0,
             "directional bounds must be ordered nonnegative 1e-12 m multiples")
    lower_square, upper_square = _norm_squares(source)
    _require(lo*lo <= lower_square < (lo+_QUANTUM_M)**2,
             "directional lower bound is not the exact outward rounding")
    upper_is_tight = upper_square == 0 if hi == 0 else (hi-_QUANTUM_M)**2 < upper_square <= hi*hi
    _require(upper_is_tight, "directional upper bound is not the exact outward rounding")
    return lo, hi


def _exact_json(received: Any, expected: Any) -> bool:
    """Check receipt value and exact JSON types (including boolean versus integer)."""
    if type(received) is not type(expected):
        return False
    if type(expected) is dict:
        return received.keys() == expected.keys() and all(_exact_json(received[k], v) for k, v in expected.items())
    if type(expected) is list:
        return len(received) == len(expected) and all(_exact_json(a, b) for a, b in zip(received, expected, strict=True))
    return received == expected


def _check_sample(source: Screen, candidate: Any) -> tuple[str, str | None]:
    _require(type(candidate) is dict and candidate.keys() == _SAMPLE_FIELDS,
             f"missing or unexpected fields for target {source.elapsed_s} s")
    _require(_exact_json(candidate["elapsed_s"], source.elapsed_s), "target second is missing, changed or reordered")
    lo, hi = _check_directional_words(candidate["directional_norm_m"], source)
    empirical = sum((max(*p.wider_m, *p.hidden_m) for p in source.profiles), Fraction())
    _require(empirical == source.empirical_m, "saved empirical allowance disagrees with profile maxima")
    old_lo, old_hi = source.old_screen_m
    refined_lo, refined_hi = max(old_lo, Fraction(), lo - empirical), min(old_hi, hi + empirical)
    _require(refined_lo <= refined_hi, "saved and directional screens have an empty intersection")
    label = (("below", None) if refined_hi < _LEVEL_M else ("above", None) if refined_lo > _LEVEL_M
             else ("unresolved", "overlaps-level"))
    receipt_fields = {
        "old_screen_m": [str(old_lo), str(old_hi)], "refined_screen_m": [str(refined_lo), str(refined_hi)],
        "timing_bound_m": str(source.timing_m), "empirical_bound_m": str(empirical),
        "status": label[0], "reason": label[1],
    }
    for key, expected in receipt_fields.items():
        _require(_exact_json(candidate[key], expected), f"independent audit disagrees with {key} at {source.elapsed_s} s")
    return label


def _check_chronology(labels: list[tuple[str, str | None]], span_s: Fraction) -> dict[str, Any]:
    statuses = [state for state, _ in labels]
    first_start = next((i + 1 for i in range(len(statuses) - 2) if statuses[i:i+3] == ["above"] * 3), None)
    previous = statuses if first_start is None else statuses[:first_start-1]
    last_below = max((i for i, status in enumerate(previous, 1) if status == "below"), default=None)
    earlier_unknown = [i for i, status in enumerate(previous, 1) if status == "unresolved"]
    if first_start is None:
        reason = "no-sustained-above"
    elif last_below is None or first_start - last_below > 4:
        reason = "no-recent-interior-below"
    else:
        reason = None
    bracket = [str(last_below), str(first_start)] if reason is None else ["0", str(span_s)]
    run = None if first_start is None else [first_start, first_start + 1, first_start + 2]
    return {
        "status": "sampled-bracket" if reason is None else "unresolved", "reason": reason,
        "bracket_elapsed_s": bracket, "first_above_run_elapsed_s": run,
        "earlier_unresolved_elapsed_s": earlier_unknown,
        "first_grid_crossing_claim": reason is None and not earlier_unknown and "above" not in previous,
    }


def audit(grid: Grid, report: dict[str, Any]) -> dict[str, Any]:
    """Reproduce directional certificates and bracket from admitted immutable evidence."""
    _require(type(report) is dict and report.keys() == {"samples", "labels", "localization"},
             "the report must contain one complete directional comparison")
    samples = report["samples"]
    _require(type(samples) is list and len(samples) == len(grid.targets), "target receipt count differs from the allowlist")
    labels = list(grid.labels)
    _require(len(labels) == (grid.span_s.numerator - 1) // grid.span_s.denominator,
             "source labels must cover every interior second")
    previous_second = 0
    for source, entry in zip(grid.targets, samples, strict=True):
        second = source.elapsed_s
        _require(type(second) is int and previous_second < second <= len(labels), "target allowlist is not in source order")
        _require(labels[second-1] == ("unresolved", "overlaps-level"), "only existing threshold overlaps may be refined")
        labels[second-1] = _check_sample(source, entry)
        previous_second = second
    _require(_exact_json(report["labels"], [list(label) for label in labels]),
             "merged labels changed outside the allowed replacements or are incomplete")
    decision = _check_chronology(labels, grid.span_s)
    _require(_exact_json(report["localization"], decision), "independent audit disagrees with the first-run decision")
    return dict(passed=True, checked_samples=len(samples), checked_labels=len(labels), localization_status=decision["status"])

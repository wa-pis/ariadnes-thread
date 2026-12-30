"""Directional screen of saved T3−T2 local J2000 position; no resampling."""

from fractions import Fraction
from math import ceil, isqrt
from typing import Any

from .evidence import Box, Grid, Screen

_LEVEL_M = Fraction(1, 10_000)
_TIMING_BUDGET_M = Fraction(1, 100_000)
_EMPIRICAL_BUDGET_M = Fraction(1, 50_000)
_NORM_SCALE = 10**12
_ZERO = Fraction()

Label = tuple[str, str | None]


def _outward_root(squared: Fraction, *, upper: bool) -> Fraction:
    scaled = squared * _NORM_SCALE**2
    root = isqrt(scaled.numerator // scaled.denominator)
    if upper and root * root < scaled:
        root += 1
    return Fraction(root, _NORM_SCALE)


def _directional_norm(row: Screen) -> Box:
    t2, t3 = row.profiles
    if len(t2.position_boxes_m) != 3 or len(t3.position_boxes_m) != 3:
        raise ValueError("a directional screen requires three Cartesian position axes")
    minimum_squared = maximum_squared = _ZERO
    for (a0, a1), (b0, b1) in zip(t2.position_boxes_m, t3.position_boxes_m, strict=True):
        if a0 > a1 or b0 > b1:
            raise ValueError("reversed position bounds in directional screen")
        lo, hi = b0 - a1, b1 - a0
        minimum_squared += max(lo, -hi, _ZERO)**2
        maximum_squared += max(abs(lo), abs(hi))**2
    return _outward_root(minimum_squared, upper=False), _outward_root(maximum_squared, upper=True)


def _replace_sample(row: Screen) -> tuple[dict[str, Any], Label]:
    old_lo, old_hi = row.old_screen_m
    if not (_ZERO <= old_lo <= _LEVEL_M <= old_hi
            and _ZERO <= row.timing_m <= _TIMING_BUDGET_M
            and _ZERO <= row.empirical_m <= _EMPIRICAL_BUDGET_M):
        raise ValueError("ineligible saved overlap screen")
    lo, hi = _directional_norm(row)
    screened_lo = max(old_lo, _ZERO, lo - row.empirical_m)
    screened_hi = min(old_hi, hi + row.empirical_m)
    if screened_lo > screened_hi:
        raise ValueError("saved and directional screening intervals do not intersect")
    if screened_hi < _LEVEL_M:
        label: Label = "below", None
    elif screened_lo > _LEVEL_M:
        label = "above", None
    else:
        label = "unresolved", "overlaps-level"
    return {
        "elapsed_s": row.elapsed_s,
        "directional_norm_m": [str(lo), str(hi)],
        "old_screen_m": [str(old_lo), str(old_hi)],
        "refined_screen_m": [str(screened_lo), str(screened_hi)],
        "timing_bound_m": str(row.timing_m),
        "empirical_bound_m": str(row.empirical_m),
        "status": label[0],
        "reason": label[1],
    }, label


def _localize(labels: list[Label], span_s: Fraction) -> dict[str, Any]:
    """Apply the original chronological rule to the entire merged grid."""
    run: list[int] = []
    first: list[int] | None = None
    preceding_below: int | None = None
    earlier_unknown: list[int] = []
    earlier_isolated_above = False
    for elapsed_s, (status, _) in enumerate(labels, start=1):
        if status == "above":
            run.append(elapsed_s)
            if len(run) == 3:
                first = run
                break
        else:
            earlier_isolated_above |= bool(run)
            run = []
            if status == "below":
                preceding_below = elapsed_s
            else:
                earlier_unknown.append(elapsed_s)

    bracket = ["0", str(span_s)]
    if first is None:
        reason = "no-sustained-above"
    elif preceding_below is None or first[0] - preceding_below > 4:
        reason = "no-recent-interior-below"
    else:
        reason = None
        bracket = [str(preceding_below), str(first[0])]
    return {
        "status": "sampled-bracket" if reason is None else "unresolved",
        "reason": reason,
        "bracket_elapsed_s": bracket,
        "first_above_run_elapsed_s": first,
        "earlier_unresolved_elapsed_s": earlier_unknown,
        "first_grid_crossing_claim": reason is None and not earlier_unknown and not earlier_isolated_above,
    }


def refine(grid: Grid) -> dict[str, Any]:
    """Screen admitted target records without altering non-target labels or physics gates.

    The inputs are already authenticated local Cartesian SI receipts. Times
    are elapsed TDB seconds. Norms and bounds are exact rational metre words
    with outward square-root rounding; the empirical radius is unchanged.
    """
    if grid.span_s <= 0 or len(grid.labels) != ceil(grid.span_s) - 1:
        raise ValueError("the saved grid must cover every strictly interior integer second")
    labels = list(grid.labels)
    samples = []
    previous_s = 0
    for row in grid.targets:
        elapsed_s = row.elapsed_s
        if type(elapsed_s) is not int or not previous_s < elapsed_s <= len(labels):
            raise ValueError("target epochs must be unique and strictly ordered inside the saved grid")
        if labels[elapsed_s - 1] != ("unresolved", "overlaps-level"):
            raise ValueError("only declared saved threshold overlaps can be reclassified")
        sample, labels[elapsed_s - 1] = _replace_sample(row)
        samples.append(sample)
        previous_s = elapsed_s
    return {
        "samples": samples,
        "labels": [list(label) for label in labels],
        "localization": _localize(labels, grid.span_s),
    }

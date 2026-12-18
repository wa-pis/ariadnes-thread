"""Saved-only E29.49 position diagnostic on a common elapsed-TDB grid."""

from bisect import bisect_right
from dataclasses import dataclass
from fractions import Fraction
from math import ceil, isfinite, isqrt
from typing import Any

from .time import Interval

_POSITION_LEVEL_M = Fraction(1, 10_000)
_TIMING_BUDGET_M = Fraction(1, 100_000)
_EMPIRICAL_BUDGET_M = Fraction(1, 50_000)
_NORM_SCALE = 10**12

Vector = tuple[Fraction, ...]
VectorBox = tuple[Interval, ...]
Axis = tuple[Interval, ...]
StateWords = tuple[tuple[str, ...], ...]


def _centre(box: Interval) -> Fraction:
    return (box.lo + box.hi) / 2


def _point(value: Fraction | int) -> Interval:
    exact = Fraction(value)
    return Interval(exact, exact)


def _scaled(box: Interval, value: Fraction | int) -> Interval:
    return box * _point(value)


def _norm_bounds(vector: Vector) -> tuple[Fraction, Fraction]:
    scaled_squared = sum((x*x for x in vector), Fraction()) * _NORM_SCALE**2
    root_floor = isqrt(scaled_squared.numerator // scaled_squared.denominator)
    root_ceil = root_floor + (root_floor*root_floor != scaled_squared)
    return Fraction(root_floor, _NORM_SCALE), Fraction(root_ceil, _NORM_SCALE)


def _norm_ceiling(boxes: VectorBox) -> Fraction:
    return _norm_bounds(tuple(max(abs(box.lo), abs(box.hi)) for box in boxes))[1]


def _subtract(left: VectorBox, right: VectorBox) -> VectorBox:
    return tuple(a-b for a, b in zip(left, right, strict=True))


def _points(vector: Vector) -> VectorBox:
    return tuple(_point(value) for value in vector)


def _box_words(boxes: VectorBox) -> list[list[str]]:
    return [[str(box.lo), str(box.hi)] for box in boxes]


@dataclass(frozen=True, slots=True)
class _State:
    position_m: Vector
    velocity_m_s: Vector

    @classmethod
    def from_words(cls, words: tuple[str, ...]) -> "_State":
        if len(words) != 7:
            raise ValueError("a departure state needs seven SI words")
        values = tuple(map(float.fromhex, words))
        if not all(isfinite(x) for x in values) or values[6] <= 0:
            raise ValueError("departure states must be finite with positive mass")
        return cls(tuple(map(Fraction, values[:3])), tuple(map(Fraction, values[3:6])))


def _polynomial(left: _State, right: _State, t_left: Interval, t_right: Interval,
                query: Interval) -> VectorBox:
    """Evaluate the Hermite displacement polynomial with exact interval arithmetic."""
    h = t_right-t_left
    q = query-t_left
    u = q/h
    u2 = u*u
    a = u2*(_point(3)-_scaled(u, 2))
    b = u2*(u-_point(1))*h
    return tuple(
        _point(r0)+_scaled(q, v0)+a*(_point(r1-r0)-_scaled(h, v0))+_scaled(b, v1-v0)
        for r0, r1, v0, v1 in zip(left.position_m, right.position_m,
                                  left.velocity_m_s, right.velocity_m_s, strict=True)
    )


def _support(axis: Axis, midpoint: tuple[Fraction, ...], epoch_s: int) -> tuple[int, str | None]:
    # Interior knots with exact time are assigned to the interval on their right.
    i = bisect_right(midpoint, epoch_s)-1
    if i < 1 or i + 2 >= len(axis):
        return i, "missing-stencil"
    boxes = axis[i-1:i+3]
    if (not all(a.hi < b.lo for a, b in zip(boxes, boxes[1:]))
            or not boxes[1].hi <= epoch_s <= boxes[2].lo):
        return i, "ambiguous-stencil"
    return i, None


@dataclass(frozen=True, slots=True)
class _ProfileReceipt:
    nominal_m: Vector
    position_boxes_m: VectorBox
    evidence: dict[str, Any]
    empirical_bound_m: Fraction


def _profile(axis: Axis, states: tuple[_State, ...], i: int, elapsed_s: int) -> _ProfileReceipt:
    query = _point(elapsed_s)

    def interpolate(left: int, right: int, at: Interval) -> VectorBox:
        return _polynomial(states[left], states[right], axis[left], axis[right], at)

    nominal = tuple(
        box.lo for box in _polynomial(states[i], states[i+1], _point(_centre(axis[i])),
                                      _point(_centre(axis[i+1])), query)
    )
    boxes = interpolate(i, i+1, query)
    wider = ((i-1, i+1, i), (i, i+2, i+1))
    widened_bounds = [_norm_ceiling(_subtract(interpolate(left, right, query), boxes))
                      for left, right, _ in wider]
    hidden_bounds = [_norm_ceiling(_subtract(interpolate(left, right, axis[hidden]),
                                             _points(states[hidden].position_m)))
                     for left, right, hidden in wider]
    return _ProfileReceipt(nominal, boxes, {
        "support_indices": list(range(i-1, i+3)),
        "time_boxes_s": _box_words(axis[i-1:i+3]),
        "position_m": [str(value) for value in nominal],
        "position_boxes_m": _box_words(boxes),
        "wider_difference_bounds_m": list(map(str, widened_bounds)),
        "hidden_residual_bounds_m": list(map(str, hidden_bounds)),
    }, max(*widened_bounds, *hidden_bounds))


def _classify(lo: Fraction, hi: Fraction, timing: Fraction, empirical: Fraction) -> tuple[str, str | None]:
    if timing > _TIMING_BUDGET_M:
        return "unresolved", "timing-budget"
    if empirical > _EMPIRICAL_BUDGET_M:
        return "unresolved", "empirical-budget"
    if hi < _POSITION_LEVEL_M:
        return "below", None
    if lo > _POSITION_LEVEL_M:
        return "above", None
    return "unresolved", "overlaps-level"


def _compare_at(axes: tuple[Axis, Axis], midpoints: tuple[tuple[Fraction, ...], tuple[Fraction, ...]],
                states: tuple[tuple[_State, ...], tuple[_State, ...]], elapsed_s: int) -> dict[str, Any]:
    sample: dict[str, Any] = {
        "elapsed_s": elapsed_s, "status": "unresolved", "reason": None,
        "profiles": None, "delta_position_m": None, "timing_bound_m": None,
        "empirical_bound_m": None, "norm_interval_m": None,
    }
    left_i, error = _support(axes[0], midpoints[0], elapsed_s)
    if error is not None:
        return dict(sample, reason=error)
    right_i, error = _support(axes[1], midpoints[1], elapsed_s)
    if error is not None:
        return dict(sample, reason=error)
    left, right = (_profile(axes[0], states[0], left_i, elapsed_s),
                   _profile(axes[1], states[1], right_i, elapsed_s))
    delta = tuple(t3-t2 for t2, t3 in zip(left.nominal_m, right.nominal_m, strict=True))
    delta_box = _subtract(right.position_boxes_m, left.position_boxes_m)
    timing = _norm_ceiling(_subtract(delta_box, _points(delta)))
    empirical = left.empirical_bound_m + right.empirical_bound_m
    d_lo, d_hi = _norm_bounds(delta)
    lo, hi = max(Fraction(), d_lo-timing-empirical), d_hi+timing+empirical
    status, reason = _classify(lo, hi, timing, empirical)
    return dict(sample, status=status, reason=reason, profiles=[left.evidence, right.evidence],
                delta_position_m=list(map(str, delta)), timing_bound_m=str(timing),
                empirical_bound_m=str(empirical), norm_interval_m=[str(lo), str(hi)])


def _localize(samples: list[dict[str, Any]], span: Fraction) -> dict[str, Any]:
    first: list[int] | None = None
    previous_below: int | None = None
    run: list[int] = []
    prefix_unresolved: list[int] = []
    earlier_above = False
    for item in samples:
        epoch, status = item["elapsed_s"], item["status"]
        if status == "above":
            run.append(epoch)
            if len(run) == 3:
                first = run
                break
        else:
            earlier_above |= bool(run)
            run = []
            if status == "below":
                previous_below = epoch
            else:
                prefix_unresolved.append(epoch)
    reason = "no-sustained-above" if first is None else (
        "no-recent-interior-below" if previous_below is None or first[0]-previous_below > 4 else None
    )
    interval = ["0", str(span)]
    if reason is None and previous_below is not None and first is not None:
        interval = [str(previous_below), str(first[0])]
    return {
        "status": "unresolved" if reason is not None else "sampled-bracket",
        "reason": reason, "bracket_elapsed_s": interval,
        "first_above_run_elapsed_s": first,
        "earlier_unresolved_elapsed_s": prefix_unresolved,
        "first_grid_crossing_claim": reason is None and not prefix_unresolved and not earlier_above,
    }


def compare(axes: tuple[Axis, Axis], state_words: tuple[StateWords, StateWords], span: Fraction) -> dict[str, Any]:
    """Compare local SI position (T3 minus T2) on integer elapsed TDB seconds.

    Inputs are the two separately enclosed time axes and exact saved SI words.
    Returned interval/screen words are rational strings; sampled estimates do
    not create new accepted states, native coepochs, or continuous error bounds.
    """
    if not isinstance(span, Fraction) or span <= 0:
        raise ValueError("a positive exact cutoff span is required")
    if len(axes) != 2 or len(state_words) != 2:
        raise ValueError("the comparison needs exactly two departure histories")
    for axis, words in zip(axes, state_words, strict=True):
        if len(axis) < 2 or len(axis) != len(words) or axis[0] != _point(0) or axis[-1] != _point(span):
            raise ValueError("enclosed time axis must bind all states and both exact anchors")
    midpoints = (tuple(map(_centre, axes[0])), tuple(map(_centre, axes[1])))
    if any(any(left > right for left, right in zip(mid, mid[1:])) for mid in midpoints):
        raise ValueError("enclosed time axis must be in source order")
    states = (tuple(map(_State.from_words, state_words[0])),
              tuple(map(_State.from_words, state_words[1])))
    samples = [_compare_at(axes, midpoints, states, k) for k in range(1, ceil(span))]
    return {
        "endpoints": [{"elapsed_s": str(elapsed), "state_words": [list(words[i]) for words in state_words]}
                      for i, elapsed in ((0, Fraction()), (-1, span))],
        "samples": samples,
        "localization": _localize(samples, span),
    }

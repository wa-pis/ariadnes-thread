"""Independent standard-library review of the ADR0416 saved-grid receipt.

This path never imports the grid producer, scientific libraries or Tudat.
Epochs use TDB seconds since J2000; the polynomial works in local J2000 SI.
"""

from bisect import bisect_right
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
import json
from math import inf, isfinite, isqrt, nextafter
from typing import Any

_Box = tuple[Fraction, Fraction]
_Vector = tuple[Fraction, ...]
_VectorBox = tuple[_Box, ...]
_PERIOD_S = 3600
_CLOCK_LIMIT_S = 2**42
_SAME_PERIOD_S = Fraction(1, 2**49)
_ROLLOVER_S = Fraction(1, 2**36)
_LEVEL_M = Fraction(1, 10**4)
_TIMING_M = Fraction(1, 10**5)
_EMPIRICAL_M = Fraction(2, 10**5)
_NORM_SCALE = 10**12


class GridAuditError(ValueError):
    """The saved comparison receipt could not be independently reproduced."""


class _ClockConflict(ValueError):
    """The qualified clock constraints do not admit this axis."""


def _word(text: str) -> Fraction:
    if type(text) is not str:
        raise ValueError("a binary64 word must be a string")
    number = float.fromhex(text)
    if not isfinite(number) or number.hex() != text:
        raise ValueError("a binary64 word must be finite and canonical")
    return Fraction(number)


def _point(q: Fraction) -> _Box:
    return q, q


def _add(a: _Box, b: _Box) -> _Box:
    return a[0] + b[0], a[1] + b[1]


def _minus(a: _Box, b: _Box) -> _Box:
    return a[0] - b[1], a[1] - b[0]


def _times(a: _Box, b: _Box) -> _Box:
    corners = [x * y for x in a for y in b]
    return min(corners), max(corners)


def _scale(a: _Box, k: Fraction) -> _Box:
    x, y = a[0] * k, a[1] * k
    return (x, y) if k >= 0 else (y, x)


def _inside(a: _Box, b: _Box) -> _Box:
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    if lo > hi:
        raise _ClockConflict("inconsistent label, short interval or endpoint anchor")
    return lo, hi


def _projection_word(word: str) -> _Box:
    q = _word(word)
    if abs(q) > _CLOCK_LIMIT_S:
        raise _ClockConflict("epoch outside qualified binary64 projection range")
    value = float(q)
    return (q + Fraction(nextafter(value, -inf))) / 2, (q + Fraction(nextafter(value, inf))) / 2


def _axis(labels: Sequence[str], intervals: Sequence[str], start: str, end: str) -> tuple[_Box, ...]:
    """Intersect reachable absolute clock intervals from opposite anchors, then rebase."""
    if len(labels) < 2 or len(intervals) != len(labels) - 1 or labels[0] != start or labels[-1] != end:
        raise _ClockConflict("inconsistent time history cardinality or endpoints")
    first, last = _word(start), _word(end)
    if first >= last:
        raise _ClockConflict("cutoff must follow ignition")
    bins = [_projection_word(label) for label in labels]
    if any(_word(a) > _word(b) for a, b in zip(labels, labels[1:])):
        raise _ClockConflict("projected epochs are not ordered")
    edges: list[_Box] = []
    for index, word in enumerate(intervals):
        endpoints = bins[index:index + 2]
        lo = min(b[0] for b in endpoints)
        hi = max(b[1] for b in endpoints)
        if hi - lo >= 2:
            raise _ClockConflict("absolute clock evidence does not establish a step below 2 s")
        period_start = (lo // _PERIOD_S) * _PERIOD_S
        within = lo > period_start + _ROLLOVER_S and hi < period_start + _PERIOD_S - _ROLLOVER_S
        radius = _SAME_PERIOD_S if within else _ROLLOVER_S
        q = _word(word)
        edge = q - radius, q + radius
        if not (0 < edge[0] <= edge[1] < 2):
            raise _ClockConflict("edge duration outside the qualified open interval (0,2) s")
        edges.append(edge)
    bins[0], bins[-1] = _inside(bins[0], _point(first)), _inside(bins[-1], _point(last))
    earliest = [bins[0]]
    for target, edge in zip(bins[1:], edges, strict=True):
        earliest.append(_inside(target, _add(earliest[-1], edge)))
    latest_from_cutoff = bins[-1]
    result = [_minus(latest_from_cutoff, _point(first))]
    for index in range(len(edges) - 1, -1, -1):
        latest_from_cutoff = _inside(bins[index], _minus(latest_from_cutoff, edges[index]))
        result.append(_minus(_inside(earliest[index], latest_from_cutoff), _point(first)))
    return tuple(reversed(result))


def _sqrt_bounds(q: Fraction) -> _Box:
    scaled = q * _NORM_SCALE**2
    root = isqrt(scaled.numerator // scaled.denominator)
    return Fraction(root, _NORM_SCALE), Fraction(root + (root * root < scaled), _NORM_SCALE)


def _norm_bounds(vector: Sequence[Fraction]) -> _Box:
    return _sqrt_bounds(sum((v * v for v in vector), Fraction()))


def _distance_upper(a: _VectorBox, b: _VectorBox) -> Fraction:
    # The farthest possible absolute component is at one of the opposite corners.
    candidates = (max(abs(x[0] - y[1]), abs(x[1] - y[0])) for x, y in zip(a, b, strict=True))
    return _sqrt_bounds(sum((v * v for v in candidates), Fraction()))[1]


def _midpoint(box: _Box) -> Fraction:
    return (box[0] + box[1]) / 2


@dataclass(frozen=True, slots=True)
class _Series:
    time_boxes_s: tuple[_Box, ...]
    nominal_times_s: tuple[Fraction, ...]
    state_si: tuple[_Vector, ...]

    @classmethod
    def from_words(cls, time_boxes_s: tuple[_Box, ...], states: Sequence[Sequence[str]]) -> "_Series":
        rows = tuple(tuple(map(_word, row)) for row in states)
        if len(time_boxes_s) != len(rows) or any(len(row) != 7 or row[-1] <= 0 for row in rows):
            raise GridAuditError("every clock node must have seven SI words and positive mass")
        return cls(time_boxes_s, tuple(map(_midpoint, time_boxes_s)), rows)

    def nominal_position(self, left: int, right: int, epoch_s: Fraction) -> _Vector:
        """Evaluate the conventional four basis polynomials at exact midpoint times."""
        h = self.nominal_times_s[right] - self.nominal_times_s[left]
        u = (epoch_s - self.nominal_times_s[left]) / h
        # Powers are exact; no dependency cancellation is assumed in the separate interval proof.
        basis = (1 - 3*u**2 + 2*u**3, h*(u - 2*u**2 + u**3),
                 3*u**2 - 2*u**3, h*(u**3 - u**2))
        a, b = self.state_si[left], self.state_si[right]
        return tuple(sum((w*x for w, x in zip(basis, (a[k], a[k+3], b[k], b[k+3]), strict=True)), Fraction())
                     for k in range(3))

    def position_box(self, left: int, right: int, epoch_s: _Box) -> _VectorBox:
        """Enclose the same cubic over all admissible times using local displacement."""
        tleft, tright = self.time_boxes_s[left], self.time_boxes_s[right]
        width, q = _minus(tright, tleft), _minus(epoch_s, tleft)
        if width[0] <= 0 or tleft[1] > epoch_s[0] or tright[0] < epoch_s[1]:
            raise GridAuditError("the witness requires an unproved Hermite support")
        u = _times(q, (1 / width[1], 1 / width[0]))
        square = _times(u, u)
        # Group the basis so large initial positions do not enter interval weighting.
        blend = _times(square, _minus(_point(Fraction(3)), _scale(u, Fraction(2))))
        slope = _times(_times(square, _minus(u, _point(Fraction(1)))), width)
        a, b = self.state_si[left], self.state_si[right]
        bounds = []
        for k in range(3):
            offset = _minus(_point(b[k] - a[k]), _scale(width, a[k+3]))
            displacement = _add(_point(a[k]), _scale(q, a[k+3]))
            displacement = _add(displacement, _times(blend, offset))
            bounds.append(_add(displacement, _scale(slope, b[k+3] - a[k+3])))
        return tuple(bounds)

    def profile(self, epoch_s: Fraction) -> tuple[dict[str, Any] | None, str | None]:
        left = bisect_right(self.nominal_times_s, epoch_s) - 1
        if left <= 0 or left + 2 >= len(self.time_boxes_s):
            return None, "missing-stencil"
        indexes = range(left-1, left+3)
        times = tuple(self.time_boxes_s[i] for i in indexes)
        if not (times[1][1] <= epoch_s <= times[2][0]) or any(t[1] >= u[0] for t, u in zip(times, times[1:])):
            return None, "ambiguous-stencil"
        nominal = self.nominal_position(left, left+1, epoch_s)
        primary = self.position_box(left, left+1, _point(epoch_s))
        wider, hidden = [], []
        for i, j, removed in ((left-1, left+1, left), (left, left+2, left+1)):
            wider.append(_distance_upper(self.position_box(i, j, _point(epoch_s)), primary))
            recorded = tuple(_point(x) for x in self.state_si[removed][:3])
            hidden.append(_distance_upper(self.position_box(i, j, self.time_boxes_s[removed]), recorded))
        return {
            "support_indices": list(indexes), "time_boxes_s": [list(map(str, box)) for box in times],
            "position_m": list(map(str, nominal)), "position_boxes_m": [list(map(str, box)) for box in primary],
            "wider_difference_bounds_m": list(map(str, wider)), "hidden_residual_bounds_m": list(map(str, hidden)),
        }, None


def _sample(series: tuple[_Series, _Series], second: int) -> dict[str, Any]:
    point = Fraction(second)
    profiles = []
    for trajectory in series:
        profile, reason = trajectory.profile(point)
        if profile is None:
            return dict(elapsed_s=second, status="unresolved", reason=reason, profiles=None, delta_position_m=None,
                        timing_bound_m=None, empirical_bound_m=None, norm_interval_m=None)
        profiles.append(profile)
    delta = tuple(Fraction(b) - Fraction(a) for a, b in
                  zip(profiles[0]["position_m"], profiles[1]["position_m"], strict=True))
    boxes = tuple(_minus(tuple(map(Fraction, b)), tuple(map(Fraction, a)))
                  for a, b in zip(profiles[0]["position_boxes_m"], profiles[1]["position_boxes_m"], strict=True))
    timing = _distance_upper(boxes, tuple(_point(d) for d in delta))
    empirical = sum((max(map(Fraction, (*profile["wider_difference_bounds_m"], *profile["hidden_residual_bounds_m"])))
                     for profile in profiles), Fraction())
    lo, hi = _norm_bounds(delta)
    envelope = max(Fraction(), lo - timing - empirical), hi + timing + empirical
    label, reason = "unresolved", None
    if timing > _TIMING_M:
        reason = "timing-budget"
    elif empirical > _EMPIRICAL_M:
        reason = "empirical-budget"
    elif envelope[1] < _LEVEL_M:
        label = "below"
    elif envelope[0] > _LEVEL_M:
        label = "above"
    else:
        reason = "overlaps-level"
    return dict(elapsed_s=second, status=label, reason=reason, profiles=profiles, delta_position_m=list(map(str, delta)),
                timing_bound_m=str(timing), empirical_bound_m=str(empirical), norm_interval_m=list(map(str, envelope)))


def _localization(samples: Sequence[dict[str, Any]], span: Fraction) -> dict[str, Any]:
    statuses = [sample["status"] for sample in samples]
    index = next((i for i in range(len(statuses) - 2) if statuses[i:i+3] == ["above"] * 3), None)
    before_grid = statuses if index is None else statuses[:index]
    unknown = [i+1 for i, status in enumerate(before_grid) if status == "unresolved"]
    below = max((i+1 for i, status in enumerate(before_grid) if status == "below"), default=None)
    found = index is not None and below is not None and index+1 - below <= 4
    return dict(status="sampled-bracket" if found else "unresolved",
                reason=None if found else "no-sustained-above" if index is None else "no-recent-interior-below",
                bracket_elapsed_s=[str(below), str(index+1)] if found and index is not None else ["0", str(span)],
                first_above_run_elapsed_s=None if index is None else [index+1, index+2, index+3],
                earlier_unresolved_elapsed_s=unknown,
                first_grid_crossing_claim=bool(found and not unknown and "above" not in before_grid))


def _json_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _match(observed: Any, expected: Any, label: str) -> None:
    # JSON comparison is type strict: true must not substitute for 1, including nested indices.
    try:
        equal = _json_bytes(observed) == _json_bytes(expected)
    except (TypeError, ValueError) as exc:
        raise GridAuditError(f"noncanonical receipt: {label}") from exc
    if not equal:
        raise GridAuditError(f"independent replay disagrees with {label}")


def audit(labels_pair: Sequence[Sequence[str]], intervals_pair: Sequence[Sequence[str]],
          state_words_pair: Sequence[Sequence[Sequence[str]]], start_hex: str, end_hex: str,
          report: Mapping[str, Any]) -> dict[str, Any]:
    """Independently verify the saved-only time grid and its first sampled bracket or refusal."""
    if len(labels_pair) != 2 or len(intervals_pair) != 2 or len(state_words_pair) != 2:
        raise GridAuditError("the diagnostic requires exactly two ordered sources")
    try:
        axes = tuple(_axis(labels, edges, start_hex, end_hex)
                     for labels, edges in zip(labels_pair, intervals_pair, strict=True))
    except (ValueError, OverflowError) as exc:
        if (report.get("status") != "unresolved-time-contract" or report.get("samples") not in (None, [])
                or type(report.get("reason")) is not str or not report["reason"]):
            raise GridAuditError("independent clock refusal disagrees with the receipt") from exc
        return dict(passed=True, checked_samples=0, time_axes_admitted=False,
                    localization_status="unresolved-time-contract", scientific_calls=0)

    series = (_Series.from_words(axes[0], state_words_pair[0]), _Series.from_words(axes[1], state_words_pair[1]))
    span = _word(end_hex) - _word(start_hex)
    if set(report) != {"endpoints", "samples", "localization"}:
        raise GridAuditError("admitted time axes require one complete comparison receipt")
    _match(report["endpoints"], [dict(elapsed_s=k, state_words=[list(states[i]) for states in state_words_pair])
                                 for i, k in ((0, "0"), (-1, str(span)))], "endpoint state words")
    n = (span.numerator - 1) // span.denominator
    recorded = report["samples"]
    if type(recorded) is not list or len(recorded) != n:
        raise GridAuditError("one receipt is required for every strictly interior integer second")
    samples = []
    for second, row in enumerate(recorded, 1):
        independently = _sample(series, second)
        _match(row, independently, f"interior grid second {second}")
        samples.append(independently)
    localization = _localization(samples, span)
    _match(report["localization"], localization, "first sampled bracket or refusal")
    return dict(passed=True, checked_samples=n, time_axes_admitted=True,
                localization_status=localization["status"], scientific_calls=0)

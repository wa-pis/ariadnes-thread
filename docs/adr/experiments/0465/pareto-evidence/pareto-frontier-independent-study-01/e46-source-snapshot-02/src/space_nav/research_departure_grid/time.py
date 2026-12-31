"""Certified elapsed-time enclosures for the archived powered-departure diagnostic.

This module does not reconstruct native keys. It constrains elapsed seconds
from stored rounded projections, short differences and exact endpoint receipts.
The retained caller must check the qualified clock build before interpreting
these constraints. All interval arithmetic after parsing binary64 is rational.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from hashlib import file_digest
import json
from math import inf, isfinite, nextafter
from pathlib import Path
import platform
import sys


PERIOD_S = 3600
WITHIN_PERIOD_RADIUS_S = Fraction(1, 2**49)
ROLLOVER_RADIUS_S = Fraction(1, 2**36)
MAX_ABSOLUTE_EPOCH_S = 2**42
_BUILD = "py312h2196d89_3"
_PACKAGE = "fd5a9c1a98723cbf7af202352990e189c296b46d4b0adabe29344e7565925e01"
_CLOCK_FILES = (
    ("include/tudat/basics/timeType.h",
     "215ef2ee0856a6d476580ec5a4c447a4403a4d51d11bde4cbdc410e423a316d6"),
    ("include/tudat/math/basic/basicMathematicsFunctions.h",
     "68b0d86c0a5d0c2eeadba6ed90b88db7098e7d5cc0eda0a7013b0cd2bc8f685d"),
    ("include/tudat/basics/utilities.h",
     "453747db3b4a758ee74917ffbea2edf4e20261636a32256409da35e72f9851f3"),
    ("lib/python3.12/site-packages/tudatpy/kernel.so",
     "4b36447713fef9a6ec23a73bd5642833381a0645ee573573144ed492f88b1f12"),
)


class TimeContractError(ValueError):
    """The qualified clock or archived elapsed time cannot be established."""


@dataclass(frozen=True, slots=True)
class Interval:
    """Closed interval with exact rational endpoints."""

    lo: Fraction
    hi: Fraction

    def __post_init__(self) -> None:
        for name in ("lo", "hi"):
            value = getattr(self, name)
            if type(value) not in (int, Fraction):
                raise TimeContractError("interval endpoints must be exact rationals")
            object.__setattr__(self, name, Fraction(value))
        if self.lo > self.hi:
            raise TimeContractError("empty interval")

    @classmethod
    def point(cls, value: Fraction | int) -> Interval:
        """Return the interval containing only this exact value."""
        if type(value) not in (Fraction, int):
            raise TimeContractError("point interval requires an exact rational")
        return cls(Fraction(value), Fraction(value))

    @property
    def midpoint(self) -> Fraction:
        """Return the exact midpoint, not a measured native value."""
        return (self.lo + self.hi) / 2

    @property
    def width(self) -> Fraction:
        """Return the exact width."""
        return self.hi - self.lo

    def contains(self, value: Fraction | int) -> bool:
        """Check membership including both endpoints."""
        return self.lo <= value <= self.hi

    def intersect(self, other: Interval) -> Interval:
        """Return the intersection or refuse contradictory constraints."""
        return Interval(max(self.lo, other.lo), min(self.hi, other.hi))

    def __add__(self, other: Interval | Fraction | int) -> Interval:
        other = _as_interval(other)
        return Interval(self.lo + other.lo, self.hi + other.hi)

    __radd__ = __add__

    def __neg__(self) -> Interval:
        return Interval(-self.hi, -self.lo)

    def __sub__(self, other: Interval | Fraction | int) -> Interval:
        return self + (-_as_interval(other))

    def __rsub__(self, other: Interval | Fraction | int) -> Interval:
        return _as_interval(other) - self

    def __mul__(self, other: Interval | Fraction | int) -> Interval:
        other = _as_interval(other)
        products = self.lo * other.lo, self.lo * other.hi, self.hi * other.lo, self.hi * other.hi
        return Interval(min(products), max(products))

    __rmul__ = __mul__

    def __truediv__(self, other: Interval | Fraction | int) -> Interval:
        other = _as_interval(other)
        if other.contains(0):
            raise TimeContractError("division by an interval containing zero")
        return self * Interval(1 / other.hi, 1 / other.lo)

    def __rtruediv__(self, other: Interval | Fraction | int) -> Interval:
        return _as_interval(other) / self


def _as_interval(value: Interval | Fraction | int) -> Interval:
    if isinstance(value, Interval):
        return value
    if type(value) in (int, Fraction):
        return Interval.point(value)
    raise TimeContractError("interval operations require exact rationals")


def _word(word: str) -> float:
    if type(word) is not str:
        raise TimeContractError("expected a canonical binary64 hexadecimal word")
    try:
        value = float.fromhex(word)
    except (ValueError, OverflowError) as error:
        raise TimeContractError("invalid binary64 hexadecimal word") from error
    if not isfinite(value) or value.hex() != word:
        raise TimeContractError("expected a canonical finite binary64 hexadecimal word")
    return value


def _label_bin_s(value: float) -> Interval:
    if abs(value) > MAX_ABSOLUTE_EPOCH_S:
        raise TimeContractError("epoch outside qualified clock domain")
    exact = Fraction(value)
    return Interval((exact + Fraction(nextafter(value, -inf))) / 2,
                    (exact + Fraction(nextafter(value, inf))) / 2)


def _short_interval_s(left: Interval, right: Interval, word: str) -> Interval:
    hour_start = (left.lo // PERIOD_S) * PERIOD_S
    # Closed bins on/near a boundary must allow the rollover case even if
    # their projected binary64 labels happen to print in one common hour.
    same_period = (hour_start + ROLLOVER_RADIUS_S < left.lo <= right.lo
                   and left.hi <= right.hi < hour_start + PERIOD_S - ROLLOVER_RADIUS_S)
    radius_s = WITHIN_PERIOD_RADIUS_S if same_period else ROLLOVER_RADIUS_S
    elapsed_s = Fraction(_word(word))
    step = Interval(elapsed_s - radius_s, elapsed_s + radius_s)
    if not 0 < step.lo <= step.hi < 2:
        raise TimeContractError("short time interval outside qualified positive sub-two-second domain")
    if right.hi - left.lo >= 2:
        raise TimeContractError("projected labels do not imply a sub-two-second step")
    return step


def _sweep(bins: tuple[Interval, ...], steps: tuple[Interval, ...], *, reverse: bool) -> list[Interval]:
    if reverse:
        mapped = [bins[-1]]
        for index in range(len(steps) - 1, -1, -1):
            mapped.append((mapped[-1] - steps[index]).intersect(bins[index]))
        return list(reversed(mapped))
    mapped = [bins[0]]
    for index, step in enumerate(steps):
        mapped.append((mapped[-1] + step).intersect(bins[index + 1]))
    return mapped


def enclose_axis(
    labels: tuple[str, ...], intervals: tuple[str, ...], start: str, end: str,
) -> tuple[Interval, ...]:
    """Enclose elapsed SI seconds from exact ignition to scheduled cutoff.

    `start` and `end` are constructor words already bound to native equality
    receipts. Actual tests of the pinned ABI belong outside this arithmetic.
    The two constraint sweeps intersect the labels at every step, preserving
    the cumulative prefix/suffix bounds and detecting chain contradictions.
    """
    if len(labels) < 2 or len(intervals) + 1 != len(labels) or (labels[0], labels[-1]) != (start, end):
        raise TimeContractError("axis length or endpoint labels disagree with constructor receipts")
    positions = tuple(map(_word, labels))
    if positions[0] >= positions[-1] or any(a > b for a, b in zip(positions, positions[1:])):
        raise TimeContractError("archive projected epochs are out of order")
    absolute_bins = tuple(map(_label_bin_s, positions))
    steps = tuple(_short_interval_s(left, right, word)
                  for left, right, word in zip(absolute_bins[:-1], absolute_bins[1:], intervals, strict=True))
    t0_s, t1_s = Fraction(positions[0]), Fraction(positions[-1])
    elapsed = (Interval.point(0), *(bin_s - t0_s for bin_s in absolute_bins[1:-1]), Interval.point(t1_s - t0_s))
    try:
        forward = _sweep(elapsed, steps, reverse=False)
        backward = _sweep(elapsed, steps, reverse=True)
        return tuple(a.intersect(b) for a, b in zip(forward, backward, strict=True))
    except TimeContractError as error:
        raise TimeContractError("inconsistent epoch projections, short intervals, or endpoint anchors") from error


def clock_qualification() -> dict[str, str | int]:
    """Check the qualified osx-arm64 Time backend by bytes, without loading it.

    The native conformance tests check the installed binary and compile-time
    binary64 ABI. File checks here make that qualification specific to this
    package, rather than assuming any `Time` implementation rounds identically.
    """
    info = sys.float_info
    if (sys.platform != "darwin" or platform.machine() != "arm64" or sys.version_info[:2] != (3, 12)
            or (info.radix, info.mant_dig, info.max_exp, info.rounds) != (2, 53, 1024, 1)):
        raise TimeContractError("unresolved-time-contract: unsupported Python or osx-arm64 binary64 ABI")
    prefix = Path(sys.prefix)
    try:
        record = json.loads((prefix / f"conda-meta/tudatpy-1.0.0-{_BUILD}.json").read_bytes())
        if not isinstance(record, dict) or any(record.get(key) != value for key, value in (
            ("name", "tudatpy"), ("version", "1.0.0"), ("build", _BUILD),
            ("subdir", "osx-arm64"), ("sha256", _PACKAGE),
        )):
            raise TimeContractError("unresolved-time-contract: unqualified TudatPy package metadata")
        for relative, expected in _CLOCK_FILES:
            with (prefix / relative).open("rb") as payload:
                observed = file_digest(payload, "sha256").hexdigest()
            if observed != expected:
                raise TimeContractError(f"unresolved-time-contract: unqualified clock source or binary: {relative}")
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise TimeContractError("unresolved-time-contract: clock backend pins could not be verified") from error
    return {
        "tudatpy": "1.0.0", "build": _BUILD, "subdir": "osx-arm64", "package_sha256": _PACKAGE,
        "long_double_mantissa_bits": 53, "long_double_max_exponent": 1024,
        "time_header_sha256": _CLOCK_FILES[0][1], "modulo_header_sha256": _CLOCK_FILES[1][1],
        "floor_header_sha256": _CLOCK_FILES[2][1], "kernel_sha256": _CLOCK_FILES[3][1],
        "period_s": PERIOD_S, "same_period_radius_s": str(WITHIN_PERIOD_RADIUS_S),
        "rollover_radius_s": str(ROLLOVER_RADIUS_S), "maximum_absolute_epoch_s": MAX_ABSOLUTE_EPOCH_S,
    }

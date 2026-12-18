"""Conformance of the offline clock admission; native tests use only Time."""

from __future__ import annotations

from fractions import Fraction
from math import inf, nextafter
from pathlib import Path
import platform
import subprocess
import sys

import pytest

from space_nav.research_departure_grid import time as clock


_PINNED_TIME_TARGET = pytest.mark.skipif(
    sys.platform != "darwin" or platform.machine() != "arm64",
    reason="constructed Time qualification targets only the retained osx-arm64 build",
)


def _words(*values: float) -> tuple[str, ...]:
    return tuple(value.hex() for value in values)


def test_exact_interval_arithmetic_and_contradictions() -> None:
    interval = clock.Interval(Fraction(-2), Fraction(-1))
    assert interval.midpoint == Fraction(-3, 2)
    assert interval.width == 1
    assert (2 + interval) * interval == clock.Interval(Fraction(-2), Fraction(0))
    assert 1 / interval == clock.Interval(Fraction(-1), Fraction(-1, 2))
    with pytest.raises(clock.TimeContractError, match="containing zero"):
        interval / (interval + 1)
    with pytest.raises(clock.TimeContractError, match="empty interval"):
        interval.intersect(clock.Interval.point(0))


def test_bidirectional_constraints_can_reduce_a_coincident_projection_to_thin_boxes() -> None:
    start = 272_000 * 3600.0 + 500.0
    # The midpoint's exact native epoch is not represented by its label.
    lag = 2.0**-27
    labels = _words(start, start, start + 1)
    boxes = clock.enclose_axis(labels, _words(lag, 1 - lag), labels[0], labels[-1])
    assert (boxes[0], boxes[-1]) == (clock.Interval.point(0), clock.Interval.point(1))
    assert boxes[1] == clock.Interval(Fraction(lag) - clock.WITHIN_PERIOD_RADIUS_S,
                                       Fraction(lag) + clock.WITHIN_PERIOD_RADIUS_S)
    assert boxes[1].lo > 0


def test_axis_refuses_contradictory_short_interval_or_label() -> None:
    start = 272_000 * 3600.0 + 500.0
    labels = _words(start, start + 0.75, start + 1)
    # The short intervals add to the cutoff but contradict a middle label.
    with pytest.raises(clock.TimeContractError, match="inconsistent epoch"):
        clock.enclose_axis(labels, _words(0.5, 0.5), labels[0], labels[-1])
    with pytest.raises(clock.TimeContractError, match="inconsistent epoch"):
        clock.enclose_axis(labels, _words(0.75, 0.125), labels[0], labels[-1])


@pytest.mark.parametrize("bad", ["inf", "nan", "0x1p+0", "-0x0.0p+0", "0x1.0000000000000p+1"])
def test_axis_refuses_invalid_or_unqualified_short_words(bad: str) -> None:
    labels = _words(500.0, 501.0)
    with pytest.raises(clock.TimeContractError):
        clock.enclose_axis(labels, (bad,), labels[0], labels[-1])


def test_axis_refuses_time_uncertainty_at_the_period_edge() -> None:
    start = 272_000 * 3600.0
    labels = _words(start, start, start + 0.5)
    with pytest.raises(clock.TimeContractError, match="qualified positive"):
        clock.enclose_axis(labels, _words(2.0**-45, 0.5 - 2.0**-45), labels[0], labels[-1])


def test_clock_qualification_refuses_an_unqualified_machine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clock.platform, "machine", lambda: "x86_64")
    with pytest.raises(clock.TimeContractError, match="unresolved-time-contract"):
        clock.clock_qualification()


@pytest.mark.live
@_PINNED_TIME_TARGET
def test_pinned_clock_abi_and_source_build_without_loading_trajectory() -> None:
    info = clock.clock_qualification()
    assert info["build"] == "py312h2196d89_3"
    assert (info["long_double_mantissa_bits"], info["long_double_max_exponent"]) == (53, 1024)
    compiler = Path("/usr/bin/clang++")
    probe = """
#if !defined(__APPLE__) || !defined(__aarch64__)
#error Unqualified target
#endif
static_assert(__FLT_RADIX__ == 2);
static_assert(__DBL_MANT_DIG__ == 53 && __DBL_MAX_EXP__ == 1024);
static_assert(__LDBL_MANT_DIG__ == 53 && __LDBL_MAX_EXP__ == 1024);
static_assert(sizeof(long double) == sizeof(double) && sizeof(double) == 8);
static_assert(sizeof(int) == 4);
"""
    subprocess.run([str(compiler), "-std=c++17", "-fsyntax-only", "-x", "c++", "-"],
                   input=probe, text=True, check=True, capture_output=True, timeout=15)


@pytest.mark.live
@_PINNED_TIME_TARGET
@pytest.mark.parametrize("inside", [True, False], ids=["same-hour", "rollover"])
def test_constructed_time_projection_difference_and_anchors(inside: bool) -> None:
    from tudatpy.astro.time_representation import Time

    assert clock.clock_qualification()["subdir"] == "osx-arm64"
    period = 272_000
    if inside:
        coords = ((period, 500.0), (period, 500.0 + 2.0**-27),
                  (period, 500.0 + 2.0**-26), (period, 500.25), (period, 501.0))
    else:
        coords = ((period, 3599.125), (period, nextafter(3600.0, -inf)),
                  (period + 1, 2.0**-24), (period + 1, 0.875))
    native = tuple(Time(p, r) for p, r in coords)
    absolute_s = tuple(Fraction(p * 3600) + Fraction(r) for p, r in coords)
    labels = _words(*(t.to_float() for t in native))
    assert labels == _words(*map(float, absolute_s))
    assert native[0] == Time(float.fromhex(labels[0]))
    assert native[-1] == Time(float.fromhex(labels[-1]))
    if inside:
        assert len(set(labels[:3])) == 1 and native[0] < native[1] < native[2]
    elapsed = tuple((right - left).to_float() for left, right in zip(native, native[1:]))
    for i, dt_s in enumerate(elapsed):
        radius_s = (clock.WITHIN_PERIOD_RADIUS_S if coords[i][0] == coords[i + 1][0]
                    else clock.ROLLOVER_RADIUS_S)
        assert abs(Fraction(dt_s) - (absolute_s[i + 1] - absolute_s[i])) <= radius_s
    boxes = clock.enclose_axis(labels, _words(*elapsed), labels[0], labels[-1])
    assert all(box.contains(t - absolute_s[0]) for box, t in zip(boxes, absolute_s, strict=True))


@pytest.mark.live
@_PINNED_TIME_TARGET
@pytest.mark.parametrize("left,right", [(0.01, 1.99), (1e-18, 1.000000000000001), (3598.75, 3599.875)])
def test_native_short_difference_matches_independent_same_period_oracle(left: float, right: float) -> None:
    from tudatpy.astro.time_representation import Time

    p = 272_000
    recorded = (Time(p, right) - Time(p, left)).to_float()
    expected = Fraction(right) - Fraction(left)
    assert abs(Fraction(recorded) - expected) <= clock.WITHIN_PERIOD_RADIUS_S


@pytest.mark.live
@_PINNED_TIME_TARGET
def test_native_rollover_error_can_exceed_rounding_of_the_short_word() -> None:
    from tudatpy.astro.time_representation import Time

    p = 272_000
    left, right = nextafter(3600.0, -inf), 2.0**-50
    observed = (Time(p + 1, right) - Time(p, left)).to_float()
    expected = Fraction(3600) + Fraction(right) - Fraction(left)
    discrepancy = abs(Fraction(observed) - expected)
    assert discrepancy > Fraction(nextafter(observed, inf)) - Fraction(observed)
    assert discrepancy < clock.ROLLOVER_RADIUS_S

"""Analytic and refusal cases for the E29.49 saved-only diagnostic."""

from fractions import Fraction

import pytest

from space_nav.research_departure_grid.math import (
    _classify,
    _localize,
    _norm_bounds,
    _polynomial,
    _State,
    compare,
)
from space_nav.research_departure_grid.time import Interval


def _position(t: Fraction) -> tuple[Fraction, Fraction, Fraction]:
    return 2**27+1024*t+2*t*t-t**3, -300*t+t**3, t*t/2


def _velocity(t: Fraction) -> tuple[Fraction, Fraction, Fraction]:
    return 1024+4*t-3*t*t, -300+3*t*t, t


def _words(t: Fraction, *, slope: Fraction = Fraction(), quartic: bool = False) -> tuple[str, ...]:
    x, y, z = _position(t)
    vx, vy, vz = _velocity(t)
    x += slope*t
    vx += slope
    if quartic:
        x += t**4/8
        vx += t**3/2
    return tuple(float(x).hex() for x in (x, y, z, vx, vy, vz, 2000-t))


def _axis(times: tuple[Fraction, ...], uncertainty: Fraction = Fraction()) -> tuple[Interval, ...]:
    return (Interval(times[0], times[0]),
            *(Interval(t-uncertainty, t+uncertainty) for t in times[1:-1]),
            Interval(times[-1], times[-1]))


def test_exact_cubics_on_same_epochs_preserve_words_and_find_sampled_bracket() -> None:
    # The profiles have distinct accepted interior epochs and exactly prescribed cubics.
    t2 = (Fraction(0), *(Fraction(2*k+1, 4) for k in range(16)), Fraction(8))
    t3 = tuple(Fraction(k, 2) for k in range(17))
    slope = Fraction(1, 32768)
    words2 = tuple(_words(t) for t in t2)
    unsigned = tuple(_words(t, slope=slope) for t in t3)
    words3 = ((unsigned[0][0], "-0x0.0p+0", *unsigned[0][2:]), *unsigned[1:])
    report = compare((_axis(t2), _axis(t3)), (words2, words3), Fraction(8))
    assert report["endpoints"] == [{"elapsed_s": "0", "state_words": [list(words2[0]), list(words3[0])]},
                                   {"elapsed_s": "8", "state_words": [list(words2[-1]), list(words3[-1])]}]
    assert [sample["elapsed_s"] for sample in report["samples"]] == list(range(1, 8))
    for k, sample in enumerate(report["samples"], 1):
        assert sample["delta_position_m"] == [str(slope*k), "0", "0"]
        assert sample["timing_bound_m"] == sample["empirical_bound_m"] == "0"
        assert sample["status"] == ("below" if k <= 3 else "above")
        for profile in sample["profiles"]:
            assert profile["hidden_residual_bounds_m"] == ["0", "0"]
            assert profile["wider_difference_bounds_m"] == ["0", "0"]
    assert report["localization"] == {
        "status": "sampled-bracket", "reason": None, "bracket_elapsed_s": ["3", "4"],
        "first_above_run_elapsed_s": [4, 5, 6], "earlier_unresolved_elapsed_s": [],
        "first_grid_crossing_claim": True,
    }


def test_hermite_reproduces_cubic_and_both_prescribed_endpoint_derivatives() -> None:
    a, b = Fraction(1, 8), Fraction(7, 4)
    left, right = _State.from_words(_words(a)), _State.from_words(_words(b))

    def evaluate(t: Fraction) -> tuple[Fraction, ...]:
        box = _polynomial(left, right, Interval(a, a), Interval(b, b), Interval(t, t))
        assert all(cell.lo == cell.hi for cell in box)
        return tuple(cell.lo for cell in box)

    # The four-point one-sided differentiator is exact for cubics.
    step = (b-a)/4
    for end, sign in ((a, 1), (b, -1)):
        derivatives = tuple(sum(coeff*value for coeff, value in zip((-11, 18, -9, 2), coord, strict=True))
                            / (6*sign*step) for coord in zip(*(evaluate(end+j*sign*step) for j in range(4)),
                                                            strict=True))
        assert derivatives == _velocity(end)
    assert evaluate(Fraction(3, 8)) == _position(Fraction(3, 8))


@pytest.mark.parametrize("mode,reason", [("quartic", "empirical-budget"), ("wide-time", "timing-budget"),
                                         ("ambiguous-knot", "ambiguous-stencil")])
def test_uncertain_timing_or_non_cubic_localizes_nothing(mode: str, reason: str) -> None:
    span = Fraction(8)
    times = (Fraction(0), *(Fraction(2*k+1, 4) for k in range(16)), span)
    if mode == "ambiguous-knot":
        times = tuple(Fraction(k, 2) for k in range(17))
    uncertainty = Fraction(1, 10**7) if mode != "quartic" else Fraction()
    axis = _axis(times, uncertainty)
    left = tuple(_words(t) for t in times)
    right = tuple(_words(t, slope=Fraction(1, 32768), quartic=mode == "quartic") for t in times)
    report = compare((axis, axis), (left, right), span)
    sample = report["samples"][2]
    assert sample["status"] == "unresolved"
    assert sample["reason"] == reason
    assert report["localization"]["status"] == "unresolved"
    if mode == "quartic":
        assert sample["timing_bound_m"] == "0"
        assert any(Fraction(v) > Fraction(1, 50_000) for v in sample["profiles"][1]["hidden_residual_bounds_m"])
    elif mode == "wide-time":
        assert Fraction(sample["timing_bound_m"]) > Fraction(1, 100_000)
    else:
        assert sample["profiles"] is None


def test_fractional_cutoff_exact_words_and_missing_support() -> None:
    span = Fraction(9, 4)
    times = (Fraction(), Fraction(1), span)
    words = tuple(_words(t) for t in times)
    report = compare((_axis(times), _axis(times)), (words, words), span)
    assert [row["elapsed_s"] for row in report["samples"]] == [1, 2]
    assert all(row["reason"] == "missing-stencil" for row in report["samples"])
    assert report["endpoints"][-1] == {"elapsed_s": "9/4", "state_words": [list(words[-1]), list(words[-1])]}
    assert report["localization"]["bracket_elapsed_s"] == ["0", "9/4"]


def test_exact_norm_rounding_and_inclusive_budgets_but_strict_threshold() -> None:
    assert _norm_bounds((Fraction(3), Fraction(4), Fraction())) == (Fraction(5), Fraction(5))
    lo, hi = _norm_bounds((Fraction(2), Fraction(2)))
    assert lo**2 < 8 < hi**2 and hi-lo == Fraction(1, 10**12)
    threshold = Fraction(1, 10_000)
    eps = Fraction(1, 10**12)
    b = Fraction(1, 100_000)
    e = 2*b
    assert _classify(threshold, threshold, b, e) == ("unresolved", "overlaps-level")
    assert _classify(threshold+eps, threshold+eps, b, e) == ("above", None)
    assert _classify(threshold-eps, threshold-eps, b, e) == ("below", None)
    assert _classify(threshold+eps, threshold+eps, b, e+eps) == ("unresolved", "empirical-budget")
    assert _classify(threshold+eps, threshold+eps, b+eps, e) == ("unresolved", "timing-budget")


def _classifications(values: str) -> list[dict[str, str | int]]:
    lookup = {"a": "above", "b": "below", "u": "unresolved"}
    return [{"elapsed_s": i, "status": lookup[v]} for i, v in enumerate(values, 1)]


@pytest.mark.parametrize("values,bracket,run,first,reason", [
    ("aaabaaa", ["0", "14"], [1, 2, 3], False, "no-recent-interior-below"),
    ("buuuuuaaa", ["0", "14"], [7, 8, 9], False, "no-recent-interior-below"),
    ("ubbaaa", ["3", "4"], [4, 5, 6], False, None),
    ("ababaaa", ["4", "5"], [5, 6, 7], False, None),
    ("buuuaaab", ["1", "5"], [5, 6, 7], False, None),
    ("babab", ["0", "14"], None, False, "no-sustained-above"),
])
def test_chronological_bracket_never_skips_an_unanchored_first_run(
    values: str, bracket: list[str], run: list[int] | None, first: bool, reason: str | None,
) -> None:
    observed = _localize(_classifications(values), Fraction(14))
    assert observed["bracket_elapsed_s"] == bracket
    assert observed["first_above_run_elapsed_s"] == run
    assert observed["first_grid_crossing_claim"] is first
    assert observed["reason"] == reason
    assert observed["earlier_unresolved_elapsed_s"] == [i for i, v in enumerate(values, 1)
                                                       if v == "u" and (run is None or i < run[0])]

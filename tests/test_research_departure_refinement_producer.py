"""Exact artificial geometry and ordering checks for ADR0418's screen."""

from dataclasses import replace
from fractions import Fraction

import pytest

from space_nav.research_departure_refinement.evidence import Grid, Profile, Screen
from space_nav.research_departure_refinement.producer import refine

_MICRO_M = Fraction(1, 10**6)
_PICO_M = Fraction(1, 10**12)
_LEVEL_M = 100 * _MICRO_M
_ZERO = Fraction()
_BELOW = ("below", None)
_ABOVE = ("above", None)
_OVERLAP = ("unresolved", "overlaps-level")
_MISSING = ("unresolved", "missing-stencil")


def _overlap(elapsed_s: int, x_um: int, transverse_um: int, empirical_um: int) -> Screen:
    x, b, e = (v * _MICRO_M for v in (x_um, transverse_um, empirical_um))
    p2 = Profile((_ZERO, _ZERO, _ZERO), ((_ZERO, _ZERO),) * 3, (_ZERO, _ZERO), (_ZERO, _ZERO))
    p3 = Profile((x, _ZERO, _ZERO), ((x, x), (-b, b), (_ZERO, _ZERO)), (_ZERO, _ZERO), (e, _ZERO))
    return Screen(elapsed_s, (max(_ZERO, x - b - e), x + b + e), b, e, (p2, p3))


def _grid(labels: tuple[tuple[str, str | None], ...], *targets: Screen) -> Grid:
    return Grid(Fraction(len(labels) + 1), targets, labels)


def test_transverse_uncertainty_can_clear_both_strict_sides_without_reducing_evidence() -> None:
    below = _overlap(1, 96, 6, 3)
    above = _overlap(2, 102, 6, 1)
    grid = _grid((_OVERLAP, _OVERLAP), below, above)
    result = refine(grid)
    assert result["labels"] == [list(_BELOW), list(_ABOVE)]
    assert result["localization"]["reason"] == "no-sustained-above"
    for target, row in zip(grid.targets, result["samples"], strict=True):
        lo, hi = map(Fraction, row["directional_norm_m"])
        x = target.profiles[1].position_m[0]
        b, e = target.timing_m, target.empirical_m
        assert lo == x  # y-interval crosses zero; its nearest point is zero.
        assert (hi - _PICO_M)**2 < x*x + b*b < hi*hi
        assert row["empirical_bound_m"] == str(e)
        assert row["timing_bound_m"] == str(b)
        assert list(map(Fraction, row["old_screen_m"])) == list(target.old_screen_m)
        assert list(map(Fraction, row["refined_screen_m"])) == [lo - e, hi + e]


def test_negative_coordinate_uses_correct_nearest_and_farthest_box_points() -> None:
    parent = _overlap(1, 96, 6, 3)
    t2, p = parent.profiles
    z = -3 * _MICRO_M
    p = replace(p, position_m=(*p.position_m[:2], z), position_boxes_m=(*p.position_boxes_m[:2], (z, z)))
    # Use exact rounded dyad-free legacy norm words for sqrt(96²+3²) µm.
    legacy_nominal = Fraction(96_046_863, 10**12)
    assert legacy_nominal**2 < (96*_MICRO_M)**2+z*z < (legacy_nominal+_PICO_M)**2
    target = replace(parent, old_screen_m=(legacy_nominal-parent.timing_m-parent.empirical_m,
                                           legacy_nominal+_PICO_M+parent.timing_m+parent.empirical_m),
                     profiles=(t2, p))
    output = refine(_grid((_OVERLAP,), target))["samples"][0]
    lo, hi = map(Fraction, output["directional_norm_m"])
    assert lo == legacy_nominal
    edge_squared = (96*_MICRO_M)**2 + (6*_MICRO_M)**2 + z*z
    assert (hi-_PICO_M)**2 < edge_squared < hi*hi


@pytest.mark.parametrize(("x_um", "b_um", "e_um", "touch"), [
    (99, 0, 1, 1), (101, 0, 1, 0), (96, 6, 5, None),
])
def test_preserved_empirical_radius_and_threshold_equality_remain_unresolved(
    x_um: int, b_um: int, e_um: int, touch: int | None,
) -> None:
    sample = _overlap(1, x_um, b_um, e_um)
    output = refine(_grid((_OVERLAP,), sample))["samples"][0]
    lo, hi = map(Fraction, output["refined_screen_m"])
    assert (output["status"], output["reason"]) == _OVERLAP
    assert lo <= _LEVEL_M <= hi
    if touch is not None:
        assert Fraction(output["refined_screen_m"][touch]) == _LEVEL_M
    assert output["empirical_bound_m"] == str(e_um*_MICRO_M)


def test_empty_intersection_fails_and_outside_targets_stay_immutable() -> None:
    honest = _overlap(2, 96, 6, 3)
    grid = _grid((_MISSING, _OVERLAP, _BELOW), honest)
    result = refine(grid)
    assert result["labels"] == [list(_MISSING), list(_BELOW), list(_BELOW)]
    assert grid.labels[1] == _OVERLAP
    disjoint = replace(_overlap(2, 80, 0, 0), old_screen_m=(_LEVEL_M, _LEVEL_M))
    with pytest.raises(ValueError, match="do not intersect"):
        refine(_grid(grid.labels, disjoint))
    with pytest.raises(ValueError, match="only declared saved threshold overlaps"):
        refine(_grid(grid.labels, replace(honest, elapsed_s=1)))
    with pytest.raises(ValueError, match="unique and strictly ordered"):
        refine(_grid(grid.labels, honest, honest))


@pytest.mark.parametrize(("anchor", "bracket", "reason"), [
    (3, ["3", "7"], None), (2, ["0", "14"], "no-recent-interior-below"),
])
def test_four_second_anchor_accepted_and_later_run_never_rescues_five_second_gap(
    anchor: int, bracket: list[str], reason: str | None,
) -> None:
    saved = [_MISSING] * 13
    saved[anchor-1] = _BELOW
    saved[6] = _OVERLAP
    saved[7:9] = [_ABOVE, _ABOVE]
    saved[9] = _BELOW
    saved[10:] = [_ABOVE] * 3
    checked = refine(_grid(tuple(saved), _overlap(7, 102, 6, 1)))["localization"]
    assert checked["bracket_elapsed_s"] == bracket
    assert checked["reason"] == reason
    assert checked["first_above_run_elapsed_s"] == [7, 8, 9]
    assert checked["earlier_unresolved_elapsed_s"] == [t for t in range(1, 7) if t != anchor]
    assert checked["first_grid_crossing_claim"] is False


def test_earlier_isolated_above_does_not_bar_sampled_bracket_but_bars_earliest_claim() -> None:
    result = refine(_grid((_ABOVE, _BELOW, _OVERLAP, _ABOVE, _ABOVE), _overlap(3, 102, 6, 1)))
    loc = result["localization"]
    assert loc["status"] == "sampled-bracket"
    assert loc["bracket_elapsed_s"] == ["2", "3"]
    assert loc["earlier_unresolved_elapsed_s"] == []
    assert loc["first_grid_crossing_claim"] is False


def test_full_shape_artificial_87_row_mask_preserves_the_other_4507_labels() -> None:
    saved = [_MISSING] * 4594
    saved[2609] = _BELOW
    saved[2610:2697] = [_OVERLAP] * 87
    saved[2697:2700] = [_ABOVE] * 3
    targets = tuple(_overlap(k, 96, 6, 3) for k in range(2611, 2698))
    grid = Grid(Fraction(18_377, 4), targets, tuple(saved))
    result = refine(grid)
    assert [r["elapsed_s"] for r in result["samples"]] == list(range(2611, 2698))
    assert result["labels"][:2610] + result["labels"][2697:] == [list(r) for r in saved[:2610]+saved[2697:]]
    assert result["labels"][2610:2697] == [list(_BELOW)] * 87
    loc = result["localization"]
    assert loc["bracket_elapsed_s"] == ["2697", "2698"]
    assert loc["first_above_run_elapsed_s"] == [2698, 2699, 2700]
    assert not loc["first_grid_crossing_claim"]

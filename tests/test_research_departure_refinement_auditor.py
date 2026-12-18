"""Independent directional auditing against manufactured certificates only."""

from copy import deepcopy
from fractions import Fraction
from typing import Any

import pytest

from space_nav.research_departure_refinement.auditor import RefinementAuditError, audit
from space_nav.research_departure_refinement.evidence import Box, Grid, Profile, Screen

_ZERO = Fraction()
_LEVEL = Fraction(1, 10_000)
_STEP = Fraction(1, 10**12)
_BELOW = ("below", None)
_ABOVE = ("above", None)
_OVERLAP = ("unresolved", "overlaps-level")
_UNKNOWN = ("unresolved", "ambiguous-stencil")


def _profile(x: Fraction, y_bound: Fraction, empirical: Fraction) -> Profile:
    return Profile(position_m=(x, _ZERO, _ZERO),
                   position_boxes_m=((x, x), (-y_bound, y_bound), (_ZERO, _ZERO)),
                   wider_m=(_ZERO, empirical), hidden_m=(_ZERO, _ZERO))


def _target(second: int, transverse: Fraction, nominal: Fraction, prior: Box,
            empirical: Fraction = _ZERO) -> Screen:
    return Screen(elapsed_s=second, old_screen_m=prior, timing_m=transverse, empirical_m=empirical,
                  profiles=(_profile(_ZERO, _ZERO, _ZERO), _profile(nominal, transverse, empirical)))


def _sample(source: Screen, direction_m: Box, refined_m: Box, label: tuple[str, str | None]) -> dict[str, Any]:
    return dict(elapsed_s=source.elapsed_s, directional_norm_m=list(map(str, direction_m)),
                old_screen_m=list(map(str, source.old_screen_m)), refined_screen_m=list(map(str, refined_m)),
                timing_bound_m=str(source.timing_m), empirical_bound_m=str(source.empirical_m),
                status=label[0], reason=label[1])


def _threshold_fixture(gap: int) -> tuple[Grid, dict[str, Any]]:
    # (399,40,401) is Pythagorean; 0.24 µm per unit gives 95.76..96.24 µm.
    # The legacy radius is 9.6 µm, so its upper screen was 105.36 µm.
    scale = Fraction(24, 10**8)
    x, y, hypotenuse = 399*scale, 40*scale, 401*scale
    target = _target(2, y, x, (x-y, x+y))
    first = gap + 2
    labels = [_UNKNOWN] * 14
    labels[1] = _OVERLAP
    labels[first-1:first+2] = [_ABOVE] * 3
    labels[9] = _BELOW  # A later run has its own acceptable anchor; it cannot substitute.
    labels[10:13] = [_ABOVE] * 3
    grid = Grid(span_s=Fraction(15), targets=(target,), labels=tuple(labels))
    labels[1] = _BELOW
    reason = None if gap == 4 else "no-recent-interior-below"
    report = {
        "samples": [_sample(target, (x, hypotenuse), (x, hypotenuse), _BELOW)],
        "labels": [list(x) for x in labels],
        "localization": dict(status="sampled-bracket" if reason is None else "unresolved", reason=reason,
                             bracket_elapsed_s=["2", "6"] if reason is None else ["0", "15"],
                             first_above_run_elapsed_s=[first, first+1, first+2],
                             earlier_unresolved_elapsed_s=[1, *range(3, first)], first_grid_crossing_claim=False),
    }
    return grid, report


@pytest.mark.parametrize(("gap", "decision"), [(4, "sampled-bracket"), (5, "unresolved")])
def test_audit_certifies_transverse_box_and_first_run(gap: int, decision: str) -> None:
    grid, report = _threshold_fixture(gap)
    receipt = audit(grid, report)
    assert receipt == dict(passed=True, checked_samples=1, checked_labels=14, localization_status=decision)


def _sole_unresolved(target: Screen, directional: Box, refined: Box) -> tuple[Grid, dict[str, Any]]:
    grid = Grid(span_s=Fraction(2), targets=(target,), labels=(_OVERLAP,))
    report = {
        "samples": [_sample(target, directional, refined, _OVERLAP)], "labels": [list(_OVERLAP)],
        "localization": dict(status="unresolved", reason="no-sustained-above", bracket_elapsed_s=["0", "2"],
                             first_above_run_elapsed_s=None, earlier_unresolved_elapsed_s=[1],
                             first_grid_crossing_claim=False),
    }
    return grid, report


def test_exact_threshold_is_unresolved_after_unchanged_empirical_radius() -> None:
    x = Fraction(99, 10**6)
    empirical = Fraction(1, 10**6)
    target = _target(1, _ZERO, x, (x-empirical, _LEVEL), empirical)
    grid, report = _sole_unresolved(target, (x, x), (x-empirical, _LEVEL))
    assert audit(grid, report)["localization_status"] == "unresolved"
    # A hypothetical narrower interval obtained by omitting the empirical radius is invalid.
    report["samples"][0]["refined_screen_m"] = [str(x), str(x)]
    with pytest.raises(RefinementAuditError, match="refined_screen_m"):
        audit(grid, report)


def test_sqrt_certificate_requires_outward_and_tight_bounds() -> None:
    x, y = Fraction(99, 10**6), Fraction(2, 10**6)
    empirical = Fraction(1, 10**6)
    hi = 99_020_200*_STEP  # ceil(sqrt(9805) * 1e6) at the declared resolution.
    target = _target(1, y, x, (x-y-empirical, x+y+empirical), empirical)
    grid, report = _sole_unresolved(target, (x, hi), (x-empirical, hi+empirical))
    assert audit(grid, report)["passed"] is True
    for corrupted in (hi-_STEP, hi+_STEP):
        mutated = deepcopy(report)
        mutated["samples"][0]["directional_norm_m"][1] = str(corrupted)
        with pytest.raises(RefinementAuditError, match="upper bound"):
            audit(grid, mutated)


@pytest.mark.parametrize(("alteration", "rejection"), [
    ("missing", "target receipt count"), ("target-second", "target second"), ("lower", "lower bound"),
    ("noncanonical", "canonical rational"), ("timing", "timing_bound_m"), ("empirical", "empirical_bound_m"),
    ("status", "status"), ("untargeted-label", "merged labels"), ("later-rescue", "first-run"),
])
def test_auditor_disallows_changed_evidence(alteration: str, rejection: str) -> None:
    grid, report = _threshold_fixture(5)
    sample = report["samples"][0]
    if alteration == "missing":
        report["samples"].clear()
    elif alteration == "target-second":
        sample["elapsed_s"] = 2.0  # JSON number type cannot substitute for an integer index.
    elif alteration == "lower":
        sample["directional_norm_m"][0] = str(Fraction(sample["directional_norm_m"][0]) + _STEP)
    elif alteration == "noncanonical":
        sample["directional_norm_m"][0] = "9576/100000000"
    elif alteration == "timing":
        sample["timing_bound_m"] = "0"
    elif alteration == "empirical":
        sample["empirical_bound_m"] = "1/100000"
    elif alteration == "status":
        sample["status"] = "above"
    elif alteration == "untargeted-label":
        report["labels"][0] = list(_BELOW)
    else:
        report["localization"]["first_above_run_elapsed_s"] = [11, 12, 13]
    with pytest.raises(RefinementAuditError, match=rejection):
        audit(grid, report)

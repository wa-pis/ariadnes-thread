"""Saved-only independent grid audit; the only fixtures are artificial states."""

from copy import deepcopy
from fractions import Fraction
from typing import Any

import pytest

from space_nav.research_departure_grid.audit import GridAuditError, audit
from space_nav.research_departure_grid.math import compare
from space_nav.research_departure_grid.time import enclose_axis


@pytest.fixture
def coupled_fixture() -> tuple[tuple[Any, ...], dict[str, Any]]:
    # The first and last dyadic anchors are exact. The nonuniform edge rows
    # bracket every integer grid second without assuming shared native nodes.
    start = 10.0**9 + 798.0  # close enough to an hour boundary to cross one below
    spans = (
        (0.0, *(n/4.0 for n in range(1, 24, 2)), 6.0),
        (0.0, *(n/8.0 for n in range(3, 48, 4)), 6.0),
    )
    starts = start.hex(), (start+6.0).hex()
    labels = tuple(tuple((start+t).hex() for t in grid) for grid in spans)
    intervals = tuple(tuple((b-a).hex() for a, b in zip(grid, grid[1:])) for grid in spans)
    states = tuple(tuple(tuple(v.hex() for v in (slope*t, 0.0, 0.0, slope, 0.0, 0.0, 2000.0-t))
                         for t in grid) for grid, slope in zip(spans, (0.0, 0.00004), strict=True))
    axes = tuple(enclose_axis(epochs, edges, *starts) for epochs, edges in zip(labels, intervals, strict=True))
    args = labels, intervals, states, *starts
    return args, compare(axes, states, Fraction(6))


def test_audit_rederives_first_observed_sampled_bracket(coupled_fixture: tuple[tuple[Any, ...], dict[str, Any]]) -> None:
    args, report = coupled_fixture
    receipt = audit(*args, report)
    assert receipt == dict(passed=True, checked_samples=5, time_axes_admitted=True,
                           localization_status="sampled-bracket", scientific_calls=0)
    # t=2 is 80 um whereas t=3 is 120 um; later points stay above 100 um.
    assert report["localization"]["bracket_elapsed_s"] == ["2", "3"]
    assert report["localization"]["first_above_run_elapsed_s"] == [3, 4, 5]


@pytest.mark.parametrize(("alteration", "rejection"), [
    ("endpoint", "endpoint state words"), ("support-index", "grid second 1"),
    ("hidden-residual", "grid second 1"), ("bound", "grid second 2"),
    ("missing-row", "every strictly interior"), ("wrong-bracket", "first sampled bracket"),
])
def test_audit_rejects_replaced_receipts(coupled_fixture: tuple[tuple[Any, ...], dict[str, Any]],
                                         alteration: str, rejection: str) -> None:
    args, original = coupled_fixture
    report = deepcopy(original)
    if alteration == "endpoint":
        report["endpoints"][0]["state_words"][0][0] = "-0x0.0p+0"
    elif alteration == "support-index":
        # This is bool == 1 under Python equality, but invalid as a receipt.
        indices = report["samples"][0]["profiles"][0]["support_indices"]
        indices[indices.index(1)] = True
    elif alteration == "hidden-residual":
        report["samples"][0]["profiles"][0]["hidden_residual_bounds_m"][0] = "17/4"
    elif alteration == "bound":
        report["samples"][1]["norm_interval_m"][0] = "0"
    elif alteration == "missing-row":
        report["samples"].pop()
    else:
        report["localization"]["bracket_elapsed_s"] = ["1", "3"]
    with pytest.raises(GridAuditError, match=rejection):
        audit(*args, report)


def test_audit_checks_the_actual_clock_refusal(coupled_fixture: tuple[tuple[Any, ...], dict[str, Any]]) -> None:
    (labels, intervals, states, start, end), report = coupled_fixture
    contradictory = ((0.5.hex(), *intervals[0][1:]), intervals[1])
    with pytest.raises(GridAuditError, match="clock refusal"):
        audit(labels, contradictory, states, start, end, report)
    refused = dict(status="unresolved-time-contract", samples=[], reason="anchor contradiction")
    checked = audit(labels, contradictory, states, start, end, refused)
    assert checked["time_axes_admitted"] is False and checked["checked_samples"] == 0
    with pytest.raises(GridAuditError, match="admitted time axes"):
        audit(labels, intervals, states, start, end, refused)

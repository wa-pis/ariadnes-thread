"""Artificial exact-plan accounting at the unchanged native call interface."""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_native_epoch.ignition_budget import IgnitionBudget, IgnitionBudgetError
from space_nav.research_native_epoch.ignition_contract import TRIAL_PATH, digest, plan

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def recipe() -> dict[str, Any]:
    return plan(json.loads((REPO / TRIAL_PATH).read_bytes()))


def budget_for(recipe: dict[str, Any], profile: str = "T2") -> IgnitionBudget:
    return IgnitionBudget("d0004-t0001", plan=recipe, profile=profile)


def dispatch(budget: IgnitionBudget, segment: dict[str, Any]) -> None:
    budget.prepare_segment(segment)
    budget.begin_arc(first_in_evaluation=segment["index"] == 0)


@pytest.mark.parametrize("profile", ["T2", "T3"])
def test_full_4398_plan_has_one_control_one_evaluation_and_no_legacy_quota(
    recipe: dict[str, Any], profile: str,
) -> None:
    budget = budget_for(recipe, profile)
    budget.begin_control()
    for ordinal, segment in enumerate(recipe["segments"]):
        before = budget.as_record()
        assert before["native_arc_propagations"] == before["accepted_segments"] == ordinal
        dispatch(budget, segment)
        pending = budget.as_record()
        assert pending["native_arc_propagations"] == ordinal + 1
        assert pending["accepted_segments"] == ordinal
        assert pending["pending_index"] == ordinal and pending["pending_dispatched"] is True
        budget.accept_segment(segment)
    final = budget.as_record()
    assert final == {
        "schema": "ariadna-e45-plan-budget-v1", "candidate_id": "d0004-t0001",
        "profile": recipe["profiles"][0 if profile == "T2" else 1], "plan_sha256": digest(recipe),
        "control_attempts": 1, "propagation_evaluations": 1, "native_arc_propagations": 4398,
        "accepted_segments": 4398, "pending_index": None, "pending_dispatched": False,
        "stopped": False, "complete": True,
    }
    # The completed plan is not a renewable quota or a second profile's grant.
    with pytest.raises(IgnitionBudgetError):
        budget.prepare_segment(recipe["segments"][0])
    assert budget.native_arc_propagations == budget.accepted_segments == 4398
    assert budget.as_record()["stopped"] is True


@pytest.mark.parametrize("action", ["without-control", "second-control", "without-grant",
                                      "duplicate-dispatch", "before-dispatch", "duplicate-accept",
                                      "pending-next", "unaccepted-next", "out-of-order"])
def test_protocol_refusals_seal_the_prefix(recipe: dict[str, Any], action: str) -> None:
    budget = budget_for(recipe)
    first, second = recipe["segments"][:2]
    if action != "without-control":
        budget.begin_control()
    with pytest.raises(IgnitionBudgetError):
        if action == "without-control":
            budget.prepare_segment(first)
        elif action == "second-control":
            budget.begin_control()
        elif action == "without-grant":
            budget.begin_arc(first_in_evaluation=True)
        elif action == "out-of-order":
            budget.prepare_segment(second)
        else:
            budget.prepare_segment(first)
            if action not in ("before-dispatch", "pending-next"):
                budget.begin_arc(first_in_evaluation=True)
            if action == "duplicate-dispatch":
                budget.begin_arc(first_in_evaluation=True)
            elif action == "before-dispatch":
                budget.accept_segment(first)
            elif action == "duplicate-accept":
                budget.accept_segment(first)
                budget.accept_segment(first)
            else:
                budget.prepare_segment(second)
    attempts, accepted = budget.native_arc_propagations, budget.accepted_segments
    assert budget.as_record()["stopped"] is True
    with pytest.raises(IgnitionBudgetError, match="stopped"):
        budget.check()
    assert (budget.native_arc_propagations, budget.accepted_segments) == (attempts, accepted)


@pytest.mark.parametrize("value", [False, 1, None, "yes"])
def test_first_dispatch_requires_literal_true(recipe: dict[str, Any], value: object) -> None:
    budget = budget_for(recipe)
    budget.begin_control()
    budget.prepare_segment(recipe["segments"][0])
    with pytest.raises(IgnitionBudgetError):
        budget.begin_arc(first_in_evaluation=value)  # type: ignore[arg-type]
    assert budget.native_arc_propagations == budget.propagation_evaluations == 0


@pytest.mark.parametrize("value", [True, 0, None])
def test_later_dispatch_requires_literal_false(recipe: dict[str, Any], value: object) -> None:
    budget = budget_for(recipe)
    budget.begin_control()
    first, second = recipe["segments"][:2]
    dispatch(budget, first)
    budget.accept_segment(first)
    budget.prepare_segment(second)
    with pytest.raises(IgnitionBudgetError):
        budget.begin_arc(first_in_evaluation=value)  # type: ignore[arg-type]
    assert budget.native_arc_propagations == budget.propagation_evaluations == 1


def test_failed_native_return_is_still_counted_and_cannot_resume(recipe: dict[str, Any]) -> None:
    budget = budget_for(recipe)
    budget.begin_control()
    dispatch(budget, recipe["segments"][0])
    # Native refusal, raw publication refusal or proof refusal does not accept.
    budget.stop()
    assert budget.native_arc_propagations == budget.propagation_evaluations == 1
    assert budget.accepted_segments == 0
    assert budget.as_record()["pending_dispatched"] is True
    with pytest.raises(IgnitionBudgetError, match="stopped"):
        budget.accept_segment(recipe["segments"][0])
    assert budget.native_arc_propagations == 1


@pytest.mark.parametrize("boundary", ["control", "prepare", "dispatch", "accept"])
def test_original_cancellation_object_is_preserved_and_counts_never_roll_back(
    recipe: dict[str, Any], boundary: str,
) -> None:
    original = KeyboardInterrupt("original explicit cancellation")
    armed = False

    def cancelled() -> None:
        if armed:
            raise original

    budget = IgnitionBudget("d0004-t0001", plan=recipe, profile="T2", cancelled=cancelled)
    first = recipe["segments"][0]
    if boundary != "control":
        budget.begin_control()
    if boundary in ("dispatch", "accept"):
        budget.prepare_segment(first)
    if boundary == "accept":
        budget.begin_arc(first_in_evaluation=True)
    before = budget.as_record()
    armed = True
    with pytest.raises(KeyboardInterrupt) as caught:
        {"control": budget.begin_control, "prepare": lambda: budget.prepare_segment(first),
         "dispatch": lambda: budget.begin_arc(first_in_evaluation=True),
         "accept": lambda: budget.accept_segment(first)}[boundary]()
    assert caught.value is original
    assert budget.native_arc_propagations == before["native_arc_propagations"]
    assert budget.accepted_segments == before["accepted_segments"]
    assert budget.as_record()["stopped"] is True


def test_shared_none_returning_cancellation_callback_is_not_a_boolean_adapter(
    recipe: dict[str, Any],
) -> None:
    calls: list[None] = []

    def cancelled() -> None:
        calls.append(None)

    budget = IgnitionBudget("d0004-t0001", plan=recipe, profile="T3", cancelled=cancelled)
    budget.begin_control()
    dispatch(budget, recipe["segments"][0])
    budget.accept_segment(recipe["segments"][0])
    assert len(calls) == 4
    assert budget.native_arc_propagations == budget.accepted_segments == 1


def test_exact_segment_copy_cannot_be_mutated_into_a_different_grant(recipe: dict[str, Any]) -> None:
    budget = budget_for(recipe)
    budget.begin_control()
    first = deepcopy(recipe["segments"][0])
    budget.prepare_segment(first)
    first["origin_slot"] = False
    budget.begin_arc(first_in_evaluation=True)
    with pytest.raises(ValueError):
        budget.accept_segment(first)
    assert budget.native_arc_propagations == 1 and budget.accepted_segments == 0
    assert budget.as_record()["stopped"] is True


@pytest.mark.parametrize("field", ["candidate_id", "profile", "control_attempts",
    "propagation_evaluations", "native_arc_propagations", "accepted_segments"])
def test_public_identity_and_counts_are_read_only(recipe: dict[str, Any], field: str) -> None:
    budget = budget_for(recipe)
    with pytest.raises(AttributeError):
        setattr(budget, field, 0)


@pytest.mark.parametrize("change", ["candidate", "profile", "plan", "cancelled"])
def test_constructor_refuses_unbound_identity_or_plan(recipe: dict[str, Any], change: str) -> None:
    kwargs: dict[str, Any] = {"plan": recipe, "profile": "T2"}
    candidate = "d0004-t0001"
    if change == "candidate":
        candidate = "case39"
    elif change == "profile":
        kwargs["profile"] = "T1"
    elif change == "cancelled":
        kwargs["cancelled"] = False
    else:
        altered = deepcopy(recipe)
        altered["segments"][99:101] = altered["segments"][99:101][::-1]
        kwargs["plan"] = altered
    with pytest.raises(ValueError):
        IgnitionBudget(candidate, **kwargs)

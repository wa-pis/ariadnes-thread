"""Typed plan-bound E45 accounting at the original native dispatch boundary.

Counts describe the admitted recipe, not research resource quotas.  This class
never imports the scientific engine or modifies its legacy 32/228 budget.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Protocol

from .ignition_contract import (
    PROFILE_IDS, digest, validate_plan, validate_segment, validate_trial_plan,
    validate_trial_segment,
)


class IgnitionBudgetError(ValueError):
    """An E45 dispatch is not the next admitted plan action."""


class NativeResearchBudget(Protocol):
    """The narrow existing guard/native-dispatch accounting interface."""

    @property
    def candidate_id(self) -> str: ...

    @property
    def native_arc_propagations(self) -> int: ...

    def check(self) -> None: ...

    def begin_arc(self, *, first_in_evaluation: bool) -> None: ...


class IgnitionBudget:
    """One profile, one control/evaluation and a monotonic exact-plan prefix.

    ``prepare_segment`` grants one pending original dispatch.  The shared
    engine's existing ``begin_arc`` consumes it immediately before the native
    call.  Only ``accept_segment`` after every original decision/publication
    opens the next ordinal.  An unaccepted attempt cannot be resumed or reset.
    """

    __slots__ = (
        "_candidate", "_profile", "_plan_sha256", "_length", "_cancelled",
        "_controls", "_evaluations", "_attempted", "_accepted", "_pending",
        "_dispatched", "_stopped", "_segment_validator",
    )

    def __init__(
        self, candidate_id: str, *, plan: Mapping[str, Any], profile: str,
        cancelled: Callable[[], None] | None = None,
    ) -> None:
        self._initialize(candidate_id, admitted=validate_plan(plan), profile=profile,
                         cancelled=cancelled, segment_validator=validate_segment)

    def _initialize(
        self, candidate_id: str, *, admitted: Mapping[str, Any], profile: str,
        cancelled: Callable[[], None] | None,
        segment_validator: Callable[[Mapping[str, Any]], dict[str, Any]],
    ) -> None:
        if type(candidate_id) is not str or candidate_id != "d0004-t0001":
            raise IgnitionBudgetError("E45 budget: candidate differs")
        profiles = {"T2": PROFILE_IDS[0], "T3": PROFILE_IDS[1]}
        if type(profile) is not str or profiles.get(profile, profile) not in PROFILE_IDS:
            raise IgnitionBudgetError("E45 budget: profile differs")
        if cancelled is not None and not callable(cancelled):
            raise IgnitionBudgetError("E45 budget: cancellation must be callable")
        self._segment_validator = segment_validator
        self._candidate = candidate_id
        self._profile = profiles.get(profile, profile)
        self._plan_sha256 = digest(admitted)
        self._length = admitted["segments_per_complete_profile"]
        self._cancelled = cancelled
        self._controls = self._evaluations = self._attempted = self._accepted = 0
        self._pending: dict[str, Any] | None = None
        self._dispatched = self._stopped = False

    @property
    def candidate_id(self) -> str:
        return self._candidate

    @property
    def profile(self) -> str:
        return self._profile

    @property
    def control_attempts(self) -> int:
        return self._controls

    @property
    def propagation_evaluations(self) -> int:
        return self._evaluations

    @property
    def native_arc_propagations(self) -> int:
        return self._attempted

    @property
    def accepted_segments(self) -> int:
        return self._accepted

    def _fail(self, message: str) -> None:
        self._stopped = True
        raise IgnitionBudgetError(f"E45 budget: {message}")

    def check(self) -> None:
        """Honor explicit cancellation without adding a deadline/resource cap."""
        if self._stopped:
            self._fail("stopped profile cannot continue")
        if self._cancelled is not None:
            try:
                self._cancelled()
            except BaseException:
                self._stopped = True
                raise

    def begin_control(self) -> None:
        self.check()
        if self._controls or self._attempted or self._pending is not None:
            self._fail("one control per profile required")
        self._controls = 1

    def prepare_segment(self, segment: Mapping[str, Any]) -> None:
        """Bind the exact next ordinal/name/epoch/origin before shared dispatch."""
        self.check()
        try:
            admitted = self._segment_validator(segment)
        except (TypeError, ValueError):
            self._stopped = True
            raise
        if (self._controls != 1 or self._pending is not None
                or self._attempted != self._accepted
                or admitted["index"] != self._accepted
                or self._accepted >= self._length):
            self._fail("next segment requires the exact accepted plan prefix")
        self._pending = admitted
        self._dispatched = False

    def begin_arc(self, *, first_in_evaluation: bool) -> None:
        """Count at the unchanged native boundary, including failed returns."""
        self.check()
        if (type(first_in_evaluation) is not bool or self._pending is None
                or self._dispatched or self._attempted >= self._length
                or first_in_evaluation is not (self._attempted == 0)):
            self._fail("native dispatch requires one exact pending segment")
        if self._attempted == 0:
            self._evaluations = 1
        elif self._evaluations != 1:
            self._fail("one evaluation per profile required")
        self._attempted += 1
        self._dispatched = True

    def accept_segment(self, segment: Mapping[str, Any]) -> None:
        """Close one fully accepted/published attempt without copying a ledger."""
        self.check()
        try:
            admitted = self._segment_validator(segment)
        except (TypeError, ValueError):
            self._stopped = True
            raise
        if (self._pending is None or not self._dispatched
                or admitted != self._pending or self._attempted != self._accepted + 1):
            self._fail("acceptance requires the pending dispatched segment")
        self._accepted += 1
        self._pending = None
        self._dispatched = False

    def stop(self) -> None:
        """Seal an honest failed/incomplete prefix; counts never roll back."""
        self._stopped = True

    def as_record(self) -> dict[str, Any]:
        """Return compact accounting only, not a scientific acceptance proof."""
        return {
            "schema": "ariadna-e45-plan-budget-v1", "candidate_id": self._candidate,
            "profile": self._profile, "plan_sha256": self._plan_sha256,
            "control_attempts": self._controls, "propagation_evaluations": self._evaluations,
            "native_arc_propagations": self._attempted, "accepted_segments": self._accepted,
            "pending_index": None if self._pending is None else self._pending["index"],
            "pending_dispatched": self._dispatched, "stopped": self._stopped,
            "complete": self._accepted == self._length and not self._stopped,
        }


class TrialIgnitionBudget(IgnitionBudget):
    """The same monotonic dispatch accounting bound to one admitted trial plan."""

    __slots__ = ()

    def __init__(
        self, candidate_id: str, *, plan: Mapping[str, Any], profile: str,
        cancelled: Callable[[], None] | None = None,
    ) -> None:
        admitted = validate_trial_plan(plan)
        self._initialize(candidate_id, admitted=admitted, profile=profile,
            cancelled=cancelled,
            segment_validator=lambda segment: validate_trial_segment(segment, admitted))

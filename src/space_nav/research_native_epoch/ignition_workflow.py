"""E45 collection with immutable per-ordinal publications and bounded views.

States use SI/SSB/J2000, epochs TDB seconds since J2000.  No scientific
backend is imported until the real injected preparation/evaluation boundary.
"""

from __future__ import annotations

from collections.abc import Callable
import gzip
from pathlib import Path
from typing import Any, Protocol

from . import workflow as original
from .capture import CaptureSession
from .ignition_audit import (
    admit, audit_arc, audit_records, compact, decision, identity, metadata,
    scientific_prefix, scope, endpoint, compare,
)
from .ignition_contract import (
    CONTINUATION_METHOD_ID, METHOD_ID, PROFILE_IDS, validate_trial_plan,
)
from ..research_e31.tnw_refusal_contract import encode, file_sha256
from ..research_e36.trial import CaseData
from ..research_e37.inputs import read, require

METHOD = METHOD_ID
PROFILES = PROFILE_IDS

__all__ = ["Boundary", "NativeBoundary", "METHOD", "PROFILES", "admit", "audit_records",
           "collect", "collect_profile", "identity", "metadata", "scope", "scientific_prefix"]


class Boundary(Protocol):
    """Inject data/evaluation without an alternate admission or audit path."""

    def saved(self, repo: Path) -> CaseData: ...
    def inputs(self, repo: Path) -> CaseData: ...
    def archive(self, repo: Path) -> Any: ...
    def git(self, repo: Path, *args: str) -> bytes: ...
    def prepare(self, manifest: CaseData, archive: Any,
                bundle: CaseData) -> tuple[Any, CaseData]: ...
    def evaluate(self, setup: Any, saved: CaseData, profile: str,
                 directory: Path, retain: Callable[[int, CaseData], None], *,
                 prefix_check: Callable[[CaseData], None] | None,
                 endpoint_check: Callable[[int, CaseData], None],
                 cancelled: Callable[[], None]) -> CaseData: ...


class NativeBoundary:
    """Real preparation is the sole ephemeris boundary; saved admission is pure."""

    archive = staticmethod(original.NativeBoundary.archive)
    git = staticmethod(original.NativeBoundary.git)
    prepare = staticmethod(original.NativeBoundary.prepare)

    @staticmethod
    def saved(repo: Path) -> CaseData:
        from .ignition_contract import admit_static

        return admit_static(repo)

    @staticmethod
    def inputs(repo: Path) -> CaseData:
        from ..research_e33.native import qualification_inputs

        return qualification_inputs(repo)

    @staticmethod
    def evaluate(setup: Any, saved: CaseData, profile: str, directory: Path,
                 retain: Callable[[int, CaseData], None], *,
                 prefix_check: Callable[[CaseData], None] | None,
                 endpoint_check: Callable[[int, CaseData], None],
                 cancelled: Callable[[], None]) -> CaseData:
        from .ignition_flight import evaluate

        return evaluate(setup, saved, profile, directory, retain,
                        prefix_check=prefix_check, endpoint_check=endpoint_check, cancelled=cancelled)


def _note(primary: BaseException, secondary: BaseException) -> None:
    primary.add_note(f"E45 secondary publication/cleanup: {type(secondary).__name__}: {secondary}")


def _publish(path: Path, value: CaseData) -> None:
    original._publish(path, encode(value))


def collect_profile(root: Path, campaign_root: Path, bundle: CaseData, base: CaseData,
                    setup: Any, boundary: Boundary, invocation: CaseData,
                    bridge: CaseData, reference: list[CaseData] | None, *,
                    decision_policy: Callable[..., CaseData] | None = None,
                    admitted_plan: CaseData | None = None) -> CaseData:
    """Retain one raw arc, one active scope and compact sealed endpoint entries."""
    require((decision_policy is None) is (admitted_plan is None),
            "dynamic collection needs both admitted plan and decision policy")
    if admitted_plan is not None:
        require(encode(bundle["plan"]) == encode(admitted_plan)
                and invocation["method_id"] == CONTINUATION_METHOD_ID,
                "dynamic collection plan/method differs")
    for name in ("flight", "epoch-capture", "indices"):
        (root/name).mkdir()
    plan, profile = bundle["plan"]["segments"], invocation["profile"]
    row: CaseData | None = None
    primary: BaseException | None = None
    returned_error: CaseData | None = None
    secondary_errors: list[CaseData] = []
    phase = "evaluation"
    entries: list[CaseData] = []
    origins: dict[int, list[str]] = {}
    prior: CaseData | None = None
    current: tuple[int, CaseData, str] | None = None
    manager: Any = None
    accepted = attempted = records = 0
    burn_mass: str | None = None
    session = CaptureSession(root/"epoch-capture", invocation, qualifier=lambda: bundle["clock"], terminal=True)

    def faulted(fault: BaseException, stage: str) -> None:
        nonlocal primary
        if returned_error is not None or primary is not None and primary is not fault:
            secondary_errors.append({"stage": stage, "type": type(fault).__name__, "message": str(fault)})
        if primary is None:
            primary = fault
        elif primary is not fault:
            _note(primary, fault)

    def cancelled() -> None:
        if (campaign_root/"cancel.request").exists():
            raise KeyboardInterrupt("E45 cancellation before next native segment")

    def bind(index: int, incoming: list[str]) -> None:
        nonlocal manager
        if manager is not None:
            manager.__exit__(None, None, None)
            manager = None
        segment = plan[index]
        slot = segment["origin_slot"]
        if slot not in origins:
            # Original logical installation only: burn, first day, first transit.
            origins[slot] = incoming[:3]
        manager = session.bind_arc(segment["name"], incoming=incoming, origin=origins[slot],
                                   metadata=metadata(segment, profile, method_id=invocation["method_id"]))
        manager.__enter__()

    def seal(chosen: CaseData | None) -> None:
        nonlocal current
        require(current is not None, "E45 no current raw arc to seal")
        index, arc, pin = current
        require(index == len(entries), "E45 sealed index is not monotonic")
        view = session.sealed_arc(index)
        endpoint = compact(arc)
        value = {"schema": "ariadna-e45-sealed-arc-v1", "index": index,
                 "arc": {"path": f"flight/arc-{index:08d}.json.gz", "sha256": pin},
                 "capture": view, "endpoint": endpoint, "decision": chosen}
        relative = f"indices/segment-{index:08d}.json"
        _publish(root/relative, value)
        entries.append({"index": index, "path": relative, "sha256": file_sha256(root/relative),
                        "endpoint": endpoint})
        current = None

    def retain(index: int, arc: CaseData) -> None:
        nonlocal current, attempted, records
        require(type(index) is int and index == records < len(plan) and current is None
                and arc["segment"] == plan[index], "E45 raw publication order/scope differs")
        path = root/"flight"/f"arc-{index:08d}.json.gz"
        original._publish(path, gzip.compress(encode(arc), mtime=0))
        current = index, arc, file_sha256(path)
        attempted += int(arc["attempted"])
        records += 1

    def checked(index: int, arc: CaseData) -> None:
        nonlocal accepted, prior, burn_mass
        require(current is not None and current[0] == index and current[1] is arc,
                "E45 endpoint callback lacks its retained raw arc")
        cancelled()
        # Audit origin installation independently; bind's scope origins are not proof.
        checked_origins = {slot: value for slot, value in origins.items()
                           if prior is not None and slot != plan[index]["origin_slot"]}
        if prior is not None and prior["segment"]["origin_slot"] == plan[index]["origin_slot"]:
            checked_origins[plan[index]["origin_slot"]] = origins[plan[index]["origin_slot"]]
        audit_arc(arc, plan[index], base, profile, prior, checked_origins, admitted_plan=admitted_plan)
        if index == 0:
            burn_mass = arc["end"][-1]
        require(burn_mass is not None, "E45 original fresh burn mass unavailable")
        other = None if reference is None else reference[index]["endpoint"]
        common_mass = burn_mass if reference is None else reference[0]["endpoint"]["end"][-1]
        if decision_policy is None:
            chosen = decision(root, session.sealed_arc(index), arc, plan[index], invocation, bridge,
                              bundle, base, other, common_mass)
        else:
            proof, _, _ = endpoint(root, session.sealed_arc(index), arc, plan[index], invocation,
                                   bridge, admitted_plan=admitted_plan)
            chosen = decision_policy(root, session.sealed_arc(index), arc, plan[index], invocation,
                                     bridge, bundle, base, other, common_mass, proof=proof)
            # A campaign policy may add checks, never bypass shared native or
            # full-profile gates even if its own implementation is defective.
            require(chosen["accepted"] is not True or proof["qualified_for_next_dispatch"] is True
                    and (other is None or compare(arc["end"], other["end"])["passed"] is True),
                    "continuation policy bypasses native/domain/profile gate")
        seal(chosen)
        require(chosen["accepted"] is True, "E45 endpoint domain/prefix/reference/profile/oracle refused")
        accepted += 1
        prior = compact(arc)
        cancelled()
        if index+1 < len(plan):
            bind(index+1, arc["end"])

    try:
        with session:
            initial = [*base["seed"]["initial_state_si_hex"], base["seed"]["initial_mass_kg_hex"]]
            try:
                cancelled()
                bind(0, initial)
                row = boundary.evaluate(setup, bundle["trial"], profile, root/"flight", retain,
                                        prefix_check=None, endpoint_check=checked, cancelled=cancelled)
                if row["error"] is not None:
                    returned_error = {key: row["error"][key] for key in ("type", "message")}
                phase = "profile-publication"
                _publish(root/"profile.json", row)
            except BaseException as fault:
                faulted(fault, phase)
            finally:
                if current is not None:
                    try:
                        seal(None)
                    except BaseException as fault:
                        faulted(fault, "seal-publication")
                if manager is not None:
                    try:
                        manager.__exit__(None, None, None)
                        manager = None
                    except BaseException as fault:
                        faulted(fault, "scope-cleanup")
    except BaseException as fault:
        faulted(fault, "session-cleanup")
    # Full ledgers are materialized only once, then reduced to compact custody.
    try:
        evidence = session.evidence()
        terminal = evidence["terminal"]
        capture = {"schema": "ariadna-e45-capture-summary-v1", "identity": invocation,
                   "status": evidence["status"], "first_failure": evidence["first_failure"],
                   "capture_errors": evidence["capture_errors"], "checks_count": len(evidence["checks"]),
                   "terminal": {key: terminal[key] for key in ("status", "pending", "capture_errors")}
                   | {"capsules_count": len(terminal["capsules"])}}
        phase = "capture-publication"
        _publish(root/"capture.json", capture)
        phase = "index-publication"
        _publish(root/"index.json", {"schema": "ariadna-e45-sealed-index-v1", "entries": entries})
    except BaseException as fault:
        faulted(fault, phase)
    result = {"profile": profile, "row": row,
              "first_error": returned_error if returned_error is not None else None if primary is None else {
                  "type": type(primary).__name__, "message": str(primary)},
              "secondary_errors": secondary_errors,
              "arc_records": records, "retained_attempted_arcs": attempted,
              "attempted_arcs": attempted if row is None else row["attempted_arcs"],
              "attempted_arcs_status": "retained-lower-bound" if row is None else "returned-evaluator",
              "accepted_endpoints": accepted,
              "complete": primary is None and row is not None and row["status"] == "complete" and accepted == len(plan),
              "target_closure": False, "physical_validation": False}
    try:
        _publish(root/"result.json", result)
    except BaseException as fault:
        if primary is None:
            raise
        _note(primary, fault)
    if primary is not None:
        raise primary
    return result


def collect(root: Path, bundle: CaseData, base: CaseData, setup: Any,
            boundary: Boundary, request: CaseData, manifest: CaseData, bridge: CaseData,
            archive: Any) -> None:
    """One original T2 and independently prepared conditional T3, never a resume."""
    admit(base, bundle, request["source_compatibility"])
    results: list[CaseData] = []
    reference = None
    primary: BaseException | None = None
    try:
        for index, profile in enumerate(PROFILES):
            if (root/"cancel.request").exists():
                raise KeyboardInterrupt("E45 cancellation before profile preparation")
            if index:
                require(results[-1]["complete"] is True, "E45 T3 cannot follow incomplete T2")
                setup, fresh = boundary.prepare(manifest, archive, bundle)
                admit(fresh, bundle, request["source_compatibility"])
                require(fresh == base, "E45 fresh T3 physical context differs")
            folder = root/("T2", "T3")[index]
            folder.mkdir()
            _publish(folder/"base.json", base)
            try:
                result = collect_profile(folder, root, bundle, base, setup, boundary,
                                         identity(request, base, bundle, profile), bridge, reference)
            except BaseException as fault:
                try:
                    path = folder/"result.json"
                    if path.exists():
                        results.append(read(path))
                except BaseException as secondary:
                    _note(fault, secondary)
                raise
            results.append(result)
            if not result["complete"]:
                break
            if index == 0:
                reference = read(folder/"index.json")["entries"]
    except BaseException as fault:
        primary = fault
    summary = {"profiles": results, "attempted_arcs": sum(r["attempted_arcs"] for r in results),
               "attempted_arcs_status": "returned-evaluators" if all(
                   r["attempted_arcs_status"] == "returned-evaluator" for r in results) else "includes-retained-lower-bound",
               "complete": primary is None and len(results) == 2 and all(r["complete"] for r in results),
               "target_closure": False, "physical_validation": False,
               "ephemeris_query_count": None, "ephemeris_query_count_status": "unavailable",
               "first_error": next((r["first_error"] for r in results if r["first_error"] is not None),
                                   None if primary is None else {"type": type(primary).__name__, "message": str(primary)})}
    try:
        _publish(root/"result.json", summary)
    except BaseException as fault:
        if primary is None:
            raise
        _note(primary, fault)
    if primary is not None:
        raise primary


def collect_trial_profile(
    root: Path, campaign_root: Path, bundle: CaseData, base: CaseData,
    setup: Any, boundary: Boundary, invocation: CaseData, bridge: CaseData,
    reference: list[CaseData] | None, *, decision_policy: Callable[..., CaseData],
) -> CaseData:
    """Collect one full trial forward half using the original streaming engine.

    Caller must independently admit current sources/physics and provide a
    boundary whose evaluate method is ``ignition_flight.evaluate_trial``. The
    declared policy owns per-trial comparisons; native/custody/domain/guard and
    mass checks cannot be replaced by that policy.
    """
    admitted = validate_trial_plan(bundle["plan"])
    return collect_profile(root, campaign_root, bundle, base, setup, boundary,
                           invocation, bridge, reference,
                           decision_policy=decision_policy, admitted_plan=admitted)

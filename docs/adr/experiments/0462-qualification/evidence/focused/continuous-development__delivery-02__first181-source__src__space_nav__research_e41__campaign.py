"""Deterministic adaptive controller; scientific decisions are replayable offline."""

from __future__ import annotations

from collections.abc import Callable
import math
from pathlib import Path
from typing import TypeAlias

from . import numerics
from .storage import Observations, trial_at
from ..research_e31.tnw_refusal_contract import encode, file_sha256
from ..research_e36.trial import CaseData, decode, words
from ..research_e37.inputs import read
from ..research_e38.__main__ import write
from ..research_e40.anchor import PROFILE_GATES, need

Gate: TypeAlias = Callable[[str, Path, Path | None], CaseData]


def closed(row: CaseData) -> bool:
    return row["status"] == "complete" and all(
        row["residual"][key] <= limit
        for key, limit in zip(
            ("position_m", "speed_m_s", "mass_kg"), PROFILE_GATES, strict=True
        )
    )


def physically_admitted(row: CaseData) -> bool:
    """Keep physical admission separate from numerical seam closure."""
    return (
        row["status"] == "complete"
        and row.get("eligible") is True
        and type(row.get("cutoff_reserve_kg")) in (int, float)
        and math.isfinite(row["cutoff_reserve_kg"])
        and row["cutoff_reserve_kg"] > 0.0
        and row["residual"]["mass_kg"] <= PROFILE_GATES[2]
    )


def selected(
    center: list[str], proposal: CaseData, bundle: CaseData, base: CaseData
) -> list[str]:
    """Independently re-admit the exact represented physical command."""
    offset = decode(proposal["offset_hex"], 7)
    raw = words(numerics.Probe("selected", offset).controls(center))
    need(
        trial_at(raw, bundle["anchor"], base) is not None,
        "emitted selected command is physically inadmissible",
    )
    return raw


def context(
    node: Path, bundle: CaseData, base: CaseData
) -> tuple[CaseData, numerics.Domain]:
    info = read(node / "node.json")
    need(
        set(info) == {"center_hex", "radius_hex", "t2", "t3"},
        "accepted node fields differ",
    )
    trial = trial_at(info["center_hex"], bundle["anchor"], base)
    need(trial is not None, "invalid accepted center")
    if trial is None:
        raise AssertionError("unreachable")
    return info, numerics.domain(info["center_hex"], base, words(trial.epochs))


def profile_review(node: Path, store: Observations) -> CaseData:
    info = read(node / "node.json")
    t2 = store.checked(info["t2"], info["center_hex"], "T2")
    need(t2["status"] == "complete", "incomplete accepted center")
    store.checked(info["t3"], info["center_hex"], "T3", t2["cutoff"])
    return {
        "profile": store.profiles(info["t2"], info["t3"]),
        "node_sha256": file_sha256(node / "node.json"),
        "evidence": store.evidence((info["t2"], info["t3"])),
    }


def plan_record(domain: numerics.Domain) -> CaseData:
    planned = numerics.plan(domain)
    return {k: v for k, v in planned.items() if k != "trials"} | {
        "trials": [
            {"name": p.name, "offset_hex": words(p.offset)} for p in planned["trials"]
        ]
    }


def stencil_review(
    node: Path, bundle: CaseData, base: CaseData, store: Observations
) -> tuple[CaseData, list[CaseData], numerics.Domain]:
    info, domain = context(node, bundle, base)
    fresh = profile_review(node, store)
    need(
        encode(fresh) == encode(read(node / "profile-audit.json")),
        "profile audit differs",
    )
    need(fresh["profile"]["admitted"], "response dispatched before profile admission")
    plan = plan_record(domain)
    need(encode(plan) == encode(read(node / "plan.json")), "stencil plan differs")
    measured = read(node / "stencil.json")
    need(set(measured) == {"refs"}, "stencil receipt fields differ")
    refs = measured["refs"]
    probes = numerics.plan(domain)["trials"]
    need(
        plan["admitted"] and type(refs) is list and 0 <= len(refs) <= len(probes),
        "invalid measured stencil",
    )
    rows = []
    for i, (ref, probe) in enumerate(zip(refs, probes, strict=False)):
        row = store.checked(ref, words(probe.controls(info["center_hex"])), "T2")
        rows.append(row)
        need(i == 0 or ref not in refs[:i], "collapsed or repeated stencil")
        need(
            row["status"] == "complete" or i == len(refs) - 1,
            "dispatch after native refusal",
        )
    need(
        not refs or refs[0] == info["t2"], "baseline did not reuse accepted observation"
    )
    return fresh["profile"]["profile_anchor"], rows, domain


def _entries(
    path: Path, required: set[str], pairs: tuple[tuple[str, str], ...] = ()
) -> None:
    """Reject ignored receipts, incomplete process sidecars and symbolic artifacts."""
    need(path.is_dir() and not path.is_symlink(), "invalid evidence directory")
    found = {p.name for p in path.iterdir()}
    allowed = set(required)
    for first, second in pairs:
        if first in found or second in found:
            need(first in found and second in found, "incomplete process sidecars")
            allowed.update((first, second))
    need(found == allowed, "unaccounted campaign artifact")
    need(all(not p.is_symlink() for p in path.iterdir()), "symbolic campaign artifact")


def _solver_receipts(attempt: Path, proposal: CaseData) -> None:
    directory = attempt / "solver"
    ledger = proposal.get("solver_returns", [])
    need(type(ledger) is list, "invalid solver ledger")
    if not directory.exists():
        need(not ledger, "missing append-only solver returns")
        return
    names = {f"return-{i:08d}.json" for i in range(len(ledger))}
    _entries(directory, names)
    need(
        all(
            encode(read(directory / f"return-{i:08d}.json")) == encode(row)
            for i, row in enumerate(ledger)
        ),
        "append-only solver return differs",
    )


def response_gate(
    node: Path,
    attempt: Path,
    bundle: CaseData,
    base: CaseData,
    store: Observations,
    *,
    retained: CaseData | None = None,
) -> CaseData:
    """Produce one affine proposal, or audit its retained words without a solver."""
    profile, rows, domain = stencil_review(node, bundle, base, store)
    need(
        len(rows) == 29 and all(r["status"] == "complete" for r in rows),
        "response incomplete",
    )
    widths = read(node / "plan.json")["widths"]
    model = numerics.diagnostics(profile, rows, tuple(widths))
    request = read(attempt / "request.json")
    radius = float.fromhex(request["radius_hex"])
    need(math.isfinite(radius) and radius > 0, "invalid trust radius")
    returned = 0

    def record_return(row: CaseData) -> None:
        nonlocal returned
        write(attempt / "solver" / f"return-{returned:08d}.json", row)
        returned += 1

    if retained is None:
        (attempt / "solver").mkdir()
    proposal = (
        numerics.solve(
            model,
            rows[0],
            domain,
            radius,
            record_return=record_return,
            feasible=lambda z: (
                trial_at(words(domain.controls(z)), bundle["anchor"], base) is not None
            ),
        )
        if retained is None
        else numerics.audit_prediction(model, rows[0], retained["proposal"], domain)
    )
    need(proposal["radius"] == radius, "proposal radius differs")
    _solver_receipts(attempt, proposal)
    if proposal["admitted"]:
        selected(read(node / "node.json")["center_hex"], proposal, bundle, base)
    refs = read(node / "stencil.json")["refs"]
    info = read(node / "node.json")
    return {
        "model": model,
        "proposal": proposal,
        "node_sha256": file_sha256(node / "node.json"),
        "plan_sha256": file_sha256(node / "plan.json"),
        "request_sha256": file_sha256(attempt / "request.json"),
        "evidence": store.evidence((*refs, info["t3"])),
    }


def next_radius(
    radius: float, proposal: CaseData, result: CaseData, domain: numerics.Domain
) -> CaseData:
    return numerics.update_radius(radius, proposal, result, domain)


def drive(
    root: Path, bundle: CaseData, base: CaseData, store: Observations, gate: Gate
) -> CaseData:
    """Run qualified corrections without a campaign count or wall-clock quota."""
    nodes = root / "nodes"
    nodes.mkdir()
    center = bundle["center_hex"]
    radius, index, accepted_count = 1.0, 0, 0
    accepted: str | None = None
    outcome = "not-started"
    while True:
        if (root / "cancel.request").exists():
            outcome = "cancelled"
            break
        t2 = accepted or store.observe(center, "T2")
        current = store.checked(t2, center, "T2")
        need(current["status"] == "complete", "initial center incomplete")
        t3 = store.observe(center, "T3", current["cutoff"])
        node = nodes / f"node-{index:08d}"
        node.mkdir()
        write(
            node / "node.json",
            {"center_hex": center, "radius_hex": radius.hex(), "t2": t2, "t3": t3},
        )
        review = gate("_profile", node, None)
        if store.row(t3)["status"] != "complete":
            outcome = "native-refused"
            write(node / "result.json", {"outcome": outcome})
            break
        if not review["profile"]["admitted"]:
            outcome = "profile-refused"
            write(node / "result.json", {"outcome": outcome})
            break
        if not all(physically_admitted(row) for row in (current, store.row(t3))):
            outcome = "physical-center-refused"
            write(node / "result.json", {"outcome": outcome})
            break
        if (root / "cancel.request").exists():
            outcome = "cancelled"
            write(
                node / "result.json",
                {"outcome": outcome, "boundary": "profile-reviewed"},
            )
            break
        if closed(current):
            if not closed(store.row(t3)):
                outcome = "profile-dependent-seam-refused"
            else:
                store.confirm(t2, t3)
                confirmation = gate("_confirmation", node, None)
                outcome = (
                    "numerical-orbit-closed"
                    if confirmation["confirmed"]
                    else "forward-confirmation-refused"
                )
            write(node / "result.json", {"outcome": outcome})
            break
        _, domain = context(node, bundle, base)
        plan = plan_record(domain)
        write(node / "plan.json", plan)
        if not plan["admitted"]:
            outcome = "unrepresentable-stencil"
            write(node / "result.json", {"outcome": outcome})
            break
        refs = []
        for probe in numerics.plan(domain)["trials"]:
            if (root / "cancel.request").exists():
                break
            ref = store.observe(words(probe.controls(center)), "T2")
            refs.append(ref)
            if store.row(ref)["status"] != "complete":
                break
        write(node / "stencil.json", {"refs": refs})
        if len(refs) != 29 or any(
            store.row(ref)["status"] != "complete" for ref in refs
        ):
            outcome = (
                "cancelled" if (root / "cancel.request").exists() else "native-refused"
            )
            write(node / "result.json", {"outcome": outcome})
            break
        attempts = node / "attempts"
        attempts.mkdir()
        number = 0
        while True:
            if (root / "cancel.request").exists():
                outcome = "cancelled"
                write(node / "result.json", {"outcome": outcome})
                break
            attempt = attempts / f"attempt-{number:08d}"
            attempt.mkdir()
            write(attempt / "request.json", {"radius_hex": radius.hex()})
            proposed = gate("_gate", node, attempt)
            prediction = gate("_prediction", node, attempt)
            need(
                encode(prediction) == encode(proposed),
                "independent prediction audit differs",
            )
            if (root / "cancel.request").exists():
                write(
                    attempt / "decision.json",
                    {
                        "candidate": None,
                        "result": {"confirmed": False},
                        "transition": {
                            "action": "stop",
                            "radius_hex": radius.hex(),
                            "reason": "cancelled",
                        },
                        "native_refusal": False,
                        "cancelled_before_trial": True,
                    },
                )
                outcome = "cancelled"
                write(node / "result.json", {"outcome": outcome})
                break
            result: CaseData = {"confirmed": False}
            proposal = proposed["proposal"]
            need(
                store.evidence((*refs, t3)) == proposed["evidence"],
                "evidence changed after admission",
            )
            candidate = None
            if proposal["admitted"]:
                raw = selected(center, proposal, bundle, base)
                candidate = store.observe(raw, "T2")
                row = store.checked(candidate, raw, "T2")
                result = numerics.step_result(current, row, proposed["model"], proposal)
                if row["status"] != "complete":
                    proposal = proposal | {"action": "stop", "reason": "native-refused"}
                if result["confirmed"]:
                    accepted, center = candidate, raw
                    accepted_count += 1
            transition = next_radius(radius, proposal, result, domain)
            write(
                attempt / "decision.json",
                {
                    "candidate": candidate,
                    "result": result,
                    "transition": transition,
                    "native_refusal": proposal.get("reason") == "native-refused",
                },
            )
            if proposal["action"] == "stop" or transition["action"] == "stop":
                outcome = proposal["reason"] or transition["reason"]
                write(node / "result.json", {"outcome": outcome})
                break
            radius = float.fromhex(transition["radius_hex"])
            if result["confirmed"]:
                write(
                    node / "result.json",
                    {
                        "outcome": "accepted",
                        "candidate": candidate,
                        "center_hex": center,
                    },
                )
                break
            number += 1
        if outcome != "not-started":
            break
        index += 1
    result = {
        "outcome": outcome,
        "last_center_hex": center,
        "last_accepted": accepted,
        "accepted_steps": accepted_count,
        "orbit_closure": outcome == "numerical-orbit-closed",
        "physical_validation": False,
    }
    write(root / "result.json", result)
    return result


def audit(
    root: Path, bundle: CaseData, base: CaseData, store: Observations
) -> CaseData:
    """Reconstruct all decisions, selected centers and final closure without solving."""
    center, radius, accepted = bundle["center_hex"], 1.0, None
    need(
        (root / "nodes").is_dir() and not (root / "nodes").is_symlink(),
        "invalid nodes directory",
    )
    nodes = sorted((root / "nodes").iterdir())
    final = read(root / "result.json")
    seen_refs: set[str] = set()
    count, confirmation_attempts, confirmation_reused = 0, 0, 0
    confirmed_forward = False
    outcome = "cancelled" if not nodes and (root / "cancel.request").exists() else None
    for index, node in enumerate(nodes):
        need(
            node.name == f"node-{index:08d}" and outcome is None,
            "unexpected node or dispatch after stop",
        )
        info, domain = context(node, bundle, base)
        expected_entries = {"node.json", "profile-audit.json", "result.json"}
        sidecars = (("_profile.out", "_profile.err"),)
        need(
            info["center_hex"] == center
            and info["radius_hex"] == radius.hex()
            and (accepted is None or info["t2"] == accepted),
            "accepted center or radius changed",
        )
        review = profile_review(node, store)
        need(
            encode(review) == encode(read(node / "profile-audit.json")),
            "profile receipt differs",
        )
        seen_refs.update((info["t2"], info["t3"]))
        disposition = read(node / "result.json")
        t2, t3 = store.row(info["t2"]), store.row(info["t3"])
        cancelled_after_profile = disposition == {
            "outcome": "cancelled",
            "boundary": "profile-reviewed",
        }
        if t3["status"] != "complete":
            outcome = "native-refused"
        elif not review["profile"]["admitted"]:
            outcome = "profile-refused"
        elif not all(physically_admitted(row) for row in (t2, t3)):
            outcome = "physical-center-refused"
        elif cancelled_after_profile:
            need(
                (root / "cancel.request").exists(),
                "missing profile cancellation request",
            )
            outcome = "cancelled"
        elif closed(t2):
            if not closed(t3):
                outcome = "profile-dependent-seam-refused"
            else:
                expected_entries.add("confirmation-audit.json")
                sidecars += (("_confirmation.out", "_confirmation.err"),)
                confirmed_forward = True
                confirmation = store.confirmation(info["t2"], info["t3"])
                need(
                    encode(confirmation)
                    == encode(read(node / "confirmation-audit.json")),
                    "forward confirmation receipt differs",
                )
                confirmation_attempts = confirmation["attempted_arcs"]
                confirmation_reused = confirmation["reused_native_arcs"]
                outcome = (
                    "numerical-orbit-closed"
                    if confirmation["confirmed"]
                    else "forward-confirmation-refused"
                )
        else:
            expected_entries.add("plan.json")
            plan = plan_record(domain)
            need(encode(plan) == encode(read(node / "plan.json")), "plan changed")
            if not plan["admitted"]:
                outcome = "unrepresentable-stencil"
            else:
                expected_entries.add("stencil.json")
                _, rows, _ = stencil_review(node, bundle, base, store)
                refs = read(node / "stencil.json")["refs"]
                seen_refs.update(refs)
                if len(refs) != 29 or any(row["status"] != "complete" for row in rows):
                    if (root / "cancel.request").exists() and disposition[
                        "outcome"
                    ] == "cancelled":
                        outcome = "cancelled"
                    else:
                        need(
                            rows and rows[-1]["status"] != "complete",
                            "incomplete stencil without a refusal",
                        )
                        outcome = "native-refused"
                else:
                    expected_entries.add("attempts")
                    need(
                        (node / "attempts").is_dir()
                        and not (node / "attempts").is_symlink(),
                        "invalid attempts directory",
                    )
                    attempts = sorted((node / "attempts").iterdir())
                    done = False
                    for number, attempt in enumerate(attempts):
                        need(
                            attempt.name == f"attempt-{number:08d}" and not done,
                            "dispatch after accepted/blocked proposal",
                        )
                        need(
                            read(attempt / "request.json")["radius_hex"]
                            == radius.hex(),
                            "radius transition changed",
                        )
                        retained = read(attempt / "gate.json")
                        attempt_entries = {
                            "request.json",
                            "gate.json",
                            "prediction-audit.json",
                            "decision.json",
                        }
                        if (attempt / "solver").exists():
                            attempt_entries.add("solver")
                        _entries(
                            attempt,
                            attempt_entries,
                            (
                                ("_gate.out", "_gate.err"),
                                ("_prediction.out", "_prediction.err"),
                            ),
                        )
                        checked = response_gate(
                            node, attempt, bundle, base, store, retained=retained
                        )
                        need(
                            encode(checked) == encode(retained),
                            "affine gate receipt differs",
                        )
                        need(
                            encode(checked)
                            == encode(read(attempt / "prediction-audit.json")),
                            "independent prediction receipt differs",
                        )
                        decision = read(attempt / "decision.json")
                        proposal = retained["proposal"]
                        if decision.get("cancelled_before_trial") is True:
                            cancelled = {
                                "candidate": None,
                                "result": {"confirmed": False},
                                "transition": {
                                    "action": "stop",
                                    "radius_hex": radius.hex(),
                                    "reason": "cancelled",
                                },
                                "native_refusal": False,
                                "cancelled_before_trial": True,
                            }
                            need(
                                (root / "cancel.request").exists()
                                and encode(decision) == encode(cancelled),
                                "cancelled selection receipt differs",
                            )
                            outcome, done = "cancelled", True
                            continue
                        result: CaseData = {"confirmed": False}
                        if proposal["admitted"]:
                            ref = decision["candidate"]
                            raw = selected(center, proposal, bundle, base)
                            row = store.checked(ref, raw, "T2")
                            seen_refs.add(ref)
                            result = numerics.step_result(
                                t2, row, retained["model"], proposal
                            )
                            if row["status"] != "complete":
                                proposal = proposal | {
                                    "action": "stop",
                                    "reason": "native-refused",
                                }
                            if result["confirmed"]:
                                accepted, center = ref, raw
                                count += 1
                        else:
                            need(
                                decision["candidate"] is None,
                                "native trial after refused prediction",
                            )
                        transition = next_radius(radius, proposal, result, domain)
                        expected = {
                            "candidate": decision["candidate"],
                            "result": result,
                            "transition": transition,
                            "native_refusal": proposal.get("reason")
                            == "native-refused",
                        }
                        need(
                            encode(expected) == encode(decision),
                            "physical step decision differs",
                        )
                        if (
                            proposal["action"] == "stop"
                            or transition["action"] == "stop"
                        ):
                            outcome = proposal["reason"] or transition["reason"]
                            done = True
                        else:
                            radius = float.fromhex(transition["radius_hex"])
                            if result["confirmed"]:
                                need(
                                    disposition
                                    == {
                                        "outcome": "accepted",
                                        "candidate": accepted,
                                        "center_hex": center,
                                    },
                                    "accepted center receipt differs",
                                )
                                done = True
                    if not done:
                        need(
                            (root / "cancel.request").exists(),
                            "missing terminal attempt",
                        )
                        outcome = "cancelled"
        _entries(node, expected_entries, sidecars)
        if outcome is not None:
            need(
                disposition
                == (
                    {"outcome": outcome, "boundary": "profile-reviewed"}
                    if cancelled_after_profile
                    else {"outcome": outcome}
                )
                and index == len(nodes) - 1,
                "node stop disposition differs",
            )
    if outcome is None and (root / "cancel.request").exists():
        outcome = "cancelled"
    need(outcome is not None, "missing terminal campaign disposition")
    expected_final = {
        "outcome": outcome,
        "last_center_hex": center,
        "last_accepted": accepted,
        "accepted_steps": count,
        "orbit_closure": outcome == "numerical-orbit-closed",
        "physical_validation": False,
    }
    need(
        encode(expected_final) == encode(final),
        "final accepted center or closure differs",
    )
    need(store.references() == seen_refs, "unaccounted physical observation")
    native_attempts = store.new_pair_native_arcs(seen_refs)
    need(
        type(native_attempts) is int and native_attempts >= 0,
        "invalid native pair accounting",
    )
    need(
        all(
            type(v) is int and v >= 0
            for v in (confirmation_attempts, confirmation_reused)
        ),
        "invalid confirmation accounting",
    )
    if not confirmed_forward:
        need(not (root / "confirmation").exists(), "unaccounted forward confirmation")
    return expected_final | {
        "new_pair_native_arcs": native_attempts,
        "new_confirmation_native_arcs": confirmation_attempts,
        "reused_confirmation_native_arcs": confirmation_reused,
        "new_native_arcs": native_attempts + confirmation_attempts,
        "observations": len(seen_refs),
        "nodes": len(nodes),
    }

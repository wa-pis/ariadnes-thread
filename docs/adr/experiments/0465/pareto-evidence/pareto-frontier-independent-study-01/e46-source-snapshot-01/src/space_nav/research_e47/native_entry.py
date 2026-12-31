"""Qualified E47 episodes on the maintained durable physical path."""
from __future__ import annotations

import argparse
from collections.abc import Callable
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import time
from typing import Any, Protocol

from . import __main__ as saved_entry, optimization, owner, policy
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e36.trial import digest
from ..research_e37.inputs import read, require
from ..research_e38.evidence import verify_context
from ..research_e41 import continuation, continuation_entry as legacy
from ..research_e41 import continuation_recovery as recovery
from ..research_e41.continuation_store import FullObservations, baseline
from ..research_e41.storage import files
from ..research_native_epoch import ignition_audit
from ..research_native_epoch.continuation_inventory import current_inventory
from ..research_native_epoch.continuation_qualification import audit_dynamic_qualification
from ..research_native_epoch.ignition_qualification import audit_qualification
from ..research_native_epoch.inputs import safe_file
from ..research_native_epoch.ladder_entry import bridge

Record = dict[str, Any]
SCHEMA = "ariadna-e47-first-experiment-qualification-v1"
CONTINUOUS_SCHEMA = "ariadna-e47-continuous-qualification-v1"
CAMPAIGN_GRANT_SHA256 = "0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa"
PRIOR_Q = "docs/adr/experiments/0458-qualification.json"
PRIOR_SHA256 = "af71f3cfbc70b3737cc8e80daaa3b0a12034e70a0d7b69dadf8baa0a9520928d"
FLAGS = ("portable_passed", "live_passed", "frozen_checkout_passed", "static_domain_passed",
         "cold_entry_passed", "native_controls_passed", "independent_review_passed")
write = recovery.durable_write


def continuous(q: Record) -> bool:
    """A continuous authority is distinct from the frozen first experiment."""
    require(q.get("schema") in (SCHEMA, CONTINUOUS_SCHEMA), "E47 execution scope differs")
    return q["schema"] == CONTINUOUS_SCHEMA


def initial_action(q: Record) -> str:
    """Distinguish a frozen correction from measured validation or arrival."""
    action = q.get("initial_action", "frozen-proposal")
    require(action in ("frozen-proposal", "model-validation", "coverage-expansion", "terminal-confirmation")
            and (continuous(q) or action == "frozen-proposal"),
            "E47 initial execution action differs")
    return action


def execution_policy(q: Record, starting_plan: Record | None = None) -> policy.Policy:
    """Keep historical first-pair execution separate from a scoped successor."""
    action = initial_action(q)
    require(starting_plan is None or action in ("model-validation", "coverage-expansion"),
            "E47 unexpected starting validation")
    return (policy.Policy(starting_plan=starting_plan,
                          terminal_confirmation=action == "terminal-confirmation") if continuous(q)
            else FirstExperimentPolicy())


class Boundary(Protocol):
    """Inject data/evaluation, never a second admission or physics implementation."""

    def saved(self, repo: Path) -> Record: ...
    def inputs(self, repo: Path) -> Record: ...
    def archive(self, repo: Path) -> Any: ...
    def git(self, repo: Path, *args: str) -> bytes: ...
    def prepare(self, manifest: Record, archive: Any, bundle: Record) -> tuple[Any, Record]: ...
    def recovery_registry(self, repo: Path) -> Path: ...
    def proposal_identity(self, repo: Path) -> Record: ...
    def native_evidence(self, repo: Path, q: Record, bundle: Record,
                        expected: Record, authority: Record) -> Record: ...
    def ownership(self, plan: Record, proof: Record) -> Record: ...
    def store(self, root: Path, repo: Path, bundle: Record, base: Record, archive: Any,
              manifest: Record | None, request: Record, authority: Record,
              lineage: Record) -> tuple[Any, Record]: ...


def descriptor(repo: Path, raw: Record) -> Path:
    """Authenticate pinned local bytes without following symbolic links."""
    require(type(raw) is dict and set(raw) == {"path", "sha256"}
            and type(raw["path"]) is str and is_sha256(raw["sha256"]), "E47 descriptor differs")
    path = Path(raw["path"])
    require(".." not in path.parts, "E47 unsafe descriptor path")
    path = path if path.is_absolute() else repo / path
    require(not any(item.is_symlink() for item in (path, *path.parents))
            and path.is_file() and file_sha256(path) == raw["sha256"], "E47 descriptor bytes differ")
    return path


class NativeBoundary(legacy.NativeBoundary):
    """Reuse native setup, full observation store and independent raw auditors."""

    ownership = staticmethod(owner.collect)

    @staticmethod
    def proposal_identity(repo: Path) -> Record:
        return {"sources": saved_entry.sources(repo), "runtime": saved_entry.runtime()}

    @staticmethod
    def native_evidence(repo: Path, q: Record, bundle: Record,
                        expected: Record, authority: Record) -> Record:
        return {key: auditor(repo, q[key + "_evidence"], bundle, expected, authority)
                for key, auditor in (("controlled", audit_qualification),
                                     ("dynamic_controlled", audit_dynamic_qualification))}

    @staticmethod
    def parent_store(parent_root: Path, repo: Path, bundle: Record, archive: Any,
                     ancestors: frozenset[Path] = frozenset()) -> FullObservations:
        """Open original contexts recursively; no parent claim or cache transfer."""
        from . import seed

        require(parent_root.is_absolute() and parent_root.is_dir()
                and parent_root not in ancestors
                and not any(item.is_symlink() for item in (parent_root, *parent_root.parents)),
                "E47 unsafe parent run")
        parent_request = read(safe_file(parent_root, "request.json"))
        parent_base = read(safe_file(parent_root, "base.json"))
        parent_q_path = safe_file(parent_root, "qualification.json")
        parent_q = read(parent_q_path)
        require(file_sha256(parent_q_path) == parent_request["qualification_sha256"]
                and parent_base["manifest"]["qualification_sha256"] == parent_request["qualification_sha256"]
                and {key: parent_base["manifest"][key] for key in ("sources", "runtime")}
                    == parent_q["inputs"],
                "E47 parent authority differs")
        parent_bridge = bridge(parent_q["terminal_bridge"], bundle)
        if parent_q.get("schema") in (SCHEMA, CONTINUOUS_SCHEMA):
            expected_stage = "E47-continuation" if continuous(parent_q) else "E47-first-experiment"
            require(parent_request["stage"] == expected_stage
                    and parent_request["lineage"] == parent_q["lineage"], "E47 parent scope differs")
            lineage = parent_q["lineage"]
            older = NativeBoundary.parent_store(Path(lineage["parent_run"]), repo, bundle, archive,
                                                ancestors | {parent_root})
            return seed.open_seed(parent_root, bundle, parent_base, archive, None, repo=repo,
                invocation=parent_request, bridge=parent_bridge, parent=older,
                prefix_path=descriptor(repo, lineage["prefix"]), prefix_sha256=lineage["prefix"]["sha256"],
                seed_path=descriptor(repo, lineage["seed"]), seed_sha256=lineage["seed"]["sha256"],
                review_path=descriptor(repo, lineage["seed_review"]),
                review_sha256=lineage["seed_review"]["sha256"], allow_incomplete_tail=True)
        require(parent_request["qualification_sha256"] == PRIOR_SHA256,
                "E47 parent is neither original E46 nor a checked E47 episode")
        report, rows = baseline(repo, bundle)
        return FullObservations(parent_root, bundle, parent_base, archive, None, repo=repo,
            invocation=parent_request, bridge=parent_bridge, baseline_rows=rows,
            baseline_report=report, allow_incomplete_tail=True)

    @staticmethod
    def store(root: Path, repo: Path, bundle: Record, base: Record, archive: Any,
              manifest: Record | None, request: Record, authority: Record,
              lineage: Record) -> tuple[Any, Record]:
        from . import seed

        parent = NativeBoundary.parent_store(Path(lineage["parent_run"]), repo, bundle, archive)
        opened = seed.open_seed(root, bundle, base, archive, manifest, repo=repo,
            invocation=request, bridge=authority, parent=parent,
            prefix_path=descriptor(repo, lineage["prefix"]), prefix_sha256=lineage["prefix"]["sha256"],
            seed_path=descriptor(repo, lineage["seed"]), seed_sha256=lineage["seed"]["sha256"],
            review_path=descriptor(repo, lineage["seed_review"]),
            review_sha256=lineage["seed_review"]["sha256"], allow_incomplete_tail=manifest is None)
        return opened, seed.initial(read(descriptor(repo, lineage["seed"])), opened)


def compatibility(repo: Path, current: Record, bundle: Record) -> Record:
    """Describe only the exact prospective numerical source changes."""
    prior = safe_file(repo, PRIOR_Q)
    require(file_sha256(prior) == PRIOR_SHA256, "E47 prior qualification changed")
    previous = read(prior)["inputs"]["sources"]
    require(type(current) is dict and set(previous) <= set(current), "E47 removes a historical source")
    changed = {name: {"old": pin, "new": current[name]}
               for name, pin in previous.items() if current[name] != pin}
    new = {name: pin for name, pin in current.items() if name not in previous}
    require(set(changed) <= {"src/space_nav/research_e41/continuation.py"}
            and all(name.startswith("src/space_nav/research_e47/") and name.endswith(".py")
                    for name in new) and all(is_sha256(pin) for pin in current.values()),
            "E47 undeclared executable change")
    return {"old_sources_sha256": digest(bundle["prior_E44_qualification"]["inputs"]["sources"]),
        "historical_case_sources_sha256": digest(bundle["original_base"]["manifest"]["sources"]),
        "previous_E46_sources_sha256": digest(previous), "new_sources_sha256": digest(current),
        "changed_from_E46": changed, "new": new, "review_required": True}


def inventory(repo: Path, boundary: Boundary, bundle: Record) -> Record:
    """Describe source/runtime/collector identities without granting readiness."""
    expected = current_inventory(repo, boundary, bundle)
    proposal_identity = boundary.proposal_identity(repo)
    return expected | {"execution_protocol": recovery.PROTOCOL,
        "prior_qualification_sha256": PRIOR_SHA256,
        "source_compatibility": compatibility(repo, expected["inputs"]["sources"], bundle),
        "lifecycle_runtime": owner.runtime(),
        "proposal_sources": proposal_identity["sources"], "proposal_runtime": proposal_identity["runtime"]}


def reviewed_sources(repo: Path, raw: Record, expected: Record) -> Record:
    """Require independently reviewed exact source pairs and unchanged physics."""
    path = descriptor(repo, raw)
    value = read(path)
    require(encode(value) == path.read_bytes()
            and value.get("schema") == "ariadna-e47-source-api-review-v1"
            and value.get("compatibility") == expected
            and all(value.get(key) is True for key in ("reviewed", "passed",
                "physical_helpers_settings_and_gates_unchanged", "numerical_policy_change_explicit")),
            "E47 source delta is not independently reviewed")
    return expected | {"reviewed": True, "review_sha256": raw["sha256"]}


def receipt(repo: Path, raw: bytes, pin: str, boundary: Boundary,
            bundle: Record) -> tuple[Record, Record, Record]:
    """Verify a distinct Q and replay its actual native qualification evidence."""
    require(is_sha256(pin) and hashlib.sha256(raw).hexdigest() == pin, "E47 qualification digest differs")
    q = json.loads(raw)
    expected = inventory(repo, boundary, bundle)
    require(type(q) is dict and encode(q) == raw and q.get("schema") in (SCHEMA, CONTINUOUS_SCHEMA)
            and all(q.get(key) == value for key, value in expected.items())
            and all(q.get(flag) is True for flag in FLAGS) and q.get("retained_executed") is False,
            "E47 qualification incomplete or inputs changed")
    if continuous(q):
        grant = q["standing_user_authorization"]
        require(grant["sha256"] == CAMPAIGN_GRANT_SHA256,
                "E47 continuous authority lacks the standing user grant")
        descriptor(repo, grant)
    initial_action(q)
    reviewed = reviewed_sources(repo, q["source_review"], expected["source_compatibility"])
    owner.qualification(repo, q["lifecycle_proof"], expected["inputs"]["sources"])
    lineage = q.get("lineage")
    require(type(lineage) is dict and set(lineage) == {"parent_run", "prefix", "seed", "seed_review"}
            and type(lineage["parent_run"]) is str and Path(lineage["parent_run"]).is_absolute(),
            "E47 lineage fields differ")
    for key in ("prefix", "seed", "seed_review"):
        descriptor(repo, lineage[key])
    prefix = read(descriptor(repo, lineage["prefix"]))
    require(prefix.get("prefix_valid") is True and prefix.get("resume_authorized") is False,
            "E47 parent prefix is not independently valid")
    if continuous(q):
        from . import seed

        require(prefix.get("schema") == "ariadna-e47-progress-v1"
                and read(descriptor(repo, lineage["seed"])).get("schema") == seed.E47_INPUT,
                "E47 continuous authority requires the checked E47 parent")
    authority = bridge(q["terminal_bridge"], bundle)
    verdicts = boundary.native_evidence(repo, q, bundle, expected, authority)
    require(set(verdicts) == {"controlled", "dynamic_controlled"}
            and all(value.get("artifact_valid") is True and value.get("qualified") is True
                    and encode(value) == encode(q.get(key + "_audit"))
                    for key, value in verdicts.items()), "E47 native qualification changed or incomplete")
    for key in ("proposal", "proposal_input"):
        descriptor(repo, q[key])
    return q, authority, reviewed


def authorize(repo: Path, path: Path, pin: str, boundary: Boundary,
              bundle: Record) -> tuple[Record, Record, Record, Record]:
    """Require actual clean pushed dev and the exact committed new authority."""
    head = boundary.git(repo, "rev-parse", "HEAD").decode().strip()
    require(boundary.git(repo, "rev-parse", "--show-toplevel").decode().strip() == str(repo)
            and boundary.git(repo, "branch", "--show-current") == b"dev\n"
            and not boundary.git(repo, "status", "--porcelain=v1", "--untracked-files=all")
            and boundary.git(repo, "rev-parse", "origin/dev").decode().strip() == head,
            "E47 requires clean pushed dev")
    relative = path.resolve(strict=True).relative_to(repo)
    raw = path.read_bytes()
    require(boundary.git(repo, "show", f"{head}:{relative}") == raw, "E47 qualification not committed")
    q, authority, reviewed = receipt(repo, raw, pin, boundary, bundle)
    return {"schema": "ariadna-e33-native-manifest-v1", "head": head,
            "qualification_sha256": pin, **q["inputs"]}, q, authority, reviewed


def frozen_proposal(repo: Path, q: Record, initial: Record, store: Any, base: Record) -> Record:
    """Check the exact saved proposal against the seed and current physical domain."""
    record = read(descriptor(repo, q["proposal"]))
    source = read(descriptor(repo, q["proposal_input"]))
    current, before, dom = saved_entry.inputs(source)
    require(record.get("schema") == saved_entry.SCHEMA
            and record.get("input_sha256") == q["proposal_input"]["sha256"]
            and record.get("sources") == q["proposal_sources"]
            and record.get("runtime") == q["proposal_runtime"]
            and record.get("retained_execution_authorized") is False
            and record.get("physical_validation") is False
            and encode(current) == encode(initial["model"])
            and initial["center_hex"] == source["domain"]["center_hex"],
            "E47 frozen proposal identity differs")
    observed = store.checked(initial["t2"], initial["center_hex"], "T2")
    retained = ("residual", "left_state_hex", "right_state_hex")
    require(encode({key: before[key] for key in retained})
            == encode({key: observed[key] for key in retained}),
            "E47 frozen proposal baseline differs")
    physical_domain = continuation._domain(initial["center_hex"], store.bundle, base)
    require(dom == physical_domain, "E47 frozen proposal physical domain differs")
    proposed = optimization.audit_prediction(current, observed, record["proposal"], dom)
    optimization.require_current_proposal(current, observed, proposed, dom)
    require(encode(proposed) == encode(record["proposal"]) and proposed["admitted"] is True,
            "E47 first proposal is not independently admitted")
    # The first experiment's radius is an explicit frozen operand, not the
    # interrupted parent's radius or a silently imposed new research quota.
    if q.get("schema") == CONTINUOUS_SCHEMA:
        require(initial["radius_hex"] == proposed["radius"].hex(),
                "E47 continuous proposal changes the checked parent radius without resolution")
    else:
        initial["radius_hex"] = proposed["radius"].hex()
    return proposed


def terminal_plan(initial: Record, store: Any) -> Record:
    """Bind an already closed checked E47 pair to actual unreset arrival."""
    t2, t3, profile = continuation._checked_pair(store, initial)
    require(continuation._pair_failure(t2, t3, profile) is None
            and continuation.campaign.closed(t2) and continuation.campaign.closed(t3)
            and getattr(store, "seed_review", {}).get("parent_kind") == "E47",
            "E47 terminal plan needs a closed checked E47 parent pair")
    return {"schema": "ariadna-e47-terminal-starting-plan-v1",
            "initial_state_sha256": digest(initial),
            "t2_sha256": digest(t2), "t3_sha256": digest(t3),
            "profile_sha256": digest(profile), "center_hex": list(initial["center_hex"]),
            "cutoff_hex": list(t2["cutoff"]),
            "predictor_used": False, "predictor_sha256": digest(initial["model"]),
            "method": "unchanged-actual-full-forward-arrival",
            "new_full_forward_baseline": False,
            "physical_validation": False}


def prepare_initial_action(repo: Path, q: Record, initial: Record,
                           store: Any, base: Record) -> Record:
    """Cold-check the concrete action before any physical dispatch."""
    action = initial_action(q)
    if action == "frozen-proposal":
        if continuous(q):
            require(not continuation_needs(store, initial),
                    "E47 successor needs an explicit validation or terminal starting plan")
        proposed = frozen_proposal(repo, q, initial, store, base)
        if continuous(q):
            _reject_duplicate_parent_candidate(store, initial, proposed, base)
        return {"kind": action, "proposal": proposed, "validation_plan": None}
    require(continuous(q) and q["proposal_input"] == q["lineage"]["seed"],
            "E47 starting action must bind the exact admitted seed")
    path = descriptor(repo, q["proposal"])
    record = read(path)
    require(encode(record) == path.read_bytes(), "E47 noncanonical starting action")
    if action in ("model-validation", "coverage-expansion"):
        from . import validation

        expansion = action == "coverage-expansion"
        require(initial["model"]["admitted"] is expansion
                and not continuation.campaign.closed(store.row(initial["t2"])),
                "E47 starting validation needs the declared open response state")
        require(record.get("purpose", "model-validation") == action,
                "E47 starting validation purpose differs")
        if expansion:
            require(initial["model"]["kind"] == "coordinate-observed"
                    and record["axes"] == list(range(7)),
                    "E47 coverage expansion needs an admitted scoped model and all-seven stencil")
        rebuilt = validation.audit_starting_plan(record, initial, store.bundle, base, store)
        require(encode(rebuilt) == encode(record) and rebuilt["admitted"] is True,
                "E47 starting validation is refused or changed")
        return {"kind": action, "proposal": None, "validation_plan": rebuilt}
    require(encode(terminal_plan(initial, store)) == encode(record),
            "E47 terminal starting plan differs")
    continuation._initial(initial, store, execution_policy(q))
    return {"kind": action, "proposal": None, "validation_plan": None}


def confirmation(repo: Path, raw: Record, pin: str, proposal_pin: str,
                 *, standing_grant: Record | None = None) -> Record:
    """Bind exact execution operands under the user's delegated authorization."""
    path = descriptor(repo, raw)
    value = read(path)
    require(encode(value) == path.read_bytes()
            and value.get("schema") == "ariadna-e47-retained-confirmation-v1"
            and value.get("qualification_sha256") == pin
            and value.get("proposal_sha256") == proposal_pin
            and type(value.get("launch_plan")) is dict
            and value.get("first_retained_experiment_authorized") is True,
            "E47 first retained experiment lacks separate confirmation")
    if standing_grant is not None:
        require(value.get("full_campaign_authorized") is True
                and value.get("standing_user_authorization") == standing_grant,
                "E47 execution binding lacks standing campaign authorization")
    return value


class FirstExperimentPolicy(policy.Policy):
    """End the separately admitted discriminating experiment after its first pair."""

    first_experiment = True


def _solver(proposal: Record, *, follow: bool = False) -> Callable[..., Record]:
    used = False

    def frozen(model: Record, baseline_row: Record, domain: Any, radius: float,
               *, record_return: Callable[[Record], None] | None = None) -> Record:
        nonlocal used
        if used:
            require(follow, "E47 first experiment cannot propose a second candidate")
            return optimization.solve(model, baseline_row, domain, radius, record_return=record_return)
        used = True
        rebuilt = optimization.audit_prediction(model, baseline_row, proposal, domain)
        require(encode(rebuilt) == encode(proposal) and radius == proposal["radius"],
                "E47 frozen experiment operands changed")
        for returned in proposal["solver_returns"]:
            if record_return is not None:
                record_return(deepcopy(returned))
        return deepcopy(proposal)

    return frozen


def continuation_needs(store: Any, initial: Record) -> list[str]:
    """Expose unfinished scientific execution paths instead of inventing them."""
    needs = []
    if not initial["model"]["admitted"]:
        needs.append("maintained-targeted-model-validation-required")
    if continuation.campaign.closed(store.row(initial["t2"])):
        needs.append("reviewed-parent-forward-state-unreset-reuse-required")
    return needs


def _reject_duplicate_parent_candidate(store: Any, initial: Record, proposed: Record,
                                     base: Record) -> None:
    """A rejected point is evidence, not a fresh candidate after a new Q."""
    domain = continuation._domain(initial["center_hex"], store.bundle, base)
    selected = domain.controls(continuation.n.decode(proposed["offset_hex"], 7))
    _reject_duplicate_parent_controls(store, continuation.n.words(selected))


def _reject_duplicate_parent_controls(store: Any, selected: list[str]) -> None:
    """Compare actual control words under the checked parent's original context."""
    from . import parent_check, seed

    parent = getattr(store, "parent", None)
    if parent is None or store.seed_review.get("parent_kind") != "E47":
        return
    declaration = store.seed_record["provenance"]["parent_check"]
    receipt = parent_check.load(declaration)
    attempts = [event for event in parent_check.events(receipt, parent.root) if event["kind"] == "attempt"]
    if not attempts or attempts[-1].get("candidate") is None:
        return
    last = attempts[-1]
    rejected = parent_check.bound_json(receipt, parent.root,
        seed.physical_path(parent, last["candidate"]) / "case.json")["raw_hex"]
    require(selected != rejected,
            "E47 qualified resolution required before repeating the rejected parent candidate")


def episode_solver(preparation: Record, store: Any) -> Callable[..., Record]:
    """Solve after measured validation while keeping parent retries refused."""
    proposed = preparation["proposal"]
    solver = _solver(proposed, follow=True) if proposed is not None else optimization.solve

    def solve(model: Record, baseline_row: Record, domain: Any, radius: float,
              *, record_return: Callable[[Record], None] | None = None) -> Record:
        value = solver(model, baseline_row, domain, radius, record_return=record_return)
        if value["admitted"]:
            selected = domain.controls(continuation.n.decode(value["offset_hex"], 7))
            _reject_duplicate_parent_controls(store, continuation.n.words(selected))
        return value

    return solve


def invocation(qualification: Path, repo: Path, pin: str, manifest: Record, q: Record,
               authority: Record, reviewed: Record, approved: Record | None,
               ownership: Record | None = None) -> Record:
    """Build the same source/custody invocation for preflight, run and replay."""
    return {"stage": "E47-continuation" if continuous(q) else "E47-first-experiment", "qualified_head": manifest["head"],
        "qualification_sha256": pin, "qualification_path": str(qualification.relative_to(repo)),
        "execution_protocol": recovery.PROTOCOL, "source_compatibility": reviewed,
        "terminal_bridge_sha256": authority["canonical_record_sha256"],
        "lineage": q["lineage"], "proposal_sha256": q["proposal"]["sha256"],
        "confirmation": approved, "ownership": ownership}


def ownership_expected(root: Path, repo: Path, qualification: Path, pin: str,
                       q: Record, approved: Record, plan: Record) -> Record:
    return {"root": str(root), "repo": str(repo), "qualification_path": str(qualification),
        "qualification_sha256": pin, "proposal_sha256": q["proposal"]["sha256"],
        "confirmation_path": plan["argv"][10],
        "confirmation_sha256": hashlib.sha256(encode(approved)).hexdigest()}


def readonly_initial_action(root: Path, repo: Path, boundary: Boundary, bundle: Record,
                            manifest: Record, q: Record, authority: Record,
                            reviewed: Record, request: Record) -> Record:
    """Use the maintained data boundary for claimless concrete-action admission."""
    archive = boundary.archive(repo)
    _, base = boundary.prepare(manifest, archive, bundle)
    verify_context(base, bundle["original_base"]["saved"], manifest["qualification_sha256"])
    ignition_audit.admit(base, bundle, reviewed)
    store, initial = boundary.store(root, repo, bundle, base, archive, None,
                                   request, authority, q["lineage"])
    return prepare_initial_action(repo, q, initial, store, base)


def _run(root: Path, repo: Path, qualification: Path, pin: str, boundary: Boundary,
         bundle: Record, manifest: Record, q: Record, authority: Record,
         reviewed: Record, approved: Record, ownership: Record) -> None:
    admitted = None
    admission_elapsed = admission_cpu = 0.0
    request = invocation(qualification, repo, pin, manifest, q, authority, reviewed, approved, ownership)
    if continuous(q):
        readonly_root = root.parent / (root.name + "-admission-readonly")
        require(not root.exists() and not readonly_root.exists(), "E47 output already exists")
        before, before_cpu = time.monotonic(), time.process_time()
        admitted = readonly_initial_action(readonly_root, repo, boundary, bundle, manifest,
                                           q, authority, reviewed, request)
        admission_elapsed = time.monotonic() - before
        admission_cpu = time.process_time() - before_cpu
    root.mkdir()
    recovery.sync_ancestors(root)
    recovery.claim(repo, pin, "run", root, registry=boundary.recovery_registry(repo))
    started, cpu = time.monotonic(), time.process_time()
    status, primary = "process-error", None
    try:
        write(root / "request.json", request)
        with (root / "qualification.json").open("xb") as stream:
            stream.write(qualification.read_bytes())
            stream.flush()
            os.fsync(stream.fileno())
        recovery.sync_directory(root)
        archive = boundary.archive(repo)
        _, base = boundary.prepare(manifest, archive, bundle)
        verify_context(base, bundle["original_base"]["saved"], pin)
        ignition_audit.admit(base, bundle, reviewed)
        write(root / "base.json", base)
        store, initial = boundary.store(root, repo, bundle, base, archive, manifest,
                                         request, authority, q["lineage"])
        preparation = prepare_initial_action(repo, q, initial, store, base)
        require(admitted is None or encode(preparation) == encode(admitted),
                "E47 concrete initial action changed after claimless admission")
        solver = (episode_solver(preparation, store) if continuous(q)
                  else _solver(preparation["proposal"]))
        continuation.drive(root, store.bundle, base, store, initial,
                           solver=solver,
                           policy=execution_policy(q, preparation["validation_plan"]))
        status = "returned"
    except (KeyboardInterrupt, *legacy.FAILURES) as error:
        primary = error
        status = "interrupted" if isinstance(error, KeyboardInterrupt) else "process-error"
        try:
            write(root / "first-error.json", {"type": type(error).__name__, "message": str(error)})
        except BaseException as secondary:
            error.add_note(f"E47 first-error publication also failed: {secondary!r}")
        raise
    finally:
        try:
            recovery.sync_tree(root)
            pins = files(root)
            process = {"status": status, "elapsed_s": time.monotonic() - started,
                "cpu_s": time.process_time() - cpu, "digests": pins,
                "maximum_resident_set_size": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "retained_bytes": sum((root / name).stat().st_size for name in pins),
                "ownership_sha256": digest(ownership),
                "ephemeris_query_count": None, "ephemeris_query_count_status": "unavailable"}
            if admitted is not None:
                process.update(preclaim_initial_admission_elapsed_s=admission_elapsed,
                               preclaim_initial_admission_cpu_s=admission_cpu)
            write(root / "process.json", process)
        except BaseException as secondary:
            if primary is None:
                raise
            primary.add_note(f"E47 process publication also failed: {secondary!r}")


def audit(root: Path, repo: Path, boundary: Boundary, *, prefix: bool = False) -> Record:
    """Replay seed, frozen proposal and committed events without claiming rights."""
    process = None if prefix else legacy._process_seal(root)
    request = read(safe_file(root, "request.json"))
    base = read(safe_file(root, "base.json"))
    raw = safe_file(root, "qualification.json").read_bytes()
    bundle = boundary.saved(repo)
    q, authority, reviewed = receipt(repo, raw, request["qualification_sha256"], boundary, bundle)
    require(request["stage"] == ("E47-continuation" if continuous(q) else "E47-first-experiment")
            and request["lineage"] == q["lineage"]
            and request["proposal_sha256"] == q["proposal"]["sha256"]
            and request["source_compatibility"] == reviewed
            and request["terminal_bridge_sha256"] == authority["canonical_record_sha256"]
            and request["execution_protocol"] == recovery.PROTOCOL,
            "E47 archived invocation differs")
    approved = request["confirmation"]
    require(approved.get("schema") == "ariadna-e47-retained-confirmation-v1"
            and approved.get("qualification_sha256") == request["qualification_sha256"]
            and approved.get("proposal_sha256") == request["proposal_sha256"]
            and approved.get("first_retained_experiment_authorized") is True,
            "E47 archived confirmation differs")
    if continuous(q):
        require(approved.get("full_campaign_authorized") is True
                and approved.get("standing_user_authorization") == q["standing_user_authorization"],
                "E47 archived standing authorization differs")
    relative, head = request["qualification_path"], request["qualified_head"]
    require(type(relative) is str and not Path(relative).is_absolute() and ".." not in Path(relative).parts
            and type(head) is str and len(head) == 40 and all(c in "0123456789abcdef" for c in head)
            and boundary.git(repo, "show", f"{head}:{relative}") == raw
            and base["manifest"]["head"] == head
            and {key: base["manifest"][key] for key in ("sources", "runtime")} == q["inputs"],
            "E47 archived authority differs")
    context = request["ownership"]
    require(context["plan_sha256"] == approved["launch_plan"]["sha256"]
            and context["plan_path"] == approved["launch_plan"]["path"], "E47 archived launch plan differs")
    proof = read(owner.pin(repo, q["lifecycle_proof"]))
    owner.audit(context, proof, ownership_expected(root, repo, repo / relative,
        request["qualification_sha256"], q, approved, context["plan"]))
    verify_context(base, bundle["original_base"]["saved"], request["qualification_sha256"])
    ignition_audit.admit(base, bundle, reviewed)
    store, initial = boundary.store(root, repo, bundle, base, boundary.archive(repo), None,
                                     request, authority, q["lineage"])
    preparation = prepare_initial_action(repo, q, initial, store, base)
    proposed = preparation["proposal"]
    events = sorted((root / "events").glob("event-*.json"))
    attempts = [read(path) for path in events if read(path).get("kind") == "attempt"]
    require((continuous(q) or len(attempts) <= 1)
            and (proposed is None or not attempts
                 or encode(attempts[0]["proposal"]) == encode(proposed)),
            "E47 first experiment proposal changed")
    result = continuation.audit(root, store.bundle, base, store, expected_initial=initial,
                                 prefix=prefix,
                                 policy=execution_policy(q, preparation["validation_plan"]))
    if continuous(q):
        from . import seed

        for event in attempts:
            if event.get("candidate") is not None:
                selected = read(seed.physical_path(store, event["candidate"]) / "case.json")["raw_hex"]
                _reject_duplicate_parent_controls(store, selected)
    if prefix:
        return result
    require(process is not None, "E47 missing complete process seal")
    require(process["ownership_sha256"] == digest(context), "E47 process ownership changed")
    return result | {"artifact_valid": True, "physical_validation": False,
        "elapsed_s": process["elapsed_s"], "cpu_s": process["cpu_s"],
        "retained_bytes": process["retained_bytes"]}


def main(argv: list[str] | None = None, *, boundary: Boundary | None = None) -> None:
    """One isolated entry; qualification injects only evaluator/data boundaries."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inventory", "qualify", "preflight", "run", "check"))
    parser.add_argument("output", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("qualification", nargs="?", type=Path)
    parser.add_argument("pin", nargs="?")
    parser.add_argument("--confirmation", type=Path)
    parser.add_argument("--confirmation-sha256")
    parser.add_argument("--launch-plan", type=Path)
    parser.add_argument("--launch-plan-sha256")
    args = parser.parse_args(argv)
    repo, root = args.repo.resolve(strict=True), args.output.absolute()
    if not sys.flags.isolated or root.resolve().is_relative_to(repo) or args.output.is_symlink():
        parser.error("requires isolated Python and output outside the checkout")
    adapter = NativeBoundary() if boundary is None else boundary
    if args.mode == "check":
        prefix = not (root / "process.json").is_file() or read(root / "process.json").get("status") != "returned"
        sys.stdout.buffer.write(encode(audit(root, repo, adapter, prefix=prefix)))
        return
    bundle = adapter.saved(repo)
    if args.mode == "inventory":
        write(root, inventory(repo, adapter, bundle))
        return
    if args.qualification is None or not is_sha256(args.pin):
        parser.error("explicit E47 qualification receipt and digest required")
    qualification = args.qualification.resolve(strict=True)
    if args.mode == "qualify":
        receipt(repo, qualification.read_bytes(), args.pin, adapter, bundle)
        write(root, {"qualification_valid": True, "qualification_sha256": args.pin,
                     "retained_execution_authorized": False, "physical_validation": False})
        return
    if args.mode == "run":
        if args.confirmation is None or not is_sha256(args.confirmation_sha256):
            parser.error("separate pinned first retained experiment confirmation required")
        if args.launch_plan is None or not is_sha256(args.launch_plan_sha256):
            parser.error("separate pinned manual launch plan required")
    manifest, q, authority, reviewed = authorize(repo, qualification, args.pin, adapter, bundle)
    approved, ownership = None, None
    if args.mode == "run":
        approved = confirmation(repo, {"path": str(args.confirmation), "sha256": args.confirmation_sha256},
                                args.pin, q["proposal"]["sha256"], standing_grant=(
                                    q["standing_user_authorization"] if continuous(q) else None))
        plan_item = {"path": str(args.launch_plan), "sha256": args.launch_plan_sha256}
        require(approved["launch_plan"] == plan_item, "E47 confirmation binds another launch plan")
        plan_path = owner.pin(repo, plan_item)
        plan_value = read(plan_path)
        require(encode(plan_value) == plan_path.read_bytes(), "E47 noncanonical launch plan")
        proof = read(owner.pin(repo, q["lifecycle_proof"]))
        ownership = owner.admit(plan_value, plan_path, args.launch_plan_sha256, proof,
            adapter.ownership(plan_value, proof), ownership_expected(root, repo, qualification,
                args.pin, q, approved, plan_value))
    registry = adapter.recovery_registry(repo)
    if isinstance(adapter, NativeBoundary):
        recovery.require_persistent(root)
        recovery.require_persistent(registry)
    with recovery.active_run(registry=registry):
        if args.mode == "preflight":
            request = invocation(qualification, repo, args.pin, manifest, q, authority, reviewed, None)
            preparation = readonly_initial_action(root.parent / (root.name + "-readonly"),
                repo, adapter, bundle, manifest, q, authority, reviewed, request)
            proposed = preparation["proposal"]
            result = {"head": manifest["head"], "qualification_sha256": args.pin,
                "proposal_sha256": q["proposal"]["sha256"], "attempted_arcs": 0,
                "lifecycle_qualified": True, "runtime_owner_required_before_run": True,
                "proposal_admitted": None if proposed is None else proposed["admitted"],
                "retained_execution_authorized": False}
            if continuous(q):
                result.update(initial_action=preparation["kind"], initial_action_admitted=True)
            write(root, result)
        else:
            require(approved is not None and ownership is not None, "E47 missing confirmed launch ownership")
            _run(root, repo, qualification, args.pin, adapter, bundle, manifest, q, authority, reviewed, approved, ownership)


if __name__ == "__main__":
    main()

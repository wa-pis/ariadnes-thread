"""E46 qualified foreground continuation and independent scientific-free audit."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
from typing import Any, Protocol

from . import continuation, continuation_model
from .continuation_store import BASELINE_SHA256, FullObservations, baseline
from .storage import files
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e33 import native
from ..research_e36.trial import CaseData, digest
from ..research_e37.inputs import read, require
from ..research_e38.__main__ import FAILURES, write
from ..research_e38.evidence import verify_context
from ..research_native_epoch import ignition_audit, ignition_workflow
from ..research_native_epoch.continuation_inventory import current_inventory
from ..research_native_epoch.ignition_contract import admit_static, trial_plan
from ..research_native_epoch.ignition_qualification import audit_qualification
from ..research_native_epoch.continuation_qualification import audit_dynamic_qualification
from ..research_native_epoch.inputs import safe_file
from ..research_native_epoch.ladder_entry import bridge
from .__main__ import resources

SCHEMA = "ariadna-e46-verified-continuation-qualification-v1"
FLAGS = ("portable_passed", "live_passed", "armed_cold_passed", "static_domain_passed",
         "controlled_ladder_passed", "dynamic_native_passed", "frozen_checkout_passed",
         "continuation_cold_passed")
PRIOR_Q = "docs/adr/experiments/0455-recovery-qualification.json"
PRIOR_SHA256 = "fe1374f866c512739451809d0f57125634d6e23b3ea674c1ecc2d8eca6aa9fb8"
_ALLOWED = frozenset(f"src/space_nav/research_native_epoch/{name}.py" for name in (
    "ignition_contract", "ignition_flight", "ignition_budget", "ignition_audit",
    "ignition_workflow", "ignition_controls_audit")) | frozenset({
    "src/space_nav/research_e41/numerics.py"})


class Boundary(Protocol):
    """Inject data/evaluation, retaining one real entry and authorization route."""

    def saved(self, repo: Path) -> CaseData: ...
    def inputs(self, repo: Path) -> CaseData: ...
    def archive(self, repo: Path) -> Any: ...
    def git(self, repo: Path, *args: str) -> bytes: ...
    def prepare(self, manifest: CaseData, archive: Any, bundle: CaseData) -> tuple[Any, CaseData]: ...
    def baseline(self, repo: Path, bundle: CaseData) -> tuple[CaseData, dict[str, CaseData]]: ...
    def observations(self, root: Path, bundle: CaseData, base: CaseData, archive: Any,
                     manifest: CaseData | None, **kwargs: Any) -> Any: ...


class NativeBoundary:
    """Only preparation and the observation adapter may load real ephemerides."""

    inputs = staticmethod(native.qualification_inputs)
    archive = staticmethod(ignition_workflow.NativeBoundary.archive)
    prepare = staticmethod(ignition_workflow.NativeBoundary.prepare)
    baseline = staticmethod(baseline)
    observations = staticmethod(FullObservations)

    @staticmethod
    def saved(repo: Path) -> CaseData:
        bundle = admit_static(repo)
        center_path = "docs/adr/experiments/0445/campaign/observations/case-00000030/case.json"
        require(center_path in bundle["source_receipts"]
                and file_sha256(safe_file(repo, center_path)) == bundle["source_receipts"][center_path],
                "E46 accepted chart is not authenticated")
        center = read(repo / center_path)["raw_hex"]
        require(len(center) == 7, "E46 accepted chart differs")
        # Construct only exact clocks here; no derivative, optimizer or native sample.
        trial_plan(bundle["trial"])
        return bundle | {"center_hex": center, "anchor": {
            "controls_and_phase_hex": center, "epochs_tdb_s_hex": bundle["trial"]["epochs"]}}

    @staticmethod
    def git(repo: Path, *args: str) -> bytes:
        return subprocess.check_output(["git", "-C", str(repo), *args],
                                       env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))


def compatibility(repo: Path, current: CaseData, bundle: CaseData) -> CaseData:
    """Describe only the declared E46 delta; explicit independent review is required."""
    prior = safe_file(repo, PRIOR_Q)
    require(file_sha256(prior) == PRIOR_SHA256, "E46 prior qualified source authority changed")
    previous = read(prior)["inputs"]["sources"]
    require(type(current) is dict and set(previous) <= set(current), "E46 removes historical source")
    changed = {p: {"old": h, "new": current[p]} for p, h in previous.items() if current[p] != h}
    new = {p: h for p, h in current.items() if p not in previous}
    require(set(changed) <= _ALLOWED and all(
        (p.startswith("src/space_nav/research_e41/continuation")
         or p.startswith("src/space_nav/research_native_epoch/continuation"))
        and p.endswith(".py") for p in new)
        and all(is_sha256(pin) for pin in current.values()), "E46 undeclared executable change")
    return {"old_sources_sha256": digest(bundle["prior_E44_qualification"]["inputs"]["sources"]),
            "previous_E45_sources_sha256": digest(previous), "new_sources_sha256": digest(current),
            "historical_case_sources_sha256": digest(bundle["original_base"]["manifest"]["sources"]),
            "changed_from_E45": changed, "new": new, "review_required": True}


def inventory(repo: Path, boundary: Boundary, bundle: CaseData) -> CaseData:
    """Bind current controls/physics qualifications and immutable baseline/model authority."""
    expected = current_inventory(repo, boundary, bundle)
    report, _ = boundary.baseline(repo, bundle)
    return expected | {"baseline_sha256": BASELINE_SHA256,
        "baseline_process_sha256": report["archive"]["process_sha256"],
        "model_retention_sha256": continuation_model.RETENTION_SHA256,
        "source_compatibility": compatibility(repo, expected["inputs"]["sources"], bundle)}


def reviewed_sources(repo: Path, descriptor: CaseData, expected: CaseData) -> CaseData:
    require(type(descriptor) is dict and set(descriptor) == {"path", "sha256"}
            and is_sha256(descriptor["sha256"]), "E46 source review descriptor differs")
    path = safe_file(repo, descriptor["path"])
    require(file_sha256(path) == descriptor["sha256"], "E46 source review bytes changed")
    value = read(path)
    require(encode(value) == path.read_bytes()
            and value.get("schema") == "ariadna-e46-source-api-review-v1"
            and value.get("compatibility") == expected and value.get("reviewed") is True
            and value.get("passed") is True
            and value.get("physical_helpers_settings_and_gates_unchanged") is True
            and value.get("surrogate_proposal_change_explicit") is True,
            "E46 current source/API compatibility is not independently reviewed")
    return expected | {"reviewed": True, "review_sha256": descriptor["sha256"]}


def receipt(raw: bytes, pin: str, expected: CaseData, bundle: CaseData,
            repo: Path) -> tuple[CaseData, CaseData, CaseData]:
    require(is_sha256(pin) and hashlib.sha256(raw).hexdigest() == pin, "E46 qualification digest differs")
    q = json.loads(raw)
    require(type(q) is dict and encode(q) == raw and q.get("schema") == SCHEMA
            and all(q.get(k) == v for k, v in expected.items())
            and all(q.get(k) is True for k in FLAGS) and q.get("retained_executed") is False,
            "E46 qualification incomplete or inputs changed")
    reviewed = reviewed_sources(repo, q.get("source_review"), expected["source_compatibility"])
    authority = bridge(q.get("terminal_bridge"), bundle)
    for key, audit in (("controlled", audit_qualification), ("dynamic_controlled", audit_dynamic_qualification)):
        verdict = audit(repo, q.get(key + "_evidence"), bundle, expected, authority)
        require(verdict.get("artifact_valid") is True and verdict.get("qualified") is True
                and encode(verdict) == encode(q.get(key + "_audit")),
                "E46 native controlled qualification changed or incomplete")
    return q, authority, reviewed


def authorize(repo: Path, path: Path, pin: str, boundary: Boundary,
              bundle: CaseData) -> tuple[CaseData, CaseData, CaseData]:
    head = boundary.git(repo, "rev-parse", "HEAD").decode().strip()
    require(boundary.git(repo, "rev-parse", "--show-toplevel").decode().strip() == str(repo)
            and boundary.git(repo, "branch", "--show-current") == b"dev\n"
            and not boundary.git(repo, "status", "--porcelain=v1", "--untracked-files=all")
            and boundary.git(repo, "rev-parse", "origin/dev").decode().strip() == head,
            "E46 requires clean pushed dev")
    relative = path.resolve(strict=True).relative_to(repo)
    raw = path.read_bytes()
    require(boundary.git(repo, "show", f"{head}:{relative}") == raw, "E46 qualification not committed")
    q, authority, reviewed = receipt(raw, pin, inventory(repo, boundary, bundle), bundle, repo)
    return {"schema": "ariadna-e33-native-manifest-v1", "head": head,
            "qualification_sha256": pin, **q["inputs"]}, authority, reviewed


def claim(repo: Path, pin: str, kind: str, root: Path) -> None:
    require(kind in ("run", "audit") and is_sha256(pin), "E46 invalid exclusive claim")
    domain = hashlib.sha256(str(repo).encode()).hexdigest()[:16]
    path = Path(tempfile.gettempdir()) / f"ariadna-e46-{domain}-{pin}-{kind}.claim"
    with path.open("xb") as stream:
        stream.write(encode({"kind": kind, "qualification_sha256": pin, "output": str(root)}))


def observation_store(root: Path, repo: Path, boundary: Boundary, bundle: CaseData,
                      base: CaseData, archive: Any, manifest: CaseData | None,
                      request: CaseData, authority: CaseData) -> Any:
    report, rows = boundary.baseline(repo, bundle)
    return boundary.observations(root, bundle, base, archive, manifest, repo=repo,
        invocation=request, bridge=authority, baseline_rows=rows, baseline_report=report)


def audit(root: Path, repo: Path, boundary: Boundary) -> CaseData:
    process, request, base = (read(root / name) for name in ("process.json", "request.json", "base.json"))
    require(process["status"] == "returned" and files(root, except_names=("process.json",)) == process["digests"]
            and type(process["retained_bytes"]) is int
            and process["retained_bytes"] == sum((root / p).stat().st_size for p in process["digests"]),
            "E46 process incomplete or evidence changed")
    require(request["baseline_sha256"] == BASELINE_SHA256, "E46 archived invocation differs")
    bundle = boundary.saved(repo)
    raw = (root / "qualification.json").read_bytes()
    q, authority, reviewed = receipt(raw, request["qualification_sha256"], inventory(repo, boundary, bundle), bundle, repo)
    head, relative = request["qualified_head"], request["qualification_path"]
    require(type(head) is str and len(head) == 40 and all(c in "0123456789abcdef" for c in head)
            and type(relative) is str and not Path(relative).is_absolute() and ".." not in Path(relative).parts,
            "E46 unsafe archived authority")
    require(boundary.git(repo, "show", f"{head}:{relative}") == raw
            and base["manifest"]["head"] == head
            and {k: base["manifest"][k] for k in ("sources", "runtime")} == q["inputs"]
            and request["stage"] == "E46.3" and request["baseline_sha256"] == BASELINE_SHA256
            and request["source_compatibility"] == reviewed
            and request["terminal_bridge_sha256"] == authority["canonical_record_sha256"],
            "E46 archived invocation differs")
    verify_context(base, bundle["original_base"]["saved"], request["qualification_sha256"])
    ignition_audit.admit(base, bundle, reviewed)
    store = observation_store(root, repo, boundary, bundle, base, boundary.archive(repo), None, request, authority)
    recorded = read(root / "initial.json")
    anchor = store.profiles("baseline-T2", "baseline-T3")["profile_anchor"]
    initial = continuation_model.saved_initial(repo, store.row("baseline-T2"), anchor,
                                               spectra=recorded["model"]["spectra"])
    result = continuation.audit(root, bundle, base, store, expected_initial=initial)
    return result | {"artifact_valid": True, "physical_validation": False,
        "elapsed_s": process["elapsed_s"], "cpu_s": process["cpu_s"],
        "retained_bytes": process["retained_bytes"]}


def main(argv: list[str] | None = None, *, boundary: Boundary | None = None) -> None:
    """One cold executable route, including manufactured evaluator-boundary tests."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("saved", "inventory", "preflight", "run", "audit"))
    parser.add_argument("output", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("qualification", nargs="?", type=Path)
    parser.add_argument("pin", nargs="?")
    args = parser.parse_args(argv)
    root, repo = args.output.resolve(), args.repo.resolve(strict=True)
    if not sys.flags.isolated or root.is_relative_to(repo) or args.output.is_symlink():
        parser.error("requires isolated Python and output outside the checkout")
    boundary = NativeBoundary() if boundary is None else boundary
    if args.mode == "audit":
        request = read(root / "request.json")
        claim(repo, request["qualification_sha256"], "audit", root)
        write(root.parent / f"{root.name}-audit.json", audit(root, repo, boundary))
        return
    bundle = boundary.saved(repo)
    expected = inventory(repo, boundary, bundle)
    if args.mode in ("saved", "inventory"):
        write(root, expected if args.mode == "inventory" else {
            "trial": bundle["trial"], "center_hex": bundle["center_hex"],
            "baseline_sha256": BASELINE_SHA256, "plan": trial_plan(bundle["trial"]),
            "execution_authority": False})
        return
    if args.qualification is None or not is_sha256(args.pin):
        parser.error("explicit E46 qualification receipt and digest required")
    qualification = args.qualification.resolve(strict=True)
    manifest, authority, reviewed = authorize(repo, qualification, args.pin, boundary, bundle)
    archive = boundary.archive(repo)
    if args.mode == "preflight":
        _, base = boundary.prepare(manifest, archive, bundle)
        verify_context(base, bundle["original_base"]["saved"], args.pin)
        ignition_audit.admit(base, bundle, reviewed)
        write(root, {"head": manifest["head"], "qualification_sha256": args.pin,
            "baseline_sha256": BASELINE_SHA256, "attempted_arcs": 0, "resources": resources(root)})
        return
    root.mkdir()
    claim(repo, args.pin, "run", root)
    start, cpu = time.monotonic(), time.process_time()
    status = "process-error"
    primary: BaseException | None = None
    try:
        request = {"stage": "E46.3", "qualified_head": manifest["head"], "qualification_sha256": args.pin,
            "qualification_path": str(qualification.relative_to(repo)), "baseline_sha256": BASELINE_SHA256,
            "source_compatibility": reviewed, "terminal_bridge_sha256": authority["canonical_record_sha256"],
            "resources": resources(root)}
        write(root / "request.json", request)
        with (root / "qualification.json").open("xb") as stream:
            stream.write(qualification.read_bytes())
        _, base = boundary.prepare(manifest, archive, bundle)
        verify_context(base, bundle["original_base"]["saved"], args.pin)
        ignition_audit.admit(base, bundle, reviewed)
        write(root / "base.json", base)
        store = observation_store(root, repo, boundary, bundle, base, archive, manifest, request, authority)
        anchor = store.profiles("baseline-T2", "baseline-T3")["profile_anchor"]
        initial = continuation_model.saved_initial(repo, store.row("baseline-T2"), anchor)
        continuation.drive(root, bundle, base, store, initial)
        status = "returned"
    except (KeyboardInterrupt, *FAILURES) as error:
        primary = error
        status = "interrupted" if isinstance(error, KeyboardInterrupt) else "process-error"
        try:
            write(root / "first-error.json", {"type": type(error).__name__, "message": str(error)})
        except BaseException as secondary:
            error.add_note(f"E46 first-error publication also failed: {secondary!r}")
        raise
    finally:
        try:
            pins = files(root)
            write(root / "process.json", {"status": status, "elapsed_s": time.monotonic() - start,
                "cpu_s": time.process_time() - cpu, "digests": pins,
                "maximum_resident_set_size": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "retained_bytes": sum((root / p).stat().st_size for p in pins),
                "ephemeris_query_count": None, "ephemeris_query_count_status": "unavailable"})
        except BaseException as secondary:
            if primary is None:
                raise
            primary.add_note(f"E46 process publication also failed: {secondary!r}")


if __name__ == "__main__":
    main()

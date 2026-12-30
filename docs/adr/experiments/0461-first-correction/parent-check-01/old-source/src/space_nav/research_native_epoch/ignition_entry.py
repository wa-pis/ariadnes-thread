"""Fresh E45 admission and isolated cold entry for the accepted ignition baseline."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

from . import ignition_workflow as workflow
from . import inputs
from .ladder_entry import bridge
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e36.trial import CaseData, digest
from ..research_e37.inputs import read, require
from ..research_e38.evidence import verify_context
from ..research_e38.__main__ import FAILURES, write
from ..research_e41.__main__ import resources
from ..research_e41.storage import files

SCHEMA = "ariadna-e45-ignition-rebaseline-qualification-v1"
FLAGS = ("portable_passed", "live_passed", "armed_cold_passed", "static_domain_passed",
         "origin_reuse_passed", "controlled_ladder_passed", "bounded_evidence_passed",
         "frozen_checkout_passed")
_ALLOWED = frozenset({"src/space_nav/research_propagation.py",
                      "src/space_nav/research_native_epoch/capture.py",
                      "src/space_nav/research_native_epoch/terminal.py",
                      "src/space_nav/research_native_epoch/__main__.py"})
_CI_PROFILE = "ariadna-e45-ci-integration-0e860d8-v1"
_CI_REPLACEMENTS: dict[str, tuple[str, str]] = {
    "src/space_nav/research_central_response_cli.py": (
        "54ea0035e89db478278df5213caef32916cf0026328497548209871efcb57c5b",
        "1ae06c72da727f86dc24ec68aea653901e350b24211751dd9a23d5df7d1d7e53"),
    "src/space_nav/research_central_trial_cli.py": (
        "8ad4dc99bb1bdd2caccc9421fe45add6cdf4d6c9b1a94dbdfd0d03460f12ca5e",
        "105697d8aeba9ba969c8b97219101ef9b7379f67f0b58cfa553b2fe5f31fce3d"),
    "src/space_nav/research_central_trial_native.py": (
        "f5ab39fcef8ea612cb30191309469089a603c133b70cebb22ce40ccd2dc93cb5",
        "17040c4f31a168c8187ed3232d396c9b35cc7ce2866c46a423f682165c7d7b43"),
    "src/space_nav/research_orbit_campaign.py": (
        "6b2c4a7a4269d686704dfc75cd3706353125ba9267706e7c686cd1ef2fd85078",
        "ef00be0ffff2d290d9eba9eb490cca5009d67e62f964d4b9ba6e2696b02b9dc4"),
}


def compatibility(current: CaseData, bundle: CaseData) -> CaseData:
    """Describe a narrow incremental delta; a separate pinned review must accept it."""
    previous = bundle["prior_E44_qualification"]["inputs"]["sources"]
    require(type(current) is dict and type(previous) is dict and set(previous) <= set(current),
            "E45 historical executable source removed")
    changed = {p: {"old": h, "new": current[p]} for p, h in previous.items() if current[p] != h}
    new = {p: h for p, h in current.items() if p not in previous}
    extra = set(changed) - _ALLOWED
    ci_profile = bool(extra)
    require((not ci_profile or extra == set(_CI_REPLACEMENTS) and all(
        changed[p] == {"old": old, "new": replacement}
        for p, (old, replacement) in _CI_REPLACEMENTS.items())) and all(
        p.startswith("src/space_nav/research_native_epoch/ignition_") and p.endswith(".py") for p in new),
        "E45 unrelated executable source change")
    require(all(is_sha256(h) for h in current.values()), "E45 invalid current source pin")
    original = bundle["original_base"]["manifest"]["sources"]
    value = {"old_sources_sha256": digest(previous), "new_sources_sha256": digest(current),
             "historical_case_sources_sha256": digest(original), "changed": changed,
             "new": new, "review_required": True}
    return value | {"ci_profile": _CI_PROFILE} if ci_profile else value


def inventory(repo: Path, boundary: workflow.Boundary, bundle: CaseData) -> CaseData:
    """Bind fresh execution identity independently of immutable historical authorities."""
    current = boundary.inputs(repo)
    return {"inputs": current, "archive_sha256": boundary.archive(repo).sha256,
            "design_sha256": bundle["design_sha256"], "plan_sha256": digest(bundle["plan"]),
            "retained_inputs_sha256": bundle["source_receipts"],
            "installed_source_binary_sha256": bundle["installed_source_binary_sha256"],
            "native_control_inputs_sha256": bundle["native_control_inputs_sha256"],
            "collector_source_sha256": {name: file_sha256(inputs.safe_file(repo, name)) for name in (
                "tests/test_research_ignition_native.py", "tests/test_research_checkpoint_native.py")},
            "source_compatibility": compatibility(current["sources"], bundle)}


def reviewed_sources(repo: Path, descriptor: CaseData, expected: CaseData) -> CaseData:
    """Require a fresh explicit reviewed source/API receipt, never an old engine whitelist."""
    require(type(descriptor) is dict and set(descriptor) == {"path", "sha256"}
            and is_sha256(descriptor["sha256"]), "E45 source review descriptor differs")
    path = inputs.safe_file(repo, descriptor["path"])
    require(file_sha256(path) == descriptor["sha256"], "E45 source review bytes changed")
    review = read(path)
    require(encode(review) == path.read_bytes()
            and review.get("schema") == "ariadna-e45-source-api-review-v1"
            and review.get("compatibility") == expected
            and review.get("reviewed") is True and review.get("passed") is True
            and review.get("scientific_helpers_settings_and_gates_unchanged") is True,
            "E45 fresh source/API compatibility is not independently reviewed")
    return expected | {"reviewed": True, "review_sha256": descriptor["sha256"]}


def receipt(raw: bytes, pin: str, expected: CaseData, bundle: CaseData,
            repo: Path) -> tuple[CaseData, CaseData, CaseData]:
    """Replay compact controlled evidence before accepting the new qualification identity."""
    from .ignition_qualification import audit_qualification

    require(is_sha256(pin) and hashlib.sha256(raw).hexdigest() == pin,
            "E45 qualification digest differs")
    value = json.loads(raw)
    require(type(value) is dict and encode(value) == raw and value.get("schema") == SCHEMA,
            "E45 qualification encoding/schema differs")
    require(all(value.get(k) == v for k, v in expected.items())
            and all(value.get(k) is True for k in FLAGS) and value.get("retained_executed") is False,
            "E45 qualification inputs differ, incomplete or consumed")
    reviewed = reviewed_sources(repo, value.get("source_review"), expected["source_compatibility"])
    authority = bridge(value.get("terminal_bridge"), bundle)
    verdict = audit_qualification(repo, value.get("controlled_evidence"), bundle,
                                  expected, authority)
    require(verdict.get("artifact_valid") is True and verdict.get("qualified") is True
            and encode(verdict) == encode(value.get("controlled_audit")),
            "E45 controlled qualification is incomplete or changed")
    return value, authority, reviewed


def authorize(repo: Path, path: Path, pin: str, boundary: workflow.Boundary,
              bundle: CaseData) -> tuple[CaseData, CaseData, CaseData]:
    """Require the actual clean pushed dev checkout and committed qualified bytes."""
    head = boundary.git(repo, "rev-parse", "HEAD").decode().strip()
    require(boundary.git(repo, "rev-parse", "--show-toplevel").decode().strip() == str(repo)
            and boundary.git(repo, "branch", "--show-current") == b"dev\n"
            and not boundary.git(repo, "status", "--porcelain=v1", "--untracked-files=all")
            and boundary.git(repo, "rev-parse", "origin/dev").decode().strip() == head,
            "E45 requires clean pushed dev")
    relative = path.resolve(strict=True).relative_to(repo)
    raw = path.read_bytes()
    require(boundary.git(repo, "show", f"{head}:{relative}") == raw,
            "E45 qualification is not committed")
    value, authority, reviewed = receipt(raw, pin, inventory(repo, boundary, bundle), bundle, repo)
    return {"schema": "ariadna-e33-native-manifest-v1", "head": head,
            "qualification_sha256": pin, **value["inputs"]}, authority, reviewed


def claim(repo: Path, pin: str, kind: str, root: Path) -> None:
    """Use distinct E45 run/audit claims in the unchanged actual temporary directory."""
    require(kind in ("run", "audit") and is_sha256(pin), "E45 invalid exclusive claim")
    domain = hashlib.sha256(str(repo).encode()).hexdigest()[:16]
    path = Path(tempfile.gettempdir()) / f"ariadna-e45-{domain}-{pin}-{kind}.claim"
    with path.open("xb") as stream:
        stream.write(encode({"kind": kind, "qualification_sha256": pin, "output": str(root)}))


def audit(root: Path, repo: Path, boundary: workflow.Boundary) -> CaseData:
    """Independently verify saved evidence without preparation, evaluator or science."""
    process, request, base = (read(root/name) for name in ("process.json", "request.json", "base.json"))
    require(process["status"] == "returned"
            and files(root, except_names=("process.json",)) == process["digests"],
            "E45 process incomplete or evidence changed")
    bundle = boundary.saved(repo)
    raw = (root/"qualification.json").read_bytes()
    q, authority, reviewed = receipt(raw, request["qualification_sha256"],
                                    inventory(repo, boundary, bundle), bundle, repo)
    head, relative = request["qualified_head"], request["qualification_path"]
    require(type(head) is str and len(head) == 40 and all(c in "0123456789abcdef" for c in head)
            and type(relative) is str and not Path(relative).is_absolute() and ".." not in Path(relative).parts,
            "E45 unsafe recorded qualification authority")
    require(boundary.git(repo, "show", f"{head}:{relative}") == raw
            and base["manifest"]["head"] == head
            and {k: base["manifest"][k] for k in ("runtime", "sources")} == q["inputs"],
            "E45 archived executable authority differs")
    require(request["stage"] == "E45.3" and request["method_id"] == workflow.METHOD
            and request["terminal_bridge_sha256"] == authority["canonical_record_sha256"]
            and request["plan_sha256"] == digest(bundle["plan"])
            and request["source_compatibility"] == reviewed, "E45 invocation scope differs")
    verify_context(base, bundle["original_base"]["saved"], request["qualification_sha256"])
    result = workflow.audit_records(root, bundle, base, request, authority)
    return result | {"elapsed_s": process["elapsed_s"], "cpu_s": process["cpu_s"],
                     "retained_bytes": process["retained_bytes"]}


def main(argv: list[str] | None = None, *, boundary: workflow.Boundary | None = None) -> None:
    """Retain one actual entry/admission/audit route with an injected data boundary."""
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
    boundary = workflow.NativeBoundary() if boundary is None else boundary
    if args.mode == "audit":
        request = read(root/"request.json")
        claim(repo, request["qualification_sha256"], "audit", root)
        write(root.parent/f"{root.name}-audit.json", audit(root, repo, boundary))
        return
    bundle = boundary.saved(repo)
    frozen = inventory(repo, boundary, bundle)
    if args.mode == "saved":
        write(root, bundle["plan"] | {"design_sha256": bundle["design_sha256"],
                                     "compatibility": frozen["source_compatibility"]})
        return
    if args.mode == "inventory":
        write(root, frozen)
        return
    if args.qualification is None or not is_sha256(args.pin):
        parser.error("explicit E45 qualification receipt and digest required")
    qualification = args.qualification.resolve(strict=True)
    manifest, authority, reviewed = authorize(repo, qualification, args.pin, boundary, bundle)
    archive = boundary.archive(repo)
    if args.mode == "preflight":
        _, base = boundary.prepare(manifest, archive, bundle)
        verify_context(base, bundle["original_base"]["saved"], args.pin)
        workflow.admit(base, bundle, reviewed)
        write(root, {"head": manifest["head"], "qualification_sha256": args.pin,
                     "plan_sha256": digest(bundle["plan"]), "attempted_arcs": 0,
                     "force_resources_sha256": base["seed"]["resources"]["force_resources_sha256"],
                     "resources": resources(root)})
        return
    root.mkdir()
    start, cpu = time.monotonic(), time.process_time()
    status = "process-error"
    primary: BaseException | None = None

    def retain_first_error(fault: BaseException) -> None:
        try:
            error = {"type": type(fault).__name__, "message": str(fault)}
            # A returned evaluator failure has no live exception object. Preserve
            # its already sealed first-error ledger ahead of a cleanup exception.
            for profile in ("T2", "T3"):
                path = root/profile/"result.json"
                if path.is_file():
                    retained = read(path).get("first_error")
                    if type(retained) is dict:
                        error = retained | {"secondary_process_error": error}
                        break
            write(root/"first-error.json", error)
        except BaseException as publication:
            fault.add_note(f"E45 first-error publication failed: {type(publication).__name__}: {publication}")

    try:
        claim(repo, args.pin, "run", root)
        request = {"stage": "E45.3", "method_id": workflow.METHOD, "qualified_head": manifest["head"],
                   "qualification_path": qualification.relative_to(repo).as_posix(),
                   "qualification_sha256": args.pin, "plan_sha256": digest(bundle["plan"]),
                   "terminal_bridge_sha256": authority["canonical_record_sha256"],
                   "source_compatibility": reviewed, "resources": resources(root)}
        write(root/"request.json", request)
        with (root/"qualification.json").open("xb") as stream:
            stream.write(qualification.read_bytes())
        setup, base = boundary.prepare(manifest, archive, bundle)
        verify_context(base, bundle["original_base"]["saved"], args.pin)
        write(root/"base.json", base)
        workflow.collect(root, bundle, base, setup, boundary, request, manifest, authority, archive)
        require(inventory(repo, boundary, boundary.saved(repo)) == frozen, "E45 executable/input custody changed")
        status = "returned"
    except KeyboardInterrupt as fault:
        primary, status = fault, "interrupted"
        retain_first_error(fault)
        raise
    except FAILURES as fault:
        primary = fault
        retain_first_error(fault)
        raise
    except BaseException as fault:
        primary = fault
        retain_first_error(fault)
        raise
    finally:
        try:
            pins = files(root)
            write(root/"process.json", {"status": status, "elapsed_s": time.monotonic()-start,
                  "cpu_s": time.process_time()-cpu, "retained_bytes": sum((root/p).stat().st_size for p in pins),
                  "digests": pins, "maximum_resident_set_size": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
        except BaseException as publication:
            if primary is None:
                retain_first_error(publication)
                raise
            primary.add_note(f"E45 process finalization failed: {type(publication).__name__}: {publication}")

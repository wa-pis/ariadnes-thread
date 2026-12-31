"""Qualified adaptive E41 entry and independent cold-process evidence audit."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import resource
import shutil
import subprocess
import sys
import time
from typing import Protocol

from . import anchor, campaign
from .storage import NativeObservations, Observations, files, trial_at
from ..research_e31.tnw_refusal_contract import encode, is_sha256
from ..research_e33 import native
from ..research_e33.admission import ArchiveAdmission, load_archive
from ..research_e36.trial import CaseData, digest, words
from ..research_e37.inputs import read
from ..research_e38.__main__ import FAILURES, write
from ..research_e38.evidence import verify_context
from ..research_e40.anchor import need
from ..research_e40.branch import checked_base

SCHEMA = "ariadna-e41-adaptive-seam-qualification-v1"
FLAGS = ("portable_passed", "live_passed", "armed_cold_passed",
         "adaptive_cold_passed", "native_adapter_passed")
MODES = ("saved", "inventory", "preflight", "run", "audit", "_profile", "_gate", "_prediction", "_confirmation")


class Boundary(Protocol):
    """Inject data and evaluation, leaving admission and replay rules in this entry."""

    def saved(self, repo: Path) -> CaseData: ...
    def archive(self, repo: Path) -> ArchiveAdmission: ...
    def inputs(self, repo: Path) -> CaseData: ...
    def git(self, repo: Path, *args: str) -> bytes: ...
    def prepare(self, repo: Path, manifest: CaseData, archive: ArchiveAdmission) -> CaseData: ...
    def observations(self, root: Path, bundle: CaseData, base: CaseData,
                     archive: ArchiveAdmission, manifest: CaseData | None = None) -> Observations: ...
    def command(self, mode: str, root: Path, repo: Path,
                node: Path | None, attempt: Path | None) -> list[str]: ...


class NativeBoundary:
    """Production data boundary; preparation alone may query real ephemerides."""

    saved = staticmethod(anchor.admit)
    archive = staticmethod(load_archive)
    inputs = staticmethod(native.qualification_inputs)
    prepare = staticmethod(checked_base)
    observations = staticmethod(NativeObservations)

    @staticmethod
    def git(repo: Path, *args: str) -> bytes:
        return subprocess.check_output(["git", "-C", str(repo), *args])

    @staticmethod
    def command(mode: str, root: Path, repo: Path,
                node: Path | None, attempt: Path | None) -> list[str]:
        command = [sys.executable, "-IB", "-m", "space_nav.research_e41", mode, str(root), str(repo)]
        if node is not None:
            command.extend(("--node", str(node.relative_to(root))))
        if attempt is not None:
            command.extend(("--attempt", str(attempt.relative_to(root))))
        return command


def static_plan(bundle: CaseData) -> CaseData:
    """Check real represented epochs/domain/stencil before native or optimizer work."""
    from . import numerics

    base, center = bundle["original_base"], bundle["center_hex"]
    domain = numerics.domain(center, base, bundle["trial"]["epochs"])
    planned = numerics.plan(domain)
    need(planned["admitted"], "retained center has no represented feasible stencil")
    trials = [trial_at(words(probe.controls(center)), bundle["anchor"], base)
              for probe in planned["trials"]]
    need(all(t is not None for t in trials), "physical stencil admission differs")
    records = [t.record() for t in trials if t is not None]
    need(len(records) == 29 and len({encode(r) for r in records}) == 29
         and records[0] == bundle["trial"], "physical stencil collapsed or anchor differs")
    return campaign.plan_record(domain) | {"physical_trials": records}


def inventory(repo: Path, boundary: Boundary, bundle: CaseData) -> CaseData:
    """Bind all current source/runtime inputs and immutable E40 admission receipts."""
    return {"inputs": boundary.inputs(repo), "archive_sha256": boundary.archive(repo).sha256,
            "source_receipts": bundle["source_receipts"],
            "static_plan_sha256": digest(static_plan(bundle))}


def resources(root: Path) -> CaseData:
    """Report available hardware without imposing a campaign resource quota."""
    disk = shutil.disk_usage(root if root.exists() else root.parent)
    return {"disk_free_bytes": disk.free, "disk_total_bytes": disk.total,
            "physical_memory_bytes": os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE"),
            "logical_cpus": os.cpu_count()}


def receipt(raw: bytes, pin: str, expected: CaseData) -> CaseData:
    import hashlib
    import json

    need(is_sha256(pin) and hashlib.sha256(raw).hexdigest() == pin, "qualification digest differs")
    q = json.loads(raw)
    need(encode(q) == raw and q.get("schema") == SCHEMA, "qualification encoding/schema differs")
    need(all(q.get(k) == v for k, v in expected.items()), "qualification inputs differ")
    need(all(q.get(k) is True for k in FLAGS) and q.get("retained_executed") is False,
         "qualification is incomplete or already consumed")
    return q


def authorize(repo: Path, path: Path, pin: str, boundary: Boundary,
              bundle: CaseData) -> CaseData:
    """Apply the same clean, committed, pushed qualification gates to every evaluator."""
    head = boundary.git(repo, "rev-parse", "HEAD").decode().strip()
    need(boundary.git(repo, "rev-parse", "--show-toplevel").decode().strip() == str(repo)
         and boundary.git(repo, "branch", "--show-current") == b"dev\n"
         and not boundary.git(repo, "status", "--porcelain=v1", "--untracked-files=all")
         and boundary.git(repo, "rev-parse", "origin/dev").decode().strip() == head,
         "requires the clean, pushed dev checkout")
    relative = path.resolve(strict=True).relative_to(repo)
    raw = path.read_bytes()
    need(boundary.git(repo, "show", f"{head}:{relative}") == raw,
         "qualification bytes are not committed at the qualified head")
    q = receipt(raw, pin, inventory(repo, boundary, bundle))
    return {"schema": "ariadna-e33-native-manifest-v1", "head": head,
            "qualification_sha256": pin, **q["inputs"]}


def _relative(root: Path, name: str | None, prefix: str) -> Path:
    need(name is not None, f"explicit {prefix} path required")
    if name is None:
        raise AssertionError("unreachable")
    path = root / name
    need(not Path(name).is_absolute() and ".." not in Path(name).parts
         and path.resolve(strict=True).is_relative_to(root)
         and not path.is_symlink() and path.is_dir(), "unsafe gate evidence path")
    return path


def context(root: Path, repo: Path, boundary: Boundary) -> tuple[CaseData, CaseData, ArchiveAdmission]:
    """Audit recorded qualification/context without loading kernels or requiring clean Git."""
    bundle = boundary.saved(repo)
    req, base = read(root / "request.json"), read(root / "base.json")
    need(req["stage"] == "E41.3" and is_sha256(req["qualification_sha256"]), "run identity differs")
    qraw = (root / "qualification.json").read_bytes()
    receipt(qraw, req["qualification_sha256"], inventory(repo, boundary, bundle))
    head, relative = req["qualified_head"], req["qualification_path"]
    need(type(head) is str and len(head) == 40 and all(c in "0123456789abcdef" for c in head),
         "invalid qualified revision")
    need(type(relative) is str and not Path(relative).is_absolute()
         and ".." not in Path(relative).parts, "unsafe qualification path")
    need(boundary.git(repo, "show", f"{head}:{relative}") == qraw, "archived qualification differs")
    need(base["manifest"]["head"] == head
         and {k: base["manifest"][k] for k in ("runtime", "sources")}
         == read(root / "qualification.json")["inputs"], "qualified executable context differs")
    verify_context(base, bundle["original_base"]["saved"], req["qualification_sha256"])
    need(encode(read(root / "anchor.json")) == encode({
        "center_hex": bundle["center_hex"], "trial": bundle["trial"],
        "source_receipts": bundle["source_receipts"]}), "recorded anchor differs")
    return bundle, base, boundary.archive(repo)


def cold_gate(mode: str, root: Path, repo: Path, node: Path, attempt: Path | None,
              boundary: Boundary) -> CaseData:
    """Re-enter the real qualified command in a fresh process for each admission."""
    folder = attempt if attempt is not None else node
    names = {"_profile": "profile-audit.json", "_gate": "gate.json",
             "_confirmation": "confirmation-audit.json", "_prediction": "prediction-audit.json"}
    with (folder / f"{mode}.out").open("xb") as out, (folder / f"{mode}.err").open("xb") as err:
        subprocess.run(boundary.command(mode, root, repo, node, attempt), stdin=subprocess.DEVNULL,
                       stdout=out, stderr=err, check=True)
    return read(folder / names[mode])


def execute(root: Path, repo: Path, manifest: CaseData, qualification: Path,
            boundary: Boundary, bundle: CaseData) -> None:
    archive = boundary.archive(repo)
    base = boundary.prepare(repo, manifest, archive)
    verify_context(base, bundle["original_base"]["saved"], manifest["qualification_sha256"])
    write(root / "base.json", base)
    write(root / "anchor.json", {k: bundle[k] for k in ("center_hex", "trial", "source_receipts")})
    # The independent child reads the exact committed receipt, never an ambient permission flag.
    raw = qualification.read_bytes()
    with (root / "qualification.json").open("xb") as stream:
        stream.write(raw)
    observations = boundary.observations(root, bundle, base, archive, manifest)
    campaign.drive(root, bundle, base, observations,
                   lambda mode, node, attempt: cold_gate(mode, root, repo, node, attempt, boundary))


def audit(root: Path, repo: Path, boundary: Boundary) -> CaseData:
    process = read(root / "process.json")
    need(process["status"] == "returned" and
         files(root, except_names=("process.json",)) == process["digests"],
         "missing, additional or altered campaign evidence")
    bundle, base, archive = context(root, repo, boundary)
    verdict = campaign.audit(root, bundle, base, boundary.observations(root, bundle, base, archive))
    return verdict | {"elapsed_s": process["elapsed_s"], "cpu_s": process["cpu_s"],
                      "retained_bytes": process["retained_bytes"], "physical_validation": False}


def main(argv: list[str] | None = None, *, boundary: Boundary | None = None) -> None:
    """Run the same parsing/admission/control/replay path with native or test data."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("output", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("qualification", nargs="?", type=Path)
    parser.add_argument("pin", nargs="?")
    parser.add_argument("--node")
    parser.add_argument("--attempt")
    args = parser.parse_args(argv)
    root, repo = args.output.resolve(), args.repo.resolve(strict=True)
    if not sys.flags.isolated or root.is_relative_to(repo):
        parser.error("requires isolated Python and output outside the checkout")
    boundary = NativeBoundary() if boundary is None else boundary
    if args.mode == "saved":
        bundle = boundary.saved(repo)
        write(root, {k: bundle[k] for k in ("anchor", "center_hex", "trial", "source_receipts")}
              | {"static_plan": static_plan(bundle)})
        return
    if args.mode == "inventory":
        bundle = boundary.saved(repo)
        write(root, inventory(repo, boundary, bundle))
        return
    if args.mode == "audit":
        write(root / "audit.json", audit(root, repo, boundary))
        return
    if args.mode.startswith("_"):
        bundle, base, archive = context(root, repo, boundary)
        node = _relative(root, args.node, "node")
        observations = boundary.observations(root, bundle, base, archive)
        if args.mode == "_profile":
            write(node / "profile-audit.json", campaign.profile_review(node, observations))
        elif args.mode == "_confirmation":
            info = read(node / "node.json")
            write(node / "confirmation-audit.json", observations.confirmation(info["t2"], info["t3"]))
        else:
            attempt = _relative(root, args.attempt, "attempt")
            need(attempt.parent == node / "attempts", "attempt does not belong to selected node")
            if args.mode == "_prediction":
                verdict = campaign.response_gate(node, attempt, bundle, base, observations,
                                                  retained=read(attempt / "gate.json"))
                need(encode(verdict) == encode(read(attempt / "gate.json")),
                     "independent frozen prediction differs")
                write(attempt / "prediction-audit.json", verdict)
            else:
                write(attempt / "gate.json", campaign.response_gate(node, attempt, bundle, base, observations))
        return
    if args.qualification is None or not is_sha256(args.pin):
        parser.error("explicit qualified receipt and digest required")
    qualification = args.qualification.resolve(strict=True)
    bundle = boundary.saved(repo)
    manifest = authorize(repo, qualification, args.pin, boundary, bundle)
    if args.mode == "preflight":
        base = boundary.prepare(repo, manifest, boundary.archive(repo))
        verify_context(base, bundle["original_base"]["saved"], args.pin)
        write(root, {"head": manifest["head"], "qualification_sha256": args.pin,
                     "attempted_arcs": 0,
                     "force_sha256": base["seed"]["resources"]["force_resources_sha256"],
                     "resources": resources(root)})
        return
    root.mkdir()
    start, cpu = time.monotonic(), time.process_time()
    children_before = resource.getrusage(resource.RUSAGE_CHILDREN)
    status = "process-error"
    try:
        write(root / "request.json", {"stage": "E41.3", "qualification_sha256": args.pin,
              "qualified_head": manifest["head"],
              "qualification_path": str(qualification.relative_to(repo)), "resources": resources(root)})
        execute(root, repo, manifest, qualification, boundary, bundle)
        status = "returned"
    except KeyboardInterrupt:
        status = "interrupted"
        write(root / "first-error.json", {"type": "KeyboardInterrupt", "message": "user interruption"})
        raise
    except FAILURES as error:
        write(root / "first-error.json", {"type": type(error).__name__, "message": str(error)})
        raise
    finally:
        children_after = resource.getrusage(resource.RUSAGE_CHILDREN)
        pins = files(root)
        write(root / "process.json", {"status": status, "elapsed_s": time.monotonic() - start,
              "cpu_s": time.process_time() - cpu + children_after.ru_utime + children_after.ru_stime
                       - children_before.ru_utime - children_before.ru_stime,
              "retained_bytes": sum((root / name).stat().st_size for name in pins),
              "files": len(pins), "digests": pins})


if __name__ == "__main__":
    main()

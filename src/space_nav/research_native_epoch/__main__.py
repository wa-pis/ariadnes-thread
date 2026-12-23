"""E42 isolated diagnostic entry; no scientific dispatch before qualification."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import resource
import sys
import time

from . import workflow
from ..research_e31.tnw_refusal_contract import encode, is_sha256
from ..research_e36.trial import CaseData, digest
from ..research_e37.inputs import read, require
from ..research_e38.__main__ import FAILURES, write
from ..research_e38.evidence import verify_context
from ..research_e41.__main__ import resources
from ..research_e41.storage import files

SCHEMA = "ariadna-e42-native-epoch-qualification-v1"
FLAGS = ("portable_passed", "live_passed", "armed_cold_passed", "time_roundtrip_passed",
         "prefix_cold_passed", "reviewed_observability_passed")


def inventory(repo: Path, boundary: workflow.Boundary, bundle: CaseData) -> CaseData:
    """Inventory current inputs separately from historical source identities."""
    return {"inputs": boundary.inputs(repo), "archive_sha256": boundary.archive(repo).sha256,
            "source_receipts": bundle["source_receipts"], "clock": bundle["clock"],
            "compatibility": bundle["compatibility"], "plan_sha256": digest(workflow.saved_plan(bundle))}


def receipt(raw: bytes, pin: str, expected: CaseData) -> CaseData:
    require(is_sha256(pin) and hashlib.sha256(raw).hexdigest() == pin, "E42 qualification digest differs")
    value = json.loads(raw)
    require(type(value) is dict and encode(value) == raw and value.get("schema") == SCHEMA,
            "E42 qualification encoding/schema differs")
    require(all(value.get(k) == v for k, v in expected.items()), "E42 qualification inputs differ")
    require(all(value.get(k) is True for k in FLAGS) and value.get("retained_executed") is False,
            "E42 qualification incomplete or consumed")
    return value


def authorize(repo: Path, path: Path, pin: str, boundary: workflow.Boundary,
              bundle: CaseData) -> CaseData:
    """Require the real clean pushed dev checkout and committed qualified bytes."""
    head = boundary.git(repo, "rev-parse", "HEAD").decode().strip()
    require(boundary.git(repo, "rev-parse", "--show-toplevel").decode().strip() == str(repo)
            and boundary.git(repo, "branch", "--show-current") == b"dev\n"
            and not boundary.git(repo, "status", "--porcelain=v1", "--untracked-files=all")
            and boundary.git(repo, "rev-parse", "origin/dev").decode().strip() == head,
            "E42 requires the clean pushed dev checkout")
    relative = path.resolve(strict=True).relative_to(repo)
    raw = path.read_bytes()
    require(boundary.git(repo, "show", f"{head}:{relative}") == raw,
            "E42 qualification is not committed")
    q = receipt(raw, pin, inventory(repo, boundary, bundle))
    return {"schema": "ariadna-e33-native-manifest-v1", "head": head,
            "qualification_sha256": pin, **q["inputs"]}


def invocation(request: CaseData, bundle: CaseData, base: CaseData) -> CaseData:
    """Bind every scalar witness to one command, source, resource and native run."""
    return {"stage": "E42.3", "qualified_head": request["qualified_head"],
            "qualification_sha256": request["qualification_sha256"],
            "plan_sha256": digest(workflow.saved_plan(bundle)), "context_sha256": digest(base),
            "sources_sha256": digest(base["manifest"]["sources"]),
            "force_resources_sha256": base["seed"]["resources"]["force_resources_sha256"],
            "clock": bundle["clock"]}


def audit(root: Path, repo: Path, boundary: workflow.Boundary) -> CaseData:
    """Cold saved-only audit with no preparation, native import or evaluator use."""
    process = read(root / "process.json")
    require(process["status"] == "returned"
            and files(root, except_names=("process.json",)) == process["digests"],
            "E42 incomplete process or changed evidence")
    expected_dirs = {p.as_posix() for name in process["digests"]
                     for p in Path(name).parents if p.as_posix() != "."} | {"flight", "epoch-capture"}
    require({p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_dir()} == expected_dirs,
            "extra or missing diagnostic evidence directories")
    require({p.name for p in root.iterdir()} <= {
        "request.json", "base.json", "qualification.json", "flight", "epoch-capture",
        "capture.json", "result.json", "prefix.json", "process.json", "cancel.request"},
        "unaccounted diagnostic top-level artifact")
    bundle = boundary.saved(repo)
    request, base = read(root / "request.json"), read(root / "base.json")
    require(request["stage"] == "E42.3", "E42 stage differs")
    qraw = (root / "qualification.json").read_bytes()
    receipt(qraw, request["qualification_sha256"], inventory(repo, boundary, bundle))
    head, relative = request["qualified_head"], request["qualification_path"]
    require(type(head) is str and len(head) == 40 and all(c in "0123456789abcdef" for c in head)
            and type(relative) is str and not Path(relative).is_absolute()
            and ".." not in Path(relative).parts, "unsafe E42 recorded authority")
    require(boundary.git(repo, "show", f"{head}:{relative}") == qraw, "archived E42 authority changed")
    require(base["manifest"]["head"] == head and
            {k: base["manifest"][k] for k in ("runtime", "sources")} == read(root / "qualification.json")["inputs"],
            "E42 executable context differs")
    verify_context(base, bundle["original_base"]["saved"], request["qualification_sha256"])
    result = workflow.audit_records(root, bundle, base, invocation(request, bundle, base))
    return result | {"elapsed_s": process["elapsed_s"], "cpu_s": process["cpu_s"],
                     "retained_bytes": process["retained_bytes"]}


def main(argv: list[str] | None = None, *, boundary: workflow.Boundary | None = None) -> None:
    """Use identical admission/sequencing with real or injected data and evaluator."""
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
        write(root / "audit.json", audit(root, repo, boundary))
        return
    bundle = boundary.saved(repo)
    if args.mode == "saved":
        write(root, workflow.saved_plan(bundle) | {"source_receipts": bundle["source_receipts"],
                                               "compatibility": bundle["compatibility"], "clock": bundle["clock"]})
        return
    if args.mode == "inventory":
        write(root, inventory(repo, boundary, bundle))
        return
    if args.qualification is None or not is_sha256(args.pin):
        parser.error("explicit E42 qualification receipt and digest required")
    qualification = args.qualification.resolve(strict=True)
    manifest = authorize(repo, qualification, args.pin, boundary, bundle)
    frozen_inventory = inventory(repo, boundary, bundle)
    if args.mode == "preflight":
        _, base = boundary.prepare(manifest, boundary.archive(repo), bundle)
        verify_context(base, bundle["original_base"]["saved"], args.pin)
        write(root, {"head": manifest["head"], "qualification_sha256": args.pin,
                     "attempted_arcs": 0, "force_resources_sha256":
                     base["seed"]["resources"]["force_resources_sha256"], "resources": resources(root)})
        return
    root.mkdir()
    start, cpu = time.monotonic(), time.process_time()
    status = "process-error"
    try:
        req = {"stage": "E42.3", "qualified_head": manifest["head"],
               "qualification_path": qualification.relative_to(repo).as_posix(),
               "qualification_sha256": args.pin, "resources": resources(root)}
        write(root / "request.json", req)
        with (root / "qualification.json").open("xb") as stream:
            stream.write(qualification.read_bytes())
        setup, base = boundary.prepare(manifest, boundary.archive(repo), bundle)
        verify_context(base, bundle["original_base"]["saved"], args.pin)
        write(root / "base.json", base)
        workflow.collect(root, bundle, base, setup, boundary, invocation(req, bundle, base))
        require(inventory(repo, boundary, boundary.saved(repo)) == frozen_inventory,
                "E42 executable/input custody changed during execution")
        status = "returned"
    except KeyboardInterrupt:
        status = "interrupted"
        write(root / "first-error.json", {"type": "KeyboardInterrupt", "message": "user interruption"})
        raise
    except FAILURES as fault:
        write(root / "first-error.json", {"type": type(fault).__name__, "message": str(fault)})
        raise
    finally:
        pins = files(root)
        write(root / "process.json", {"status": status, "elapsed_s": time.monotonic()-start,
              "cpu_s": time.process_time()-cpu, "retained_bytes": sum((root/p).stat().st_size for p in pins),
              "files": len(pins), "digests": pins,
              "maximum_resident_set_size": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})


if __name__ == "__main__":
    main()

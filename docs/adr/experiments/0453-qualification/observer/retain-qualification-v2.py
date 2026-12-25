"""Retain successful ADR0453 Make proof with honest passive-observer resolution.

Run only after Make has completed and the separate verifier has authenticated the
recorded ori0/oricurrent alias failure. Supply --resolution-pin for the append-only
full/completion-resolution.json. Raw result/observer failure remain unchanged.
Pinned Conda Python -IB is required. No receipt is built or science dispatched.
"""
from __future__ import annotations

import argparse
from collections.abc import Sequence
import hashlib
from importlib.abc import MetaPathFinder
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from types import ModuleType
from typing import Any


_SCIENCE = frozenset({"tudatpy", "spiceypy", "numpy", "scipy"})
_DEFAULT_REPO = Path("/Users/agrudin/dev/my/ariadna")
_DEFAULT_FULL = Path("/private/tmp/e45-integration-full-03")
_UPSTREAM = "0e860d850690db991dd342afef86ff899a315836"
_OUTPUT = Path("docs/adr/experiments/0453-qualification")
_PART_SIZE = 64 * 1024 * 1024
_ENV = os.environ | {"GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1"}
_RESOLUTION_VERIFIER_SHA256 = "fab33307587231aa551775406840e851be952b6d551251551e8ed678dfbca926"


def need(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname: str, path: Sequence[str] | None = None,
                  target: ModuleType | None = None) -> None:
        if fullname.split(".")[0] in _SCIENCE:
            raise AssertionError("retention imported science: " + fullname)


def sha(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def read(path: Path) -> dict[str, Any]:
    need(path.is_file() and not path.is_symlink(), "missing/nonregular input: " + str(path))
    value = json.loads(path.read_bytes(), parse_constant=lambda value: (_ for _ in ()).throw(
        ValueError("nonfinite JSON value: " + value)))
    need(type(value) is dict, "JSON object required: " + str(path))
    return value


def encoded(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False, ensure_ascii=True) + "\n").encode("ascii")


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(encoded(value))


def git(repo: Path, *arguments: str) -> bytes:
    return subprocess.check_output(["git", *arguments], cwd=repo, env=_ENV)


def snapshot(repo: Path) -> dict[str, Any]:
    names = sorted(set(name for name in git(
        repo, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split(b"\0") if name))
    index = Path(os.fsdecode(git(repo, "rev-parse", "--git-path", "index")).strip())
    if not index.is_absolute():
        index = repo / index
    return {"head": git(repo, "rev-parse", "HEAD").decode().strip(),
            "merge_head": git(repo, "rev-parse", "MERGE_HEAD").decode().strip(),
            "status": git(repo, "status", "--porcelain=v1", "--untracked-files=all").decode(),
            "files": {os.fsdecode(name): sha(repo / os.fsdecode(name)) for name in names},
            "raw_index_sha256": sha(index),
            "semantic_index_sha256": hashlib.sha256(git(repo, "ls-files", "--stage", "-z")).hexdigest()}


def copy_exact(source: Path, destination: Path) -> None:
    need(source.is_file() and not source.is_symlink(), "nonregular retained source: " + str(source))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as original, destination.open("xb") as copied:
        shutil.copyfileobj(original, copied, length=1024 * 1024)
    need(source.stat().st_size == destination.stat().st_size and sha(source) == sha(destination),
         "copy custody differs: " + str(source))


def suite(summary: str) -> dict[str, Any]:
    need(type(summary) is str and summary.startswith(tuple("0123456789")), "invalid pytest summary")
    counts = {name: 0 for name in ("passed", "skipped", "deselected", "failed", "errors", "xfailed", "xpassed")}
    for number, name in re.findall(r"\b([\d,]+) (passed|skipped|deselected|failed|errors?|xfailed|xpassed)\b", summary):
        counts["errors" if name == "error" else name] = int(number.replace(",", ""))
    duration = re.search(r"\bin ([\d.]+)s\b", summary)
    need(counts["passed"] > 0 and counts["failed"] == counts["errors"] == 0 and duration is not None,
         "incomplete or failed pytest summary: " + summary)
    return counts | {"raw_summary": summary,
                     "pytest_reported_elapsed_s": float(duration.group(1)),
                     "cpu_s": None, "maximum_resident_set_size_bytes": None,
                     "resource_scope": "pytest summary elapsed only; per-lane CPU/RSS were not measured"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=_DEFAULT_REPO)
    parser.add_argument("--full", type=Path, default=_DEFAULT_FULL)
    parser.add_argument("--review", type=Path, action="append", default=[])
    parser.add_argument("--resolution-pin")
    args = parser.parse_args()
    repo, full = args.repo.resolve(strict=True), args.full.resolve(strict=True)
    need(repo == _DEFAULT_REPO.resolve(strict=True), "canonical project checkout required")
    need(not full.is_relative_to(repo) and sys.flags.isolated == 1, "external proof and isolated Python required")
    need(sys.version_info[:3] == (3, 12, 14), "pinned Conda Python 3.12.14 required")
    output = repo / _OUTPUT
    need(not output.exists() and not output.is_symlink(), "fresh ADR0453 output must not exist")
    result = read(full / "result.json")
    resolution: dict[str, Any] | None = None
    if (full / "complete.json").exists():
        expected_complete = {"complete": True, "exact_make_check_passed": True,
                             "portable_and_live_passed": True, "checkout_and_index_identical": True,
                             "retained_mission_dispatch": False}
        need(args.resolution_pin is None and read(full / "complete.json") == expected_complete,
             "normal full qualification completion gate differs")
    else:
        resolution_path = full / "completion-resolution.json"
        need(type(args.resolution_pin) is str and re.fullmatch(r"[0-9a-f]{64}", args.resolution_pin) is not None
             and sha(resolution_path) == args.resolution_pin, "explicit exact completion-resolution pin required")
        resolution = read(resolution_path)
        need(encoded(resolution) == resolution_path.read_bytes()
             and resolution.get("schema") == "ariadna-e45-integration-observer-alias-resolution-v1"
             and all(resolution.get(name) is True for name in (
                 "make_check_completed", "portable_and_live_passed", "checkout_and_index_identical",
                 "observer_postcheck_refusal_preserved"))
             and resolution.get("make_exit_code") == 0 and resolution.get("observer_exit_code") == 1
             and resolution.get("observer_process_success") is False
             and resolution.get("physical_native_fixture_count") == 1
             and all(resolution.get(name) is False for name in (
                 "raw_result_rewritten", "complete_json_created", "qualification_receipt_created",
                 "retained_mission_dispatch", "physical_validation", "target_closure")),
             "unqualified, rewritten or out-of-scope observer resolution")
        verifier = resolution["verifier"]
        need(type(verifier) is dict and verifier["sha256"] == _RESOLUTION_VERIFIER_SHA256
             and sha(Path(verifier["path"])) == verifier["sha256"], "resolution verifier identity differs")
        expected_names = {"result.json", "started.json", "snapshot-before.json", "snapshot-after.json",
                          "observer.py", "make.stdout", "make.stderr", "observer-exit.json",
                          "native-controls-pack.json"}
        raw_inputs = resolution["raw_inputs"]
        need(type(raw_inputs) is dict and expected_names < set(raw_inputs), "resolution raw proof set incomplete")
        for name, record in raw_inputs.items():
            need(type(record) is dict and set(record) == {"path", "sha256", "bytes"}, "invalid raw resolution input")
            path = Path(record["path"])
            need(path.is_file() and not path.is_symlink() and sha(path) == record["sha256"]
                 and path.stat().st_size == record["bytes"], "raw resolution proof changed: " + name)
            if name in expected_names - {"native-controls-pack.json"}:
                need(path == full / name, "resolution is for another full run")
    need(result.get("exit_code") == 0 and result.get("interruption") is None
         and result.get("checkout_and_index_identical") is True
         and result.get("retained_mission_dispatch") is False
         and result.get("physical_validation") is False and result.get("target_closure") is False,
         "full qualification failed, interrupted, mutated or exceeded its scope")
    before, after, started = read(full / "snapshot-before.json"), read(full / "snapshot-after.json"), read(full / "started.json")
    need(before == after and result.get("frozen_files") == len(before["files"]), "full freeze snapshots differ")
    need(before["merge_head"] == started["actual_remote_head"] == _UPSTREAM, "unreviewed merge parent")
    need(started["retained_mission_dispatch"] is False and started["artificial_resource_quota"] is None,
         "observer policy differs")
    need(snapshot(repo) == before, "current files/index/HEAD/status differ from the qualified snapshot")
    summaries = result.get("suite_summaries")
    need(type(summaries) is list and len(summaries) == 2, "both actual pytest summaries required")
    portable, live = suite(summaries[0]), suite(summaries[1])
    need(portable["deselected"] == live["passed"] + live["skipped"]
         and live["deselected"] == portable["passed"] + portable["skipped"], "lane counts are not complementary")
    directories = result.get("native_fixture_directories")
    if resolution is None:
        need(type(directories) is list and len(directories) == 1 and type(directories[0]) is str,
             "one actual fresh E45 native fixture directory required")
        native = Path(directories[0]).resolve(strict=True)
    else:
        need(directories == resolution["raw_native_fixture_directories"] and len(directories) == 2,
             "raw fixture names changed after resolution")
        names = {Path(name).name: Path(name) for name in directories}
        need(set(names) == {"test_frozen_ignition_clock_ori0", "test_frozen_ignition_clock_oricurrent"},
             "resolution changed the exact allowed fixture names")
        real, alias = names["test_frozen_ignition_clock_ori0"], names["test_frozen_ignition_clock_oricurrent"]
        native = Path(resolution["native_fixture_directory"]).resolve(strict=True)
        need(not real.is_symlink() and alias.is_symlink() and real.parent == alias.parent
             and real.resolve(strict=True) == alias.resolve(strict=True) == native
             and os.readlink(alias) == resolution["fixture_alias"]["link_text"]
             and (native.stat().st_dev, native.stat().st_ino) == (
                 resolution["physical_directory_stat"]["device"], resolution["physical_directory_stat"]["inode"]),
             "physical fixture alias custody changed after resolution")
        need(resolution["raw_inputs"]["native-controls-pack.json"]["path"]
             == str(real / "native-controls-pack.json"), "resolution package path changed")
    pytest_root = Path(started["pytest_temporary_root"]).resolve(strict=True)
    need(native.is_relative_to(pytest_root) and not native.is_relative_to(repo)
         and native.parent.name not in started["prior_pytest_directories"], "native fixture is not fresh external proof")
    original = read(native / "native-controls-pack.json")
    need(original.get("schema") == "ariadna-e45-qualified-controls-archive-v1"
         and type(original.get("parts")) is list and len(original["parts"]) == 1,
         "unexpected original native archive descriptor")
    part = original["parts"][0]
    need(type(part) is dict and set(part) == {"path", "bytes", "sha256"}
         and type(part["path"]) is str and Path(part["path"]).name == part["path"], "unsafe archive part")
    archive = native / part["path"]
    need(archive.is_file() and not archive.is_symlink() and archive.stat().st_size == part["bytes"]
         and sha(archive) == part["sha256"], "fresh native archive bytes differ")
    raw_manifest = native / "native-controls/manifest.json"
    need(sha(raw_manifest) == original["manifest_sha256"], "fresh native raw manifest differs")
    manifest, native_audit = read(raw_manifest), read(native / "native-controls-audit.json")
    native_process = read(native / "native-controls/process.json")
    need(all(native_audit.get(field) is True for field in ("artifact_valid", "qualified", "capture_complete"))
         and native_audit.get("errors") == [] and native_audit.get("first_error") is None
         and native_audit.get("manifest_sha256") == original["manifest_sha256"]
         and all(native_audit.get(field) is False for field in (
             "direct_internal_observation", "physical_validation", "target_closure")),
         "fresh manufactured native audit is incomplete or out of scope")
    need(not any(name.split(".")[0] in _SCIENCE for name in sys.modules), "science was already imported")
    sys.meta_path.insert(0, ForbidScience())
    from space_nav.research_native_epoch import ignition_entry, ignition_workflow
    boundary = ignition_workflow.NativeBoundary()
    bundle = boundary.saved(repo)
    inventory = ignition_entry.inventory(repo, boundary, bundle)
    need(inventory["inputs"]["sources"] == manifest["source_sha256"]
         and inventory["collector_source_sha256"] == manifest["collector_source_sha256"]
         and bundle["native_control_installed_sha256"] == manifest["installed_sha256"],
         "fresh runtime/collector/installed source inventory differs from raw controls")
    for name, pin in inventory["inputs"]["sources"].items():
        need(before["files"].get(name) == pin, "runtime source was not frozen: " + name)
    for name, pin in inventory["collector_source_sha256"].items():
        need(before["files"].get(name) == pin, "collector source was not frozen: " + name)
    expected_arcs = len(bundle["plan"]["segments"]) * 2
    need(native_audit["controller_arcs"] == native_process["attempted_native_arcs"]
         == native_process["returned_native_arcs"] == expected_arcs
         and native_process["dependency_capture_errors"] == [] and native_process["first_error"] is None,
         "full native controlled topology was not completed")
    need(not any(name.split(".")[0] in _SCIENCE for name in sys.modules), "retention imported science")
    staging = Path(tempfile.mkdtemp(prefix="ariadna-e45-integration-retention-"))
    for folder in ("full", "focused", "reviews", "observer", "native-controls"):
        (staging / folder).mkdir()
    for path in sorted(full.iterdir()):
        if path.is_file():
            copy_exact(path, staging / "full" / path.name)
    temporary = Path("/private/tmp")
    for path in sorted(temporary.glob("e45-integration-*")):
        if path.is_file() and path.suffix in (".stdout", ".stderr"):
            copy_exact(path, staging / "focused" / path.name)
    reviews = [temporary / name for name in (
        "e45-integration-compatibility-design-review.json",
        "e45-integration-independent-science-source-review.json",
        "e45-integration-test-plan-review.json")] + args.review
    copied_reviews: dict[str, str] = {}
    for path in reviews:
        pin = sha(path)
        need(path.name not in copied_reviews or copied_reviews[path.name] == pin, "review name collision")
        if path.name not in copied_reviews:
            copy_exact(path, staging / "reviews" / path.name)
            copied_reviews[path.name] = pin
    need(sha(full / "observer.py") == started["observer_sha256"], "executed observer source copy changed")
    observer_sources = [(full / "observer.py", "executed-full-observer.py"),
                        (Path(__file__).resolve(), "retain-qualification-v2.py")]
    if resolution is not None:
        observer_sources.append((Path(resolution["verifier"]["path"]), "completion-resolution-verifier.py"))
    for source, name in observer_sources:
        copy_exact(source, staging / "observer" / name)
    prior_attempts: list[str] = []
    for attempt in ("e45-integration-full-01", "e45-integration-full-02"):
        previous = temporary / attempt
        if previous.is_dir() and previous.resolve() != full:
            for path in sorted(previous.iterdir()):
                if path.is_file():
                    copy_exact(path, staging / "prior-attempts" / attempt / path.name)
            prior_attempts.append(attempt)
    put(staging / "observer/frozen-index.json", {
        "head": before["head"], "merge_head": before["merge_head"],
        "raw_index_sha256": before["raw_index_sha256"],
        "semantic_index_sha256": before["semantic_index_sha256"],
        "frozen_files": len(before["files"]), "before_after_and_current_identical": True})
    for name in ("native-controls-audit.json", "native-controls-pack.json"):
        copy_exact(native / name, staging / "native-controls" / ("original-" + name))
    copy_exact(native / "native-controls/process.json", staging / "native-controls/process.json")
    parts: list[dict[str, Any]] = []
    joined, copied = hashlib.sha256(), 0
    with archive.open("rb") as source:
        while block := source.read(_PART_SIZE):
            name = Path("native-controls") / f"controls.tar.gz.part-{len(parts):03d}"
            target = staging / name
            with target.open("xb") as stream:
                stream.write(block)
            pin = hashlib.sha256(block).hexdigest()
            need(sha(target) == pin, "chunk copy differs")
            parts.append({"path": (_OUTPUT / name).as_posix(), "sha256": pin, "bytes": len(block)})
            joined.update(block)
            copied += len(block)
    need(copied == archive.stat().st_size == part["bytes"] and joined.hexdigest() == part["sha256"],
         "joined chunks do not reproduce the original archive")
    put(staging / "controlled-evidence.json", {"schema": original["schema"], "parts": parts,
                                             "manifest_sha256": original["manifest_sha256"]})
    put(staging / "inventory.json", inventory)
    put(staging / "terminal-bridge.json", bundle["prior_E43_qualification"]["terminal_bridge"])
    put(staging / "suite-summary.json", {
        "schema": "ariadna-e45-integrated-full-qualification-suites-v1",
        "measured_base_revision": before["head"], "merged_upstream_revision": before["merge_head"],
        "frozen_worktree_file_count": len(before["files"]), "portable": portable, "live": live,
        "raw_make_result": result,
        "observer_process_success": resolution is None, "completion_resolution": resolution,
        "preserved_prior_attempts": prior_attempts,
        "aggregate_make_resources": {name: result[name] for name in (
            "elapsed_s", "cpu_s", "maximum_resident_set_size_bytes", "rss_definition")},
        "checkout_and_index_frozen_through_both_suites": True,
        "raw_index_sha256": before["raw_index_sha256"],
        "semantic_index_sha256": before["semantic_index_sha256"],
        "archive_bytes": copied, "archive_sha256": joined.hexdigest(), "chunk_bytes_maximum": _PART_SIZE,
        "raw_manifest_indexed_files": len(manifest["files"]),
        "raw_indexed_bytes": sum(value["bytes"] for value in manifest["files"].values()),
        "native_process_resources": native_process, "native_control_audit": native_audit,
        "spice_query_count": None, "controlled_fixture": "manufactured dynamics in actual pinned native engine",
        "retained_mission_dispatch": False, "physical_validation": False, "target_closure": False,
        "old_0452_proof_immutable": True, "final_source_review_and_qualification_receipt_assembled": False,
        "full_suites_rerun_after_documentation": False})
    retained_files = {path.relative_to(staging).as_posix(): {"sha256": sha(path), "bytes": path.stat().st_size}
                      for path in sorted(staging.rglob("*")) if path.is_file()}
    put(staging / "retention.json", {"schema": "ariadna-e45-integrated-qualification-retention-v1",
        "files": retained_files, "native_fixture_original_directory": str(native),
        "native_archive_sha256": joined.hexdigest(), "native_manifest_sha256": original["manifest_sha256"],
        "staging_directory": str(staging), "retained_mission_dispatch": False,
        "qualification_receipt_created": False, "scientific_imports": 0,
        "observer_process_success": resolution is None,
        "completion_resolution_sha256": args.resolution_pin})
    need(snapshot(repo) == before, "qualified checkout/index changed during external retention preparation")
    need(not output.exists() and not output.is_symlink(), "fresh retention destination appeared")
    shutil.copytree(staging, output, copy_function=shutil.copyfile)
    for name, record in retained_files.items():
        need(sha(output / name) == record["sha256"] and (output / name).stat().st_size == record["bytes"],
             "published retained file differs: " + name)
    need(sha(output / "retention.json") == sha(staging / "retention.json"), "retention index copy differs")
    print(json.dumps({"retained_at": str(output), "external_staging": str(staging), "parts": len(parts),
                      "archive_bytes": copied, "archive_sha256": joined.hexdigest(),
                      "source_count": len(inventory["inputs"]["sources"]), "portable": portable, "live": live,
                      "qualification_receipt_created": False, "scientific_imports": 0,
                      "observer_process_success": resolution is None,
                      "completion_resolution_sha256": args.resolution_pin}, sort_keys=True))


if __name__ == "__main__":
    main()

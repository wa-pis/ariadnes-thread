"""Freeze finite source, focused-test and fresh-APFS evidence for root review."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import re
import time

HERE = Path(__file__).resolve().parent
REPO = Path("/Users/agrudin/dev/my/ariadna")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path: Path) -> dict:
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def write(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def functions(path: Path) -> dict[str, ast.FunctionDef]:
    return {node.name: node for node in ast.parse(path.read_bytes()).body
        if isinstance(node, ast.FunctionDef)}


def main() -> None:
    pins = json.loads((HERE / "original-source-pins.json").read_bytes())["sources"]
    assert all(desc(Path(row["path"])) == row for row in pins)
    originals = functions(HERE / "original/tests/immutable_test_template.py")
    changed = functions(HERE / "candidate/tests/immutable_test_template.py")
    original_tests = functions(HERE / "original/tests/test_immutable_test_template.py")
    candidate_tests = functions(HERE / "candidate/tests/test_immutable_test_template.py")
    assert set(changed) == set(originals) | {"_clone_file", "_copy_template_file"}
    for name in ("_inventory", "immutable_template"):
        assert ast.dump(originals[name], include_attributes=False) == ast.dump(changed[name], include_attributes=False)
    old_copy, new_copy = originals["copy_template"], changed["copy_template"]
    assert ast.dump(ast.Module(body=old_copy.body[:-1], type_ignores=[]), include_attributes=False) == ast.dump(ast.Module(body=new_copy.body[:-1], type_ignores=[]), include_attributes=False)
    assert all(ast.dump(node, include_attributes=False) == ast.dump(candidate_tests[name], include_attributes=False)
        for name, node in original_tests.items())
    focused = (HERE / "focused-01.stdout").read_text()
    assert re.search(r"\b26 passed in ", focused) and "skipped" not in focused and "failed" not in focused
    raw_captures = []
    for prefix in ("focused-01", "ruff-01", "actual-copy-probe-process-01"):
        path = HERE / (prefix + ".process.json")
        raw = json.loads(path.read_bytes())
        assert raw["raw_wait_status"] == raw["returncode"] == 0
        assert (HERE / (prefix + ".stderr")).read_bytes() == b""
        assert raw["stdout_sha256"] == sha(HERE / (prefix + ".stdout"))
        raw_captures.append({"process": desc(path), "stdout": desc(HERE / (prefix + ".stdout")),
            "stderr": desc(HERE / (prefix + ".stderr")), "elapsed_s": raw["elapsed_s"],
            "cpu_s": raw["cpu_s_host_recorder"], "maxrss_bytes": raw["maxrss_bytes_host_recorder"]})
    probe_path = HERE / "actual-copy-probe-01/report.json"
    probe = json.loads(probe_path.read_bytes())
    assert probe["actual_clonefile_success_count"] == 2 and probe["ordinary_fallback_count"] == 0
    assert probe["private_future_writes_source_and_both_copies"]
    source_proof_path = HERE / "source-proof.json"
    write(source_proof_path, {"schema": "ariadna-test-archive-cow-source-proof-v1",
        "canonical_originals_unchanged": pins,
        "candidate_helper": desc(HERE / "candidate/tests/immutable_test_template.py"),
        "candidate_tests": desc(HERE / "candidate/tests/test_immutable_test_template.py"),
        "unchanged_functions_ast_exact": ["_inventory", "immutable_template"],
        "copy_template_all_preexisting_guards_ast_exact": True,
        "copy_template_only_call_delta": "shutil.copytree(..., copy_function=_copy_template_file)",
        "all_original_test_functions_ast_exact": sorted(original_tests),
        "new_test_functions": sorted(set(candidate_tests) - set(original_tests)),
        "focused_actual_nodes": 26,
        "new_collection_baseline": None,
        "collection_baseline_note": "Root must obtain genuine four inventories after integration; this focused result is not a new qualified inventory."})
    manual = Path("/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/share/man/man2/clonefile.2")
    closed = json.loads((HERE / "full05-exact29-lstat.json").read_bytes())
    assert closed["present"] == 29
    report_path = HERE / "report.json"
    write(report_path, {"schema": "ariadna-large-artificial-archive-cow-copy-preparation-v1",
        "time_ns": time.time_ns(), "source_preparation_and_focused_checks_passed": True,
        "root_integration_and_fresh_full_qualification_pending": True,
        "patch": desc(HERE / "fixture-copy-cow.patch"), "source_proof": desc(source_proof_path),
        "candidate_helper": desc(HERE / "candidate/tests/immutable_test_template.py"),
        "candidate_tests": desc(HERE / "candidate/tests/test_immutable_test_template.py"),
        "raw_captures": raw_captures, "actual_fresh_APFS_probe": desc(probe_path),
        "primary_API_documentation": {"local_official_manual": desc(manual),
            "contract": "clonefile shares data extents, creates an absent independent inode with private subsequent writes, is atomic, and can fail EXDEV/ENOTSUP on unsupported volume; CLONE_ACL copies source ACLs; ownership/set-id exceptions remain documented."},
        "reused_qualified_ABI_and_flags_source": desc(HERE.parent / "full02-temp-archive-assessment-01/clone-controls-02.py"),
        "selection": {"platform": "darwin", "regular_file_basename": "controls.tar.gz",
            "minimum_bytes": 8388608, "clone_flags": 5,
            "all_other_files_and_Linux": "ordinary shutil.copy2"},
        "fallback_errno": ["EXDEV", "ENOTSUP", "ENOSYS", "EINVAL"],
        "errors_not_hidden": ["ENOSPC", "EACCES", "EIO", "EEXIST", "all other errors"],
        "metadata": "clonefile then shutil.copystat preserves copy2 logical semantics; no hardlinks, deletion, original replacement, metadata normalization or source hashing per consumer.",
        "meaningful_checks": ["Injected clone selection with exact metadata and no ordinary-copy allocation",
            "Four unsupported-clone ordinary-copy fallbacks", "Four operational-error refusals without fallback",
            "Linux/small/other-name/symlink ordinary-copy semantics", "Exact clonefile ABI/errno/missing symbol",
            "Real copy_template independent source/consumer writes and metadata",
            "Actual APFS low-level success twice with custom xattr and all held metadata",
            "All original immutable mutation/link/overlap/session-guard tests unchanged and passed"],
        "closed_Full05_exact29_counterparts": {"lstat": desc(HERE / "full05-exact29-lstat.json"),
            "present": 29, "bytes_each": 552317160, "logical_bytes": closed["logical_bytes"],
            "payload_hashes_unchanged_or_equal_claimed": False,
            "future_reclaim_requires": "Natural terminal cleanup/fresh exact birth absence, full payload/metadata cohort checks, protected Full05 authority/raw pins and separate reviewed transformation authorization."},
        "production184_core_changed": False, "canonical_files_modified": False,
        "old_fixture_files_modified": False, "Full05_qualified_or_retargeted": False,
        "retainer_or_qualification_producer_executed": False,
        "limits": ["Full05 remains failed and provides no new Q; no pipeline retargeting is authorized here.",
            "APFS COW reduces repeated archive data allocation, not every fixture/profile/log allocation; no total Full06 growth bound or pass forecast.",
            "Later writes can allocate private blocks and fail ENOSPC; sufficient real disk headroom remains necessary.",
            "Linux and unsupported volumes retain actual ordinary-copy allocation and existing tests.",
            "Only fresh local artificial copies were changed during focused/probe checks; every old file/result is retained."]})
    selected = [path for path in sorted(HERE.iterdir()) if path.is_file()]
    selected += [HERE / directory / "tests" / name for directory in ("original", "candidate")
        for name in ("immutable_test_template.py", "test_immutable_test_template.py", "conftest.py")]
    selected += [path for path in sorted((HERE / "actual-copy-probe-01").iterdir()) if path.is_file()]
    members = [desc(path) for path in selected]
    payloads = [desc(HERE / "actual-copy-probe-01" / directory / "controls.tar.gz")
        for directory in ("source", "first", "second")]
    members_path = HERE / "members.json"
    write(members_path, {"schema": "ariadna-external-evidence-members-v1", "root": str(HERE),
        "members": members, "file_count": len(members), "bytes": sum(row["bytes"] for row in members),
        "fresh_probe_payloads_retained_externally": payloads,
        "focused_basetemp_preserved_but_not_recursively_curated": str(HERE / "focused-01-basetemp"),
        "self_and_delivery_excluded": True})
    delivery = {"report": desc(report_path), "members": desc(members_path),
        "patch": desc(HERE / "fixture-copy-cow.patch"), "source_proof": desc(source_proof_path),
        "actual_probe": desc(probe_path), "canonical_or_original_fixture_mutation": False,
        "root_integration_pending": True}
    write(HERE / "delivery.json", delivery)
    print(json.dumps(delivery, sort_keys=True))


if __name__ == "__main__":
    main()

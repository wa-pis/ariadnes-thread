"""Append-only verification of the known pytest ori0/oricurrent observer alias.

Do not run before Make and observer exit. Preserve result.json, observer.py and
all failures. Supply full/observer-exit.json from the actually observed process:
{"schema":"ariadna-e45-observer-exit-v1", "pid":<started.runner_pid>,
 "full_directory":<absolute full path>, "observer_sha256":<started pin>,
 "exit_code":1, "stderr":{"path":<absolute full/observer.stderr>,
 "sha256":<raw stderr digest>, "bytes":<raw stderr size>}}.
This verifier never creates complete.json, runs tests or imports project/science.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any

_OBSERVER = "77a6bebea2b892443c0fbba06426cea652eb36c972e76994a99d7a42c923310b"
_UPSTREAM = "0e860d850690db991dd342afef86ff899a315836"
_REPO = Path("/Users/agrudin/dev/my/ariadna")
_ENV = os.environ | {"GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1"}
_COMMAND = ["make", "CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda", "ENV=space-nav", "check"]


def need(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False, ensure_ascii=True) + "\n").encode("ascii")


def read(path: Path) -> dict[str, Any]:
    need(path.is_file() and not path.is_symlink(), "missing/nonregular JSON: " + str(path))
    value = json.loads(path.read_bytes())
    need(type(value) is dict and encoded(value) == path.read_bytes(), "noncanonical JSON: " + str(path))
    return value


def git(*arguments: str) -> bytes:
    return subprocess.check_output(["git", *arguments], cwd=_REPO, env=_ENV)


def snapshot() -> dict[str, Any]:
    names = sorted(set(name for name in git(
        "ls-files", "--cached", "--others", "--exclude-standard", "-z").split(b"\0") if name))
    index = Path(os.fsdecode(git("rev-parse", "--git-path", "index")).strip())
    if not index.is_absolute():
        index = _REPO / index
    return {"head": git("rev-parse", "HEAD").decode().strip(),
            "merge_head": git("rev-parse", "MERGE_HEAD").decode().strip(),
            "status": git("status", "--porcelain=v1", "--untracked-files=all").decode(),
            "files": {os.fsdecode(name): sha(_REPO / os.fsdecode(name)) for name in names},
            "raw_index_sha256": sha(index),
            "semantic_index_sha256": hashlib.sha256(git("ls-files", "--stage", "-z")).hexdigest()}


def descriptor(path: Path) -> dict[str, Any]:
    need(path.is_file() and not path.is_symlink(), "nonregular proof: " + str(path))
    return {"path": str(path), "sha256": sha(path), "bytes": path.stat().st_size}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", type=Path, default=Path("/private/tmp/e45-integration-full-03"))
    args = parser.parse_args()
    full = args.full.resolve(strict=True)
    need(not full.is_relative_to(_REPO) and not (full / "complete.json").exists(),
         "external failed-observer evidence required; never replace normal completion")
    output = full / "completion-resolution.json"
    need(not output.exists() and not output.is_symlink(), "append-only resolution already exists")
    result, started = read(full / "result.json"), read(full / "started.json")
    before, after = read(full / "snapshot-before.json"), read(full / "snapshot-after.json")
    need(result.get("command") == started.get("command") == _COMMAND
         and type(result.get("exit_code")) is int and result["exit_code"] == 0
         and result.get("interruption") is None and result.get("checkout_and_index_identical") is True
         and result.get("retained_mission_dispatch") is False
         and result.get("physical_validation") is False and result.get("target_closure") is False,
         "actual Make was not an uninterrupted scoped success")
    need(before == after and result.get("frozen_files") == len(before["files"])
         and before["merge_head"] == started["actual_remote_head"] == _UPSTREAM
         and snapshot() == before, "actual Make checkout/index freeze differs")
    need(started["observer_sha256"] == sha(full / "observer.py") == _OBSERVER,
         "this is not the exact known passive observer v3")
    summaries = re.findall(r"(?m)^\d+ passed[^\n]*$", (full / "make.stdout").read_text(errors="replace"))
    need(summaries == result.get("suite_summaries") and len(summaries) == 2,
         "raw complete Make output does not contain both recorded pytest summaries")
    counts = []
    for summary in summaries:
        count = {key: 0 for key in ("passed", "skipped", "deselected", "failed", "errors")}
        for number, name in re.findall(r"\b([\d,]+) (passed|skipped|deselected|failed|errors?)\b", summary):
            count["errors" if name == "error" else name] = int(number.replace(",", ""))
        need(count["passed"] > 0 and count["failed"] == count["errors"] == 0,
             "pytest lane did not pass completely")
        counts.append(count)
    need(counts[0]["deselected"] == counts[1]["passed"] + counts[1]["skipped"]
         and counts[1]["deselected"] == counts[0]["passed"] + counts[0]["skipped"],
         "both lane selections are not complementary")
    directories = result.get("native_fixture_directories")
    need(type(directories) is list and len(directories) == 2
         and all(type(name) is str for name in directories) and len(set(directories)) == 2,
         "resolution applies only to exactly two different recorded fixture names")
    paths = {Path(name).name: Path(name) for name in directories}
    need(set(paths) == {"test_frozen_ignition_clock_ori0", "test_frozen_ignition_clock_oricurrent"},
         "unknown or additional native fixture name")
    real, alias = paths["test_frozen_ignition_clock_ori0"], paths["test_frozen_ignition_clock_oricurrent"]
    pytest_root = Path(started["pytest_temporary_root"]).resolve(strict=True)
    need(real.is_dir() and not real.is_symlink() and alias.is_symlink() and real.parent == alias.parent
         and real.resolve(strict=True) == alias.resolve(strict=True)
         and real.resolve(strict=True).is_relative_to(pytest_root)
         and real.parent.name.startswith("pytest-")
         and real.parent.name not in started["prior_pytest_directories"],
         "the current name is not a direct alias of the one fresh real fixture")
    real_stat, alias_stat = real.stat(), alias.stat()
    need((real_stat.st_dev, real_stat.st_ino) == (alias_stat.st_dev, alias_stat.st_ino),
         "fixture names do not identify the same physical directory")
    pack = real / "native-controls-pack.json"
    need(sha(pack) == sha(alias / "native-controls-pack.json"), "alias package bytes differ")
    exit_path = full / "observer-exit.json"
    observer_exit = read(exit_path)
    need(observer_exit.get("schema") == "ariadna-e45-observer-exit-v1"
         and observer_exit.get("full_directory") == str(full)
         and observer_exit.get("pid") == started["runner_pid"]
         and observer_exit.get("observer_sha256") == _OBSERVER
         and type(observer_exit.get("exit_code")) is int and observer_exit["exit_code"] == 1,
         "actual observer exit1 must be separately recorded, never inferred as a process success")
    error = observer_exit.get("stderr")
    need(type(error) is dict and set(error) == {"path", "sha256", "bytes"}, "invalid raw observer stderr descriptor")
    stderr = Path(error["path"])
    need(stderr.parent == full and descriptor(stderr) == error, "observer failure evidence differs")
    traceback = stderr.read_text(errors="replace")
    need("AssertionError" in traceback
         and "assert len(summaries)==2 and len(native)==1,result" in traceback,
         "observer did not fail at the exact known duplicate-alias predicate")
    inputs = {name: descriptor(full / name) for name in (
        "result.json", "started.json", "snapshot-before.json", "snapshot-after.json",
        "observer.py", "make.stdout", "make.stderr", "observer-exit.json")}
    inputs[stderr.name] = error
    inputs["native-controls-pack.json"] = descriptor(pack)
    value = {"schema": "ariadna-e45-integration-observer-alias-resolution-v1",
        "verifier": descriptor(Path(__file__).resolve()), "raw_inputs": inputs,
        "make_check_completed": True, "make_exit_code": 0, "portable_and_live_passed": True,
        "checkout_and_index_identical": True, "frozen_files": len(before["files"]),
        "observer_process_success": False, "observer_exit_code": 1,
        "observer_postcheck_refusal_preserved": True,
        "failed_predicate": "len(summaries)==2 and len(native)==1",
        "actual_summary_count": 2, "actual_raw_fixture_name_count": 2,
        "raw_native_fixture_directories": directories,
        "native_fixture_directory": str(real.resolve(strict=True)),
        "physical_native_fixture_count": 1,
        "fixture_alias": {"path": str(alias), "link_text": os.readlink(alias),
                          "resolved": str(alias.resolve(strict=True))},
        "physical_directory_stat": {"device": real_stat.st_dev, "inode": real_stat.st_ino},
        "suite_counts": {"portable": counts[0], "live": counts[1]},
        "resolution_scope": "passive observer bookkeeping only; no Make/scientific gate changed",
        "raw_result_rewritten": False, "complete_json_created": False,
        "qualification_receipt_created": False, "retained_mission_dispatch": False,
        "physical_validation": False, "target_closure": False, "scientific_imports": 0}
    need(snapshot() == before, "checkout/index changed during resolution")
    with output.open("xb") as stream:
        stream.write(encoded(value))
    print(json.dumps({"path": str(output), "sha256": sha(output), "make_exit_code": 0,
                      "observer_exit_code": 1, "physical_native_fixture_count": 1}, sort_keys=True))


if __name__ == "__main__":
    main()

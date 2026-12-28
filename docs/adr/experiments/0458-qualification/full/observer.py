"""Observe one full Make check; preserve dirty-tree freeze and passive resources.

Usage: python -IB e45-recovery-full-observer.py OUTPUT_DIR EXPECTED_REMOTE_SHA
This file is prepared for a later explicit launch; importing it does not launch Make.
"""

from __future__ import annotations

import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from typing import Any


ROOT = Path("/Users/agrudin/dev/my/ariadna")
PYTEST_PARENT = Path("/Users/agrudin/ariadna/e46-recovery-20261228/qualification-pytest-01")
COMMAND = ["make", "CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda", "ENV=space-nav", "check"]
ENV = os.environ | {"GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1",
                    "PYTEST_ADDOPTS": "-p no:cacheprovider",
                    "PYTEST_DEBUG_TEMPROOT": str(PYTEST_PARENT)}
ENV.pop("CONDA", None)


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def put(path: Path, value: Any) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT, env=ENV)


def merge_head() -> str | None:
    result = subprocess.run(["git", "rev-parse", "--verify", "--quiet", "MERGE_HEAD"],
                            cwd=ROOT, env=ENV, capture_output=True, check=False)
    if result.returncode == 1:
        return None
    if result.returncode != 0:
        raise RuntimeError(f"cannot inspect MERGE_HEAD: {result.stderr.decode(errors='replace')}")
    return result.stdout.decode().strip()


def snapshot(out: Path, label: str) -> dict[str, Any]:
    names = sorted({name for name in git("ls-files", "--cached", "--others", "--exclude-standard", "-z").split(b"\0") if name})
    files: dict[str, str] = {}
    links: dict[str, str] = {}
    for raw in names:
        name = os.fsdecode(raw)
        path = ROOT / name
        if path.is_symlink():
            links[name] = os.readlink(path)
            files[name] = hashlib.sha256(os.fsencode(links[name])).hexdigest()
        elif path.is_file():
            files[name] = sha(path)
        else:
            raise RuntimeError(f"nonregular or missing snapshot entry: {name}")
    index = Path(os.fsdecode(git("rev-parse", "--git-path", "index")).strip())
    if not index.is_absolute():
        index = ROOT / index
    status = git("status", "--porcelain=v1", "--untracked-files=all").decode()
    result = {"head": git("rev-parse", "HEAD").decode().strip(), "merge_head": merge_head(),
              "branch": git("branch", "--show-current").decode().strip(), "status": status,
              "checkout_clean": status == "", "files": files, "symlink_targets": links,
              "snapshot_scope": "all tracked and all nonignored untracked entries",
              "raw_index_sha256": sha(index),
              "semantic_index_sha256": hashlib.sha256(git("ls-files", "--stage", "-z")).hexdigest()}
    put(out / f"snapshot-{label}.json", result)
    return result


def pytest_directories(root: Path) -> dict[str, Path]:
    return {path.name: path.resolve(strict=True) for path in root.glob("pytest-*")
            if not path.is_symlink() and path.is_dir()}


def native_fixtures(root: Path, prior: dict[str, Path]) -> tuple[list[str], list[str]]:
    found: set[Path] = set()
    excluded: list[str] = []
    for name, run in pytest_directories(root).items():
        if name in prior:
            continue
        for fixture in run.glob("test_frozen_ignition_clock_ori*"):
            if fixture.is_symlink():
                excluded.append(str(fixture))
                continue
            if not fixture.is_dir():
                continue
            resolved = fixture.resolve(strict=True)
            if resolved.parent != run or resolved.is_relative_to(ROOT):
                raise RuntimeError(f"unexpected native fixture directory: {fixture}")
            package = fixture / "native-controls-pack.json"
            if package.is_symlink():
                excluded.append(str(package))
            elif package.is_file():
                found.add(resolved)
    return sorted(map(str, found)), sorted(excluded)


def complete_summaries(stdout: str) -> tuple[list[str], bool]:
    matches = list(re.finditer(r"(?m)^\d+ passed[^\n]*$", stdout))
    summaries = [match.group(0) for match in matches]
    prefix = "/opt/homebrew/Caskroom/miniforge/base/bin/conda run --no-capture-output -n space-nav python -m pytest -q -ra "
    portable = list(re.finditer(r"(?m)^" + re.escape(prefix + "--offline") + r"$", stdout))
    live = list(re.finditer(r"(?m)^" + re.escape(prefix + "-m live") + r"$", stdout))
    ordered = (len(matches) == 2 and len(portable) == len(live) == 1
               and portable[0].start() < matches[0].start() < live[0].start() < matches[1].start())
    success = all(re.search(r"\bin \d+(?:\.\d+)?s(?:\s|$)", line) is not None
                  and re.search(r"\b(?:failed|errors?|interrupted)\b", line) is None for line in summaries)
    return summaries, ordered and success


def main() -> None:
    if len(sys.argv) != 3 or re.fullmatch(r"[0-9a-f]{40}", sys.argv[2]) is None:
        raise SystemExit("usage: observer.py OUTPUT_DIR EXPECTED_REMOTE_SHA")
    out = Path(sys.argv[1]).resolve()
    expected_remote = sys.argv[2]
    if out.is_relative_to(ROOT) or out.exists():
        raise SystemExit("output must be a new directory outside the checkout")
    out.mkdir()
    with (out / "observer.py").open("xb") as stream:
        stream.write(Path(__file__).read_bytes())
    if git("rev-parse", "--show-toplevel").decode().strip() != str(ROOT):
        raise RuntimeError("canonical checkout identity differs")
    if git("branch", "--show-current") != b"dev\n" or git("ls-files", "-u"):
        raise RuntimeError("requires dev without unmerged index entries")
    remote_lines = git("ls-remote", "--heads", "origin", "refs/heads/dev").decode().splitlines()
    if remote_lines != [f"{expected_remote}\trefs/heads/dev"]:
        raise RuntimeError(f"actual remote differs: {remote_lines}")
    before = snapshot(out, "before")
    if PYTEST_PARENT.is_symlink() or PYTEST_PARENT.resolve() != PYTEST_PARENT or PYTEST_PARENT.is_relative_to(ROOT):
        raise RuntimeError("qualification pytest parent must be an unlinked dedicated permanent directory")
    PYTEST_PARENT.mkdir(exist_ok=True)
    pytest_root = PYTEST_PARENT / f"pytest-of-{getpass.getuser()}"
    prior = pytest_directories(pytest_root)
    started = time.monotonic()
    interruption: dict[str, Any] | None = None
    with (out / "make.stdout").open("xb") as stdout, (out / "make.stderr").open("xb") as stderr:
        child = subprocess.Popen(COMMAND, cwd=ROOT, env=ENV, stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            put(out / "started.json", {"observer_sha256": sha(Path(__file__)), "runner_pid": os.getpid(),
                "make_pid": child.pid, "command": COMMAND, "expected_remote_head": expected_remote,
                "actual_remote_head": expected_remote, "qualified_local_head": before["head"],
                "checkout_clean": before["checkout_clean"], "prior_pytest_directories": sorted(prior),
                "prior_resolved_pytest_directories": sorted(map(str, prior.values())),
                "pytest_temporary_root": str(pytest_root), "retained_mission_dispatch": False,
                "artificial_resource_quota": None, "environment_adjustments": {
                    "GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1",
                    "PYTEST_ADDOPTS": "-p no:cacheprovider", "CONDA_env_removed": True,
                    "PYTEST_DEBUG_TEMPROOT": str(PYTEST_PARENT),
                    "tempfile_claim_domain_unchanged": True}})
            _, status, usage = os.wait4(child.pid, 0)
        except BaseException as error:
            interruption = {"type": type(error).__name__, "message": str(error)}
            try:
                os.killpg(child.pid, signal.SIGINT)
            except ProcessLookupError:
                pass
            _, status, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
    elapsed = time.monotonic() - started
    after = snapshot(out, "after")
    summaries, complete_lanes = complete_summaries((out / "make.stdout").read_text(errors="replace"))
    native, excluded = native_fixtures(pytest_root, prior)
    result = {"command": COMMAND, "exit_code": child.returncode, "interruption": interruption,
        "actual_remote_head": expected_remote, "checkout_and_index_identical": before == after,
        "checkout_clean": before["checkout_clean"], "frozen_files": len(before["files"]),
        "elapsed_s": elapsed, "cpu_s": usage.ru_utime + usage.ru_stime,
        "maximum_resident_set_size_bytes": usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024),
        "rss_definition": "wait4 rusage of directly awaited Make; Darwin RSS bytes, Linux KiB converted; per-lane resources unmeasured",
        "suite_summaries": summaries, "complete_ordered_portable_and_live_summaries": complete_lanes,
        "native_fixture_directories": native, "excluded_native_fixture_symlinks": excluded,
        "retained_mission_dispatch": False, "physical_validation": False, "target_closure": False}
    put(out / "result.json", result)
    if child.returncode != 0 or interruption is not None or before != after or not complete_lanes or len(native) != 1:
        raise RuntimeError(f"full Make observation did not establish completion: {json.dumps(result, sort_keys=True)}")
    put(out / "complete.json", {"complete": True, "exact_make_check_passed": True,
        "portable_and_live_passed": True, "checkout_and_index_identical": True,
        "physical_native_fixture_count": 1, "retained_mission_dispatch": False})
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()

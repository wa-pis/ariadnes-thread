"""Prospective three whole-file portable jobs plus mandatory union replay.

Uses unchanged ci_runner/ci_report, offline flags, outcomes and complete four
inventories. Observed file weights schedule work; they never exclude a node.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
import os
import signal
from pathlib import Path
import sys

import ci_runner as runner
from ci_shard_evidence import (SOURCE_ENVIRONMENT, environment_guard, validate_environment, validate_junit)

COUNT = 3


def need(value: object, message: str) -> None:
    if not value:
        raise ValueError(message)


def read(path: Path) -> dict:
    need(path.is_file() and not path.is_symlink(), "regular artifact required: " + str(path))
    return json.loads(path.read_bytes())


def digest(value: object) -> str:
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def sha(path: Path) -> str:
    need(path.is_file() and not path.is_symlink(), "regular input required")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventories(output: Path) -> dict[str, list[str]]:
    need(runner.validate_collections(output, "after")["success"], "four full inventories required")
    return {name: (output / (name + ".after")).read_text().splitlines()
            for name in ("all", "portable", "live", "archive")}


def plan_for(output: Path, weights_path: Path) -> dict:
    nodes = inventories(output)["portable"]
    config = read(weights_path)
    need(config["schema"] == "ariadna-ci-portable-file-weights-v1", "weight schema differs")
    need(len(nodes) == config["baseline_portable_count"]
         and digest(sorted(nodes)) == config["baseline_portable_sorted_sha256"],
         "portable inventory differs from reviewed full-node baseline")
    files = list(dict.fromkeys(node.split("::", 1)[0] for node in nodes))
    need(all(name.startswith("tests/") and name.endswith(".py") and ".." not in Path(name).parts
             for name in files), "whole test-file paths required")
    saved = config["weights_s"]
    need(type(saved) is dict and all(type(value) in (float, int) and math.isfinite(value)
                                   and value > 0 for value in saved.values()), "invalid weight")
    weights = {name: saved.get(name, 1.0) for name in files}
    totals, assignments = [0.0] * COUNT, {}
    for name in sorted(files, key=lambda value: (-weights[value], value)):
        index = min(range(COUNT), key=lambda value: (totals[value], value))
        assignments[name] = index
        totals[index] += weights[name]
    need(set(assignments.values()) == set(range(COUNT)), "three nonempty partitions required")
    return {"schema": "ariadna-ci-portable-whole-file-plan-v1", "shards": COUNT,
            "portable_count": len(nodes), "portable_sorted_sha256": digest(sorted(nodes)),
            "weights_sha256": sha(weights_path), "files": files, "assignments": assignments,
            "scheduling_weight_totals_only_not_forecasts_s": totals}


def selected(plan: dict, full: dict, shard: int) -> list[str]:
    return [node for node in full["portable"]
            if plan["assignments"][node.split("::", 1)[0]] == shard]


def validate_shard(output: Path, shard: int, weights: Path) -> dict:
    full, plan = inventories(output), plan_for(output, weights)
    need(read(output / "shard-plan.json") == plan, "saved partition plan changed")
    expected = selected(plan, full, shard)
    summary, raw = read(output / "pytest/summary.json"), read(output / "pytest.result.json")
    before, after = read(output / "snapshot.before.json"), read(output / "snapshot.after.json")
    context = read(output / "shard-context.json")
    environment = validate_environment(output, context)
    junit = validate_junit(output / "junit.xml", expected, summary["reports"])
    files = [name for name in plan["files"] if plan["assignments"][name] == shard]
    command = [context["executable"], "-m", "pytest", "-p", "ci_report", "-vv", "-rA",
               "--tb=short", "--show-capture=no", *runner.LANES["portable"],
               "--junitxml=" + context["junit_path"], *files]
    checks = {
        "four_full_inventories": runner.validate_collections(output, "after")["success"],
        "original_command": raw["command"] == command,
        "pytest_success": raw["returncode"] == summary["exitstatus"] == 0,
        "complete": summary["complete"] is True and not summary["incomplete"] and not summary["collection_errors"],
        "exact_ordered_shard": bool(expected) and summary["selected"] == expected,
        "all_reports_bound": set(summary["reports"]) == set(expected),
        "junit_complete": junit["cases"] == len(expected),
        "junit_unique_exact_identities_and_outcomes": True,
        "at_least_one_pass": any(phases.get("call") == "passed" for phases in summary["reports"].values()),
        "checkout_unchanged": before == after and before["status"] == "",
        "exact_head": before["head"] == context["head"] == os.environ["GITHUB_SHA"],
        "same_run": context["run_id"] == os.environ["GITHUB_RUN_ID"]
                    and context["run_attempt"] == os.environ["GITHUB_RUN_ATTEMPT"],
        "actual_shard": context["shard"] == shard,
        "same_tools": context["tool_sha256"] == sha(Path(__file__))
                      and context["runner_sha256"] == sha(Path(runner.__file__))
                      and context["environment_tool_sha256"] == sha(Path(environment_guard.__file__))
                      and context["evidence_tool_sha256"] == sha(Path(validate_environment.__code__.co_filename))
                      and context["lock_sha256"] == environment_guard.LOCK_SHA256
                      and context["source_environment_sha256"] == environment_guard.SOURCE_SHA256,
        "tools_match_measured_source": all(before["files"].get(name) == value for name, value in {
            "scripts/ci_shards.py": sha(Path(__file__)),
            "scripts/ci_shard_evidence.py": sha(Path(validate_environment.__code__.co_filename)),
            "scripts/ci_runner.py": sha(Path(runner.__file__)),
            "scripts/ci_environment.py": sha(Path(environment_guard.__file__)),
            "scripts/ci-linux-64.explicit": environment_guard.LOCK_SHA256,
            "environment.yml": environment_guard.SOURCE_SHA256}.items()),
        "raw_recorded_environment_replayed": environment["actual_sha256"] == environment_guard.LOCK_SHA256,
    }
    need(all(checks.values()), "failed or incomplete shard: " + repr(checks))
    return {"schema": "ariadna-ci-portable-shard-verification-v1", "shard": shard,
            "success": True, "head": before["head"], "checks": checks,
            "selected": expected, "plan_sha256": digest(plan), "context": context,
            "full_inventory_sha256": digest(full), "recorded_conda_sha256": environment["actual_sha256"],
            "elapsed_s": raw["elapsed_s"], "junit_cases": junit["cases"],
            "junit_identity_sha256": junit["identity_sha256"], "replayed_environment": environment}


def run_shard(output: Path, shard: int, weights: Path) -> int:
    plan = plan_for(output, weights)
    runner.write_json(output / "shard-plan.json", plan)
    runner.write_json(output / "shard-context.json", {
        "shard": shard, "head": os.environ["GITHUB_SHA"],
        "run_id": os.environ["GITHUB_RUN_ID"], "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "executable": sys.executable, "junit_path": str(output / "junit.xml"),
        "tool_sha256": sha(Path(__file__)), "runner_sha256": sha(Path(runner.__file__)),
        "environment_tool_sha256": sha(Path(environment_guard.__file__)),
        "evidence_tool_sha256": sha(Path(validate_environment.__code__.co_filename)),
        "lock_sha256": sha(environment_guard.DEFAULT_LOCK),
        "source_environment_sha256": sha(SOURCE_ENVIRONMENT),
        "conda_explicit_path": str(output / "conda-explicit.before-install.txt"),
        "lock_path": str(environment_guard.DEFAULT_LOCK.resolve()),
        "measured_source_environment": str((Path.cwd() / "environment.yml").resolve())})
    runner.write_json(output / "snapshot.before.json", runner.snapshot())
    files = [name for name in plan["files"] if plan["assignments"][name] == shard]
    try:
        code = runner.run([sys.executable, "-m", "pytest", "-p", "ci_report", "-vv", "-rA",
            "--tb=short", "--show-capture=no", *runner.LANES["portable"],
            "--junitxml=" + str(output / "junit.xml"), *files], output, "pytest",
            runner.pytest_environment(output / "pytest"))
    finally:
        runner.write_json(output / "snapshot.after.json", runner.snapshot())
    runner.write_json(output / "shard-result.json", validate_shard(output, shard, weights))
    return code


def union(artifacts: Path, output: Path, weights: Path) -> None:
    names = [f"validation-portable-shard-{i + 1}-{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}"
             for i in range(COUNT)]
    need({p.name for p in artifacts.iterdir()} == set(names), "exact three same-run artifacts required")
    roots = [artifacts / name for name in names]
    reports = [validate_shard(root, i, weights) for i, root in enumerate(roots)]
    full, reference = inventories(roots[0]), read(roots[0] / "snapshot.before.json")
    need(all(inventories(root) == full and read(root / "snapshot.before.json") == reference for root in roots),
         "four inventories or source snapshots differ across jobs")
    need(len({row["plan_sha256"] for row in reports}) == 1
         and len({row["recorded_conda_sha256"] for row in reports}) == 1, "plan/environment generation differs")
    actual = [node for row in reports for node in row["selected"]]
    need(Counter(actual) == Counter(full["portable"]) and len(actual) == len(set(actual)),
         "portable union has omission/duplicate/extra node")
    runner.write_json(output / "portable-union.json", {
        "schema": "ariadna-ci-portable-complete-union-v1", "success": True,
        "head": reference["head"], "run_id": os.environ["GITHUB_RUN_ID"],
        "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"], "shard_count": COUNT,
        "portable_nodes": len(actual), "all_four_inventory_counts": {key: len(value) for key, value in full.items()},
        "exact_disjoint_union": True, "whole_test_files_only": True,
        "original_raw_reports_replayed": True, "same_exact_source_snapshot": True,
        "same_recorded_conda_inventory": True, "raw_conda_inventory_replayed_against_pinned_lock": True,
        "exact_unique_junit_identities_replayed": True, "plan_sha256": reports[0]["plan_sha256"],
        "shards": [{key: row[key] for key in ("shard", "head", "elapsed_s", "junit_cases", "checks")} for row in reports]})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", "verify", "union"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--shard", type=int, choices=range(COUNT))
    parser.add_argument("--artifacts", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    need(not output.is_relative_to(Path.cwd().resolve()), "external reports required")
    if args.mode == "union":
        need(args.artifacts is not None, "downloaded same-run artifacts required")
        union(args.artifacts, output, args.weights)
        return 0
    need(args.shard is not None, "explicit shard required")
    if args.mode == "run":
        return run_shard(output, args.shard, args.weights)
    runner.write_json(output / "shard-verified.json", validate_shard(output, args.shard, args.weights))
    return 0


if __name__ == "__main__":
    def interrupt(signum: int, frame: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())

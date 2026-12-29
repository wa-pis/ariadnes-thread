"""Run observable, fail-closed regression lanes outside the measured checkout."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
from threading import Lock, Thread
import time
from typing import Any
import xml.etree.ElementTree as ET

from ci_common import redact, redact_value
from ci_resources import capture_usage, host_interval, host_snapshot, usage_interval

LANES = {"portable": ["--offline"], "live": ["-m", "live"],
         "archive": ["--run-archive", "-m", "archive"]}
HISTORY = {
    "19e3b38064edebe98212d762228ae1949981de66": ("0448-terminal-time-design.json", "source_sha256"),
    "15c743fe9530d9d737d5263fbca9b7ff67612946": ("0446-native-epoch-design.json", "source_sha256"),
    "c51cfc76d941f368ad1af9dab47bf68b609c5bdc": ("0450-exact-hour-coast-design.json", "base_source_sha256"),
}
HISTORICAL_INPUTS = {
    "1cf7073780c08d917bc3d5672885e562c3d35e9a": ("tests/test_long_b_study.py",),
}
DIAGNOSTICS = [
    "tests/test_e37_a9_transfer.py::test_cold_saved_entry_and_unqualified_run",
    "tests/test_native_terminal_workflow.py::test_retained_terminal_saved_admission_is_cold_and_native_free",
    "tests/test_research_orbit_campaign.py::test_serial_campaign_keeps_anchor_and_chains_closed_direct_parents",
    "tests/test_research_common_entry_coast_campaign.py::test_cold_common_entry_audits_two_coasts",
    "tests/test_research_continuous_cli.py::test_cold_continuous_crosses_old_objective_and_native_quotas",
    "tests/test_research_central_response_cli.py::test_actual_cold_producer_and_auditor_accept_full_artificial_archives",
    "tests/test_research_central_trial_cli.py::test_full_cold_three_row_nine_arc_proposal_and_audits",
]
OPTIONAL_DIAGNOSTICS = [
    "tests/test_native_terminal_workflow.py::test_current_checkpoint_sources_cannot_enter_consumed_terminal_scope",
    "tests/test_native_terminal_workflow.py::test_current_checkpoint_saved_entry_is_cold_and_native_free",
    "tests/test_research_checkpoint_contract.py::test_actual_static_admission_is_native_free_and_constructor_complete",
    "tests/test_research_checkpoint_native.py::test_frozen_checkpoint_native_fixture_is_explicit_and_separate",
    "tests/test_native_checkpoint_entry.py::test_actual_main_preserves_exact_original_across_publication_failure",
    "tests/test_native_checkpoint_entry.py::test_actual_main_preserves_unexpected_active_base_exception",
    "tests/test_native_checkpoint_entry.py::test_actual_main_first_cleanup_failure_after_complete_body_remains_fatal",
    "tests/test_native_checkpoint_entry.py::test_actual_main_real_cancellation_survives_publication_failure",
    "tests/test_native_checkpoint_entry.py::test_actual_main_caller_exception_cannot_hide_first_cleanup_failure",
    "tests/test_native_checkpoint_entry.py::test_cold_main_nonisolated_guard_precedes_checkpoint_boundary",
    "tests/test_research_checkpoint_native.py::test_clock_control_cancellation_stops_before_later_origin_challenges",
    "tests/test_research_checkpoint_native.py::test_installed_control_source_guard_matches_exact_predicted_refusal",
    "tests/test_research_sensitivity_derived.py::test_actual_cold_derived_pair_is_distinct_and_independently_verified",
    "tests/test_research_sensitivity_derived.py::test_manufactured_failed_audit_clock_retains_strict_original_cap",
    "tests/test_ci_observability.py::test_workflow_independence_and_event_groups_are_explicit",
    "tests/test_ci_observability.py::test_first_traceback_is_flushed_while_later_test_still_runs",
    "tests/test_research_central_response_cli.py::test_active_parent_timer_interrupts_claimed_source_read",
]


def write_json(path: Path, value: Any) -> None:
    """Publish redacted, readable diagnostic JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(redact_value(value), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def console_write(value: str) -> None:
    """Bound physical console lines while retaining every original character.

    Long lines are JSON encoded once, then split into numbered transport parts.
    Concatenating the part payloads and JSON decoding restores the exact line,
    including its original newline. Artifact streams remain unmodified.
    """
    if len(value) <= 4096:
        sys.stdout.write(value)
        sys.stdout.flush()
        return
    encoded = json.dumps(value, ensure_ascii=False)
    size = 4096 - 64  # Reserve room for the part label and transport newline.
    total = (len(encoded) + size - 1) // size
    for index in range(total):
        chunk = encoded[index * size:(index + 1) * size]
        sys.stdout.write(f"CI console part {index + 1}/{total}: {chunk}\n")
        sys.stdout.flush()


def run(command: list[str], output: Path, label: str,
        env: dict[str, str] | None = None, *, quiet_collection: bool = False) -> int:
    """Stream both pipes without losing a failure status or waiting for pytest exit."""
    output.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    usage_before = capture_usage()
    host_before = host_snapshot()
    lock = Lock()
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, errors="replace", env=env, start_new_session=True)
    assert process.stdout is not None and process.stderr is not None
    code = 130
    with (output / f"{label}.log").open("w", encoding="utf-8") as combined:
        def copy(pipe: Any, suffix: str) -> None:
            with (output / f"{label}.{suffix}").open("w", encoding="utf-8") as separate:
                for line in pipe:
                    safe = redact(line)
                    separate.write(safe)
                    separate.flush()
                    with lock:
                        combined.write(safe)
                        combined.flush()
                        prefix, separator, _ = safe.partition("::")
                        listing = (quiet_collection and bool(separator) and prefix.endswith(".py")
                                   and not any(character.isspace() for character in prefix))
                        if not listing:
                            console_write(safe)
            pipe.close()

        readers = [Thread(target=copy, args=(process.stdout, "stdout")),
                   Thread(target=copy, args=(process.stderr, "stderr"))]
        for reader in readers:
            reader.start()
        try:
            code = process.wait()
        except KeyboardInterrupt:
            os.killpg(process.pid, signal.SIGINT)
            try:
                process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            raise
        finally:
            for reader in readers:
                reader.join()
            usage_after = capture_usage()
            host_after = host_snapshot()
            write_json(output / f"{label}.result.json", {
                "command": command, "returncode": code,
                "elapsed_s": time.monotonic() - start,
                "resources": {"process": usage_interval(usage_before, usage_after),
                              "host": host_interval(host_before, host_after)},
            })
    return code


def git(*arguments: str) -> bytes:
    """Read the measured checkout without modifying its index or refs."""
    return subprocess.check_output(["git", *arguments], stderr=subprocess.STDOUT)


def snapshot() -> dict[str, Any]:
    """Bind every nonignored file, HEAD and status around the complete lane."""
    names = sorted(set(git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
                       .decode().split("\0")) - {""})
    files = {}
    for name in names:
        path = Path(name)
        raw = os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
        files[name] = hashlib.sha256(raw).hexdigest()
    return {"head": git("rev-parse", "HEAD").decode().strip(),
            "status": git("status", "--porcelain=v1", "-z").decode(), "files": files}


def history(output: Path) -> None:
    """Check every historical source object before tests can obscure the cause."""
    sources = {revision: sorted(json.loads((Path("docs/adr/experiments") / design_name).read_text())[pin_field])
               for revision, (design_name, pin_field) in HISTORY.items()}
    for revision, paths in HISTORICAL_INPUTS.items():
        sources[revision] = sorted(set(sources.get(revision, [])) | set(paths))
    checked: dict[str, list[str]] = {}
    for revision, paths in sources.items():
        required = revision + "^{commit}"
        try:
            git("cat-file", "-e", required)
            checked[revision] = paths
            for name in checked[revision]:
                required = f"{revision}:{name}"
                git("cat-file", "-e", required)
        except subprocess.CalledProcessError as error:
            raise RuntimeError(f"Required Git history unavailable: {required}; "
                               f"use fetch-depth: 0. {error.output.decode()}") from error
    write_json(output / "history.json", checked)


def prepare(output: Path) -> None:
    """Record actual platform/build/import identity and verify required history."""
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "environment.json", {
        "head": git("rev-parse", "HEAD").decode().strip(), "platform": platform.platform(),
        "architecture": platform.machine(), "python": sys.version, "prefix": sys.prefix,
        "executable": sys.executable,
        "host": host_snapshot(),
    })
    if run(["conda", "list", "--explicit"], output, "conda-explicit"):
        raise RuntimeError("Cannot record resolved Conda builds")
    (output / "conda-explicit.txt").write_text((output / "conda-explicit.stdout").read_text())
    code = ("from pathlib import Path; import space_nav; "
            "p=Path(space_nav.__file__).resolve(); print(p); "
            "assert p.is_relative_to(Path('src').resolve()), 'editable import is outside measured clone'")
    if run([sys.executable, "-IB", "-c", code], output, "installed-package"):
        raise RuntimeError("Isolated editable package import check failed")
    history(output)


def smoke(output: Path) -> int:
    """Keep the installed CLI and genuine native smoke in separate processes."""
    failed = bool(run(["space-nav", "--help"], output, "cli"))
    code = ("from tudatpy.interface import spice; import spiceypy; "
            "spice.load_standard_kernels(); "
            "print('Real standard TudatPy kernels loaded; SpiceyPy', spiceypy.__version__)")
    failed |= run([sys.executable, "-IB", "-c", code], output, "native-smoke") != 0
    return int(failed)


def pytest_environment(report: Path) -> dict[str, str]:
    """Expose only the external reporting plugin, without preloading test modules."""
    env = dict(os.environ)
    env["ARIADNA_CI_REPORT_DIR"] = str(report.resolve())
    env["PYTHONPATH"] = str(Path(__file__).resolve().parent)
    env["PYTHONUNBUFFERED"] = "1"
    return env


def collect(output: Path, suffix: str) -> int:
    """Keep every genuine collection and verify the mandatory lane partition."""
    failed = False
    for name, options in {"all": [], **LANES}.items():
        report = output / f"collect-{name}.{suffix}"
        code = run([sys.executable, "-m", "pytest", "-p", "ci_report", "--collect-only", "-q",
                    *options], output, f"collect-{name}.{suffix}", pytest_environment(report),
                   quiet_collection=True)
        failed |= code != 0
        nodes = report / "nodeids.txt"
        if nodes.exists():
            (output / f"{name}.{suffix}").write_text(nodes.read_text())
            count = sum(1 for _ in nodes.open(encoding="utf-8"))
            print(f"Collected {count} {name} nodeids (exit {code}); full list: {name}.{suffix}", flush=True)
        else:
            print(f"Missing {name} collection report: {nodes}", flush=True)
            failed = True
    if failed:
        return 1
    result = validate_collections(output, suffix)
    report = output / f"collections.{suffix}.json"
    write_json(report, result)
    if not result["success"]:
        print(f"Collection inventory validation failed: {', '.join(result['errors'])}; "
              f"details: {report}", flush=True)
    return int(not result["success"])


def validate_collections(output: Path, suffix: str) -> dict[str, Any]:
    """Reject missing, duplicate or omitted nodes without changing selection."""
    inventories: dict[str, list[str]] = {}
    errors: dict[str, Any] = {}
    for name in ("all", *LANES):
        path = output / f"{name}.{suffix}"
        if not path.is_file():
            errors[f"missing_{name}"] = str(path)
            inventories[name] = []
            continue
        nodes = path.read_text().splitlines()
        inventories[name] = nodes
        if not nodes:
            errors[f"empty_{name}"] = True
        if "" in nodes:
            errors[f"blank_{name}"] = True
        duplicates = sorted(node for node, count in Counter(nodes).items() if count > 1)
        if duplicates:
            errors[f"duplicates_{name}"] = duplicates
    all_nodes, portable, live, archive = (set(inventories[name])
                                           for name in ("all", "portable", "live", "archive"))
    for name, nodes in {
        "overlapping_lanes": portable & live,
        "omitted_nodes": all_nodes - (portable | live),
        "extra_nodes": (portable | live) - all_nodes,
        "extra_archive_nodes": archive - all_nodes,
    }.items():
        if nodes:
            errors[name] = sorted(nodes)
    return {"counts": {name: len(nodes) for name, nodes in inventories.items()},
            "errors": errors, "success": not errors}


def validate_reports(output: Path, lane: str, suffix: str = "after") -> dict[str, Any]:
    """Reject absent reports, empty collection, early exits and incomplete lanes."""
    summary = json.loads((output / "pytest/summary.json").read_text())
    result = json.loads((output / "pytest.result.json").read_text())
    before = json.loads((output / "snapshot.before.json").read_text())
    after = json.loads((output / "snapshot.after.json").read_text())
    expected = (output / f"{lane}.{suffix}").read_text().splitlines()
    cases = ET.parse(output / "junit.xml").findall(".//testcase")
    collections = validate_collections(output, suffix)
    checks = {
        "collection_partition": collections["success"],
        "pytest_success": result["returncode"] == summary["exitstatus"] == 0,
        "complete": summary["complete"] is True,
        "nonempty": bool(expected), "same_order_and_collection": expected == summary["selected"],
        "junit_complete": len(cases) == len(expected),
        "junit_success": all(case.find("failure") is None and case.find("error") is None
                             for case in cases),
        "checkout_unchanged": before == after,
        "at_least_one_pass": any(phases.get("call") == "passed"
                                 for phases in summary["reports"].values()),
    }
    return {"lane": lane, "head": before["head"], "checks": checks, "collections": collections,
            "success": all(checks.values()), "tests": len(expected),
            "elapsed_s": result["elapsed_s"]}


def lane_run(output: Path, lane: str) -> int:
    """Run one complete mandatory lane, preserving failed and interrupted evidence."""
    collections = validate_collections(output, "after")
    write_json(output / "collections.pre-lane.json", collections)
    if not collections["success"]:
        write_json(output / "result.json", {
            "lane": lane, "success": False, "tests_started": False,
            "checks": {"collection_partition": False}, "collections": collections,
        })
        print("Required collection partition is invalid; no lane tests were started.", flush=True)
        return 1
    before = snapshot()
    write_json(output / "snapshot.before.json", before)
    code = 1
    try:
        code = run([sys.executable, "-m", "pytest", "-p", "ci_report", "-vv", "-rA",
                    "--tb=short", "--show-capture=no", *LANES[lane],
                    f"--junitxml={output / 'junit.xml'}"], output, "pytest",
                   pytest_environment(output / "pytest"))
    finally:
        write_json(output / "snapshot.after.json", snapshot())
    result = validate_reports(output, lane)
    write_json(output / "result.json", result)
    return code if code else int(not result["success"])


def developer_check(output: Path) -> int:
    """Verify the exact developer macro in its active isolated Conda environment."""
    environment = os.environ.get("CONDA_DEFAULT_ENV")
    if not environment or Path(os.environ.get("CONDA_PREFIX", "")).resolve() != Path(sys.prefix).resolve():
        raise RuntimeError("developer-check requires its active isolated Conda environment")
    prepare(output)
    if smoke(output):
        raise RuntimeError("Developer acceptance native or CLI smoke failed")
    before = snapshot()
    write_json(output / "snapshot.before.json", before)
    try:
        code = run(["make", f"ENV={environment}", "check"], output, "make-check")
    finally:
        after = snapshot()
        write_json(output / "snapshot.after.json", after)
    result = {"head": before["head"], "environment": environment,
              "checkout_unchanged": before == after, "returncode": code,
              "success": code == 0 and before == after}
    write_json(output / "result.json", result)
    return code if code else int(not result["success"])


def sanitize(output: Path) -> None:
    """Sanitize every published text artifact after internal evidence verification."""
    for path in sorted(output.rglob("*")):
        if not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            try:
                value = json.loads(raw)
            except json.JSONDecodeError:
                # Cancellation may leave incomplete evidence; keep it readable
                # and sanitized without inventing a completed JSON record.
                path.write_text(redact(raw), encoding="utf-8")
            else:
                write_json(path, value)
        elif path.suffix == ".jsonl":
            events = []
            for line in raw.splitlines():
                if not line.strip():
                    continue
                try:
                    value = json.loads(line)
                except json.JSONDecodeError:
                    events.append(redact(line))
                else:
                    events.append(json.dumps(redact_value(value), sort_keys=True))
            path.write_text("\n".join(events) + "\n", encoding="utf-8")
        elif path.suffix == ".xml":
            try:
                tree = ET.fromstring(raw)
            except ET.ParseError:
                path.write_text(redact(raw), encoding="utf-8")
                continue
            for element in tree.iter():
                if element.text:
                    element.text = redact(element.text)
                if element.tail:
                    element.tail = redact(element.tail)
                element.attrib = {key: redact(value) for key, value in element.attrib.items()}
            path.write_bytes(ET.tostring(tree, encoding="utf-8", xml_declaration=True))
        else:
            path.write_text(redact(raw), encoding="utf-8")


def diagnose(output: Path, lane: str) -> int:
    """Continue across independent first-failure groups; never claim full completion."""
    write_json(output / "snapshot.before.json", snapshot())
    failed = bool(collect(output, "before"))
    results = []
    if lane == "portable":
        nodes = (output / "portable.before").read_text().splitlines()
        for index, target in enumerate([*DIAGNOSTICS, *OPTIONAL_DIAGNOSTICS]):
            optional = target in OPTIONAL_DIAGNOSTICS
            matches = [node for node in nodes if node == target or node.startswith(target + "[")]
            if not matches:
                results.append({"target": target, "optional": optional, "status": "absent",
                                "error": "target absent from collection"})
                failed |= not optional
                continue
            report = output / f"diagnostic-{index:02d}"
            code = run([sys.executable, "-m", "pytest", "-p", "ci_report", "--offline",
                        "-vv", "-x", "--tb=short", "-rA", *matches], output,
                       f"diagnostic-{index:02d}", pytest_environment(report))
            results.append({"target": target, "nodeids": matches, "returncode": code,
                            "optional": optional, "status": "executed"})
            failed |= code != 0
    write_json(output / "snapshot.after.json", snapshot())
    write_json(output / "result.json", {"mode": "diagnostic-only", "complete": False,
                                       "any_failure": failed, "targets": results})
    print("Diagnostic-only baseline: mandatory full lanes were not completed.", flush=True)
    return 1


def main() -> int:
    """Dispatch a single explicit diagnostic or required-lane operation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "smoke", "collect", "lane", "diagnose", "verify",
                                         "developer-check", "sanitize"])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--lane", choices=["portable", "live"], default="portable")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(Path.cwd().resolve()):
        parser.error("CI reports must be outside the measured checkout")
    output.mkdir(parents=True, exist_ok=True)
    if args.mode == "prepare":
        prepare(output)
        return 0
    if args.mode == "smoke":
        return smoke(output)
    if args.mode == "collect":
        return collect(output, "after")
    if args.mode == "lane":
        return lane_run(output, args.lane)
    if args.mode == "diagnose":
        return diagnose(output, args.lane)
    if args.mode == "developer-check":
        return developer_check(output)
    if args.mode == "sanitize":
        sanitize(output)
        return 0
    result = validate_reports(output, args.lane)
    write_json(output / "verified.json", result)
    print(json.dumps(result, indent=2), flush=True)
    return int(not result["success"])


if __name__ == "__main__":
    def interrupt(signum: int, frame: Any) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())

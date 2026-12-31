"""Diagnostic-only paired CI timing, Linux I/O and explicit profiling overhead.

Ordinary pytest is observed externally. Counters/cProfile/strace are separate
passes and never constitute scientific or full-lane qualification.
"""
from __future__ import annotations

import argparse
import atexit
import cProfile
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import runpy
import signal
import subprocess
import sys
from threading import Event, Thread
import time
from types import FrameType
from typing import Any
import xml.etree.ElementTree as ET

from ci_common import redact_value
from ci_runner import validate_collections

MODULE = "space_nav.research_precision_campaign"
CONTINUOUS_MODULE = "space_nav.research_continuous_cli"
# This is the maintained artificial launcher, not an arbitrary substring match.
# Keep its isolation flags, original argv and real supervisor/worker intact.
CONTINUOUS_LAUNCHER = """
import json
from pathlib import Path
import sys
from space_nav import research_continuous_cli as entry
from space_nav import research_orbit_campaign as campaign
lock_root = Path(sys.argv[1])
request, output = sys.argv[2:]
wrapper = json.loads(Path(request).read_bytes())
admission = json.loads(Path(wrapper['admission_request']['path']).read_bytes())
assert admission['data_profile'] == 'synthetic-qualification'
original_path = Path
campaign.Path = lambda value: lock_root if str(value) == '/tmp' else original_path(value)
raise SystemExit(entry.main([request, output]))
"""
NODES = (
    "tests/test_research_precision_campaign.py::test_actual_cold_entry_scientific_stops[success-point-consistency-6]",
    "tests/test_research_step_refinement_campaign.py::test_step_cold_only_two_fresh_rows[success-point-consistency]",
)
FOCUSED_MODULES = (
    "tests/test_research_precision_campaign.py",
    "tests/test_research_step_refinement_campaign.py",
    "tests/test_research_common_entry_coast_campaign.py",
    "tests/test_research_cutoff_state_coast.py",
    "tests/test_research_departure_campaign.py",
)
CI_INFRASTRUCTURE_MODULES = (
    "tests/test_ci_observability.py",
    "tests/test_ci_performance.py",
    "tests/test_ci_performance_scaling.py",
    "tests/test_immutable_test_template.py",
    "tests/test_precision_test_checkout.py",
)
ORIGINAL_POPEN = subprocess.Popen


def write_json(path: Path, value: Any) -> None:
    """Publish redacted observations atomically, including incomplete probes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".pending")
    temporary.write_text(json.dumps(redact_value(value), indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


class Probe:
    """Observe original Python frames; counts describe logical work, not extents."""

    def __init__(self, path: Path, mode: str) -> None:
        self.path, self.mode = path, mode
        self.started = time.monotonic()
        self.functions: dict[str, dict[str, float | int]] = {}
        self.active: dict[int, tuple[str, float, float]] = {}
        self.read_calls = self.read_bytes = self.pin_updates = self.pin_bytes = 0
        self.pin_paths: set[str] = set()
        self.completed_continuous_pins = 0
        self.frozen_calls: list[dict[str, Any]] = []
        self.active_freezes: dict[int, tuple[dict[str, Any], resource.struct_rusage,
                                            resource.struct_rusage]] = {}
        self.c_operations: dict[tuple[int, str], tuple[float, float, dict[str, Any] | None]] = {}
        self.finished = Event()
        self.profiler = cProfile.Profile() if mode == "cprofile" else None
        self.thread = Thread(target=self.periodic, daemon=True)

    def trace(self, frame: FrameType, event: str, argument: Any) -> None:
        """Count returned Path bytes and the original _pin's hashed chunks."""
        code = frame.f_code
        continuous = code.co_filename.endswith("/research_continuous_cli.py")
        target = ((code.co_name in {"_freeze", "_pin", "_runtime_sources"}
                   and code.co_filename.endswith(("research_precision_campaign.py",
                                                  "research_precision_audit.py")))
                  or continuous and code.co_name in {"_frozen", "_pin"})
        if target and event == "call":
            key = code.co_filename + ":" + code.co_name
            data = self.functions.setdefault(key, {"calls": 0, "completed": 0,
                                                   "inclusive_wall_s": 0., "inclusive_cpu_s": 0.})
            data["calls"] += 1
            self.active[id(frame)] = (key, time.monotonic(), time.process_time())
            if code.co_name == "_pin":
                self.pin_paths.add(str(frame.f_locals.get("path")))
            elif continuous and code.co_name == "_frozen":
                row: dict[str, Any] = {
                    "sequence": len(self.frozen_calls) + 1, "complete": False,
                    "returned": False, "pid": os.getpid(),
                    "module_file": code.co_filename,
                    "repository": str(Path(code.co_filename).resolve().parents[2]),
                    "pytest_current_test": os.environ.get("PYTEST_CURRENT_TEST"),
                    "started_monotonic_s": time.monotonic(),
                    "started_process_cpu_s": time.process_time(),
                    "pin_updates_at_start": self.pin_updates,
                    "pin_bytes_at_start": self.pin_bytes,
                    "completed_pins_at_start": self.completed_continuous_pins,
                    "hash_update_calls": 0, "hash_update_wall_s": 0., "hash_update_cpu_s": 0.,
                    "buffered_read_calls": 0, "buffered_read_wall_s": 0., "buffered_read_cpu_s": 0.,
                }
                self.frozen_calls.append(row)
                self.active_freezes[id(frame)] = (
                    row, resource.getrusage(resource.RUSAGE_SELF),
                    resource.getrusage(resource.RUSAGE_CHILDREN))
        elif target and event == "return":
            key, wall, cpu = self.active.pop(id(frame))
            valid_return = not continuous or (
                isinstance(argument, str) and len(argument) == 64 if code.co_name == "_pin"
                else isinstance(argument, dict) and set(argument) == {"head", "status", "files"}
                and isinstance(argument["files"], dict))
            if valid_return:
                self.functions[key]["completed"] += 1
            self.functions[key]["inclusive_wall_s"] += time.monotonic() - wall
            self.functions[key]["inclusive_cpu_s"] += time.process_time() - cpu
            if continuous and code.co_name == "_pin" and isinstance(argument, str) and len(argument) == 64:
                self.completed_continuous_pins += 1
            elif continuous and code.co_name == "_frozen":
                row, usage, children = self.active_freezes.pop(id(frame))
                current = resource.getrusage(resource.RUSAGE_SELF)
                current_children = resource.getrusage(resource.RUSAGE_CHILDREN)
                row.update(
                    returned=True, complete=valid_return,
                    inclusive_wall_s=time.monotonic() - row["started_monotonic_s"],
                    inclusive_process_cpu_s=time.process_time() - cpu,
                    self_user_cpu_s=current.ru_utime - usage.ru_utime,
                    self_system_cpu_s=current.ru_stime - usage.ru_stime,
                    children_user_cpu_s=current_children.ru_utime - children.ru_utime,
                    children_system_cpu_s=current_children.ru_stime - children.ru_stime,
                    self_inblock=current.ru_inblock - usage.ru_inblock,
                    self_oublock=current.ru_oublock - usage.ru_oublock,
                    process_lifetime_maxrss_before_bytes=int(usage.ru_maxrss) * (1 if sys.platform == "darwin" else 1024),
                    process_lifetime_maxrss_after_bytes=int(current.ru_maxrss) * (1 if sys.platform == "darwin" else 1024),
                    pin_sha256_update_calls=self.pin_updates - row["pin_updates_at_start"],
                    pin_sha256_update_logical_input_bytes=self.pin_bytes - row["pin_bytes_at_start"],
                    completed_pin_calls=self.completed_continuous_pins - row["completed_pins_at_start"],
                )
                if row["complete"]:
                    row.update(head=argument["head"], status=argument["status"],
                               frozen_file_count=len(argument["files"]))
        elif (event == "return" and code.co_name == "read_bytes"
              and isinstance(frame.f_locals.get("self"), Path)
              and isinstance(argument, bytes)):
            self.read_calls += 1
            self.read_bytes += len(argument)
        elif (target and code.co_name == "_pin" and event == "c_call"
              and getattr(argument, "__name__", "") == "update"):
            block = frame.f_locals.get("chunk", frame.f_locals.get("block"))
            if isinstance(block, bytes):
                self.pin_updates += 1
                self.pin_bytes += len(block)
        # A chunk read occurs in _pin's tiny iterator lambda, while hash.update
        # runs in _pin itself. Observe both original C operations, without
        # replacing a file read, a hash object or the return value.
        pin_frame = frame if continuous and code.co_name == "_pin" else frame.f_back
        if (event in {"c_call", "c_return", "c_exception"} and pin_frame is not None
                and pin_frame.f_code.co_name == "_pin"
                and pin_frame.f_code.co_filename.endswith("/research_continuous_cli.py")
                and (frame is pin_frame or code.co_name == "<lambda>")):
            operation = {"update": "hash_update", "read": "buffered_read"}.get(
                getattr(argument, "__name__", ""))
            if operation is not None:
                identifier = (id(frame), operation)
                if event == "c_call":
                    row = next((value[0] for value in reversed(list(self.active_freezes.values()))), None)
                    self.c_operations[identifier] = (time.monotonic(), time.process_time(), row)
                elif identifier in self.c_operations:
                    wall, cpu, row = self.c_operations.pop(identifier)
                    if row is not None:
                        row[operation + "_calls"] += 1
                        row[operation + "_wall_s"] += time.monotonic() - wall
                        row[operation + "_cpu_s"] += time.process_time() - cpu

    def snapshot(self, complete: bool) -> None:
        """Save a bounded partial profile even if the child is later killed."""
        rows = []
        if self.profiler is not None:
            for entry in self.profiler.getstats():
                code = entry.code
                rows.append({"function": code if isinstance(code, str) else
                             f"{code.co_filename}:{code.co_firstlineno}:{code.co_name}",
                             "calls": entry.callcount, "recursive_calls": entry.reccallcount,
                             "self_s": entry.inlinetime, "inclusive_s": entry.totaltime})
            rows.sort(key=lambda row: row["inclusive_s"], reverse=True)
        frozen_calls = [row.copy() for row in self.frozen_calls.copy()]
        for row in frozen_calls:
            if not row["returned"]:
                row.update(inclusive_wall_s=time.monotonic() - row["started_monotonic_s"],
                           inclusive_process_cpu_s=time.process_time() - row["started_process_cpu_s"],
                           pin_sha256_update_calls=self.pin_updates - row["pin_updates_at_start"],
                           pin_sha256_update_logical_input_bytes=self.pin_bytes - row["pin_bytes_at_start"],
                           completed_pin_calls=self.completed_continuous_pins - row["completed_pins_at_start"])
        write_json(self.path, {
            "mode": self.mode, "instrumented": True, "complete": complete,
            "pid": os.getpid(), "elapsed_s": time.monotonic() - self.started,
            "functions": {key: value.copy() for key, value in self.functions.copy().items()},
            "active_target_frames": len(self.active),
            "path_read_bytes_calls": self.read_calls,
            "path_read_bytes_returned_logical_bytes": self.read_bytes,
            "pin_sha256_update_calls": self.pin_updates,
            "pin_sha256_update_logical_input_bytes": self.pin_bytes,
            "pin_distinct_path_strings": len(self.pin_paths),
            "pin_counter_scope": ["research_precision_campaign.py:_pin chunk updates",
                                  "research_precision_audit.py:_pin block updates",
                                  "research_continuous_cli.py:_pin chunk updates"],
            "continuous_frozen_calls": frozen_calls,
            "continuous_frozen_observation_available": self.mode == "counters",
            "cprofile_timer": "default wall-clock; inclusive rows overlap",
            "cprofile_top_200": rows[:200],
            "cprofile_import_hash_rows": [r for r in rows if any(
                key in r["function"] for key in ("importlib", "_hashlib", "read_bytes", "_freeze", "_pin"))],
            "limits": ["Instrumentation adds overhead; separate from ordinary pytest.",
                       "Path reads and _pin hash inputs can overlap and repeat.",
                       "_pin counters omit sha256(raw) constructor/member hashing and other modules' hash bytes.",
                       "Logical input bytes are not unique physical reads or APFS extents.",
                       "Periodic partial cProfile excludes unfinished active-frame time."],
            "continuous_frozen_limits": [
                "Counter-mode observations only; cProfile and ordinary are separate passes.",
                "Freeze time includes nested hashes and Git; C operation spans are subsets, not additive.",
                "Profile callbacks add overhead; these spans are not uninstrumented ordinary timings.",
                "RSS fields are process-lifetime maxima before/after, not an isolated freeze peak.",
                "Logical hashed bytes can repeat and do not identify physical storage reads.",
                "An exception-return or killed active freeze is incomplete, not a completed freeze."],
        })

    def periodic(self) -> None:
        """Flush partial evidence without disabling the active cProfile."""
        while not self.finished.wait(1.):
            self.snapshot(False)

    def start(self) -> None:
        """Install exactly one tracing mechanism in this diagnostic process."""
        self.snapshot(False)
        if self.profiler is not None:
            self.profiler.enable()
        else:
            sys.setprofile(self.trace)
        self.thread.start()

    def stop(self) -> None:
        """Leave completed or exception-exiting evidence and restore tracing."""
        if self.profiler is not None:
            self.profiler.disable()
        else:
            sys.setprofile(None)
        self.finished.set()
        self.thread.join()
        self.snapshot(True)


def instrument_command(command: list[str], output: Path, mode: str) -> list[str]:
    """Wrap explicit isolated scientific test entries, preserving their launchers."""
    if (not command or not all(isinstance(part, str) for part in command)
            or command[0] != sys.executable):
        return command
    index = next((i for i, part in enumerate(command) if part in {"-m", "-c"}), -1)
    if index < 0 or index + 1 >= len(command):
        return command
    flags = command[1:index]
    if (not any(part in {"-I", "-IB", "-BI"} for part in flags)
            or not any(part in {"-B", "-IB", "-BI"} for part in flags)):
        return command
    entry = command[index + 1]
    precision = (command[index] == "-m" and entry == MODULE or
                 command[index] == "-c" and MODULE in entry and "run_module" in entry)
    continuous = (command[index] == "-m" and entry == CONTINUOUS_MODULE
                  and command[index + 2:index + 3] == ["--worker"] or
                  command[index] == "-c" and entry.strip() == CONTINUOUS_LAUNCHER.strip())
    if not (precision or continuous):
        return command
    script = str(Path(__file__).resolve())
    bootstrap = ("import runpy,sys; from pathlib import Path; p=sys.argv.pop(1); "
                 "sys.path.insert(0,str(Path(p).parent)); runpy.run_path(p,run_name='__main__')")
    return [*command[:index], "-c", bootstrap, script, "child", "--output", str(output),
            "--mode", mode, "--", *command[index:]]


def install_child_observer(output: Path, mode: str) -> None:
    """Record diagnostic subprocess lifetimes, including timeouts and kills."""
    sequence = 0

    class ObservedPopen(ORIGINAL_POPEN):
        def __init__(self, args: Any, *positional: Any, **kwargs: Any) -> None:
            nonlocal sequence
            sequence += 1
            self.evidence = output / f"subprocess-{os.getpid()}-{sequence:04d}.json"
            self.started = time.monotonic()
            self.observation = {"original_command": args, "complete": False,
                                "instrumented_entry": False, "timeout_observed": False}
            if isinstance(args, list):
                changed = instrument_command(args, self.evidence.with_suffix(".profile.json"), mode)
                self.observation["instrumented_entry"] = changed != args
                args = changed
            super().__init__(args, *positional, **kwargs)
            self.observation["pid"] = self.pid
            self.publish()

        def publish(self) -> None:
            self.observation.update(elapsed_s=time.monotonic() - self.started,
                                    returncode=self.returncode, complete=self.returncode is not None)
            write_json(self.evidence, self.observation)

        def wait(self, timeout: float | None = None) -> int:
            try:
                return super().wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                self.observation["timeout_observed"] = True
                raise
            finally:
                self.publish()

        def communicate(self, input: Any = None, timeout: float | None = None) -> Any:
            try:
                return super().communicate(input=input, timeout=timeout)
            except subprocess.TimeoutExpired:
                self.observation["timeout_observed"] = True
                self.publish()
                raise

    subprocess.Popen = ObservedPopen


def pytest_configure(config: Any) -> None:
    """Optional diagnostic plugin, never loaded in the ordinary timing pass."""
    output = Path(os.environ["ARIADNA_PERFORMANCE_DIR"])
    mode = os.environ["ARIADNA_PERFORMANCE_MODE"]
    if os.environ.get("ARIADNA_PERFORMANCE_CHILD_ONLY") != "1":
        probe = Probe(output / "pytest.profile.json", mode)
        probe.start()
        atexit.register(probe.stop)
    install_child_observer(output, mode)


def proc_tree(pid: int, root: Path = Path("/proc")) -> dict[tuple[int, str], dict[str, Any]]:
    """Read only this process tree; short-lived children may be missed."""
    result = {}
    pending = [pid]
    visited = set()
    while pending:
        child = pending.pop()
        if child in visited:
            continue
        visited.add(child)
        directory = root / str(child)
        try:
            stat = (directory / "stat").read_text().rsplit(")", 1)[1].split()
            status = dict(line.split(":", 1) for line in (directory / "status").read_text().splitlines())
            io = {key: int(value) for key, value in
                  (line.split(":", 1) for line in (directory / "io").read_text().splitlines())}
            pending.extend(int(value) for value in (directory / f"task/{child}/children").read_text().split())
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        result[(child, stat[19])] = {"rss_bytes": int(status.get("VmRSS", "0 kB").split()[0]) * 1024,
                                    "io": io}
    return result


def supervise(command: list[str], output: Path, env: dict[str, str], timeout_s: float) -> int:
    """Retain wait4 CPU/RSS and sampled Linux process-tree I/O on every exit."""
    started = time.monotonic()
    started_utc = datetime.now(timezone.utc).isoformat()
    latest: dict[tuple[int, str], dict[str, Any]] = {}
    peak_rss = 0
    checkpoint_at = 0.
    termination: str | None = None
    stopping_at: float | None = None
    def signal_group(pid: int, signum: int) -> None:
        try:
            os.killpg(pid, signum)
        except ProcessLookupError:
            pass  # The monitored group exited between wait4 and signaling.

    with (output / "stdout.txt").open("w") as stdout, (output / "stderr.txt").open("w") as stderr:
        process = ORIGINAL_POPEN(command, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
        while True:
            try:
                sample = proc_tree(process.pid)
                latest.update(sample)
                peak_rss = max(peak_rss, sum(row["rss_bytes"] for row in sample.values()))
                if time.monotonic() > checkpoint_at:
                    write_json(output / "resources.partial.json", {
                        "complete": False, "pid": process.pid,
                        "elapsed_s": time.monotonic() - started, "termination": termination,
                        "sampled_peak_tree_rss_bytes": peak_rss,
                        "sampled_process_identities": len(latest),
                        "sampled_io_sum_last_per_pid": {
                            name: sum(row["io"].get(name, 0) for row in latest.values())
                            for name in {name for row in latest.values() for name in row["io"]}},
                    })
                    checkpoint_at = time.monotonic() + 1.
                waited, status, usage = os.wait4(process.pid, os.WNOHANG)
                if waited:
                    process.returncode = os.waitstatus_to_exitcode(status)
                    break
                if time.monotonic() - started > timeout_s and stopping_at is None:
                    termination, stopping_at = "diagnostic_wall_timeout", time.monotonic()
                    signal_group(process.pid, signal.SIGTERM)
                if stopping_at is not None and time.monotonic() - stopping_at > 10:
                    signal_group(process.pid, signal.SIGKILL)
                time.sleep(.1)
            except KeyboardInterrupt:
                termination, stopping_at = "interrupted", time.monotonic()
                signal_group(process.pid, signal.SIGTERM)
    io_totals = {name: sum(row["io"].get(name, 0) for row in latest.values())
                 for name in {name for row in latest.values() for name in row["io"]}}
    write_json(output / "resources.json", {
        "complete": True, "command": command, "returncode": process.returncode, "termination": termination,
        "started_at_utc": started_utc, "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": time.monotonic() - started,
        "user_cpu_s": usage.ru_utime, "system_cpu_s": usage.ru_stime,
        "wait4_maxrss_bytes": usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024),
        "wait4_inblock": usage.ru_inblock, "wait4_oublock": usage.ru_oublock,
        "sampled_peak_tree_rss_bytes": peak_rss,
        "sampled_process_identities": len(latest), "sampled_io_sum_last_per_pid": io_totals,
        "proc_io_available": bool(latest),
        "limits": ["/proc samples every 0.1s can miss short-lived processes and final I/O.",
                   "syscr/syscw count read/write syscalls only; strace pass covers file syscalls.",
                   "rchar is logical bytes; read_bytes is kernel storage accounting, not unique extents.",
                   "Summing parent/child /proc counters can overlap after child reaping; an estimate only.",
                   "Summed tree RSS may count shared pages multiple times.",
                   "First/repeat does not prove a cold/warm OS page cache; no cache is cleared."],
    })
    return process.returncode if process.returncode >= 0 else 128 - process.returncode


def checkout_identity(env: dict[str, str]) -> dict[str, str]:
    """Record HEAD/status and the complete index/untracked inventory, without hashing payloads."""
    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], env=env).decode()

    return {"head": git("rev-parse", "HEAD").strip(),
            "status": git("status", "--porcelain=v1", "-z"),
            "index_inventory": git("ls-files", "--stage", "-z"),
            "untracked_inventory": git("ls-files", "--others", "--exclude-standard", "-z")}


def assess_pilot(directory: Path, expected: list[str]) -> dict[str, Any]:
    """Require both exact positive nodes and every phase; skips cannot pass a pilot."""
    try:
        summary = json.loads((directory / "pytest/summary.json").read_text())
        junit = ET.parse(directory / "junit.xml")
    except (FileNotFoundError, json.JSONDecodeError, ET.ParseError) as error:
        return {"success": False, "error": str(error), "expected": expected}
    suites = list(junit.iter("testsuite"))
    success = (summary.get("complete") is True and summary.get("selected") == expected
               and not summary.get("collection_errors") and not summary.get("incomplete")
               and all(summary.get("reports", {}).get(node) ==
                       {"setup": "passed", "call": "passed", "teardown": "passed"} for node in expected)
               and sum(int(suite.get("tests", "0")) for suite in suites) == len(expected)
               and all(int(suite.get(key, "0")) == 0 for suite in suites
                       for key in ("failures", "errors", "skipped")))
    return {"success": success, "expected": expected, "summary": summary,
            "junit_suites": [suite.attrib for suite in suites]}


def collection_inventory(directory: Path, modules: list[str]) -> list[str]:
    """Authenticate selected nodes from a successful real focused collection."""
    events = [json.loads(line) for line in (directory / "pytest/events.jsonl").read_text().splitlines()]
    collections = [event["nodeids"] for event in events if event["event"] == "collection"]
    if len(collections) != 1 or any(event.get("outcome") == "failed" for event in events):
        raise ValueError("focused collection missing, repeated or failed")
    nodes = collections[0]
    if (not nodes or len(set(nodes)) != len(nodes)
            or any(not any(node.startswith(module + "::") for module in modules) for node in nodes)
            or any(not any(node.startswith(module + "::") for node in nodes) for module in modules)):
        raise ValueError("focused modules must each contribute a unique complete node inventory")
    return nodes


def compare_collections(before: Path, after: Path, output: Path) -> int:
    """Require genuine lane inventories to preserve baseline coverage and order."""
    names = ("all", "portable", "live", "archive")
    inventories: dict[str, dict[str, list[str]]] = {}
    partitions: dict[str, dict[str, Any]] = {}
    inputs: dict[str, dict[str, Any]] = {}
    read_errors: dict[str, str] = {}
    for variant, directory in (("before", before.resolve()), ("after", after.resolve())):
        inventories[variant], inputs[variant] = {}, {}
        try:
            partitions[variant] = validate_collections(directory, "after")
        except (OSError, UnicodeError) as error:
            partitions[variant] = {"success": False, "errors": {"read": str(error)}}
        for name in names:
            path = directory / f"{name}.after"
            try:
                raw = path.read_bytes()
                inventories[variant][name] = raw.decode("utf-8").splitlines()
                inputs[variant][name] = {"path": str(path), "bytes": len(raw),
                                         "sha256": sha256(raw).hexdigest()}
            except (OSError, UnicodeError) as error:
                inventories[variant][name] = []
                read_errors[f"{variant}.{name}"] = str(error)
        misplaced_archive = (set(inventories[variant]["archive"])
                             - set(inventories[variant]["portable"]))
        if misplaced_archive:
            partitions[variant]["errors"]["archive_outside_portable"] = sorted(misplaced_archive)
            partitions[variant]["success"] = False
    comparison: dict[str, dict[str, Any]] = {}
    for name in names:
        original, candidate = inventories["before"][name], inventories["after"][name]
        original_set, candidate_set = set(original), set(candidate)
        comparison[name] = {
            "before_count": len(original), "after_count": len(candidate),
            "omitted": sorted(original_set - candidate_set),
            "added": sorted(candidate_set - original_set),
            "original_order_preserved": [node for node in candidate if node in original_set] == original,
            "identical": original == candidate,
        }
    original_lanes = {node: lane for lane in ("portable", "live")
                      for node in inventories["before"][lane]}
    candidate_lanes = {node: lane for lane in ("portable", "live")
                       for node in inventories["after"][lane]}
    moved = {node: {"before": lane, "after": candidate_lanes[node]}
             for node, lane in original_lanes.items()
             if node in candidate_lanes and candidate_lanes[node] != lane}
    unexpected = [node for node in comparison["all"]["added"]
                  if not any(node.startswith(module + "::") for module in CI_INFRASTRUCTURE_MODULES)]
    checks = {
        "valid_partitions": all(partition["success"] for partition in partitions.values()),
        "inputs_readable": not read_errors,
        "baseline_nodes_preserved": not any(row["omitted"] for row in comparison.values()),
        "baseline_order_preserved": all(row["original_order_preserved"] for row in comparison.values()),
        "baseline_lanes_preserved": not moved,
        "live_inventory_identical": comparison["live"]["identical"],
        "archive_inventory_identical": comparison["archive"]["identical"],
        "additions_only_ci_infrastructure": not unexpected,
    }
    success = all(checks.values())
    write_json(output.resolve(), {
        "diagnostic_only": True, "success": success, "checks": checks,
        "inputs": inputs, "read_errors": read_errors, "partitions": partitions,
        "comparison": comparison, "moved_nodes": moved, "unexpected_additions": unexpected,
        "allowed_added_modules": CI_INFRASTRUCTURE_MODULES,
    })
    return int(not success)


def benchmark(args: argparse.Namespace) -> int:
    """Run the same two positive nodes; retain failures without retrying them."""
    source, output = args.source.resolve(), args.output.resolve()
    if output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("evidence and measured checkout must be disjoint")
    output.mkdir(parents=True, exist_ok=False)
    os.chdir(source)
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent),
               PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1", GIT_OPTIONAL_LOCKS="0")
    child_only = getattr(args, "child_only", False)
    before = checkout_identity(env)
    write_json(output / "checkout.before.json", before)
    write_json(output / "recipe.json", {
        "diagnostic_only": True, "mode": args.mode, "nodes": args.node or list(NODES),
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, env=env).strip(),
        "status_before": subprocess.check_output(["git", "status", "--porcelain=v1"], text=True, env=env),
        "python": sys.version, "prefix": sys.prefix, "source": str(source),
        "repetitions": args.repetitions, "cache_policy": "No cache clearing; record first/repeat only.",
        "instrumentation_overhead": args.mode != "ordinary",
        "instrument_children_only": child_only,
    })
    expected = args.node or list(NODES)
    codes = []
    original_codes = []
    collection_ok = True
    if args.focused:
        directory = output / "collection"
        directory.mkdir()
        collection_env = dict(env, ARIADNA_CI_REPORT_DIR=str(directory / "pytest"))
        command = [sys.executable, "-B", "-m", "pytest", "-p", "ci_report", "--offline",
                   "--collect-only", "-q", *expected]
        code = supervise(command, directory, collection_env, args.timeout_s)
        try:
            expected = collection_inventory(directory, expected) if code == 0 else []
        except (FileNotFoundError, json.JSONDecodeError, ValueError) as error:
            write_json(directory / "inventory-error.json", {"error": str(error)})
            expected = []
        collection_ok = code == 0 and bool(expected)
        write_json(directory / "expected-nodeids.json", expected)
        if not collection_ok:
            codes.append(code or 1)
    for index in range(args.repetitions if collection_ok else 0):
        directory = output / f"pass-{index + 1:02d}"
        directory.mkdir()
        child_env = dict(env, ARIADNA_CI_REPORT_DIR=str(directory / "pytest"),
                         ARIADNA_PERFORMANCE_DIR=str(directory / "profiles"),
                         ARIADNA_PERFORMANCE_MODE=args.mode,
                         ARIADNA_PERFORMANCE_CHILD_ONLY="1" if child_only else "0")
        command = [sys.executable, "-B", "-m", "pytest", "-p", "ci_report", "--offline",
                   "-vv", "--tb=short", "-rA", "--junitxml=" + str(directory / "junit.xml")]
        if args.mode in {"counters", "cprofile"}:
            command += ["-p", "ci_performance"]
        command += expected
        if args.mode == "syscalls":
            command = ["strace", "-f", "-qq", "-c", "-e", "trace=%file,read,write,getdents64",
                       "-o", str(directory / "strace-summary.txt"), *command]
        code = supervise(command, directory, child_env, args.timeout_s)
        original_codes.append(code)
        assessment = assess_pilot(directory, expected)
        write_json(directory / "assessment.json", assessment)
        codes.append(code or int(not assessment["success"]))
    after = checkout_identity(env)
    write_json(output / "checkout.after.json", after)
    write_json(output / "result.json", {"diagnostic_only": True, "returncodes": codes,
                                       "original_process_returncodes": original_codes,
                                       "all_passed": all(code == 0 for code in codes) and before == after,
                                       "git_metadata_unchanged": before == after,
                                       "focused_collection_succeeded": collection_ok if args.focused else None,
                                       "identity_scope": "HEAD/status/full index and untracked inventories; ignored files not hashed",
                                       "full_lane_qualified": False})
    return next((code for code in codes if code), int(before != after))


def child(args: argparse.Namespace) -> None:
    """Profile a fresh actual entry, preserving its original launcher and argv."""
    probe = Probe(args.output, args.mode)
    probe.start()
    install_child_observer(args.output.parent, args.mode)
    command = args.entry[1:] if args.entry[:1] == ["--"] else args.entry
    try:
        option, entry, *arguments = command
        if option == "-m":
            sys.argv = [entry, *arguments]
            runpy.run_module(entry, run_name="__main__", alter_sys=True)
        elif option == "-c":
            sys.argv = ["-c", *arguments]
            exec(compile(entry, "<string>", "exec"), {"__name__": "__main__"})
        else:
            raise ValueError("expected original -m or -c cold entry")
    finally:
        probe.stop()


def main() -> int:
    """Choose ordinary observation or an explicitly instrumented diagnostic."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    compare = sub.add_parser("compare-collections")
    compare.add_argument("--before", type=Path, required=True)
    compare.add_argument("--after", type=Path, required=True)
    compare.add_argument("--output", type=Path, required=True)
    run = sub.add_parser("run")
    run.add_argument("--source", type=Path, required=True)
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--mode", choices=["ordinary", "counters", "cprofile", "syscalls"], required=True)
    run.add_argument("--repetitions", type=int, choices=range(1, 4), default=2)
    run.add_argument("--timeout-s", type=float, default=900.)
    run.add_argument("--node", action="append")
    run.add_argument("--child-only", action="store_true",
                     help="Instrument only approved cold children, leaving pytest fixtures unprofiled")
    run.set_defaults(focused=False)
    focus = sub.add_parser("focused")
    focus.add_argument("--source", type=Path, required=True)
    focus.add_argument("--output", type=Path, required=True)
    focus.add_argument("--timeout-s", type=float, default=3600.)
    focus.set_defaults(mode="ordinary", repetitions=1, node=list(FOCUSED_MODULES), focused=True)
    cold = sub.add_parser("child")
    cold.add_argument("--output", type=Path, required=True)
    cold.add_argument("--mode", choices=["counters", "cprofile"], required=True)
    cold.add_argument("entry", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.operation == "compare-collections":
        return compare_collections(args.before, args.after, args.output)
    if args.operation == "child":
        child(args)
        return 0
    if args.timeout_s <= 0:
        parser.error("--timeout-s must be positive")
    return benchmark(args)


if __name__ == "__main__":
    def interrupt(signum: int, frame: FrameType | None) -> None:
        raise KeyboardInterrupt

    # Keep the original child semantics: the real supervisor installs its
    # forwarding handlers, while a worker must terminate by the actual signal.
    if sys.argv[1:2] != ["child"]:
        signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())

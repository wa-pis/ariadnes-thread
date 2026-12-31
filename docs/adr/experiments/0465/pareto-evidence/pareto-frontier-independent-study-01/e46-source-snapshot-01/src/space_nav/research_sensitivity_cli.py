"""Private E22 entry: one cold worker, retained artifacts and an offline audit.

Use ``python -I -B -m space_nav.research_sensitivity_cli --help``. A supplied
factory replaces only the evaluator/data seam; it never certifies real physics.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from hashlib import sha256
import importlib.util
import json
import math
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import time
import zipfile
from typing import Any

LIMITS = {"prepare": 120.0, "physical": 1200.0, "native": 1320.0,
          "audit": 60.0, "total": 1800.0}
MODULE = "space_nav.research_sensitivity_cli"
NATIVE = Path(__file__).with_name("research_sensitivity_native.py")


def _bytes(value: object) -> bytes:
    return (json.dumps(value, allow_nan=False, sort_keys=True) + "\n").encode()


def _digest(path: Path | zipfile.Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON field: {key}")
        out[key] = value
    return out


def _read(path: Path | zipfile.Path) -> dict[str, Any]:
    value = json.loads(path.read_bytes(), object_pairs_hook=_unique)
    if not isinstance(value, dict):
        raise ValueError(f"{path.name}: JSON object required")
    _bytes(value)  # Reject nonfinite JSON, including overflowed exponents.
    return value


def _write(path: Path, value: object) -> None:
    with path.open("xb") as stream:
        stream.write(_bytes(value))
        stream.flush()
        os.fsync(stream.fileno())


def _check(deadline: float) -> None:
    if time.monotonic() >= deadline:
        raise TimeoutError("original phase deadline exhausted")


def _verify_sources(request: dict[str, Any]) -> None:
    for filename, pin in request["source_sha256"].items():
        if _digest(Path(filename)) != pin:
            raise ValueError(f"source changed: {filename}")
    if _digest(Path(request["evaluator"])) != request["evaluator_sha256"]:
        raise ValueError("evaluator changed")
    if sha256(_bytes(request["inputs"])).hexdigest() != request["input_sha256"]:
        raise ValueError("input identity changed")


def _factory(path: Path) -> Any:
    # The same isolated loader is used for the maintained native factory and fixtures.
    spec = importlib.util.spec_from_file_location("space_nav._e22_evaluator", path)
    if spec is None or spec.loader is None:
        raise ValueError("evaluator loader unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.prepare


class _Logs:
    """Use the existing process-group watchdog with durable untruncated logs."""

    def write(self, path: Path, data: bytes) -> None:
        with path.open("ab") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())



def _watch_worker(command: Sequence[str], output: Path, errors: Path,
                  deadline_s: float, evidence: _Logs, *,
                  deadline_provider: Callable[[], float] | None = None) -> dict[str, Any]:
    # The historical watcher is hash-pinned. Keep its process-group cleanup here,
    # with a changing phase deadline and polling even after both pipes close.
    def remaining() -> float:
        cap = min(deadline_s, deadline_provider()) if deadline_provider else deadline_s
        _check(cap)
        return max(0.0, cap - time.monotonic())

    remaining()
    began = time.monotonic()
    previous_handler = signal.getsignal(signal.SIGALRM)
    pending_alarm: tuple[int, Any] | None = None

    def defer_alarm(signum: int, frame: Any) -> None:
        nonlocal pending_alarm
        pending_alarm = (signum, frame)

    def deliver_alarm() -> None:
        nonlocal pending_alarm
        alarm, pending_alarm = pending_alarm, None
        if alarm is not None:
            if callable(previous_handler):
                previous_handler(*alarm)
            elif previous_handler == signal.SIG_DFL:
                signal.raise_signal(signal.SIGALRM)

    # Python can deliver a handler via another thread despite this thread's mask.
    # Defer the handler itself until the child belongs to a cleanup scope.
    signal.signal(signal.SIGALRM, defer_alarm)
    try:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, start_new_session=True)
        try:
            signal.signal(signal.SIGALRM, previous_handler)
            deliver_alarm()
            assert process.stdout is not None and process.stderr is not None
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ, output)
                selector.register(process.stderr, selectors.EVENT_READ, errors)
                while selector.get_map() or process.poll() is None:
                    for key, _ in selector.select(min(0.05, remaining())):
                        data = os.read(key.fileobj.fileno(), 8192)
                        if data:
                            evidence.write(key.data, data)
                        else:
                            selector.unregister(key.fileobj)
                remaining()
            return {"exit_code": process.returncode, "elapsed_s": time.monotonic() - began}
        finally:
            signal.signal(signal.SIGALRM, defer_alarm)
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            finally:
                try:
                    process.wait(timeout=1.0)
                finally:
                    process.stdout.close()
                    process.stderr.close()
    finally:
        signal.signal(signal.SIGALRM, previous_handler)
        # Preserve an existing failure; callers independently retain late vetoes.
        if sys.exc_info()[0] is None:
            deliver_alarm()


def _clock_marker(path: Path, value: dict[str, float]) -> None:
    pending = path.with_suffix('.pending')
    _write(pending, value)
    try:
        os.link(pending, path)  # Atomic, exclusive publication after fsync.
    finally:
        pending.unlink()


def _worker(directory: Path) -> int:
    from .research_sensitivity import build_plan, collect

    request = _read(directory / "request.json")
    began = request["campaign_start_s"]
    limits = request["limits"]
    deadline = min(began + limits["prepare"], began + limits["total"])
    stage = "preparation"
    try:
        _check(deadline)
        _verify_sources(request)
        plan = build_plan(request["inputs"])
        prepare = _factory(Path(request["evaluator"]))
        evaluate = prepare(request["inputs"], deadline)
        _check(deadline)
        started = time.monotonic()
        _clock_marker(directory / "collection-start.json", {"start_s": started})
        stage = "collection"

        def persist(state: dict[str, Any]) -> None:
            rows = state.get("rows", [])
            event = {k: state.get(k) for k in ("status", "first_error", "objective_calls",
                                              "attempted_arcs", "completed_arcs", "timing")}
            event["last_row"] = rows[-1] if rows else None
            event["observed_s"] = time.monotonic()
            with (directory / "progress.jsonl").open("ab") as stream:
                stream.write(_bytes(event))
                stream.flush()
                os.fsync(stream.fileno())
            _check(min(started + limits["physical"], began + limits["total"]))

        def bounded_evaluate(row: dict[str, Any], deadline: float) -> None:
            cap = min(deadline, started + limits["physical"], began + limits["native"],
                      began + limits["total"])
            _check(cap)
            evaluate(row, cap)
            _check(cap)

        raw = collect(request["inputs"], plan, bounded_evaluate, persist,
                      campaign_start_s=began, collection_start_s=started)
        _check(min(started + limits["physical"], began + limits["total"]))
        _clock_marker(directory / "collection-end.json", {"end_s": time.monotonic()})
        _verify_sources(request)
        _write(directory / "raw.json", raw)
        completion = {"schema": "ariadna-e22-worker-completion-v1",
                      "request_sha256": _digest(directory / "request.json"),
                      "raw_sha256": _digest(directory / "raw.json"),
                      "campaign_start_s": began, "collection_start_s": started,
                      "finished_s": time.monotonic(), "status": raw["status"]}
        _write(directory / "worker-completion.json", completion)
        _check(min(began + limits["native"], began + limits["total"]))
        return 0 if raw["status"] == "complete-comparison-only" else 2
    except Exception as exc:  # Process boundary: retain the first failure, never substitute data.
        _write(directory / "worker-error.json", {"stage": stage,
               "first_error": f"{type(exc).__name__}: {exc}", "observed_s": time.monotonic()})
        raise


def _limits(overrides: dict[str, float] | None) -> dict[str, float]:
    result = dict(LIMITS)
    for key, value in (overrides or {}).items():
        if (key not in result or type(value) not in (int, float)
                or not math.isfinite(value) or not 0 < value <= result[key]):
            raise ValueError("limits can only shorten the declared E22 caps")
        result[key] = float(value)
    return result


def run(inputs: dict[str, Any], directory: Path, *, evaluator: Path = NATIVE,
        authorize_native: bool = False,
        limits: dict[str, float] | None = None) -> dict[str, Any]:
    """Run one immutable episode; do not retry an existing output namespace."""
    began = time.monotonic()
    evaluator, directory = evaluator.resolve(), directory.resolve()
    selected_limits = _limits(limits)
    if evaluator == NATIVE.resolve() and not authorize_native:
        raise ValueError("E22.3 native execution requires explicit authorization")
    sources = {str(p.resolve()): _digest(p) for p in Path(__file__).parent.glob("*.py")}
    request = {"schema": "ariadna-e22-request-v1", "inputs": inputs,
               "input_sha256": sha256(_bytes(inputs)).hexdigest(),
               "source_sha256": sources, "evaluator": str(evaluator),
               "evaluator_sha256": _digest(evaluator), "limits": selected_limits,
               "campaign_start_s": began,
               "evaluator_kind": "native" if evaluator == NATIVE.resolve() else "injected",
               "native_authorized": authorize_native and evaluator == NATIVE.resolve()}
    directory.mkdir(parents=False, exist_ok=False)
    _write(directory / "request.json", request)
    _write(directory / "claim.json", {"request_sha256": _digest(directory / "request.json"),
                                      "consumed_s": time.monotonic()})
    command = [sys.executable, "-I", "-B", "-m", MODULE, "_worker", str(directory)]
    error = None
    observation: dict[str, Any] = {"exit_code": None}
    def phase_deadline() -> float:
        marker = directory / "collection-start.json"
        if marker.exists():
            at = _read(marker)["start_s"]
            if type(at) not in (int, float) or not math.isfinite(at) or not began <= at <= time.monotonic():
                raise ValueError("invalid collection clock")
            cap = min(began + selected_limits["native"], began + selected_limits["total"])
            if not (directory / "collection-end.json").exists():
                cap = min(cap, at + selected_limits["physical"])
            return cap
        return min(began + selected_limits["prepare"], began + selected_limits["native"],
                   began + selected_limits["total"])

    try:
        observation = _watch_worker(command, directory / "stdout.log", directory / "stderr.log",
                                    min(began + selected_limits["native"],
                                        began + selected_limits["total"]), _Logs(),
                                    deadline_provider=phase_deadline)
    except Exception as exc:  # Watchdog boundary: preserve timeout/process failures.
        error = f"{type(exc).__name__}: {exc}"
    for name in ("stdout.log", "stderr.log"):
        (directory / name).touch(exist_ok=True)
    receipt = {"schema": "ariadna-e22-parent-v1", "request_sha256": _digest(directory / "request.json"),
               "exit_code": observation.get("exit_code"), "first_error": error,
               "campaign_start_s": began, "finished_s": time.monotonic(),
               "stdout_sha256": _digest(directory / "stdout.log"),
               "stderr_sha256": _digest(directory / "stderr.log"),
               "process_succeeded": observation.get("exit_code") == 0 and error is None,
               "raw_sha256": _digest(directory / "raw.json") if (directory / "raw.json").exists() else None}
    try:
        _write(directory / "parent.json", receipt)
    except OSError as exc:
        # A complete worker artifact remains independently auditable. Preserve the
        # original parent failure and any existing file instead of overwriting it.
        receipt["process_succeeded"] = False
        receipt["finalization_error"] = f"parent finalization: {type(exc).__name__}: {exc}"
        receipt["first_error"] = receipt["first_error"] or receipt["finalization_error"]
        _write(directory / "parent-error.json", receipt)
    if time.monotonic() >= phase_deadline():
        _write(directory / "parent-late.json", {"observed_s": time.monotonic()})
        raise TimeoutError("parent returned after its original deadline")
    return receipt


def _admit_saved(directory: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    _verify_sources(_read(directory / "request.json"))
    return _admit_receipts(directory)


def _admit_receipts(directory: Path | zipfile.Path) -> tuple[dict[str, Any], dict[str, Any]]:
    # Archive admission authenticates original source bytes separately from current code.
    request = _read(directory / "request.json")
    if request.get("schema") != "ariadna-e22-request-v1":
        raise ValueError("E22 request required")
    if (directory / "parent-late.json").exists():
        raise ValueError("late parent cannot admit a complete artifact")
    request_pin = _digest(directory / "request.json")
    if _read(directory / "claim.json")["request_sha256"] != request_pin:
        raise ValueError("claim identity changed")
    completion = _read(directory / "worker-completion.json")
    parent_path = directory / ("parent-error.json" if (directory / "parent-error.json").exists() else "parent.json")
    parent = _read(parent_path)
    raw_pin = _digest(directory / "raw.json")
    if (completion["schema"] != "ariadna-e22-worker-completion-v1"
            or completion["status"] != "complete-comparison-only"
            or parent["schema"] != "ariadna-e22-parent-v1"
            or completion["request_sha256"] != request_pin or parent["request_sha256"] != request_pin
            or completion["raw_sha256"] != raw_pin or parent["raw_sha256"] != raw_pin):
        raise ValueError("complete artifact/receipt identity required")
    if (parent["stdout_sha256"] != _digest(directory / "stdout.log")
            or parent["stderr_sha256"] != _digest(directory / "stderr.log")):
        raise ValueError("retained process logs changed")
    recovered = parent_path.name == "parent-error.json"
    succeeded = parent["process_succeeded"]
    finalization = parent.get("finalization_error")
    first_error = parent.get("first_error")
    if (type(succeeded) is not bool
            or (recovered and (succeeded or not isinstance(first_error, str) or not first_error
                              or not isinstance(finalization, str) or not finalization))
            or (not recovered and (not succeeded or first_error is not None or finalization is not None))):
        raise ValueError("inconsistent original process classification")
    if ((directory / "worker-error.json").exists()
            or type(parent["exit_code"]) is not int or parent["exit_code"] != 0):
        raise ValueError("worker failure is not an administrative post-save failure")
    began = request["campaign_start_s"]
    start = completion["collection_start_s"]
    end = completion["finished_s"]
    final = parent["finished_s"]
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in (began, start, end, final)):
        raise ValueError("finite original timing evidence required")
    caps = _limits(request["limits"])
    if (not began <= start <= end <= final or completion["campaign_start_s"] != began
            or parent["campaign_start_s"] != began or start - began >= caps["prepare"]
            or final - began >= caps["native"] or final - began >= caps["total"]):
        raise ValueError("late or inconsistent original phase timing")
    raw = _read(directory / "raw.json")
    if _bytes(raw["inputs"]) != _bytes(request["inputs"]) or raw["timing"]["campaign_start_s"] != began:
        raise ValueError("raw input/clock identity changed")
    if (raw["timing"]["collection_start_s"] != start
            or raw["timing"]["collection_end_s"] > end
            or raw["timing"]["collection_end_s"] - start >= caps["physical"]):
        raise ValueError("shared physical clock changed or exhausted")
    return raw, parent


def _audit_worker(directory: Path, deadline: float) -> int:
    from .research_sensitivity_audit import audit_result

    _check(deadline)
    raw, parent = _admit_saved(directory)
    report = audit_result(raw)
    report["process_succeeded"] = parent["process_succeeded"]
    report["recovered_artifact"] = not parent["process_succeeded"]
    _check(deadline)
    _write(directory / "audit.json", report)
    _check(deadline)
    return 0


def audit(directory: Path) -> dict[str, Any]:
    """Audit complete retained data once, including eligible parent-save failures."""
    directory = directory.resolve()
    request = _read(directory / "request.json")
    start = time.monotonic()
    caps = _limits(request["limits"])
    deadline = min(start + caps["audit"], request["campaign_start_s"] + caps["total"])
    _check(deadline)
    _write(directory / "audit-claim.json", {"request_sha256": _digest(directory / "request.json"),
                                            "start_s": start, "deadline_s": deadline})
    command = [sys.executable, "-I", "-B", "-m", MODULE, "_audit-worker",
               str(directory), repr(deadline)]
    return _supervise_audit(directory, command, start, deadline)


def _supervise_audit(directory: Path, command: Sequence[str], start: float,
                     deadline: float) -> dict[str, Any]:
    error = None
    observation: dict[str, Any] = {"exit_code": None}
    try:
        observation = _watch_worker(command, directory / "audit.stdout.log",
                                    directory / "audit.stderr.log", deadline, _Logs())
        _check(deadline)
        if observation["exit_code"] != 0:
            raise ValueError("independent audit worker failed; see retained stderr")
        report = _read(directory / "audit.json")
        if report["status"] != "passed-comparison-evidence-only":
            raise ValueError("independent audit did not accept evidence")
        _check(deadline)
    except Exception as exc:  # Offline process boundary: never promote failure.
        error = f"{type(exc).__name__}: {exc}"
    result = {"schema": "ariadna-e22-audit-completion-v1", "exit_code": observation.get("exit_code"),
              "start_s": start, "finished_s": time.monotonic(), "deadline_s": deadline,
              "first_error": error, "passed": error is None,
              "audit_sha256": _digest(directory / "audit.json") if (directory / "audit.json").exists() else None}
    _write(directory / "audit-completion.json", result)
    if time.monotonic() >= deadline:
        _write(directory / "audit-late.json", {"observed_s": time.monotonic()})
        raise TimeoutError("audit returned after its original deadline")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run")
    run_parser.add_argument("inputs", type=Path)
    run_parser.add_argument("output", type=Path)
    run_parser.add_argument("--evaluator", type=Path, default=NATIVE)
    run_parser.add_argument("--authorize-native", action="store_true")
    audit_parser = commands.add_parser("audit")
    audit_parser.add_argument("output", type=Path)
    archive_parser = commands.add_parser("audit-archive")
    archive_parser.add_argument("capsule", type=Path)
    archive_parser.add_argument("sha256")
    archive_parser.add_argument("output", type=Path)
    archive_worker = commands.add_parser("_archive-audit-worker")
    archive_worker.add_argument("output", type=Path)
    derived_parser = commands.add_parser("derive-archive")
    derived_parser.add_argument("capsule", type=Path)
    derived_parser.add_argument("sha256")
    derived_parser.add_argument("failed_capsule", type=Path)
    derived_parser.add_argument("failed_sha256")
    derived_parser.add_argument("output", type=Path)
    derived_audit = commands.add_parser("audit-derived")
    derived_audit.add_argument("output", type=Path)
    prepare_parser = commands.add_parser("prepare-retained")
    prepare_parser.add_argument("capsule", type=Path)
    prepare_parser.add_argument("sha256")
    prepare_parser.add_argument("repository", type=Path)
    prepare_parser.add_argument("output", type=Path)
    prepare_parser.add_argument("--authorize-native", action="store_true")
    worker_parser = commands.add_parser("_worker")
    worker_parser.add_argument("output", type=Path)
    worker_audit = commands.add_parser("_audit-worker")
    worker_audit.add_argument("output", type=Path)
    worker_audit.add_argument("deadline", type=float)
    args = parser.parse_args(argv)
    try:
        if args.command == "derive-archive":
            from .research_sensitivity_derived import derive_worker
            return derive_worker(args.capsule, args.sha256, args.failed_capsule,
                                 args.failed_sha256, args.output)
        if args.command == "audit-derived":
            from .research_sensitivity_derived import audit_worker
            return audit_worker(args.output)
        if args.command == "_worker":
            return _worker(args.output)
        if args.command == "_audit-worker":
            return _audit_worker(args.output, args.deadline)
        if args.command == "_archive-audit-worker":
            from .research_sensitivity_archive import audit_worker
            return audit_worker(args.output)
        if args.command == "audit-archive":
            from .research_sensitivity_archive import audit_archive
            result = audit_archive(args.capsule, args.sha256, args.output)
            print(json.dumps(result, sort_keys=True, allow_nan=False))
            return 0 if result["passed"] else 2
        if args.command == "prepare-retained":
            if not args.authorize_native:
                raise ValueError("retained real campaign preparation requires explicit authorization")
            from .research_sensitivity_native import load_retained_inputs
            _write(args.output, load_retained_inputs(args.capsule, args.sha256, args.repository))
            return 0
        result = (audit(args.output) if args.command == "audit" else
                  run(_read(args.inputs), args.output, evaluator=args.evaluator,
                      authorize_native=args.authorize_native))
        print(json.dumps(result, sort_keys=True, allow_nan=False))
        return 0 if result.get("passed", result.get("process_succeeded", False)) else 2
    except (ValueError, OSError, TimeoutError, KeyError) as exc:
        print(f"E22: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

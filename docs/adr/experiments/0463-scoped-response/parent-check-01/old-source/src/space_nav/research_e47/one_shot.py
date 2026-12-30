"""Explicit one-shot launchd observer, with no scheduler or restart."""

import argparse
import hashlib
import json
from types import FrameType
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from space_nav.research_e47 import owner  # noqa: E402
from space_nav.research_e41.continuation_recovery import durable_write  # noqa: E402

SCHEMA: str = "ariadna-manual-one-shot-plan-v1"


def encode(value: object) -> bytes:
    """Use the project's canonical JSON representation."""
    return owner.encode(value)


def digest(path: Path | str) -> str:
    """Hash exact retained bytes."""
    return owner.file_sha256(Path(path))


def publish(path: Path, value: object) -> None:
    """Publish one exclusive, durable project receipt."""
    durable_write(path, value)


def observe(planpath: Path) -> int:
    """Observe one manually launched worker and retain its raw exit status."""
    planpath = Path(planpath).resolve(strict=True)
    raw = planpath.read_bytes()
    plan: owner.Record = owner.plan(json.loads(raw))
    planpin = hashlib.sha256(raw).hexdigest()
    if encode(plan) != raw or plan["schema"] != SCHEMA:
        raise ValueError("noncanonical plan")
    out = Path(plan["output"])
    me = owner.identity(os.getpid())
    if me["ppid"] != 1:
        raise ValueError("observer not launchd-owned")
    target = "gui/" + str(os.getuid()) + "/" + plan["label"]
    probe = subprocess.run(["/bin/launchctl", "print", target], capture_output=True)
    if probe.returncode:
        raise ValueError("launchd job missing")
    publish(
        out / "observer-start.json",
        {
            "schema": SCHEMA,
            "plan_sha256": planpin,
            "helper_sha256": digest(__file__),
            "identity": me,
            "argv": sys.argv,
            "launchctl_target": target,
            "launchctl_print": probe.stdout.decode(),
            "time_ns": time.time_ns(),
            "monotonic_ns": time.monotonic_ns(),
        },
    )
    argv = plan["argv"]
    if "space_nav.research_e47.native_entry" in argv:
        confirmation = Path(argv[argv.index("--confirmation") + 1])
        argv = owner.native_argv(plan, planpath, planpin, digest(confirmation))
    cancelled: list[int] = []

    def request_cancel(signum: int, _frame: FrameType | None) -> None:
        cancelled.append(signum)

    signal.signal(signal.SIGTERM, request_cancel)
    signal.signal(signal.SIGINT, request_cancel)
    with (
        (out / "worker.stdout").open("xb") as stdout,
        (out / "worker.stderr").open("xb") as stderr,
    ):
        child = subprocess.Popen(
            argv,
            cwd=plan["cwd"],
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            start_new_session=False,
            env=dict(os.environ, ARIADNA_ONE_SHOT_PLAN=str(planpath)),
        )
        publish(
            out / "worker-spawn.json",
            {
                "worker_pid": child.pid,
                "observer_identity": me,
                "plan_sha256": planpin,
                "argv": argv,
                "time_ns": time.time_ns(),
            },
        )
        while True:
            waited, status, usage = os.wait4(child.pid, os.WNOHANG)
            if waited:
                break
            if cancelled:
                publish(
                    out / "cancel-request.json",
                    {
                        "signals": cancelled,
                        "worker_pid": child.pid,
                        "time_ns": time.time_ns(),
                    },
                )
                try:
                    os.kill(child.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                waited, status, usage = os.wait4(child.pid, 0)
                break
            time.sleep(0.05)
        child.returncode = os.waitstatus_to_exitcode(status)
        for stream in (stdout, stderr):
            stream.flush()
            os.fsync(stream.fileno())
    publish(
        out / "observer-exit.json",
        {
            "observer_identity": me,
            "worker_pid": child.pid,
            "raw_wait_status": status,
            "returncode": child.returncode,
            "user_cpu_s": usage.ru_utime,
            "system_cpu_s": usage.ru_stime,
            "max_rss_bytes": usage.ru_maxrss,
            "time_ns": time.time_ns(),
            "monotonic_ns": time.monotonic_ns(),
            "worker_stdout_sha256": digest(out / "worker.stdout"),
            "worker_stderr_sha256": digest(out / "worker.stderr"),
        },
    )
    return 0 if child.returncode == 0 else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    raise SystemExit(observe(parser.parse_args().plan))

"""Pinned, finite LaunchServices registration owner; no scheduler or full timeout."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
import ctypes
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shlex
import signal
import subprocess
import sys
import time
from types import FrameType
from typing import Any, TypeVar

sys.dont_write_bytecode = True
type Record = dict[str, Any]
type Descriptor = dict[str, str]
T = TypeVar("T")

ROOT: Path = Path(__file__).resolve().parent
REPO: Path = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from space_nav.research_e47 import owner  # noqa: E402 - bind this checkout's helper

SCHEMA: str = "ariadna-finite-full-owner-intent-v1"
HELPER: Path = REPO / "src/space_nav/research_e47/one_shot.py"
APP: Path = ROOT / "ProductionOwner.app"
NATIVE: Path = APP / "Contents/MacOS/ProductionOwner"
CLAIMS: Path = Path("/Users/agrudin/ariadna/e46-state/claims")
MAKE: list[str] = [
    "make",
    "CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda",
    "ENV=space-nav",
    "check",
]
PACKAGES: dict[str, str] = {
    "python": "3.12.14",
    "tudatpy": "1.0.0",
    "tudat-resources": "2.4",
    "spiceypy": "8.2.0",
    "numpy": "1.26.4",
    "scipy": "1.17.1",
}


def responsible(pid: int) -> int:
    """Read responsibility only when native admission actually needs it."""
    require(sys.platform == "darwin", "native ownership requires macOS")
    probe: Any = ctypes.CDLL(None).responsibility_get_pid_responsible_for_pid
    probe.argtypes = [ctypes.c_int]
    probe.restype = ctypes.c_int
    return int(probe(pid))


def configure_installation(path: Path | str) -> None:
    global ROOT, APP, NATIVE
    ROOT = Path(path).resolve(strict=True)
    APP = ROOT / "ProductionOwner.app"
    NATIVE = APP / "Contents/MacOS/ProductionOwner"


def require(value: object, message: str) -> None:
    if not value:
        raise ValueError(message)


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode(
        "ascii"
    )


def digest(value: object) -> str:
    return hashlib.sha256(encode(value)).hexdigest()


def read(path: Path | str) -> Any:
    return json.loads(Path(path).read_bytes())


def filepin(path: Path | str) -> Descriptor:
    return {
        "path": str(Path(path).resolve(strict=True)),
        "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
    }


def verify(pin: Descriptor) -> Path:
    path = Path(pin["path"])
    require(
        path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)),
        "symlink or relative pinned input",
    )
    require(filepin(path) == pin, "pinned bytes changed: " + str(path))
    return path


def put(path: Path | str, value: object) -> None:
    path = Path(path)
    with path.open("xb") as h:
        h.write(encode(value))
        h.flush()
        os.fsync(h.fileno())
    descriptor = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def identity(pid: int) -> Record:
    return owner.identity(pid)


def same(expected: Record) -> bool:
    try:
        return identity(expected["pid"]) == expected
    except (ValueError, OSError):
        return False


def owned_child_after_exec(expected: Record) -> Record:
    """Authenticate a direct child's birth while allowing its own exec transition."""
    current = identity(expected["pid"])
    require(
        all(
            current[key] == expected[key]
            for key in ("pid", "ppid", "birth", "coalitions")
        )
        and current["ppid"] == os.getpid(),
        "workload direct-child birth or ownership changed",
    )
    return current


def sources() -> dict[str, str]:
    return {
        str(p.relative_to(REPO)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((REPO / "src/space_nav").rglob("*.py"))
    }


def scientific_runtime() -> Record:
    packages = {}
    for package, version in PACKAGES.items():
        records = sorted(
            (Path(sys.prefix) / "conda-meta").glob(f"{package}-{version}-*.json")
        )
        require(len(records) == 1, "unique Conda record missing: " + package)
        packages[package] = {
            "build": records[0].stem,
            "sha256": filepin(records[0])["sha256"],
        }
    return {
        "id": "CPython 3.12.14 (darwin; arm64)",
        "packages": packages,
        "python_sha256": filepin(Path(sys.executable))["sha256"],
    }


def git(*args: str) -> bytes:
    return subprocess.check_output(
        ["git", "-C", str(REPO), *args], env=dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    )


def snapshot(intent: Record) -> Record:
    names = sorted(
        set(
            git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
            .decode()
            .split("\0")
        )
        - {""}
    )
    git_index_path = Path(git("rev-parse", "--git-path", "index").decode().strip())
    if not git_index_path.is_absolute():
        git_index_path = REPO / git_index_path
    out = Path(intent["output"])
    external = {
        **intent["pins"],
        "intent": filepin(out / "intent.json"),
        "plan": filepin(out / "supervisor/plan.json"),
        "job": filepin(out / "supervisor/job.plist"),
        "power_job": filepin(out / "power/job.plist"),
        "release": filepin(out / "release.json"),
        "live_admission": filepin(out / "live-admission.json"),
    }
    if intent["diagnostic_evidence"]:
        external["diagnostic_evidence"] = intent["diagnostic_evidence"]
    if intent.get("component_proof"):
        external["component_proof"] = intent["component_proof"]
        proof = read(Path(intent["component_proof"]["path"]))
        descriptors = [
            proof[k] for k in ("template_descriptor", "runtime_descriptor")
        ] + list(proof["cases"].values())
        for descriptor in list(descriptors):
            document = read(Path(descriptor["path"]))
            if isinstance(document, dict):
                descriptors += document.get("artifacts", [])
        for operand_index, descriptor in enumerate(descriptors):
            external["core_operand_" + str(operand_index)] = descriptor
    for name in ("diagnostic.Makefile", "diagnostic_descendant_test.py"):
        if (out / name).exists():
            external[name] = filepin(out / name)
    return {
        "head": git("rev-parse", "HEAD").decode().strip(),
        "owner_runtime": owner.runtime(),
        "scientific_runtime": scientific_runtime(),
        "sources": sources(),
        "external_pins": {
            key: filepin(Path(pin["path"])) for key, pin in external.items()
        },
        "status_hex": git("status", "--porcelain=v1", "--untracked-files=all").hex(),
        "index_sha256": filepin(git_index_path)["sha256"],
        "semantic_index_hex": git("ls-files", "-s", "-z").hex(),
        "permanent_claims": {
            str(p): {"bytes": p.stat().st_size, "sha256": filepin(p)["sha256"]}
            for p in sorted(CLAIMS.rglob("*"))
            if p.is_file()
        },
        "files": {
            name: {
                "bytes": (REPO / name).stat().st_size,
                "sha256": filepin(REPO / name)["sha256"],
            }
            for name in names
        },
    }


def command(
    out: Path,
    name: str,
    argv: Sequence[str | Path],
    registration: bool = False,
    expected_owner: Record | None = None,
) -> tuple[int, bytes]:
    argv = list(map(str, argv))
    with (
        (out / (name + ".stdout")).open("xb") as stdout,
        (out / (name + ".stderr")).open("xb") as stderr,
    ):
        child = subprocess.Popen(
            argv, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr
        )
        observed = None
        registration_error = None
        if registration:
            try:
                observed = {
                    "identity": identity(child.pid),
                    "responsible_pid": int(responsible(child.pid)),
                }
                require(
                    observed["identity"]["coalitions"] == expected_owner["coalitions"]
                    and observed["responsible_pid"] == expected_owner["pid"],
                    "registration caller is not dedicated owner",
                )
            except (ValueError, OSError) as error:
                registration_error = str(error)
        _, status, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
    receipt = {
        "argv": argv,
        "pid": child.pid,
        "raw_wait_status": status,
        "returncode": child.returncode,
        "time_ns": time.time_ns(),
        "cpu_s": usage.ru_utime + usage.ru_stime,
        "maxrss_bytes": usage.ru_maxrss,
        "registration": observed,
        "registration_error": registration_error,
    }
    put(out / (name + ".process.json"), receipt)
    require(
        registration_error is None,
        "registration identity unavailable: " + str(registration_error),
    )
    return child.returncode, (out / (name + ".stdout")).read_bytes()


def wait(predicate: Callable[[], T], message: str, setup_seconds: float = 20) -> T:
    start = time.monotonic()
    while True:
        result = predicate()
        if result:
            return result
        if time.monotonic() - start > setup_seconds:
            raise TimeoutError(message)
        time.sleep(0.05)


def evidence(path: Path | str) -> Record:
    """Cold replay of this exact reusable wrapper's finite diagnostics."""
    document = read(path)
    require(
        document["schema"] == "ariadna-production-owner-diagnostic-evidence-v1",
        "wrong diagnostic evidence",
    )
    require(
        document["implementation"] == implementation_pins(),
        "diagnostic implementation bytes differ",
    )
    for case in ("boundary", "explicit_cancel", "descendant_cancel"):
        pin = document["cases"][case]
        report = read(verify(pin))
        require(report["case"] == case, "diagnostic case identity differs")
        for item in report["artifacts"]:
            verify(item)
        require(
            all(diagnostic_case(report).values()),
            "diagnostic cold replay failed: " + case,
        )
    return document


def implementation_pins() -> dict[str, Descriptor]:
    return {
        "controller": filepin(Path(__file__)),
        "native_binary": filepin(NATIVE),
        "native_source": filepin(ROOT / "ProductionOwner.m"),
        "native_info": filepin(APP / "Contents/Info.plist"),
        "native_signature": filepin(APP / "Contents/_CodeSignature/CodeResources"),
        "helper": filepin(HELPER),
        "identity_module": filepin(REPO / "src/space_nav/research_e47/owner.py"),
        "synthetic": filepin(ROOT / "synthetic-work.py"),
        "python": filepin(Path(sys.executable).resolve()),
    }


def component_proof(path: Path | str, current_sources: dict[str, str]) -> Descriptor:
    descriptor = filepin(Path(path).resolve(strict=True))
    proof = owner.qualification(REPO, descriptor, current_sources)
    require(
        proof["scope"]["interactive_app_identity"]["executable"] == str(NATIVE)
        and proof["scope"]["interactive_app_executable_sha256"]
        == filepin(NATIVE)["sha256"],
        "five-case component proof names another registration owner executable",
    )
    return descriptor


def diagnostic_case(report: Record) -> dict[str, bool]:
    """Recompute the finite evidence contract from raw operands, not a PASS flag."""
    intent_path = verify(report["intent"])
    intent = read(intent_path)
    out = Path(intent["output"])
    require(
        intent["mode"] == "diagnostic" and intent["pins"] == implementation_pins(),
        "diagnostic operands differ",
    )
    completion = read(out / "owner-completion.json")
    result = read(out / "result.json")
    live = read(out / "live-admission.json")
    checks = {
        "cold_context": audit(str(intent_path), report["intent"]["sha256"])[
            "context_replayed"
        ],
        "cleanup": all(r["print_after"] == 113 for r in completion["cleanup"])
        and not any(completion["final_same_identities"].values())
        and completion["power_assertion_released"],
        "owner_self_responsible": live["native_owner_responsible_pid"]
        == live["native_owner"]["pid"]
        and live["controller_responsible_pid"] == live["native_owner"]["pid"],
        "native_terminal": read(out / "native-owner-terminal.json")[
            "termination_reason"
        ]
        == 1,
        "final_owner_gone": report["final_owner_same_identity_alive"] is False,
    }
    for name in (
        "work-bootstrap",
        "work-kickstart",
        "power-bootstrap",
        "power-kickstart",
    ):
        process = read(out / (name + ".process.json"))
        registration = process["registration"]
        checks[name] = (
            process["raw_wait_status"] == 0
            and process["registration_error"] is None
            and registration["responsible_pid"] == live["native_owner"]["pid"]
            and registration["identity"]["coalitions"]
            == live["native_owner"]["coalitions"]
        )
    if report["case"] in ("explicit_cancel", "descendant_cancel"):
        checks["explicit_cancel_raw"] = (
            completion["cancelled"]
            and not completion["success"]
            and completion["receipt"]["raw_wait_status"] == 15
            and completion["receipt"]["returncode"] == -15
            and result["raw_wait_status"] == 15
            and result["exit_code"] == -15
            and result["cancelled_signals"] == [15]
        )
        checks["explicit_cancel_intent"] = (
            read(out / "cancel.json")["intent_sha256"] == report["intent"]["sha256"]
            and read(out / "cancel-forwarded.json")["observer"]
            == completion["known"]["observer"]
        )
        if report["case"] == "descendant_cancel":
            descendants = report["descendants"]
            checks["actual_conda_ancestor"] = any(
                any(Path(arg).name == "conda" for arg in row["identity"]["argv"])
                for row in descendants
            )
            checks["actual_pytest_leaf"] = any(
                "pytest" in row["identity"]["argv"] for row in descendants
            )
            checks["grandchild_observed"] = any(
                "--grandchild" in row["identity"]["argv"] for row in descendants
            )
            checks["all_pinned_descendants_gone"] = (
                bool(descendants)
                and len(report["final_descendant_same_identity_alive"])
                == len(descendants)
                and not any(report["final_descendant_same_identity_alive"])
            )
    else:
        checks["boundary_normal_raw"] = (
            completion["success"]
            and completion["receipt"]["raw_wait_status"] == 0
            and result["raw_wait_status"] == 0
        )
        rows = read(verify(report["os_log"]))
        requester = intent["requester"]
        control = report["control"]
        process = read(verify(report["cleanup_process"]))
        q = []
        current = {}
        for row in rows:
            m = re.search(
                r"Queried (\d+) attributed services: caller=(.*), coalition=(\d+)",
                row.get("eventMessage", ""),
            )
            if m and int(m[3]) == requester["coalitions"][1]:
                group = {"count": int(m[1]), "caller": m[2], "entries": []}
                q.append(group)
                current[row["threadID"]] = group
            m = re.match(r"\s*\[(\d+)\] => (.*)", row.get("eventMessage", ""))
            if m and row["threadID"] in current:
                current[row["threadID"]]["entries"].append((int(m[1]), m[2]))
        selected = [
            g for g in q if g["caller"] == "lsappinfo[" + str(process["pid"]) + "]"
        ]
        checks["complete_actual_cleanup_selection"] = bool(selected) and all(
            g["count"] == 1
            and g["entries"]
            == [(0, control["target"] + " [" + str(control["observer"]["pid"]) + "]")]
            for g in selected
        )
        checks["actual_control_sigterm"] = any(
            control["label"] in row.get("subsystem", "")
            and "signaled service: Terminated: 15" in row.get("eventMessage", "")
            for row in rows
        )
        checks["actual_control_removal"] = any(
            control["label"] in row.get("subsystem", "")
            and re.search(
                r"removing job: caller\s*=\s*lsappinfo", row.get("eventMessage", "")
            )
            for row in rows
        )
        receipt = read(verify(control["exit_receipt"]))
        checks["control_raw"] = (
            receipt["raw_wait_status"] == 15 and receipt["returncode"] == -15
        )
        frames = [read(verify(p)) for p in report["samples"]]
        counts = [f["heartbeats"] for f in frames]
        checks["sustained_30s"] = (
            frames[-1]["monotonic_ns"] - frames[0]["monotonic_ns"]
        ) / 1e9 >= 30
        checks["interval_progress"] = all(b > a for a, b in zip(counts, counts[1:]))
        checks["exact_birth_survival"] = all(
            all(
                f["same_identities"][name]
                for name in ("native_owner", "observer", "worker", "power")
            )
            for f in frames
        )
    return checks


def load_intent(path: Path | str, pin: str, live: bool = False) -> Record:
    path = Path(path).resolve(strict=True)
    require(filepin(path)["sha256"] == pin, "intent pin changed")
    value = read(path)
    require(
        encode(value) == path.read_bytes() and value["schema"] == SCHEMA,
        "intent encoding or schema changed",
    )
    require(value.get("installation") == str(ROOT), "installation changed")
    require(
        value["mode"] in ("full", "diagnostic") and value["repo"] == str(REPO),
        "unsupported intent scope",
    )
    require(
        value["diagnostic_workload"] in ("synthetic", "make-conda-pytest"),
        "unknown diagnostic workload",
    )
    require(
        value["mode"] != "full" or value["diagnostic_workload"] == "synthetic",
        "full workload cannot be replaced",
    )
    require(
        value["pins"] == implementation_pins()
        and value["runtime"] == owner.runtime()
        and value["scientific_runtime"] == scientific_runtime(),
        "implementation or runtime changed",
    )
    require(
        Path(value["output"]).is_absolute()
        and Path(value["output"]) == Path(path).parent,
        "output must contain intent",
    )
    require(
        re.fullmatch(r"org\.ariadna\.e47\.[A-Za-z0-9_.-]{1,130}", value["label"]),
        "unsafe label",
    )
    require(
        value["requester_executable"]
        == filepin(Path(value["requester"]["executable"])),
        "requester executable changed",
    )
    require(
        value["full_timeout_seconds"] is None
        and value["restart"] is False
        and value["schedule"] is False,
        "timeout/restart/schedule forbidden",
    )
    if value["mode"] == "full":
        require(
            value["sources"] == sources()
            and value["head"] == git("rev-parse", "HEAD").decode().strip(),
            "frozen source/head changed",
        )
        verify(value["diagnostic_evidence"])
        evidence(value["diagnostic_evidence"]["path"])
        verify(value["component_proof"])
        component_proof(value["component_proof"]["path"], value["sources"])
    if live:
        require(same(value["requester"]), "requester birth changed before launch")
    return value


def freeze(args: argparse.Namespace) -> None:
    out = Path(args.output).resolve()
    current = sources()
    if args.mode == "full":
        require(
            args.source_count == len(current) and args.source_sha256 == digest(current),
            "root-selected final source pin differs",
        )
        require(args.evidence is not None, "production diagnostic evidence required")
        evidence(args.evidence)
        require(
            args.component_proof is not None,
            "fresh dedicated-owner five-case component proof required",
        )
        component_proof(args.component_proof, current)
        require(
            args.diagnostic_workload == "synthetic", "full workload cannot be replaced"
        )
    requester = identity(args.requester_pid)
    value = {
        "schema": SCHEMA,
        "mode": args.mode,
        "diagnostic_workload": args.diagnostic_workload,
        "installation": str(ROOT),
        "repo": str(REPO),
        "output": str(out),
        "label": args.label,
        "requester": requester,
        "requester_executable": filepin(Path(requester["executable"])),
        "sources": current,
        "source_count": len(current),
        "source_sha256": digest(current),
        "head": git("rev-parse", "HEAD").decode().strip(),
        "runtime": owner.runtime(),
        "scientific_runtime": scientific_runtime(),
        "pins": implementation_pins(),
        "diagnostic_evidence": filepin(Path(args.evidence)) if args.evidence else None,
        "component_proof": filepin(Path(args.component_proof))
        if args.component_proof
        else None,
        "full_timeout_seconds": None,
        "restart": False,
        "schedule": False,
        "scientific_authority": False,
        "purpose": "full Make qualification only"
        if args.mode == "full"
        else "finite artificial diagnostics only",
    }
    out.mkdir()
    put(out / "intent.json", value)
    print(
        json.dumps(
            {
                "intent": filepin(out / "intent.json"),
                "launch_argv": [
                    "/usr/bin/open",
                    "-n",
                    str(APP),
                    "--args",
                    str(out / "intent.json"),
                    filepin(out / "intent.json")["sha256"],
                ],
            },
            sort_keys=True,
        )
    )


def supervise(path: Path | str, pin: str) -> int:
    intent = load_intent(path, pin)
    out = Path(intent["output"])
    controller = identity(os.getpid())
    app = identity(controller["ppid"])
    require(
        app["executable"] == str(NATIVE)
        and app["ppid"] == 1
        and responsible(app["pid"]) == app["pid"]
        and responsible(controller["pid"]) == app["pid"]
        and controller["coalitions"] == app["coalitions"]
        and all(
            a != b
            for a, b in zip(
                app["coalitions"], intent["requester"]["coalitions"], strict=True
            )
        ),
        "native owner provenance differs",
    )
    require(
        same(intent["requester"]),
        "requester was not observed alive at native admission",
    )
    admission = {
        "schema": "ariadna-finite-owner-live-admission-v1",
        "intent": filepin(Path(path)),
        "requester": intent["requester"],
        "native_owner": app,
        "controller": controller,
        "native_owner_responsible_pid": int(responsible(app["pid"])),
        "controller_responsible_pid": int(responsible(controller["pid"])),
        "implementation": intent["pins"],
        "runtime": owner.runtime(),
        "time_ns": time.time_ns(),
    }
    put(out / "live-admission.json", admission)
    job = out / "supervisor"
    job.mkdir()
    plan_path = job / "plan.json"
    argv = [
        intent["runtime"]["executable"],
        "-IB",
        str(Path(__file__)),
        "worker",
        str(Path(path)),
        pin,
    ]
    plan = owner.plan(
        {
            "schema": owner.PLAN,
            "label": intent["label"] + ".work",
            "uid": os.getuid(),
            "argv": argv,
            "cwd": str(REPO),
            "output": str(job),
            "interactive_app_identity": app,
            "qualification_sha256": digest(
                {"purpose": intent["purpose"], "sources": intent["sources"]}
            ),
            "proposal_sha256": intent["pins"]["controller"]["sha256"],
        }
    )
    put(plan_path, plan)
    with (job / "job.plist").open("xb") as h:
        h.write(plistlib.dumps(owner.plist(plan, HELPER, plan_path)))
        h.flush()
        os.fsync(h.fileno())
    target = "gui/" + str(os.getuid()) + "/" + plan["label"]
    power = out / "power"
    power.mkdir()
    power_target = "gui/" + str(os.getuid()) + "/" + intent["label"] + ".power"
    known = {}
    jobs = [(target, job / "job.plist"), (power_target, power / "job.plist")]
    terminal = {
        "schema": "ariadna-finite-owner-completion-v1",
        "intent_sha256": pin,
        "success": False,
    }
    try:
        require(
            command(
                out,
                "work-bootstrap",
                [
                    "/bin/launchctl",
                    "bootstrap",
                    "gui/" + str(os.getuid()),
                    job / "job.plist",
                ],
                True,
                app,
            )[0]
            == 0,
            "work bootstrap failed",
        )
        idle_code, idle = command(
            out, "work-loaded-idle", ["/bin/launchctl", "print", target]
        )
        require(
            idle_code == 0
            and b"state = not running" in idle
            and re.search(rb"(?m)^\s*runs = 0\s*$", idle),
            "bootstrap unexpectedly ran work",
        )
        require(
            command(
                out,
                "work-kickstart",
                ["/bin/launchctl", "kickstart", target],
                True,
                app,
            )[0]
            == 0,
            "work kickstart failed",
        )
        start = wait(
            lambda: (
                read(job / "observer-start.json")
                if (job / "observer-start.json").exists()
                else None
            ),
            "observer did not start",
        )
        known["observer"] = start["identity"]
        require(same(known["observer"]), "observer birth changed")
        spawn = wait(
            lambda: (
                read(job / "worker-spawn.json")
                if (job / "worker-spawn.json").exists()
                else None
            ),
            "worker did not spawn",
        )
        known["worker"] = identity(spawn["worker_pid"])
        power_argv = ["/usr/bin/caffeinate", "-i", "-w", str(known["observer"]["pid"])]
        config = {
            "Label": intent["label"] + ".power",
            "ProgramArguments": power_argv,
            "WorkingDirectory": str(power),
            "StandardOutPath": str(power / "stdout"),
            "StandardErrorPath": str(power / "stderr"),
            "RunAtLoad": False,
            "KeepAlive": False,
            "LaunchOnlyOnce": True,
            "AbandonProcessGroup": False,
            "ProcessType": "Standard",
        }
        with (power / "job.plist").open("xb") as h:
            h.write(plistlib.dumps(config))
            h.flush()
            os.fsync(h.fileno())
        require(
            command(
                out,
                "power-bootstrap",
                [
                    "/bin/launchctl",
                    "bootstrap",
                    "gui/" + str(os.getuid()),
                    power / "job.plist",
                ],
                True,
                app,
            )[0]
            == 0,
            "power bootstrap failed",
        )
        require(
            command(
                out,
                "power-kickstart",
                ["/bin/launchctl", "kickstart", power_target],
                True,
                app,
            )[0]
            == 0,
            "power kickstart failed",
        )

        def power_ready() -> Record | None:
            probe = subprocess.run(
                ["/bin/launchctl", "print", power_target], capture_output=True
            )
            pids = re.findall(rb"(?m)^\s*pid = (\d+)\s*$", probe.stdout)
            if probe.returncode or len(pids) != 1:
                return None
            try:
                current = identity(int(pids[0]))
            except (ValueError, OSError):
                return None
            return (
                current
                if current["argv"] == power_argv and current["ppid"] == 1
                else None
            )

        known["power"] = wait(power_ready, "power has not reached caffeinate execution")
        code, raw = command(
            out, "power-running", ["/bin/launchctl", "print", power_target]
        )
        pids = re.findall(rb"(?m)^\s*pid = (\d+)\s*$", raw)
        require(
            code == 0
            and len(pids) == 1
            and pids[0] == str(known["power"]["pid"]).encode()
            and same(known["power"]),
            "power PID/birth changed",
        )

        def assertion_ready() -> bool:
            probe = subprocess.run(
                ["/usr/bin/pmset", "-g", "assertions"], capture_output=True
            )
            return (
                probe.returncode == 0
                and ("pid " + str(known["power"]["pid"]) + "(").encode() in probe.stdout
            )

        wait(assertion_ready, "power assertion did not become active")
        code, assertions = command(
            out, "power-assertions-start", ["/usr/bin/pmset", "-g", "assertions"]
        )
        require(
            code == 0
            and ("pid " + str(known["power"]["pid"]) + "(").encode() in assertions,
            "power assertion missing",
        )
        release = {
            "schema": "ariadna-finite-owner-work-release-v1",
            "intent_sha256": pin,
            "admission": filepin(out / "live-admission.json"),
            "plan": filepin(plan_path),
            "identities": known,
            "power_assertions": filepin(out / "power-assertions-start.stdout"),
            "time_ns": time.time_ns(),
        }
        put(out / "release.json", release)
        cancelled = False
        missing_since = None
        while not (job / "observer-exit.json").exists():
            if (out / "cancel.json").exists() and not cancelled:
                request = read(out / "cancel.json")
                require(
                    request["intent_sha256"] == pin,
                    "cancellation belongs to another intent",
                )
                require(same(known["observer"]), "cancel observer birth changed")
                os.kill(known["observer"]["pid"], signal.SIGTERM)
                cancelled = True
                put(
                    out / "cancel-forwarded.json",
                    {
                        "observer": known["observer"],
                        "signal": 15,
                        "request": filepin(out / "cancel.json"),
                        "time_ns": time.time_ns(),
                    },
                )
            if not same(known["observer"]):
                if missing_since is None:
                    missing_since = time.monotonic()
                if time.monotonic() - missing_since > 1:
                    raise RuntimeError(
                        "observer died without terminal receipt; no success claim"
                    )
            time.sleep(0.1)
        receipt = read(job / "observer-exit.json")
        require(
            receipt["observer_identity"] == known["observer"]
            and receipt["worker_pid"] == known["worker"]["pid"]
            and os.waitstatus_to_exitcode(receipt["raw_wait_status"])
            == receipt["returncode"],
            "raw observer receipt differs",
        )
        require(
            all(
                receipt["worker_" + s + "_sha256"]
                == filepin(job / ("worker." + s))["sha256"]
                for s in ("stdout", "stderr")
            ),
            "worker stream hashes differ",
        )
        terminal.update(
            {
                "receipt": receipt,
                "cancelled": cancelled,
                "known": known,
                "worker_result": read(out / "result.json")
                if (out / "result.json").exists()
                else None,
            }
        )
        terminal["success"] = bool(
            not cancelled
            and receipt["returncode"] == 0
            and terminal["worker_result"]
            and terminal["worker_result"]["success"]
        )
    except (OSError, ValueError, RuntimeError) as error:
        terminal["failure"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        cleanup = []
        for index, (service, plist) in enumerate(jobs):
            code, printed = command(
                out,
                "cleanup-before-" + str(index),
                ["/bin/launchctl", "print", service],
            )
            if code == 0:
                require(
                    re.findall(rb"(?m)^\s*path = (.+)\s*$", printed)
                    == [str(plist).encode()],
                    "cleanup target plist differs",
                )
                expected = known.get("observer" if index == 0 else "power")
                found = re.findall(rb"(?m)^\s*pid = (\d+)\s*$", printed)
                if found and expected is None:
                    require(len(found) == 1, "ambiguous cleanup PID")
                    expected = identity(int(found[0]))
                    expected_argv = (
                        [
                            intent["runtime"]["executable"],
                            "-I",
                            str(HELPER),
                            str(plan_path),
                        ]
                        if index == 0
                        else [
                            "/usr/bin/caffeinate",
                            "-i",
                            "-w",
                            str(known["observer"]["pid"]),
                        ]
                    )
                    require(
                        expected["ppid"] == 1 and expected["argv"] == expected_argv,
                        "unrecognized cleanup process",
                    )
                    known["observer" if index == 0 else "power"] = expected
                require(
                    not found
                    or (
                        expected is not None
                        and found == [str(expected["pid"]).encode()]
                        and same(expected)
                    ),
                    "cleanup target PID/birth differs",
                )
                boot = command(
                    out,
                    "cleanup-bootout-" + str(index),
                    ["/bin/launchctl", "bootout", service],
                )[0]
            else:
                boot = None
            # Bounded teardown observation, not a workload timeout.
            deadline = time.monotonic() + 8
            absent = 0
            while time.monotonic() < deadline:
                probe = subprocess.run(
                    ["/bin/launchctl", "print", service], capture_output=True
                )
                if probe.returncode == 113:
                    absent = 113
                    break
                time.sleep(0.1)
            command(
                out, "cleanup-after-" + str(index), ["/bin/launchctl", "print", service]
            )
            cleanup.append(
                {
                    "target": service,
                    "print_before": code,
                    "bootout_returncode": boot,
                    "print_after": absent,
                }
            )
        deadline = time.monotonic() + 8
        while any(same(v) for v in known.values()) and time.monotonic() < deadline:
            time.sleep(0.1)
        code, assertions = command(
            out, "power-assertions-final", ["/usr/bin/pmset", "-g", "assertions"]
        )
        terminal.update(
            {
                "cleanup": cleanup,
                "final_same_identities": {k: same(v) for k, v in known.items()},
                "power_assertion_released": code == 0
                and (
                    "power" not in known
                    or ("pid " + str(known["power"]["pid"]) + "(").encode()
                    not in assertions
                ),
                "native_owner": app,
                "controller": controller,
                "completed_time_ns": time.time_ns(),
            }
        )
        terminal["success"] = bool(
            terminal["success"]
            and all(row["print_after"] == 113 for row in cleanup)
            and not any(terminal["final_same_identities"].values())
            and terminal["power_assertion_released"]
        )
        put(out / "owner-completion.json", terminal)
    return 0 if terminal["success"] else 2


def workload_argv(intent: Record, out: Path) -> list[str]:
    """Keep full Make fixed while allowing one finite real descendant diagnostic."""
    if intent["mode"] == "full":
        return list(MAKE)
    if intent["diagnostic_workload"] == "make-conda-pytest":
        test = out / "diagnostic_descendant_test.py"
        program = ROOT / "synthetic-work.py"
        test.write_text(
            "import runpy\nimport sys\n\ndef test_owned_descendant_chain() -> None:\n"
            + "    sys.argv = "
            + repr([str(program), str(out), "--chain-child"])
            + "\n"
            + "    runpy.run_path("
            + repr(str(program))
            + ", run_name='__main__')\n"
        )
        recipe = shlex.join(
            [
                intent["runtime"]["executable"],
                "-IB",
                "-m",
                "pytest",
                "-q",
                "-s",
                str(test),
            ]
        )
        makefile = out / "diagnostic.Makefile"
        makefile.write_text(
            ".PHONY: diagnostic\ndiagnostic:\n\t$(CONDA) run --no-capture-output -n $(ENV) "
            + recipe
            + "\n"
        )
        return [
            "make",
            "-f",
            str(makefile),
            "CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda",
            "ENV=space-nav",
            "diagnostic",
        ]
    return [
        intent["runtime"]["executable"],
        "-IB",
        str(ROOT / "synthetic-work.py"),
        str(out),
    ]


def worker(path: Path | str, pin: str) -> int:
    intent = load_intent(path, pin)
    out = Path(intent["output"])
    admission = read(out / "live-admission.json")
    app = admission["native_owner"]
    controller = admission["controller"]
    while not (out / "release.json").exists():
        require(
            same(app) and same(controller),
            "native owner/controller lost before release",
        )
        time.sleep(0.1)
    release = read(out / "release.json")
    require(release["intent_sha256"] == pin, "release intent differs")
    verify(release["admission"])
    verify(release["plan"])
    verify(release["power_assertions"])
    plan_path = verify(release["plan"])
    plan = read(plan_path)
    facts = owner.collect(plan, {})
    context = owner.validate_context(
        plan,
        plan_path,
        release["plan"]["sha256"],
        intent["pins"]["helper"],
        intent["runtime"],
        facts,
        plan["argv"],
        app,
    )
    require(
        facts["self"] == release["identities"]["worker"]
        and facts["parent"] == release["identities"]["observer"]
        and same(app)
        and responsible(app["pid"]) == app["pid"],
        "worker admission identity changed",
    )
    put(
        out / "worker-admission.json",
        {
            "intent_sha256": pin,
            "context": context,
            "release": filepin(out / "release.json"),
            "time_ns": time.time_ns(),
        },
    )
    argv = workload_argv(intent, out)
    before = snapshot(intent)
    put(out / "before.json", before)
    if intent["mode"] == "full":
        require(
            before["sources"] == intent["sources"] and before["head"] == intent["head"],
            "source changed before Make",
        )
    env = dict(
        os.environ,
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        PYTHONDONTWRITEBYTECODE="1",
        PYTEST_ADDOPTS="-o cache_dir=" + str(out / "pytest-cache"),
        PYTEST_DEBUG_TEMPROOT=str(out / "pytest"),
    )
    (out / "pytest").mkdir()
    cancelled = []

    def request(signum: int, _frame: FrameType | None) -> None:
        cancelled.append(signum)

    signal.signal(signal.SIGTERM, request)
    signal.signal(signal.SIGINT, request)
    started = time.monotonic()
    with (
        (out / "make.stdout").open("xb") as stdout,
        (out / "make.stderr").open("xb") as stderr,
    ):
        child = subprocess.Popen(
            argv,
            cwd=REPO,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
        )
        child_identity = identity(child.pid)
        put(
            out / "workload-start.json",
            {
                "argv": argv,
                "identity": child_identity,
                "time_ns": time.time_ns(),
                "mode": intent["mode"],
            },
        )
        forwarded = False
        while True:
            waited, status, usage = os.wait4(child.pid, os.WNOHANG)
            if waited:
                break
            if cancelled and not forwarded:
                current_child = owned_child_after_exec(child_identity)
                try:
                    os.kill(child.pid, signal.SIGTERM)
                except ProcessLookupError:
                    # The unreaped direct child may exit between identity and kill.
                    pass
                forwarded = True
                put(
                    out / "worker-cancel-forwarded.json",
                    {
                        "signals": cancelled,
                        "initial_workload": child_identity,
                        "workload": current_child,
                        "time_ns": time.time_ns(),
                    },
                )
            time.sleep(0.1)
        child.returncode = os.waitstatus_to_exitcode(status)
        for stream in (stdout, stderr):
            stream.flush()
            os.fsync(stream.fileno())
    put(
        out / "workload-exit.json",
        {
            "identity": child_identity,
            "raw_wait_status": status,
            "exit_code": child.returncode,
            "cancelled_signals": cancelled,
            "time_ns": time.time_ns(),
        },
    )
    after = snapshot(intent)
    put(out / "after.json", after)
    frozen = before == after
    # Diagnostics bind the actual reusable lifecycle implementation/runtime;
    # parallel science edits are recorded but are not diagnosed as Make success.
    diagnostic_frozen = (
        before["external_pins"] == after["external_pins"]
        and before["owner_runtime"] == after["owner_runtime"]
    )
    result = {
        "schema": "ariadna-full-qualification-work-result-v1",
        "mode": intent["mode"],
        "intent_sha256": pin,
        "command": argv,
        "raw_wait_status": status,
        "exit_code": child.returncode,
        "cancelled_signals": cancelled,
        "frozen_checkout": frozen,
        "diagnostic_lifecycle_frozen": diagnostic_frozen,
        "elapsed_s": time.monotonic() - started,
        "cpu_user_s": usage.ru_utime,
        "cpu_system_s": usage.ru_stime,
        "maxrss_bytes": usage.ru_maxrss,
        "source_count": len(before["sources"]),
        "source_sha256": digest(before["sources"]),
        "log_sha256": {
            s: filepin(out / ("make." + s))["sha256"] for s in ("stdout", "stderr")
        },
    }
    result["success"] = bool(
        child.returncode == 0
        and not cancelled
        and (frozen if intent["mode"] == "full" else diagnostic_frozen)
    )
    put(out / "result.json", result)
    if cancelled:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        os.kill(os.getpid(), signal.SIGTERM)
    return 0 if result["success"] else 2


def cold(path: Path | str, pin: str) -> Record:
    value = load_intent(path, pin, live=True)
    out = Path(value["output"])
    require(
        not (out / "live-admission.json").exists()
        and not (out / "supervisor").exists(),
        "intent already launched",
    )
    for suffix in (".work", ".power"):
        probe = subprocess.run(
            [
                "/bin/launchctl",
                "print",
                "gui/" + str(os.getuid()) + "/" + value["label"] + suffix,
            ],
            capture_output=True,
        )
        require(probe.returncode == 113, "concrete target already exists")
    report = {
        "schema": "ariadna-finite-owner-cold-admission-v1",
        "intent": filepin(Path(path)),
        "mode": value["mode"],
        "source_count": len(value["sources"]),
        "source_sha256": value["source_sha256"],
        "pins": value["pins"],
        "runtime": value["runtime"],
        "requester": value["requester"],
        "ready": True,
        "time_ns": time.time_ns(),
        "native_owner_identity": "must be observed and admitted in the launched native controller before job release",
    }
    return report


def audit(path: Path | str, pin: str) -> Record:
    intent = read(verify({"path": str(Path(path).resolve()), "sha256": pin}))
    out = Path(intent["output"])
    admission = read(out / "worker-admission.json")
    context = admission["context"]
    rebuilt = owner.validate_context(
        context["plan"],
        Path(context["plan_path"]),
        context["plan_sha256"],
        intent["pins"]["helper"],
        intent["runtime"],
        context["facts"],
        context["argv"],
        context["plan"]["interactive_app_identity"],
    )
    require(rebuilt == context, "cold worker context differs")
    completion = read(out / "owner-completion.json")
    if completion.get("receipt"):
        raw = completion["receipt"]
        require(
            os.waitstatus_to_exitcode(raw["raw_wait_status"]) == raw["returncode"],
            "raw terminal status differs",
        )
    return {
        "schema": "ariadna-finite-owner-cold-completion-audit-v1",
        "intent_sha256": pin,
        "context_replayed": True,
        "completion": filepin(out / "owner-completion.json"),
        "raw_result": filepin(out / "result.json")
        if (out / "result.json").exists()
        else None,
        "success": completion["success"],
        "cleanup_complete": all(r["print_after"] == 113 for r in completion["cleanup"])
        and not any(completion["final_same_identities"].values())
        and completion["power_assertion_released"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installation")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("freeze")
    p.add_argument("--mode", choices=("full", "diagnostic"), required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--label", required=True)
    p.add_argument("--requester-pid", type=int, required=True)
    p.add_argument("--source-count", type=int)
    p.add_argument("--source-sha256")
    p.add_argument("--evidence")
    p.add_argument("--component-proof")
    p.add_argument(
        "--diagnostic-workload",
        choices=("synthetic", "make-conda-pytest"),
        default="synthetic",
    )
    for name in ("cold", "launch", "supervise", "worker", "cancel", "audit"):
        p = commands.add_parser(name)
        p.add_argument("intent")
        p.add_argument("sha256")
    args = parser.parse_args()
    if args.command == "freeze":
        require(
            args.installation is not None,
            "--installation is required to prepare an intent",
        )
        configure_installation(args.installation)
    else:
        document = read(
            verify({"path": str(Path(args.intent).resolve()), "sha256": args.sha256})
        )
        configure_installation(document["installation"])
        require(
            args.installation is None or Path(args.installation).resolve() == ROOT,
            "CLI installation differs from intent",
        )
    if args.command == "freeze":
        freeze(args)
        return 0
    if args.command == "cold":
        print(json.dumps(cold(args.intent, args.sha256), sort_keys=True))
        return 0
    if args.command == "launch":
        report = cold(args.intent, args.sha256)
        put(Path(args.intent).parent / "cold-admission.json", report)
        return subprocess.call(
            [
                "/usr/bin/open",
                "-n",
                str(APP),
                "--args",
                str(Path(args.intent).resolve()),
                args.sha256,
            ]
        )
    if args.command == "supervise":
        return supervise(args.intent, args.sha256)
    if args.command == "worker":
        return worker(args.intent, args.sha256)
    if args.command == "cancel":
        value = read(
            verify({"path": str(Path(args.intent).resolve()), "sha256": args.sha256})
        )
        put(
            Path(value["output"]) / "cancel.json",
            {
                "intent_sha256": args.sha256,
                "actor": identity(os.getpid()),
                "signal": 15,
                "time_ns": time.time_ns(),
            },
        )
        return 0
    if args.command == "audit":
        print(json.dumps(audit(args.intent, args.sha256), sort_keys=True))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

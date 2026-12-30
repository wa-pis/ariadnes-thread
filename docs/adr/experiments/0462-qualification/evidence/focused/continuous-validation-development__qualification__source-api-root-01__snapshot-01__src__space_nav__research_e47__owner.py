"""One manually initiated launchd episode; observed ownership, never detachment."""
from __future__ import annotations

from copy import deepcopy
import os
from pathlib import Path
import platform
import plistlib
import re
import struct
import subprocess
import sys
from typing import Any

from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e37.inputs import read, require

Record = dict[str, Any]
PLAN = "ariadna-manual-one-shot-plan-v1"
PROOF = "ariadna-manual-one-shot-lifecycle-proof-v1"
CONTEXT = "ariadna-e47-observed-lifecycle-context-v1"
TEMPLATE = {"Label": "$LABEL", "ProgramArguments": ["$PYTHON", "-I", "$HELPER", "$PLAN"],
    "WorkingDirectory": "$CWD", "StandardOutPath": "$OUTPUT/observer.stdout",
    "StandardErrorPath": "$OUTPUT/observer.stderr", "KeepAlive": False, "RunAtLoad": False,
    "LaunchOnlyOnce": True, "AbandonProcessGroup": False, "ProcessType": "Standard"}


def runtime() -> Record:
    executable = Path(sys.executable).resolve(strict=True)
    return {"python": list(sys.version_info[:3]), "executable": str(executable),
        "executable_sha256": file_sha256(executable), "system": platform.system(),
        "release": platform.release(), "version": platform.version(), "machine": platform.machine(),
        "uid": os.getuid()}


def identity(pid: int) -> Record:
    """Read BSD birth, argv and both coalition identities directly from macOS."""
    import ctypes as c

    require(sys.platform == "darwin" and type(pid) is int and pid > 0,
            "E47 lifecycle requires macOS process identity")

    class BSD(c.Structure):
        _fields_ = [(name, c.c_uint32) for name in ("flags", "status", "xstatus", "pid", "ppid",
            "uid", "gid", "ruid", "rgid", "svuid", "svgid", "reserved")] + [
            ("comm", c.c_char * 16), ("name", c.c_char * 32)] + [
            (name, c.c_uint32) for name in ("nfiles", "pgid", "jobc", "tdev", "tpgid", "nice")] + [
            ("start_sec", c.c_uint64), ("start_usec", c.c_uint64)]

    library = c.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    library.proc_pidinfo.argtypes = [c.c_int, c.c_int, c.c_uint64, c.c_void_p, c.c_int]
    library.proc_pidinfo.restype = c.c_int
    bsd = BSD()
    require(c.sizeof(bsd) == 136 and library.proc_pidinfo(pid, 3, 0, c.byref(bsd), 136) == 136,
            "E47 BSD process identity unavailable")
    coalitions = (c.c_uint64 * 5)()
    require(library.proc_pidinfo(pid, 20, 0, c.byref(coalitions), 40) == 40,
            "E47 process coalitions unavailable")
    path = c.create_string_buffer(4096)
    library.proc_pidpath.argtypes = [c.c_int, c.c_void_p, c.c_uint32]
    library.proc_pidpath.restype = c.c_int
    require(library.proc_pidpath(pid, path, len(path)) > 0, "E47 process executable unavailable")
    libc = c.CDLL(None, use_errno=True)
    mib, size = (c.c_int * 3)(1, 49, pid), c.c_size_t()
    require(libc.sysctl(mib, 3, None, c.byref(size), None, 0) == 0 and size.value > 4,
            "E47 process argv size unavailable")
    buffer = c.create_string_buffer(size.value)
    require(libc.sysctl(mib, 3, buffer, c.byref(size), None, 0) == 0,
            "E47 process argv unavailable")
    raw = buffer.raw[:size.value]
    argc = struct.unpack_from("=i", raw)[0]
    at = raw.index(b"\0", 4) + 1
    while at < len(raw) and raw[at] == 0:
        at += 1
    argv = []
    for _ in range(argc):
        end = raw.index(b"\0", at)
        argv.append(os.fsdecode(raw[at:end]))
        at = end + 1
    return {"pid": int(bsd.pid), "ppid": int(bsd.ppid),
        "birth": [int(bsd.start_sec), int(bsd.start_usec)], "executable": os.fsdecode(path.value),
        "argv": argv, "coalitions": [int(coalitions[0]), int(coalitions[1])]}


probe = identity


def pin(repo: Path, item: Record) -> Path:
    require(type(item) is dict and set(item) == {"path", "sha256"}
            and type(item["path"]) is str and is_sha256(item["sha256"]), "E47 lifecycle descriptor differs")
    path = Path(item["path"])
    require(".." not in path.parts, "E47 lifecycle traversal")
    path = path if path.is_absolute() else repo / path
    require(path.is_file() and not any(p.is_symlink() for p in (path, *path.parents))
            and file_sha256(path) == item["sha256"], "E47 lifecycle bytes differ")
    return path


def plan(value: Record) -> Record:
    require(type(value) is dict and set(value) == {"schema", "label", "uid", "argv", "cwd", "output",
            "qualification_sha256", "proposal_sha256", "interactive_app_identity"} and value["schema"] == PLAN
            and type(value["label"]) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,180}", value["label"])
            and type(value["uid"]) is int and value["uid"] >= 0
            and type(value["argv"]) is list and bool(value["argv"])
            and all(type(v) is str and v and "\0" not in v for v in value["argv"])
            and all(type(value[k]) is str and Path(value[k]).is_absolute() for k in ("cwd", "output"))
            and all(is_sha256(value[k]) for k in ("qualification_sha256", "proposal_sha256")),
            "E47 lifecycle plan differs")
    _identity(value["interactive_app_identity"])
    return deepcopy(value)


def native_argv(value: Record, path: Path, plan_pin: str, confirmation_pin: str | None = None) -> list[str]:
    value = plan(value)
    argv = value["argv"]
    require(len(argv) == 11 and argv[1:5] == ["-IB", "-m", "space_nav.research_e47.native_entry", "run"]
            and argv[9] == "--confirmation" and argv[8] == value["qualification_sha256"]
            and argv[6] == value["cwd"] and all(Path(argv[i]).is_absolute() for i in (0, 5, 6, 7, 10))
            and path.is_absolute() and is_sha256(plan_pin), "E47 lifecycle native command differs")
    confirmation_pin = file_sha256(Path(argv[10])) if confirmation_pin is None else confirmation_pin
    require(is_sha256(confirmation_pin), "E47 lifecycle confirmation pin differs")
    return argv + ["--confirmation-sha256", confirmation_pin,
                   "--launch-plan", str(path), "--launch-plan-sha256", plan_pin]


def plist(value: Record, helper: Path, path: Path) -> Record:
    value = plan(value)
    return TEMPLATE | {"Label": value["label"],
        "ProgramArguments": [value["argv"][0], "-I", str(helper), str(path)],
        "WorkingDirectory": value["cwd"],
        "StandardOutPath": str(Path(value["output"]) / "observer.stdout"),
        "StandardErrorPath": str(Path(value["output"]) / "observer.stderr")}


def collect(value: Record, proof: Record) -> Record:
    value = plan(value)
    me = identity(os.getpid())
    output = Path(value["output"])
    target = f"gui/{value['uid']}/{value['label']}"
    app = identity(value["interactive_app_identity"]["pid"])
    return {"runtime": runtime(), "self": me, "parent": identity(me["ppid"]),
        "app": app, "app_executable_sha256": file_sha256(Path(app["executable"])),
        "job_print": subprocess.check_output(["/bin/launchctl", "print", target]).decode(),
        "job_plist": plistlib.loads((output / "job.plist").read_bytes()),
        "observer_started": read(output / "observer-start.json")}


def _identity(value: Record) -> Record:
    require(type(value) is dict and set(value) == {"pid", "ppid", "birth", "executable", "argv", "coalitions"}
            and all(type(value[k]) is int and value[k] > 0 for k in ("pid", "ppid"))
            and type(value["birth"]) is list and len(value["birth"]) == 2
            and all(type(v) is int and v >= 0 for v in value["birth"]) and value["birth"][0] > 0
            and value["birth"][1] < 1_000_000
            and type(value["executable"]) is str and Path(value["executable"]).is_absolute()
            and type(value["argv"]) is list and bool(value["argv"])
            and all(type(v) is str for v in value["argv"])
            and type(value["coalitions"]) is list and len(value["coalitions"]) == 2
            and all(type(v) is int and v > 0 for v in value["coalitions"]),
            "E47 lifecycle process identity differs")
    return value


def _job(raw: str, target: str, observer: Record, args: list[str], path: Path) -> None:
    require(type(raw) is str and raw.startswith(target + " = {")
            and re.findall(r"(?m)^\s*pid = (\d+)\s*$", raw) == [str(observer["pid"])]
            and re.findall(r"(?m)^\s*path = (.+)\s*$", raw) == [str(path)],
            "E47 lifecycle launchd job identity differs")
    found = re.search(r"(?ms)^\s*arguments = \{\s*\n(.*?)^\s*\}", raw)
    require(found is not None and [line.strip() for line in found[1].splitlines() if line.strip()] == args,
            "E47 lifecycle launchd job argv differs")


def validate_context(value: Record, path: Path, plan_pin: str, helper: Record,
                     expected_runtime: Record, facts: Record, argv: list[str], app: Record) -> Record:
    """Pure common admission for observed facts and their durable cold replay."""
    value = plan(value)
    me, parent = (_identity(facts[k]) for k in ("self", "parent"))
    current_app = _identity(facts["app"])
    require(facts["runtime"] == expected_runtime and value["uid"] == expected_runtime["uid"]
            and parent["ppid"] == 1 and me["ppid"] == parent["pid"]
            and me["pid"] != parent["pid"] and me["birth"] >= parent["birth"]
            and me["coalitions"] == parent["coalitions"]
            and me["executable"] == parent["executable"] == expected_runtime["executable"]
            and me["argv"] == argv and current_app == app
            and all(a != b for a, b in zip(parent["coalitions"], app["coalitions"], strict=True)),
            "E47 lifecycle worker is not owned by qualified observer")
    helper_path = Path(helper["path"])
    require(helper_path.is_absolute(), "E47 lifecycle helper path is not absolute")
    expected_args = [value["argv"][0], "-I", str(helper_path), str(path)]
    require(parent["argv"] == expected_args and facts["job_plist"] == plist(value, helper_path, path),
            "E47 lifecycle launch template differs")
    target = f"gui/{value['uid']}/{value['label']}"
    _job(facts["job_print"], target, parent, expected_args, Path(value["output"]) / "job.plist")
    started = facts["observer_started"]
    require(started["schema"] == PLAN and started["plan_sha256"] == plan_pin
            and started["helper_sha256"] == helper["sha256"]
            and started["identity"] == parent and started["argv"] == [str(helper_path), str(path)]
            and started["launchctl_target"] == target, "E47 lifecycle observer birth or plan differs")
    _job(started["launchctl_print"], target, parent, expected_args, Path(value["output"]) / "job.plist")
    return {"schema": CONTEXT, "plan": deepcopy(value), "plan_path": str(path),
        "plan_sha256": plan_pin, "helper": deepcopy(helper), "facts": deepcopy(facts), "argv": list(argv)}


def qualification(repo: Path, item: Record, sources: Record) -> Record:
    """Authenticate raw lifecycle cases, never a qualification flag alone."""
    source = pin(repo, item)
    value = read(source)
    require(encode(value) == source.read_bytes() and value.get("schema") == PROOF
            and value.get("reviewed") is True and set(value["cases"]) == {
                "app_quit_relaunch", "explicit_cancel", "worker_death", "observer_death", "duplicates"},
            "E47 lifecycle qualification incomplete")
    helper = pin(repo, value["helper_descriptor"])
    template = pin(repo, value["template_descriptor"])
    runtime_path = pin(repo, value["runtime_descriptor"])
    require(str(helper) == value["helper_descriptor"]["path"]
            and value["helper_descriptor"]["sha256"] == sources["src/space_nav/research_e47/one_shot.py"]
            and value["owner_sha256"] == sources["src/space_nav/research_e47/owner.py"]
            and read(template) == TEMPLATE and read(runtime_path) == runtime(),
            "E47 lifecycle helper/template/runtime differs")
    scope = value["scope"]
    require(scope.get("artificial") is True and scope.get("science") is False
            and scope.get("no_restart") is True and scope.get("no_schedule") is True
            and scope.get("app_quit_relaunch_target") == "synthetic-launchservices-client"
            and is_sha256(scope.get("interactive_app_executable_sha256")), "E47 lifecycle scope differs")
    _identity(scope["interactive_app_identity"])
    for name, descriptor in value["cases"].items():
        path = pin(repo, descriptor)
        report = read(path)
        require(encode(report) == path.read_bytes() and report["name"] == name,
                "E47 lifecycle case identity differs")
        _case(repo, name, report, value)
    cleanup = value["cleanup"]["jobs"]
    operations = read(pin(repo, value["cleanup"]["operations"]))["operations"]
    require(type(cleanup) is list and len(cleanup) == 6
            and all(c["absent"] is True and c["bootout_returncode"] in (0, 3) for c in cleanup)
            and len({c["target"] for c in cleanup}) == 6, "E47 lifecycle cleanup incomplete")
    for job in cleanup:
        domain, uid, label = job["target"].split("/", 2)
        missing = f'Bad request.\nCould not find service "{label}" in domain for user {domain}: {uid}\n'
        require(any(op["argv"] == ["/bin/launchctl", "print", job["target"]]
                    and op["returncode"] == 113 and op["stdout"] == "" and op["stderr"] == missing
                    for op in operations), "E47 lifecycle cleanup lacks exact OS absence evidence")
    return value


def _case(repo: Path, name: str, report: Record, proof: Record) -> None:
    artifacts = {str(pin(repo, item)): item for item in report["artifacts"]}
    folders = sorted({Path(path).parent for path in artifacts if Path(path).name == "plan.json"})
    require(len(folders) == (2 if name == "duplicates" else 1), "E47 lifecycle case operands missing")
    for folder in folders:
        def operand(relative: str) -> Record:
            path = folder / relative
            require(str(path) in artifacts, "E47 lifecycle raw operand missing: " + relative)
            return read(path)
        value, started = plan(operand("plan.json")), operand("observer-start.json")
        parsed = plistlib.loads(pin(repo, artifacts[str(folder / "job.plist")]).read_bytes())
        helper = proof["helper_descriptor"]
        require(parsed == plist(value, Path(helper["path"]), folder / "plan.json"),
                "E47 lifecycle qualified template differs")
        idle = operand("loaded-idle.json")
        require(idle["worker_started"] is False and "state = not running" in idle["print"]
                and re.search(r"(?m)^\s*runs = 0\s*$", idle["print"]),
                "E47 lifecycle bootstrap was not idle")
        spawn = operand("worker-spawn.json")
        require(spawn["observer_identity"] == started["identity"]
                and spawn["plan_sha256"] == artifacts[str(folder / "plan.json")]["sha256"]
                and spawn["argv"] == value["argv"], "E47 lifecycle spawn operands differ")
        facts = report["facts"]
        if name == "duplicates":
            refusal = operand("worker-refusal.json")
            receipt = operand("observer-exit.json")
            require((refusal["reason"], receipt["returncode"]) in (("active-lease", 41), ("consumed-authority", 42)),
                    "E47 lifecycle duplicate was not refused")
        else:
            worker = operand("worker-ready.json")["identity"]
            require(worker == facts["worker"] and started["identity"] == facts["observer"]
                    and worker["pid"] == spawn["worker_pid"], "E47 lifecycle observed identities differ")
            validate_context(value, folder / "plan.json", artifacts[str(folder / "plan.json")]["sha256"],
                helper, read(pin(repo, proof["runtime_descriptor"])), {
                    "runtime": read(pin(repo, proof["runtime_descriptor"])), "self": worker,
                    "parent": started["identity"], "app": value["interactive_app_identity"],
                    "job_print": started["launchctl_print"], "job_plist": parsed,
                    "observer_started": started}, value["argv"], value["interactive_app_identity"])
            if name == "observer_death":
                killed = operand("kill-request.json")
                require(str(folder / "observer-exit.json") not in artifacts
                        and str(folder / "worker-complete.json") not in artifacts
                        and killed["pid"] == facts["observer"]["pid"] and killed["signal"] == 9
                        and facts["receipt"]["observer_exit_receipt_present"] is False
                        and facts["receipt"]["no_success_claim"] is True,
                        "E47 lifecycle observer death fabricated completion")
                continue
            receipt = operand("observer-exit.json")
            require(receipt == facts["receipt"], "E47 lifecycle exit receipt differs")
            if name == "explicit_cancel":
                cancelled = operand("cancel-request.json")
                require(cancelled["worker_pid"] == worker["pid"]
                        and bool(cancelled["signals"]) and all(s in (2, 15) for s in cancelled["signals"])
                        and receipt["raw_wait_status"] == 15 and receipt["returncode"] == -15,
                        "E47 lifecycle cancellation did not exercise observer signal forwarding")
            elif name == "worker_death":
                killed = operand("kill-request.json")
                require(killed["pid"] == worker["pid"] and killed["signal"] == 9
                        and receipt["raw_wait_status"] == 9 and receipt["returncode"] == -9,
                        "E47 lifecycle worker death did not preserve SIGKILL result")
        require(os.waitstatus_to_exitcode(receipt["raw_wait_status"]) == receipt["returncode"]
                and receipt["worker_pid"] == spawn["worker_pid"]
                and receipt["observer_identity"] == started["identity"]
                and all(receipt["worker_" + side + "_sha256"] == artifacts[str(folder / ("worker." + side))]["sha256"]
                        for side in ("stdout", "stderr")), "E47 lifecycle raw wait result differs")
    _case_result(name, report["facts"], artifacts)


def _case_result(name: str, facts: Record, artifacts: Record) -> None:
    if name == "app_quit_relaunch":
        clients = [_identity(facts[k]) for k in ("first_client", "second_client")]
        require(clients[0]["pid"] != clients[1]["pid"] and clients[0]["birth"] < clients[1]["birth"]
                and facts["receipt"]["returncode"] == 0
                and facts["heartbeats_at_relaunch"] > facts["heartbeats_before_quit"] >= 1,
                "E47 lifecycle application restart lacked progress")
        for client in clients:
            require(all(a != b for a, b in zip(client["coalitions"], facts["observer"]["coalitions"], strict=True))
                    and any(Path(p).name == f"client-{client['pid']}.quit" for p in artifacts)
                    and any(Path(p).name == f"client-{client['pid']}.ready" for p in artifacts),
                    "E47 lifecycle application boundary evidence missing")
        survival = [read(Path(p)) for p in artifacts if Path(p).name.startswith("survival-")]
        require(len(survival) == 2 and survival[0]["heartbeats"] < survival[1]["heartbeats"]
                and all(s["observer"] == facts["observer"] and s["worker"] == facts["worker"] for s in survival),
                "E47 lifecycle application restart lost worker or observer")
    elif name in ("explicit_cancel", "worker_death", "observer_death"):
        require(facts["lease_released"] is True and facts["status_after"] == ""
                and is_sha256(facts["claim_sha256"])
                and any(p.endswith(".claim") and item["sha256"] == facts["claim_sha256"]
                        for p, item in artifacts.items()), "E47 lifecycle death lost claim or lease evidence")
        if name != "observer_death":
            require(facts["receipt"]["returncode"] < 0, "E47 lifecycle killed worker reported success")
    else:
        require({facts[k]["receipt"]["returncode"] for k in ("active", "consumed")} == {41, 42},
                "E47 lifecycle duplicate cases missing")


def admit(value: Record, path: Path, plan_pin: str, proof: Record, facts: Record,
          expected: Record) -> Record:
    """Bind a concrete later plan to its independently confirmed native command."""
    value = plan(value)
    require(value["qualification_sha256"] == expected["qualification_sha256"]
            and value["proposal_sha256"] == expected["proposal_sha256"]
            and value["cwd"] == expected["repo"]
            and value["argv"][1:] == ["-IB", "-m", "space_nav.research_e47.native_entry", "run",
                expected["root"], expected["repo"], expected["qualification_path"],
                expected["qualification_sha256"], "--confirmation", expected["confirmation_path"]]
            and facts["app"]["executable"] == proof["scope"]["interactive_app_identity"]["executable"]
            and facts["app_executable_sha256"] == proof["scope"]["interactive_app_executable_sha256"],
            "E47 lifecycle plan does not bind this confirmed first experiment")
    argv = native_argv(value, path, plan_pin, expected["confirmation_sha256"])
    return validate_context(value, path, plan_pin, proof["helper_descriptor"],
        read(pin(Path(expected["repo"]), proof["runtime_descriptor"])), facts, argv,
        value["interactive_app_identity"])


def audit(context: Record, proof: Record, expected: Record) -> Record:
    require(context.get("schema") == CONTEXT, "E47 lifecycle context schema differs")
    path = Path(context["plan_path"])
    plan_pin = context["plan_sha256"]
    import hashlib

    require(hashlib.sha256(encode(context["plan"])).hexdigest() == plan_pin,
            "E47 lifecycle archived plan changed")
    rebuilt = admit(context["plan"], path, plan_pin, proof, context["facts"], expected)
    require(encode(rebuilt) == encode(context), "E47 lifecycle archived context changed")
    return rebuilt

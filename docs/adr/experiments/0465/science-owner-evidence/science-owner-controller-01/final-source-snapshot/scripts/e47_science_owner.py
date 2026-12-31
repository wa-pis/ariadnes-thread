"""One native E47 scientific launch, or explicitly artificial finite diagnostics.

Registration belongs to the native application. The unchanged native_entry,
owner and one_shot enforce scientific admission; no scheduler or restart exists.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from functools import cache
import importlib.util
import os
from pathlib import Path
import plistlib
import re
import signal
import sys
import time
from types import ModuleType
from typing import Any

sys.dont_write_bytecode = True
REPO: Path = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from space_nav.research_e47 import owner  # noqa: E402

type Record = dict[str, Any]
type Descriptor = dict[str, str]
SCHEMA: str = "ariadna-finite-science-owner-intent-v1"
INPUTS: str = "ariadna-e47-science-owner-inputs-v1"
EVIDENCE: str = "ariadna-e47-science-owner-diagnostics-v1"
HELPER: Path = REPO / "src/space_nav/research_e47/one_shot.py"


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def module(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, "module unavailable")
    assert spec is not None and spec.loader is not None
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


@cache
def helpers() -> ModuleType:
    """Reuse durable pins, raw commands and lazy Darwin probes."""
    return module(REPO / "scripts/e47_qualification_owner.py", "e47_science_helpers")


def filepin(path: Path | str) -> Descriptor:
    return helpers().filepin(path)


def verify(descriptor: Descriptor) -> Path:
    require(
        type(descriptor) is dict and set(descriptor) == {"path", "sha256"},
        "descriptor fields differ",
    )
    return helpers().verify(descriptor)


def read(path: Path | str) -> Record:
    value = helpers().read(Path(path))
    require(type(value) is dict, "document must be an object")
    return value


def put(path: Path, value: object) -> None:
    helpers().put(path, value)


def identity(pid: int) -> Record:
    return owner.identity(pid)


def same(value: Record) -> bool:
    return helpers().same(value)


def responsible(pid: int) -> int:
    return helpers().responsible(pid)


def sources() -> dict[str, str]:
    return helpers().sources()


def pins(installation: Path) -> dict[str, Descriptor]:
    app = installation / "ProductionOwner.app"
    return {
        name: filepin(path)
        for name, path in {
            "native_binary": app / "Contents/MacOS/ProductionOwner",
            "native_source": installation / "ProductionOwner.m",
            "native_info": app / "Contents/Info.plist",
            "native_signature": app / "Contents/_CodeSignature/CodeResources",
            "python": Path(sys.executable).resolve(),
            "controller": Path(__file__),
            "lifecycle_helpers": REPO / "scripts/e47_qualification_owner.py",
            "helper": HELPER,
            "identity_module": REPO / "src/space_nav/research_e47/owner.py",
        }.items()
    }


def bind_native(
    intent: Record,
    controller: Record,
    app: Record,
    get_responsible: Callable[[int], int] = responsible,
) -> None:
    """Validate actual parent birth and attribution before registration."""
    owner._identity(controller)
    owner._identity(app)
    require(
        controller["ppid"] == app["pid"]
        and app["ppid"] == 1
        and app["executable"] == intent["pins"]["native_binary"]["path"]
        and filepin(Path(app["executable"])) == intent["pins"]["native_binary"]
        and get_responsible(app["pid"]) == app["pid"]
        and get_responsible(controller["pid"]) == app["pid"]
        and controller["coalitions"] == app["coalitions"]
        and all(
            a != b
            for a, b in zip(
                app["coalitions"], intent["requester"]["coalitions"], strict=True
            )
        ),
        "native registration owner differs",
    )


def scientific_inputs(descriptor: Descriptor) -> tuple[Record, Record, Record]:
    """Use genuine maintained Q admission, without running a scientific worker."""
    from space_nav.research_e47 import native_entry as entry

    path = verify(descriptor)
    config = read(path)
    require(
        owner.encode(config) == path.read_bytes()
        and set(config)
        == {
            "schema",
            "qualification",
            "proposal",
            "source_count",
            "source_sha256",
            "runtime",
            "head",
            "confirmation_template",
            "preflight",
            "hosted_ci",
            "ci_validator",
        }
        and config["schema"] == INPUTS,
        "scientific input fields differ",
    )
    current = sources()
    require(
        type(config["source_count"]) is int
        and config["source_count"] == len(current)
        and config["source_sha256"] == helpers().digest(current)
        and config["runtime"] == owner.runtime(),
        "scientific source/runtime differs",
    )
    qualification = verify(config["qualification"])
    proposal_path = verify(config["proposal"])
    boundary = entry.NativeBoundary()
    manifest, q, _, _ = entry.authorize(
        REPO,
        qualification,
        config["qualification"]["sha256"],
        boundary,
        boundary.saved(REPO),
    )
    require(
        manifest["head"] == config["head"]
        and owner.pin(REPO, q["proposal"]) == proposal_path
        and q["proposal"]["sha256"] == config["proposal"]["sha256"]
        and q["inputs"]["sources"] == current,
        "scientific qualification selection differs",
    )
    require(
        helpers().git("ls-remote", "--heads", "origin", "refs/heads/dev")
        == (config["head"] + "\trefs/heads/dev\n").encode(),
        "actual published remote differs",
    )
    ci = module(verify(config["ci_validator"]), "e47_science_ci_gate")
    require(
        ci.validate_ci(REPO, config["head"], config["hosted_ci"]["verdict"])
        == config["hosted_ci"],
        "hosted CI differs",
    )
    expected_flight = {
        "head": config["head"],
        "qualification_sha256": config["qualification"]["sha256"],
        "proposal_sha256": config["proposal"]["sha256"],
        "attempted_arcs": 0,
        "lifecycle_qualified": True,
        "runtime_owner_required_before_run": True,
        "proposal_admitted": True
        if entry.initial_action(q) == "frozen-proposal"
        else None,
        "retained_execution_authorized": False,
    }
    if entry.continuous(q):
        expected_flight.update(
            initial_action=entry.initial_action(q), initial_action_admitted=True
        )
    require(
        read(verify(config["preflight"])) == expected_flight,
        "scientific zero-arc preflight differs",
    )
    template = read(verify(config["confirmation_template"]))
    require(
        "launch_plan" not in template
        and template.get("schema") == "ariadna-e47-retained-confirmation-v1"
        and template.get("qualification_sha256") == config["qualification"]["sha256"]
        and template.get("proposal_sha256") == config["proposal"]["sha256"]
        and template.get("first_retained_experiment_authorized") is True
        and template.get("full_campaign_authorized") is True
        and template.get("standing_user_authorization")
        == q.get("standing_user_authorization")
        and q.get("standing_user_authorization") is not None
        and template.get("hosted_ci") == config["hosted_ci"],
        "scientific confirmation authority differs",
    )
    proof = owner.qualification(REPO, q["lifecycle_proof"], current)
    return config, template, proof


def load_intent(path: Path, pin: str) -> Record:
    value = read(verify({"path": str(path), "sha256": pin}))
    require(
        owner.encode(value) == path.read_bytes()
        and set(value)
        == {
            "schema",
            "mode",
            "installation",
            "repo",
            "output",
            "label",
            "pins",
            "runtime",
            "requester",
            "requester_executable",
            "inputs",
            "evidence",
            "scientific_authority",
            "restart",
            "schedule",
            "timeout_seconds",
        }
        and value["schema"] == SCHEMA
        and value["mode"] in ("science", "artificial")
        and value["repo"] == str(REPO)
        and Path(value["output"]) == path.parent
        and not path.parent.resolve().is_relative_to(REPO)
        and re.fullmatch(r"org\.ariadna\.e47\.[A-Za-z0-9_.-]{1,130}", value["label"])
        and value["restart"] is False
        and value["schedule"] is False
        and value["timeout_seconds"] is None,
        "scientific intent scope differs",
    )
    require(
        value["pins"] == pins(Path(value["installation"]))
        and value["runtime"] == owner.runtime()
        and value["requester_executable"]
        == filepin(Path(value["requester"]["executable"])),
        "scientific implementation/runtime differs",
    )
    owner._identity(value["requester"])
    if value["mode"] == "artificial":
        require(
            value["scientific_authority"] is False
            and value["inputs"] is None
            and value["evidence"] is None,
            "artificial workload has scientific authority",
        )
    else:
        require(
            value["scientific_authority"] == "maintained-native-admission-required"
            and type(value["inputs"]) is dict
            and type(value["evidence"]) is dict,
            "scientific admission operands missing",
        )
        verify(value["inputs"])
        diagnostics(value["evidence"], value["pins"])
    return value


def make_plan(
    intent: Record,
    intent_path: Path,
    intent_pin: str,
    app: Record,
    selected: tuple[Record, Record, Record] | None = None,
) -> tuple[Record, Record | None]:
    """Bind the observed owner, then bind confirmation to this exact plan."""
    out = Path(intent["output"])
    if intent["mode"] == "artificial":
        require(
            selected is None and intent["scientific_authority"] is False,
            "artificial plan cannot select science",
        )
        argv = [
            intent["runtime"]["executable"],
            "-IB",
            str(Path(__file__)),
            "artificial-worker",
            str(intent_path),
            intent_pin,
        ]
        qpin, proposal = "0" * 64, intent["pins"]["controller"]["sha256"]
        approved = None
    else:
        require(selected is not None, "genuine scientific admission required")
        assert selected is not None
        config, template, proof = selected
        require(
            app["executable"]
            == proof["scope"]["interactive_app_identity"]["executable"]
            and filepin(Path(app["executable"]))["sha256"]
            == proof["scope"]["interactive_app_executable_sha256"],
            "Q names another native executable",
        )
        qpin, proposal = config["qualification"]["sha256"], config["proposal"]["sha256"]
        argv = [
            intent["runtime"]["executable"],
            "-IB",
            "-m",
            "space_nav.research_e47.native_entry",
            "run",
            str(out / "run"),
            str(REPO),
            config["qualification"]["path"],
            qpin,
            "--confirmation",
            str(out / "supervisor/confirmation.json"),
        ]
        approved = dict(template)
    plan = owner.plan(
        {
            "schema": owner.PLAN,
            "label": intent["label"] + ".work",
            "uid": intent["runtime"]["uid"],
            "argv": argv,
            "cwd": str(REPO),
            "output": str(out / "supervisor"),
            "qualification_sha256": qpin,
            "proposal_sha256": proposal,
            "interactive_app_identity": app,
        }
    )
    if approved is not None:
        approved["launch_plan"] = {
            "path": str(out / "supervisor/plan.json"),
            "sha256": helpers().digest(plan),
        }
    return plan, approved


def freeze(args: argparse.Namespace) -> Descriptor:
    out = Path(args.output).absolute()
    require(
        not out.exists()
        and out.parent.is_dir()
        and not out.resolve().is_relative_to(REPO)
        and not any(p.is_symlink() for p in (out, *out.parents)),
        "unsafe output",
    )
    implementation = pins(Path(args.installation).resolve(strict=True))
    selected = None
    if args.mode == "science":
        require(
            args.inputs is not None
            and args.inputs_sha256 is not None
            and args.evidence is not None,
            "scientific inputs/evidence required",
        )
        selected = scientific_inputs(
            {"path": str(Path(args.inputs).absolute()), "sha256": args.inputs_sha256}
        )
        diagnostics(filepin(args.evidence), implementation)
        proof = selected[2]
        require(
            proof["scope"]["interactive_app_identity"]["executable"]
            == implementation["native_binary"]["path"]
            and proof["scope"]["interactive_app_executable_sha256"]
            == implementation["native_binary"]["sha256"],
            "Q owner differs",
        )
    else:
        require(
            args.inputs is None
            and args.inputs_sha256 is None
            and args.evidence is None,
            "artificial freeze cannot carry science operands",
        )
    requester = identity(args.requester_pid)
    require(
        re.fullmatch(r"org\.ariadna\.e47\.[A-Za-z0-9_.-]{1,130}", args.label),
        "unsafe label",
    )
    value = {
        "schema": SCHEMA,
        "mode": args.mode,
        "installation": str(Path(args.installation).resolve(strict=True)),
        "repo": str(REPO),
        "output": str(out),
        "label": args.label,
        "pins": implementation,
        "runtime": owner.runtime(),
        "requester": requester,
        "requester_executable": filepin(Path(requester["executable"])),
        "inputs": filepin(args.inputs) if selected else None,
        "evidence": filepin(args.evidence) if selected else None,
        "scientific_authority": "maintained-native-admission-required"
        if selected
        else False,
        "restart": False,
        "schedule": False,
        "timeout_seconds": None,
    }
    out.mkdir()
    put(out / "intent.json", value)
    return filepin(out / "intent.json")


def operation(
    out: Path, name: str, argv: Sequence[str | Path], app: Record | None = None
) -> tuple[int, bytes]:
    return helpers().command(out, name, argv, app is not None, app)


def cleanup(
    out: Path,
    target: str,
    job_path: Path,
    known: Record,
    observer_argv: list[str],
    prefix: str = "work",
) -> Record:
    code, raw = operation(
        out, prefix + "-cleanup-before", ["/bin/launchctl", "print", target]
    )
    if code == 0:
        require(
            re.findall(rb"(?m)^\s*path = (.+)\s*$", raw) == [str(job_path).encode()],
            "cleanup job path differs",
        )
        found = re.findall(rb"(?m)^\s*pid = (\d+)\s*$", raw)
        if found and "observer" not in known:
            require(len(found) == 1, "ambiguous cleanup observer")
            observed = identity(int(found[0]))
            require(
                observed["ppid"] == 1 and observed["argv"] == observer_argv,
                "unrecognized cleanup process",
            )
            known["observer"] = observed
        require(
            not found
            or (
                found == [str(known["observer"]["pid"]).encode()]
                and same(known["observer"])
            ),
            "cleanup observer birth differs",
        )
        boot = operation(
            out, prefix + "-cleanup-bootout", ["/bin/launchctl", "bootout", target]
        )[0]
    else:
        require(code == 113, "ambiguous cleanup target")
        boot = None
    helpers().wait(
        lambda: (
            helpers()
            .subprocess.run(["/bin/launchctl", "print", target], capture_output=True)
            .returncode
            == 113
        ),
        "job cleanup incomplete",
        8,
    )
    after = operation(
        out, prefix + "-cleanup-after", ["/bin/launchctl", "print", target]
    )[0]
    helpers().wait(
        lambda: not any(same(v) for v in known.values()), "owned processes remain", 8
    )
    return {"target": target, "bootout_returncode": boot, "print_after": after}


def power_start(out: Path, label: str, app: Record) -> tuple[str, Path, Record]:
    """Admit an owned temporary assertion before any scientific worker starts."""
    directory = out / "power"
    directory.mkdir()
    path = directory / "job.plist"
    argv = ["/usr/bin/caffeinate", "-i", "-w", str(app["pid"])]
    config = {
        "Label": label + ".power",
        "ProgramArguments": argv,
        "WorkingDirectory": str(directory),
        "StandardOutPath": str(directory / "stdout"),
        "StandardErrorPath": str(directory / "stderr"),
        "RunAtLoad": False,
        "KeepAlive": False,
        "LaunchOnlyOnce": True,
        "AbandonProcessGroup": False,
        "ProcessType": "Standard",
    }
    with path.open("xb") as stream:
        stream.write(plistlib.dumps(config))
        stream.flush()
        os.fsync(stream.fileno())
    target = f"gui/{os.getuid()}/{label}.power"
    require(
        operation(out, "power-absent", ["/bin/launchctl", "print", target])[0] == 113,
        "power target already exists",
    )
    require(
        operation(
            out,
            "power-bootstrap",
            ["/bin/launchctl", "bootstrap", "gui/" + str(os.getuid()), path],
            app,
        )[0]
        == 0,
        "power bootstrap failed",
    )
    require(
        operation(out, "power-kickstart", ["/bin/launchctl", "kickstart", target], app)[
            0
        ]
        == 0,
        "power kickstart failed",
    )

    def ready() -> Record | None:
        probe = helpers().subprocess.run(
            ["/bin/launchctl", "print", target], capture_output=True
        )
        found = re.findall(rb"(?m)^\s*pid = (\d+)\s*$", probe.stdout)
        if probe.returncode or len(found) != 1:
            return None
        try:
            current = identity(int(found[0]))
        except (OSError, ValueError):
            return None
        return current if current["ppid"] == 1 and current["argv"] == argv else None

    current = helpers().wait(ready, "power executable did not start")

    def asserted() -> bool:
        probe = helpers().subprocess.run(
            ["/usr/bin/pmset", "-g", "assertions"], capture_output=True
        )
        return (
            probe.returncode == 0
            and ("pid " + str(current["pid"]) + "(").encode() in probe.stdout
        )

    helpers().wait(asserted, "temporary power assertion missing")
    code, raw = operation(
        out, "power-assertions-start", ["/usr/bin/pmset", "-g", "assertions"]
    )
    require(
        code == 0
        and same(current)
        and ("pid " + str(current["pid"]) + "(").encode() in raw,
        "power assertion admission differs",
    )
    put(
        out / "power-admission.json",
        {
            "identity": current,
            "argv": argv,
            "assertions": filepin(out / "power-assertions-start.stdout"),
            "native_owner": app,
        },
    )
    return target, path, current


def refuse_pending_cancel(out: Path, pin: str, phase: str, terminal: Record) -> None:
    """A queued bound cancellation prevents release of a scientific worker."""
    path = out / "cancel.json"
    if path.exists():
        request = read(path)
        require(
            request["intent_sha256"] == pin and request["signal"] == 15,
            "cancel identity differs",
        )
        terminal["cancelled"] = True
        put(
            out / "cancel-before-start.json",
            {
                "intent_sha256": pin,
                "request": filepin(path),
                "phase": phase,
                "worker_started": False,
                "time_ns": time.time_ns(),
            },
        )
        raise ValueError("cancelled before worker start")


def supervise(path: Path, pin: str) -> int:
    intent = load_intent(path, pin)
    out = Path(intent["output"])
    controller = identity(os.getpid())
    app = identity(controller["ppid"])
    bind_native(intent, controller, app)
    require(same(intent["requester"]), "requester changed before native admission")
    selected = (
        scientific_inputs(intent["inputs"]) if intent["mode"] == "science" else None
    )
    plan, approved = make_plan(intent, path, pin, app, selected)
    put(
        out / "live-admission.json",
        {
            "intent": filepin(path),
            "native_owner": app,
            "controller": controller,
            "requester": intent["requester"],
            "time_ns": time.time_ns(),
        },
    )
    job = out / "supervisor"
    job.mkdir()
    plan_path, job_path = job / "plan.json", job / "job.plist"
    put(plan_path, plan)
    if approved is not None:
        from space_nav.research_e47 import native_entry as entry

        put(job / "confirmation.json", approved)
        assert selected is not None
        require(
            entry.confirmation(
                REPO,
                filepin(job / "confirmation.json"),
                plan["qualification_sha256"],
                plan["proposal_sha256"],
                standing_grant=selected[1]["standing_user_authorization"],
            )
            == approved,
            "generated scientific confirmation differs",
        )
    with job_path.open("xb") as stream:
        stream.write(plistlib.dumps(owner.plist(plan, HELPER, plan_path)))
        stream.flush()
        os.fsync(stream.fileno())
    target = f"gui/{plan['uid']}/{plan['label']}"
    require(
        operation(out, "absent-before", ["/bin/launchctl", "print", target])[0] == 113,
        "target already registered",
    )
    known: Record = {}
    terminal: Record = {
        "intent_sha256": pin,
        "mode": intent["mode"],
        "success": False,
        "success_scope": "owned-process-completion-only",
        "native_owner": app,
        "controller": controller,
        "scientific_authority": intent["scientific_authority"],
        "cancelled": False,
        "worker_started": False,
        "known": known,
    }
    try:
        refuse_pending_cancel(out, pin, "before-power", terminal)
        power_target, power_path, known["power"] = power_start(
            out, intent["label"], app
        )
        refuse_pending_cancel(out, pin, "before-bootstrap", terminal)
        require(
            operation(
                out,
                "work-bootstrap",
                ["/bin/launchctl", "bootstrap", "gui/" + str(plan["uid"]), job_path],
                app,
            )[0]
            == 0,
            "bootstrap failed",
        )
        code, raw = operation(
            out, "work-loaded-idle", ["/bin/launchctl", "print", target]
        )
        require(
            code == 0
            and b"state = not running" in raw
            and re.search(rb"(?m)^\s*runs = 0\s*$", raw)
            and not (job / "observer-start.json").exists(),
            "work did not load idle",
        )
        refuse_pending_cancel(out, pin, "before-kick", terminal)
        require(
            operation(
                out, "work-kickstart", ["/bin/launchctl", "kickstart", target], app
            )[0]
            == 0,
            "kickstart failed",
        )
        terminal["worker_started"] = True
        start = helpers().wait(
            lambda: (
                read(job / "observer-start.json")
                if (job / "observer-start.json").exists()
                else None
            ),
            "observer start missing",
        )
        known["observer"] = start["identity"]
        spawn = helpers().wait(
            lambda: (
                read(job / "worker-spawn.json")
                if (job / "worker-spawn.json").exists()
                else None
            ),
            "worker spawn missing",
        )
        known["worker"] = identity(spawn["worker_pid"])
        require(
            same(known["observer"])
            and known["worker"]["ppid"] == known["observer"]["pid"],
            "worker birth/parent differs",
        )
        put(
            out / "work-release.json",
            {
                "intent_sha256": pin,
                "known": known,
                "plan": filepin(plan_path),
                "time_ns": time.time_ns(),
            },
        )
        cancelled = False
        missing_since: float | None = None
        while not (job / "observer-exit.json").exists():
            if (out / "cancel.json").exists() and not cancelled:
                request = read(out / "cancel.json")
                require(
                    request["intent_sha256"] == pin
                    and request["signal"] == 15
                    and same(known["observer"]),
                    "cancel identity differs",
                )
                os.kill(known["observer"]["pid"], signal.SIGTERM)
                cancelled = True
                put(
                    out / "cancel-forwarded.json",
                    {
                        "observer": known["observer"],
                        "request": filepin(out / "cancel.json"),
                        "signal": 15,
                        "time_ns": time.time_ns(),
                    },
                )
            if not same(known["observer"]):
                missing_since = (
                    time.monotonic() if missing_since is None else missing_since
                )
                require(
                    time.monotonic() - missing_since <= 1,
                    "observer died without terminal receipt; no success claim",
                )
            time.sleep(0.1)
        receipt = read(job / "observer-exit.json")
        require(
            receipt["observer_identity"] == known["observer"]
            and receipt["worker_pid"] == known["worker"]["pid"]
            and os.waitstatus_to_exitcode(receipt["raw_wait_status"])
            == receipt["returncode"],
            "raw worker receipt differs",
        )
        require(
            all(
                receipt["worker_" + s + "_sha256"]
                == filepin(job / ("worker." + s))["sha256"]
                for s in ("stdout", "stderr")
            ),
            "worker streams differ",
        )
        terminal.update(
            receipt=receipt,
            cancelled=cancelled,
            known=known,
            success=not cancelled and receipt["returncode"] == 0,
        )
    except (OSError, ValueError, RuntimeError) as error:
        terminal["failure"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        observer_argv = [
            intent["runtime"]["executable"],
            "-I",
            str(HELPER),
            str(plan_path),
        ]
        work_known = {k: v for k, v in known.items() if k != "power"}
        terminal["cleanup"] = cleanup(out, target, job_path, work_known, observer_argv)
        power_path = out / "power/job.plist"
        if power_path.exists():
            power_target = f"gui/{os.getuid()}/{intent['label']}.power"
            power_known = {"observer": known["power"]} if "power" in known else {}
            terminal["power_cleanup"] = cleanup(
                out,
                power_target,
                power_path,
                power_known,
                ["/usr/bin/caffeinate", "-i", "-w", str(app["pid"])],
                "power",
            )
        code, raw = operation(
            out, "power-assertions-final", ["/usr/bin/pmset", "-g", "assertions"]
        )
        terminal["power_assertion_released"] = code == 0 and (
            "power" not in known
            or ("pid " + str(known["power"]["pid"]) + "(").encode() not in raw
        )
        terminal["final_same_identities"] = {k: same(v) for k, v in known.items()}
        terminal["success"] = bool(
            terminal["success"]
            and terminal["cleanup"]["print_after"] == 113
            and terminal.get("power_cleanup", {}).get("print_after") == 113
            and terminal["power_assertion_released"]
            and not any(terminal["final_same_identities"].values())
        )
        put(out / "owner-completion.json", terminal)
    return 0 if terminal["success"] else 2


def artificial_worker(path: Path, pin: str) -> int:
    """Fixed finite heartbeats; no evaluator, registry or scientific imports."""
    intent = load_intent(path, pin)
    require(
        intent["mode"] == "artificial" and intent["scientific_authority"] is False,
        "artificial worker refuses science",
    )
    out = Path(intent["output"])
    release = helpers().wait(
        lambda: (
            read(out / "work-release.json")
            if (out / "work-release.json").exists()
            else None
        ),
        "work release missing",
    )
    require(release["intent_sha256"] == pin, "release pin differs")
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
        plan["interactive_app_identity"],
    )
    require(
        facts["self"] == release["known"]["worker"]
        and facts["parent"] == release["known"]["observer"],
        "released identities differ",
    )
    put(
        out / "worker-admission.json",
        {"context": context, "scientific_authority": False},
    )
    began = time.monotonic()
    index = 0
    while time.monotonic() - began < 45:
        put(
            out / f"heartbeat-{index:05d}.json",
            {
                "index": index,
                "pid": os.getpid(),
                "time_ns": time.time_ns(),
                "scientific_authority": False,
            },
        )
        index += 1
        time.sleep(0.2)
    put(
        out / "artificial-complete.json",
        {"scientific_authority": False, "claims_consumed": 0},
    )
    return 0


def sample(path: Path, pin: str) -> Record:
    intent = load_intent(path, pin)
    require(intent["mode"] == "artificial", "samples are artificial only")
    out = Path(intent["output"])
    admission, release = (
        read(out / "live-admission.json"),
        read(out / "work-release.json"),
    )
    identities = {
        "native_owner": admission["native_owner"],
        "controller": admission["controller"],
        **release["known"],
    }
    observed = {name: identity(value["pid"]) for name, value in identities.items()}
    heartbeats = [filepin(item) for item in sorted(out.glob("heartbeat-*.json"))]
    return {
        "time_ns": time.time_ns(),
        "monotonic_ns": time.monotonic_ns(),
        "heartbeats": len(heartbeats),
        "heartbeat_operands": heartbeats,
        "observed_identities": observed,
        "same_identities": {
            name: observed[name] == value for name, value in identities.items()
        },
    }


def progress(report: Record, intent: Record) -> None:
    """Replay saved process observations and heartbeat bytes, not summary flags."""
    out = Path(intent["output"])
    admission, release = (
        read(out / "live-admission.json"),
        read(out / "work-release.json"),
    )
    expected = {
        "native_owner": admission["native_owner"],
        "controller": admission["controller"],
        **release["known"],
    }
    require(
        set(expected) == {"native_owner", "controller", "observer", "worker", "power"},
        "progress identities differ",
    )
    frames = [read(verify(item)) for item in report["samples"]]
    require(
        len(frames) >= 2
        and frames[-1]["monotonic_ns"] - frames[0]["monotonic_ns"] >= 30e9,
        "sustained progress duration differs",
    )
    for frame in frames:
        require(
            frame["observed_identities"] == expected
            and set(frame["same_identities"]) == set(expected)
            and all(frame["same_identities"].values())
            and frame["heartbeats"] == len(frame["heartbeat_operands"])
            and frame["heartbeats"] > 0,
            "sustained process observations differ",
        )
        previous = -1
        for index, operand in enumerate(frame["heartbeat_operands"]):
            item = read(verify(operand))
            require(
                verify(operand) == out / f"heartbeat-{index:05d}.json"
                and item["index"] == index
                and item["pid"] == expected["worker"]["pid"]
                and item["scientific_authority"] is False
                and previous < item["time_ns"] <= frame["time_ns"],
                "heartbeat progress operand differs",
            )
            previous = item["time_ns"]
    require(
        all(
            b["monotonic_ns"] > a["monotonic_ns"]
            and b["heartbeats"] > a["heartbeats"]
            and b["heartbeat_operands"][: a["heartbeats"]] == a["heartbeat_operands"]
            for a, b in zip(frames, frames[1:])
        ),
        "sustained heartbeat progress differs",
    )


def audit(path: Path, pin: str) -> Record:
    """Cold lifecycle replay, including a bound cancellation before any worker."""
    intent = load_intent(path, pin)
    out = Path(intent["output"])
    admission = read(out / "live-admission.json")
    completion = read(out / "owner-completion.json")
    app = admission["native_owner"]
    require(
        completion["native_owner"] == app
        and completion["controller"] == admission["controller"]
        and completion["intent_sha256"] == pin,
        "completion identity differs",
    )
    plan_path = out / "supervisor/plan.json"
    plan = read(plan_path)
    require(plan["interactive_app_identity"] == app, "plan owner differs")
    started = completion["worker_started"]
    require(type(started) is bool, "worker start classification differs")
    known = completion["known"]
    names = ["power-bootstrap", "power-kickstart", "work-bootstrap", "work-kickstart"]
    if not started:
        marker = read(out / "cancel-before-start.json")
        request = read(verify(marker["request"]))
        phase = marker["phase"]
        require(
            marker["intent_sha256"] == request["intent_sha256"] == pin
            and marker["worker_started"] is False
            and request["signal"] == 15
            and verify(marker["request"]) == out / "cancel.json"
            and phase in ("before-power", "before-bootstrap", "before-kick")
            and completion["cancelled"] is True
            and completion["success"] is False,
            "unstarted cancellation differs",
        )
        require(
            not any(
                (out / relative).exists()
                for relative in (
                    "work-kickstart.process.json",
                    "supervisor/observer-start.json",
                    "supervisor/worker-spawn.json",
                    "supervisor/observer-exit.json",
                    "supervisor/worker.stdout",
                    "supervisor/worker.stderr",
                    "worker-admission.json",
                )
            ),
            "unstarted cancellation contains a worker",
        )
        names = (
            [] if phase == "before-power" else ["power-bootstrap", "power-kickstart"]
        )
        if phase == "before-kick":
            names.append("work-bootstrap")
            idle = read(out / "work-loaded-idle.process.json")
            raw_idle = (out / "work-loaded-idle.stdout").read_bytes()
            require(
                idle["raw_wait_status"] == idle["returncode"] == 0
                and b"state = not running" in raw_idle
                and re.search(rb"(?m)^\s*runs = 0\s*$", raw_idle),
                "cancelled work was not idle",
            )
        else:
            require(
                not (out / "work-bootstrap.process.json").exists(),
                "cancelled work was unexpectedly registered",
            )
        require(
            set(known) == (set() if phase == "before-power" else {"power"}),
            "unstarted cancellation identities differ",
        )
    for name in names:
        process = read(out / (name + ".process.json"))
        registration = process["registration"]
        service, operation_name = name.split("-")
        target = f"gui/{plan['uid']}/{intent['label']}.{service}"
        job = out / ("supervisor" if service == "work" else "power") / "job.plist"
        argv = (
            ["/bin/launchctl", "bootstrap", f"gui/{plan['uid']}", str(job)]
            if operation_name == "bootstrap"
            else ["/bin/launchctl", "kickstart", target]
        )
        require(
            process["argv"] == argv
            and process["raw_wait_status"] == process["returncode"] == 0
            and process["registration_error"] is None
            and registration["responsible_pid"] == app["pid"]
            and registration["identity"]["coalitions"] == app["coalitions"],
            "actual registration attribution differs",
        )
    receipt = completion.get("receipt")
    if started:
        require(
            receipt == read(out / "supervisor/observer-exit.json")
            and receipt["observer_identity"] == known["observer"]
            and receipt["worker_pid"] == known["worker"]["pid"]
            and os.waitstatus_to_exitcode(receipt["raw_wait_status"])
            == receipt["returncode"]
            and all(
                receipt["worker_" + side + "_sha256"]
                == filepin(out / "supervisor" / ("worker." + side))["sha256"]
                for side in ("stdout", "stderr")
            ),
            "worker terminal accounting differs",
        )
    else:
        require(receipt is None, "unstarted cancellation has a worker receipt")
    services = ["work"] + (["power"] if "power" in known else [])
    for service in services:
        observed = read(out / (service + "-cleanup-after.process.json"))
        expected = f"gui/{plan['uid']}/{intent['label']}.{service}"
        saved = completion["cleanup" if service == "work" else "power_cleanup"]
        require(
            observed["argv"] == ["/bin/launchctl", "print", expected]
            and observed["returncode"] == saved["print_after"] == 113
            and observed["raw_wait_status"] == 113 * 256
            and saved["target"] == expected,
            "owned service cleanup differs",
        )
    final_assertion = read(out / "power-assertions-final.process.json")
    final_text = (out / "power-assertions-final.stdout").read_bytes()
    require(
        final_assertion["raw_wait_status"] == final_assertion["returncode"] == 0
        and completion["power_assertion_released"] is True
        and set(completion["final_same_identities"]) == set(known)
        and not any(completion["final_same_identities"].values()),
        "final power/process accounting differs",
    )
    if "power" in known:
        power = read(out / "power-admission.json")
        require(
            power["identity"] == known["power"]
            and power["native_owner"] == app
            and power["argv"] == ["/usr/bin/caffeinate", "-i", "-w", str(app["pid"])]
            and ("pid " + str(power["identity"]["pid"]) + "(").encode()
            in verify(power["assertions"]).read_bytes()
            and ("pid " + str(power["identity"]["pid"]) + "(").encode()
            not in final_text,
            "power admission/release differs",
        )
    cancelled = (out / "cancel-forwarded.json").exists() or (
        out / "cancel-before-start.json"
    ).exists()
    if cancelled:
        request = read(out / "cancel.json")
        require(
            request["intent_sha256"] == pin and request["signal"] == 15,
            "cancel binding differs",
        )
    require(
        completion["cancelled"] is cancelled
        and completion["success"]
        is (started and not cancelled and receipt["returncode"] == 0),
        "completion classification differs",
    )
    native = read(out / "native-owner-terminal.json")
    require(
        native["owner_pid"] == app["pid"]
        and native["controller_pid"] == admission["controller"]["pid"]
        and native["termination_reason"] == 1
        and native["termination_status"] == (0 if completion["success"] else 2),
        "native terminal receipt differs",
    )
    if intent["mode"] == "artificial" and started:
        context = read(out / "worker-admission.json")["context"]
        require(
            owner.validate_context(
                context["plan"],
                Path(context["plan_path"]),
                context["plan_sha256"],
                intent["pins"]["helper"],
                intent["runtime"],
                context["facts"],
                context["argv"],
                app,
            )
            == context
            and context["plan"] == plan
            and context["plan_sha256"] == filepin(plan_path)["sha256"],
            "artificial admission differs",
        )
    return {
        "mode": intent["mode"],
        "worker_started": started,
        "raw_wait_status": receipt["raw_wait_status"] if started else None,
        "returncode": receipt["returncode"] if started else None,
        "cancelled": cancelled,
        "success": completion["success"],
        "cleanup_absent": True,
    }


def attribution(report: Record, intent: Record) -> None:
    """Recompute actual requester cleanup with its killed positive control."""
    control = report["control"]
    raw = read(verify(control["exit_receipt"]))
    require(
        raw["raw_wait_status"] == 15 and raw["returncode"] == -15,
        "control raw exit differs",
    )
    process = read(verify(report["cleanup_process"]))
    rows = helpers().json.loads(verify(report["os_log"]).read_bytes())
    groups, active = [], {}
    for row in rows:
        text = row.get("eventMessage", "")
        query = re.search(
            r"Queried (\d+) attributed services: caller=(.*), coalition=(\d+)", text
        )
        if query and int(query[3]) == intent["requester"]["coalitions"][1]:
            group: Record = {"count": int(query[1]), "caller": query[2], "entries": []}
            groups.append(group)
            active[row["threadID"]] = group
        entry = re.match(r"\s*\[(\d+)\] => (.*)", text)
        if entry and row["threadID"] in active:
            active[row["threadID"]]["entries"].append((int(entry[1]), entry[2]))
    selected = [g for g in groups if g["caller"] == f"lsappinfo[{process['pid']}]"]
    require(
        selected
        and all(
            g["count"] == 1
            and g["entries"]
            == [(0, control["target"] + " [" + str(control["observer"]["pid"]) + "]")]
            for g in selected
        ),
        "actual requester cleanup attribution differs",
    )
    require(
        any(
            control["label"] in r.get("subsystem", "")
            and "signaled service: Terminated: 15" in r.get("eventMessage", "")
            for r in rows
        )
        and any(
            control["label"] in r.get("subsystem", "")
            and re.search(
                r"removing job: caller\s*=\s*lsappinfo", r.get("eventMessage", "")
            )
            for r in rows
        ),
        "control removal was not observed",
    )


def diagnostics(descriptor: Descriptor, implementation: dict[str, Descriptor]) -> None:
    evidence = read(verify(descriptor))
    require(
        evidence["schema"] == EVIDENCE
        and evidence["implementation"] == implementation
        and set(evidence["cases"]) == {"boundary", "explicit_cancel"},
        "diagnostic binding differs",
    )
    for case, report_pin in evidence["cases"].items():
        report = read(verify(report_pin))
        for item in report["artifacts"]:
            verify(item)
        intent_path = verify(report["intent"])
        intent = read(intent_path)
        require(
            intent["mode"] == "artificial"
            and intent["scientific_authority"] is False
            and intent["pins"] == implementation
            and report["case"] == case,
            "diagnostic scope differs",
        )
        result = audit(intent_path, report["intent"]["sha256"])
        if case == "explicit_cancel":
            require(
                result["raw_wait_status"] == 15
                and result["returncode"] == -15
                and result["cancelled"]
                and not result["success"],
                "cancel proof differs",
            )
            out = Path(intent["output"])
            require(
                read(out / "cancel.json")["intent_sha256"] == report["intent"]["sha256"]
                and read(out / "cancel-forwarded.json")["observer"]
                == read(out / "owner-completion.json")["known"]["observer"],
                "cancel binding differs",
            )
        else:
            require(
                result["raw_wait_status"] == result["returncode"] == 0
                and result["success"],
                "normal diagnostic completion differs",
            )
            progress(report, intent)
            attribution(report, intent)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("freeze")
    prepare.add_argument("--mode", choices=("science", "artificial"), required=True)
    prepare.add_argument("--installation", type=Path, required=True)
    prepare.add_argument("--output", type=Path, required=True)
    prepare.add_argument("--label", required=True)
    prepare.add_argument("--requester-pid", type=int, required=True)
    prepare.add_argument("--inputs", type=Path)
    prepare.add_argument("--inputs-sha256")
    prepare.add_argument("--evidence", type=Path)
    for name in (
        "supervise",
        "artificial-worker",
        "cancel",
        "sample",
        "audit",
        "launch",
    ):
        command = commands.add_parser(name)
        command.add_argument("intent", type=Path)
        command.add_argument("sha256")
        if name == "sample":
            command.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    if args.command == "freeze":
        print(helpers().json.dumps(freeze(args), sort_keys=True))
        return 0
    path = args.intent.absolute()
    intent = load_intent(path, args.sha256)
    if args.command == "launch":
        require(same(intent["requester"]), "requester changed before launch")
        app = Path(intent["installation"]) / "ProductionOwner.app"
        return helpers().subprocess.call(
            ["/usr/bin/open", "-n", str(app), "--args", str(path), args.sha256]
        )
    if args.command == "supervise":
        return supervise(path, args.sha256)
    if args.command == "artificial-worker":
        return artificial_worker(path, args.sha256)
    if args.command == "cancel":
        put(
            path.parent / "cancel.json",
            {
                "intent_sha256": args.sha256,
                "actor": identity(os.getpid()),
                "signal": 15,
                "time_ns": time.time_ns(),
            },
        )
    elif args.command == "sample":
        put(args.output, sample(path, args.sha256))
    else:
        print(helpers().json.dumps(audit(path, args.sha256), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

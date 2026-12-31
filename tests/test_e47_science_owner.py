"""Pure controller bindings; no launchd, native science or registry dispatch."""

from __future__ import annotations

import argparse
from copy import deepcopy
import importlib.util
from pathlib import Path
import subprocess
import sys
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

from space_nav.research_e47 import native_entry, owner
from test_e47_owner import facts, make_proof, process

type Record = dict[str, Any]
REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def science() -> ModuleType:
    path = REPO / "scripts/e47_science_owner.py"
    spec = importlib.util.spec_from_file_location("e47_science_owner_test", path)
    assert spec is not None and spec.loader is not None
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


@pytest.fixture
def artificial(
    science: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, Record]:
    installation = tmp_path / "manufactured-installation"
    for relative in (
        "ProductionOwner.m",
        "ProductionOwner.app/Contents/MacOS/ProductionOwner",
        "ProductionOwner.app/Contents/Info.plist",
        "ProductionOwner.app/Contents/_CodeSignature/CodeResources",
    ):
        path = installation / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("manufactured bytes, never executed\n")
    requester = process(100, 1, 10, [sys.executable], [301, 302])
    monkeypatch.setattr(science, "identity", lambda _pid: requester)
    args = argparse.Namespace(
        mode="artificial",
        installation=installation,
        output=tmp_path / "manufactured-science-owner",
        label="org.ariadna.e47.unit",
        requester_pid=100,
        inputs=None,
        inputs_sha256=None,
        evidence=None,
    )
    descriptor = science.freeze(args)
    path = Path(descriptor["path"])
    return path, science.load_intent(path, descriptor["sha256"])


def test_cold_help_never_resolves_darwin_symbols_or_imports_science(
    tmp_path: Path,
) -> None:
    path = REPO / "scripts/e47_science_owner.py"
    guard = tmp_path / "guard.py"
    guard.write_text(
        "import ctypes,runpy,sys\n"
        "def forbidden(*args,**kwargs): raise AssertionError('Darwin boundary touched')\n"
        "ctypes.CDLL=forbidden\n"
        f"sys.argv=[{str(path)!r},'--help']\n"
        "try:\n"
        f" runpy.run_path({str(path)!r},run_name='__main__')\n"
        "except SystemExit as result:\n"
        " assert result.code==0\n"
        "assert not any(k.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'} for k in sys.modules)\n"
    )
    result = subprocess.run([sys.executable, "-IB", str(guard)], capture_output=True)
    assert result.returncode == 0, result.stderr


def test_artificial_intent_has_fixed_payload_and_no_science_authority(
    science: ModuleType, artificial: tuple[Path, Record]
) -> None:
    path, intent = artificial
    plan, approved = science.make_plan(
        intent, path, science.filepin(path)["sha256"], intent["requester"]
    )
    assert approved is None and intent["scientific_authority"] is False
    assert plan["argv"][2:] == [
        str(REPO / "scripts/e47_science_owner.py"),
        "artificial-worker",
        str(path),
        science.filepin(path)["sha256"],
    ]
    assert "space_nav.research_e47.native_entry" not in plan["argv"]
    assert owner.plist(plan, science.HELPER, path)["KeepAlive"] is False


@pytest.mark.parametrize(
    "damage", ["pin", "schema", "restart", "schedule", "timeout", "authority", "argv"]
)
def test_intent_tampering_refused_before_any_job(
    science: ModuleType, artificial: tuple[Path, Record], damage: str
) -> None:
    path, intent = artificial
    if damage == "pin":
        pin = "0" * 64
    else:
        key, value = {
            "schema": ("schema", "ariadna-finite-full-owner-intent-v1"),
            "restart": ("restart", True),
            "schedule": ("schedule", True),
            "timeout": ("timeout_seconds", 1),
            "authority": ("scientific_authority", True),
            "argv": ("argv", ["unreviewed-payload"]),
        }[damage]
        intent[key] = value
        path.write_bytes(owner.encode(intent))
        pin = science.filepin(path)["sha256"]
    with pytest.raises(ValueError):
        science.load_intent(path, pin)
    assert not (path.parent / "supervisor").exists()


def test_science_requires_actual_inputs_before_creating_output(
    science: ModuleType, artificial: tuple[Path, Record]
) -> None:
    path, intent = artificial
    output = path.parent.parent / "unqualified-science"
    args = argparse.Namespace(
        mode="science",
        installation=Path(intent["installation"]),
        output=output,
        label="org.ariadna.e47.science.unit",
        requester_pid=100,
        inputs=None,
        inputs_sha256=None,
        evidence=None,
    )
    with pytest.raises(ValueError, match="scientific inputs/evidence required"):
        science.freeze(args)
    assert not output.exists()


@pytest.mark.parametrize(
    "damage", [None, "parent", "responsible", "coalition", "requester"]
)
def test_native_parent_binding_checks_actual_attribution(
    science: ModuleType, artificial: tuple[Path, Record], damage: str | None
) -> None:
    _, intent = artificial
    executable = intent["pins"]["native_binary"]["path"]
    app = process(200, 1, 20, [executable], [401, 402])
    app["executable"] = executable
    controller = process(201, 200, 21, [sys.executable], [401, 402])

    def responsible(_pid: int) -> int:
        return 100 if damage == "responsible" else 200

    if damage == "parent":
        controller["ppid"] = 100
    elif damage == "coalition":
        controller["coalitions"] = [501, 502]
    elif damage == "requester":
        app["coalitions"] = controller["coalitions"] = intent["requester"]["coalitions"]
    if damage is None:
        science.bind_native(intent, controller, app, responsible)
    else:
        with pytest.raises(ValueError, match="registration owner differs"):
            science.bind_native(intent, controller, app, responsible)


def test_scientific_plan_uses_shared_confirmation_and_owner_admission(
    science: ModuleType, artificial: tuple[Path, Record], tmp_path: Path
) -> None:
    path, intent = artificial
    _, proof = make_proof(tmp_path / "manufactured-component-proof")
    app = proof["scope"]["interactive_app_identity"]
    intent.update(
        mode="science", scientific_authority="maintained-native-admission-required"
    )
    qualification = tmp_path / "manufactured-Q.json"
    qualification.write_text("{}\n")
    config = {
        "qualification": science.filepin(qualification),
        "proposal": {"path": str(tmp_path / "proposal.json"), "sha256": "a" * 64},
    }
    template = {
        "schema": "ariadna-e47-retained-confirmation-v1",
        "qualification_sha256": config["qualification"]["sha256"],
        "proposal_sha256": "a" * 64,
        "first_retained_experiment_authorized": True,
        "manufactured_not_user_authority": True,
    }
    with pytest.raises(ValueError, match="genuine scientific admission required"):
        science.make_plan(intent, path, science.filepin(path)["sha256"], app)
    plan, confirmation = science.make_plan(
        intent, path, science.filepin(path)["sha256"], app, (config, template, proof)
    )
    assert confirmation is not None and "launch_plan" not in template
    plan_path = path.parent / "supervisor/plan.json"
    plan_path.parent.mkdir()
    plan_path.write_bytes(owner.encode(plan))
    confirmation_path = plan_path.parent / "confirmation.json"
    confirmation_path.write_bytes(owner.encode(confirmation))
    plan_pin = science.filepin(plan_path)["sha256"]
    native = owner.native_argv(plan, plan_path, plan_pin)
    assert native[1:5] == ["-IB", "-m", "space_nav.research_e47.native_entry", "run"]
    assert native[-6:] == [
        "--confirmation-sha256",
        science.filepin(confirmation_path)["sha256"],
        "--launch-plan",
        str(plan_path),
        "--launch-plan-sha256",
        plan_pin,
    ]
    expected = {
        "qualification_sha256": plan["qualification_sha256"],
        "proposal_sha256": "a" * 64,
        "repo": str(REPO),
        "root": str(path.parent / "run"),
        "qualification_path": str(qualification),
        "confirmation_path": str(confirmation_path),
        "confirmation_sha256": science.filepin(confirmation_path)["sha256"],
    }
    observed = facts(plan, plan_path, plan_pin, proof["helper_descriptor"], native)
    context = owner.admit(plan, plan_path, plan_pin, proof, observed, expected)
    assert owner.audit(context, proof, expected) == context
    damaged = deepcopy(proof)
    damaged["scope"]["interactive_app_executable_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="another native executable"):
        science.make_plan(
            intent,
            path,
            science.filepin(path)["sha256"],
            app,
            (config, template, damaged),
        )


def test_incomplete_q_cannot_be_promoted_by_ci_or_confirmation_flags(
    science: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    current = {"manufactured-source": "a" * 64}
    monkeypatch.setattr(science, "sources", lambda: current)
    qualification, proposal = tmp_path / "Q.json", tmp_path / "proposal.json"
    qualification.write_text("{}\n")
    proposal.write_text("{}\n")
    config = {
        "schema": science.INPUTS,
        "qualification": science.filepin(qualification),
        "proposal": science.filepin(proposal),
        "source_count": 1,
        "source_sha256": science.helpers().digest(current),
        "runtime": owner.runtime(),
        "head": "b" * 40,
        "confirmation_template": {},
        "preflight": {},
        "hosted_ci": {"passed": True},
        "ci_validator": {},
    }
    path = tmp_path / "inputs.json"
    path.write_bytes(owner.encode(config))
    calls = []

    def reject(*args: object) -> tuple[Record, Record, Record, Record]:
        calls.append(args)
        raise ValueError("incomplete genuine Q")

    monkeypatch.setattr(
        native_entry, "NativeBoundary", lambda: SimpleNamespace(saved=lambda _repo: {})
    )
    monkeypatch.setattr(native_entry, "authorize", reject)
    with pytest.raises(ValueError, match="incomplete genuine Q"):
        science.scientific_inputs(science.filepin(path))
    assert len(calls) == 1 and calls[0][1] == qualification
    assert not (tmp_path / "supervisor").exists()


@pytest.mark.parametrize(
    "action",
    [
        "frozen-proposal",
        "model-validation",
        "coverage-expansion",
        "terminal-confirmation",
    ],
)
def test_all_maintained_initial_actions_use_their_own_preflight_contract(
    science: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, action: str
) -> None:
    helper = science.helpers()
    repo = tmp_path / "manufactured-published-repo"
    repo.mkdir()
    monkeypatch.setattr(science, "REPO", repo)
    current = {"manufactured-source": "a" * 64}
    monkeypatch.setattr(science, "sources", lambda: current)
    head = "b" * 40
    monkeypatch.setattr(
        helper, "git", lambda *_args: (head + "\trefs/heads/dev\n").encode()
    )
    qualification, proposal = repo / "Q.json", repo / "proposal.json"
    qualification.write_text("{}\n")
    proposal.write_text("{}\n")
    hosted = {"verdict": {"manufactured": True}}
    ci = repo / "manufactured-ci-gate.py"
    ci.write_text(
        "def validate_ci(*args):\n return {'verdict': {'manufactured': True}}\n"
    )
    grant = {"path": "manufactured-grant", "sha256": "c" * 64}
    q = {
        "schema": native_entry.CONTINUOUS_SCHEMA,
        "initial_action": action,
        "proposal": {
            "path": "proposal.json",
            "sha256": science.filepin(proposal)["sha256"],
        },
        "inputs": {"sources": current},
        "standing_user_authorization": grant,
        "lifecycle_proof": {"manufactured": True},
    }
    monkeypatch.setattr(
        native_entry, "NativeBoundary", lambda: SimpleNamespace(saved=lambda _repo: {})
    )
    monkeypatch.setattr(
        native_entry, "authorize", lambda *_args: ({"head": head}, q, {}, {})
    )
    monkeypatch.setattr(owner, "qualification", lambda *_args: {"manufactured": True})
    flight = {
        "head": head,
        "qualification_sha256": science.filepin(qualification)["sha256"],
        "proposal_sha256": science.filepin(proposal)["sha256"],
        "attempted_arcs": 0,
        "lifecycle_qualified": True,
        "runtime_owner_required_before_run": True,
        "proposal_admitted": True if action == "frozen-proposal" else None,
        "retained_execution_authorized": False,
        "initial_action": action,
        "initial_action_admitted": True,
    }
    flight_path = repo / "preflight.json"
    flight_path.write_bytes(owner.encode(flight))
    template = {
        "schema": "ariadna-e47-retained-confirmation-v1",
        "qualification_sha256": science.filepin(qualification)["sha256"],
        "proposal_sha256": science.filepin(proposal)["sha256"],
        "first_retained_experiment_authorized": True,
        "full_campaign_authorized": True,
        "standing_user_authorization": grant,
        "hosted_ci": hosted,
    }
    template_path = repo / "confirmation-template.json"
    template_path.write_bytes(owner.encode(template))
    config = {
        "schema": science.INPUTS,
        "qualification": science.filepin(qualification),
        "proposal": science.filepin(proposal),
        "source_count": 1,
        "source_sha256": helper.digest(current),
        "runtime": owner.runtime(),
        "head": head,
        "confirmation_template": science.filepin(template_path),
        "preflight": science.filepin(flight_path),
        "hosted_ci": hosted,
        "ci_validator": science.filepin(ci),
    }
    path = repo / "inputs.json"
    path.write_bytes(owner.encode(config))
    assert science.scientific_inputs(science.filepin(path))[:2] == (config, template)
    flight["initial_action"] = "unrelated-action"
    flight_path.write_bytes(owner.encode(flight))
    config["preflight"] = science.filepin(flight_path)
    path.write_bytes(owner.encode(config))
    with pytest.raises(ValueError, match="preflight differs"):
        science.scientific_inputs(science.filepin(path))


def test_missing_power_assertion_prevents_any_work_registration(
    science: ModuleType,
    artificial: tuple[Path, Record],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path, intent = artificial
    app = process(200, 1, 20, ["manufactured-native"], [401, 402])
    controller = process(201, 200, 21, [sys.executable], [401, 402])
    monkeypatch.setattr(
        science,
        "identity",
        lambda pid: controller if pid == science.os.getpid() else app,
    )
    monkeypatch.setattr(science, "bind_native", lambda *_args: None)
    monkeypatch.setattr(science, "same", lambda _value: True)
    calls = []

    def operation(
        _out: Path, name: str, _argv: object, _app: object = None
    ) -> tuple[int, bytes]:
        calls.append(name)
        return (113, b"") if name == "absent-before" else (0, b"")

    def missing(*_args: object) -> tuple[str, Path, Record]:
        raise ValueError("temporary power assertion missing")

    monkeypatch.setattr(science, "operation", operation)
    monkeypatch.setattr(science, "power_start", missing)
    monkeypatch.setattr(science, "cleanup", lambda *_args: {"print_after": 113})
    assert science.supervise(path, science.filepin(path)["sha256"]) == 2
    assert "work-bootstrap" not in calls and "work-kickstart" not in calls
    completion = science.read(path.parent / "owner-completion.json")
    assert (
        not completion["success"]
        and completion["failure"]["message"] == "temporary power assertion missing"
    )


@pytest.mark.parametrize("arrival", ["power", "idle"])
def test_bound_startup_cancel_prevents_kick_and_cleans_idle_jobs(
    science: ModuleType,
    artificial: tuple[Path, Record],
    monkeypatch: pytest.MonkeyPatch,
    arrival: str,
) -> None:
    path, _ = artificial
    pin = science.filepin(path)["sha256"]
    app = process(200, 1, 20, ["manufactured-native"], [401, 402])
    controller = process(201, 200, 21, [sys.executable], [401, 402])
    power = process(300, 1, 22, ["manufactured-caffeinate"], [601, 602])
    monkeypatch.setattr(
        science,
        "identity",
        lambda pid: controller if pid == science.os.getpid() else app,
    )
    monkeypatch.setattr(science, "bind_native", lambda *_args: None)
    alive = {300: True}
    monkeypatch.setattr(science, "same", lambda value: alive.get(value["pid"], True))
    calls = []

    def cancel() -> None:
        science.put(path.parent / "cancel.json", {"intent_sha256": pin, "signal": 15})

    def admitted_power(
        out: Path, _label: str, _app: Record
    ) -> tuple[str, Path, Record]:
        power_path = out / "power/job.plist"
        power_path.parent.mkdir()
        power_path.write_bytes(b"manufactured idle power job")
        if arrival == "power":
            cancel()
        return "manufactured-power-target", power_path, power

    def operation(
        _out: Path, name: str, _argv: object, _app: object = None
    ) -> tuple[int, bytes]:
        calls.append(name)
        if name == "absent-before":
            return 113, b""
        if name == "work-loaded-idle":
            cancel()
            return 0, b"state = not running\nruns = 0\n"
        assert name != "work-kickstart", (
            "queued cancel allowed scientific worker release"
        )
        return 0, b""

    def cleaned(*args: object) -> Record:
        calls.append("cleanup-" + str(args[-1]))
        alive[300] = False
        return {"print_after": 113}

    monkeypatch.setattr(science, "operation", operation)
    monkeypatch.setattr(science, "power_start", admitted_power)
    monkeypatch.setattr(science, "cleanup", cleaned)
    assert science.supervise(path, pin) == 2
    completion = science.read(path.parent / "owner-completion.json")
    assert (
        completion["cancelled"]
        and not completion["worker_started"]
        and not completion["success"]
    )
    assert (
        completion["cleanup"]["print_after"]
        == completion["power_cleanup"]["print_after"]
        == 113
    )
    assert "work-kickstart" not in calls
    assert ("work-bootstrap" in calls) is (arrival == "idle")
    assert science.read(path.parent / "cancel-before-start.json")["phase"] == (
        "before-bootstrap" if arrival == "power" else "before-kick"
    )


def test_cancel_for_another_intent_cannot_be_accepted(
    science: ModuleType, artificial: tuple[Path, Record]
) -> None:
    path, _ = artificial
    science.put(path.parent / "cancel.json", {"intent_sha256": "0" * 64, "signal": 15})
    terminal = {"cancelled": False}
    with pytest.raises(ValueError, match="cancel identity differs"):
        science.refuse_pending_cancel(
            path.parent, science.filepin(path)["sha256"], "before-kick", terminal
        )
    assert (
        terminal["cancelled"] is False
        and not (path.parent / "cancel-before-start.json").exists()
    )


def saved_startup_cancel(
    science: ModuleType, artificial: tuple[Path, Record], phase: str
) -> tuple[Path, str]:
    """Manufacture raw saved operands; never register a job or run a payload."""
    path, intent = artificial
    out = path.parent
    pin = science.filepin(path)["sha256"]
    app = process(200, 1, 20, ["manufactured-native"], [401, 402])
    controller = process(201, 200, 21, [sys.executable], [401, 402])
    power = process(300, 1, 22, ["manufactured-caffeinate"], [601, 602])
    plan, _ = science.make_plan(intent, path, pin, app)
    job = out / "supervisor"
    job.mkdir()
    science.put(job / "plan.json", plan)
    science.put(
        out / "live-admission.json", {"native_owner": app, "controller": controller}
    )
    science.put(out / "cancel.json", {"intent_sha256": pin, "signal": 15})
    science.put(
        out / "cancel-before-start.json",
        {
            "intent_sha256": pin,
            "request": science.filepin(out / "cancel.json"),
            "phase": phase,
            "worker_started": False,
        },
    )
    known = {} if phase == "before-power" else {"power": power}
    completion: Record = {
        "intent_sha256": pin,
        "native_owner": app,
        "controller": controller,
        "worker_started": False,
        "known": known,
        "cancelled": True,
        "success": False,
        "power_assertion_released": True,
        "final_same_identities": {name: False for name in known},
    }
    for service in ["work"] + (["power"] if known else []):
        target = f"gui/{plan['uid']}/{intent['label']}.{service}"
        science.put(
            out / (service + "-cleanup-after.process.json"),
            {
                "argv": ["/bin/launchctl", "print", target],
                "returncode": 113,
                "raw_wait_status": 113 * 256,
            },
        )
        completion["cleanup" if service == "work" else "power_cleanup"] = {
            "target": target,
            "print_after": 113,
        }
    registrations = [] if not known else ["power-bootstrap", "power-kickstart"]
    if phase == "before-kick":
        registrations.append("work-bootstrap")
        science.put(
            out / "work-loaded-idle.process.json",
            {"returncode": 0, "raw_wait_status": 0},
        )
        (out / "work-loaded-idle.stdout").write_bytes(
            b"state = not running\nruns = 0\n"
        )
    for name in registrations:
        service, operation = name.split("-")
        argv = (
            [
                "/bin/launchctl",
                "bootstrap",
                f"gui/{plan['uid']}",
                str(
                    out / ("supervisor" if service == "work" else "power") / "job.plist"
                ),
            ]
            if operation == "bootstrap"
            else [
                "/bin/launchctl",
                "kickstart",
                f"gui/{plan['uid']}/{intent['label']}.{service}",
            ]
        )
        science.put(
            out / (name + ".process.json"),
            {
                "argv": argv,
                "raw_wait_status": 0,
                "returncode": 0,
                "registration_error": None,
                "registration": {"responsible_pid": app["pid"], "identity": controller},
            },
        )
    if known:
        (out / "power-assertions-start.stdout").write_bytes(
            b"pid 300(caffeinate): asserted\n"
        )
        science.put(
            out / "power-admission.json",
            {
                "identity": power,
                "native_owner": app,
                "argv": ["/usr/bin/caffeinate", "-i", "-w", str(app["pid"])],
                "assertions": science.filepin(out / "power-assertions-start.stdout"),
            },
        )
    science.put(
        out / "power-assertions-final.process.json",
        {"raw_wait_status": 0, "returncode": 0},
    )
    (out / "power-assertions-final.stdout").write_bytes(b"no owned assertions\n")
    science.put(out / "owner-completion.json", completion)
    science.put(
        out / "native-owner-terminal.json",
        {
            "owner_pid": app["pid"],
            "controller_pid": controller["pid"],
            "termination_reason": 1,
            "termination_status": 2,
        },
    )
    return path, pin


@pytest.mark.parametrize("phase", ["before-power", "before-bootstrap", "before-kick"])
def test_cold_audit_replays_unstarted_cancel_without_fabricated_worker_exit(
    science: ModuleType, artificial: tuple[Path, Record], phase: str
) -> None:
    path, pin = saved_startup_cancel(science, artificial, phase)
    result = science.audit(path, pin)
    assert result == {
        "mode": "artificial",
        "worker_started": False,
        "raw_wait_status": None,
        "returncode": None,
        "cancelled": True,
        "success": False,
        "cleanup_absent": True,
    }


@pytest.mark.parametrize(
    "damage",
    [
        "cancel-pin",
        "phase",
        "worker",
        "kick",
        "cleanup-raw",
        "native-exit",
        "assertion",
        "registration",
        "idle",
        "known",
    ],
)
def test_cold_unstarted_cancel_refuses_changed_saved_operands(
    science: ModuleType, artificial: tuple[Path, Record], damage: str
) -> None:
    path, pin = saved_startup_cancel(science, artificial, "before-kick")
    out = path.parent

    def change(relative: str, key: str, value: object) -> None:
        target = out / relative
        document = science.read(target)
        document[key] = value
        target.write_bytes(owner.encode(document))

    if damage == "cancel-pin":
        change("cancel.json", "intent_sha256", "0" * 64)
    elif damage == "phase":
        change("cancel-before-start.json", "phase", "before-power")
    elif damage == "worker":
        (out / "supervisor/worker.stdout").write_bytes(b"unexpected physical payload")
    elif damage == "kick":
        science.put(out / "work-kickstart.process.json", {"returncode": 0})
    elif damage == "cleanup-raw":
        change("work-cleanup-after.process.json", "raw_wait_status", 0)
    elif damage == "native-exit":
        change("native-owner-terminal.json", "termination_status", 0)
    elif damage == "assertion":
        (out / "power-assertions-start.stdout").write_bytes(b"no owned assertion\n")
    elif damage == "registration":
        change("work-bootstrap.process.json", "registration", {"responsible_pid": 999})
    elif damage == "idle":
        (out / "work-loaded-idle.stdout").write_bytes(
            b"state = not running\nruns = 1\n"
        )
    else:
        completion = science.read(out / "owner-completion.json")
        change("owner-completion.json", "known", {**completion["known"], "worker": {}})
    with pytest.raises(ValueError):
        science.audit(path, pin)


def saved_progress(
    science: ModuleType, artificial: tuple[Path, Record]
) -> tuple[Record, Record]:
    path, intent = artificial
    out = path.parent
    expected = {
        "native_owner": process(200, 1, 20, ["manufactured-native"], [401, 402]),
        "controller": process(201, 200, 21, [sys.executable], [401, 402]),
        "observer": process(210, 1, 22, [sys.executable], [501, 502]),
        "worker": process(211, 210, 23, [sys.executable], [501, 502]),
        "power": process(220, 1, 24, ["manufactured-power"], [601, 602]),
    }
    science.put(
        out / "live-admission.json",
        {key: expected[key] for key in ("native_owner", "controller")},
    )
    science.put(
        out / "work-release.json",
        {"known": {key: expected[key] for key in ("observer", "worker", "power")}},
    )
    operands = []
    for index in range(4):
        target = out / f"heartbeat-{index:05d}.json"
        science.put(
            target,
            {
                "index": index,
                "pid": 211,
                "time_ns": index + 10,
                "scientific_authority": False,
            },
        )
        operands.append(science.filepin(target))
    samples = []
    for index, count in enumerate((2, 4)):
        frame = {
            "time_ns": 100 + index,
            "monotonic_ns": 1_000_000_000 + index * 31_000_000_000,
            "heartbeats": count,
            "heartbeat_operands": operands[:count],
            "observed_identities": expected,
            "same_identities": {name: True for name in expected},
        }
        target = out / f"sample-{index}.json"
        science.put(target, frame)
        samples.append(science.filepin(target))
    return {"samples": samples}, intent


def test_progress_cold_replays_exact_process_observations_and_heartbeat_bytes(
    science: ModuleType, artificial: tuple[Path, Record]
) -> None:
    report, intent = saved_progress(science, artificial)
    science.progress(report, intent)


@pytest.mark.parametrize(
    "damage",
    ["birth", "power", "count", "pid", "index", "authority", "prefix", "flag", "clock"],
)
def test_progress_refuses_flags_that_contradict_raw_saved_observations(
    science: ModuleType, artificial: tuple[Path, Record], damage: str
) -> None:
    report, intent = saved_progress(science, artificial)
    target = science.verify(report["samples"][1])
    frame = science.read(target)
    if damage == "birth":
        frame["observed_identities"]["worker"]["birth"][0] += 1
    elif damage == "power":
        del frame["observed_identities"]["power"]
    elif damage == "count":
        frame["heartbeats"] += 1
    elif damage in ("pid", "index", "authority"):
        heartbeat = science.verify(frame["heartbeat_operands"][2])
        value = science.read(heartbeat)
        key, replacement = {
            "pid": ("pid", 999),
            "index": ("index", 99),
            "authority": ("scientific_authority", True),
        }[damage]
        value[key] = replacement
        heartbeat.write_bytes(owner.encode(value))
        frame["heartbeat_operands"][2] = science.filepin(heartbeat)
    elif damage == "prefix":
        frame["heartbeat_operands"].reverse()
    elif damage == "flag":
        frame["same_identities"]["worker"] = False
    else:
        frame["monotonic_ns"] = 1_000_000_000
    target.write_bytes(owner.encode(frame))
    report["samples"][1] = science.filepin(target)
    with pytest.raises(ValueError):
        science.progress(report, intent)


def test_native_compact_json_receipt_does_not_require_project_whitespace(
    science: ModuleType, tmp_path: Path
) -> None:
    path = tmp_path / "native-terminal.json"
    path.write_bytes(
        b'{"owner_pid":200,"controller_pid":201,"termination_reason":1,"termination_status":2}'
    )
    assert science.read(path) == {
        "owner_pid": 200,
        "controller_pid": 201,
        "termination_reason": 1,
        "termination_status": 2,
    }
    path.write_bytes(b"[]")
    with pytest.raises(ValueError, match="document must be an object"):
        science.read(path)

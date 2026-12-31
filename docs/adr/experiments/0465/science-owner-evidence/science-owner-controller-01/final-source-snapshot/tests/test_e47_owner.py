"""Manufactured raw OS operands for the common owner validator; no dispatch."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import plistlib
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e37.inputs import read
from space_nav.research_e47 import owner

REPO = Path(__file__).resolve().parents[1]
Record = dict[str, Any]


def desc(path: Path) -> Record:
    return {"path": str(path), "sha256": file_sha256(path)}


def put(path: Path, value: Any) -> Record:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encode(value))
    return desc(path)


def process(pid: int, ppid: int, birth: int, argv: list[str], coalitions: list[int]) -> Record:
    return {"pid": pid, "ppid": ppid, "birth": [birth, 0],
            "executable": owner.runtime()["executable"], "argv": argv, "coalitions": coalitions}


def facts(plan: Record, path: Path, planpin: str, helperdesc: Record, argv: list[str]) -> Record:
    """Return manufactured OS facts with the exact production observation shape."""
    helper = helperdesc["path"]
    args = [plan["argv"][0], "-I", helper, str(path)]
    parent = process(2101, 1, 100, args, [701, 702])
    worker = process(2102, 2101, 101, argv, [701, 702])
    target = f"gui/{plan['uid']}/{plan['label']}"
    printed = (target + " = {\n pid = 2101\n path = " + str(Path(plan["output"]) / "job.plist")
               + "\n arguments = {\n" + "\n".join(args) + "\n }\n}\n")
    started = {"schema": owner.PLAN, "plan_sha256": planpin, "helper_sha256": helperdesc["sha256"],
        "identity": parent, "argv": [helper, str(path)], "launchctl_target": target,
        "launchctl_print": printed}
    app = deepcopy(plan["interactive_app_identity"])
    return {"runtime": owner.runtime(), "self": worker, "parent": parent, "app": app,
        "app_executable_sha256": file_sha256(Path(app["executable"])), "job_print": printed,
        "job_plist": owner.plist(plan, Path(helper), path), "observer_started": started}


def make_proof(root: Path, repo: Path = REPO) -> tuple[Record, Record]:
    """Build all five raw cases and six cleanup operations without starting jobs."""
    root.mkdir(parents=True, exist_ok=True)
    helper = desc(repo / "src/space_nav/research_e47/one_shot.py")
    app_path = root / "artificial-client"
    app_path.write_bytes(b"manufactured app bytes, never executed\n")
    app = process(1101, 1, 20, [str(app_path)], [501, 502])
    app["executable"] = str(app_path)
    template = put(root / "template.json", owner.TEMPLATE)
    runtime = put(root / "runtime.json", owner.runtime())
    cases: Record = {}
    jobs, operations = [], []
    for name in ("app_quit_relaunch", "explicit_cancel", "worker_death", "observer_death", "duplicates"):
        artifacts: list[Record] = []
        case_facts: Record = {}
        for selected in (("active", "consumed") if name == "duplicates" else (name,)):
            folder = root / selected
            value = {"schema": owner.PLAN, "label": "org.ariadna.manufactured." + selected,
                "uid": owner.runtime()["uid"], "argv": [owner.runtime()["executable"], "-IB", "manufactured-worker"],
                "cwd": str(repo), "output": str(folder), "qualification_sha256": "a" * 64,
                "proposal_sha256": "b" * 64, "interactive_app_identity": deepcopy(app)}
            plan_desc = put(folder / "plan.json", value)
            raw = facts(value, folder / "plan.json", plan_desc["sha256"], helper, value["argv"])
            artifacts += [plan_desc, put(folder / "observer-start.json", raw["observer_started"])]
            plist_path = folder / "job.plist"
            plist_path.write_bytes(plistlib.dumps(raw["job_plist"]))
            artifacts.append(desc(plist_path))
            artifacts.append(put(folder / "loaded-idle.json", {"worker_started": False,
                "print": "state = not running\nruns = 0\n"}))
            artifacts.append(put(folder / "worker-spawn.json", {"observer_identity": raw["parent"],
                "plan_sha256": plan_desc["sha256"], "argv": value["argv"], "worker_pid": raw["self"]["pid"]}))
            for side in ("stdout", "stderr"):
                stream = folder / ("worker." + side)
                stream.write_bytes(b"")
                artifacts.append(desc(stream))
            code = {"app_quit_relaunch": 0, "explicit_cancel": -15, "worker_death": -9,
                    "observer_death": -9, "active": 41, "consumed": 42}[selected]
            receipt = {"returncode": code, "raw_wait_status": code * 256 if code >= 0 else -code,
                "worker_pid": 2102, "observer_identity": raw["parent"],
                **{"worker_" + side + "_sha256": file_sha256(folder / ("worker." + side))
                   for side in ("stdout", "stderr")}}
            if name == "duplicates":
                artifacts.append(put(folder / "worker-refusal.json", {
                    "reason": "active-lease" if code == 41 else "consumed-authority"}))
                case_facts[selected] = {"receipt": receipt}
            else:
                artifacts.append(put(folder / "worker-ready.json", {"identity": raw["self"]}))
                case_facts = {"observer": raw["parent"], "worker": raw["self"], "receipt": receipt}
                if name == "app_quit_relaunch":
                    second = deepcopy(app)
                    second.update(pid=1102, birth=[21, 0], coalitions=[503, 504])
                    case_facts.update(first_client=app, second_client=second,
                                      heartbeats_before_quit=1, heartbeats_at_relaunch=3)
                    for client in (app, second):
                        for suffix in ("ready", "quit"):
                            artifacts.append(put(folder / f"client-{client['pid']}.{suffix}", client))
                    for ordinal in (1, 2):
                        artifacts.append(put(folder / f"survival-{ordinal}.json", {
                            "heartbeats": ordinal, "observer": raw["parent"], "worker": raw["self"]}))
                else:
                    claim = put(folder / "authority.claim", {"consumed": True, "manufactured": True})
                    artifacts.append(claim)
                    case_facts.update(lease_released=True, status_after="", claim_sha256=claim["sha256"])
                    if name == "explicit_cancel":
                        artifacts.append(put(folder / "cancel-request.json", {"worker_pid": 2102, "signals": [15]}))
                    else:
                        artifacts.append(put(folder / "kill-request.json", {
                            "pid": 2101 if name == "observer_death" else 2102, "signal": 9}))
            if name == "observer_death":
                case_facts["receipt"] = {"observer_exit_receipt_present": False, "no_success_claim": True}
            else:
                artifacts.append(put(folder / "observer-exit.json", receipt))
            target = raw["observer_started"]["launchctl_target"]
            jobs.append({"target": target, "absent": True, "bootout_returncode": 3})
            operations.append({"argv": ["/bin/launchctl", "print", target], "returncode": 113,
                "stdout": "", "stderr": 'Bad request.\nCould not find service "' + value["label"]
                + '" in domain for user gui: ' + str(value["uid"]) + '\n'})
        cases[name] = put(root / (name + ".json"), {"name": name, "facts": case_facts, "artifacts": artifacts})
    proof = {"schema": owner.PROOF, "reviewed": True, "helper_descriptor": helper,
        "template_descriptor": template, "runtime_descriptor": runtime,
        "owner_sha256": file_sha256(repo / "src/space_nav/research_e47/owner.py"), "cases": cases,
        "cleanup": {"jobs": jobs, "operations": put(root / "operations.json", {"operations": operations})},
        "scope": {"artificial": True, "science": False, "no_restart": True, "no_schedule": True,
            "app_quit_relaunch_target": "synthetic-launchservices-client", "interactive_app_identity": app,
            "interactive_app_executable_sha256": file_sha256(app_path)}}
    return put(root / "proof.json", proof), proof


def sources(repo: Path = REPO) -> Record:
    return {name: file_sha256(repo / name) for name in (
        "src/space_nav/research_e47/owner.py", "src/space_nav/research_e47/one_shot.py")}


def concrete(root: Path, proof: Record) -> tuple[Record, Path, str, Record, Record]:
    confirmation, q = root / "confirmation.json", root / "qualification.json"
    put(confirmation, {"manufactured": True})
    put(q, {"manufactured": True})
    value = {"schema": owner.PLAN, "label": "org.ariadna.manufactured.concrete",
        "uid": owner.runtime()["uid"], "cwd": str(REPO), "output": str(root / "run"),
        "qualification_sha256": "a" * 64, "proposal_sha256": "b" * 64,
        "interactive_app_identity": deepcopy(proof["scope"]["interactive_app_identity"])}
    value["argv"] = [owner.runtime()["executable"], "-IB", "-m", "space_nav.research_e47.native_entry",
        "run", value["output"], str(REPO), str(q), "a" * 64, "--confirmation", str(confirmation)]
    path = root / "concrete-plan.json"
    pin = put(path, value)["sha256"]
    expected = {"qualification_sha256": "a" * 64, "proposal_sha256": "b" * 64,
        "repo": str(REPO), "root": value["output"], "qualification_path": str(q),
        "confirmation_path": str(confirmation), "confirmation_sha256": file_sha256(confirmation)}
    raw = facts(value, path, pin, proof["helper_descriptor"],
                owner.native_argv(value, path, pin, expected["confirmation_sha256"]))
    return value, path, pin, raw, expected


def test_common_raw_proof_admission_and_saved_context_replay(tmp_path: Path) -> None:
    descriptor, proof = make_proof(tmp_path)
    assert owner.qualification(REPO, descriptor, sources()) == proof
    value, path, pin, raw, expected = concrete(tmp_path, proof)
    context = owner.admit(value, path, pin, proof, raw, expected)
    assert owner.audit(context, proof, expected) == context


def test_fresh_plan_accepts_relaunched_app_identity(tmp_path: Path) -> None:
    _, proof = make_proof(tmp_path)
    value, path, _, _, expected = concrete(tmp_path, proof)
    value["interactive_app_identity"].update(pid=1200, birth=[30, 0], coalitions=[601, 602])
    pin = put(path, value)["sha256"]
    raw = facts(value, path, pin, proof["helper_descriptor"],
                owner.native_argv(value, path, pin, expected["confirmation_sha256"]))
    assert owner.admit(value, path, pin, proof, raw, expected)["plan"] == value


@pytest.mark.parametrize("damage", ["parent", "birth", "coalitions", "argv", "schedule"])
def test_malformed_observed_owner_refused(tmp_path: Path, damage: str) -> None:
    _, proof = make_proof(tmp_path)
    value, path, pin, raw, expected = concrete(tmp_path, proof)
    if damage == "parent":
        raw["parent"]["ppid"] = 99
    elif damage == "birth":
        raw["self"]["birth"] = [99, 0]
    elif damage == "coalitions":
        raw["self"]["coalitions"] = [999, 1000]
    elif damage == "argv":
        raw["self"]["argv"] = raw["self"]["argv"] + ["unexpected"]
    else:
        raw["job_plist"]["RunAtLoad"] = True
    with pytest.raises(ValueError, match="lifecycle"):
        owner.admit(value, path, pin, proof, raw, expected)


def test_explicit_cancel_label_cannot_mask_raw_sigkill(tmp_path: Path) -> None:
    _, proof = make_proof(tmp_path)
    path = Path(proof["cases"]["explicit_cancel"]["path"])
    report = read(path)
    exit_path = next(Path(a["path"]) for a in report["artifacts"] if Path(a["path"]).name == "observer-exit.json")
    receipt = read(exit_path)
    receipt.update(returncode=-9, raw_wait_status=9)
    replacement = put(exit_path, receipt)
    report["facts"]["receipt"] = receipt
    report["artifacts"] = [replacement if a["path"] == str(exit_path) else a for a in report["artifacts"]]
    proof["cases"]["explicit_cancel"] = put(path, report)
    descriptor = put(tmp_path / "proof.json", proof)
    with pytest.raises(ValueError, match="cancel|signal|lifecycle"):
        owner.qualification(REPO, descriptor, sources())

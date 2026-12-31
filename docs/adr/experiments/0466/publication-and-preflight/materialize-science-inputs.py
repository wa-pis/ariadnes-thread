"""Materialize external first-science inputs from root-supplied actual receipts.

This program never calls project admission, preflight, freeze, launch or a worker.
The final qualified controller must independently admit every produced operand.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys

REPO = Path("/Users/agrudin/dev/my/ariadna")
WORK = Path("/Users/agrudin/ariadna/e47-implementation-20261229")
PYTHON = Path("/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12")
CONTROLLER = REPO / "scripts/e47_science_owner.py"
VALIDATOR = WORK / "pareto-integration-01/hosted-ci-gate-current.py"
INSTALLATION = WORK / "qualification-owner-installation-01"
EVIDENCE = WORK / "science-owner-controller-01/diagnostic-evidence-02.json"
QUALIFICATION = REPO / "docs/adr/experiments/0465-qualification.json"
PROPOSAL = REPO / "docs/adr/experiments/0465/proposal.json"
SOURCE_DIGEST = "a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de"
Q_SHA = "8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40"
PROPOSAL_SHA = "12691ff0f2b91025c97e95e15bc2e9b34e22593699a461eb3156d69126489565"
PINS = {
    CONTROLLER: "8283483d4cdaf055ea51d9de265a088cbe1f44de3a658ef4018821dcadcdc334",
    REPO / "scripts/e47_qualification_owner.py": "960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc",
    VALIDATOR: "9b87c05403367b834ff0d1f01dd72e6e04ae00f7c296ee2b204cef6a8775b620",
    INSTALLATION / "ProductionOwner.app/Contents/MacOS/ProductionOwner": "fbb19d42f8abf6fa01351661a7fc96cfd1b3e7e1c14a43d322a68d847f648326",
    EVIDENCE: "d83e5629dab2fdc049d13f1a47608ed7d080430bf9b5b18407ff0ae7579f1c38",
    QUALIFICATION: Q_SHA,
    PROPOSAL: PROPOSAL_SHA,
    PYTHON: "795d8316b7dabff1c64e56d5f5787caf0fe1b1e18580d34fc3a4956d501475c2",
}


def require(value: object, message: str) -> None:
    if not value:
        raise ValueError(message)


def encode(value: object) -> bytes:
    # Exact maintained owner.encode / helpers.encode format.
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")


def safe(path: Path, *, external: bool = False) -> Path:
    require(path.is_absolute() and ".." not in path.parts, "absolute unlinked path required")
    require(not any(p.is_symlink() for p in (path, *path.parents)), "symlink path refused")
    require(not external or not path.is_relative_to(REPO), "external path required")
    return path


def pin(path: Path) -> dict[str, str]:
    safe(path)
    require(path.is_file(), "regular input file required: " + str(path))
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def checked(path: Path, digest: str, *, external: bool = False) -> dict[str, str]:
    safe(path, external=external)
    require(re.fullmatch("[0-9a-f]{64}", digest), "SHA-256 required")
    value = pin(path)
    require(value["sha256"] == digest, "input pin changed: " + str(path))
    return value


def read(path: Path) -> dict:
    value = json.loads(path.read_bytes())
    require(type(value) is dict, "JSON object required")
    return value


def put(path: Path, value: object) -> None:
    with path.open("xb") as stream:
        stream.write(encode(value))
        stream.flush()
        os.fsync(stream.fileno())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--head", required=True)
    parser.add_argument("--ci-verdict", type=Path, required=True)
    parser.add_argument("--ci-verdict-sha256", required=True)
    parser.add_argument("--preflight", type=Path, required=True)
    parser.add_argument("--preflight-sha256", required=True)
    parser.add_argument("--requester-pid", type=int, required=True)
    parser.add_argument("--owner-output", type=Path, required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, "run with -IB, without -O")
    require(Path(sys.executable).resolve(strict=True) == PYTHON, "qualified Python required")
    require(re.fullmatch("[0-9a-f]{40}", args.head), "actual final HEAD required")
    require(args.requester_pid > 0, "actual live requester PID required; freeze captures its identity")
    require(re.fullmatch(r"org\.ariadna\.e47\.[A-Za-z0-9_.-]{1,130}", args.label), "unsafe label")
    for path, digest in PINS.items():
        checked(path, digest)
    for path in (args.output, args.owner_output):
        safe(path, external=True)
        require(not path.exists() and path.parent.is_dir(), "fresh output with existing parent required")
    require(not args.output.is_relative_to(args.owner_output) and not args.owner_output.is_relative_to(args.output), "distinct materialization and owner directories required")
    ci_descriptor = checked(args.ci_verdict, args.ci_verdict_sha256, external=True)
    flight_descriptor = checked(args.preflight, args.preflight_sha256, external=True)
    q = read(QUALIFICATION)
    require(q["schema"] == "ariadna-e47-continuous-qualification-v1" and q["initial_action"] == "frozen-proposal", "only actual first frozen proposal supported")
    current = {str(p.relative_to(REPO)): pin(p)["sha256"] for p in sorted((REPO / "src/space_nav").rglob("*.py"))}
    require(len(current) == 184 and hashlib.sha256(encode(current)).hexdigest() == SOURCE_DIGEST and current == q["inputs"]["sources"], "qualified source184 differs")
    expected_flight = {"head": args.head, "qualification_sha256": Q_SHA, "proposal_sha256": PROPOSAL_SHA,
        "attempted_arcs": 0, "lifecycle_qualified": True, "runtime_owner_required_before_run": True,
        "proposal_admitted": True, "retained_execution_authorized": False,
        "initial_action": "frozen-proposal", "initial_action_admitted": True}
    require(encode(read(args.preflight)) == encode(expected_flight), "actual zero-arc preflight receipt differs")
    spec = importlib.util.spec_from_file_location("e47_materialization_ci_gate", VALIDATOR)
    require(spec is not None and spec.loader is not None, "CI validator unavailable")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    hosted_ci = validator.validate_ci(REPO, args.head, ci_descriptor)
    remote = subprocess.run(["/usr/bin/git", "-C", str(REPO), "ls-remote", "--heads", "origin", "refs/heads/dev"], stdin=subprocess.DEVNULL, capture_output=True, check=False, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
    require(remote.returncode == 0 and remote.stdout == (args.head + "\trefs/heads/dev\n").encode(), "actual published remote differs")
    standing = q.get("standing_user_authorization")
    require(standing == {"path": "docs/adr/experiments/0460/authorization-update/user-request.txt", "sha256": "0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa"}, "standing authorization differs")
    checked(REPO / standing["path"], standing["sha256"])
    runtime = {"python": list(sys.version_info[:3]), "executable": str(PYTHON), "executable_sha256": PINS[PYTHON],
        "system": platform.system(), "release": platform.release(), "version": platform.version(),
        "machine": platform.machine(), "uid": os.getuid()}
    template = {"schema": "ariadna-e47-retained-confirmation-v1", "qualification_sha256": Q_SHA,
        "proposal_sha256": PROPOSAL_SHA, "first_retained_experiment_authorized": True,
        "full_campaign_authorized": True, "standing_user_authorization": standing, "hosted_ci": hosted_ci}
    args.output.mkdir()
    template_path = args.output / "confirmation-template.json"
    put(template_path, template)
    config = {"schema": "ariadna-e47-science-owner-inputs-v1", "qualification": pin(QUALIFICATION),
        "proposal": pin(PROPOSAL), "source_count": 184, "source_sha256": SOURCE_DIGEST, "runtime": runtime,
        "head": args.head, "confirmation_template": pin(template_path), "preflight": flight_descriptor,
        "hosted_ci": hosted_ci, "ci_validator": pin(VALIDATOR)}
    inputs_path = args.output / "science-inputs.json"
    put(inputs_path, config)
    prefix = [str(PYTHON), "-IB", str(CONTROLLER)]
    freeze = [*prefix, "freeze", "--mode", "science", "--installation", str(INSTALLATION),
        "--output", str(args.owner_output), "--label", args.label, "--requester-pid", str(args.requester_pid),
        "--inputs", str(inputs_path), "--inputs-sha256", pin(inputs_path)["sha256"], "--evidence", str(EVIDENCE)]
    intent_path = str(args.owner_output / "intent.json")
    put(args.output / "commands.json", {"cwd": str(REPO), "freeze_argv": freeze,
        "launch_argv_after_actual_freeze": [*prefix, "launch", intent_path, "<ACTUAL_FREEZE_STDOUT_SHA256>"],
        "audit_argv_after_natural_terminal": [*prefix, "audit", intent_path, "<ACTUAL_FREEZE_STDOUT_SHA256>"],
        "intent": None, "freeze_executed": False, "launch_executed": False})
    put(args.output / "materialization.json", {"schema": "ariadna-e47-science-input-materialization-v1",
        "head": args.head, "qualification": pin(QUALIFICATION), "proposal": pin(PROPOSAL),
        "inputs": pin(inputs_path), "confirmation_template": pin(template_path), "preflight": flight_descriptor,
        "hosted_ci": hosted_ci, "requester_pid_to_observe_at_freeze": args.requester_pid,
        "owner_output": str(args.owner_output), "controller": pin(CONTROLLER), "evidence": pin(EVIDENCE),
        "project_admission_called": False, "preflight_executed": False, "freeze_executed": False,
        "native_launched": False, "physical_arcs": 0, "claims_written": 0,
        "requester_identity": None, "intent": None})
    print(json.dumps({"inputs": pin(inputs_path), "commands": pin(args.output / "commands.json"), "freeze_executed": False, "native_launched": False}, sort_keys=True))


if __name__ == "__main__":
    main()

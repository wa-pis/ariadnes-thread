"""Materialize external0466 all7 model-validation inputs from actual root-supplied receipts.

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
QUALIFICATION = REPO / "docs/adr/experiments/0466-qualification.json"
PARENT = Path("/Users/agrudin/ariadna/e47-science-20261230/pareto-01/run")
PARENT_CHECK = PARENT.parent / "parent-check-01/receipt.json"
COUNTERSIGN = WORK / "pareto01-cold-independent-review-01/countersign.json"
SELECTION = WORK / "next-model-validation-selection-01/selection.json"
PRODUCER = WORK / "derived-selection-q-producer-01/produce-derived-selection.py"
PRODUCER_REVIEW = WORK / "derived-selection-q-producer-independent-review-01/report.json"
SOURCE_DIGEST = "a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de"
PINS = {
    CONTROLLER: "8283483d4cdaf055ea51d9de265a088cbe1f44de3a658ef4018821dcadcdc334",
    REPO / "scripts/e47_qualification_owner.py": "960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc",
    VALIDATOR: "9b87c05403367b834ff0d1f01dd72e6e04ae00f7c296ee2b204cef6a8775b620",
    INSTALLATION / "ProductionOwner.app/Contents/MacOS/ProductionOwner": "fbb19d42f8abf6fa01351661a7fc96cfd1b3e7e1c14a43d322a68d847f648326",
    EVIDENCE: "d83e5629dab2fdc049d13f1a47608ed7d080430bf9b5b18407ff0ae7579f1c38",
    PARENT_CHECK: "0c32d7de019a5f97de7ad22f5e3c3b48b250adc9c407000b343f9f6c987992a7",
    COUNTERSIGN: "482acd7b11c20f75cc4f14085c8eb768c8dab05c588b33ae0d1b2f2f8f75c879",
    SELECTION: "baca9ecbe9993be3b8cecd19c016c04c188a6dd3e39161e06b90d33dd7fedf4b",
    PRODUCER: "e891ada650b9c5629619344fc4e378da5009c11e9bbe7871de1b3f1876087f47",
    PRODUCER_REVIEW: "2be8b5ae071ee078e1eb0e76d9eaec90ab3f6d47ac94a84103734da1a2a3fc54",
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


def descriptor_file(value: object) -> Path:
    require(type(value) is dict and set(value) == {"path", "sha256"}
            and type(value["path"]) is str, "exact Q descriptor required")
    path = Path(value["path"])
    path = path if path.is_absolute() else REPO / path
    checked(path, value["sha256"])
    return path


def selected_lineage(q: dict, proposal_path: Path) -> dict:
    """Check only the actual selected0466 operand chain; no project admission."""
    selected = read(SELECTION)
    require(selected["axes"] == list(range(7)) and selected["action"] == "model-validation",
            "root-selected all7 model-validation differs")
    provenance_path = descriptor_file(q["derived_selection_provenance"])
    provenance = read(provenance_path)
    fresh, lineage = provenance["fresh"], q["lineage"]
    require(provenance["schema"] == "ariadna-e47-derived-selection-provenance-v1"
            and provenance["scope"] == "unchanged184-open-unresolved-model-validation"
            and provenance["producer"] == pin(PRODUCER)
            and provenance["producer_review"] == pin(PRODUCER_REVIEW),
            "exact reviewed derived-selection producer differs")
    require(provenance["historical_qualification"] == selected["actual_inputs"]["qualification"]
            and provenance["historical_published_head"] == "6f523137e440defc64d8fa38eab77f4c5bedfa34"
            and lineage["parent_run"] == fresh["parent_run"] == str(PARENT)
            and fresh["parent_check"] == pin(PARENT_CHECK)
            and fresh["countersign"] == pin(COUNTERSIGN)
            and fresh["science_owner_intent"] == selected["actual_inputs"]["owner_intent"],
            "actual accepted pareto parent lineage differs")
    require(provenance["selection"] == {
                "axes": list(range(7)), "rationale": selected["rationale"],
                "cheaper_scope_inadequacy": selected["cheaper_scope_inadequacy"]},
            "derived selection differs from exact root all7 rationale")
    require(q["proposal_input"] == lineage["seed"] == fresh["seed"]
            and q["proposal"] == fresh["starting_plan"]
            and all(lineage[k] == fresh[k] for k in ("prefix", "seed_review")),
            "new Q does not bind exact actual assembly operands")
    prefix = read(descriptor_file(lineage["prefix"]))
    seed = read(descriptor_file(lineage["seed"]))
    descriptor_file(lineage["seed_review"])
    initial = read(descriptor_file(provenance["initial"]))
    plan = read(proposal_path)
    counter = read(COUNTERSIGN)
    require(prefix["prefix_valid"] is True and prefix["complete"] is False
            and prefix["resume_authorized"] is False
            and counter["checked_prefix_sha256"] == hashlib.sha256(encode(prefix)).hexdigest()
            and counter["accepted_state_sha256"] == hashlib.sha256(encode(prefix["last_state"])).hexdigest(),
            "actual countersigned accepted prefix differs")
    state = prefix["last_state"]
    require(seed["model"] == initial["model"] == state["model"]
            and initial["model"]["kind"] == "coordinate-invalidated"
            and initial["model"]["admitted"] is False
            and initial["model"]["validation_required"] is True
            and seed["center_hex"] == initial["center_hex"] == state["center_hex"]
            and seed["radius_hex"] == initial["radius_hex"] == state["radius_hex"]
            and seed["provenance"]["parent_check"] == pin(PARENT_CHECK)
            and seed["provenance"]["independent_saved_countersign"] == pin(COUNTERSIGN),
            "actual coordinate-invalidated accepted seed changed")
    require(plan["schema"] == "ariadna-e47-starting-validation-plan-v1"
            and plan["purpose"] == "model-validation" and plan["axes"] == list(range(7))
            and plan["admitted"] is True and plan["refusal"] is None
            and plan["rationale"] == selected["rationale"]
            and plan["cheaper_scope_inadequacy"] == selected["cheaper_scope_inadequacy"]
            and plan["state_sha256"] == hashlib.sha256(encode(initial)).hexdigest()
            and plan["model_sha256"] == hashlib.sha256(encode(initial["model"])).hexdigest()
            and all(plan[k] == initial[k] for k in ("center_hex", "radius_hex", "t2", "t3")),
            "actual admitted all7 starting plan differs")
    return {"root_selection": pin(SELECTION), "parent_check": pin(PARENT_CHECK),
            "countersign": pin(COUNTERSIGN), "derived_provenance": pin(provenance_path)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualification-sha256", required=True)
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
    q_sha = checked(QUALIFICATION, args.qualification_sha256)["sha256"]
    q = read(QUALIFICATION)
    require(encode(q) == QUALIFICATION.read_bytes()
            and q["schema"] == "ariadna-e47-continuous-qualification-v1"
            and q["initial_action"] == "model-validation", "only actual0466 model-validation Q supported")
    proposal_path = descriptor_file(q["proposal"])
    proposal_sha = q["proposal"]["sha256"]
    require(encode(read(proposal_path)) == proposal_path.read_bytes(), "canonical actual starting plan required")
    selected_bindings = selected_lineage(q, proposal_path)
    current = {str(p.relative_to(REPO)): pin(p)["sha256"] for p in sorted((REPO / "src/space_nav").rglob("*.py"))}
    require(len(current) == 184 and hashlib.sha256(encode(current)).hexdigest() == SOURCE_DIGEST and current == q["inputs"]["sources"], "qualified source184 differs")
    expected_flight = {"head": args.head, "qualification_sha256": q_sha, "proposal_sha256": proposal_sha,
        "attempted_arcs": 0, "lifecycle_qualified": True, "runtime_owner_required_before_run": True,
        "proposal_admitted": None, "retained_execution_authorized": False,
        "initial_action": "model-validation", "initial_action_admitted": True}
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
    template = {"schema": "ariadna-e47-retained-confirmation-v1", "qualification_sha256": q_sha,
        "proposal_sha256": proposal_sha, "first_retained_experiment_authorized": True,
        "full_campaign_authorized": True, "standing_user_authorization": standing, "hosted_ci": hosted_ci}
    checked(QUALIFICATION, q_sha)
    checked(proposal_path, proposal_sha)
    args.output.mkdir()
    template_path = args.output / "confirmation-template.json"
    put(template_path, template)
    config = {"schema": "ariadna-e47-science-owner-inputs-v1", "qualification": pin(QUALIFICATION),
        "proposal": pin(proposal_path), "source_count": 184, "source_sha256": SOURCE_DIGEST, "runtime": runtime,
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
        "selected_bindings": selected_bindings, "initial_action": "model-validation",
        "head": args.head, "qualification": pin(QUALIFICATION), "proposal": pin(proposal_path),
        "inputs": pin(inputs_path), "confirmation_template": pin(template_path), "preflight": flight_descriptor,
        "hosted_ci": hosted_ci, "requester_pid_to_observe_at_freeze": args.requester_pid,
        "owner_output": str(args.owner_output), "controller": pin(CONTROLLER), "evidence": pin(EVIDENCE),
        "project_admission_called": False, "preflight_executed": False, "freeze_executed": False,
        "native_launched": False, "physical_arcs": 0, "claims_written": 0,
        "requester_identity": None, "intent": None})
    print(json.dumps({"inputs": pin(inputs_path), "commands": pin(args.output / "commands.json"), "freeze_executed": False, "native_launched": False}, sort_keys=True))


if __name__ == "__main__":
    main()

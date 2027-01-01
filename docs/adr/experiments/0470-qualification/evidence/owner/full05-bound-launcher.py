"""Explicit root-operated full qualification steps; default never launches work."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import time
from typing import Any

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "launch-plan.json").read_bytes())
REPO = Path(PLAN["repo"])
FULL = Path(PLAN["full_output"])
STAGE = Path(PLAN["stage"])
PYTHON = PLAN["python"]
OWNER = Path(PLAN["controller"]["path"])
PREFIX = [PYTHON, "-IB", str(OWNER), "--installation", PLAN["installation"]]
RECORDER = Path('/Users/agrudin/ariadna/e47-implementation-20261229/hosted-ci-status-20261230-01/record-command.py')
spec = importlib.util.spec_from_file_location("selected_full_owner", OWNER)
assert spec is not None and spec.loader is not None
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
L.configure_installation(PLAN["installation"])


def put(path: Path, value: object) -> None:
    with path.open("xb") as stream:
        stream.write(L.encode(value))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def support_target(name: str, descriptor: dict[str, str]) -> Path:
    source = Path(descriptor["path"])
    review = Path(PLAN["source_review"])
    return (
        Path("source-review-01") / source.relative_to(review)
        if source.is_relative_to(review)
        else Path(name)
    )


def verify_support(root: Path) -> None:
    for name, descriptor in PLAN["support_operands"].items():
        assert sha(root / support_target(name, descriptor)) == descriptor["sha256"]


def preflight(remote: bool) -> dict[str, Any]:
    for key in (
        "controller",
        "native_binary",
        "evidence",
        "component_proof",
        "bound_delivery",
    ):
        L.verify(PLAN[key])
    for descriptor in PLAN["support_operands"].values():
        L.verify(descriptor)
    assert len(L.sources()) == PLAN["source_count"]
    assert L.digest(L.sources()) == PLAN["source_sha256"]
    assert sha(REPO / ".github/workflows/ci.yml") == PLAN["workflow_sha256"]
    requester = L.identity(PLAN["requester"]["pid"])
    assert requester == PLAN["requester"], "requester PID/birth/identity changed"
    L.evidence(PLAN["evidence"]["path"])
    L.component_proof(PLAN["component_proof"]["path"], L.sources())
    inventory = L.read(Path(PLAN["source_review"]) / "data/inventory.json")
    assert inventory["inputs"]["sources"] == L.sources()
    assert inventory["inputs"]["runtime"] == L.scientific_runtime()
    assert inventory["lifecycle_runtime"] == L.owner.runtime()
    record: dict[str, Any] = {
        "time_ns": time.time_ns(),
        "requester": requester,
        "head": L.git("rev-parse", "HEAD").decode().strip(),
        "status_hex": L.git("status", "--porcelain=v1", "--untracked-files=all").hex(),
        "source_count": len(L.sources()),
        "source_sha256": L.digest(L.sources()),
        "workflow_sha256": sha(REPO / ".github/workflows/ci.yml"),
        "owner_runtime": L.owner.runtime(),
        "scientific_runtime": L.scientific_runtime(),
        "full_output_exists": FULL.exists(),
        "remote_refreshed": remote,
    }
    if remote:
        argv = [
            "/usr/bin/git",
            "-C",
            str(REPO),
            "ls-remote",
            "--exit-code",
            "origin",
            "refs/heads/dev",
        ]
        result = subprocess.run(argv, capture_output=True, check=False)
        record["remote_query"] = {
            "argv": argv,
            "returncode": result.returncode,
            "stdout": result.stdout.decode(),
            "stderr": result.stderr.decode(),
        }
        remote_receipt = HERE / ("remote-query-" + str(time.time_ns()) + ".json")
        put(remote_receipt, record["remote_query"])
        record["remote_query_receipt"] = L.filepin(remote_receipt)
        assert result.returncode == 0
        rows = result.stdout.decode().splitlines()
        assert len(rows) == 1 and rows[0].split()[1] == "refs/heads/dev"
        remote_head = rows[0].split()[0]
        ancestry = subprocess.run(
            [
                "/usr/bin/git",
                "-C",
                str(REPO),
                "merge-base",
                "--is-ancestor",
                remote_head,
                record["head"],
            ],
            capture_output=True,
            check=False,
        )
        record["actual_remote_head"] = remote_head
        record["remote_is_integrated_in_local_head"] = ancestry.returncode == 0
    return record


def intent() -> tuple[Path, str]:
    path = FULL / "intent.json"
    value = L.load_intent(path, sha(path))
    assert value["mode"] == "full" and value["output"] == str(FULL)
    return path, sha(path)


def record(name: str, argv: list[str]) -> dict[str, Any]:
    directory = Path(PLAN["commands_directory"])
    directory.mkdir(exist_ok=True)
    prefix = directory / name
    result = subprocess.run(
        [PYTHON, "-IB", str(RECORDER), str(prefix), *argv], check=False
    )
    receipt = L.read(prefix.with_suffix(".process.json"))
    assert receipt["returncode"] == result.returncode
    assert result.returncode == 0, {"command": name, "receipt": receipt}
    return receipt


def freeze() -> None:
    assert not FULL.exists(), "fresh full directory already exists; preserve it"
    verify_support(STAGE)
    observed = preflight(remote=True)
    put(HERE / "freeze-preflight.json", observed)
    assert observed["remote_is_integrated_in_local_head"], (
        "actual remote advanced outside the selected local history"
    )
    argv = PREFIX + [
        "freeze",
        "--mode",
        "full",
        "--output",
        str(FULL),
        "--label",
        PLAN["label"],
        "--requester-pid",
        str(PLAN["requester"]["pid"]),
        "--source-count",
        str(PLAN["source_count"]),
        "--source-sha256",
        PLAN["source_sha256"],
        "--evidence",
        PLAN["evidence"]["path"],
        "--component-proof",
        PLAN["component_proof"]["path"],
    ]
    record("freeze", argv)
    # freeze() creates its absent output; support must follow it and precede cold/launch.
    for path in sorted(STAGE.iterdir()):
        destination = FULL / path.name
        assert not destination.exists()
        if path.is_dir():
            shutil.copytree(path, destination, symlinks=False)
        else:
            shutil.copyfile(path, destination)
    verify_support(FULL)
    put(
        FULL / "support-inputs.json",
        {
            "plan": L.filepin(HERE / "launch-plan.json"),
            "operands": PLAN["support_operands"],
        },
    )
    path, pin = intent()
    print(
        json.dumps(
            {"intent": {"path": str(path), "sha256": pin}, "support_installed": True},
            sort_keys=True,
        )
    )


def monitor(output: Path) -> None:
    path, pin = intent()
    known: dict[str, Any] = {}
    if (FULL / "live-admission.json").exists():
        live = L.read(FULL / "live-admission.json")
        known.update({name: live[name] for name in ("native_owner", "controller")})
    if (FULL / "release.json").exists():
        known.update(L.read(FULL / "release.json")["identities"])
    if (FULL / "workload-start.json").exists():
        known["make"] = L.read(FULL / "workload-start.json")["identity"]
    observations = {}
    for name, expected in known.items():
        try:
            current = L.identity(expected["pid"])
        except (OSError, ValueError):
            current = None
        observations[name] = {
            "expected": expected,
            "current": current,
            "same_birth_alive": current is not None
            and current["birth"] == expected["birth"],
        }
    log = FULL / "make.stdout"
    tail = ""
    if log.exists():
        with log.open("rb") as stream:
            stream.seek(max(0, log.stat().st_size - 4096))
            tail = stream.read().decode(errors="replace")
    put(
        output,
        {
            "intent": {"path": str(path), "sha256": pin},
            "time_ns": time.time_ns(),
            "observations": observations,
            "make_stdout_bytes": log.stat().st_size if log.exists() else None,
            "make_stdout_tail": tail,
            "files_present": {
                name: (FULL / name).exists()
                for name in (
                    "cold-admission.json",
                    "live-admission.json",
                    "release.json",
                    "before.json",
                    "after.json",
                    "result.json",
                    "owner-completion.json",
                    "native-owner-terminal.json",
                )
            },
            "full_verdict": "pending terminal/raw/freeze/native verification; progress is not PASS",
        },
    )


def audit() -> None:
    verify_support(FULL)
    path, pin = intent()
    terminal = L.read(FULL / "native-owner-terminal.json")
    assert terminal["termination_reason"] == 1 and terminal["termination_status"] == 0
    record("completion-audit", PREFIX + ["audit", str(path), pin])
    cold = L.read(Path(PLAN["commands_directory"]) / "completion-audit.stdout")
    assert cold["success"] is True and cold["cleanup_complete"] is True
    record(
        "root-verdict",
        [
            PYTHON,
            "-IB",
            str(FULL / "validate-full-for-retention-v3.py"),
            sha(FULL / "retain-e47.py"),
            "docs/adr/experiments/0467-qualification",
            "docs/adr/experiments/0467-base-qualification.json",
        ],
    )
    verdict = L.read(Path(PLAN["commands_directory"]) / "root-verdict.stdout")
    assert verdict["passed"] is True
    print(
        json.dumps(
            {
                "root_verdict": L.filepin(
                    Path(PLAN["commands_directory"]) / "root-verdict.stdout"
                ),
                "passed": True,
            },
            sort_keys=True,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "show",
            "preflight",
            "prepare",
            "freeze",
            "cold",
            "launch",
            "monitor",
            "audit",
        ),
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "show":
        print(
            json.dumps(
                {
                    "full": str(FULL),
                    "owner_prefix": PREFIX,
                    "freeze_flags": {
                        key: PLAN[key]
                        for key in (
                            "label",
                            "source_count",
                            "source_sha256",
                            "workflow_sha256",
                        )
                    },
                    "retainer_sha256": PLAN["support_operands"]["retain-e47.py"][
                        "sha256"
                    ],
                    "intent_or_workload_created": False,
                },
                sort_keys=True,
            )
        )
    elif args.command == "preflight":
        assert args.output is not None
        observed = preflight(remote=True)
        put(args.output, observed)
        assert observed["remote_is_integrated_in_local_head"], (
            "actual remote advanced outside the selected local history"
        )
    elif args.command == "prepare":
        assert not FULL.exists() and not STAGE.exists()
        preflight(remote=False)
        STAGE.mkdir()
        for name, descriptor in PLAN["support_operands"].items():
            target = STAGE / support_target(name, descriptor)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(descriptor["path"], target)
        verify_support(STAGE)
        print(
            json.dumps(
                {
                    "stage": str(STAGE),
                    "files": len(PLAN["support_operands"]),
                    "actual_full_output_exists": FULL.exists(),
                },
                sort_keys=True,
            )
        )
    elif args.command == "freeze":
        freeze()
    elif args.command in ("cold", "launch"):
        verify_support(FULL)
        path, pin = intent()
        record(args.command, PREFIX + [args.command, str(path), pin])
        if args.command == "cold":
            value = L.read(Path(PLAN["commands_directory"]) / "cold.stdout")
            assert value["ready"] is True and value["mode"] == "full"
    elif args.command == "monitor":
        assert args.output is not None
        monitor(args.output)
    elif args.command == "audit":
        audit()


if __name__ == "__main__":
    main()

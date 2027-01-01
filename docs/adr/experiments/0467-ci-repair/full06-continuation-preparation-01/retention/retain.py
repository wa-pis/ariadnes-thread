"""Exclusive selected small-file retention after genuine Full06/base-retainer success.

No subprocess, project import, native work, signals, Git staging or claim writes.
The root must review actual operands and release the full freeze before --copy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat

HERE = Path(__file__).absolute().parent
WORK = Path("/Users/agrudin/ariadna/e47-implementation-20261229")
REPO = Path("/Users/agrudin/dev/my/ariadna")
FULL = WORK / "numerical-ci-qualification-20261231-06"
CONT = "docs/adr/experiments/0467-ci-repair/full06-continuation-preparation-01"
OPS = "docs/adr/experiments/0468-ci-storage/full06-operational-01"
BASE = REPO / "docs/adr/experiments/0467-base-qualification.json"
BASE_DATA = "docs/adr/experiments/0467-qualification"
PYTHON = "/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12"
INTENT_SHA = "4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5"
SOURCE_SHA = "a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de"
RETAINER_SHA = "af36ebbca9e560bb873bed982ffcea9b15f07537c6cd2e9a45a205c8b03f20b0"
WORKFLOW_SHA = "4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae"
EXTRA = WORK / "full06-extra-system-sleep-assertion-01"
PATHSPEC = WORK / "full06-first-postterminal-handoff-01/local-x-pathspec.nul"
PATHSPEC_SHA = "3893fbe8b9fb4954ca121ce1455ca56b0f99d111ac3593ef5a2f499e6826b8a2"
DOCS = {"CURRENT_STATE.md", "openspec/ROADMAP.md",
        "openspec/changes/refine-physical-trajectory/design.md",
        "openspec/changes/refine-physical-trajectory/proposal.md",
        "openspec/changes/refine-physical-trajectory/tasks.md",
        "docs/adr/0466-retain-pareto-pair-and-select-full-response-validation.md",
        "docs/adr/0467-partition-portable-ci-with-an-exact-union.md",
        "docs/adr/0468-preserve-independent-test-archives-with-cow.md",
        "docs/adr/README.md"}


def need(value: object, message: str) -> None:
    if not value:
        raise ValueError(message)


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def safe(path: Path) -> Path:
    need(path.is_absolute() and ".." not in path.parts
         and not any(p.is_symlink() for p in (path, *path.parents)), "unlinked absolute path required")
    return path


def relative(value: str) -> str:
    p = PurePosixPath(value)
    need(type(value) is str and value not in ("", ".") and not p.is_absolute()
         and ".." not in p.parts and str(p) == value, "exact relative file name required")
    return value


def descriptor(path: Path) -> dict:
    safe(path)
    need(stat.S_ISREG(path.lstat().st_mode), "regular file required")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"path": str(path), "sha256": digest}


def pin(value: dict) -> Path:
    need(type(value) is dict and set(value) == {"path", "sha256"}
         and type(value["path"]) is str and type(value["sha256"]) is str,
         "filled exact descriptor required")
    path = Path(value["path"])
    need(descriptor(path) == value, "saved bytes changed: " + str(path))
    return path


def read(path: Path) -> dict:
    value = json.loads(path.read_bytes())
    need(type(value) is dict, "JSON object required")
    return value


def capture(value: dict) -> tuple[dict, bytes, bytes]:
    need(type(value) is dict and set(value) == {"process", "stdout", "stderr"}, "raw capture required")
    paths = {key: pin(item) for key, item in value.items()}
    result = read(paths["process"])
    need(type(result["raw_wait_status"]) is int and result["raw_wait_status"] == 0
         and type(result["returncode"]) is int and result["returncode"] == 0,
         "actual natural raw0/return0 required")
    for key in ("stdout", "stderr"):
        need(value[key]["sha256"] == result[key + "_sha256"], "raw stream binding differs")
    return result, paths["stdout"].read_bytes(), paths["stderr"].read_bytes()


def gates(config: dict) -> tuple[dict, dict]:
    # This entire function runs before any directory creation or output open.
    need(config["schema"] == "ariadna-full06-continuation-retention-inputs-v1"
         and config["root_freeze_released_after_successful_base_retainer"] is True,
         "root freeze release after successful last-frozen base retainer remains pending")
    need(pin(config["retention_source"]) == Path(__file__).absolute(), "exact reviewed source required")
    need(pin(config["copy_plan"]) == HERE / "copy-plan.json", "exact selected plan required")
    need(descriptor(FULL / "intent.json")["sha256"] == INTENT_SHA, "Full06 intent differs")
    result, completion = read(pin(config["full_result"])), read(pin(config["owner_completion"]))
    need(Path(config["full_result"]["path"]) == FULL / "result.json"
         and Path(config["owner_completion"]["path"]) == FULL / "owner-completion.json", "Full06 only")
    need(result["schema"] == "ariadna-full-qualification-work-result-v1"
         and result["mode"] == "full" and result["intent_sha256"] == INTENT_SHA
         and result["success"] is True and result["frozen_checkout"] is True
         and result["diagnostic_lifecycle_frozen"] is True and result["cancelled_signals"] == []
         and type(result["exit_code"]) is int and result["exit_code"] == 0
         and type(result["raw_wait_status"]) is int and result["raw_wait_status"] == 0
         and result["source_count"] == 184 and result["source_sha256"] == SOURCE_SHA,
         "actual successful frozen Full06 required")
    need(completion["schema"] == "ariadna-finite-owner-completion-v1"
         and completion["intent_sha256"] == INTENT_SHA and completion["success"] is True
         and completion["cancelled"] is False and completion["worker_result"] == result
         and completion["power_assertion_released"] is True
         and completion["receipt"]["raw_wait_status"] == 0 and completion["receipt"]["returncode"] == 0
         and set(completion["final_same_identities"]) == {"observer", "worker", "power"}
         and all(value is False for value in completion["final_same_identities"].values())
         and len(completion["cleanup"]) == 2
         and all(item["print_after"] == 113 for item in completion["cleanup"]), "actual owner cleanup required")
    terminal = read(pin(config["native_terminal"]))
    need(Path(config["native_terminal"]["path"]) == FULL / "native-owner-terminal.json"
         and terminal["termination_status"] == 0
         and terminal["owner_pid"] == completion["native_owner"]["pid"]
         and terminal["controller_pid"] == completion["controller"]["pid"], "native terminal differs")
    before, after = read(FULL / "before.json"), read(FULL / "after.json")
    need(before == after and before["files"][".github/workflows/ci.yml"]["sha256"] == WORKFLOW_SHA,
         "original full before/after closure differs")
    qpath = pin(config["base_qualification"])
    need(qpath == BASE, "new Full06 base Q0467 required")
    q = read(qpath)
    need(q["initial_action"] == "frozen-proposal" and q["qualification_only"] is True
         and q["retained_executed"] is False and q["physical_validation"] is False
         and q["target_closure"] is False and len(q["inputs"]["sources"]) == 184
         and hashlib.sha256(encode(q["inputs"]["sources"])).hexdigest() == SOURCE_SHA,
         "actual qualification-only source184 base required")
    rcpath = pin(config["base_retainer_config"])
    rc = read(rcpath)
    need(rc["full"] == str(FULL) and rc["repo"] == str(REPO)
         and rc["ready_for_retention"] is True and rc["pending_external_inputs"] == []
         and rc["root_make_exit_and_frozen_verdict_confirmed"] is True
         and rc["qualification_relative"] == str(BASE.relative_to(REPO))
         and rc["output_relative"] == BASE_DATA and rc["workflow_sha256"] == WORKFLOW_SHA
         and pin(rc["retainer"]) == FULL / "retain-e47.py"
         and rc["retainer"]["sha256"] == RETAINER_SHA, "bound final Full06 base-retainer config required")
    raw, stdout, stderr = capture(config["base_retainer_capture"])
    need(raw["argv"] == [PYTHON, "-IB", str(FULL / "retain-e47.py"), str(rcpath)]
         and stderr == b"", "actual base-retainer argv/raw differs")
    retained = json.loads(stdout)
    need(retained["qualification"] == str(BASE)
         and retained["sha256"] == config["base_qualification"]["sha256"]
         and retained["source_count"] == 184
         and retained["same_generation_native_packages"] is True
         and retained["saved_receipt_replayed"] is True and retained["scientific_imports"] == 0
         and retained["native_recollected"] is False and retained["claims_consumed"] == 0
         and retained["retained_mission_dispatch"] is False, "actual saved-only retainer success required")
    start = read(EXTRA / "start.json")
    extra, _, _ = capture(config["extra_actor_capture"])
    need(start["watched_identity"] == completion["known"]["observer"]
         and extra["argv"] == start["argv"] == ["/usr/bin/caffeinate", "-s", "-w", "46628"]
         and extra["pid"] == 53260, "actual self-ending extra actor terminal required")
    for key, suffix in (("process", "process.json"), ("stdout", "stdout"), ("stderr", "stderr")):
        need(Path(config["extra_actor_capture"][key]["path"]) == EXTRA / ("assertion." + suffix),
             "original extra actor receipt/streams required")
    members = read(pin(config["base_members"]))
    need(Path(config["base_members"]["path"]) == REPO / BASE_DATA / "members.json"
         and members["schema"] == "ariadna-e47-qualification-retention-members-v1", "actual base members required")
    return q, members


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--config-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--copy", required=True, action="store_true")
    args = parser.parse_args()
    config_path = pin({"path": str(args.config), "sha256": args.config_sha256})
    config = read(config_path)
    _, base_members = gates(config)
    plan = read(pin(config["copy_plan"]))
    need(plan["schema"] == "ariadna-full06-continuation-retention-plan-v1"
         and plan["canonical_roots"] == [CONT, OPS], "selected exact plan required")
    previous_map = pin(plan["existing_canonical_packet"])
    rows = list(plan["members"])
    for name in ("retain.py", "copy-plan.json"):
        source = HERE / name
        rows.append({"source": descriptor(source), "bytes": source.stat().st_size,
                     "target": CONT + "/retention/" + name, "role": "inert-source-copy" if source.suffix == ".py" else "preparation-evidence"})
    rows.append({"source": descriptor(config_path), "bytes": config_path.stat().st_size,
                 "target": CONT + "/retention/config.actual.json", "role": "actual-root-bindings"})
    for key, suffix in (("process", "process.json"), ("stdout", "stdout"), ("stderr", "stderr")):
        source = pin(config["extra_actor_capture"][key])
        rows.append({"source": descriptor(source), "bytes": source.stat().st_size,
                     "target": OPS + "/extra-power-start/assertion." + suffix, "role": "actual-terminal-evidence"})
    need(len({row["target"] for row in rows}) == len(rows), "duplicate destinations refused")
    for row in rows:
        source, target = pin(row["source"]), REPO / relative(row["target"])
        need(source.is_relative_to(WORK) and source.stat().st_size == row["bytes"]
             and row["bytes"] < 2_000_000 and any(target.is_relative_to(REPO / root) for root in (CONT, OPS))
             and not safe(target).exists(), "exclusive selected small-file copy required")
    need(not (REPO / CONT).exists() and not (REPO / OPS).exists(), "both new canonical roots must be absent")
    out = safe(args.output)
    need(out.parent == WORK and not out.exists(), "fresh direct external report directory required")
    need(descriptor(PATHSPEC)["sha256"] == PATHSPEC_SHA, "original 777-path NUL changed")
    raw_paths = PATHSPEC.read_bytes().split(b"\0")
    need(raw_paths[-1] == b"", "original pathspec requires final NUL")
    paths = set()
    for value in raw_paths[:-1]:
        name = relative(value.decode())
        if name == BASE_DATA:
            for child, value in base_members["files"].items():
                child = relative(child)
                path = safe(REPO / BASE_DATA / child)
                need(stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size == value["bytes"], "retained base path/size differs")
                paths.add(BASE_DATA + "/" + child)
            paths.add(BASE_DATA + "/members.json")
        else:
            need(stat.S_ISREG(safe(REPO / name).lstat().st_mode), "original pathspec file missing")
            paths.add(name)
    for value in config["additional_publication_documents"]:
        path = pin(value)
        name = str(path.relative_to(REPO))
        need(name in DOCS, "only explicit actual nine publication documents may be appended")
        paths.add(name)
    # Every prerequisite above must pass before the first mkdir/write.
    out.mkdir()
    completed = []
    try:
        for row in rows:
            source, target = pin(row["source"]), REPO / row["target"]
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open("rb") as src, target.open("xb") as dst:
                for block in iter(lambda: src.read(1024 * 1024), b""):
                    dst.write(block)
            need(descriptor(target)["sha256"] == row["source"]["sha256"]
                 and descriptor(source) == row["source"], "source/destination bytes differ")
            completed.append(row)
            paths.add(row["target"])
        for row in rows:
            pin(row["source"])
        need(descriptor(previous_map) == plan["existing_canonical_packet"], "prior canonical packet changed")
        mapping = REPO / CONT / "retention-map.json"
        with mapping.open("xb") as stream:
            stream.write(encode({"schema": "ariadna-full06-selected-evidence-retention-v1", "members": completed,
                "file_count": len(completed), "total_bytes": sum(row["bytes"] for row in completed),
                "original_descriptor_paths_rebased": False, "qualification_or_execution_authority": False}))
        paths.add(str(mapping.relative_to(REPO)))
        with (out / "local-x-pathspec.nul").open("xb") as stream:
            stream.write(b"".join(name.encode() + b"\0" for name in sorted(paths)))
        result = {"schema": "ariadna-full06-selected-evidence-retention-result-v1", "copy_completed": True,
            "file_count": len(completed), "total_bytes": sum(row["bytes"] for row in completed),
            "retention_map": descriptor(mapping), "local_x_pathspec": descriptor(out / "local-x-pathspec.nul"),
            "pathspec_count": len(paths), "directory_pathspecs": 0,
            "base_member_paths_stat_checked_against_successful_retainer_manifest": True,
            "large_base_payloads_rehashed": False, "original_descriptor_paths_rebased": False,
            "git_staging_or_commit_performed": False, "claims_written": 0, "native_or_science_dispatches": 0,
            "qualification_or_execution_authority": False}
        with (out / "result.json").open("xb") as stream:
            stream.write(encode(result))
        print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, KeyError) as error:
        with (out / "failure.json").open("xb") as stream:
            stream.write(encode({"error": str(error), "completed": completed, "partial_copies_preserved": True}))
        raise


if __name__ == "__main__":
    main()

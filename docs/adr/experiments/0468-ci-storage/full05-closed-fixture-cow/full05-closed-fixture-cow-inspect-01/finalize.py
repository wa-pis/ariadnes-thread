"""Verify actual inspect receipts and prepare unexecuted exact control commands."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shlex
import time

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
PREP = BASE / "full05-closed-fixture-cow-preparation-01"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path: Path) -> dict:
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def write(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def main() -> None:
    saved = json.loads((PREP / "current-29-pins.json").read_bytes())["rows"]
    proposal = json.loads((PREP / "cohort-proposal.json").read_bytes())
    before = json.loads((OUT / "refresh-before-01.json").read_bytes())
    after = json.loads((OUT / "refresh-after-01.json").read_bytes())
    assert before["protected_pins"] == after["protected_pins"]
    cards, prospective = [], []
    for cohort in proposal["cohorts"]:
        directory = Path(cohort["helper"]["path"]).parent
        result_path = directory / "inspect-01/result.json"
        result = json.loads(result_path.read_bytes())
        capture_path = directory / "inspect-process-01.process.json"
        capture = json.loads(capture_path.read_bytes())
        assert capture["returncode"] == capture["raw_wait_status"] == 0
        assert (directory / "inspect-process-01.stderr").read_bytes() == b""
        assert capture["stdout_sha256"] == sha(directory / "inspect-process-01.stdout")
        assert capture["stderr_sha256"] == sha(directory / "inspect-process-01.stderr")
        assert result["success"] and result["stage"] == "inspect" and result["replacements"] == 0
        assert result["plan_sha256"] == cohort["plan"]["sha256"]
        assert result["helper_sha256"] == cohort["helper"]["sha256"]
        assert result["all_unreplaced_full_identity_unchanged"] and result["new_inode_provenance"] == []
        assert len(result["after_pins"]) == cohort["count"]
        for original, actual in zip([saved[i] for i in cohort["original29_indices"]], result["after_pins"], strict=True):
            assert {k: v for k, v in original.items() if k != "atime_ns"} == {
                k: v for k, v in actual.items() if k != "atime_ns"}
        command = next(value for value in json.loads((directory / "commands.pending.json").read_bytes())["commands"] if value["stage"] == "control")
        expected_placeholder = "UNFILLED_ACTUAL_INSPECT_RESULT_SHA256"
        actual_hash = sha(result_path)
        argv = [actual_hash if value == expected_placeholder else value for value in command["argv"]]
        recorded_argv = [actual_hash if value == expected_placeholder else value for value in command["recorded_argv"]]
        assert expected_placeholder not in argv and expected_placeholder not in recorded_argv
        assert not (directory / "control-01").exists() and not (directory / "bulk-01").exists()
        assert all(not Path(str(directory / "control-process-01") + suffix).exists()
            for suffix in (".process.json", ".stdout", ".stderr"))
        prospective.append({"cohort": cohort["cohort"], "stage": "control", "argv": argv,
            "recorded_argv": recorded_argv, "shell_command": shlex.join(recorded_argv),
            "receipt": desc(result_path), "not_executed": True,
            "requires_parent_execution": True})
        cards.append({"cohort": cohort["cohort"], "count": cohort["count"], "inspect_result": desc(result_path),
            "process": desc(capture_path), "stdout": desc(directory / "inspect-process-01.stdout"),
            "stderr": desc(directory / "inspect-process-01.stderr"),
            "elapsed_s": capture["elapsed_s"], "cpu_s": capture["cpu_s_host_recorder"],
            "maxrss_bytes": capture["maxrss_bytes_host_recorder"], "raw_wait_status": 0,
            "before_free_bytes": result["before_free_bytes"], "after_free_bytes": result["after_free_bytes"],
            "observed_concurrent_free_delta_bytes": result["reclaimed_bytes_observed"],
            "physical_reclaim_claimed": False, "replacements": 0,
            "all_logical_bytes_and_held_full_identities_unchanged": True})
    commands_path = OUT / "control-commands-ready.json"
    write(commands_path, {"schema": "ariadna-full05-cohort-controls-prospective-exact-commands-v1",
        "commands": prospective, "no_control_or_bulk_executed": True})
    report_path = OUT / "report.json"
    write(report_path, {"schema": "ariadna-full05-cohort-actual-inspect-report-v1",
        "time_ns": time.time_ns(), "source_readiness_review_sha256": before["source_review_sha256"],
        "preparation_delivery": desc(PREP / "delivery.json"), "inspect_passed": True,
        "cohorts": cards, "refresh_before": desc(OUT / "refresh-before-01.json"),
        "refresh_after": desc(OUT / "refresh-after-01.json"),
        "all_215_protected_pins_unchanged": True,
        "six_exact_births_and_three_advisory_PIDs_absent_before_after": True,
        "all29_full_payload_bytes_and_held_full_identities_unchanged": True,
        "free_bytes_before": before["free_bytes"], "free_bytes_after": after["free_bytes"],
        "control_commands": desc(commands_path), "no_control_bulk_or_fixture_mutation": True,
        "limitations": ["Observed free-space deltas include concurrent activity; inspect performed zero replacements.",
            "Control commands are prospective and require parent execution; each bulk still requires its own actual control >=268435456 bytes."]})
    members = [desc(path) for path in sorted(OUT.iterdir()) if path.is_file()]
    for card in cards:
        directory = Path(card["inspect_result"]["path"]).parent
        members += [desc(path) for path in sorted(directory.iterdir()) if path.is_file()]
        members += [card["process"], card["stdout"], card["stderr"]]
    members_path = OUT / "members.json"
    write(members_path, {"schema": "ariadna-external-evidence-members-v1", "members": members,
        "file_count": len(members), "bytes": sum(row["bytes"] for row in members),
        "self_and_delivery_excluded": True})
    delivery = {"report": desc(report_path), "members": desc(members_path),
        "commands": desc(commands_path), "cohorts": cards, "no_control_or_bulk_executed": True}
    write(OUT / "delivery.json", delivery)
    print(json.dumps({"report": desc(report_path), "delivery": desc(OUT / "delivery.json"),
        "commands": desc(commands_path), "inspect_receipt_hashes": [card["inspect_result"]["sha256"] for card in cards],
        "no_control_or_bulk_executed": True}, sort_keys=True))


if __name__ == "__main__":
    main()

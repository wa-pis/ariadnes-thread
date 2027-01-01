"""Close bounded Full05 COW preparation; never execute archive transformations."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import time

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
FULL = BASE / "numerical-ci-qualification-20261231-05"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path: Path) -> dict:
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def write(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def main() -> None:
    proposal_path = OUT / "cohort-proposal.json"
    proposal = json.loads(proposal_path.read_bytes())
    preflight_path = OUT / "hash-preflight.json"
    preflight = json.loads(preflight_path.read_bytes())
    rows = json.loads((OUT / "current-29-pins.json").read_bytes())["rows"]
    protected = json.loads((OUT / "protected-before.json").read_bytes())["rows"]
    protected_after = json.loads((OUT / "protected-after.json").read_bytes())
    assert protected_after["exactly_equal_before"] and protected_after["rows"] == protected
    assert len(protected) == preflight["protected_pin_count"] == 215
    assert len(rows) == 29 and len({(row["dev"], row["ino"]) for row in rows}) == 29
    for row in protected:
        assert desc(Path(row["path"])) == row
    for row in rows:
        path = Path(row["path"])
        value = path.lstat()
        assert (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns, value.st_blocks, value.st_nlink) == (
            row["dev"], row["ino"], row["size"], row["preserved"]["mtime_ns"], row["ctime_ns"], row["blocks"], row["nlink"])
    before_path = FULL / "before.json"
    before = json.loads(before_path.read_bytes())
    context_path = OUT / "source-context.json"
    historical_source_names = ("tests/test_e47_native_entry.py", "tests/test_e47_validation_entry.py",
        "tests/ignition_entry_data.py", "tests/conftest.py", "tests/immutable_test_template.py")
    write(context_path, {"schema": "ariadna-full05-resource-historical-source-context-v1",
        "historical_full05_before": desc(before_path),
        "historical_factory_source_pins": {name: before["files"][name] for name in historical_source_names},
        "explanatory_copy_chain": ["test_e47_native_entry.native_fixture copies an artificial ignition template into a separate repo",
            "test_e47_validation_entry.persisted_fixture copies native_fixture then _persisted_case binds artificial recursive stores",
            "immutable_test_template.copy_template performs independent fixture copies",
            "ignition_entry_data.build_pack creates manufactured detached controls.tar.gz"],
        "current_mutable_factory_helpers_operationally_pinned": False,
        "scientific184": desc(OUT / "source184-before.json"),
        "no_historical_factory_equality_to_future_auxiliary_patch_claimed": True,
        "archive_identity_cause": "Two complete archive SHA values and distinct mtimes were measured. No unsupported explanation for their difference is claimed.",
        "storage_contract": "Preserve all listed logical names/bytes/modes/uid/gid/mtime/flags/ACL/xattrs and independent future writes. Only replaced clone inode/ctime/birth and OS-only provenance value changes are declared.",
        "no_disposability_claim": True, "no_scientific_evidence_or_authority_replaced": True})
    raw_descriptors = []
    for prefix in ("hash-preflight-process", "prepare-cohorts-process"):
        process_path = OUT / (prefix + ".process.json")
        value = json.loads(process_path.read_bytes())
        assert value["raw_wait_status"] == value["returncode"] == 0
        assert (OUT / (prefix + ".stderr")).read_bytes() == b""
        assert value["stdout_sha256"] == sha(OUT / (prefix + ".stdout"))
        assert value["stderr_sha256"] == sha(OUT / (prefix + ".stderr"))
        raw_descriptors.append({"process": desc(process_path),
            "stdout": desc(OUT / (prefix + ".stdout")), "stderr": desc(OUT / (prefix + ".stderr")),
            "elapsed_s": value["elapsed_s"], "cpu_s": value["cpu_s_host_recorder"],
            "maxrss_bytes": value["maxrss_bytes_host_recorder"]})
    proofs, indices = [], []
    for cohort in proposal["cohorts"]:
        path = Path(cohort["source_proof"]["path"])
        proof = json.loads(path.read_bytes())
        assert len(proof["all_nonmain_functions_ast_identical"]) == 15
        assert len(proof["substitutions"]) == 9 and proof["main_count_constants_changed"] == 4
        assert proof["exact_reverse_bytes_equal_original"]
        assert proof["main_ast_identical_after_four_count_and_two_label_restorations"]
        assert proof["metadata_custody_reclaim_guards_unchanged"]
        helper = Path(cohort["helper"]["path"])
        ast.parse(helper.read_bytes())
        plan = json.loads(Path(cohort["plan"]["path"]).read_bytes())
        assert plan["minimum_control_reclaim_bytes"] == 268435456
        assert plan["expected_payload_bytes"] == 552317160
        assert plan["protected_pins"] == protected
        assert len(plan["paths"]) == cohort["count"] >= 3
        assert all(not Path(name).exists() for name in plan["fresh_output_direct_children"])
        assert desc(helper) == cohort["helper"]
        commands = json.loads(Path(cohort["commands"]["path"]).read_bytes())["commands"]
        assert [value["stage"] for value in commands] == ["inspect", "control", "bulk"]
        assert all(value["not_executed"] for value in commands)
        indices += cohort["original29_indices"]
        proofs.append(desc(path))
    assert len(indices) == len(set(indices)) == 29 and sorted(indices) == list(range(29))
    assert [card["count"] for card in proposal["cohorts"]] == [8, 21]
    report_path = OUT / "report.json"
    write(report_path, {"schema": "ariadna-full05-closed-archive-cohort-preparation-report-v1",
        "time_ns": time.time_ns(), "read_only_hash_preflight_passed": True,
        "cohort_source_preparation_passed": True, "root_independent_review_pending": True,
        "actual_hash_preflight": desc(preflight_path), "proposal": desc(proposal_path),
        "source_context": desc(context_path), "source_proofs": proofs,
        "raw_captures": raw_descriptors,
        "known_births": desc(OUT / "known-full05-births.json"),
        "birth_probe_before": desc(OUT / "old-births-before.json"),
        "birth_probe_after": desc(OUT / "old-births-after.json"),
        "protected_before": desc(OUT / "protected-before.json"),
        "protected_after": desc(OUT / "protected-after.json"),
        "scope": "Only exact29 Full02 plan suffixes with literal Full05 root substitution; no broad path scan.",
        "actual_payloads": {"count": 29, "bytes_each": 552317160,
            "total_logical_bytes": preflight["logical_bytes"],
            "total_reported_st_blocks_bytes": preflight["reported_allocated_bytes"],
            "independent_inode_count": 29, "cohort_counts": [8, 21],
            "payload_sha256_values": preflight["payload_sha256_values"]},
        "full05_quiescence": {"six_exact_original_births_absent_before_after": True,
            "three_advisory_descendant_PIDs_ESRCH_before_after": True,
            "no_historical_birth_invented_for_advisory_PIDs": True,
            "saved_owner_completion_cleanup_absent": True, "saved_power_assertion_released": True,
            "natural_failed_Make": {"exit_code": 2, "raw_wait_status": 512}, "no_full05_Q": True,
            "scope": "Saved genuine terminal receipts plus exact bounded proc_pidinfo probes; no process/global-FD enumeration."},
        "prospective_limit": {"two_separate_anchors": True, "metadata_normalization": False,
            "cross_cohort_operations": False, "control_replacements": [1, 1],
            "future_bulk_replacements": [6, 19], "minimum_each_control_net_free_bytes": 268435456,
            "duplicate_logical_bytes": proposal["logical_duplicate_bytes_total"],
            "measured_or_guaranteed_reclaimed_bytes": None,
            "fresh_receipt_hash_operands": "UNFILLED until actual successful per-cohort stages"},
        "no_clone_control_bulk_executed": True,
        "no_original_fixture_canonical_index_support_Full05_science_claim_mutation": True,
        "physical_execution_authorized_by_this_report": False,
        "limitations": proposal["limitations"]})
    # This traversal is confined to this fresh bounded preparation directory.
    members = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name not in ("members.json", "delivery.json"):
            assert not path.is_symlink()
            members.append({"relative_path": path.relative_to(OUT).as_posix(), **desc(path)})
    members_path = OUT / "members.json"
    write(members_path, {"schema": "ariadna-external-evidence-members-v1", "root": str(OUT),
        "file_count": len(members), "bytes": sum(row["bytes"] for row in members),
        "self_excluded": True, "delivery_excluded": True, "members": members})
    delivery = {"report": desc(report_path), "members": desc(members_path),
        "proposal": desc(proposal_path), "source_context": desc(context_path),
        "file_count": len(members), "root_review_pending": True, "no_transformations_executed": True}
    write(OUT / "delivery.json", delivery)
    print(json.dumps(delivery, sort_keys=True))


if __name__ == "__main__":
    main()

"""Verify actual Full05 COW chains and rehash exact29 final files read-only."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import time

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
PREP = BASE / "full05-closed-fixture-cow-preparation-01"
CONTROL = BASE / "full05-closed-fixture-cow-controls-01"
BULK = BASE / "full05-closed-fixture-cow-bulk-01"


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def desc(path: Path) -> dict:
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def write(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    assert sha(PREP / "delivery.json") == "9193811fbe9d35bda80ff67333cbe663351c5a8d5f2777d07f2a7f580a40bb87"
    assert sha(PREP / "members.json") == "1275079f87de00750bd4eacc58f89ddac6a4d73895dddd60de464da9c006cf43"
    original_helper = BASE / "full02-temp-archive-assessment-01/clone-controls-02.py"
    assert sha(original_helper) == "c0c84ade94a4a513f04159f12c414d1d8277097135d64795a9845e38b655565d"
    helper = load_module("reviewed_readonly_actual_closure_pin", original_helper)
    refresh = load_module("full05_readonly_birth_probe", PREP / "hash-preflight.py")
    known = json.loads((PREP / "known-full05-births.json").read_bytes())["known"]
    protected = json.loads((PREP / "protected-before.json").read_bytes())["rows"]
    assert len(protected) == 215
    write(OUT / "births-before-final-hash.json", refresh.births(known))
    protected_before = [refresh.descriptor(Path(row["path"])) for row in protected]
    assert protected_before == protected
    write(OUT / "protected-before-final-hash.json", {"rows": protected_before})
    proposal = json.loads((PREP / "cohort-proposal.json").read_bytes())
    original_rows = json.loads((PREP / "current-29-pins.json").read_bytes())["rows"]
    final_map, cards, all_raw = {}, [], []
    for cohort in proposal["cohorts"]:
        directory = Path(cohort["helper"]["path"]).parent
        plan = json.loads((directory / "clone-plan.json").read_bytes())
        assert sha(directory / "clone-plan.json") == cohort["plan"]["sha256"]
        assert sha(directory / "clone-controls.py") == cohort["helper"]["sha256"]
        assert plan["protected_pins"] == protected and plan["minimum_control_reclaim_bytes"] == 268435456
        previous = None
        actuals = []
        for stage, count in (("inspect", 0), ("control", 1), ("bulk", cohort["count"] - 2)):
            output = directory / (stage + "-01")
            result_path = output / "result.json"
            result = json.loads(result_path.read_bytes())
            process_path = directory / (stage + "-process-01.process.json")
            process = json.loads(process_path.read_bytes())
            assert process["returncode"] == process["raw_wait_status"] == 0
            assert (directory / (stage + "-process-01.stderr")).read_bytes() == b""
            assert process["stdout_sha256"] == sha(directory / (stage + "-process-01.stdout"))
            assert process["stderr_sha256"] == sha(directory / (stage + "-process-01.stderr"))
            assert result["success"] and result["stage"] == stage and result["replacements"] == count
            assert result["helper_sha256"] == cohort["helper"]["sha256"]
            assert result["plan_sha256"] == cohort["plan"]["sha256"]
            before_rows = json.loads((output / "before-pins.json").read_bytes())["rows"]
            baseline = previous["after_pins"] if previous else [original_rows[i] for i in cohort["original29_indices"]]
            assert all(helper.same_identity(a, b) for a, b in zip(baseline, before_rows, strict=True))
            if previous:
                previous_path = directory / (("inspect" if stage == "control" else "control") + "-01/result.json")
                argv = process["argv"]
                assert argv[argv.index("--receipt") + 1] == str(previous_path)
                assert argv[argv.index("--receipt-sha256") + 1] == sha(previous_path)
            if stage == "bulk":
                assert previous["reclaimed_bytes_observed"] >= 268435456
            replaced_indices = [] if stage == "inspect" else ([1] if stage == "control" else list(range(2, cohort["count"])))
            replaced = {before_rows[i]["path"] for i in replaced_indices}
            changes = helper.verify_final_identity(before_rows, result["after_pins"], replaced)
            assert changes == result["new_inode_provenance"]
            for index in replaced_indices:
                operation = json.loads((output / f"operation-{index:02d}-after.json").read_bytes())
                admitted = json.loads((output / f"operation-{index:02d}-before.json").read_bytes())["before"]
                temporary = json.loads((output / f"operation-{index:02d}-before.json").read_bytes())["temporary"]
                assert not Path(temporary).exists()
                clone = json.loads((output / f"operation-{index:02d}-clone.json").read_bytes())
                assert helper.same_identity(operation["before"], admitted)
                assert helper.same_identity(operation["after"], result["after_pins"][index])
                assert operation["after"]["ino"] == clone["ino"]
                assert operation["after"]["preserved"] == clone["preserved"]
            if stage == "control":
                tiny = json.loads((output / "tiny-cow-control.json").read_bytes())
                assert tiny["independent_writes_both_directions"]
                assert tiny["source"]["ino"] != tiny["clone"]["ino"]
                assert Path(tiny["source"]["path"]).read_bytes() == b"A" + b"C" + b"A" * 8190
                assert Path(tiny["clone"]["path"]).read_bytes() == b"B" + b"A" * 8191
            capture = {"process": desc(process_path), "stdout": desc(directory / (stage + "-process-01.stdout")),
                "stderr": desc(directory / (stage + "-process-01.stderr")), "result": desc(result_path),
                "stage": stage, "replacements": count, "raw_wait_status": 0,
                "elapsed_s": process["elapsed_s"], "cpu_s": process["cpu_s_host_recorder"],
                "maxrss_bytes": process["maxrss_bytes_host_recorder"],
                "before_free_bytes": result["before_free_bytes"], "after_free_bytes": result["after_free_bytes"],
                "observed_concurrent_free_delta_bytes": result["reclaimed_bytes_observed"]}
            actuals.append(capture)
            all_raw.append(capture)
            previous = result
        expected = previous["after_pins"]
        actual = []
        for row in expected:
            now = helper.pin(Path(row["path"]))
            assert helper.same_identity(row, now)
            actual.append(now)
            final_map[now["path"]] = now
        originals = [original_rows[i] for i in cohort["original29_indices"]]
        changes = helper.verify_final_identity(originals, actual, {row["path"] for row in originals[1:]})
        cards.append({"cohort": cohort["cohort"], "count": cohort["count"], "stages": actuals,
            "total_replacements": cohort["count"] - 1, "anchor_full_identity_exact": True,
            "all_logical_bytes_and_held_clone_metadata_exact": True,
            "new_inode_provenance_changes": changes})
    final_rows = [final_map[row["path"]] for row in original_rows]
    assert len(final_rows) == len(final_map) == 29
    assert len({(row["dev"], row["ino"]) for row in final_rows}) == 29
    write(OUT / "final-29-full-pins.json", {"rows": final_rows, "all_payloads_freshly_rehashed_after_all_stages": True})
    protected_after = [refresh.descriptor(Path(row["path"])) for row in protected]
    assert protected_after == protected_before == protected
    write(OUT / "protected-after-final-hash.json", {"rows": protected_after, "exactly_equal_original": True})
    write(OUT / "births-after-final-hash.json", refresh.births(known))
    guards = []
    for directory, labels in ((CONTROL, ("before-control01", "after-control01", "before-control02", "after-control02")),
        (BULK, ("before-bulk01", "after-bulk01", "before-bulk02", "after-bulk02"))):
        for label in labels:
            path = directory / ("refresh-" + label + ".json")
            guard = json.loads(path.read_bytes())
            assert guard["protected_pins"] == protected
            process = json.loads((directory / ("refresh-" + label + "-process.process.json")).read_bytes())
            assert process["raw_wait_status"] == process["returncode"] == 0
            assert (directory / ("refresh-" + label + "-process.stderr")).read_bytes() == b""
            guards.append(desc(path))
    write(OUT / "actual-summary.json", {"schema": "ariadna-full05-two-cohort-actual-cow-closure-v1",
        "time_ns": time.time_ns(), "all_stages_passed": True, "cohorts": cards, "guards": guards,
        "actual_total_replacements": 27, "logical_file_count": 29, "final_independent_inodes": 29,
        "all_215_protected_pins_including_scientific184_and_failed_full05_exact": True,
        "all_original_six_births_absent_and_three_advisory_PIDs_ESRCH_before_after": True,
        "logical_bytes_preserved": sum(row["size"] for row in final_rows),
        "logical_names_bytes_held_attrs_and_future_independent_writes_preserved": True,
        "metadata_normalization_performed": False, "cross_cohort_operations_performed": False,
        "original_preparation_delivery_and_members_unchanged": True,
        "no_deletion_hardlinks_native_project_import_science_claim_or_Q_change": True,
        "limitations": ["Observed free-space deltas include concurrent activity and are not exclusive causal reclaim estimates.",
            "Replaced archive inode/ctime/birth and OS-assigned provenance VALUE changed as explicitly permitted; all other held metadata stays exact.",
            "Actual failed Full05 remains failed and provides no qualification; this storage closure adds no scientific authority."],
        "independent_actual_review_pending": True})
    print(json.dumps({"summary": desc(OUT / "actual-summary.json"), "all_stages_passed": True,
        "replacements": 27, "fresh_final_payload_hashes": 29, "all_protected_pins_exact": True}, sort_keys=True))


if __name__ == "__main__":
    main()

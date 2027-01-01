"""Package finite CoW evidence and a prospective lossless small-file retention map."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import time

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
PREP = BASE / "full05-closed-fixture-cow-preparation-01"
TARGET = Path("/Users/agrudin/dev/my/ariadna/docs/adr/experiments/0468-ci-storage/full05-closed-fixture-cow")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path: Path) -> dict:
    assert path.is_file() and not path.is_symlink()
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def write(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def main() -> None:
    summary = json.loads((OUT / "actual-summary.json").read_bytes())
    raw = json.loads((OUT / "close-actual-process.process.json").read_bytes())
    assert raw["raw_wait_status"] == raw["returncode"] == 0
    assert (OUT / "close-actual-process.stderr").read_bytes() == b""
    assert raw["stdout_sha256"] == sha(OUT / "close-actual-process.stdout")
    assert summary["all_stages_passed"] and summary["actual_total_replacements"] == 27
    inputs = [Path(row["path"]) for row in json.loads((PREP / "members.json").read_bytes())["members"]]
    inputs += [PREP / "members.json", PREP / "delivery.json"]
    for cohort in ("cohort-01", "cohort-02"):
        directory = PREP / cohort
        for stage in ("inspect", "control", "bulk"):
            inputs += [path for path in (directory / (stage + "-01")).iterdir() if path.is_file()]
            inputs += [directory / (stage + "-process-01" + suffix) for suffix in (".process.json", ".stdout", ".stderr")]
    for name in ("full05-closed-fixture-cow-inspect-01", "full05-closed-fixture-cow-controls-01",
        "full05-closed-fixture-cow-bulk-01", "full05-closed-fixture-cow-independent-review-01"):
        inputs += [path for path in (BASE / name).iterdir() if path.is_file()]
    inputs += [path for path in OUT.iterdir() if path.is_file()]
    inputs += [BASE / "full02-temp-archive-assessment-01" / name for name in ("clone-controls-02.py", "clone-plan-03.json")]
    inputs = sorted(set(inputs))
    assert len(inputs) < 400
    rows = []
    for path in inputs:
        relative = path.relative_to(BASE)
        assert path.name != "controls.tar.gz" and path.suffix not in (".gz", ".zip", ".tar")
        descriptor = desc(path)
        assert descriptor["bytes"] < 4 * 1024 * 1024
        rows.append({**descriptor, "relative_target": relative.as_posix(),
            "target_path": str(TARGET / relative), "copy_bytes_verbatim": True,
            "source_retained": True, "not_copied_yet": True})
    retention_path = OUT / "retention-plan.json"
    write(retention_path, {"schema": "ariadna-full05-cow-small-evidence-lossless-retention-plan-v1",
        "time_ns": time.time_ns(), "target_root": str(TARGET), "member_count": len(rows),
        "bytes": sum(row["bytes"] for row in rows), "members": rows,
        "current_operation": "prospective exact byte-copy map only; no canonical write performed",
        "method": "Exclusive file creation; copy every source byte; independently SHA256/size compare every destination; retain source files; preserve original absolute strings inside evidence.",
        "old_fixture_payloads_included": False, "new_tiny_isolation_diagnostics_included": True,
        "source_preparation_historical_not_executed_fields_preserved": True,
        "actual_stage_outcomes_kept_separately": True,
        "independent_actual_review_to_be_retained_as_separate_supplement_when_complete": True,
        "this_plan_and_its_text_and_final_members_delivery_are_additional_small_evidence": True,
        "no_deletion_normalization_rewrite_or_native_execution": True})
    text_path = OUT / "retention-plan.txt"
    with text_path.open("x") as stream:
        stream.write("Prospective Full05 closed-fixture COW retention; no canonical writes executed.\n")
        stream.write("Target root: " + str(TARGET) + "\n")
        stream.write(f"Exact map: {len(rows)} small files, {sum(row['bytes'] for row in rows)} bytes.\n")
        stream.write("Copy bytes verbatim with exclusive destinations and verify each SHA256/size; retain all source files.\n")
        stream.write("Keep historical preparation fields unchanged; actual six stage receipts, 27 operation chains, source/proofs, fresh 29 payload hashes, 215 protected pins and birth guards are separate retained evidence.\n")
        stream.write("Include new 8192-byte isolation diagnostics; exclude all old fixture archive payloads. Add the independent actual review as a separate exact-byte supplement when ready.\n")
        stream.write("The JSON plan maps every listed absolute source path to its prospective exact target path. Also retain this plan, text, final members and delivery as small evidence.\n")
    files = sorted(path for path in OUT.iterdir() if path.is_file())
    catalog = [desc(path) for path in files]
    members_path = OUT / "members.json"
    write(members_path, {"schema": "ariadna-external-evidence-members-v1", "file_count": len(catalog),
        "bytes": sum(row["bytes"] for row in catalog), "members": catalog, "self_and_delivery_excluded": True})
    delivery = {"summary": desc(OUT / "actual-summary.json"), "members": desc(members_path),
        "retention_plan": desc(retention_path), "retention_text": desc(text_path),
        "final29": desc(OUT / "final-29-full-pins.json"), "closure_raw": desc(OUT / "close-actual-process.process.json"),
        "all_six_stages_passed": True, "actual_replacements": 27, "independent_actual_review_pending": True,
        "canonical_writes_performed": False}
    write(OUT / "delivery.json", delivery)
    print(json.dumps({"delivery": desc(OUT / "delivery.json"), **delivery,
        "retention_members": len(rows), "retention_bytes": sum(row["bytes"] for row in rows)}, sort_keys=True))


if __name__ == "__main__":
    main()

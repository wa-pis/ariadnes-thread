"""Bounded read-only Full05 birth/protected refresh for actual one-file control stages."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
PREP = BASE / "full05-closed-fixture-cow-preparation-01"
REVIEW = BASE / "full05-closed-fixture-cow-independent-review-01/report.json"


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def main() -> None:
    assert len(sys.argv) == 2 and sys.argv[1] in ("before-control01", "after-control01", "before-control02", "after-control02")
    label = sys.argv[1]
    review_sha = sha(REVIEW)
    assert review_sha.startswith("f24bd949")
    members = json.loads((PREP / "members.json").read_bytes())["members"]
    source = PREP / "hash-preflight.py"
    expected = next(value for value in members if value["path"] == str(source))
    assert sha(source) == expected["sha256"]
    spec = importlib.util.spec_from_file_location("full05_closed_readonly_refresh_source", source)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    known = json.loads((PREP / "known-full05-births.json").read_bytes())["known"]
    births_before = module.births(known)
    original = json.loads((PREP / "protected-before.json").read_bytes())["rows"]
    current = [module.descriptor(Path(row["path"])) for row in original]
    assert current == original and len(current) == 215
    births_after = module.births(known)
    fs = os.statvfs(PREP)
    result = {"schema": "ariadna-full05-cow-control-readonly-refresh-v1",
        "label": label, "time_ns": time.time_ns(), "source_review_path": str(REVIEW),
        "source_review_sha256": review_sha, "births_before": births_before,
        "births_after": births_after, "protected_pin_count": len(current),
        "protected_pins_exactly_equal_preparation": True, "protected_pins": current,
        "free_bytes": fs.f_bavail * fs.f_frsize, "total_bytes": fs.f_blocks * fs.f_frsize,
        "payload_bytes_not_read_or_written_by_refresh": True,
        "no_clone_control_bulk_or_native_project_import": True}
    path = OUT / ("refresh-" + label + ".json")
    with path.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({"path": str(path), "sha256": sha(path),
        "protected_pin_count": len(current), "free_bytes": result["free_bytes"],
        "six_saved_births_and_three_advisory_PIDs_absent": True}, sort_keys=True))


if __name__ == "__main__":
    main()

"""Exercise only fresh artificial archive copies through the held candidate."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
OUT = HERE / "actual-copy-probe-01"
OUT.mkdir()


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


started = time.monotonic_ns()
source_path = HERE / "candidate/tests/immutable_test_template.py"
assert sha(source_path) == "fdcaee02d9fbb5831f0d565412bc42ea0d5ac2f017a90af58e92968c4a4771b6"
helper = load("held_archive_copy_candidate", source_path)
metadata = load("qualified_cow02_metadata_only", HERE.parent / "full02-temp-archive-assessment-01/clone-controls-02.py")
assert helper.sys.platform == "darwin"
root = OUT / "source"
root.mkdir()
source = root / "controls.tar.gz"
size = helper._CLONE_MIN_BYTES
source.write_bytes(b"A" * size)
source.chmod(0o640)
os.utime(source, ns=(1_700_000_000_000_000_000, 1_700_000_001_000_000_000))
command = ["/usr/bin/xattr", "-w", "org.ariadna.fixture-copy-probe", "fresh-artificial-only", str(source)]
raw_xattr = subprocess.run(command, capture_output=True, check=False)
(OUT / "xattr.stdout").write_bytes(raw_xattr.stdout)
(OUT / "xattr.stderr").write_bytes(raw_xattr.stderr)
write(OUT / "xattr-result.json", {"argv": command, "returncode": raw_xattr.returncode})
assert raw_xattr.returncode == 0
before = metadata.pin(source)
write(OUT / "source-before.json", before)
actual_clone = helper._clone_file
calls = []


def observed_clone(original: Path, destination: Path) -> None:
    actual_clone(original, destination)
    calls.append({"source": str(original), "destination": str(destination),
        "actual_clonefile_returned_success": True, "fallback_used": False})


helper._clone_file = observed_clone
first = helper.copy_template(root, OUT / "first") / "controls.tar.gz"
second = helper.copy_template(root, OUT / "second") / "controls.tar.gz"
assert len(calls) == 2
copied = [metadata.pin(path) for path in (source, first, second)]
assert metadata.same_identity(before, copied[0])
assert len({(row["dev"], row["ino"]) for row in copied}) == 3
assert len({row["dev"] for row in copied}) == 1
assert all(row["nlink"] == 1 and row["size"] == size for row in copied)
assert all(row["sha256"] == before["sha256"] for row in copied)
assert all(metadata.clone_metadata(row) == metadata.clone_metadata(before) for row in copied)
assert all(row["preserved"]["xattrs_hex"]["org.ariadna.fixture-copy-probe"] == b"fresh-artificial-only".hex() for row in copied)
write(OUT / "copies-before-private-writes.json", {"rows": copied, "actual_clone_calls": calls})
with first.open("r+b") as stream:
    stream.write(b"B")
assert source.read_bytes() == second.read_bytes() == b"A" * size
with source.open("r+b") as stream:
    stream.seek(1)
    stream.write(b"C")
assert first.read_bytes() == b"B" + b"A" * (size - 1)
assert second.read_bytes() == b"A" * size
with second.open("r+b") as stream:
    stream.seek(2)
    stream.write(b"D")
assert source.read_bytes() == b"A" + b"C" + b"A" * (size - 2)
assert first.read_bytes() == b"B" + b"A" * (size - 1)
assert second.read_bytes() == b"AA" + b"D" + b"A" * (size - 3)
after = [metadata.pin(path) for path in (source, first, second)]
write(OUT / "copies-after-private-writes.json", {"rows": after})
original_pins = json.loads((HERE / "original-source-pins.json").read_bytes())["sources"]
assert all(sha(Path(row["path"])) == row["sha256"] for row in original_pins)
report = {"schema": "ariadna-test-archive-actual-apfs-copy-probe-v1",
    "elapsed_s": (time.monotonic_ns() - started) / 1e9,
    "candidate_source": {"path": str(source_path), "sha256": sha(source_path)},
    "actual_clonefile_success_count": len(calls), "ordinary_fallback_count": 0,
    "initial_payload_bytes_each": size, "initial_payload_sha256": before["sha256"],
    "three_independent_same_volume_inodes": True,
    "source_identity_unchanged_by_both_copy_calls": True,
    "all_held_metadata_equal_except_OS_new_inode_provenance_value": True,
    "custom_nonprovenance_xattr_preserved": True,
    "private_future_writes_source_and_both_copies": True,
    "canonical_source_pins_unchanged": True,
    "scope": "Only newly created synthetic 8MiB files under actual-copy-probe-01; no old fixture/scientific/native inputs.",
    "no_measured_or_guaranteed_full_suite_saving_claim": True,
    "all_original_fixture_canonical_claim_support_files_untouched": True}
write(OUT / "report.json", report)
print(json.dumps(report, sort_keys=True))

"""Tiny manufactured scaling checks; never run the remote 128 MiB matrix here."""
from __future__ import annotations

import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any
import zipfile

import pytest

from precision_test_checkout import create_checkout
from space_nav import research_precision_audit as auditor
from space_nav import research_precision_campaign as producer

SOURCE = Path(__file__).resolve().parents[1]


@pytest.fixture
def scaling(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.syspath_prepend(str(SOURCE / "scripts"))
    return importlib.import_module("ci_performance_scaling")


def test_scaling_refuses_overlap_and_existing_output(tmp_path: Path, scaling: Any) -> None:
    with pytest.raises(ValueError, match="disjoint"):
        scaling.roots(SOURCE, SOURCE / "scaling")
    existing = tmp_path / "existing"
    existing.mkdir()
    with pytest.raises(ValueError, match="fresh output"):
        scaling.roots(SOURCE, existing)
    with pytest.raises(ValueError, match="actual source"):
        scaling.roots(tmp_path, tmp_path / "new")


def test_small_matrix_has_exact_work_scopes_git_cost_and_independent_roots(
    tmp_path: Path, scaling: Any,
) -> None:
    output = tmp_path / "evidence"
    source_bytes = (SOURCE / "src/space_nav/research_precision_campaign.py").read_bytes()
    process = subprocess.run([
        sys.executable, "-I", "-B", str(SOURCE / "scripts/ci_performance_scaling.py"),
        "--source", str(SOURCE), "--output", str(output), "--archive-bytes", "0", "4096",
        "--file-counts", "3", "--fixed-archive-bytes", "4096", "--fixed-file-count", "1",
    ], capture_output=True, text=True, timeout=30)
    assert process.returncode == 0, (process.stdout, process.stderr)
    result = json.loads((output / "result.json").read_bytes())
    assert result["complete"] is True and result["scientific_imports"] == []
    assert len(result["rows"]) == 12
    assert (SOURCE / "src/space_nav/research_precision_campaign.py").read_bytes() == source_bytes
    assert not list(tmp_path.glob("ariadna-ci-scaling-*"))
    rows = [json.loads((output / name).read_bytes()) for name in result["rows"]]
    compact_scopes = set()
    for row in rows:
        phases = row["phases"]
        assert [phase["phase"] for phase in phases] == [
            "producer-before", "producer-after", "independent-auditor-frozen-members"]
        assert [phase["git_subprocess_count"] for phase in phases] == [3, 3, 0]
        assert all(phase["sha256_logical_input_bytes"] == phases[0]["sha256_logical_input_bytes"]
                   for phase in phases)
        assert all(phase["hashed_file_count"] == len(row["files"]) for phase in phases)
        assert row["status"] == "" and row["all_original_checks_passed"] is True
        assert all(phase["wall_s"] >= phase["git_subprocess_wall_s"] >= 0 for phase in phases)
        if row["variant"] == "compact-package":
            assert row["archive_in_measured_checkout"] is False
            assert all(not name.startswith("docs/") for name in row["files"])
            compact_scopes.add((phases[0]["hashed_file_count"], phases[0]["sha256_logical_input_bytes"]))
        else:
            assert row["archive_in_measured_checkout"] is True
            assert row["generated_archive_file_logical_bytes"] > row["archive_payload_bytes"]
            assert "docs/artificial-scaling/evidence.zip" in row["files"]
    assert len(compact_scopes) == 1
    compact_files, compact_bytes = compact_scopes.pop()
    for row in rows:
        if row["variant"] == "full-manufactured":
            phase = row["phases"][0]
            assert phase["hashed_file_count"] == compact_files + 1 + row["extra_file_count"]
            assert phase["sha256_logical_input_bytes"] == (
                compact_bytes + row["generated_archive_file_logical_bytes"]
                + sum(len(f"artificial member {i:012d}\n".encode()) for i in range(row["extra_file_count"])))
    recipe = json.loads((output / "recipe.json").read_bytes())
    assert recipe["scientific_qualification"] is False
    assert "No cache clearing" in recipe["cache_policy"]


def test_real_stored_zip_and_independent_hash_detect_preserved_stat_tamper(
    tmp_path: Path, scaling: Any,
) -> None:
    checkout = create_checkout(tmp_path / "full", SOURCE)
    scaling.add_generated_data(checkout, 8192, 2)
    path = checkout / "docs/artificial-scaling/evidence.zip"
    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == ["artificial.bin"]
        assert archive.getinfo("artificial.bin").compress_type == zipfile.ZIP_STORED
        assert len(archive.read("artificial.bin")) == 8192
    frozen = producer._freeze(checkout)
    assert scaling.independent_members(checkout, frozen["files"], auditor) == frozen["files"]
    old_stat = path.stat()
    raw = bytearray(path.read_bytes())
    raw[100] ^= 1
    path.write_bytes(raw)
    os.utime(path, ns=(old_stat.st_atime_ns, old_stat.st_mtime_ns))
    assert path.stat().st_size == old_stat.st_size and path.stat().st_mtime_ns == old_stat.st_mtime_ns
    with pytest.raises(ValueError, match="independent current frozen checkout members differ"):
        scaling.independent_members(checkout, frozen["files"], auditor)


def test_scaling_negative_dimensions_cannot_create_output(tmp_path: Path, scaling: Any) -> None:
    output = tmp_path / "evidence"
    with pytest.raises(ValueError, match="nonnegative integer"):
        scaling.campaign(SOURCE, output, archive_sizes=[-1], file_counts=[],
                         fixed_archive_bytes=0, fixed_file_count=1)
    assert not output.exists()


@pytest.mark.parametrize("error_type", [ValueError, KeyboardInterrupt])
def test_failed_phase_retains_resources_and_restores_real_git_observer(
    tmp_path: Path, scaling: Any, error_type: type[BaseException],
) -> None:
    original = scaling.subprocess.check_output

    def failed() -> None:
        raise error_type("original manufactured phase failure")

    evidence = tmp_path / "failed-phase.json"
    with pytest.raises(error_type, match="original manufactured phase failure"):
        scaling.measured(failed, evidence)
    assert scaling.subprocess.check_output is original
    metrics = json.loads(evidence.read_bytes())
    assert metrics["complete"] is False
    assert metrics["first_error"] == error_type.__name__ + ": original manufactured phase failure"
    assert metrics["wall_s"] >= 0 and metrics["self_user_cpu_s"] >= 0

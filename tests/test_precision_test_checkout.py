"""A compact synthetic checkout keeps the original cold integrity boundaries."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import random
import subprocess
import zipfile

import pytest

from space_nav import research_precision_campaign as campaign
from space_nav import research_precision_audit as independent
from precision_test_checkout import cold_command, create_checkout
from test_research_precision_campaign import REPO, _put, artificial_request


def _small_source(root: Path) -> Path:
    package = root / "src/space_nav"
    (package / "nested").mkdir(parents=True)
    (package / "__init__.py").write_bytes(b'"""Artificial package."""\nVALUE = 1\n')
    (package / "nested/__init__.py").write_bytes(b'"""Artificial nested package."""\n')
    (package / "nested/model.py").write_bytes(b"VALUE = 2\n")
    (package / "nested/model.bin").write_bytes(bytes(range(256)))
    return root


def test_complete_package_copy_has_genuine_git_and_excludes_unrelated_archives(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = _small_source(tmp_path / "source")
    history = source / "docs/old-evidence.tar.gz"
    history.parent.mkdir()
    with history.open("wb") as stream:
        stream.truncate(2**30)
    cache = source / "src/space_nav/__pycache__"
    cache.mkdir()
    (cache / "old.pyc").write_bytes(b"not source")
    original_read = Path.read_bytes

    def bounded_read(path: Path) -> bytes:
        assert path != history, "unrelated historical archive must never be read"
        return original_read(path)

    monkeypatch.setattr(Path, "read_bytes", bounded_read)
    checkout = create_checkout(tmp_path / "checkout", source)
    inventory = json.loads((checkout / "fixture-source.json").read_bytes())
    expected = {
        "src/space_nav/__init__.py",
        "src/space_nav/nested/__init__.py",
        "src/space_nav/nested/model.py",
        "src/space_nav/nested/model.bin",
    }
    assert set(inventory["source_files"]) == expected
    assert inventory["artificial_only"] is True
    assert inventory["historical_qualification_claimed"] is False
    for relative in expected:
        copied, original = checkout / relative, source / relative
        assert copied.read_bytes() == original.read_bytes()
        assert copied.stat().st_ino != original.stat().st_ino
        assert inventory["source_files"][relative] == sha256(original.read_bytes()).hexdigest()
    assert not (checkout / "docs").exists()
    assert not (checkout / "src/space_nav/__pycache__").exists()
    frozen = campaign._freeze(checkout)
    assert frozen["status"] == "" and len(frozen["head"]) == 40
    assert set(frozen["files"]) == expected | {".gitignore", "fixture-source.json"}


@pytest.mark.parametrize("kind", ["file", "directory", "package"])
def test_copy_refuses_source_symlinks(tmp_path: Path, kind: str) -> None:
    source = _small_source(tmp_path / "source")
    package = source / "src/space_nav"
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "model.py").write_text("VALUE = 3\n")
    if kind == "package":
        package.rename(source / "src/original")
        package.symlink_to(source / "src/original", target_is_directory=True)
    elif kind == "directory":
        (package / "escape").symlink_to(outside, target_is_directory=True)
    else:
        (package / "escape.py").symlink_to(outside / "model.py")
    with pytest.raises(ValueError, match="(symlink|regular source package)"):
        create_checkout(tmp_path / "checkout", source)


@pytest.mark.parametrize("change", ["addition", "deletion", "same-size-restored-mtime"])
def test_original_freeze_detects_complete_content_changes(tmp_path: Path, change: str) -> None:
    checkout = create_checkout(tmp_path / "checkout", _small_source(tmp_path / "source"))
    before = campaign._freeze(checkout)
    target = checkout / "src/space_nav/nested/model.py"
    if change == "addition":
        extra = checkout / "unexpected.json"
        extra.write_bytes(b'{"unexpected":true}\n')
        after = campaign._freeze(checkout)
        assert after != before
        assert after["files"]["unexpected.json"] == sha256(extra.read_bytes()).hexdigest()
        assert "?? unexpected.json" in after["status"]
    elif change == "deletion":
        target.unlink()
        with pytest.raises(ValueError, match="regular hashed input"):
            campaign._freeze(checkout)
    else:
        original_stat = target.stat()
        target.write_bytes(b"VALUE = 3\n")
        os.utime(target, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
        assert target.stat().st_size == original_stat.st_size
        assert target.stat().st_mtime_ns == original_stat.st_mtime_ns
        after = campaign._freeze(checkout)
        assert after["files"]["src/space_nav/nested/model.py"] != before["files"]["src/space_nav/nested/model.py"]


def _cold(tmp_path: Path, *, case: str = "success", mutation: str = "none") -> tuple[
    subprocess.CompletedProcess[bytes], Path, Path,
]:
    checkout = create_checkout(tmp_path / "checkout", REPO)
    request_path = artificial_request(tmp_path / "inputs", case=case, repository=checkout)
    request = json.loads(request_path.read_bytes())
    if mutation == "wrong-root":
        foreign = create_checkout(tmp_path / "foreign", _small_source(tmp_path / "other-source"))
        request["repository"] = str(foreign)
        _put(request_path, request)
    elif mutation == "source-bytes":
        source = checkout / "src/space_nav/research_precision_profiles.py"
        old_stat = source.stat()
        original = source.read_bytes()
        changed = original.replace(b"Registered fixed-point", b"registered fixed-point", 1)
        assert changed != original and len(changed) == len(original)
        source.write_bytes(changed)
        os.utime(source, ns=(old_stat.st_atime_ns, old_stat.st_mtime_ns))
    else:
        assert mutation == "none"
    output = tmp_path / "output"
    process = subprocess.run(cold_command(checkout, request_path, output),
                             capture_output=True, timeout=30)
    return process, output, checkout


def test_compact_cold_actual_producer_and_independent_audit(tmp_path: Path) -> None:
    process, output, checkout = _cold(tmp_path)
    result = json.loads((output / "result.json").read_bytes())
    assert process.returncode == 0, (result, (output / "stderr.log").read_text())
    audit = json.loads((output / "audit.json").read_bytes())
    assert audit["passed"] and audit["complete"]
    assert result["termination"] == "point-consistency"
    assert result["checkout_unchanged"] and result["final_resources_verified"]
    assert result["counters"]["evaluations_attempted"] == 6
    request = json.loads((output / "request.json").read_bytes())
    assert request["repository"] == str(checkout)
    before = json.loads((output / "frozen-before.json").read_bytes())
    after = json.loads((output / "frozen-after.json").read_bytes())
    assert before == after == campaign._freeze(checkout)
    assert before["files"] and all(not name.startswith("docs/") for name in before["files"])
    actual_package = {
        path.relative_to(REPO).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in (REPO / "src/space_nav").rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix not in (".pyc", ".pyo")
    }
    copied_package = {name: digest for name, digest in before["files"].items()
                      if name.startswith("src/space_nav/")}
    assert copied_package == actual_package


@pytest.mark.parametrize("mutation,reason", [
    ("wrong-root", "executing qualified repository identity"),
    ("source-bytes", "current qualified runtime inventory"),
])
def test_cold_preserves_original_source_identity_refusals(
    tmp_path: Path, mutation: str, reason: str,
) -> None:
    process, output, _ = _cold(tmp_path, mutation=mutation)
    result = json.loads((output / "result.json").read_bytes())
    assert process.returncode == 2 and result["status"] == "failed"
    assert reason in result["first_error"]
    assert result["counters"]["evaluations_attempted"] == 0
    assert "artificial prepare" not in (output / "stderr.log").read_text()
    audit = json.loads((output / "audit.json").read_bytes())
    assert audit["passed"] and not audit["complete"]


@pytest.mark.parametrize("case", ["eval-fail", "interrupt"])
def test_compact_cold_retains_original_partial_failure_tail(tmp_path: Path, case: str) -> None:
    process, output, _ = _cold(tmp_path, case=case)
    result = json.loads((output / "result.json").read_bytes())
    assert process.returncode == 2 and result["status"] == "failed"
    assert result["first_error"] and result["counters"]["evaluations_attempted"] == 2
    assert len(result["rows"]) == 2
    assert result["checkout_unchanged"]
    assert "Traceback" in (output / "stderr.log").read_text()
    audit = json.loads((output / "audit.json").read_bytes())
    assert audit["passed"] and not audit["complete"]


def test_genuine_fixture_roots_remain_independent_after_source_mutation(tmp_path: Path) -> None:
    source = _small_source(tmp_path / "source")
    first = create_checkout(tmp_path / "first", source)
    second = create_checkout(tmp_path / "second", source)
    second_before = campaign._freeze(second)
    first_before = campaign._freeze(first)
    assert (first / ".git").stat().st_ino != (second / ".git").stat().st_ino
    target = "src/space_nav/nested/model.py"
    (first / target).write_bytes(b"VALUE = 3\n")
    assert campaign._freeze(first) != first_before
    assert (second / target).read_bytes() == (source / target).read_bytes() == b"VALUE = 2\n"
    assert campaign._freeze(second) == second_before


def test_archive_inside_compact_checkout_keeps_full_producer_and_auditor_hashing(
    tmp_path: Path,
) -> None:
    checkout = create_checkout(tmp_path / "checkout", REPO)
    archive_path = checkout / "docs/artificial-evidence.zip"
    archive_path.parent.mkdir()
    payload = random.Random(458).randbytes(4 * 1024 * 1024)
    member = zipfile.ZipInfo("artificial.bin", date_time=(2000, 1, 1, 0, 0, 0))
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr(member, payload)
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.read("artificial.bin") == payload
    original_digest = sha256(archive_path.read_bytes()).hexdigest()
    original_stat = archive_path.stat()
    request_path = artificial_request(tmp_path / "inputs", repository=checkout)
    output = tmp_path / "output"
    process = subprocess.run(cold_command(checkout, request_path, output),
                             capture_output=True, timeout=30)
    result = json.loads((output / "result.json").read_bytes())
    assert process.returncode == 0, (result, (output / "stderr.log").read_text())
    before = json.loads((output / "frozen-before.json").read_bytes())
    after = json.loads((output / "frozen-after.json").read_bytes())
    assert before["files"]["docs/artificial-evidence.zip"] == original_digest
    assert before == after
    assert independent.audit(output)["passed"] is True

    changed = bytes([payload[0] ^ 1]) + payload[1:]
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr(member, changed)
    os.utime(archive_path, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
    assert archive_path.stat().st_size == original_stat.st_size
    assert archive_path.stat().st_mtime_ns == original_stat.st_mtime_ns
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.read("artificial.bin") == changed
    assert campaign._freeze(checkout)["files"]["docs/artificial-evidence.zip"] != original_digest
    refusal = independent.audit(output)
    assert refusal["passed"] is False
    assert "current frozen checkout members" in refusal["first_error"]

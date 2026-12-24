"""Independent archive-custody controls for E45; no native/scientific imports."""

from __future__ import annotations

from hashlib import sha256
import io
from pathlib import Path
import tarfile

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e36.trial import CaseData
from space_nav.research_native_epoch.ignition_qualification import saved_pack


def archive(tmp_path: Path, *, change: str | None = None) -> tuple[Path, CaseData]:
    """Produce independently built tar bytes with exact chunk/manifest pins."""
    repo = tmp_path/"repo"
    repo.mkdir()
    payload = b'controlled raw bytes\n'
    manifest: CaseData = {"files": {"profile/arc.json": {"bytes": len(payload), "sha256": sha256(payload).hexdigest()}}}
    raw_manifest = encode(manifest)
    members = [("manifest.json", raw_manifest), ("profile/arc.json", payload)]
    if change == "missing":
        members.pop()
    elif change == "extra":
        members.append(("extra.json", b'{}'))
    elif change == "duplicate":
        members.append(members[-1])
    elif change == "traversal":
        members[1] = ("../escape", payload)
    elif change == "corrupt-payload":
        members[1] = ("profile/arc.json", payload+b'x')
    elif change == "manifest-last":
        members.reverse()
    elif change == "directory":
        members.append(("directory", b''))
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w:gz") as tar:
        for name, value in members:
            member = tarfile.TarInfo(name)
            member.size = len(value)
            if change == "directory" and name == "directory":
                member.type = tarfile.DIRTYPE
            tar.addfile(member, io.BytesIO(value))
    data = stream.getvalue()
    split = max(1, len(data)//3)
    parts = []
    for i, block in enumerate((data[:split], data[split:split*2], data[split*2:])):
        name = f'chunk-{i}.bin'
        (repo/name).write_bytes(block)
        parts.append({"path": name, "bytes": len(block), "sha256": sha256(block).hexdigest()})
    return repo, {"schema": "ariadna-e45-qualified-controls-archive-v1", "parts": parts,
                  "manifest_sha256": sha256(raw_manifest).hexdigest()}


def test_exact_chunks_and_raw_bytes_are_available_only_inside_scratch(tmp_path: Path) -> None:
    repo, descriptor = archive(tmp_path)
    with saved_pack(repo, descriptor) as (root, manifest):
        assert (root/'profile/arc.json').read_bytes() == b'controlled raw bytes\n'
        assert set(manifest['files']) == {'profile/arc.json'}
        assert not root.is_relative_to(repo)
    assert not root.exists()
    assert {p.name for p in repo.iterdir()} == {'chunk-0.bin', 'chunk-1.bin', 'chunk-2.bin'}


@pytest.mark.parametrize('change', ['missing', 'extra', 'duplicate', 'traversal',
                                    'corrupt-payload', 'manifest-last', 'directory'])
def test_changed_member_sets_cannot_be_admitted(tmp_path: Path, change: str) -> None:
    repo, descriptor = archive(tmp_path, change=change)
    with pytest.raises(ValueError):
        with saved_pack(repo, descriptor):
            pytest.fail('invalid raw archive reached its consumer')


@pytest.mark.parametrize('field', ['bytes', 'sha256', 'manifest_sha256', 'duplicate-part', 'part-link'])
def test_archive_parts_and_manifest_are_independently_pinned(tmp_path: Path, field: str) -> None:
    repo, descriptor = archive(tmp_path)
    if field == 'bytes':
        descriptor['parts'][0]['bytes'] += 1
    elif field == 'sha256':
        descriptor['parts'][0]['sha256'] = '0'*64
    elif field == 'manifest_sha256':
        descriptor['manifest_sha256'] = '0'*64
    elif field == 'duplicate-part':
        descriptor['parts'].append(descriptor['parts'][0])
    else:
        path = repo/descriptor['parts'][0]['path']
        original = path.read_bytes()
        path.unlink()
        (tmp_path/'linked').write_bytes(original)
        path.symlink_to(tmp_path/'linked')
    with pytest.raises(ValueError):
        with saved_pack(repo, descriptor):
            pytest.fail('invalid part reached its consumer')


def test_reordered_parts_refuse_without_returning_any_raw_controls(tmp_path: Path) -> None:
    repo, descriptor = archive(tmp_path)
    descriptor['parts'].reverse()
    with pytest.raises((ValueError, tarfile.ReadError)):
        with saved_pack(repo, descriptor):
            pytest.fail('reordered compressed stream reached its consumer')

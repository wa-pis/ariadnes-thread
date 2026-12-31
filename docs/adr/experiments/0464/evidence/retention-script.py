"""Copy a reviewed safe E47 numerical/CI evidence selection into new external staging only."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
import time
from typing import Any

HERE = Path(__file__).resolve().parent
SELECTION = HERE / 'retention-selection-v05.json'
SELECTION_SHA256 = 'e3e1d96e15497dbbe49deeb973b842499bce2ca86d9203231b15190a2f17dd83'
STAGE = HERE / 'staging-v05' / 'evidence'
MAX_FILE_BYTES = 100 * 1024 * 1024


def encode(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True,
                       allow_nan=False) + '\n').encode('ascii')


def sha256(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def plain(path: Path) -> None:
    if not path.is_absolute():
        raise ValueError(f'Nonabsolute source: {path}')
    if any(part.is_symlink() for part in (path, *path.parents)):
        raise ValueError(f'Symlink source ancestry: {path}')
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError(f'Nonregular source: {path}')


def copy(member: dict[str, Any]) -> dict[str, Any]:
    source = Path(member['source'])
    relative = Path(member['destination'])
    if relative.is_absolute() or '..' in relative.parts or not relative.parts:
        raise ValueError(f'Unsafe destination: {relative}')
    plain(source)
    size = member['bytes']
    if type(size) is not int or not 0 <= size <= MAX_FILE_BYTES:
        raise ValueError(f'File size outside publication limit: {source}')
    destination = STAGE / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    copied = 0
    with source.open('rb') as incoming:
        before = os.fstat(incoming.fileno())
        if before.st_size != size:
            raise ValueError(f'Source size drift: {source}')
        with destination.open('xb') as outgoing:
            while block := incoming.read(1024 * 1024):
                digest.update(block)
                outgoing.write(block)
                copied += len(block)
            outgoing.flush()
            os.fsync(outgoing.fileno())
        after = os.fstat(incoming.fileno())
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns,
        before.st_ctime_ns) != (after.st_dev, after.st_ino, after.st_size,
                              after.st_mtime_ns, after.st_ctime_ns):
        raise ValueError(f'Source changed during copy: {source}')
    if copied != size or digest.hexdigest() != member['sha256']:
        raise ValueError(f'Source pin mismatch: {source}')
    if sha256(destination) != member['sha256']:
        raise ValueError(f'Destination mismatch: {destination}')
    return dict(member)


def main() -> None:
    started = time.monotonic()
    selection_raw = SELECTION.read_bytes()
    if hashlib.sha256(selection_raw).hexdigest() != SELECTION_SHA256:
        raise ValueError('Selection pin mismatch')
    selection = json.loads(selection_raw)
    if encode(selection) != selection_raw:
        raise ValueError('Selection must use canonical bytes')
    if selection['schema'] != 'ariadna-e47-numerical-ci-retention-selection-v1':
        raise ValueError('Selection schema mismatch')
    if STAGE.parent.parent != HERE or STAGE.exists():
        raise ValueError('Only new, fixed external staging is permitted')
    members = selection['members']
    destinations = [member['destination'] for member in members]
    if len(destinations) != len(set(destinations)):
        raise ValueError('Duplicate destination')
    # A fixed complete source pin is checked before any destination is created.
    for member in members:
        source = Path(member['source'])
        plain(source)
        if source.stat().st_size != member['bytes'] or sha256(source) != member['sha256']:
            raise ValueError(f'Precopy source mismatch: {source}')
    STAGE.mkdir(parents=True)
    copied = [copy(member) for member in members]
    for source, destination, category in (
        (SELECTION, 'retention-selection.json', 'exact-copy-selection'),
        (Path(__file__).resolve(), 'retention-script.py', 'executed-external-retainer'),
    ):
        copied.append(copy({'source': str(source), 'destination': destination,
                            'category': category, 'bytes': source.stat().st_size,
                            'sha256': sha256(source)}))
    for member in members:
        if sha256(Path(member['source'])) != member['sha256']:
            raise ValueError(f'Postcopy source drift: {member["source"]}')
    actual = sorted(str(path.relative_to(STAGE)) for path in STAGE.rglob('*')
                    if path.is_file())
    expected = sorted(member['destination'] for member in copied)
    if actual != expected:
        raise ValueError('Unexpected staged member')
    manifest = {
        'schema': 'ariadna-e47-numerical-ci-retained-members-v1',
        'source_evidence_root': selection['original_episode'],
        'intended_repo_destination': selection['target_relative_to_repo'],
        'staging_only': True,
        'source_bytes_preserved': True,
        'embedded_original_absolute_identities_rewritten': False,
        'canonical_writes': 0, 'claims_acquired': 0,
        'science_or_project_auditor_rerun': False,
        'selection_sha256': SELECTION_SHA256,
        'members': sorted(copied, key=lambda item: item['destination']),
        'files': len(copied), 'bytes': sum(item['bytes'] for item in copied),
        'max_file_bytes': max(item['bytes'] for item in copied),
        'exclusions': selection['exclusions'],
        'elapsed_monotonic_s': time.monotonic() - started,
        'manifest_self_hash': 'External result.json pins this manifest; no recursive self-hash.',
    }
    with (STAGE / 'retained-members.json').open('xb') as stream:
        stream.write(encode(manifest))
        stream.flush()
        os.fsync(stream.fileno())
    result = {
        'schema': 'ariadna-e47-numerical-ci-external-staging-v1',
        'passed': True, 'canonical_writes': 0,
        'retained_members': {'path': str(STAGE / 'retained-members.json'),
                             'sha256': sha256(STAGE / 'retained-members.json')},
        'files_excluding_manifest': len(copied),
        'bytes_excluding_manifest': manifest['bytes'],
        'max_file_bytes': manifest['max_file_bytes'],
        'elapsed_monotonic_s': time.monotonic() - started,
    }
    with (HERE / 'retention-result-v05.json').open('xb') as stream:
        stream.write(encode(result))
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()

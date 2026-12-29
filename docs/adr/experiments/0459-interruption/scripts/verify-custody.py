"""Independently verify final saved source, archive joins and unchanged authority."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import time

ROOT = Path('/Users/agrudin/ariadna/e46-interruption-20261229')
SOURCE = Path('/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run')
REPO = Path('/Users/agrudin/dev/my/ariadna')


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def strict_error(error: OSError) -> None:
    raise error


def main() -> None:
    started = time.monotonic()
    for path in (ROOT, SOURCE):
        for part in (path, *path.parents):
            if part.is_symlink():
                raise ValueError('symlink ancestor: ' + str(part))
    archive = ROOT / 'archive'
    assert not archive.is_symlink()
    custody = json.loads((archive / 'custody.json').read_text())
    check = json.loads((ROOT / 'final-prefix-result.json').read_text())
    assert custody['lossless_archive_verified'] is True
    assert check['observer_exit_code'] == check['child_exit_code'] == 0
    assert check['claims_unchanged'] is True
    expected = {}
    manifest = archive / custody['member_manifest']['path']
    assert sha(manifest) == custody['member_manifest']['sha256']
    with gzip.open(manifest, 'rt') as rows:
        for line in rows:
            row = json.loads(line)
            name = row['path']
            if name in expected or Path(name).is_absolute() or '..' in Path(name).parts:
                raise ValueError('unsafe or duplicate member: ' + name)
            expected[name] = row
    seen = set()
    count = total = directories = 0
    for current, dirs, files in os.walk(SOURCE, followlinks=False, onerror=strict_error):
        for name in sorted(dirs + files):
            path = Path(current) / name
            relative = path.relative_to(SOURCE).as_posix()
            row = expected[relative]
            before = path.lstat()
            if stat.S_ISDIR(before.st_mode):
                assert row['type'] == 'directory'
                directories += 1
            else:
                assert stat.S_ISREG(before.st_mode) and row['type'] == 'file'
                assert before.st_size == row['bytes'] and sha(path) == row['sha256']
                after = path.lstat()
                assert (before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) == (
                    after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
                count += 1
                total += before.st_size
                if count % 50000 == 0:
                    print(json.dumps({'source_files_verified': count}), flush=True)
            seen.add(relative)
    assert seen == set(expected)
    assert (count, total, directories) == (
        custody['source_files'], custody['source_bytes'], custody['source_directories'])
    joined = hashlib.sha256()
    joined_bytes = 0
    for index, part in enumerate(custody['parts']):
        assert part['path'] == 'raw.tar.gz.part-%03d' % index
        assert type(part['bytes']) is int and 0 < part['bytes'] <= 64 * 1024 * 1024
        path = archive / part['path']
        assert path.is_file() and not path.is_symlink()
        digest = hashlib.sha256()
        assert path.stat().st_size == part['bytes']
        joined_bytes += part['bytes']
        with path.open('rb') as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
                joined.update(chunk)
        assert digest.hexdigest() == part['sha256']
    assert joined.hexdigest() == custody['joined_archive_sha256']
    assert joined_bytes == custody['joined_archive_bytes']
    snapshot = json.loads((ROOT / 'during-check-snapshot.json').read_text())
    for relative, pin in snapshot['production_sources'].items():
        assert sha(REPO / relative) == pin
    claims = Path('/Users/agrudin/ariadna/e46-state/claims')
    after_claims = {p.name: {'bytes': p.stat().st_size, 'sha256': sha(p)}
                    for p in claims.iterdir() if p.is_file()}
    assert after_claims == snapshot['claims']
    for path in (manifest, archive / 'custody.json'):
        with path.open('rb') as stream:
            os.fsync(stream.fileno())
    for path in (archive, ROOT, ROOT.parent):
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    result = {'schema': 'ariadna-e46-interruption-custody-verification-v1',
              'complete': True, 'verified_files': count, 'verified_bytes': total,
              'verified_directories': directories, 'source_tree_equal_after_check': True,
              'joined_archive_hash_independently_verified': True,
              'all_archive_members_verified': custody['lossless_archive_verified'],
              'production_sources_unchanged': len(snapshot['production_sources']),
              'permanent_claims_unchanged': len(after_claims),
              'manifest_and_directories_synced': True,
              'scientific_imports': 0, 'native_calls': 0, 'claims_acquired': 0,
              'elapsed_s': time.monotonic() - started, 'script_sha256': sha(Path(__file__))}
    with (ROOT / 'custody-verification.json').open('x') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()

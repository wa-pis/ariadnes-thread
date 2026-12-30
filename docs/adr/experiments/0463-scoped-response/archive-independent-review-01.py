"""Independently read/stream an already sealed archive; no extraction or science."""
from importlib.abc import MetaPathFinder
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import time

class Guard(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'}:
            raise AssertionError('scientific import: ' + fullname)
sys.meta_path.insert(0, Guard())
ROOT = Path('/Users/agrudin/ariadna/e47-science-20261230/scoped-01')
ARCHIVE = ROOT / 'archive-01'
PRODUCER = ROOT / 'archive-run-01.py'
PRODUCER_SHA = 'e0dfcfd6e9d2baad7fc16dfd61b94d4cbd580fd159afcfb15861d048592c7717'

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def pin(path):
    return {'path': str(path), 'sha256': sha(path)}

class Joined(io.RawIOBase):
    def __init__(self, parts):
        self.parts = iter(parts)
        self.stream = None
        self.digest = hashlib.sha256()
        self.total = 0
        self.checked = []
    def readable(self):
        return True
    def readinto(self, target):
        while True:
            if self.stream is None:
                try:
                    self.part = next(self.parts)
                except StopIteration:
                    return 0
                name = self.part['path']
                assert Path(name).name == name and not (ARCHIVE / name).is_symlink()
                self.stream = (ARCHIVE / name).open('rb')
                self.part_hash = hashlib.sha256()
                self.part_bytes = 0
            count = self.stream.readinto(target)
            if count:
                data = memoryview(target)[:count]
                self.digest.update(data)
                self.part_hash.update(data)
                self.total += count
                self.part_bytes += count
                return count
            self.stream.close()
            self.stream = None
            assert self.part_bytes == self.part['bytes']
            assert self.part_hash.hexdigest() == self.part['sha256']
            self.checked.append(dict(self.part))

def main():
    started = time.monotonic()
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sha(PRODUCER) == PRODUCER_SHA
    custody = json.loads((ARCHIVE / 'custody.json').read_bytes())
    assert custody['schema'] == 'ariadna-e47-saved-run-lossless-custody-v1'
    assert custody['source'] == str(ROOT / 'run') and custody['archive'] == str(ARCHIVE)
    assert custody['lossless_archive_verified'] is True
    manifest = ARCHIVE / custody['member_manifest']['path']
    assert manifest.name == 'members.jsonl.gz'
    assert sha(manifest) == custody['member_manifest']['sha256']
    assert manifest.stat().st_size == custody['member_manifest']['bytes']
    with gzip.open(manifest, 'rt', encoding='utf-8') as stream:
        records = [json.loads(line) for line in stream]
    expected, directories = {}, set()
    for row in records:
        name = row['path']
        assert name and not Path(name).is_absolute() and '..' not in Path(name).parts
        assert name not in expected and name not in directories
        if row['type'] == 'file':
            expected[name] = row
        else:
            assert row['type'] == 'directory'
            directories.add(name)
    before_path = ROOT / 'parent-check-01/before.json'
    before = json.loads(before_path.read_bytes())
    assert {name: row['sha256'] for name, row in expected.items()} == before['parent_custody']['files']
    assert len(expected) == custody['source_files'] == custody['verified_files']
    assert len(directories) == custody['source_directories'] == custody['verified_directories']
    assert sum(row['bytes'] for row in expected.values()) == custody['source_bytes'] == custody['verified_bytes']
    source = ROOT / 'run'
    assert {str(p.relative_to(source)) for p in source.rglob('*') if p.is_dir()} == directories
    assert {str(p.relative_to(source)) for p in source.rglob('*') if p.is_file()} == set(expected)
    for name, row in expected.items():
        path = source / name
        assert not path.is_symlink() and path.stat().st_size == row['bytes']
        assert sha(path) == row['sha256']
    process = json.loads((source / 'process.json').read_bytes())
    assert process['status'] == 'returned'
    assert process['digests'] == {name: row['sha256'] for name, row in expected.items() if name != 'process.json'}
    assert process['retained_bytes'] == custody['source_bytes'] - expected['process.json']['bytes']
    joined = Joined(custody['parts'])
    verified_files = verified_bytes = verified_directories = 0
    with io.BufferedReader(joined, buffer_size=1024 * 1024) as raw:
        with gzip.GzipFile(fileobj=raw, mode='rb') as decoded:
            with tarfile.open(fileobj=decoded, mode='r|') as archive:
                for member, row in zip(archive, records, strict=True):
                    assert member.name.rstrip('/') == row['path']
                    if row['type'] == 'directory':
                        assert member.isdir()
                        verified_directories += 1
                    else:
                        assert member.isfile() and member.size == row['bytes']
                        stream = archive.extractfile(member)
                        assert stream is not None
                        with stream:
                            assert hashlib.file_digest(stream, 'sha256').hexdigest() == row['sha256']
                        verified_files += 1
                        verified_bytes += member.size
            while decoded.read(1024 * 1024):
                pass
        while raw.read(1024 * 1024):
            pass
    assert joined.checked == custody['parts']
    assert joined.total == custody['joined_archive_bytes']
    assert joined.digest.hexdigest() == custody['joined_archive_sha256']
    assert (verified_files, verified_bytes, verified_directories) == (custody['source_files'], custody['source_bytes'], custody['source_directories'])
    print(json.dumps({'schema': 'ariadna-e47-saved-run-stream-archive-review-v1', 'passed': True,
        'producer': pin(PRODUCER), 'custody': pin(ARCHIVE / 'custody.json'), 'parent_check_before': pin(before_path),
        'archive_files': verified_files, 'archive_bytes': verified_bytes, 'archive_directories': verified_directories,
        'parts': joined.checked, 'joined_archive_bytes': joined.total, 'joined_archive_sha256': joined.digest.hexdigest(),
        'member_manifest_exactly_equals_old_checker_parent_files': True, 'sealed_process_digest_map_exact': True,
        'lossless_stream_decode_verified': True, 'all_current_source_file_hashes_verified': True,
        'authorship_disclosure': 'Custody agent adapted producer and this separate stream verifier from the previously proven first01 scripts; algorithmic cross-check, not unaffiliated authorship.',
        'extracted_files': 0, 'scientific_imports': [],
        'native_calls': 0, 'claims_consumed': 0, 'checkout_parent_archive_writes': 0,
        'elapsed_s': time.monotonic() - started}, sort_keys=True, indent=2))

if __name__ == '__main__':
    main()

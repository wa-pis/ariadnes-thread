"""Archive and fully extract one sealed completed run without changing it."""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import sys
import tarfile
import time
from typing import Any, BinaryIO

SOURCE = Path('/Users/agrudin/ariadna/e47-science-20261230/pareto-01/run')
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229/pareto01-result-retention-preparation-01')
OUT = WORK / 'archive-01'
EXTRACTED = WORK / 'extracted-verification-01'
PROCESS_SHA = '74a209910a5f70ec681cb4911c3ef156ee41afd1e1f8665d7bf25283c723da01'
PART_BYTES = 64 * 1024 * 1024
CHUNK = 1024 * 1024


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path: Path, value: object) -> None:
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())


def safe_name(name: str) -> str:
    value = PurePosixPath(name)
    if not name or value.is_absolute() or value.as_posix() != name:
        raise ValueError(f'noncanonical relative member: {name!r}')
    if any(part in ('', '.', '..') for part in value.parts):
        raise ValueError(f'unsafe member: {name!r}')
    if any(ord(char) < 32 or ord(char) == 127 for char in name):
        raise ValueError(f'control character in member: {name!r}')
    return name


def signature(value: os.stat_result) -> dict[str, int]:
    return {
        'device': value.st_dev, 'inode': value.st_ino, 'bytes': value.st_size,
        'mode': value.st_mode, 'uid': value.st_uid, 'gid': value.st_gid,
        'mtime_ns': value.st_mtime_ns, 'ctime_ns': value.st_ctime_ns,
    }


def inventory(root: Path) -> dict[str, dict[str, Any]]:
    if root.is_symlink() or not root.is_dir() or root.resolve() != root:
        raise ValueError('source/extraction root must be a real canonical directory')
    records: dict[str, dict[str, Any]] = {}
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs.sort()
        files.sort()
        for name in dirs + files:
            path = Path(current) / name
            relative = safe_name(path.relative_to(root).as_posix())
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                kind = 'directory'
            elif stat.S_ISREG(info.st_mode):
                kind = 'file'
            else:
                raise ValueError(f'symlink or special source member: {relative}')
            if relative in records:
                raise ValueError(f'duplicate member: {relative}')
            records[relative] = {'path': relative, 'type': kind, 'source_stat': signature(info)}
    return dict(sorted(records.items()))


class Parts(io.RawIOBase):
    def __init__(self) -> None:
        self.stream: BinaryIO | None = None
        self.records: list[dict[str, Any]] = []
        self.digest = hashlib.sha256()
        self.total = 0
        self.used = 0
        self.part_hash = hashlib.sha256()
        self.name = ''

    def writable(self) -> bool:
        return True

    def seal(self) -> None:
        if self.stream is not None:
            self.stream.flush()
            os.fsync(self.stream.fileno())
            self.stream.close()
            self.records.append({'path': self.name, 'bytes': self.used,
                                 'sha256': self.part_hash.hexdigest()})
            self.stream = None

    def write(self, data: bytes) -> int:
        original = len(data)
        self.digest.update(data)
        self.total += original
        view = memoryview(data)
        while view:
            if self.stream is None:
                self.name = f'raw.tar.gz.part-{len(self.records):03d}'
                self.stream = (OUT / self.name).open('xb')
                self.used = 0
                self.part_hash = hashlib.sha256()
            chunk = view[:PART_BYTES - self.used]
            self.stream.write(chunk)
            self.part_hash.update(chunk)
            self.used += len(chunk)
            view = view[len(chunk):]
            if self.used == PART_BYTES:
                self.seal()
        return original


class HashReader:
    def __init__(self, stream: BinaryIO) -> None:
        self.stream = stream
        self.digest = hashlib.sha256()
        self.count = 0

    def read(self, count: int = -1) -> bytes:
        data = self.stream.read(count)
        self.digest.update(data)
        self.count += len(data)
        return data


class Joined(io.RawIOBase):
    def __init__(self, parts: list[dict[str, Any]]) -> None:
        self.parts = iter(parts)
        self.stream: BinaryIO | None = None
        self.digest = hashlib.sha256()
        self.total = 0
        self.checked: list[dict[str, Any]] = []
        self.part: dict[str, Any] = {}
        self.part_hash = hashlib.sha256()
        self.part_bytes = 0

    def readable(self) -> bool:
        return True

    def readinto(self, target: bytearray) -> int:
        while True:
            if self.stream is None:
                try:
                    self.part = next(self.parts)
                except StopIteration:
                    return 0
                name = self.part['path']
                if Path(name).name != name or (OUT / name).is_symlink():
                    raise ValueError('unsafe archive part')
                self.stream = (OUT / name).open('rb')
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
            if self.part_bytes != self.part['bytes'] or self.part_hash.hexdigest() != self.part['sha256']:
                raise ValueError('archive part hash/bytes mismatch')
            self.checked.append(dict(self.part))


def main() -> None:
    started = time.monotonic()
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise ValueError('require -IB isolated execution')
    if SOURCE.resolve() != SOURCE or WORK.resolve() != WORK:
        raise ValueError('unexpected roots')
    if SOURCE in WORK.parents or WORK in SOURCE.parents:
        raise ValueError('archive output/source overlap')
    process_path = SOURCE / 'process.json'
    if sha(process_path) != PROCESS_SHA:
        raise ValueError('original completed process seal changed')
    process = json.loads(process_path.read_bytes())
    if process['status'] != 'returned':
        raise ValueError('source is not a returned run')
    sealed = process['digests']
    if not isinstance(sealed, dict):
        raise ValueError('invalid process digest map')
    for name in sealed:
        safe_name(name)
    expected = dict(sealed)
    expected['process.json'] = PROCESS_SHA
    before = inventory(SOURCE)
    if {n for n, r in before.items() if r['type'] == 'file'} != set(expected):
        raise ValueError('source files differ from process seal plus process.json')
    OUT.mkdir(exist_ok=False)
    EXTRACTED.mkdir(exist_ok=False)
    write_json(WORK / 'preparation.json', {
        'source': str(SOURCE), 'output': str(OUT), 'extraction': str(EXTRACTED),
        'process_sha256': PROCESS_SHA, 'sealed_file_count': len(sealed),
        'source_file_count': len(expected), 'source_retained_bytes': process['retained_bytes'],
        'script_sha256': sha(Path(__file__)),
        'source_writes': False, 'canonical_writes': False,
        'archive_pattern': '/Users/agrudin/ariadna/e47-implementation-20261229/scoped-result-doc-draft-02/staging/0463-scoped-response/archive-run-01.py',
    })
    parts = Parts()
    files = directories = raw_bytes = 0
    with gzip.GzipFile(filename='', mode='wb', fileobj=parts, mtime=0, compresslevel=6) as compressed:
        with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as archive:
            for name, row in before.items():
                path = SOURCE / name
                source_stat = row['source_stat']
                if signature(path.lstat()) != source_stat:
                    raise ValueError(f'source metadata changed before archive: {name}')
                info = tarfile.TarInfo(name)
                info.mode = stat.S_IMODE(source_stat['mode'])
                info.uid = source_stat['uid']
                info.gid = source_stat['gid']
                seconds, nanoseconds = divmod(source_stat['mtime_ns'], 1_000_000_000)
                info.mtime = seconds
                info.pax_headers = {'mtime': f'{seconds}.{nanoseconds:09d}'}
                if row['type'] == 'directory':
                    info.type = tarfile.DIRTYPE
                    archive.addfile(info)
                    directories += 1
                else:
                    info.size = source_stat['bytes']
                    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
                    with os.fdopen(fd, 'rb') as stream:
                        if signature(os.fstat(stream.fileno())) != source_stat:
                            raise ValueError(f'opened source identity differs: {name}')
                        reader = HashReader(stream)
                        archive.addfile(info, reader)
                        if signature(os.fstat(stream.fileno())) != source_stat:
                            raise ValueError(f'source changed during read: {name}')
                    digest = reader.digest.hexdigest()
                    if reader.count != info.size or digest != expected[name]:
                        raise ValueError(f'process seal/file bytes mismatch: {name}')
                    row.update(bytes=reader.count, sha256=digest)
                    files += 1
                    raw_bytes += reader.count
                    if files % 10000 == 0:
                        print(json.dumps({'phase': 'archive', 'files': files, 'bytes': raw_bytes}), flush=True)
                if signature(path.lstat()) != source_stat:
                    raise ValueError(f'source changed after read: {name}')
    parts.seal()
    if raw_bytes - before['process.json']['bytes'] != process['retained_bytes']:
        raise ValueError('process retained byte total mismatch')
    manifest_path = OUT / 'members.jsonl.gz'
    with manifest_path.open('xb') as raw_manifest:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw_manifest, mtime=0, compresslevel=6) as zipped:
            for row in before.values():
                zipped.write((json.dumps(row, separators=(',', ':'), sort_keys=True) + '\n').encode())
        raw_manifest.flush()
        os.fsync(raw_manifest.fileno())
    checked_files = checked_bytes = checked_dirs = 0
    joined = Joined(parts.records)
    with io.BufferedReader(joined, buffer_size=CHUNK) as raw:
        with gzip.GzipFile(fileobj=raw, mode='rb') as decoded:
            with tarfile.open(fileobj=decoded, mode='r|') as archive:
                for member, row in zip(archive, before.values(), strict=True):
                    name = safe_name(member.name.rstrip('/'))
                    source_stat = row['source_stat']
                    if name != row['path'] or member.mode != stat.S_IMODE(source_stat['mode']):
                        raise ValueError('extracted member name/mode differs')
                    if member.uid != source_stat['uid'] or member.gid != source_stat['gid']:
                        raise ValueError('archived uid/gid differs')
                    seconds, nanos = divmod(source_stat['mtime_ns'], 1_000_000_000)
                    if member.pax_headers.get('mtime') != f'{seconds}.{nanos:09d}':
                        raise ValueError('archived nanosecond mtime differs')
                    destination = EXTRACTED / name
                    if row['type'] == 'directory':
                        if not member.isdir():
                            raise ValueError('directory type differs')
                        destination.mkdir(exist_ok=False)
                        checked_dirs += 1
                    else:
                        if not member.isfile() or member.size != row['bytes']:
                            raise ValueError('file type/size differs')
                        stream = archive.extractfile(member)
                        if stream is None:
                            raise ValueError('missing decompressed file')
                        digest = hashlib.sha256()
                        count = 0
                        with stream, destination.open('xb') as extracted:
                            while data := stream.read(CHUNK):
                                extracted.write(data)
                                digest.update(data)
                                count += len(data)
                        if count != row['bytes'] or digest.hexdigest() != row['sha256']:
                            raise ValueError('full decompressed member hash differs')
                        os.chmod(destination, member.mode)
                        os.utime(destination, ns=(source_stat['mtime_ns'], source_stat['mtime_ns']))
                        checked_files += 1
                        checked_bytes += count
                        if checked_files % 10000 == 0:
                            print(json.dumps({'phase': 'extract', 'files': checked_files}), flush=True)
            while decoded.read(CHUNK):
                pass
        while raw.read(CHUNK):
            pass
    if joined.checked != parts.records or joined.total != parts.total or joined.digest.hexdigest() != parts.digest.hexdigest():
        raise ValueError('joined stream coverage/hash differs')
    for row in reversed(list(before.values())):
        if row['type'] == 'directory':
            path = EXTRACTED / row['path']
            os.chmod(path, stat.S_IMODE(row['source_stat']['mode']))
            os.utime(path, ns=(row['source_stat']['mtime_ns'], row['source_stat']['mtime_ns']))
    extracted_inventory = inventory(EXTRACTED)
    after = inventory(SOURCE)
    if set(after) != set(before) or set(extracted_inventory) != set(before):
        raise ValueError('source or extracted path coverage differs')
    for index, (name, row) in enumerate(before.items()):
        if after[name]['type'] != row['type'] or after[name]['source_stat'] != row['source_stat']:
            raise ValueError(f'source identity changed: {name}')
        extracted_row = extracted_inventory[name]
        if extracted_row['type'] != row['type']:
            raise ValueError(f'extracted member type differs: {name}')
        for field in ('mode', 'mtime_ns'):
            if extracted_row['source_stat'][field] != row['source_stat'][field]:
                raise ValueError(f'extracted metadata differs: {name}/{field}')
        if row['type'] == 'file':
            if sha(SOURCE / name) != row['sha256'] or sha(EXTRACTED / name) != row['sha256']:
                raise ValueError(f'final source/extracted byte hash differs: {name}')
        if index and index % 10000 == 0:
            print(json.dumps({'phase': 'final-source-and-extraction-hash', 'members': index}), flush=True)
    final = inventory(SOURCE)
    if final != after or sha(process_path) != PROCESS_SHA:
        raise ValueError('source changed during final byte verification')
    if (files, raw_bytes, directories) != (checked_files, checked_bytes, checked_dirs):
        raise ValueError('archive/extraction count differs')
    result = {
        'schema': 'ariadna-e47-pareto01-sealed-run-lossless-retention-v1',
        'source': str(SOURCE), 'archive': str(OUT), 'extraction': str(EXTRACTED),
        'source_files': files, 'source_directories': directories, 'source_bytes': raw_bytes,
        'sealed_digest_files': len(sealed), 'separate_process_seal_sha256': PROCESS_SHA,
        'process_digest_map_exact': True, 'process_retained_bytes_exact': True,
        'source_before_after_all_bytes_and_identity_unchanged': True,
        'full_member_stream_decode_hash_verified': True,
        'full_disk_extraction_all_bytes_and_modes_mtimes_verified': True,
        'symlinks_special_files_or_unsafe_names': 0,
        'member_manifest': {'path': manifest_path.name, 'bytes': manifest_path.stat().st_size, 'sha256': sha(manifest_path)},
        'parts': parts.records, 'part_limit_bytes': PART_BYTES,
        'joined_archive_bytes': parts.total, 'joined_archive_sha256': parts.digest.hexdigest(),
        'archive_to_source_byte_ratio': parts.total / raw_bytes,
        'determinism': 'Sorted relative members; uid/gid/mode and nanosecond mtime retained; empty uname/gname; gzip empty filename, mtime0, level6.',
        'metadata_scope': 'Original stat signatures retained; tar retains uid/gid/mode/mtime. Extraction verifies all bytes, mode and mtime. Inode/ctime/atime/xattrs/ACL are not promoted to byte-custody requirements.',
        'verified_files': checked_files, 'verified_bytes': checked_bytes, 'verified_directories': checked_dirs,
        'elapsed_s': time.monotonic() - started, 'script_sha256': sha(Path(__file__)),
        'source_writes': False, 'canonical_writes': False, 'parent_or_owner_dirs_archived': False,
        'scientific_imports': 0, 'native_calls': 0, 'claims_acquired': 0, 'runtime_suites_rerun': False,
    }
    write_json(OUT / 'custody.json', result)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()

"""Retain and independently stream-verify one immutable saved tree; no science."""
from __future__ import annotations
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tarfile
import time

SOURCE = Path('/Users/agrudin/ariadna/e47-science-20261230/scoped-01/run')
OUT = Path('/Users/agrudin/ariadna/e47-science-20261230/scoped-01/archive-01')
PART = 64 * 1024 * 1024

class Parts(io.RawIOBase):
    def __init__(self):
        self.stream = None
        self.records = []
        self.digest = hashlib.sha256()
        self.total = 0
        self.used = 0
        self.part_hash = None
    def writable(self):
        return True
    def seal(self):
        if self.stream is not None:
            self.stream.flush(); os.fsync(self.stream.fileno()); self.stream.close()
            self.records.append({'path': self.name.name, 'bytes': self.used,
                                 'sha256': self.part_hash.hexdigest()})
            self.stream = None
    def write(self, data):
        original = len(data)
        self.digest.update(data); self.total += original
        while data:
            if self.stream is None:
                self.name = OUT / ('raw.tar.gz.part-%03d' % len(self.records))
                self.stream = self.name.open('xb'); self.used = 0
                self.part_hash = hashlib.sha256()
            chunk = data[:PART-self.used]
            self.stream.write(chunk); self.part_hash.update(chunk)
            self.used += len(chunk); data = data[len(chunk):]
            if self.used == PART:
                self.seal()
        return original

class HashReader:
    def __init__(self, stream):
        self.stream = stream
        self.digest = hashlib.sha256()
        self.count = 0
    def read(self, count=-1):
        data = self.stream.read(count)
        self.digest.update(data); self.count += len(data)
        return data

class Joined(io.RawIOBase):
    def __init__(self, records):
        self.paths = iter(records)
        self.stream = None
    def readable(self):
        return True
    def readinto(self, target):
        while True:
            if self.stream is None:
                try: self.stream = (OUT / next(self.paths)['path']).open('rb')
                except StopIteration: return 0
            n = self.stream.readinto(target)
            if n: return n
            self.stream.close(); self.stream = None


def signature(s):
    return (s.st_ino, s.st_dev, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_mode)


def main():
    started = time.monotonic()
    assert json.loads((SOURCE / 'process.json').read_text())['status'] == 'returned'
    observer_exit = json.loads((SOURCE.parent / 'supervisor/observer-exit.json').read_text())
    assert observer_exit['returncode'] == observer_exit['raw_wait_status'] == 0
    OUT.mkdir(exist_ok=False)
    parts = Parts()
    manifest = OUT / 'members.jsonl.gz'
    count = size = directories = 0
    with gzip.open(manifest, 'xt', encoding='utf-8', compresslevel=6) as records:
        with gzip.GzipFile(filename='', mode='wb', fileobj=parts, mtime=0, compresslevel=6) as zipped:
            with tarfile.open(fileobj=zipped, mode='w|', format=tarfile.PAX_FORMAT) as archive:
                for current, dirs, files in os.walk(SOURCE, followlinks=False):
                    dirs.sort(); files.sort()
                    for name in dirs + files:
                        path = Path(current) / name
                        before = path.lstat()
                        relative = path.relative_to(SOURCE).as_posix()
                        info = tarfile.TarInfo(relative)
                        info.mode = stat.S_IMODE(before.st_mode)
                        info.mtime = before.st_mtime
                        if stat.S_ISDIR(before.st_mode):
                            info.type = tarfile.DIRTYPE
                            archive.addfile(info)
                            row = {'path': relative, 'type': 'directory'}
                            directories += 1
                        else:
                            if not stat.S_ISREG(before.st_mode):
                                raise ValueError('nonregular source: ' + str(path))
                            info.size = before.st_size
                            with path.open('rb') as stream:
                                reader = HashReader(stream)
                                archive.addfile(info, reader)
                            if signature(path.lstat()) != signature(before) or reader.count != before.st_size:
                                raise ValueError('source changed: ' + str(path))
                            row = {'path': relative, 'type': 'file', 'bytes': reader.count,
                                   'sha256': reader.digest.hexdigest()}
                            count += 1; size += reader.count
                        records.write(json.dumps(row, separators=(',', ':')) + '\n')
                        if count and count % 10000 == 0 and row['type'] == 'file':
                            print(json.dumps({'phase': 'archive', 'files': count, 'bytes': size}), flush=True)
    parts.seal()
    for record in parts.records:
        p = OUT / record['path']
        with p.open('rb') as stream: digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if p.stat().st_size != record['bytes'] or digest != record['sha256']:
            raise ValueError('archive part changed')
    checked = checked_bytes = checked_dirs = 0
    with gzip.open(manifest, 'rt', encoding='utf-8') as rows:
        with io.BufferedReader(Joined(parts.records), buffer_size=1024*1024) as joined:
            with tarfile.open(fileobj=joined, mode='r|gz') as archive:
                for member in archive:
                    raw = rows.readline()
                    if not raw: raise ValueError('missing manifest member')
                    row = json.loads(raw)
                    if member.name.rstrip('/') != row['path']:
                        raise ValueError('member identity differs')
                    if row['type'] == 'directory':
                        if not member.isdir(): raise ValueError('directory kind differs')
                        checked_dirs += 1
                    else:
                        if not member.isfile() or member.size != row['bytes']:
                            raise ValueError('file kind/size differs')
                        stream = archive.extractfile(member)
                        if stream is None: raise ValueError('missing file stream')
                        with stream: digest = hashlib.file_digest(stream, 'sha256').hexdigest()
                        if digest != row['sha256']: raise ValueError('member hash differs')
                        checked += 1; checked_bytes += row['bytes']
                        if checked % 50000 == 0:
                            print(json.dumps({'phase': 'verify', 'files': checked}), flush=True)
                if rows.readline(): raise ValueError('unmatched manifest member')
    if (count, size, directories) != (checked, checked_bytes, checked_dirs):
        raise ValueError('archive coverage differs')
    with manifest.open('rb') as stream: manifest_sha = hashlib.file_digest(stream, 'sha256').hexdigest()
    result = {'schema': 'ariadna-e47-saved-run-lossless-custody-v1',
        'source': str(SOURCE), 'archive': str(OUT), 'source_files': count,
        'source_bytes': size, 'source_directories': directories,
        'member_manifest': {'path': manifest.name, 'bytes': manifest.stat().st_size,
                            'sha256': manifest_sha},
        'joined_archive_bytes': parts.total, 'joined_archive_sha256': parts.digest.hexdigest(),
        'parts': parts.records, 'verified_files': checked, 'verified_bytes': checked_bytes,
        'verified_directories': checked_dirs, 'lossless_archive_verified': True,
        'scientific_imports': 0, 'native_calls': 0, 'claims_acquired': 0,
        'runtime_suites_rerun': False, 'elapsed_s': time.monotonic()-started,
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    with (OUT/'custody.json').open('x') as stream:
        json.dump(result, stream, indent=2); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
    for path in OUT.iterdir():
        with path.open('rb') as stream: os.fsync(stream.fileno())
    for path in (OUT, *OUT.parents):
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try: os.fsync(fd)
        finally: os.close(fd)
    print(json.dumps(result), flush=True)

if __name__ == '__main__':
    main()

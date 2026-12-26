"""Retain an already closed E46 run, with no project imports or scientific work."""
from __future__ import annotations

import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import resource
import sys
import tarfile
import time
import traceback

RUN = Path('/private/tmp/ariadna-e46-recovery-retained-20261226/run')
OUT = Path('/private/tmp/e46-cancelled-result-retention-01')
CHUNK = 64 * 1024 * 1024
BLOCK = 1024 * 1024
START, CPU = time.monotonic(), time.process_time()


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def publish(path: Path, value: object) -> None:
    with path.open('xb') as stream:
        stream.write(encode(value))


def file_pin(path: Path) -> str:
    pin = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(BLOCK), b''):
            pin.update(block)
    return pin.hexdigest()


class HashedReader:
    def __init__(self, stream: object) -> None:
        self.stream = stream
        self.pin = hashlib.sha256()
        self.count = 0

    def read(self, size: int = -1) -> bytes:
        value = self.stream.read(size)
        self.pin.update(value)
        self.count += len(value)
        return value


class JoinedReader(io.RawIOBase):
    def __init__(self, parts: list[Path]) -> None:
        self.parts = iter(parts)
        self.current = None
        self.pin = hashlib.sha256()
        self.count = 0

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: bytearray) -> int:
        while True:
            if self.current is None:
                path = next(self.parts, None)
                if path is None:
                    return 0
                self.current = path.open('rb')
            value = self.current.read(len(buffer))
            if value:
                buffer[:len(value)] = value
                self.pin.update(value)
                self.count += len(value)
                return len(value)
            self.current.close()
            self.current = None

    def close(self) -> None:
        if self.current is not None:
            self.current.close()
            self.current = None
        super().close()


def main() -> None:
    assert RUN.is_dir() and not RUN.is_symlink()
    OUT.mkdir()
    (OUT / 'archive').mkdir()
    process_raw = (RUN / 'process.json').read_bytes()
    process = json.loads(process_raw)
    assert encode(process) == process_raw
    assert process['status'] == 'returned', process['status']
    result = json.loads((RUN / 'result.json').read_bytes())
    assert result['outcome'] == 'cancelled', result
    expected = set(process['digests']) | {'process.json'}
    actual = set()
    initial_stat = {}
    for path in RUN.rglob('*'):
        assert not path.is_symlink(), str(path)
        if path.is_file():
            name = path.relative_to(RUN).as_posix()
            actual.add(name)
            stat = path.stat()
            initial_stat[name] = (stat.st_size, stat.st_mtime_ns, stat.st_ino)
        else:
            assert path.is_dir(), str(path)
    assert actual == expected, {'extra': sorted(actual - expected), 'missing': sorted(expected - actual)}
    assert 'cancel.request' in actual
    assert all(f'observations/case-{i:08d}/observation.json' in actual for i in range(3))
    expected_pins = process['digests'] | {'process.json': hashlib.sha256(process_raw).hexdigest()}
    print(json.dumps({'phase': 'inventory', 'files': len(expected), 'original_file_bytes': sum(v[0] for v in initial_stat.values())}), flush=True)
    archive = OUT / 'archive/run.tar.gz'
    manifest = {}
    with archive.open('xb') as raw:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as tar:
                for name in sorted(expected):
                    parts = PurePosixPath(name)
                    assert not parts.is_absolute() and '..' not in parts.parts
                    path = RUN / name
                    size = initial_stat[name][0]
                    info = tarfile.TarInfo(name)
                    info.size = size
                    info.mode = 0o600
                    with path.open('rb') as stream:
                        tracked = HashedReader(stream)
                        tar.addfile(info, tracked)
                    assert tracked.count == size
                    pin = tracked.pin.hexdigest()
                    assert pin == expected_pins[name], name
                    stat = path.stat()
                    assert (stat.st_size, stat.st_mtime_ns, stat.st_ino) == initial_stat[name], name
                    manifest[name] = {'bytes': size, 'sha256': pin}
    total = sum(v['bytes'] for v in manifest.values())
    assert total - len(process_raw) == process['retained_bytes']
    raw_manifest = {'schema': 'ariadna-e46-cancelled-raw-file-manifest-v1', 'root': str(RUN),
                    'file_count': len(manifest), 'original_file_bytes': total,
                    'process_sha256': expected_pins['process.json'], 'files': manifest}
    publish(OUT / 'raw-file-manifest.json', raw_manifest)
    print(json.dumps({'phase': 'archived', 'compressed_bytes': archive.stat().st_size}), flush=True)
    joined_pin = hashlib.sha256()
    parts_metadata, part_paths = [], []
    with archive.open('rb') as stream:
        ordinal = 0
        while data := stream.read(CHUNK):
            path = OUT / f'archive/run.tar.gz.part-{ordinal:03d}'
            with path.open('xb') as target:
                target.write(data)
            joined_pin.update(data)
            pin = hashlib.sha256(data).hexdigest()
            assert file_pin(path) == pin
            parts_metadata.append({'path': path.relative_to(OUT).as_posix(), 'bytes': len(data), 'sha256': pin})
            part_paths.append(path)
            ordinal += 1
    archive_pin = joined_pin.hexdigest()
    assert archive_pin == file_pin(archive)
    assert sum(v['bytes'] for v in parts_metadata) == archive.stat().st_size
    assert all(v['bytes'] == CHUNK for v in parts_metadata[:-1])
    assert 0 < parts_metadata[-1]['bytes'] <= CHUNK
    # Verify the retained split representation itself, not just the unsplit source archive.
    checked_names, checked_bytes = [], 0
    joined = JoinedReader(part_paths)
    with io.BufferedReader(joined, buffer_size=BLOCK) as buffered:
        with gzip.GzipFile(fileobj=buffered, mode='rb') as compressed:
            with tarfile.open(fileobj=compressed, mode='r|') as tar:
                for info in tar:
                    assert info.isfile() and info.name in manifest
                    assert (info.mode, info.uid, info.gid, info.mtime, info.uname, info.gname) == (0o600, 0, 0, 0, '', '')
                    assert info.size == manifest[info.name]['bytes']
                    member = tar.extractfile(info)
                    assert member is not None
                    pin = hashlib.sha256()
                    count = 0
                    for block in iter(lambda: member.read(BLOCK), b''):
                        pin.update(block)
                        count += len(block)
                    assert count == info.size and pin.hexdigest() == manifest[info.name]['sha256'], info.name
                    checked_names.append(info.name)
                    checked_bytes += count
            # Consume gzip trailer and any tar padding to validate the complete compressed stream.
            assert not any(compressed.read())
        assert buffered.read() == b''
    assert checked_names == sorted(expected)
    assert checked_bytes == total
    assert joined.count == archive.stat().st_size and joined.pin.hexdigest() == archive_pin
    # Final source inventory and captured-stat check; hashing above already verified every source file.
    final_actual = set()
    for path in RUN.rglob('*'):
        assert not path.is_symlink()
        if path.is_file():
            name = path.relative_to(RUN).as_posix()
            final_actual.add(name)
            stat = path.stat()
            assert (stat.st_size, stat.st_mtime_ns, stat.st_ino) == initial_stat[name], name
    assert final_actual == actual
    assert (RUN / 'process.json').read_bytes() == process_raw
    scientific = [n for n in sys.modules if n.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'}]
    assert not scientific
    summary = {'schema': 'ariadna-e46-cancelled-process-archive-v1', 'source_root': str(RUN),
        'archive_path': str(archive), 'archive_sha256': archive_pin,
        'compressed_bytes': archive.stat().st_size, 'files': len(manifest),
        'original_file_bytes': total, 'process_sha256': expected_pins['process.json'],
        'all_process_file_digests_verified': True, 'source_files_modified': False,
        'native_arcs_dispatched': 0, 'scientific_imports': 0, 'repository_written': False,
        'archive_header_metadata': 'sorted regular files; mtime/uid/gid zero, mode0600; original file bytes exact',
        'parts': parts_metadata, 'part_size_bytes': CHUNK,
        'raw_file_manifest': {'path': 'raw-file-manifest.json', 'bytes': (OUT / 'raw-file-manifest.json').stat().st_size,
                              'sha256': file_pin(OUT / 'raw-file-manifest.json')},
        'verification': {'joined_parts_sha256_matches_archive': True,
                         'all_split_archive_members_read_and_hashed': True,
                         'archive_member_count': len(checked_names), 'archive_member_bytes': checked_bytes,
                         'exact_sorted_member_inventory': True, 'deterministic_header_metadata': True,
                         'source_inventory_and_file_stats_unchanged': True,
                         'process_bytes_unchanged': True, 'gzip_stream_complete': True},
        'resources': {'elapsed_s': time.monotonic() - START, 'cpu_s': time.process_time() - CPU,
                      'maximum_resident_set_size': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}}
    publish(OUT / 'run-archive.json', summary)
    print(json.dumps(summary, sort_keys=True), flush=True)


try:
    main()
except BaseException as error:
    if OUT.is_dir():
        try:
            publish(OUT / 'retention-error.json', {'type': type(error).__name__, 'message': str(error),
                'traceback': traceback.format_exc(), 'elapsed_s': time.monotonic() - START,
                'cpu_s': time.process_time() - CPU, 'source_run_written': False,
                'partial_outputs_retained': True})
        except BaseException:
            traceback.print_exc()
    raise

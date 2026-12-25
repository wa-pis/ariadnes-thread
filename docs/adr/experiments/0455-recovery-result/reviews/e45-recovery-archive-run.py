"""Losslessly retain closed run file bytes; no evaluator or project imports."""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import tarfile

root = Path('/private/tmp/ariadna-e45-recovery-retained-20261225')
run = root / 'run'
process = json.loads((run / 'process.json').read_bytes())
assert process['status'] == 'returned'
expected = set(process['digests']) | {'process.json'}
actual = {p.relative_to(run).as_posix() for p in run.rglob('*') if p.is_file()}
assert actual == expected
archive = root / 'run.tar.gz'
total = 0
with archive.open('xb') as raw:
    with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as tar:
            for name in sorted(expected):
                path = run / name
                parts = PurePosixPath(name)
                assert not parts.is_absolute() and '..' not in parts.parts
                assert path.is_file() and not path.is_symlink()
                content = path.read_bytes()
                if name != 'process.json':
                    assert hashlib.sha256(content).hexdigest() == process['digests'][name], name
                info = tarfile.TarInfo(name)
                info.size = len(content)
                info.mode = 0o600
                import io
                tar.addfile(info, io.BytesIO(content))
                total += len(content)
assert total - (run/'process.json').stat().st_size == process['retained_bytes']
pin = hashlib.sha256()
with archive.open('rb') as stream:
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        pin.update(block)
result = {'schema': 'ariadna-e45-recovery-run-archive-v1',
          'archive_path': str(archive), 'archive_sha256': pin.hexdigest(),
          'compressed_bytes': archive.stat().st_size, 'files': len(expected),
          'original_file_bytes': total, 'process_sha256': hashlib.sha256((run/'process.json').read_bytes()).hexdigest(),
          'all_process_file_digests_verified': True,
          'source_files_modified': False, 'native_arcs_dispatched': 0,
          'archive_header_metadata': 'sorted regular files; mtime/uid/gid zero, mode0600; original file bytes exact'}
with (root/'run-archive.json').open('x') as stream:
    json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write('\n')
print(json.dumps(result))

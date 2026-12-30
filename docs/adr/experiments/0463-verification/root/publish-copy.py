"""Publish only the independently verified, byte-exact completed result packet."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import time

ROOT = Path('/Users/agrudin/dev/my/ariadna')
SOURCE = Path('/Users/agrudin/ariadna/e47-implementation-20261229/scoped-result-doc-draft-02/staging/0463-scoped-response')
TARGET = ROOT / 'docs/adr/experiments/0463-scoped-response'
OUTPUT = Path(__file__).parent / 'canonical-copy.json'
MANIFEST_SHA = 'cb40b47cdbc52f6d6f08a34ce39f626adf00de49f5c5808dc5b50caed00a6c25'


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


started = time.monotonic()
manifest = SOURCE / 'retained-members.json'
assert digest(manifest) == MANIFEST_SHA and not TARGET.exists() and not OUTPUT.exists()
value = json.loads(manifest.read_bytes())
members = value['members'] + [{'destination': 'retained-members.json',
    'bytes': manifest.stat().st_size, 'sha256': MANIFEST_SHA}]
for row in members:
    relative = Path(row['destination'])
    assert not relative.is_absolute() and '..' not in relative.parts
    source = SOURCE / relative
    assert not any(p.is_symlink() for p in (source, *source.parents))
    assert source.stat().st_size == row['bytes'] and digest(source) == row['sha256']
TARGET.mkdir()
for row in members:
    source, target = SOURCE / row['destination'], TARGET / row['destination']
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as incoming, target.open('xb') as outgoing:
        shutil.copyfileobj(incoming, outgoing, length=1024*1024)
        outgoing.flush()
        os.fsync(outgoing.fileno())
    assert digest(source) == digest(target) == row['sha256']
assert sorted(str(p.relative_to(TARGET)) for p in TARGET.rglob('*') if p.is_file()) == sorted(row['destination'] for row in members)
result = {'schema': 'ariadna-e47-completed-result-canonical-copy-v1', 'passed': True,
    'files': len(members), 'bytes': sum(row['bytes'] for row in members),
    'source': str(SOURCE), 'target': str(TARGET), 'retained_members_sha256': MANIFEST_SHA,
    'all_member_bytes_preserved': True, 'source_or_qualification_modified': False,
    'claims_consumed_or_deleted': 0, 'scientific_dispatches': 0,
    'elapsed_monotonic_s': time.monotonic()-started}
with OUTPUT.open('x') as stream:
    stream.write(json.dumps(result, indent=2, sort_keys=True)+'\n')
print(json.dumps(result, sort_keys=True))

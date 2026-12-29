"""Retain the completed nonclaiming check, without touching old scientific files."""
from pathlib import Path
import gzip
import hashlib
import json
import os
import shutil
import subprocess

ROOT = Path('/Users/agrudin/ariadna/e47-implementation-20261229/custody')
OUT = Path('/Users/agrudin/dev/my/ariadna/docs/adr/experiments/0460/custody')
OUT.mkdir(parents=True, exist_ok=True)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def save(name, value):
    with (OUT / name).open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')


names = ('prefix-summary.json', 'prefix-check-result.json', 'prefix-check-started.json',
         'preparation.json', 'prefix-check-observer.py', 'audit-guard.py', 'prefix-check.stderr',
         'host-and-remote.json', 'static-input-integrity.json', 'static-input-integrity-v2.json',
         'reusable-input-preparation.json', 'reusable-input-static-check.json',
         'native-receipt-static-check.json', 'ci-evidence-authentication.json',
         'historical-observation-cost.json', 'historical-observation-cost-v2.json',
         'prepare-reusable-inputs.py')
for name in names:
    with (ROOT / name).open('rb') as original, (OUT / name).open('xb') as copied:
        shutil.copyfileobj(original, copied)
    assert sha(ROOT / name) == sha(OUT / name)

frozen = ROOT / 'frozen-source'
base = json.loads(Path('/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run/base.json').read_bytes())
sources = {str(p.relative_to(frozen)): sha(p) for p in sorted((frozen / 'src/space_nav').rglob('*.py'))}
assert sources == base['manifest']['sources']
env = os.environ | {'GIT_OPTIONAL_LOCKS': '0'}
head = subprocess.check_output(['git', '-C', str(frozen), 'rev-parse', 'HEAD'], env=env).decode().strip()
status = subprocess.check_output(['git', '-C', str(frozen), 'status', '--porcelain=v1', '--untracked-files=all'], env=env).decode()
assert head == 'bc662f135d0fe88ef49eaa9d1893be103e7da135' and not status
save('frozen-source-identity.json', {'head': head, 'status_porcelain': status,
     'qualified_source_head': base['manifest']['head'], 'sources': sources,
     'all171_sources_exact_archived_qualification': True,
     'explanation': 'bc662f1 changes documentation/evidence/OpenSpec only after9e74; copied code exactly matches all171 original Q pins. Ordinary cold import root points to this independent copy.'})

canonical = ROOT / 'prefix-verdict.json'
compressed = ROOT / 'prefix-verdict.json.gz'
with canonical.open('rb') as source, compressed.open('xb') as raw:
    with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as target:
        shutil.copyfileobj(source, target, length=1024 * 1024)
parts = []
with compressed.open('rb') as source:
    index = 0
    while chunk := source.read(64 * 1024 * 1024):
        name = f'prefix-verdict.json.gz.part-{index:03d}'
        with (OUT / name).open('xb') as target:
            target.write(chunk)
        parts.append({'path': name, 'bytes': len(chunk), 'sha256': sha(OUT / name)})
        index += 1
h = hashlib.sha256()
with gzip.open(compressed, 'rb') as source:
    for chunk in iter(lambda: source.read(1024 * 1024), b''):
        h.update(chunk)
assert h.hexdigest() == sha(canonical)
summary = json.loads((ROOT / 'prefix-summary.json').read_bytes())
assert summary['prefix_sha256'] == sha(canonical)
save('prefix-archive.json', {'schema': 'ariadna-e47-nonclaiming-prefix-custody-v1',
     'canonical_prefix': {'external_path': str(canonical), 'bytes': canonical.stat().st_size,
                          'sha256': sha(canonical)},
     'joined_gzip': {'bytes': compressed.stat().st_size, 'sha256': sha(compressed), 'parts': parts},
     'decompressed_readback_sha256': h.hexdigest(),
     'raw_stdout_sha256': sha(ROOT / 'prefix-check.stdout'),
     'raw_stdout_reconstruction': 'canonical prefix bytes followed by UTF-8 scientific-imports:0 and newline',
     'read_only': True, 'claim_acquisition': False, 'retained_integrations': 0,
     'old_raw_package': '/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run',
     'old_complete_custody_reference': '../../0459-interruption/custody-verification.json',
     'fresh_scope': 'All six committed decisions and complete observations replayed. Original process remains incomplete; partial case37/solver6 do not advance the accepted center. This is not a new full archive-member audit of the incomplete tail.'})
with (OUT / 'README.md').open('x') as stream:
    stream.write('''# Fresh saved-only E46 prefix check for E47

The [summary](prefix-summary.json), [observer receipt](prefix-check-result.json)
and [archive manifest](prefix-archive.json) retain a successful fresh cold check
on an independent frozen source copy. Six committed events retain four accepted
corrections and the complete observed response at case6/7; case37 and solver
attempt6 remain unconsumed. Original process completion, mission closure and
physical validation remain false. Both permanent run claims stayed byte-identical;
the final audit claim stayed absent. No scientific package import, native arc,
optimizer call, consumed drive restart or scheduling occurred.

The compressed canonical verdict is lossless, read back and split into parts no
larger than64MiB. The archive manifest pins its external permanent source and
ordered parts. Joining and decompressing the parts recovers the exact135733298
canonical bytes. Appending `scientific-imports:0` plus a newline recovers the
original guarded stdout hash. Full native raw files and the independent frozen
checkout remain permanent outside Git; this publication does not copy or relabel
the old physical campaign. Historical complete raw custody remains in ADR0459.

[frozen-source-identity.json](frozen-source-identity.json) proves all171 code pins
equal the original qualification. The new E47 implementation is separately
unqualified by this historical check. [Static input verification](static-input-integrity-v2.json)
authenticates507 independent-investigation files and the original refresh event.
The earlier failed direct compact-model equality assumption is preserved in
[the first attempt](static-input-integrity.json); the compact intentionally omits
two documented evidence maps. [Resource costs](historical-observation-cost-v2.json)
correct the [first receipt-field interpretation](historical-observation-cost.json):
physical resource identity is distinct from CPU/elapsed resources.json. Neither
failure changed original bytes, tolerances, physical outcomes or claims.
''')
manifest = {'schema': 'ariadna-e47-custody-publication-members-v1', 'files': {
    str(path.relative_to(OUT)): {'bytes': path.stat().st_size, 'sha256': sha(path)}
    for path in sorted(OUT.rglob('*')) if path.is_file()}}
save('members.json', manifest)
print(json.dumps({'files': len(manifest['files']), 'canonical_sha256': sha(canonical),
                  'compressed_bytes': compressed.stat().st_size, 'parts': parts}, indent=2))

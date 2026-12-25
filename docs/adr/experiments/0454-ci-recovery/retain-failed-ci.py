import datetime
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tarfile

repo = Path('/Users/agrudin/dev/my/ariadna')
output = repo / 'docs/adr/experiments/0453-merged-ci-attempt1'
output.mkdir(exist_ok=False)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

inventory = {}
for lane in ('portable', 'live'):
    source = Path('/private/tmp/e45-integration-ci-artifact-' + lane)
    files = sorted(path for path in source.rglob('*') if path.is_file())
    assert files and all(not path.is_symlink() for path in source.rglob('*'))
    archive = output / (lane + '.tar.gz')
    with archive.open('xb') as raw:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|') as bundle:
                for path in files:
                    info = bundle.gettarinfo(str(path), arcname=path.relative_to(source).as_posix())
                    info.uid = info.gid = 0
                    info.uname = info.gname = ''
                    info.mtime = 0
                    with path.open('rb') as stream:
                        bundle.addfile(info, stream)
    inventory[lane] = {'archive': archive.name, 'bytes': archive.stat().st_size, 'sha256': sha(archive),
        'files': {path.relative_to(source).as_posix(): {'bytes': path.stat().st_size, 'sha256': sha(path)} for path in files}}
    with tarfile.open(archive, 'r:gz') as bundle:
        assert len(bundle.getmembers()) == len(files)
        for member in bundle:
            assert member.isfile()
            raw = bundle.extractfile(member).read()
            assert len(raw) == inventory[lane]['files'][member.name]['bytes']
            assert hashlib.sha256(raw).hexdigest() == inventory[lane]['files'][member.name]['sha256']

copies = {'/private/tmp/e45-integration-ci-run-final.json': 'run.json',
          '/private/tmp/e45-integration-ci-timeout-durations.json': 'partial-durations.json',
          '/private/tmp/e45-integration-ci-live-review.json': 'independent-live-review.json'}
for src, name in copies.items():
    shutil.copyfile(src, output / name)
source_log = Path('/private/tmp/e45-integration-ci-failed.log')
with gzip.GzipFile(filename='', mode='wb', fileobj=(output / 'failed-workflow.log.gz').open('xb'), mtime=0) as stream:
    stream.write(source_log.read_bytes())
assert gzip.decompress((output / 'failed-workflow.log.gz').read_bytes()) == source_log.read_bytes()
summary = {'schema': 'ariadna-e45-merged-ci-attempt1-v1',
    'retained_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'merge_sha': '380fbc5cbfe4c855c91471f5c5b50995cd1336b4',
    'run_id': 51697084219, 'run_url': 'https://github.com/wa-pis/ariadnes-thread/actions/runs/51697084219',
    'ci_conclusion': 'failure', 'portable_complete': False,
    'portable_selected': 12154, 'portable_started': 7768, 'portable_completed': 7767,
    'portable_completed_outcomes': {'passed': 7741, 'failed': 1, 'skipped': 25},
    'portable_incomplete': ['tests/test_research_orbit_padded_exact_cli.py::test_actual_cold_padded_full239_717_and_retained_partial[]'],
    'portable_not_started': 4386,
    'failed_nodeid': 'tests/test_research_ignition_contract.py::test_actual_retained_admission_is_cold_and_science_free',
    'failed_boundary': 'original installed digest guard for lib/python3.12/site-packages/tudatpy/kernel.so; science-imports:0',
    'termination': 'GitHub required-lane step timed out after 150 minutes; no completed portable result/JUnit/after-snapshot',
    'live': {'selected': 531, 'passed': 484, 'skipped': 47, 'failed': 0, 'errors': 0, 'complete': True},
    'qualification_complete': False, 'retained_E45_3_executed': False,
    'physical_validation': False, 'target_closure': False,
    'failed_log_uncompressed_sha256': sha(source_log), 'artifacts': inventory}
(output / 'result.json').write_text(json.dumps(summary, sort_keys=True, indent=2, allow_nan=False) + '\n')
print(json.dumps({'output': str(output), 'archives': {k: {'bytes': v['bytes'], 'files': len(v['files'])} for k,v in inventory.items()}, 'portable_complete': False}))

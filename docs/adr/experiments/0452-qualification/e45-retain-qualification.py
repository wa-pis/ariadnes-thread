"""Retain completed E45 qualification evidence; never dispatch science."""
from __future__ import annotations

import hashlib
import json
from importlib.abc import MetaPathFinder
from pathlib import Path
import shutil
import subprocess
import sys


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy'):
            raise AssertionError('qualification assembly imported science: ' + fullname)


sys.meta_path.insert(0, ForbidScience())
from space_nav.research_native_epoch import ignition_entry, ignition_workflow
from space_nav.research_e31.tnw_refusal_contract import encode

REPO = Path('/Users/agrudin/dev/my/ariadna')
FULL = Path('/private/tmp/ariadna-e45-qualification-i_xq67m_')
OUT = REPO/'docs/adr/experiments/0452-qualification'
NATIVE = FULL/'live-tmp/test_frozen_ignition_clock_ori0'


def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            result.update(block)
    return result.hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(encode(value))


assert read(FULL/'full-complete.json') == {
    'checkout_identical': True, 'complete': True, 'nonignored_files': 3884,
    'retained_mission_dispatch': False}
baseline = read(FULL/'snapshot-before-live.json')
for name in ('snapshot-after-live.json', 'snapshot-after-portable.json', 'snapshot-final.json'):
    assert read(FULL/name) == baseline, name
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip() == baseline['head']
assert subprocess.check_output(['git', 'status', '--porcelain=v1', '--untracked-files=all'], cwd=REPO, text=True) == baseline['status']
for name, pin in baseline['files'].items():
    assert sha(REPO/name) == pin, name
OUT.mkdir()
for name in ('full', 'focused', 'reviews', 'native-controls'):
    (OUT/name).mkdir()
for path in FULL.iterdir():
    if path.is_file():
        shutil.copyfile(path, OUT/'full'/path.name)
for path in sorted(Path('/private/tmp').glob('e45-*.log')):
    shutil.copyfile(path, OUT/'focused'/path.name)
for name in ('e45-independent-source-review-02.json', 'e45-live-metadata-independent-review-01.json',
             'e45-publication-recipe-review-01.json', 'e45-full-suite-independent-review-01.json'):
    path = Path('/private/tmp')/name
    if path.exists():
        shutil.copyfile(path, OUT/'reviews'/name)
for name in ('native-controls-audit.json', 'native-controls-pack.json'):
    shutil.copyfile(NATIVE/name, OUT/'native-controls'/('original-'+name))
shutil.copyfile(NATIVE/'native-controls/process.json', OUT/'native-controls/process.json')
original = read(NATIVE/'native-controls-pack.json')
archive = NATIVE/'native-controls.tar.gz'
assert archive.stat().st_size == original['parts'][0]['bytes']
assert sha(archive) == original['parts'][0]['sha256']
parts = []
joined = hashlib.sha256()
with archive.open('rb') as source:
    index = 0
    while block := source.read(64*1024*1024):
        target = OUT/'native-controls'/f'controls.tar.gz.part-{index:03d}'
        with target.open('xb') as stream:
            stream.write(block)
        pin = hashlib.sha256(block).hexdigest()
        assert sha(target) == pin
        parts.append({'path': target.relative_to(REPO).as_posix(), 'sha256': pin, 'bytes': len(block)})
        joined.update(block)
        index += 1
assert joined.hexdigest() == original['parts'][0]['sha256']
descriptor = {'schema': original['schema'], 'parts': parts, 'manifest_sha256': original['manifest_sha256']}
put(OUT/'controlled-evidence.json', descriptor)
boundary = ignition_workflow.NativeBoundary()
bundle = boundary.saved(REPO)
inventory = ignition_entry.inventory(REPO, boundary, bundle)
put(OUT/'inventory.json', inventory)
put(OUT/'terminal-bridge.json', bundle['prior_E43_qualification']['terminal_bridge'])
put(OUT/'suite-summary.json', {
    'schema': 'ariadna-e45-full-qualification-suites-v1',
    'measured_base_revision': baseline['head'], 'frozen_worktree_file_count': len(baseline['files']),
    'live': read(FULL/'live-result.json') | {'passed':531, 'deselected':11800, 'skipped':0},
    'portable': read(FULL/'portable-result.json') | {'passed':11755, 'skipped':45, 'deselected':531},
    'skip_scope': '45 opt-in exact historical-environment checks; original skip reasons retained in portable.stdout',
    'checkout_frozen_through_both_suites': True,
    'archive_bytes': archive.stat().st_size, 'archive_sha256': joined.hexdigest(),
    'raw_manifest_indexed_files': 211107,
    'raw_indexed_bytes': sum(p['bytes'] for p in read(NATIVE/'native-controls/manifest.json')['files'].values()),
    'spice_query_count': None, 'controlled_fixture': 'manufactured dynamics in actual pinned native engine',
    'retained_mission_dispatch': False, 'physical_validation': False, 'target_closure':False,
    'prior_focused_resources': 'elapsed values and failures retained in original logs; unmeasured CPU/RSS remain unknown',
    'prior_pytest_temporary_directories': 'Earlier pytest-708 and pytest-724 directories no longer present before retention; original failure logs are retained, and complete current-suite evidence remains outside checkout.',
    'full_suites_rerun_after_documentation': False})
assert not any(k.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for k in sys.modules)
print(json.dumps({'retained_at':str(OUT), 'parts':len(parts), 'archive_sha256': joined.hexdigest(),
                  'source_count':len(inventory['inputs']['sources']), 'science_imports':0}))

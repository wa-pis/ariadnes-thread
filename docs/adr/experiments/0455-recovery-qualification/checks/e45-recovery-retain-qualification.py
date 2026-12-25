"""Retain the completed recovery Make evidence; never collect or dispatch science.

Run only after root review of the positive full completion, using the qualified
space-nav interpreter with -IB. The checkout must still match the full snapshot.
"""
from __future__ import annotations

import hashlib
from importlib.abc import MetaPathFinder
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy'):
            raise AssertionError('qualification retention imported science: ' + fullname)


sys.meta_path.insert(0, ForbidScience())
assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
from space_nav.research_native_epoch import ignition_entry, ignition_workflow
from space_nav.research_e31.tnw_refusal_contract import encode

REPO = Path('/Users/agrudin/dev/my/ariadna')
FULL = Path('/private/tmp/ariadna-e45-recovery-full-20261225')
OUT = REPO/'docs/adr/experiments/0455-recovery-qualification'
OLD = REPO/'docs/adr/experiments/0453-integrated-ignition-qualification.json'
REVIEW_ROOT = Path('/private/tmp/ariadna-practical-m3-20261225')
COMMAND = ['make', 'CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'ENV=space-nav', 'check']
ENV = os.environ | {'GIT_OPTIONAL_LOCKS': '0', 'PYTHONDONTWRITEBYTECODE': '1'}
CHANGED = {'src/space_nav/research_native_epoch/ignition_audit.py',
           'src/space_nav/research_native_epoch/ignition_entry.py'}


def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            value.update(block)
    return value.hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def put(path, value):
    with path.open('xb') as stream:
        stream.write(encode(value))


def git(*args):
    return subprocess.check_output(['git', *args], cwd=REPO, env=ENV)


def descriptor(path):
    return {'path': path.relative_to(REPO).as_posix(), 'sha256': sha(path)}


def check_current_snapshot(baseline):
    assert git('rev-parse', '--show-toplevel').decode().strip() == str(REPO)
    assert git('rev-parse', 'HEAD').decode().strip() == baseline['head']
    assert git('branch', '--show-current').decode().strip() == baseline['branch'] == 'dev'
    assert not git('ls-files', '-u') and baseline['merge_head'] is None
    merge = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'MERGE_HEAD'],
                           cwd=REPO, env=ENV, capture_output=True, check=False)
    assert merge.returncode == 1
    assert git('status', '--porcelain=v1', '--untracked-files=all').decode() == baseline['status']
    names = {os.fsdecode(name) for name in git('ls-files', '--cached', '--others',
              '--exclude-standard', '-z').split(b'\0') if name}
    assert names == set(baseline['files'])
    links = {}
    for name, pin in baseline['files'].items():
        path = REPO/name
        if path.is_symlink():
            links[name] = os.readlink(path)
            assert hashlib.sha256(os.fsencode(links[name])).hexdigest() == pin, name
        else:
            assert path.is_file() and sha(path) == pin, name
    assert links == baseline['symlink_targets']
    index = Path(os.fsdecode(git('rev-parse', '--git-path', 'index')).strip())
    if not index.is_absolute():
        index = REPO/index
    assert sha(index) == baseline['raw_index_sha256']
    assert hashlib.sha256(git('ls-files', '--stage', '-z')).hexdigest() == baseline['semantic_index_sha256']


def suite(line):
    match = re.fullmatch(r'(.+) in (\d+(?:\.\d+)?)s(?: \([^\n]+\))?', line)
    assert match is not None, line
    value = {name: 0 for name in ('passed', 'skipped', 'deselected', 'xfailed', 'xpassed', 'failed', 'errors', 'warnings')}
    seen = set()
    for term in match[1].split(', '):
        count = re.fullmatch(r'(\d+) (passed|skipped|deselected|xfailed|xpassed|failed|errors?|warnings?)', term)
        assert count is not None, term
        name = {'error': 'errors', 'warning': 'warnings'}.get(count[2], count[2])
        assert name not in seen
        seen.add(name)
        value[name] = int(count[1])
    assert value['passed'] > 0 and value['failed'] == value['errors'] == 0
    return value | {'raw_summary': line, 'pytest_reported_elapsed_s': float(match[2]),
                    'cpu_s': None, 'maximum_resident_set_size_bytes': None,
                    'resource_scope': 'pytest summary elapsed only; per-lane CPU/RSS were not measured'}


assert len(sys.argv) == 1 and not OUT.exists()
complete = read(FULL/'complete.json')
assert complete == {'complete': True, 'exact_make_check_passed': True,
    'portable_and_live_passed': True, 'checkout_and_index_identical': True,
    'physical_native_fixture_count': 1, 'retained_mission_dispatch': False}
baseline = read(FULL/'snapshot-before.json')
assert read(FULL/'snapshot-after.json') == baseline
result = read(FULL/'result.json')
started = read(FULL/'started.json')
assert result['command'] == started['command'] == COMMAND
assert result['exit_code'] == 0 and result['interruption'] is None
assert result['checkout_and_index_identical'] is result['complete_ordered_portable_and_live_summaries'] is True
assert result['actual_remote_head'] == started['actual_remote_head'] == started['expected_remote_head']
assert result['checkout_clean'] == baseline['checkout_clean']
assert started['qualified_local_head'] == baseline['head']
assert sha(FULL/'observer.py') == started['observer_sha256']
assert result['frozen_files'] == len(baseline['files'])
assert result['retained_mission_dispatch'] is result['physical_validation'] is result['target_closure'] is False
assert len(result['native_fixture_directories']) == 1
assert len(result['suite_summaries']) == 2
portable, live = map(suite, result['suite_summaries'])
stdout = (FULL/'make.stdout').read_text(errors='replace')
prefix = '/opt/homebrew/Caskroom/miniforge/base/bin/conda run --no-capture-output -n space-nav python -m pytest -q -ra '
positions = [stdout.index(prefix+'--offline\n'), stdout.index(portable['raw_summary']),
             stdout.index(prefix+'-m live\n'), stdout.index(live['raw_summary'])]
assert positions == sorted(set(positions))
assert stdout.count(prefix+'--offline\n') == stdout.count(prefix+'-m live\n') == 1

native = Path(result['native_fixture_directories'][0])
assert not native.is_symlink() and native.resolve(strict=True) == native
pytest_root = Path(started['pytest_temporary_root']).resolve(strict=True)
assert native.parent.parent == pytest_root and not native.parent.is_symlink()
assert native.parent.name not in started['prior_pytest_directories']
assert native.name.startswith('test_frozen_ignition_clock_ori')
assert not native.is_relative_to(REPO)
assert not (native/'native-controls').is_symlink() and (native/'native-controls').is_dir()
for name in ('native-controls-pack.json', 'native-controls-audit.json', 'native-controls.tar.gz',
             'native-controls/manifest.json', 'native-controls/process.json'):
    assert not (native/name).is_symlink() and (native/name).is_file(), name
original = read(native/'native-controls-pack.json')
assert (native/'native-controls-pack.json').read_bytes() == encode(original)
assert original['schema'] == 'ariadna-e45-qualified-controls-archive-v1'
assert len(original['parts']) == 1 and original['parts'][0]['path'] == 'native-controls.tar.gz'
archive = native/'native-controls.tar.gz'
assert archive.stat().st_size == original['parts'][0]['bytes']
assert sha(archive) == original['parts'][0]['sha256']
manifest = read(native/'native-controls/manifest.json')
assert sha(native/'native-controls/manifest.json') == original['manifest_sha256']
assert (native/'native-controls/manifest.json').read_bytes() == encode(manifest)
audit = read(native/'native-controls-audit.json')
assert audit['artifact_valid'] is audit['qualified'] is audit['capture_complete'] is True
assert audit['first_error'] is None and audit['errors'] == []
assert audit['manifest_sha256'] == original['manifest_sha256']
assert (audit['controller_arcs'], audit['primitive_controls'], audit['origin_controls']) == (8796, 17590, 9)
process = read(native/'native-controls/process.json')
assert manifest['files']['process.json'] == {'bytes': (native/'native-controls/process.json').stat().st_size,
                                           'sha256': sha(native/'native-controls/process.json')}
assert process['first_error'] is None

boundary = ignition_workflow.NativeBoundary()
bundle = boundary.saved(REPO)
inventory = ignition_entry.inventory(REPO, boundary, bundle)
old = read(OLD)
old_sources, sources = old['inputs']['sources'], inventory['inputs']['sources']
assert set(sources) == set(old_sources) and len(sources) == 164
assert {name for name in sources if sources[name] != old_sources[name]} == CHANGED
assert inventory['inputs']['runtime'] == old['inputs']['runtime']
assert inventory['collector_source_sha256'] == old['collector_source_sha256']
assert len(inventory['collector_source_sha256']) == 2
assert all(inventory[key] == old[key] for key in inventory if key not in ('inputs', 'source_compatibility'))
assert manifest['source_sha256'] == sources
assert manifest['collector_source_sha256'] == inventory['collector_source_sha256']
assert manifest['installed_sha256'] == bundle['native_control_installed_sha256']
assert manifest['frozen_inputs_sha256'] == inventory['native_control_inputs_sha256']
assert manifest['plan_sha256'] == audit['plan_sha256'] == inventory['plan_sha256']
assert encode(bundle['prior_E43_qualification']['terminal_bridge']) == encode(old['terminal_bridge'])
assert all(baseline['files'][name] == pin for name, pin in sources.items())
assert all(baseline['files'][name] == pin for name, pin in inventory['collector_source_sha256'].items())
review_index_path = REVIEW_ROOT/'e45-recovery-source-api-review-attempt-index.json'
review_index = read(review_index_path)
assert review_index['schema'] == 'ariadna-e45-source-api-review-attempt-index-v1'
assert [item['reader_exit'] for item in review_index['attempts']] == [1, 0]
assert len(review_index['files']) == 8
for name, pin in review_index['files'].items():
    assert Path(name).name == name
    path = REVIEW_ROOT/name
    assert path.is_file() and not path.is_symlink()
    assert {'bytes': path.stat().st_size, 'sha256': sha(path)} == pin
review_path = REVIEW_ROOT/'e45-recovery-source-api-review-v2.json'
assert sha(review_path) == '97f2cc9ba84dc91d95b98f644b27ef756eb476a7afb7693af4f113b184c3fc61'
source_review = read(review_path)
assert source_review['compatibility'] == inventory['source_compatibility']
assert source_review['reviewed'] is source_review['passed'] is True
assert source_review['reviewed_head'] == baseline['head']
review_inventory = REVIEW_ROOT/'e45-recovery-inventory.json'
assert sha(review_inventory) == 'd8bc96c583c1c1499c2a3d06071d1f3cefb934adc03b42afd1144094810374ff'
assert read(review_inventory) == inventory
full_names = {'observer.py', 'snapshot-before.json', 'snapshot-after.json', 'started.json',
              'make.stdout', 'make.stderr', 'result.json', 'complete.json'}
assert {path.name for path in FULL.iterdir()} == full_names
assert all((FULL/name).is_file() and not (FULL/name).is_symlink() for name in full_names)
assert not any(k.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy') for k in sys.modules)
check_current_snapshot(baseline)

# The first checkout mutation occurs only here, after every completion/freeze check.
OUT.mkdir()
for name in ('full', 'native-controls', 'reviews'):
    (OUT/name).mkdir()
for name in sorted(full_names):
    source = FULL/name
    assert source.is_file() and not source.is_symlink()
    shutil.copyfile(source, OUT/'full'/name)
    assert sha(OUT/'full'/name) == sha(source)
for name in sorted(set(review_index['files']) | {review_index_path.name, review_inventory.name}):
    shutil.copyfile(REVIEW_ROOT/name, OUT/'reviews'/name)
    assert sha(REVIEW_ROOT/name) == sha(OUT/'reviews'/name)
for source, target in (
    ('native-controls-audit.json', 'original-native-controls-audit.json'),
    ('native-controls-pack.json', 'original-native-controls-pack.json'),
    ('native-controls/manifest.json', 'manifest.json'),
    ('native-controls/process.json', 'process.json')):
    shutil.copyfile(native/source, OUT/'native-controls'/target)
    assert sha(native/source) == sha(OUT/'native-controls'/target)
parts, joined, copied = [], hashlib.sha256(), 0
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
        copied += len(block)
        index += 1
assert copied == original['parts'][0]['bytes'] and joined.hexdigest() == original['parts'][0]['sha256']
put(OUT/'controlled-evidence.json', {'schema': original['schema'], 'parts': parts,
                                  'manifest_sha256': original['manifest_sha256']})
put(OUT/'inventory.json', inventory)
put(OUT/'terminal-bridge.json', bundle['prior_E43_qualification']['terminal_bridge'])
put(OUT/'suite-summary.json', {
    'schema': 'ariadna-e45-full-qualification-suites-v1',
    'measured_base_revision': baseline['head'], 'frozen_worktree_file_count': len(baseline['files']),
    'qualified_checkout_clean': baseline['checkout_clean'], 'qualified_checkout_status': baseline['status'],
    'raw_index_sha256': baseline['raw_index_sha256'], 'semantic_index_sha256': baseline['semantic_index_sha256'],
    'portable': portable, 'live': live, 'raw_make_result': result,
    'aggregate_make_resources': {name: result[name] for name in
        ('elapsed_s', 'cpu_s', 'maximum_resident_set_size_bytes', 'rss_definition')},
    'checkout_and_index_frozen_through_both_suites': True,
    'completion': descriptor(OUT/'full/complete.json'),
    'archive_bytes': copied, 'archive_sha256': joined.hexdigest(), 'chunk_bytes_maximum': 64*1024*1024,
    'raw_manifest_indexed_files': len(manifest['files']),
    'raw_indexed_bytes': sum(item['bytes'] for item in manifest['files'].values()),
    'native_control_audit': audit, 'native_process_resources': process,
    'native_fixture': str(native), 'native_collection_repeated_during_retention': False,
    'changed_production_sources_from_0453': sorted(CHANGED), 'collectors_unchanged_from_0453': True,
    'prior_0453_qualification': descriptor(OLD),
    'source_api_review_attempt_index': descriptor(OUT/'reviews'/review_index_path.name),
    'accepted_source_api_review': descriptor(OUT/'reviews'/review_path.name),
    'reviewed_inventory': descriptor(OUT/'reviews'/review_inventory.name),
    'spice_query_count': None, 'controlled_fixture': 'manufactured dynamics in actual pinned native engine',
    'full_suites_rerun_after_documentation': False,
    'retained_mission_dispatch': False, 'physical_validation': False, 'target_closure': False})
assert not any(k.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy') for k in sys.modules)
print(json.dumps({'retained_at': str(OUT), 'parts': len(parts), 'archive_sha256': joined.hexdigest(),
                  'portable': portable['raw_summary'], 'live': live['raw_summary'],
                  'source_count': len(sources), 'science_imports': 0, 'retained_mission_dispatch': False}))

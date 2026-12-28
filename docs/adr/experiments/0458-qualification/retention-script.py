"""Retain ADR0458 qualification from one completed frozen full Make, without science.

Prepared only; run after root review:
    python -IB retention-script.py [FINAL_SOURCE_REVIEW_JSON]
        --focused-artifact GROUP LABEL SOURCE [repeat for every focused/check log]
Optional --failed-full DIR preserves a completed failed observer elsewhere.
The script never recollects controls, replays a receipt, or consumes a claim.
"""
from __future__ import annotations

import argparse
import hashlib
from importlib.abc import MetaPathFinder
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> None:
        if fullname.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy'):
            raise AssertionError('E46 retention imported science: ' + fullname)


sys.meta_path.insert(0, ForbidScience())
assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e41 import continuation_entry as entry
from space_nav.research_native_epoch.continuation_qualification import manufactured_plan, STOP
from space_nav.research_native_epoch.ladder_entry import bridge

REPO = Path('/Users/agrudin/dev/my/ariadna')
FULL = Path('/Users/agrudin/ariadna/e46-recovery-20261228/qualification-full-02')
OUT = REPO/'docs/adr/experiments/0458-qualification'
Q = REPO/'docs/adr/experiments/0458-qualification.json'
OLD = REPO/entry.PRIOR_Q  # Immutable E45 baseline/native authority, not the last E46 source delta.
PREVIOUS_E46 = REPO/'docs/adr/experiments/0457-qualification.json'
PREVIOUS_E46_SHA256 = '0baecce3d373af8842fda44e741c18a8cfe40d852a9fca50f3a327a9a993f71d'
STATIC_INVENTORY = Path('/Users/agrudin/ariadna/e46-recovery-20261228/qualification-preparation/static-inventory.json')
SOURCE_REVIEW = Path('/Users/agrudin/ariadna/e46-recovery-20261228/qualification-preparation/source-api-review.json')
OBSERVER_SHA256 = 'effc12ce2d0a69b90e004f109017581d12c669d2147bdc40510abc912c862f32'
DECLARED_E46_DELTA = frozenset({
    'src/space_nav/research_e41/continuation_store.py',
    'src/space_nav/research_e41/continuation_recovery.py',
    'src/space_nav/research_e41/continuation.py',
    'src/space_nav/research_e41/continuation_entry.py',
})
REQUIRED_FOCUSED_GROUPS = frozenset({'durability', 'progress', 'static'})
CHUNK = 64*1024*1024
COMMAND = ['make', 'CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'ENV=space-nav', 'check']
ENV = os.environ | {'GIT_OPTIONAL_LOCKS': '0', 'PYTHONDONTWRITEBYTECODE': '1'}
FULL_NAMES = {'observer.py', 'snapshot-before.json', 'snapshot-after.json', 'started.json',
              'make.stdout', 'make.stderr', 'result.json', 'complete.json'}
COMPLETE = {'complete': True, 'exact_make_check_passed': True,
    'portable_and_live_passed': True, 'checkout_and_index_identical': True,
    'physical_native_fixture_count': 1, 'retained_mission_dispatch': False}


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            value.update(block)
    return value.hexdigest()


def read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def put(path: Path, value: Any) -> None:
    with path.open('xb') as stream:
        stream.write(encode(value))


def regular(path: Path) -> None:
    assert path.is_file() and not path.is_symlink(), str(path)
    assert path.resolve(strict=True) == path, str(path)


def git(*args: str) -> bytes:
    return subprocess.check_output(['git', *args], cwd=REPO, env=ENV)


def descriptor(path: Path) -> dict[str, Any]:
    return {'path': path.relative_to(REPO).as_posix(), 'sha256': sha(path)}


def copy(source: Path, target: Path) -> None:
    regular(source)
    assert not target.exists() and not target.is_symlink()
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    assert sha(source) == sha(target)


def check_snapshot(before: dict[str, Any]) -> None:
    assert git('rev-parse', '--show-toplevel').decode().strip() == str(REPO)
    assert git('rev-parse', 'HEAD').decode().strip() == before['head']
    assert git('branch', '--show-current').decode().strip() == before['branch'] == 'dev'
    assert before['merge_head'] is None and not git('ls-files', '-u')
    merge = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'MERGE_HEAD'],
        cwd=REPO, env=ENV, capture_output=True, check=False)
    assert merge.returncode == 1
    assert git('status', '--porcelain=v1', '--untracked-files=all').decode() == before['status']
    names = {os.fsdecode(n) for n in git('ls-files', '--cached', '--others',
        '--exclude-standard', '-z').split(b'\0') if n}
    assert names == set(before['files'])
    links = {}
    for name, pin in before['files'].items():
        path = REPO/name
        if path.is_symlink():
            links[name] = os.readlink(path)
            assert hashlib.sha256(os.fsencode(links[name])).hexdigest() == pin, name
        else:
            assert path.is_file() and sha(path) == pin, name
    assert links == before['symlink_targets']
    index = Path(os.fsdecode(git('rev-parse', '--git-path', 'index')).strip())
    if not index.is_absolute():
        index = REPO/index
    assert sha(index) == before['raw_index_sha256']
    assert hashlib.sha256(git('ls-files', '--stage', '-z')).hexdigest() == before['semantic_index_sha256']


def suite(line: str) -> dict[str, Any]:
    match = re.fullmatch(r'(.+) in (\d+(?:\.\d+)?)s(?: \([^\n]+\))?', line)
    assert match is not None, line
    value = dict.fromkeys(('passed', 'skipped', 'deselected', 'xfailed', 'xpassed', 'failed', 'errors', 'warnings'), 0)
    seen = set()
    for term in match[1].split(', '):
        count = re.fullmatch(r'(\d+) (passed|skipped|deselected|xfailed|xpassed|failed|errors?|warnings?)', term)
        assert count is not None, term
        name = {'error': 'errors', 'warning': 'warnings'}.get(count[2], count[2])
        assert name not in seen
        seen.add(name)
        value[name] = int(count[1])
    assert value['passed'] > 0 and value['failed'] == value['errors'] == value['xpassed'] == 0
    return value | {'raw_summary': line, 'pytest_reported_elapsed_s': float(match[2]),
        'cpu_s': None, 'maximum_resident_set_size_bytes': None,
        'resource_scope': 'pytest summary elapsed only; per-lane CPU/RSS unmeasured'}


def physical_fixture(path: Path, started: dict[str, Any], generation: Path | None = None) -> Path:
    root = Path(started['pytest_temporary_root']).resolve(strict=True)
    assert path.is_dir() and not path.is_symlink() and path.resolve(strict=True) == path
    assert path.parent.parent == root and not path.parent.is_symlink()
    assert path.parent.name not in started['prior_pytest_directories']
    assert str(path.parent) not in started['prior_resolved_pytest_directories']
    assert generation is None or path.parent == generation
    assert not path.is_relative_to(REPO)
    return path


def package(fixture: Path, prefix: str, expected: dict[str, Any], bundle: dict[str, Any],
            *, dynamic: bool) -> dict[str, Any]:
    folder = fixture/prefix
    names = {'descriptor': fixture/f'{prefix}-pack.json', 'audit': fixture/f'{prefix}-audit.json',
        'archive': fixture/f'{prefix}.tar.gz', 'manifest': folder/'manifest.json', 'process': folder/'process.json'}
    assert folder.is_dir() and not folder.is_symlink()
    for path in names.values():
        regular(path)
    original, audit, manifest, process = (read(names[key]) for key in ('descriptor', 'audit', 'manifest', 'process'))
    assert names['descriptor'].read_bytes() == encode(original)
    assert original['schema'] == 'ariadna-e45-qualified-controls-archive-v1'
    assert len(original['parts']) == 1 and original['parts'][0]['path'] == names['archive'].name
    archive = names['archive']
    assert archive.stat().st_size == original['parts'][0]['bytes'] and sha(archive) == original['parts'][0]['sha256']
    assert original['manifest_sha256'] == sha(names['manifest']) == audit['manifest_sha256']
    assert names['manifest'].read_bytes() == encode(manifest)
    assert manifest['files']['process.json'] == {'bytes': names['process'].stat().st_size, 'sha256': sha(names['process'])}
    assert audit['artifact_valid'] is audit['qualified'] is audit['capture_complete'] is True
    assert audit['first_error'] is None and audit['errors'] == []
    assert manifest['source_sha256'] == expected['inputs']['sources']
    collectors = expected['collector_source_sha256'] | (expected['dynamic_collector_source_sha256'] if dynamic else {})
    assert manifest['collector_source_sha256'] == collectors
    assert manifest['installed_sha256'] == bundle['native_control_installed_sha256']
    assert manifest['frozen_inputs_sha256'] == expected['native_control_inputs_sha256']
    if dynamic:
        plan = manufactured_plan(bundle)
        count = next(s['index'] for s in plan['segments'] if s['origin_slot'] == 3)+1
        stop = {'type': 'ValueError', 'message': STOP, 'stage': plan['segments'][count-1]['name']}
        assert manifest['schema'] == 'ariadna-e46-dynamic-native-pack-v1'
        assert manifest['qualification_only'] is True and manifest['full_mission_claim'] is False
        assert audit['full_mission_claim'] is False
        assert audit['controller_arcs'] == process['attempted_native_arcs'] == process['returned_native_arcs'] == 2*count
        assert audit['primitive_controls'] == process['primitive_controls'] == 4 and audit['zero_ode_native_calls'] == 2
        assert process['first_error'] == stop and process['unexpected_error'] is None
        plan_pin = hashlib.sha256(encode(plan)).hexdigest()
    else:
        assert manifest['schema'] == 'ariadna-e45-controlled-native-pack-v1'
        assert (audit['controller_arcs'], audit['primitive_controls'], audit['origin_controls']) == (8796, 17590, 9)
        assert process['first_error'] is None
        plan_pin = expected['plan_sha256']
    assert manifest['plan_sha256'] == audit['plan_sha256'] == plan_pin
    return {'paths': names, 'original': original, 'audit': audit, 'manifest': manifest, 'process': process}


def retain_package(data: dict[str, Any], name: str) -> tuple[dict[str, Any], dict[str, Any]]:
    folder = OUT/name
    folder.mkdir()
    for key, target in (('descriptor', 'original-pack.json'), ('audit', 'original-audit.json'),
                        ('manifest', 'manifest.json'), ('process', 'process.json')):
        copy(data['paths'][key], folder/target)
    parts, joined, copied = [], hashlib.sha256(), 0
    with data['paths']['archive'].open('rb') as source:
        index = 0
        while block := source.read(CHUNK):
            target = folder/f'controls.tar.gz.part-{index:03d}'
            with target.open('xb') as stream:
                stream.write(block)
            pin = hashlib.sha256(block).hexdigest()
            assert sha(target) == pin
            parts.append({'path': target.relative_to(REPO).as_posix(), 'sha256': pin, 'bytes': len(block)})
            copied += len(block)
            joined.update(block)
            index += 1
    original = data['original']
    assert copied == original['parts'][0]['bytes'] and joined.hexdigest() == original['parts'][0]['sha256']
    return {'schema': original['schema'], 'parts': parts, 'manifest_sha256': original['manifest_sha256']}, {
        'archive_bytes': copied, 'archive_sha256': joined.hexdigest(), 'parts': len(parts),
        'chunk_bytes_maximum': CHUNK, 'raw_manifest_indexed_files': len(data['manifest']['files']),
        'raw_indexed_bytes': sum(p['bytes'] for p in data['manifest']['files'].values())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_review', type=Path, nargs='?', default=SOURCE_REVIEW)
    parser.add_argument('--static-inventory', type=Path, default=STATIC_INVENTORY)
    parser.add_argument('--focused-artifact', nargs=3, action='append', default=[],
                        metavar=('GROUP', 'LABEL', 'SOURCE'))
    parser.add_argument('--failed-full', type=Path, action='append', default=[])
    args = parser.parse_args()
    assert not OUT.exists() and not Q.exists()
    assert FULL.is_dir() and not FULL.is_symlink()
    assert {p.name for p in FULL.iterdir()} == FULL_NAMES
    for name in FULL_NAMES:
        regular(FULL/name)
    assert read(FULL/'complete.json') == COMPLETE
    before, after = read(FULL/'snapshot-before.json'), read(FULL/'snapshot-after.json')
    assert before == after
    result, started = read(FULL/'result.json'), read(FULL/'started.json')
    assert result['command'] == started['command'] == COMMAND
    assert result['exit_code'] == 0 and result['interruption'] is None
    assert result['checkout_and_index_identical'] is result['complete_ordered_portable_and_live_summaries'] is True
    assert result['actual_remote_head'] == started['actual_remote_head'] == started['expected_remote_head']
    assert started['qualified_local_head'] == before['head'] and result['checkout_clean'] == before['checkout_clean']
    assert sha(FULL/'observer.py') == started['observer_sha256'] == OBSERVER_SHA256
    assert result['frozen_files'] == len(before['files'])
    assert result['retained_mission_dispatch'] is result['physical_validation'] is result['target_closure'] is False
    assert len(result['native_fixture_directories']) == 1 and len(result['suite_summaries']) == 2
    portable, live = map(suite, result['suite_summaries'])
    assert live['skipped'] == live['xfailed'] == portable['xfailed'] == 0
    assert portable['deselected'] == live['passed']
    assert live['deselected'] == portable['passed'] + portable['skipped']
    stdout = (FULL/'make.stdout').read_text(errors='replace')
    prefix = '/opt/homebrew/Caskroom/miniforge/base/bin/conda run --no-capture-output -n space-nav python -m pytest -q -ra '
    positions = [stdout.index(prefix+'--offline\n'), stdout.index(portable['raw_summary']),
        stdout.index(prefix+'-m live\n'), stdout.index(live['raw_summary'])]
    assert positions == sorted(set(positions))
    assert stdout.count(prefix+'--offline\n') == stdout.count(prefix+'-m live\n') == 1
    fixed = physical_fixture(Path(result['native_fixture_directories'][0]), started)
    assert fixed.name.startswith('test_frozen_ignition_clock_ori')
    candidates, excluded = [], []
    for path in sorted(fixed.parent.glob('test_dynamic_native_prefix_*')):
        if path.is_symlink():
            excluded.append(str(path))
        elif path.is_dir() and (path/'dynamic-native-controls-pack.json').is_file():
            candidates.append(physical_fixture(path, started, fixed.parent))
    assert len(candidates) == 1, candidates
    dynamic = candidates[0]
    boundary = entry.NativeBoundary()
    bundle = boundary.saved(REPO)
    inventory = entry.inventory(REPO, boundary, bundle)
    static_path = args.static_inventory.resolve(strict=True)
    regular(static_path)
    static_inventory = read(static_path)
    assert static_path.read_bytes() == encode(static_inventory)
    assert static_inventory == inventory, 'Saved static inventory differs from final qualified source/inputs'
    regular(PREVIOUS_E46)
    assert sha(PREVIOUS_E46) == PREVIOUS_E46_SHA256
    previous_e46 = read(PREVIOUS_E46)
    prior_sources, current_sources = previous_e46['inputs']['sources'], inventory['inputs']['sources']
    assert set(prior_sources) < set(current_sources) and len(current_sources) == 171
    delta = {name: {'previous': prior_sources.get(name), 'current': pin}
             for name, pin in current_sources.items() if prior_sources.get(name) != pin}
    assert set(delta) == DECLARED_E46_DELTA
    assert len(current_sources)-len(delta) == 167
    assert previous_e46['inputs']['runtime'] == inventory['inputs']['runtime']
    assert previous_e46['collector_source_sha256'] == inventory['collector_source_sha256']
    assert previous_e46['dynamic_collector_source_sha256'] == inventory['dynamic_collector_source_sha256']
    focused = []
    seen_focus = set()
    for group, label, name in args.focused_artifact:
        assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', group)
        assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', label)
        assert (group, label) not in seen_focus
        seen_focus.add((group, label))
        path = Path(name).resolve(strict=True)
        regular(path)
        assert not path.is_relative_to(REPO) and not path.is_relative_to(FULL)
        focused.append({'group': group, 'label': label, 'source': path, 'sha256': sha(path)})
    assert REQUIRED_FOCUSED_GROUPS <= {item['group'] for item in focused}, 'Retain durability, progress and static admission evidence'
    old = read(OLD)
    assert sha(OLD) == entry.PRIOR_SHA256
    assert inventory['inputs']['runtime'] == old['inputs']['runtime']
    assert encode(bundle['prior_E43_qualification']['terminal_bridge']) == encode(old['terminal_bridge'])
    authority = bridge(bundle['prior_E43_qualification']['terminal_bridge'], bundle)
    assert authority['artifact_valid'] is authority['qualified'] is True
    for collection in (inventory['inputs']['sources'], inventory['collector_source_sha256'],
                       inventory['dynamic_collector_source_sha256']):
        assert all(before['files'][name] == pin for name, pin in collection.items())
    review_path = args.source_review.resolve(strict=True)
    regular(review_path)
    review = read(review_path)
    assert review_path.read_bytes() == encode(review)
    assert review['schema'] == 'ariadna-e46-source-api-review-v1'
    assert review['compatibility'] == inventory['source_compatibility']
    assert all(review[name] is True for name in ('reviewed', 'passed',
        'physical_helpers_settings_and_gates_unchanged', 'surrogate_proposal_change_explicit'))
    assert review.get('reviewed_head', before['head']) == before['head']
    native = package(fixed, 'native-controls', inventory, bundle, dynamic=False)
    changed = package(dynamic, 'dynamic-native-controls', inventory, bundle, dynamic=True)
    failed = {p.resolve(strict=True) for p in args.failed_full}
    for path in FULL.parent.glob(FULL.name+'*'):
        if path != FULL and path.is_dir() and not path.is_symlink() and (path/'result.json').is_file():
            if not (path/'complete.json').exists():
                failed.add(path.resolve(strict=True))
    for path in failed:
        assert path != FULL and not path.is_relative_to(REPO) and not path.is_symlink()
        failed_result = read(path/'result.json')
        assert failed_result['command'] == COMMAND and (
            failed_result['exit_code'] != 0 or failed_result['interruption'] is not None
            or failed_result['checkout_and_index_identical'] is not True
            or failed_result['complete_ordered_portable_and_live_summaries'] is not True
            or len(failed_result['native_fixture_directories']) != 1)
        assert {'started.json', 'result.json', 'make.stdout', 'make.stderr'} <= {p.name for p in path.iterdir()}
        for item in path.iterdir():
            regular(item)
    assert not any(n.split('.')[0] in ('numpy', 'scipy', 'tudatpy', 'spiceypy') for n in sys.modules)
    check_snapshot(before)
    # First checkout mutation: every completion, source and freeze check is above.
    OUT.mkdir()
    for name in sorted(FULL_NAMES):
        copy(FULL/name, OUT/'full'/name)
    copy(review_path, OUT/'source-api-review.json')
    copy(static_path, OUT/'static-inventory.json')
    copy(Path(__file__).resolve(), OUT/'retention-script.py')
    focused_descriptors = []
    for item in focused:
        target = OUT/'focused'/item['group']/item['label']
        assert sha(item['source']) == item['sha256'], 'Focused artifact changed during retention'
        copy(item['source'], target)
        focused_descriptors.append({'group': item['group'], 'label': item['label'],
            'original_path': str(item['source']), 'retained': descriptor(target)})
    put(OUT/'focused-artifacts.json', {'artifacts': focused_descriptors,
        'counts_or_pass_status_inferred': False,
        'ruff_cache_warning_is_full_suite_failure': False,
        'scope': 'Preserved raw focused/check attempts; full Make result determines qualification suite counts'})
    failed_descriptors = []
    for i, folder in enumerate(sorted(failed)):
        target = OUT/'failed-full'/f'{i:03d}-{folder.name}'
        for item in sorted(folder.iterdir()):
            copy(item, target/item.name)
        failed_descriptors.append({'original_directory': str(folder), 'result': descriptor(target/'result.json'),
            'files': {p.name: descriptor(p) for p in sorted(target.iterdir())}})
    controlled, fixed_counts = retain_package(native, 'native-controls')
    dynamic_controlled, dynamic_counts = retain_package(changed, 'dynamic-native-controls')
    put(OUT/'controlled-evidence.json', controlled)
    put(OUT/'dynamic-controlled-evidence.json', dynamic_controlled)
    put(OUT/'inventory.json', inventory)
    raw_bridge = bundle['prior_E43_qualification']['terminal_bridge']
    put(OUT/'terminal-bridge.json', raw_bridge)
    accepted_review = descriptor(OUT/'source-api-review.json')
    entry.reviewed_sources(REPO, accepted_review, inventory['source_compatibility'])
    summary = {'schema': 'ariadna-e46-full-qualification-suites-v1',
        'measured_base_revision': before['head'], 'frozen_worktree_file_count': len(before['files']),
        'qualified_checkout_clean': before['checkout_clean'], 'qualified_checkout_status': before['status'],
        'raw_index_sha256': before['raw_index_sha256'], 'semantic_index_sha256': before['semantic_index_sha256'],
        'portable': portable, 'live': live, 'raw_make_result': result,
        'aggregate_make_resources': {k: result[k] for k in ('elapsed_s', 'cpu_s', 'maximum_resident_set_size_bytes', 'rss_definition')},
        'checkout_and_index_frozen_through_both_suites': True, 'completion': descriptor(OUT/'full/complete.json'),
        'native_control_audit': native['audit'], 'dynamic_control_audit': changed['audit'],
        'native_process_resources': native['process'], 'dynamic_process_resources': changed['process'],
        'fixed_archive': fixed_counts, 'dynamic_archive': dynamic_counts,
        'native_fixture': str(fixed), 'dynamic_fixture': str(dynamic), 'dynamic_excluded_symlinks': excluded,
        'same_full_make_and_live_pytest_generation': True,
        'fixed_native_fixture_count': 1, 'dynamic_native_fixture_count': 1,
        'legacy_observer_count_scope': 'the one complete fixed-plan package only',
        'native_collection_repeated_during_retention': False,
        'prior_0455_qualification': descriptor(OLD), 'accepted_source_api_review': accepted_review,
        'saved_static_inventory': descriptor(OUT/'static-inventory.json'),
        'previous_qualified_E46': descriptor(PREVIOUS_E46),
        'delta_from_previous_qualified_E46': {'production_source_count': len(current_sources),
            'unchanged_production_sources': len(current_sources)-len(delta), 'changed': delta,
            'collectors_unchanged': True,
            'scope': 'Durable E46 custody/claims, prefix verification and atomic progress; unchanged scientific method and gates'},
        'E45_relative_source_compatibility': inventory['source_compatibility'],
        'focused_artifacts': descriptor(OUT/'focused-artifacts.json'),
        'failed_full_attempts': failed_descriptors, 'qualification_flags': list(entry.FLAGS),
        'spice_query_count': None, 'controlled_fixture': 'manufactured dynamics in the actual pinned native engine',
        'full_suites_rerun_after_documentation': False, 'retained_mission_dispatch': False,
        'physical_validation': False, 'target_closure': False}
    put(OUT/'suite-summary.json', summary)
    qualification = {'schema': entry.SCHEMA, **inventory, **dict.fromkeys(entry.FLAGS, True),
        'source_review': accepted_review, 'terminal_bridge': raw_bridge,
        'controlled_evidence': controlled, 'controlled_audit': native['audit'],
        'dynamic_controlled_evidence': dynamic_controlled, 'dynamic_controlled_audit': changed['audit'],
        'test_evidence': descriptor(OUT/'suite-summary.json'),
        'qualified_worktree_snapshot': descriptor(OUT/'full/snapshot-before.json'),
        'qualification_only': True, 'retained_executed': False, 'physical_validation': False, 'target_closure': False}
    put(Q, qualification)
    assert not any(n.split('.')[0] in ('numpy', 'scipy', 'tudatpy', 'spiceypy') for n in sys.modules)
    print(json.dumps({'qualification': str(Q), 'sha256': sha(Q), 'retained_at': str(OUT),
        'fixed_archive': fixed_counts, 'dynamic_archive': dynamic_counts,
        'portable': portable['raw_summary'], 'live': live['raw_summary'],
        'scientific_imports': 0, 'retained_mission_dispatch': False,
        'receipt_replayed': False, 'claims_consumed': False, 'native_recollected': False,
        'previous_E46_unchanged_production': len(current_sources)-len(delta),
        'focused_artifacts_retained': len(focused_descriptors)}))


if __name__ == '__main__':
    main()

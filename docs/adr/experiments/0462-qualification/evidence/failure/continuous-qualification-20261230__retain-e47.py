"""Prepare continuous E47 Q from completed, frozen, same-generation evidence.

Scaffold: do not invoke until the final source freeze, full Make result, source
review, cold seed check and lifecycle proof exist. This never recollects native
controls, consumes claims, creates a launch plan or authorizes retained work.

Run with pinned Python -IB and an explicitly completed JSON configuration. All
checkout mutations follow the precondition checks. Existing outputs are refused.
"""
from __future__ import annotations

import argparse
import hashlib
from importlib.abc import MetaPathFinder
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
from typing import Any


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> None:
        if fullname.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'}:
            raise AssertionError('qualification retention imported science: ' + fullname)


sys.meta_path.insert(0, ForbidScience())
assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e36.trial import digest
from space_nav.research_e47 import native_entry as entry
from space_nav.research_native_epoch.continuation_qualification import manufactured_plan, STOP
from space_nav.research_native_epoch.ladder_entry import bridge

Record = dict[str, Any]
CHUNK = 64 * 1024 * 1024
COMMAND = ['make', 'CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'ENV=space-nav', 'check']
CLAIMS = Path('/Users/agrudin/ariadna/e46-state/claims')
EXPECTED_SOURCES = '9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c'
PINNED_INPUTS = {
    'proposal': ('docs/adr/experiments/0462/starting-validation-plan.json',
        '7a5f34d1796c7b906ed389aa405e761e111b657c95ba3f374beda32f6aa87fe7'),
    'seed': ('docs/adr/experiments/0462/accepted-e47-seed.json',
        '624ca7531d41fe4faa7dabac767dd82ae3f73249b55b198e3fd3eb1e222bf312'),
    'prefix': ('docs/adr/experiments/0462/checked-prefix.json',
        '1e935584a580f529b309ee31427c7b41983a2e1bfbd4874f445d59fea0ced65c'),
    'seed_review': ('docs/adr/experiments/0462/seed-review.json',
        '5d4c5c7c0a96cf95a3a93fdc3057a810c069a260285216df0d7b8ed1c95986e6'),
    'standing_grant': ('docs/adr/experiments/0460/authorization-update/user-request.txt',
        '0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa'),
}
PARENT_RUN = '/Users/agrudin/ariadna/e47-science-20261230/first-01/run'


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def unlinked(path: Path) -> None:
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), str(path)


def regular(path: Path) -> None:
    unlinked(path)
    assert path.is_file(), str(path)


def read(path: Path) -> Record:
    regular(path)
    return json.loads(path.read_bytes())


def put(path: Path, value: Any) -> None:
    unlinked(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(encode(value))


def relative(value: str) -> str:
    path = PurePosixPath(value)
    assert value and not path.is_absolute() and '..' not in path.parts and path.as_posix() == value
    return value


def copy(source: Path, target: Path) -> None:
    regular(source)
    unlinked(target)
    assert not target.exists()
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as src, target.open('xb') as dst:
        shutil.copyfileobj(src, dst)
    assert sha(source) == sha(target), str(source)


def descriptor(repo: Path, path: Path) -> Record:
    regular(path)
    return {'path': path.relative_to(repo).as_posix(), 'sha256': sha(path)}


def pinned(raw: Record) -> Path:
    assert set(raw) == {'path', 'sha256'}
    path = Path(raw['path'])
    regular(path)
    assert sha(path) == raw['sha256']
    return path


def git(repo: Path, *args: str) -> bytes:
    return subprocess.check_output(['git', '-C', str(repo), *args],
                                  env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))


def frozen(repo: Path, before: Record) -> None:
    assert git(repo, 'rev-parse', '--show-toplevel').decode().strip() == str(repo)
    assert git(repo, 'rev-parse', 'HEAD').decode().strip() == before['head']
    assert git(repo, 'branch', '--show-current') == b'dev\n'
    assert git(repo, 'status', '--porcelain=v1', '--untracked-files=all').hex() == before['status_hex']
    assert git(repo, 'ls-files', '-s', '-z').hex() == before['semantic_index_hex']
    index_name = git(repo, 'rev-parse', '--git-path', 'index').decode().strip()
    index = Path(index_name) if Path(index_name).is_absolute() else repo / index_name
    assert sha(index) == before['index_sha256']
    names = {os.fsdecode(p) for p in git(repo, 'ls-files', '-z', '--cached', '--others',
                                       '--exclude-standard').split(b'\0') if p}
    assert names == set(before['files'])
    for name, item in before['files'].items():
        path = repo / relative(name)
        regular(path)
        assert {'bytes': path.stat().st_size, 'sha256': sha(path)} == item, name
    unlinked(CLAIMS)
    current_claims = {}
    for path in sorted(CLAIMS.rglob('*')):
        if path.is_file():
            regular(path)
            current_claims[str(path)] = {'bytes': path.stat().st_size, 'sha256': sha(path)}
    assert current_claims == before['permanent_claims'], 'Permanent claim custody changed after full snapshot'


def completed_owner(full: Path, config: Record, result: Record) -> Record:
    """Bind the actual root OS verdict to durable helper exit0 and aux cleanup."""
    verdict = read(pinned(config['owner_verdict']))
    assert verdict['schema'] == 'ariadna-e47-root-final-read-only-validation-v2'
    assert all(verdict[k] is True for k in ('passed', 'frozen_checkout',
        'permanent_claims_unchanged', 'original_observer_exited', 'same_pytest_generation'))
    assert verdict['source_sha256'] == EXPECTED_SOURCES
    assert verdict['make_result'] == result and verdict['observer_child_returncode'] == 0
    assert verdict['scientific_imports'] == [] and verdict['claims_consumed'] == verdict['checkout_writes'] == 0
    assert verdict['native_collection_repeated'] is False
    supervisor = full / 'supervisor'
    start, spawn, end, plan = (read(supervisor / n) for n in (
        'observer-start.json', 'worker-spawn.json', 'observer-exit.json', 'plan.json'))
    assert end['returncode'] == end['raw_wait_status'] == 0
    assert start['identity'] == spawn['observer_identity'] == end['observer_identity']
    assert spawn['worker_pid'] == end['worker_pid']
    assert start['plan_sha256'] == spawn['plan_sha256'] == sha(supervisor / 'plan.json')
    assert end['worker_stdout_sha256'] == sha(supervisor / 'worker.stdout')
    assert end['worker_stderr_sha256'] == sha(supervisor / 'worker.stderr')
    assert not (supervisor / 'cancel-request.json').exists()
    try:
        current = entry.owner.identity(start['identity']['pid'])
    except ValueError:
        current = None
    assert current != start['identity'], 'Original full observer remains alive'
    code = verdict['observer_launchctl_returncode']
    if code == 113:
        missing = ('Bad request.\nCould not find service "' + plan['label']
                   + '" in domain for user gui: ' + str(plan['uid']) + '\n')
        assert verdict['observer_launchctl_stdout'] == ''
        assert verdict['observer_launchctl_stderr'] == missing
    else:
        assert code == 0 and verdict['observer_launchctl_stderr'] == ''
        text = verdict['observer_launchctl_stdout']
        assert not re.search(r'(?m)^\s*pid = \d+\s*$', text)
        assert re.search(r'(?m)^\s*last exit code = 0\s*$', text)
    cleanup = []
    for path in sorted(full.glob('sleep-inhibitor*/started.json')):
        power = read(path)
        assert power['schema'] == 'ariadna-e47-temporary-idle-sleep-started-v1'
        assert power['observer'] == start['identity']
        assert power['power_process']['argv'] == ['/usr/bin/caffeinate', '-i', '-w',
                                                  str(start['identity']['pid'])]
        assert power['settings_changed'] is False
        assert power['checkout_writes'] == power['claims_consumed'] == power['native_integrations'] == 0
        finish = path.parent / 'finished/result.json'
        value = read(finish)
        assert value['schema'] == 'ariadna-e47-temporary-idle-sleep-cleanup-v1'
        assert all(value[k] is True for k in ('job_absent', 'original_observer_exited',
                                             'pid_bound_assertion_released'))
        assert value['settings_changed'] is False
        assert value['checkout_writes'] == value['claims_consumed'] == 0
        assert pinned(value['started']) == path
        cleanup.append({'path': str(finish), 'sha256': sha(finish)})
    assert cleanup == config['power_cleanup']
    return verdict


def suite(line: str) -> Record:
    match = re.fullmatch(r'(.+) in (\d+(?:\.\d+)?)s(?: \([^\n]+\))?', line)
    assert match is not None, line
    value = dict.fromkeys(('passed', 'skipped', 'deselected', 'xfailed', 'xpassed', 'failed', 'errors', 'warnings'), 0)
    for term in match[1].split(', '):
        count = re.fullmatch(r'(\d+) (passed|skipped|deselected|xfailed|xpassed|failed|errors?|warnings?)', term)
        assert count is not None, term
        key = {'error': 'errors', 'warning': 'warnings'}.get(count[2], count[2])
        assert value[key] == 0
        value[key] = int(count[1])
    assert value['passed'] > 0 and value['failed'] == value['errors'] == value['xpassed'] == 0
    return value | {'raw_summary': line, 'pytest_reported_elapsed_s': float(match[2]),
                    'cpu_s': None, 'maximum_rss_bytes': None,
                    'resource_scope': 'pytest summary elapsed; per-lane CPU/RSS unmeasured'}


def fixture(full: Path, pattern: str, name: str, generation: Path | None = None) -> Path:
    temporary = full / 'pytest'
    candidates = [p.parent for p in temporary.glob('pytest-of-*/pytest-*/' + pattern + '/' + name)
                  if p.is_file() and not any(q.is_symlink() for q in (p, *p.parents))]
    assert len(candidates) == 1, candidates
    path = candidates[0]
    assert path.parent.parent.parent == temporary
    assert generation is None or path.parent == generation
    return path


def package(path: Path, prefix: str, expected: Record, bundle: Record, *, dynamic: bool) -> Record:
    folder = path / prefix
    paths = {key: p for key, p in (
        ('descriptor', path / (prefix + '-pack.json')), ('audit', path / (prefix + '-audit.json')),
        ('archive', path / (prefix + '.tar.gz')), ('manifest', folder / 'manifest.json'),
        ('process', folder / 'process.json'))}
    for p in paths.values():
        regular(p)
    original, audit, manifest, process = (read(paths[k]) for k in ('descriptor', 'audit', 'manifest', 'process'))
    assert original['schema'] == 'ariadna-e45-qualified-controls-archive-v1'
    assert paths['descriptor'].read_bytes() == encode(original)
    assert len(original['parts']) == 1 and original['parts'][0] == {
        'path': paths['archive'].name, 'bytes': paths['archive'].stat().st_size, 'sha256': sha(paths['archive'])}
    assert original['manifest_sha256'] == audit['manifest_sha256'] == sha(paths['manifest'])
    assert paths['manifest'].read_bytes() == encode(manifest)
    assert manifest['files']['process.json'] == {'bytes': paths['process'].stat().st_size,
                                                'sha256': sha(paths['process'])}
    assert audit['artifact_valid'] is audit['qualified'] is audit['capture_complete'] is True
    assert audit['errors'] == [] and audit['first_error'] is None
    assert manifest['source_sha256'] == expected['inputs']['sources']
    assert manifest['collector_source_sha256'] == (expected['collector_source_sha256'] |
        (expected['dynamic_collector_source_sha256'] if dynamic else {}))
    assert manifest['installed_sha256'] == bundle['native_control_installed_sha256']
    assert manifest['frozen_inputs_sha256'] == expected['native_control_inputs_sha256']
    if dynamic:
        plan = manufactured_plan(bundle)
        count = next(s['index'] for s in plan['segments'] if s['origin_slot'] == 3) + 1
        stop = {'type': 'ValueError', 'message': STOP, 'stage': plan['segments'][count - 1]['name']}
        assert manifest['schema'] == 'ariadna-e46-dynamic-native-pack-v1'
        assert manifest['qualification_only'] is True and manifest['full_mission_claim'] is False
        assert audit['full_mission_claim'] is False
        assert audit['controller_arcs'] == process['attempted_native_arcs'] == process['returned_native_arcs'] == 2 * count
        assert audit['primitive_controls'] == process['primitive_controls'] == 4 and audit['zero_ode_native_calls'] == 2
        assert process['first_error'] == stop and process['unexpected_error'] is None
        plan_pin = digest(plan)
    else:
        assert manifest['schema'] == 'ariadna-e45-controlled-native-pack-v1'
        assert (audit['controller_arcs'], audit['primitive_controls'], audit['origin_controls']) == (8796, 17590, 9)
        assert process['first_error'] is None
        plan_pin = expected['plan_sha256']
    assert manifest['plan_sha256'] == audit['plan_sha256'] == plan_pin
    return {'paths': paths, 'original': original, 'audit': audit, 'manifest': manifest, 'process': process}


def retain_package(repo: Path, output: Path, data: Record) -> Record:
    for key, name in (('descriptor', 'original-pack.json'), ('audit', 'original-audit.json'),
                      ('manifest', 'manifest.json'), ('process', 'process.json')):
        copy(data['paths'][key], output / name)
    joined, size, parts = hashlib.sha256(), 0, []
    with data['paths']['archive'].open('rb') as source:
        while block := source.read(CHUNK):
            part = output / ('controls.tar.gz.part-%03d' % len(parts))
            with part.open('xb') as stream:
                stream.write(block)
            pin = hashlib.sha256(block).hexdigest()
            assert sha(part) == pin
            parts.append({'path': part.relative_to(repo).as_posix(), 'bytes': len(block), 'sha256': pin})
            joined.update(block)
            size += len(block)
    assert size == data['original']['parts'][0]['bytes']
    assert joined.hexdigest() == data['original']['parts'][0]['sha256']
    return {'schema': data['original']['schema'], 'parts': parts,
            'manifest_sha256': data['original']['manifest_sha256']}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('configuration', type=Path)
    args = parser.parse_args()
    config = read(args.configuration.absolute())
    assert config['schema'] == 'ariadna-e47-continuous-retention-config-v1'
    assert config['ready_for_retention'] is True, 'Scaffold is not an authorization to run'
    assert config['root_make_exit_and_frozen_verdict_confirmed'] is True
    assert config['pending_external_inputs'] == []
    assert config['initial_action'] == 'model-validation'
    assert config['parent_run'] == PARENT_RUN
    assert pinned(config['retainer']) == Path(__file__).resolve()
    repo, full = Path(config['repo']), Path(config['full'])
    unlinked(repo)
    unlinked(full)
    output, q_path = repo / relative(config['output_relative']), repo / relative(config['qualification_relative'])
    assert not output.exists() and not q_path.exists()
    before, after = read(full / 'before.json'), read(full / 'after.json')
    result, started = read(full / 'result.json'), read(full / 'started.json')
    assert before == after and result['frozen_checkout'] is True and result['exit_code'] == 0
    assert started['command'] == COMMAND
    assert result['raw_wait_status'] == 0 and result['source_count'] == 183
    assert result['source_sha256'] == EXPECTED_SOURCES
    assert result['owner_runtime_unchanged'] is result['scientific_runtime_unchanged'] is True
    owner_verdict = completed_owner(full, config, result)
    for name, pin in before['external_input_sha256'].items():
        regular(Path(name))
        assert sha(Path(name)) == pin, name
    for key, (name, pin) in PINNED_INPUTS.items():
        assert pinned(config[key]) == repo / name and config[key]['sha256'] == pin
    for name, pin in result['log_sha256'].items():
        assert name in {'make.stdout', 'make.stderr'} and sha(full / name) == pin
    stdout = (full / 'make.stdout').read_text(errors='replace')
    summaries = re.findall(r'^\d+ passed[^\n]* in \d+(?:\.\d+)?s(?: \([^\n]+\))?$', stdout, re.MULTILINE)
    assert len(summaries) == 2, summaries
    portable, live = map(suite, summaries)
    assert live['skipped'] == live['xfailed'] == portable['xfailed'] == 0
    assert portable['deselected'] == live['passed']
    assert live['deselected'] == portable['passed'] + portable['skipped']
    prefix = '/opt/homebrew/Caskroom/miniforge/base/bin/conda run --no-capture-output -n space-nav python -m pytest -q -ra '
    positions = [stdout.index(prefix + '--offline\n'), stdout.index(summaries[0]),
                 stdout.index(prefix + '-m live\n'), stdout.index(summaries[1])]
    assert positions == sorted(set(positions))
    assert stdout.count(prefix + '--offline\n') == stdout.count(prefix + '-m live\n') == 1
    boundary = entry.NativeBoundary()
    bundle = boundary.saved(repo)
    inventory = entry.inventory(repo, boundary, bundle)
    assert len(inventory['inputs']['sources']) == 183
    assert digest(inventory['inputs']['sources']) == EXPECTED_SOURCES
    assert before['sources'] == inventory['inputs']['sources']
    assert before['scientific_runtime'] == inventory['inputs']['runtime']
    assert before['owner_runtime'] == inventory['lifecycle_runtime']
    inventory_path = pinned(config['inventory'])
    assert read(inventory_path) == inventory and inventory_path.read_bytes() == encode(inventory)
    for collection in (inventory['inputs']['sources'], inventory['collector_source_sha256'],
                       inventory['dynamic_collector_source_sha256']):
        assert all(before['files'][name]['sha256'] == pin for name, pin in collection.items())
    review_path = pinned(config['source_review'])
    review = read(review_path)
    assert review_path.read_bytes() == encode(review)
    assert review['schema'] == 'ariadna-e47-source-api-review-v1'
    assert review['compatibility'] == inventory['source_compatibility']
    assert all(review[k] is True for k in ('reviewed', 'passed',
        'physical_helpers_settings_and_gates_unchanged', 'numerical_policy_change_explicit'))
    cold_root, seed_root = Path(config['cold_saved_root']), Path(config['cold_seed_root'])
    cold, actual_seed = read(cold_root / 'result.json'), read(seed_root / 'result.json')
    assert cold['passed'] is True and cold['sources_before'] == cold['sources_after'] == inventory['inputs']['sources']
    assert [r['mode'] for r in cold['records']] == ['static', 'propose', 'check']
    assert all(r['exit_code'] == 0 for r in cold['records'])
    assert cold['physical_integrations'] == cold['claims_consumed'] == 0
    assert read(cold_root / 'static.json')['static_admitted'] is True
    assert actual_seed['schema'] == 'ariadna-e47-genuine-parent-current-source-static-v1'
    assert all(actual_seed[k] is True for k in ('passed', 'actual_native_boundary_store',
        'actual_open_seed_review_reconstruction', 'original_seed_and_prefix_bytes_reused',
        'initial_state_unchanged', 'plan_bytes_unchanged', 'source_runtime_unchanged',
        'parent_custody_unchanged', 'static_admitted'))
    assert actual_seed['candidate_sources_count'] == 183
    assert actual_seed['candidate_sources_sha256'] == EXPECTED_SOURCES
    assert actual_seed['runtime_sha256'] == digest(inventory['inputs']['runtime'])
    assert actual_seed['scientific_imports'] == actual_seed['forbidden_import_attempts'] == []
    assert actual_seed['native_dispatches'] == actual_seed['optimizer_calls'] == 0
    assert actual_seed['claims'] == actual_seed['canonical_writes'] == 0
    assert all(actual_seed[k] is False for k in ('qualified', 'qualification_authority',
        'retained_execution_authorized', 'physical_validation',
        'preliminary_review_source_projection_is_admission', 'initial_model_admitted'))
    assert actual_seed['initial_model_kind'] == 'surrogate'
    assert actual_seed['represented_points'] == 13 and actual_seed['selected_axes'] == [3, 4, 6]
    assert actual_seed['global_radius_hex'] == (1.5).hex()
    assert actual_seed['local_cap'] == .125 and actual_seed['widths'] == [.25, .125]
    proposal_path = pinned(config['proposal'])
    assert actual_seed['plan']['sha256'] == sha(proposal_path)
    assert pinned(actual_seed['plan']).read_bytes() == proposal_path.read_bytes()
    selected_plan = read(proposal_path)
    assert selected_plan['admitted'] is True and selected_plan['axes'] == [3, 4, 6]
    assert len(selected_plan['probes']) == 13 and selected_plan['new_observations'] == 12
    assert selected_plan['global_radius_unchanged'] is True
    assert selected_plan['empirical_local_response_only'] is True
    assert selected_plan['local_cap_is_curvature_bound'] is False
    # The standing grant is plain text, authenticated above as exact bytes.
    lifecycle = pinned(config['lifecycle_proof'])
    assert read(lifecycle)['schema'] == 'ariadna-manual-one-shot-lifecycle-proof-v1'
    # Reject changed raw OS operands before any checkout write. The final receipt
    # repeats this independently against its retained top-level descriptor.
    entry.owner.qualification(repo, config['lifecycle_proof'], inventory['inputs']['sources'])
    fixed = fixture(full, 'test_frozen_ignition_clock_ori*', 'native-controls-pack.json')
    dynamic = fixture(full, 'test_dynamic_native_prefix_*', 'dynamic-native-controls-pack.json', fixed.parent)
    native = package(fixed, 'native-controls', inventory, bundle, dynamic=False)
    changed = package(dynamic, 'dynamic-native-controls', inventory, bundle, dynamic=True)
    seed_review_path = pinned(config['seed_review'])
    assert actual_seed['lineage']['seed_review']['sha256'] == sha(seed_review_path)
    prefix_path, seed_path = pinned(config['prefix']), pinned(config['seed'])
    assert actual_seed['lineage']['prefix']['sha256'] == sha(prefix_path)
    assert actual_seed['lineage']['seed']['sha256'] == sha(seed_path)
    assert actual_seed['lineage']['parent_run'] == config['parent_run']
    assert seed_review_path.read_bytes() == pinned(actual_seed['lineage']['seed_review']).read_bytes()
    assert prefix_path.read_bytes() == pinned(actual_seed['lineage']['prefix']).read_bytes()
    assert seed_path.read_bytes() == pinned(actual_seed['lineage']['seed']).read_bytes()
    input_custody = read(repo / 'docs/adr/experiments/0462/input-custody.json')
    assert input_custody['actual_static_result'] == {'path': str(seed_root / 'result.json'),
                                                  'sha256': sha(seed_root / 'result.json')}
    assert input_custody['source_digest'] == EXPECTED_SOURCES
    for path in (proposal_path, seed_path, prefix_path, seed_review_path):
        item = input_custody['files'][path.name]
        assert item['sha256'] == sha(path) and item['bytes'] == path.stat().st_size
        assert pinned(item['original']).read_bytes() == path.read_bytes()
    artifacts = config['artifacts']
    assert {'failure', 'focused', 'owner', 'cold', 'runtime'} <= {a['group'] for a in artifacts}
    for a in artifacts:
        relative(a['group'])
        relative(a['label'])
        assert '/' not in a['group'] and '/' not in a['label']
        pinned(a['source'])
    assert len({(a['group'], a['label']) for a in artifacts}) == len(artifacts)
    prior = read(repo / entry.PRIOR_Q)
    assert sha(repo / entry.PRIOR_Q) == entry.PRIOR_SHA256
    raw_bridge = prior['terminal_bridge']
    authority = bridge(raw_bridge, bundle)
    assert authority['artifact_valid'] is authority['qualified'] is True
    assert Path(owner_verdict['fixed_package']) == fixed / 'native-controls-pack.json'
    assert Path(owner_verdict['dynamic_package']) == dynamic / 'dynamic-native-controls-pack.json'
    frozen(repo, before)
    assert not any(n.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'} for n in sys.modules)
    # First checkout mutation: every full/freeze/source/provenance check is above.
    output.mkdir()
    for path in sorted(full.iterdir()):
        if path.is_file():
            copy(path, output / 'full' / path.name)
    for src, name in ((review_path, 'source-api-review.json'), (inventory_path, 'inventory.json'),
                      (seed_review_path, 'seed-review.json'), (lifecycle, 'lifecycle-proof.json'),
                      (Path(__file__).resolve(), 'retention-script.py'),
                      (args.configuration.absolute(), 'retention-configuration.json')):
        copy(src, output / name)
    for src_root, label in ((cold_root, 'cold-saved'), (seed_root, 'cold-seed')):
        for path in sorted(src_root.rglob('*')):
            if path.is_file():
                copy(path, output / label / path.relative_to(src_root))
    retained_artifacts = []
    for a in artifacts:
        source = pinned(a['source'])
        target = output / 'evidence' / a['group'] / a['label']
        copy(source, target)
        retained_artifacts.append({'group': a['group'], 'original': a['source'], 'retained': descriptor(repo, target)})
    controlled = retain_package(repo, output / 'native-controls', native)
    dynamic_controlled = retain_package(repo, output / 'dynamic-native-controls', changed)
    put(output / 'controlled-evidence.json', controlled)
    put(output / 'dynamic-controlled-evidence.json', dynamic_controlled)
    put(output / 'terminal-bridge.json', raw_bridge)
    put(output / 'focused-artifacts.json', {'artifacts': retained_artifacts, 'failed_attempts_preserved': True,
        'scope': 'Raw attempts, including failures, are retained without changing their outcome.'})
    lineage = {'parent_run': actual_seed['lineage']['parent_run'],
        'prefix': descriptor(repo, prefix_path),
        'seed': descriptor(repo, seed_path), 'seed_review': descriptor(repo, output / 'seed-review.json')}
    summary = {'schema': 'ariadna-e47-full-qualification-suites-v1', 'portable': portable, 'live': live,
        'full_result': result, 'frozen_base_head': before['head'], 'frozen_file_count': len(before['files']),
        'fixed_fixture': str(fixed), 'dynamic_fixture': str(dynamic), 'same_pytest_generation': True,
        'controlled_audit': native['audit'], 'dynamic_controlled_audit': changed['audit'],
        'controlled_process': native['process'], 'dynamic_controlled_process': changed['process'],
        'cold_saved': descriptor(repo, output / 'cold-saved/result.json'),
        'cold_actual_seed': descriptor(repo, output / 'cold-seed/result.json'),
        'cold_saved_scope': 'Historical observed-E46 regression/parity, not the next scientific proposal',
        'starting_action': 'model-validation', 'represented_starting_points': 13,
        'root_owner_verdict': config['owner_verdict'], 'power_cleanup': config['power_cleanup'],
        'lifecycle_proof': descriptor(repo, output / 'lifecycle-proof.json'),
        'retained_mission_dispatch': False, 'native_collection_repeated': False,
        'physical_validation': False, 'target_closure': False, 'spice_query_count': None}
    put(output / 'suite-summary.json', summary)
    q = {'schema': entry.CONTINUOUS_SCHEMA, **inventory, **dict.fromkeys(entry.FLAGS, True),
        'initial_action': 'model-validation',
        'standing_user_authorization': descriptor(repo, pinned(config['standing_grant'])),
        'source_review': descriptor(repo, output / 'source-api-review.json'), 'terminal_bridge': raw_bridge,
        'controlled_evidence': controlled, 'controlled_audit': native['audit'],
        'dynamic_controlled_evidence': dynamic_controlled, 'dynamic_controlled_audit': changed['audit'],
        'test_evidence': descriptor(repo, output / 'suite-summary.json'),
        'qualified_worktree_snapshot': descriptor(repo, output / 'full/before.json'),
        'lifecycle_proof': descriptor(repo, output / 'lifecycle-proof.json'),
        'proposal': descriptor(repo, proposal_path),
        'proposal_input': descriptor(repo, seed_path), 'lineage': lineage,
        'qualification_only': True, 'retained_executed': False, 'physical_validation': False, 'target_closure': False}
    raw = encode(q)
    pin = hashlib.sha256(raw).hexdigest()
    # Independent saved-only replay checks the final repo-relative part paths,
    # native operands and owner proof; it does not prepare/claim/dispatch.
    entry.receipt(repo, raw, pin, boundary, bundle)
    put(q_path, q)
    members = {str(p.relative_to(output)): {'bytes': p.stat().st_size, 'sha256': sha(p)}
               for p in sorted(output.rglob('*')) if p.is_file()}
    put(output / 'members.json', {'schema': 'ariadna-e47-qualification-retention-members-v1', 'files': members})
    assert not any(n.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'} for n in sys.modules)
    print(json.dumps({'qualification': str(q_path), 'sha256': pin, 'retained_at': str(output),
        'portable': portable['raw_summary'], 'live': live['raw_summary'], 'source_count': len(inventory['inputs']['sources']),
        'same_generation_native_packages': True, 'saved_receipt_replayed': True,
        'scientific_imports': 0, 'native_recollected': False, 'claims_consumed': 0,
        'retained_mission_dispatch': False}, indent=2))


if __name__ == '__main__':
    main()

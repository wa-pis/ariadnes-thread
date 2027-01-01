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
EXPECTED_SOURCES = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
PINNED_INPUTS = {
    'proposal': 'docs/adr/experiments/0465/proposal.json',
    'seed': 'docs/adr/experiments/0465/accepted-e47-seed.json',
    'prefix': 'docs/adr/experiments/0465/checked-prefix.json',
    'seed_review': 'docs/adr/experiments/0465/seed-review.json',
    'standing_grant': 'docs/adr/experiments/0460/authorization-update/user-request.txt',
    'latest_grant': 'docs/adr/experiments/0465/baseline-evidence/qualification-interruption-01/user-plan-correction.txt',
}
GRANT_SHA256 = '0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa'
LATEST_GRANT_SHA256 = 'c63323cd9233d3a633ab938e533712400979a03b8c12dc375693df9aebe0ee5f'
INPUT_CUSTODY = 'docs/adr/experiments/0465/input-custody.json'
PARENT_RUN = '/Users/agrudin/ariadna/e47-science-20261230/scoped-01/run'
PARENT_CHECK_SHA256 = '047cb876637c5d084c2b9962361213467de39dced81d4a91363cb634f58189ad'
PARENT_COUNTERSIGN = {
    'path': '/Users/agrudin/ariadna/e47-implementation-20261229/scoped01-cold-independent-review-01/report.json',
    'sha256': '5d0196d8c540925c0b32fa8fd76b11ac1c22e5a70e76995b71673dc80bdb82d5',
}
COLD_RUNNER_SHA256 = '877a8faa158cfcf7cc3f99ff119d206da0754a7afae4c43be8bdbcf606feb68a'
EXPECTED_WORKFLOW_SHA256 = '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae'
COLD_GUARD_SHA256 = 'f19c4db9eb803f13c15e94e2bd129f89aa81838cbe16b6cb8699209206f4c205'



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


def finite_owner_receipts(full: Path) -> Record:
    """Reconstruct the separately self-responsible full-Make ownership boundary."""
    intent_path = full / 'intent.json'
    intent, live, release, admission, completion, result = (read(full / name) for name in (
        'intent.json', 'live-admission.json', 'release.json', 'worker-admission.json',
        'owner-completion.json', 'result.json'))
    intent_pin = {'path': str(intent_path), 'sha256': sha(intent_path)}
    assert intent['schema'] == 'ariadna-finite-full-owner-intent-v1'
    assert intent['mode'] == 'full' and intent['purpose'] == 'full Make qualification only'
    assert intent['output'] == str(full) and intent['repo'] == '/Users/agrudin/dev/my/ariadna'
    assert intent['full_timeout_seconds'] is None
    assert intent['restart'] is intent['schedule'] is intent['scientific_authority'] is False
    assert intent['source_count'] == 184 and intent['source_sha256'] == EXPECTED_SOURCES
    assert len(intent['sources']) == 184 and digest(intent['sources']) == EXPECTED_SOURCES
    for item in intent['pins'].values():
        pinned(item)
    diagnostic_path = pinned(intent['diagnostic_evidence'])
    component_path = pinned(intent['component_proof'])
    controller_path = Path(intent['pins']['controller']['path'])
    assert controller_path == Path('/Users/agrudin/dev/my/ariadna/scripts/e47_qualification_owner.py')
    assert intent['installation'] == str(Path(intent['pins']['native_binary']['path']).parents[3])
    diagnostic = read(diagnostic_path)
    assert diagnostic['implementation'] == intent['pins']
    assert set(diagnostic['cases']) == {'boundary', 'explicit_cancel', 'descendant_cancel'}
    import runpy
    owner_module = runpy.run_path(str(controller_path), run_name='retention_owner_cold_replay')
    owner_module['configure_installation'](intent['installation'])
    assert owner_module['evidence'](diagnostic_path) == diagnostic
    assert owner_module['component_proof'](component_path, intent['sources']) == intent['component_proof']
    assert live['schema'] == 'ariadna-finite-owner-live-admission-v1'
    assert live['intent'] == intent_pin and live['implementation'] == intent['pins']
    assert live['runtime'] == intent['runtime'] and live['requester'] == intent['requester']
    app, controller = live['native_owner'], live['controller']
    assert app['executable'] == intent['pins']['native_binary']['path'] and app['ppid'] == 1
    assert live['native_owner_responsible_pid'] == app['pid']
    assert live['controller_responsible_pid'] == app['pid'] and controller['ppid'] == app['pid']
    assert controller['coalitions'] == app['coalitions']
    assert all(a != b for a, b in zip(app['coalitions'], intent['requester']['coalitions'], strict=True))
    assert release['schema'] == 'ariadna-finite-owner-work-release-v1'
    assert release['intent_sha256'] == admission['intent_sha256'] == intent_pin['sha256']
    assert pinned(release['admission']) == full / 'live-admission.json'
    assert pinned(admission['release']) == full / 'release.json'
    plan_path = pinned(release['plan'])
    assert plan_path == full / 'supervisor/plan.json'
    context = admission['context']
    expected_argv = [intent['runtime']['executable'], '-IB', intent['pins']['controller']['path'],
                     'worker', str(intent_path), intent_pin['sha256']]
    assert context['argv'] == expected_argv and context['plan']['argv'] == expected_argv
    assert context['plan']['interactive_app_identity'] == app
    assert context['plan']['qualification_sha256'] == digest({
        'purpose': intent['purpose'], 'sources': intent['sources']})
    assert context['plan']['proposal_sha256'] == intent['pins']['controller']['sha256']
    rebuilt = entry.owner.validate_context(context['plan'], plan_path, sha(plan_path),
        intent['pins']['helper'], intent['runtime'], context['facts'], expected_argv, app)
    assert rebuilt == context
    known = release['identities']
    assert context['facts']['self'] == known['worker'] and context['facts']['parent'] == known['observer']
    assert known['power']['argv'] == ['/usr/bin/caffeinate', '-i', '-w', str(known['observer']['pid'])]
    start, spawn, end = (read(full / 'supervisor' / name) for name in (
        'observer-start.json', 'worker-spawn.json', 'observer-exit.json'))
    assert start['identity'] == spawn['observer_identity'] == end['observer_identity'] == known['observer']
    assert spawn['worker_pid'] == end['worker_pid'] == known['worker']['pid']
    assert start['plan_sha256'] == spawn['plan_sha256'] == sha(plan_path)
    assert end['returncode'] == end['raw_wait_status'] == 0
    assert all(end['worker_' + name + '_sha256'] == sha(full / 'supervisor' / ('worker.' + name))
               for name in ('stdout', 'stderr'))
    assert completion['schema'] == 'ariadna-finite-owner-completion-v1'
    assert completion['intent_sha256'] == intent_pin['sha256'] and completion['success'] is True
    assert completion['cancelled'] is False and completion['known'] == known
    assert completion['receipt'] == end and completion['worker_result'] == result
    assert completion['native_owner'] == app and completion['controller'] == controller
    assert not any(completion['final_same_identities'].values())
    assert completion['power_assertion_released'] is True
    assert result['schema'] == 'ariadna-full-qualification-work-result-v1' and result['mode'] == 'full'
    assert result['success'] is result['frozen_checkout'] is True
    assert result['raw_wait_status'] == result['exit_code'] == 0 and result['cancelled_signals'] == []
    assert result['command'] == COMMAND and read(full / 'workload-start.json')['argv'] == COMMAND
    assert len(completion['cleanup']) == 2
    labels = (intent['label'] + '.work', intent['label'] + '.power')
    for index, label in enumerate(labels):
        target = 'gui/' + str(context['plan']['uid']) + '/' + label
        assert completion['cleanup'][index]['target'] == target
        assert completion['cleanup'][index]['print_after'] == 113
        raw = read(full / ('cleanup-after-' + str(index) + '.process.json'))
        assert raw['argv'] == ['/bin/launchctl', 'print', target] and raw['returncode'] == 113
        assert (full / ('cleanup-after-' + str(index) + '.stdout')).read_bytes() == b''
        expected = 'Bad request.\nCould not find service "' + label + '" in domain for user gui: ' + str(context['plan']['uid']) + '\n'
        assert (full / ('cleanup-after-' + str(index) + '.stderr')).read_text() == expected
    for name in ('work-bootstrap', 'work-kickstart', 'power-bootstrap', 'power-kickstart'):
        process = read(full / (name + '.process.json'))
        assert process['raw_wait_status'] == process['returncode'] == 0
        assert process['registration_error'] is None
        assert process['registration']['responsible_pid'] == app['pid']
        assert process['registration']['identity']['coalitions'] == app['coalitions']
    assert pinned(release['power_assertions']) == full / 'power-assertions-start.stdout'
    marker = ('pid ' + str(known['power']['pid']) + '(').encode()
    assert marker in (full / 'power-assertions-start.stdout').read_bytes()
    assert marker not in (full / 'power-assertions-final.stdout').read_bytes()
    assert read(full / 'power-assertions-final.process.json')['returncode'] == 0
    assert read(full / 'native-owner-terminal.json')['termination_reason'] == 1
    assert not any((full / name).exists() for name in (
        'cancel.json', 'cancel-forwarded.json', 'worker-cancel-forwarded.json', 'supervisor/cancel-request.json'))
    return {'intent': intent_pin, 'diagnostic_evidence': intent['diagnostic_evidence'],
            'component_proof': intent['component_proof'],
            'completion': {'path': str(full / 'owner-completion.json'), 'sha256': sha(full / 'owner-completion.json')},
            'native_owner': app, 'controller': controller, 'observer': known['observer'],
            'power_cleanup': [{'path': str(full / 'owner-completion.json'), 'sha256': sha(full / 'owner-completion.json')}]}


def completed_owner(full: Path, config: Record, result: Record) -> Record:
    """Require both a fresh five-case component proof and new finite-owner facts."""
    actual = finite_owner_receipts(full)
    assert actual['intent'] == config['dedicated_owner_intent']
    assert actual['diagnostic_evidence'] == config['dedicated_owner_evidence']
    assert actual['component_proof'] == config['lifecycle_proof']
    assert actual['power_cleanup'] == config['power_cleanup']
    verdict = read(pinned(config['owner_verdict']))
    assert verdict['schema'] == 'ariadna-e47-root-final-read-only-validation-v3'
    assert all(verdict[k] is True for k in ('passed', 'frozen_checkout',
        'permanent_claims_unchanged', 'original_observer_exited', 'same_pytest_generation',
        'dedicated_owner_exited', 'attribution_contract_replayed'))
    assert verdict['source_sha256'] == EXPECTED_SOURCES and verdict['make_result'] == result
    assert verdict['observer_child_returncode'] == 0
    assert verdict['scientific_imports'] == [] and verdict['claims_consumed'] == verdict['checkout_writes'] == 0
    assert verdict['native_collection_repeated'] is False
    assert verdict['finite_owner'] == actual
    assert verdict['observer_launchctl_returncode'] == 113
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



def successor_inputs(repo: Path, full: Path, config: Record, inventory: Record,
                     boundary: Any, bundle: Record) -> tuple[Path, Path, Record, Path]:
    """Reopen the genuine scoped parent and frozen proposal before writes."""
    from space_nav.research_e47 import parent_check, seed
    from space_nav.research_e47 import __main__ as saved

    cold_root, seed_root = Path(config['cold_saved_root']), Path(config['cold_seed_root'])
    proposal_check_root = Path(config['cold_proposal_root'])
    for directory in (cold_root, seed_root, proposal_check_root):
        unlinked(directory)
        assert directory.is_dir() and not directory.is_relative_to(repo)
    cold, actual_seed, checked_proposal = (read(root / 'result.json') for root in
        (cold_root, seed_root, proposal_check_root))
    assert cold['schema'] == 'ariadna-e47-real-cold-proposal-check-v1'
    assert cold['passed'] is cold['sources_unchanged'] is True
    assert cold['sources_before'] == cold['sources_after'] == inventory['inputs']['sources']
    assert [r['mode'] for r in cold['records']] == ['static', 'propose', 'check']
    assert all(r['exit_code'] == r['raw_wait_status'] == 0 for r in cold['records'])
    assert cold['physical_integrations'] == cold['claims_consumed'] == 0
    assert read(cold_root / 'static.json')['static_admitted'] is True
    assert sha(cold_root / 'run.py') == cold['script_sha256']
    assert sha(cold_root / 'guard.py') == cold['guard_sha256'] == COLD_GUARD_SHA256
    assert sha(cold_root / 'run.py') == COLD_RUNNER_SHA256
    input_path = Path(cold['input_path'])
    assert pinned({'path': str(input_path), 'sha256': cold['input_sha256']}) == input_path
    for mode, destination, record in zip(('static', 'propose', 'check'),
            (cold_root / 'static.json', cold_root / 'proposal', cold_root / 'proposal'), cold['records'], strict=True):
        assert record['command'] == [str(Path(sys.executable).resolve(strict=True)), '-IB',
            str(cold_root / 'guard.py'), mode, str(destination), str(repo), str(input_path),
            cold['input_sha256'], '--radius', '1.5']
        regular(cold_root / (mode + '.stdout'))
        regular(cold_root / (mode + '.stderr'))
    checked_stdout = read(cold_root / 'check.stdout')
    assert checked_stdout == {'artifact_valid': True, 'admitted': True,
        'physical_validation': False, 'retained_execution_authorized': False}
    static = read(cold_root / 'static.json')
    assert static['sources'] == inventory['inputs']['sources']
    assert static['runtime'] == inventory['proposal_runtime']
    assert static['input_sha256'] == cold['input_sha256']
    assert static['domain_margins']['feasible'] is True
    assert actual_seed['schema'] == 'ariadna-e47-genuine-scoped-parent-static-v1'
    assert all(actual_seed[k] is True for k in ('passed', 'actual_native_boundary_store',
        'actual_native_boundary_parent_store', 'actual_open_seed_review_reconstruction',
        'actual_seed_review_inputs', 'source_runtime_unchanged', 'parent_custody_unchanged',
        'initial_model_admitted', 'static_admitted'))
    assert actual_seed['candidate_sources_count'] == 184
    assert actual_seed['candidate_sources_sha256'] == EXPECTED_SOURCES
    assert actual_seed['runtime_sha256'] == digest(inventory['inputs']['runtime'])
    assert actual_seed['scientific_imports'] == actual_seed['forbidden_import_attempts'] == []
    assert all(actual_seed[k] == 0 for k in ('native_dispatches', 'optimizer_calls',
        'claims', 'canonical_writes', 'new_validation_plans'))
    assert all(actual_seed[k] is False for k in ('qualified', 'qualification_authority',
        'retained_execution_authorized', 'physical_validation', 'new_qualification_is_authority',
        'prior_native_cache_authority_reused'))
    assert actual_seed['initial_model_kind'] == 'coordinate-observed'
    assert actual_seed['proposed_initial_action'] == 'frozen-proposal'
    assert actual_seed['selected_axes'] == [3, 4, 6] and actual_seed['local_cap'] == .125
    assert actual_seed['global_radius_hex'] == (1.5).hex()
    assert actual_seed['widths'] == [.25, .125]
    assert checked_proposal['schema'] == 'ariadna-e47-scoped-frozen-proposal-assembly-v1'
    assert all(checked_proposal[k] is True for k in ('passed', 'actual_native_boundary_store',
        'actual_prepare_initial_action', 'actual_open_seed_review_reconstruction',
        'initial_state_unchanged', 'initial_model_admitted', 'proposal_admitted',
        'source_runtime_unchanged'))
    assert checked_proposal['initial_action'] == 'frozen-proposal'
    assert checked_proposal['initial_model_kind'] == 'coordinate-observed'
    assert checked_proposal['source_count'] == 184
    assert checked_proposal['source_sha256'] == EXPECTED_SOURCES
    assert checked_proposal['runtime_sha256'] == digest(inventory['inputs']['runtime'])
    assert checked_proposal['scientific_imports'] == checked_proposal['forbidden_import_attempts'] == []
    assert all(checked_proposal[k] == 0 for k in ('native_dispatches', 'optimizer_calls',
        'claims', 'canonical_writes'))
    assert all(checked_proposal[k] is False for k in ('qualified', 'qualification_authority',
        'retained_execution_authorized', 'physical_validation'))
    assert pinned(checked_proposal['static_seed_result']) == seed_root / 'result.json'
    for root in (seed_root, proposal_check_root):
        assert read(root / 'inputs-before.json') == read(root / 'inputs-after.json') == inventory['inputs']

    paths = {key: pinned(config[key]) for key in ('proposal', 'seed', 'prefix', 'seed_review')}
    input_custody_path = pinned(config['input_custody'])
    assert input_custody_path == repo / INPUT_CUSTODY
    custody = read(input_custody_path)
    assert custody['schema'] == 'ariadna-e47-scoped-successor-input-custody-v1'
    assert custody['source_digest'] == EXPECTED_SOURCES and custody['initial_action'] == 'frozen-proposal'
    assert custody['actual_static_result'] == {'path': str(seed_root / 'result.json'),
        'sha256': sha(seed_root / 'result.json')}
    assert custody['actual_frozen_proposal_result'] == {'path': str(proposal_check_root / 'result.json'),
        'sha256': sha(proposal_check_root / 'result.json')}
    for key, path in paths.items():
        item = custody['files'][path.name]
        assert item['bytes'] == path.stat().st_size and item['sha256'] == sha(path)
        assert pinned(item['original']).read_bytes() == path.read_bytes()
    assert cold['input_sha256'] == sha(paths['seed'])
    assert paths['proposal'].read_bytes() == (cold_root / 'proposal/proposal.json').read_bytes()
    assert pinned(checked_proposal['proposal']).read_bytes() == paths['proposal'].read_bytes()
    for name in ('seed', 'prefix', 'seed_review'):
        assert paths[name].read_bytes() == pinned(actual_seed['lineage'][name]).read_bytes()
        assert paths[name].read_bytes() == pinned(checked_proposal['lineage'][name]).read_bytes()
    assert actual_seed['lineage']['parent_run'] == checked_proposal['lineage']['parent_run'] == PARENT_RUN
    source = read(paths['seed'])
    assert source['provenance']['independent_saved_countersign'] == PARENT_COUNTERSIGN
    assert config['parent_countersign'] == PARENT_COUNTERSIGN
    pinned(PARENT_COUNTERSIGN)  # Rehash the independent old-generation report before any Q write.
    assert source['schema'] == seed.E47_INPUT
    assert source['provenance']['parent_check'] == actual_seed['parent_check']
    assert source['provenance']['parent_check']['sha256'] == PARENT_CHECK_SHA256
    checked = parent_check.load(source['provenance']['parent_check'])
    prefix = parent_check.validate(checked, parent=Path(PARENT_RUN), prefix=read(paths['prefix']))
    state = prefix['last_state']
    assert prefix['committed_events'] == 2 and state['radius_hex'] == (1.5).hex()
    assert state['model']['admitted'] and not state['model']['validation_required']
    assert state['model']['kind'] == 'coordinate-observed' and state['model']['scope']['axes'] == [3, 4, 6]
    assert source['center_hex'] == state['center_hex'] and source['radius_hex'] == state['radius_hex']
    assert source['model'] == seed._model_projection(state['model'])
    record = read(paths['proposal'])
    assert record['sources'] == inventory['proposal_sources'] == inventory['inputs']['sources']
    assert record['runtime'] == inventory['proposal_runtime']
    saved.measured_revision(repo, record['head'])
    assert record['input_sha256'] == sha(paths['seed'])
    ledger = record['proposal']['solver_returns']
    assert {p.name for p in (cold_root / 'proposal').iterdir()} == {'proposal.json'} | {
        f'return-{i:08d}.json' for i in range(len(ledger))}
    assert all((cold_root / 'proposal' / f'return-{i:08d}.json').read_bytes() == encode(row)
        for i, row in enumerate(ledger))

    base, request = (read(seed_root / name) for name in ('descriptive-new-base.json', 'descriptive-new-request.json'))
    lineage = {'parent_run': PARENT_RUN, **{key: config[key] for key in ('prefix', 'seed', 'seed_review')}}
    authority = bridge(read(Path(PARENT_RUN) / 'qualification.json')['terminal_bridge'], bundle)
    readonly = full / 'retention-readonly-successor'
    assert not readonly.exists()
    store, initial = boundary.store(readonly, repo, bundle, base, boundary.archive(repo), None,
        request, authority, lineage)
    assert not readonly.exists() and not store.cache
    assert initial == read(seed_root / 'initial.json') == read(proposal_check_root / 'initial.json')
    q = {'schema': entry.CONTINUOUS_SCHEMA, 'initial_action': 'frozen-proposal',
        'lineage': lineage, 'proposal': config['proposal'], 'proposal_input': config['seed'],
        'proposal_sources': inventory['proposal_sources'], 'proposal_runtime': inventory['proposal_runtime']}
    action = entry.prepare_initial_action(repo, q, initial, store, base)
    assert action['kind'] == 'frozen-proposal' and action['validation_plan'] is None
    assert action['proposal'] == record['proposal'] and action['proposal']['admitted']
    assert action['proposal']['certificate']['passed'] and action['proposal']['certificate']['feasible']
    assert action['proposal']['objective_kind'] == 'joint-open-attainable-gain-regret-v1'
    assert len(action['proposal']['selection']['stages']) == 5
    assert all(stage['certificate']['passed'] for stage in action['proposal']['selection']['stages'])
    assert action['proposal']['certificate']['tolerance'] == 1e-7
    assert action['proposal']['radius'] == 1.5
    assert initial['model']['kind'] == 'coordinate-observed' and initial['model']['admitted']
    assert not readonly.exists() and not store.cache
    return cold_root, seed_root, actual_seed, paths['proposal']

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('configuration', type=Path)
    args = parser.parse_args()
    config = read(args.configuration.absolute())
    assert config['schema'] == 'ariadna-e47-continuous-retention-config-v1'
    assert config['ready_for_retention'] is True, 'Scaffold is not an authorization to run'
    assert config['root_make_exit_and_frozen_verdict_confirmed'] is True
    assert config['pending_external_inputs'] == []
    assert config['workflow_sha256'] == EXPECTED_WORKFLOW_SHA256
    assert config['initial_action'] == 'frozen-proposal'
    assert config['parent_run'] == PARENT_RUN
    assert pinned(config['retainer']) == Path(__file__).resolve()
    repo, full = Path(config['repo']), Path(config['full'])
    unlinked(repo)
    unlinked(full)
    output, q_path = repo / relative(config['output_relative']), repo / relative(config['qualification_relative'])
    assert output == repo / 'docs/adr/experiments/0470-qualification'
    assert q_path == repo / 'docs/adr/experiments/0470-base-qualification.json'
    assert not output.exists() and not q_path.exists()
    before, after = read(full / 'before.json'), read(full / 'after.json')
    result, started = read(full / 'result.json'), read(full / 'workload-start.json')
    assert before == after and result['frozen_checkout'] is True and result['exit_code'] == 0
    assert started['argv'] == COMMAND
    assert before['files']['.github/workflows/ci.yml']['sha256'] == EXPECTED_WORKFLOW_SHA256
    assert result['raw_wait_status'] == 0 and result['source_count'] == 184
    assert result['source_sha256'] == EXPECTED_SOURCES
    assert before['owner_runtime'] == after['owner_runtime']
    assert before['scientific_runtime'] == after['scientific_runtime']
    owner_verdict = completed_owner(full, config, result)
    for item in before['external_pins'].values():
        pinned(item)
    for key, name in PINNED_INPUTS.items():
        assert pinned(config[key]) == repo / name
    assert config['standing_grant']['sha256'] == GRANT_SHA256
    assert config['latest_grant']['sha256'] == LATEST_GRANT_SHA256
    for name, pin in result['log_sha256'].items():
        assert name in {'stdout', 'stderr'} and sha(full / ('make.' + name)) == pin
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
    assert len(inventory['inputs']['sources']) == 184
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
    cold_root, seed_root, actual_seed, proposal_path = successor_inputs(repo, full, config, inventory, boundary, bundle)
    # The standing grant is plain text, authenticated above as exact bytes.
    lifecycle = pinned(config['lifecycle_proof'])
    assert read(lifecycle)['schema'] == 'ariadna-manual-one-shot-lifecycle-proof-v1'
    # Reject changed raw OS operands before any checkout write. The final receipt
    # repeats this independently against its retained top-level descriptor.
    proof = entry.owner.qualification(repo, config['lifecycle_proof'], inventory['inputs']['sources'])
    intent = read(pinned(config['dedicated_owner_intent']))
    assert proof['scope']['interactive_app_identity']['executable'] == intent['pins']['native_binary']['path']
    assert proof['scope']['interactive_app_executable_sha256'] == intent['pins']['native_binary']['sha256']
    for case in proof['cases'].values():
        case_record = read(pinned(case))
        plans = [read(pinned(item)) for item in case_record['artifacts'] if Path(item['path']).name == 'plan.json']
        assert plans
        assert all(plan['interactive_app_identity']['executable'] == intent['pins']['native_binary']['path'] for plan in plans)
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
                      (pinned(config['parent_countersign']), 'parent-check-independent-countersign.json'),
                      (Path(__file__).resolve(), 'retention-script.py'),
                      (args.configuration.absolute(), 'retention-configuration.json')):
        copy(src, output / name)
    for src_root, label in ((cold_root, 'cold-saved'), (seed_root, 'cold-seed'),
                            (Path(config['cold_proposal_root']), 'cold-proposal')):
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
        'cold_saved_scope': 'Actual repaired-source scoped successor static/propose/check with exact raw solver ledger',
        'cold_proposal': descriptor(repo, output / 'cold-proposal/result.json'),
        'starting_action': 'frozen-proposal', 'represented_starting_points': 1,
        'starting_validation_probes': 0, 'latest_user_authorization': config['latest_grant'],
        'parent_check_independent_countersign': {'original': config['parent_countersign'],
            'retained': descriptor(repo, output / 'parent-check-independent-countersign.json')},
        'root_owner_verdict': config['owner_verdict'], 'power_cleanup': config['power_cleanup'],
        'dedicated_owner_intent': config['dedicated_owner_intent'],
        'dedicated_owner_evidence': config['dedicated_owner_evidence'],
        'workflow_sha256': EXPECTED_WORKFLOW_SHA256,
        'lifecycle_proof': descriptor(repo, output / 'lifecycle-proof.json'),
        'retained_mission_dispatch': False, 'native_collection_repeated': False,
        'physical_validation': False, 'target_closure': False, 'spice_query_count': None}
    put(output / 'suite-summary.json', summary)
    q = {'schema': entry.CONTINUOUS_SCHEMA, **inventory, **dict.fromkeys(entry.FLAGS, True),
        'initial_action': 'frozen-proposal',
        'standing_user_authorization': descriptor(repo, pinned(config['standing_grant'])),
        'latest_user_authorization': descriptor(repo, pinned(config['latest_grant'])),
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

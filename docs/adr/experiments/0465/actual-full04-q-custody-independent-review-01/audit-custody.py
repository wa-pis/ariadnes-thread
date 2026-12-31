"""Independent stdlib-only saved Full04/Q custody; no execution authority."""
import hashlib
import json
import os
import platform
import re
import stat
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).parent
BASE = ROOT.parent
REPO = Path('/Users/agrudin/dev/my/ariadna')
FULL = BASE / 'numerical-ci-qualification-20261230-04'
RETAINED = REPO / 'docs/adr/experiments/0465-qualification'
Q_PATH = REPO / 'docs/adr/experiments/0465-qualification.json'
Q_SHA = '8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40'
SOURCES_SHA = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
BEFORE_SHA = '7f9354e0a3e54ba4b62f96aa89f7f9797eea07c8c81478098047a05e71ae3c54'
COMMAND = ['make', 'CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'ENV=space-nav', 'check']
EMPTY = hashlib.sha256(b'').hexdigest()
checks, evidence = [], {}


def boundary(event, args):
    if event in ('subprocess.Popen', 'os.system', 'os.kill', 'os.killpg', 'socket.connect',
                 'socket.bind', 'ctypes.dlopen'):
        raise RuntimeError('Forbidden process/native/network operation: ' + event)
    if event == 'import' and args[0].split('.')[0] in (
            'space_nav', 'numpy', 'scipy', 'spiceypy', 'tudatpy', 'pytest'):
        raise RuntimeError('Forbidden project/scientific/test import')
    if event == 'open':
        path, mode, flags = args
        writing = (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (
            isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))
        if writing and (not isinstance(path, (str, bytes, os.PathLike)) or
                        not Path(path).absolute().is_relative_to(ROOT)):
            raise RuntimeError('Forbidden write outside this external review')


sys.addaudithook(boundary)


def check(condition, label):
    if not condition:
        raise AssertionError(label)
    checks.append(label)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def describe(path):
    path = Path(path).absolute()
    if not stat.S_ISREG(path.lstat().st_mode) or any(p.is_symlink() for p in path.parents):
        raise AssertionError('Non-regular/symlink operand: ' + str(path))
    before = path.stat()
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            value.update(block)
    after = path.stat()
    check((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) ==
          (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns), 'stable-read:' + str(path))
    item = {'path': str(path), 'bytes': after.st_size, 'sha256': value.hexdigest()}
    check(evidence.setdefault(str(path), item) == item, 'repeated-pin:' + str(path))
    return item


def read(path):
    return json.loads(Path(path).read_bytes())


def pin(raw, base=REPO):
    path = Path(raw['path'])
    if not path.is_absolute():
        check('..' not in path.parts, 'safe-relative:' + str(path))
        path = base / path
    found = describe(path)
    check(found['sha256'] == raw['sha256'], 'sha:' + str(path))
    if 'bytes' in raw:
        check(found['bytes'] == raw['bytes'], 'size:' + str(path))
    return path


def recorder(prefix, expected_return=0):
    process_path = Path(str(prefix) + '.process.json')
    process = read(process_path)
    describe(process_path)
    check(process['raw_wait_status'] == expected_return << 8 and
          process['returncode'] == expected_return, 'recorder-terminal:' + str(prefix))
    for channel in ('stdout', 'stderr'):
        path = Path(str(prefix) + '.' + channel)
        found = describe(path)
        if channel + '_sha256' in process:
            check(found['sha256'] == process[channel + '_sha256'], 'recorder-stream:' + str(path))
        else:
            check(Path(prefix).parent == FULL, 'controller-stream-original-full-root:' + str(path))
            for source in (process_path, path):
                retained = RETAINED / 'full' / source.name
                same(source, retained)
                check(describe(retained)['sha256'] == members['files']['full/' + source.name]['sha256'],
                      'controller-stream-explicit-retention-member:' + str(source))
    return process


def same(original, retained):
    a, b = describe(original), describe(retained)
    check((a['bytes'], a['sha256']) == (b['bytes'], b['sha256']), 'exact-retained-copy:' + str(retained))


q = read(Q_PATH)
check(describe(Q_PATH)['sha256'] == Q_SHA and Q_PATH.read_bytes() == encode(q), 'actual-Q-canonical-pin')
check(q['schema'] == 'ariadna-e47-continuous-qualification-v1', 'distinct-continuous-Q-schema')
for key in ('cold_entry_passed', 'frozen_checkout_passed', 'independent_review_passed', 'live_passed',
            'native_controls_passed', 'portable_passed', 'static_domain_passed'):
    check(q[key] is True, 'Q-required-qualification-flag:' + key)
check(q['qualification_only'] is True and q['retained_executed'] is False and q['physical_validation'] is False and
      q['target_closure'] is False and q['initial_action'] == 'frozen-proposal', 'Q-exact-action-and-limited-authority')
for value in q.values():
    if isinstance(value, dict) and set(value) == {'path', 'sha256'}:
        pin(value)
for key in ('prefix', 'seed', 'seed_review'):
    pin(q['lineage'][key])
suite_path, before_path = pin(q['test_evidence']), pin(q['qualified_worktree_snapshot'])
suite, before = read(suite_path), read(before_path)
check(q['qualified_worktree_snapshot']['sha256'] == BEFORE_SHA, 'explicit-extra-snapshot-exact-before-pin')
check(suite['schema'] == 'ariadna-e47-full-qualification-suites-v1', 'explicit-extra-suite-summary-schema')
for name in ('before.json', 'after.json', 'result.json', 'intent.json', 'owner-completion.json', 'workload-start.json',
             'workload-exit.json', 'make.stdout', 'make.stderr'):
    same(FULL / name, RETAINED / 'full' / name)
after = read(RETAINED / 'full/after.json')
check(before == after and (RETAINED / 'full/after.json').read_bytes() == before_path.read_bytes(),
      'frozen-before-after-exact-byte-and-value-equality')
check(before['head'] == 'ea9676c41b8e8c8bee094aca5467e86aaec9e5b4' and
      len(before['files']) == suite['frozen_file_count'] == 13697 and suite['frozen_base_head'] == before['head'],
      'historical-frozen-EA-and-13697-files')
members_path = RETAINED / 'members.json'
members = read(members_path)
describe(members_path)
check(members['schema'] == 'ariadna-e47-qualification-retention-members-v1' and
      len(members['files']) == 156 and 'members.json' not in members['files'], 'retention-members-156-no-self')
for name, item in members['files'].items():
    check(not Path(name).is_absolute() and '..' not in Path(name).parts, 'safe-retention-member:' + name)
    pin({'path': str(RETAINED / name), **item})
check({p.relative_to(RETAINED).as_posix() for p in RETAINED.rglob('*') if p.is_file()} ==
      set(members['files']) | {'members.json'}, 'retention-member-exact-path-set')

retainer_prefix = BASE / 'postfull-retention-readiness-02/retainer-process'
retainer_process = recorder(retainer_prefix)
retainer, config_path = FULL / 'retain-e47.py', BASE / 'postfull-retention-readiness-02/retention-config.final.json'
config = read(config_path)
check(retainer_process['argv'] == [sys.executable, '-IB', str(retainer), str(config_path)], 'actual-retainer-argv')
check(describe(retainer)['sha256'] == 'f26a8eebc55970af302a2fa00912e9ca4be3f310ca27e2bcbeeb63e634f9ee24',
      'reviewed-retainer-exact-source')
same(retainer, RETAINED / 'retention-script.py')
same(config_path, RETAINED / 'retention-configuration.json')
check(config['repo'] == str(REPO) and config['full'] == str(FULL) and config['ready_for_retention'] is True and
      config['root_make_exit_and_frozen_verdict_confirmed'] is True and config['pending_external_inputs'] == [],
      'actual-retainer-config-complete')
for key in ('retainer', 'inventory', 'source_review', 'standing_grant', 'latest_grant', 'input_custody',
            'parent_countersign', 'proposal', 'prefix', 'seed', 'seed_review', 'owner_verdict',
            'dedicated_owner_intent', 'dedicated_owner_evidence', 'lifecycle_proof'):
    pin(config[key])
for item in config['power_cleanup']:
    pin(item)
retainer_summary = read(Path(str(retainer_prefix) + '.stdout'))
check(retainer_summary['qualification'] == str(Q_PATH) and retainer_summary['sha256'] == Q_SHA and
      retainer_summary['retained_at'] == str(RETAINED) and retainer_summary['source_count'] == 184 and
      retainer_summary['same_generation_native_packages'] is True and retainer_summary['saved_receipt_replayed'] is True and
      retainer_summary['scientific_imports'] == retainer_summary['claims_consumed'] == 0 and
      retainer_summary['native_recollected'] is retainer_summary['retained_mission_dispatch'] is False,
      'actual-retainer-raw-stdout-success-and-limits')
retainer_source = retainer.read_text()
check(retainer_source.index('    frozen(repo, before)\n', retainer_source.index('def main(')) <
      retainer_source.index('    output.mkdir(', retainer_source.index('def main(')),
      'retainer-last-frozen-check-precedes-first-retention-write')

result = read(RETAINED / 'full/result.json')
make_raw = (RETAINED / 'full/make.stdout').read_text()
check(result == suite['full_result'] and result['schema'] == 'ariadna-full-qualification-work-result-v1' and
      result['mode'] == 'full' and result['success'] is result['frozen_checkout'] is True and
      result['raw_wait_status'] == result['exit_code'] == 0 and result['command'] == COMMAND and
      result['cancelled_signals'] == [] and result['diagnostic_lifecycle_frozen'] is True,
      'actual-full-result-raw-zero-and-command')
check(result['elapsed_s'] == 12582.627681792 and result['cpu_user_s'] == 11692.380486 and
      result['cpu_system_s'] == 780.814822 and result['maxrss_bytes'] == 1998553088, 'actual-Make-resource-operands')
for channel in ('stdout', 'stderr'):
    check(describe(RETAINED / 'full' / ('make.' + channel))['sha256'] == result['log_sha256'][channel],
          'actual-Make-stream-hash:' + channel)
check(result['log_sha256']['stderr'] == EMPTY and read(RETAINED / 'full/workload-start.json')['argv'] == COMMAND,
      'actual-Make-empty-stderr-and-workload-start-command')
for lane, expected in (('portable', (12845, 53, 532, 11104.89)), ('live', (532, 0, 12898, 1429.94))):
    value = suite[lane]
    check(value['raw_summary'] in make_raw and retainer_summary[lane] == value['raw_summary'], 'raw-summary-present:' + lane)
    check(tuple(value[k] for k in ('passed', 'skipped', 'deselected', 'pytest_reported_elapsed_s')) == expected,
          'suite-exact-counts:' + lane)
    check(all(value[k] == 0 for k in ('failed', 'errors', 'warnings', 'xfailed', 'xpassed')), 'no-other-outcomes:' + lane)
    check(value['cpu_s'] is None and value['maximum_rss_bytes'] is None, 'no-invented-lane-resources:' + lane)
    match = re.fullmatch(r'(\d+) passed, (?:(\d+) skipped, )?(\d+) deselected in ([0-9.]+)s \([^\n]+\)', value['raw_summary'])
    check(match is not None and (int(match[1]), int(match[2] or 0), int(match[3]), float(match[4])) == expected,
          'independently-parsed-counts:' + lane)
check(make_raw.index(suite['portable']['raw_summary']) < make_raw.index(suite['live']['raw_summary']) and
      '--offline' in make_raw and '-m live' in make_raw and suite['portable']['deselected'] == suite['live']['passed'] and
      suite['live']['deselected'] == suite['portable']['passed'] + suite['portable']['skipped'],
      'ordered-real-portable-live-command-and-count-bridge')

sources = q['inputs']['sources']
check(sources == before['sources'] == q['proposal_sources'] and len(sources) == 184 and
      hashlib.sha256(encode(sources)).hexdigest() == q['source_compatibility']['new_sources_sha256'] ==
      result['source_sha256'] == SOURCES_SHA and result['source_count'] == 184, 'source184-Q-full-proposal-snapshot-binding')
for path, value in sources.items():
    pin({'path': path, 'sha256': value})
prefixes = ('src/', 'tests/', 'scripts/', '.github/')
configs = {'Makefile', 'pyproject.toml', 'pytest.ini', 'setup.cfg', 'setup.py', '.pre-commit-config.yaml',
           'ruff.toml', '.ruff.toml', 'uv.lock', 'conda-lock.yml'}
stable = {n: v for n, v in before['files'].items() if n.startswith(prefixes) or n in configs or
          (Path(n).parent == Path('.') and (n.startswith('requirements') or n.startswith('environment')))}
for name, item in stable.items():
    pin({'path': name, **item})
unqualified_generated_metadata = []
for prefix in prefixes:
    actual = {p.relative_to(REPO).as_posix() for p in (REPO / prefix).rglob('*') if p.is_file() and
              not any(c in p.parts for c in ('__pycache__', '.pytest_cache', '.ruff_cache')) and p.suffix != '.pyc'}
    expected = {n for n in stable if n.startswith(prefix)}
    generated = {'src/space_nav.egg-info/' + name for name in (
        'PKG-INFO', 'SOURCES.txt', 'dependency_links.txt', 'entry_points.txt', 'top_level.txt')} if prefix == 'src/' else set()
    check(actual - expected == generated and expected <= actual, 'current-stable-path-set:' + prefix)
    unqualified_generated_metadata.extend(describe(REPO / n) for n in sorted(generated))
for path, value in {
    'scripts/e47_qualification_owner.py': '960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc',
    'scripts/e47_science_owner.py': '8283483d4cdaf055ea51d9de265a088cbe1f44de3a658ef4018821dcadcdc334',
    'tests/test_e47_science_owner.py': '6985e4d023a0bbd7263e452cd37ae8ad422e2810cada2a425fdba3e37015e0c3',
    '.github/workflows/ci.yml': 'bbb60fe364c3eb4f53efe36038c15e56accb1837f37578df2eb54ce604c3bd60',
}.items():
    check(stable[path]['sha256'] == value, 'maintained-owner-science-test-workflow:' + path)
for item in before['external_pins'].values():
    pin(item)
check(len(before['external_pins']) == 170, 'snapshot-170-external-operands-still-pinned')
check(q['inputs']['runtime'] == before['scientific_runtime'] == after['scientific_runtime'] and
      q['lifecycle_runtime'] == before['owner_runtime'] == after['owner_runtime'], 'historical-runtime-maps-equal')
runtime = q['inputs']['runtime']
check(runtime['id'] == f'CPython {platform.python_version()} ({sys.platform}; {platform.machine()})', 'actual-stdlib-interpreter')
check(describe(Path(sys.executable))['sha256'] == runtime['python_sha256'] == q['lifecycle_runtime']['executable_sha256'] and
      str(Path(sys.executable).resolve()) == q['lifecycle_runtime']['executable'], 'actual-interpreter-binary-pin')
check(q['lifecycle_runtime'] == {'python': list(sys.version_info[:3]), 'executable': str(Path(sys.executable).resolve()),
      'executable_sha256': runtime['python_sha256'], 'system': platform.system(), 'release': platform.release(),
      'version': platform.version(), 'machine': platform.machine(), 'uid': os.getuid()}, 'actual-stdlib-owner-runtime')
for item in runtime['packages'].values():
    check(Path(item['build']).name == item['build'], 'safe-conda-build:' + item['build'])
    pin({'path': str(Path(sys.prefix) / 'conda-meta' / (item['build'] + '.json')), 'sha256': item['sha256']})
for name, value in q['proposal_runtime']['packages'].items():
    pin({'path': str(Path(sys.prefix) / 'conda-meta' / name), 'sha256': value})
for name, value in q['installed_source_binary_sha256'].items():
    pin({'path': str(Path(sys.prefix) / name), 'sha256': value})
for name, value in q['retained_inputs_sha256'].items():
    pin({'path': name, 'sha256': value})

intent = read(RETAINED / 'full/intent.json')
check(intent['schema'] == 'ariadna-finite-full-owner-intent-v1' and intent['mode'] == 'full' and
      intent['scientific_authority'] is False and intent['source_sha256'] == SOURCES_SHA and
      intent['source_count'] == 184 and intent['sources'] == sources and intent['runtime'] == q['lifecycle_runtime'] and
      intent['scientific_runtime'] == runtime and result['intent_sha256'] == describe(FULL / 'intent.json')['sha256'],
      'truthful-full-intent-source-runtime-and-identity')
for item in intent['pins'].values():
    pin(item)
pin(intent['component_proof'])
pin(intent['diagnostic_evidence'])
check(intent['component_proof']['sha256'] == q['lifecycle_proof']['sha256'] ==
      '4b9e7338e695354074e66a4847dec4a8f592c24154250a9716a9b63620ffc363', 'same-final-native-core-proof')
completion = read(RETAINED / 'full/owner-completion.json')
check(completion['worker_result'] == result and completion['success'] is True and completion['cancelled'] is False and
      completion['intent_sha256'] == result['intent_sha256'] and completion['power_assertion_released'] is True and
      completion['receipt']['raw_wait_status'] == completion['receipt']['returncode'] == 0 and
      all(v is False for v in completion['final_same_identities'].values()), 'actual-completion-clean-success')
check(completion['controller']['argv'][2] == intent['pins']['controller']['path'] and
      completion['native_owner']['executable'] == intent['pins']['native_binary']['path'], 'actual-owner-controller-binding')
for index, item in enumerate(completion['cleanup']):
    check(item['print_before'] == item['print_after'] == 113 and item['bootout_returncode'] is None,
          'actual-terminal-job-absent:' + str(index))
    recorder(FULL / ('cleanup-before-' + str(index)), 113)
    recorder(FULL / ('cleanup-after-' + str(index)), 113)
for name in ('power-bootstrap', 'power-kickstart', 'work-bootstrap', 'work-kickstart', 'power-assertions-start',
             'power-assertions-final'):
    recorder(FULL / name)
owner_verdict_path = pin(config['owner_verdict'])
owner_verdict = read(owner_verdict_path)
check(owner_verdict['schema'] == 'ariadna-e47-root-final-read-only-validation-v3' and
      all(owner_verdict[k] is True for k in ('passed', 'frozen_checkout', 'permanent_claims_unchanged',
          'original_observer_exited', 'same_pytest_generation', 'dedicated_owner_exited', 'attribution_contract_replayed')) and
      owner_verdict['scientific_imports'] == [] and owner_verdict['claims_consumed'] == owner_verdict['checkout_writes'] == 0 and
      owner_verdict['native_collection_repeated'] is False, 'root-owner-verdict-limits-and-raw-authority')
recorder(owner_verdict_path.with_suffix(''))
focused = read(RETAINED / 'focused-artifacts.json')
check(len(config['artifacts']) == len(focused['artifacts']) == 24, 'exact-24-retained-focused-artifacts')
for original, retained in zip(config['artifacts'], focused['artifacts'], strict=True):
    check(original['group'] == retained['group'] and original['source'] == retained['original'],
          'focused-original-binding:' + original['label'])
    same(pin(retained['original']), pin(retained['retained']))

native_results, fixtures = {}, []
for dynamic, folder, prefix in ((False, 'native-controls', 'controlled'),
                                 (True, 'dynamic-native-controls', 'dynamic_controlled')):
    fixture_path = Path(suite['dynamic_fixture' if dynamic else 'fixed_fixture'])
    fixtures.append(fixture_path)
    check(fixture_path.is_relative_to(FULL / 'pytest') and fixture_path.parent.name == 'pytest-5', 'pytest5-fixture:' + folder)
    retained_folder = RETAINED / folder
    original_prefix = 'dynamic-native-controls' if dynamic else 'native-controls'
    original_pack = fixture_path / (original_prefix + '-pack.json')
    original_archive = fixture_path / (original_prefix + '.tar.gz')
    original_audit = fixture_path / (original_prefix + '-audit.json')
    original_manifest = fixture_path / original_prefix / 'manifest.json'
    original_process = fixture_path / original_prefix / 'process.json'
    for original, name in ((original_pack, 'original-pack.json'), (original_audit, 'original-audit.json'),
                           (original_manifest, 'manifest.json'), (original_process, 'process.json')):
        same(original, retained_folder / name)
    pack, manifest, process, audit = map(read, (original_pack, original_manifest, original_process, original_audit))
    check(original_pack.read_bytes() == encode(pack) and original_manifest.read_bytes() == encode(manifest),
          'native-canonical-pack-and-manifest:' + folder)
    check(len(pack['parts']) == 1, 'single-original-native-archive:' + folder)
    pin(pack['parts'][0], fixture_path)
    check(describe(original_manifest)['sha256'] == pack['manifest_sha256'] == audit['manifest_sha256'] ==
          q[prefix + '_evidence']['manifest_sha256'], 'original-retained-native-manifest-pin:' + folder)
    pin({'path': str(original_process), **manifest['files']['process.json']})
    concat, total = hashlib.sha256(), 0
    for item in q[prefix + '_evidence']['parts']:
        part = pin(item)
        total += item['bytes']
        with part.open('rb') as stream:
            for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
                concat.update(block)
    check(concat.hexdigest() == pack['parts'][0]['sha256'] and total == pack['parts'][0]['bytes'],
          'retained-parts-reassemble-original-exact-archive:' + folder)
    check(audit == q[prefix + '_audit'] == suite[prefix + '_audit'] and process == suite[prefix + '_process'],
          'native-audit-process-four-way-binding:' + folder)
    check(audit['artifact_valid'] is audit['capture_complete'] is audit['qualified'] is True and audit['errors'] == [] and
          audit['first_error'] is None and audit['physical_validation'] is False and audit['target_closure'] is False and
          manifest['source_sha256'] == sources and manifest['frozen_inputs_sha256'] == q['native_control_inputs_sha256'],
          'native-saved-scope-and-source:' + folder)
    check(manifest['collector_source_sha256'] == q['collector_source_sha256'] |
          (q['dynamic_collector_source_sha256'] if dynamic else {}), 'native-collector-source-pins:' + folder)
    for path, value in manifest['collector_source_sha256'].items():
        pin({'path': path, 'sha256': value})
    for path, value in manifest['installed_sha256'].items():
        pin({'path': str(Path(sys.prefix) / path), 'sha256': value})
    if dynamic:
        check(audit['controller_arcs'] == process['attempted_native_arcs'] == process['returned_native_arcs'] == 50 and
              audit['primitive_controls'] == process['primitive_controls'] == 4 and audit['zero_ode_native_calls'] == 2 and
              audit['full_mission_claim'] is False and process['unexpected_error'] is None and process['first_error'] == {
                  'type': 'ValueError', 'message': 'manufactured dynamic-prefix stop after admitted endpoint',
                  'stage': 'transit-coast-0001'}, 'dynamic-exact-manufactured-control-stop-not-mission-failure')
    else:
        check(audit['controller_arcs'] == process['attempted_native_arcs'] == process['returned_native_arcs'] == 8796 and
              audit['primitive_controls'] == process['primitive_controls'] == 17590 and audit['origin_controls'] == 9 and
              process['first_error'] is None, 'fixed-exact-controller-primitive-origin-counts')
    check(manifest['plan_sha256'] == audit['plan_sha256'] and process['dependency_capture_errors'] == [],
          'native-actual-plan-and-no-capture-errors:' + folder)
    native_results[folder] = {'fixture': str(fixture_path), 'original_archive': describe(original_archive),
        'reassembled_sha256': concat.hexdigest(), 'manifest_sha256': pack['manifest_sha256'],
        'controller_arcs': audit['controller_arcs'], 'primitive_controls': audit['primitive_controls'],
        'process': process, 'audit': audit, 'archive_semantic_replay_by_this_review': False}
check(fixtures[0].parent == fixtures[1].parent and suite['same_pytest_generation'] is True,
      'fixed-dynamic-same-actual-pytest5-generation')

claims_root = Path('/Users/agrudin/ariadna/e46-state/claims')
def claim_pins():
    return {str(p): {k: v for k, v in describe(p).items() if k != 'path'}
            for p in sorted(claims_root.rglob('*')) if p.is_file()}
claims = claim_pins()
check(claims == before['permanent_claims'] == after['permanent_claims'] and len(claims) == 4, 'four-old-claims-unchanged')
check(all(not p.name.startswith(Q_SHA) for p in claims_root.iterdir()), 'new-Q-any-claim-absent')
proposal, seed = read(pin(q['proposal'])), read(pin(q['proposal_input']))
seed_review, prefix_value = read(pin(q['lineage']['seed_review'])), read(pin(q['lineage']['prefix']))
check(proposal['schema'] == 'ariadna-e47-saved-proposal-v1' and proposal['input_sha256'] == q['proposal_input']['sha256'] ==
      q['lineage']['seed']['sha256'] == seed_review['seed_sha256'] and proposal['sources'] == sources and
      proposal['runtime'] == q['proposal_runtime'] and proposal['physical_validation'] is False and
      proposal['retained_execution_authorized'] is False, 'proposal-seed-review-source-runtime-binding')
check(prefix_value['prefix_valid'] is True and prefix_value['resume_authorized'] is False and
      seed_review['native_dispatch_authorized'] is False and seed_review['old_authority_reused'] is False and
      seed_review['validation_required'] is False and seed_review['parent_root'] == q['lineage']['parent_run'],
      'saved-parent-lineage-not-resume-authority')
check(seed_review['accepted_radius_hex'] == seed['radius_hex'] and float.fromhex(seed['radius_hex']) == 1.5 and
      seed_review['center_hex'] == seed['center_hex'] == seed['domain']['center_hex'], 'accepted-state-center-global-radius')
for item in seed['provenance']['observation_inputs'].values():
    pin(item)
pin(seed['provenance']['parent_check'])
pin(seed['provenance']['independent_saved_countersign'])
check(seed['baseline']['residual']['position_m'] == 8847136868.446993 and
      seed['baseline']['residual']['speed_m_s'] == 15.090393837281411 and
      seed['baseline']['cutoff_reserve_kg'] == 159.93371319719733 and seed['baseline']['role'] == 'T2' and
      seed['t3']['residual']['position_m'] == 8847136870.337421 and
      seed['t3']['residual']['speed_m_s'] == 15.090394134719013, 'pre-step-T2-baseline-distinct-from-T3')
scope = {'axes': [3, 4, 6], 'kind': 'coordinate', 'radius_cap_normalized': 0.125, 'unmeasured_columns': 'undefined'}
selected = proposal['proposal']
check(seed['model']['scope'] == selected['response_scope'] == scope and selected['radius'] == 1.5 and
      selected['action'] == 'dispatch' and selected['admitted'] is True and selected['physical_validation'] is False,
      'measured-three-axis-local-model-and-bounds-not-physical-validation')
offset = list(map(float.fromhex, selected['offset_hex']))
check(len(offset) == 7 and all(offset[i] == 0 for i in (0, 1, 2, 5)) and
      all(abs(offset[i]) <= 0.125 for i in scope['axes']) and sum(x*x for x in offset) <= 1.5**2,
      'selected-step-unmeasured-fixed-local-box-and-global-radius')
certificate_rows = []
for stage in selected['selection']['stages']:
    cert = stage['certificate']
    obj, lower, gap = (Fraction(*map(int, cert[key])) for key in ('objective_fraction', 'lower_bound_fraction', 'gap_fraction'))
    check(cert['method'] == 'exact-rational-lorentz-box-lower-bound-v1' and cert['feasible'] is cert['passed'] is True and
          cert['tolerance'] == 1e-7 and gap == obj - lower and 0 <= gap <= Fraction.from_float(1e-7),
          'saved-stage-exact-objective-minus-lower-gap:' + str(len(certificate_rows)))
    check(cert['physical_accuracy_claim'] is cert['full_seven_control_optimality_claim'] is False,
          'no-physical-or-seven-control-optimality-claim:' + str(len(certificate_rows)))
    certificate_rows.append({'gap_fraction': cert['gap_fraction'], 'gap': cert['gap'], 'tolerance': cert['tolerance']})
check(len(certificate_rows) == 5 and selected['certificate'] == selected['selection']['stages'][-1]['certificate'],
      'five-qualified-selection-stages-final-certificate-binding')

peer = BASE / 'actual-full04-q-independent-admission-01'
peer_process = recorder(peer / 'maintained-receipt-01')
for name in ('guarded-qualify.py', 'result.json', 'maintained-qualification.json', 'custody-review.json', 'curation-manifest.json'):
    describe(peer / name)
check(describe(peer / 'maintained-receipt-01.process.json')['sha256'] ==
      '153d8a6f74ff6056f6fc7894eaa0ff228a53563175fb16a88ef09dedf8d7ab01' and
      read(peer / 'maintained-qualification.json')['qualification_valid'] is True and
      read(peer / 'maintained-qualification.json')['retained_execution_authorized'] is False and
      read(peer / 'maintained-qualification.json')['qualification_sha256'] == Q_SHA,
      'separate-actual-maintained-saved-receipt-pass-not-execution-authority')
for path in (Q_PATH, suite_path, before_path, FULL / 'after.json', retainer, config_path,
             REPO / 'scripts/e47_qualification_owner.py', REPO / 'scripts/e47_science_owner.py'):
    describe(path)
check(claim_pins() == claims, 'claim-custody-stable-through-this-review')
check(not any(n.split('.')[0] in ('space_nav', 'numpy', 'scipy', 'spiceypy', 'tudatpy', 'pytest') for n in sys.modules),
      'no-project-scientific-test-imports')
qualification_descriptor = describe(Q_PATH)
review_source_descriptor = describe(Path(__file__))
peer_receipt_descriptor = describe(peer / 'maintained-receipt-01.process.json')
report = {
    'schema': 'ariadna-e47-actual-full04-q-stdlib-custody-review-v1', 'passed': True,
    'qualification': qualification_descriptor, 'review_source': review_source_descriptor,
    'checks': checks, 'check_count': len(checks), 'evidence': evidence,
    'retainer_process': retainer_process, 'retainer_stdout': retainer_summary,
    'suite_summary': {'portable': suite['portable'], 'live': suite['live'], 'full_result': result},
    'snapshot': {'head': before['head'], 'before_sha256': BEFORE_SHA, 'before_after_exact': True,
                 'historical_file_count': len(before['files']), 'source_count': 184, 'source_sha256': SOURCES_SHA,
                 'current_stable_code_test_script_workflow_config_files': len(stable), 'external_operand_count': 170,
                 'unqualified_generated_egg_info_metadata_observed_separately': unqualified_generated_metadata,
                 'whole_postretention_tree_compared_with_before': False},
    'explicit_extra_field_checks': {'test_evidence': q['test_evidence'],
        'qualified_worktree_snapshot': q['qualified_worktree_snapshot'],
        'implicitly_authenticated_by_maintained_receipt': False, 'raw_Make_and_before_after_reconstruction_passed': True},
    'native_packages': native_results, 'claim_count_unchanged': 4, 'new_Q_claim_absent': True,
    'proposal': q['proposal'], 'seed': q['proposal_input'], 'measured_scope': scope,
    'pre_step_baseline': {'position_m': 8847136868.446993, 'speed_m_s': 15.090393837281411,
                          'reserve_kg': 159.93371319719733, 'role': 'T2'},
    'saved_certificate_gap_checks': certificate_rows, 'separate_maintained_receipt': peer_receipt_descriptor,
    'limits': [
        'No scientific/project/test imports, subprocess, native/trajectory work, claim consumption or canonical writes occurred.',
        'This review does not call production receipt/preflight/authorize/prepare_initial_action. A separate actual maintained saved receipt is pinned.',
        'Native per-arc semantics and full primal/dual reconstruction are not repeated here; exact archives/source binding and saved audit provenance are verified.',
        'Saved OS attribution/cleanup receipts are authenticated; current PID/launchctl/power probing and signals are not performed.',
        'Runtime verification hashes interpreter, Conda metadata and installed qualified headers/binary; scientific packages are not imported.',
        'Successful actual retainer reached its last frozen check before first checkout retention write; current docs/evidence additions are not compared against the historical complete tree.',
        'Historical full head is EA with actual frozen dirty source184 a2db; it is not relabeled as the future integrated publication head.',
        'Q is not physical validation or target closure; publication, same-head hosted CI, preflight and scientific execution remain separate actual gates.',
        'Original full pytest archives, native app, diagnostic/core raw roots, runtime and parent observations remain absolute external dependencies.'
    ],
    'scientific_imports': [], 'project_api_calls': 0, 'native_dispatches': 0, 'claims_consumed': 0,
    'canonical_writes': 0, 'physical_execution_authorized_by_this_review': False, 'physical_validation': False, 'target_closure': False,
}
(ROOT / 'report.json').write_bytes(encode(report))
print(json.dumps({'passed': True, 'checks': len(checks), 'evidence_files': len(evidence),
    'qualification_sha256': Q_SHA, 'report_sha256': hashlib.sha256(encode(report)).hexdigest()}, sort_keys=True))

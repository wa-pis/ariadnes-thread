"""One finite stdlib custody review, only after completed actual producer capture.

No project imports, admission/reconstruction reruns, tests, native calls or writes
to originals. The root supplies genuine terminal process/Q/member-manifest pins.
"""
from pathlib import Path, PurePosixPath
import argparse
import ast
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time

BASE = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
CANDIDATE = BASE / 'derived-selection-q-actual-01'
CONFIG = BASE / 'derived-selection-known-full04-bindings-01/inputs.actual-01.json'
CONFIG_SHA = '9451341f4b12b1060c802c11de278c5f8b0657a19d8b02e3fa19e13ebad3c04c'
CAPTURE = BASE / 'ci758-root-admission-01/derived-q-production-01'
PYTHON = Path('/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12')
OWNER = Path('/Users/agrudin/ariadna/e47-science-20261230/pareto-01')
SOURCE_SHA = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
HEAD = '6f523137e440defc64d8fa38eab77f4c5bedfa34'
CLAIMS = Path('/Users/agrudin/ariadna/e46-state/claims')
ALL7_REVIEW = BASE / 'pareto-accepted-all7-actual-review-01/report.json'
ALL7_REVIEW_SHA = '27daeeb91d4a443bf1bcf58ea86fd839954196fa6083a42094de7a5969118126'
PUBLICATION = {'CURRENT_STATE.md', 'openspec/ROADMAP.md',
               'openspec/changes/refine-physical-trajectory/design.md',
               'openspec/changes/refine-physical-trajectory/proposal.md',
               'openspec/changes/refine-physical-trajectory/tasks.md'}
CODE = {'.py', '.pyi', '.sh', '.bash', '.zsh', '.m', '.c', '.h', '.cpp',
        '.yml', '.yaml', '.toml', '.ini', '.cfg', '.lock'}
operands = {}
counts = {}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def safe(path):
    need(path.is_absolute() and '..' not in path.parts
         and not any(p.is_symlink() for p in (path, *path.parents)), 'unsafe path ' + str(path))
    return path


def sha(path, *, fresh=False):
    safe(path)
    st = path.stat()
    need(path.is_file(), 'nonregular operand ' + str(path))
    stamp = [st.st_size, st.st_mtime_ns, st.st_ino]
    key = str(path)
    if not fresh and key in operands:
        need(operands[key]['stat'] == stamp, 'operand changed during review ' + key)
        return operands[key]['sha256']
    with path.open('rb') as stream:
        value = hashlib.file_digest(stream, 'sha256').hexdigest()
    need(key not in operands or operands[key]['sha256'] == value, 'changed saved bytes ' + key)
    operands[key] = {'sha256': value, 'bytes': st.st_size, 'stat': stamp}
    return value


def desc(path):
    return {'path': str(path), 'sha256': sha(path)}


def pin(value):
    need(type(value) is dict and set(value) == {'path', 'sha256'}
         and type(value['path']) is str and type(value['sha256']) is str
         and re.fullmatch('[0-9a-f]{64}', value['sha256']) is not None, 'descriptor differs')
    name = Path(value['path'])
    path = name if name.is_absolute() else REPO / name
    need(sha(path) == value['sha256'], 'descriptor SHA differs ' + str(path))
    return path


def read(path, canonical=True):
    expected = sha(path)
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == expected, 'read bytes differ ' + str(path))
    value = json.loads(raw)
    need(type(value) is dict and (not canonical or encode(value) == raw), 'JSON encoding differs ' + str(path))
    return value


def mapped(root, mapping):
    need(type(mapping) is dict, 'file map differs')
    for name, value in mapping.items():
        path = root / name
        if type(value) is str:
            need(sha(path) == value, 'mapped bytes differ ' + str(path))
        else:
            need(value == {'bytes': path.stat().st_size, 'sha256': sha(path)}, 'mapped size/bytes differ ' + str(path))


def namespace(root, excluded=()):
    safe(root)
    result = set()
    for folder, directories, files in os.walk(root, followlinks=False):
        parent = Path(folder)
        directories[:] = sorted(n for n in directories if parent / n not in excluded)
        for name in [*directories, *files]:
            path = safe(parent / name)
            need(path.is_dir() or path.is_file(), 'nonregular namespace ' + str(path))
        result.update((parent / name).relative_to(root).as_posix() for name in files)
    return result


def capture(process, stdout, stderr, argv):
    raw = read(process)
    need(type(raw.get('returncode')) is int and type(raw.get('raw_wait_status')) is int
         and raw['raw_wait_status'] == raw['returncode'] == 0 and raw['argv'] == argv,
         'actual terminal raw capture differs ' + str(process))
    need(raw['stdout_sha256'] == sha(stdout) and raw['stderr_sha256'] == sha(stderr)
         and stderr.read_bytes() == b'', 'actual capture stream binding differs')
    return raw


def nested_pins(value):
    if type(value) is dict:
        if set(value) == {'path', 'sha256'}:
            pin(value)
        else:
            for item in value.values():
                nested_pins(item)
    elif type(value) is list:
        for item in value:
            nested_pins(item)


def active(name):
    return name not in PUBLICATION and (not name.startswith('docs/') or PurePosixPath(name).suffix in CODE)


def review(args):
    started = time.monotonic()
    out = safe(args.output)
    need(not out.exists() and out.parent.is_dir() and not out.is_relative_to(REPO)
         and not out.is_relative_to(CANDIDATE) and not out.is_relative_to(OWNER), 'fresh external review output required')
    process_path = CAPTURE.with_suffix('.process.json')
    need(sha(process_path) == args.process_sha256, 'root actual production process SHA differs')
    config = read(CONFIG)
    need(sha(CONFIG) == CONFIG_SHA and config['output'] == str(CANDIDATE), 'actual config9451 differs')
    producer = pin(config['producer'])
    need(config['producer']['sha256'] == 'e891ada650b9c5629619344fc4e378da5009c11e9bbe7871de1b3f1876087f47', 'producer e891 differs')
    raw = capture(process_path, CAPTURE.with_suffix('.stdout'), CAPTURE.with_suffix('.stderr'),
                  [str(PYTHON), '-IB', str(producer), 'produce', str(CONFIG), CONFIG_SHA])
    members_path = CANDIDATE / 'members.json'
    need(sha(members_path) == args.members_sha256, 'root actual completed members SHA differs')
    members = read(members_path)['files']
    need(namespace(CANDIDATE) == set(members) | {'members.json'}
         and all('/' not in name for name in members) and 'failure.json' not in members,
         'completed candidate exact flat regular namespace differs')
    mapped(CANDIDATE, members)
    need((CANDIDATE / 'actual-inputs.json').read_bytes() == CONFIG.read_bytes()
         and read(CANDIDATE / 'producer-source.json') == config['producer'], 'candidate original config/producer differs')
    result = read(CANDIDATE / 'result.json')
    qpath = pin(result['candidate_qualification'])
    cold_path = pin(result['cold_admission'])
    need(qpath == CANDIDATE / 'candidate-qualification.json' and sha(qpath) == args.qualification_sha256
         and cold_path == CANDIDATE / 'final-q-cold-admission.json'
         and result['schema'] == 'ariadna-e47-derived-selection-candidate-result-v1'
         and result['candidate_validated'] is True
         and result['canonical_retention_performed'] is result['canonical_retention_authorized'] is False
         and all(result[key] == 0 for key in ('native_collections', 'trajectory_arc_dispatches_by_producer', 'claims_consumed', 'canonical_writes')),
         'actual candidate/result/final-Q identity differs')
    before_path = CANDIDATE / 'before.json'
    before = read(before_path)
    expected_labels = {'after-historical', 'after-inherited-receipt', 'after-complete-scope',
                       'after-parent-owner', 'after-parent-check', 'after-seed-and-selection',
                       'after-final-receipt', 'after-genuine-preparation', 'before-candidate-write'}
    snapshots = {name for name in members if name.startswith('custody-')}
    need(snapshots == {'custody-' + label + '.json' for label in expected_labels}, 'complete ordered custody checkpoint set differs')
    for name in snapshots:
        need((CANDIDATE / name).read_bytes() == before_path.read_bytes(), 'exact checkpoint bytes differ ' + name)
    historical, fresh = config['historical'], config['fresh']
    nested_pins(config)
    for key in ('original_full_native_lifecycle_custody', 'held_dependency_pins', 'retainer_capture',
                'pure_control_receipts', 'fresh_input_pins'):
        nested_pins(before[key])
    for key in ('producer', 'producer_review', 'document_review', 'pure_control_source',
                'historical_q', 'retainer', 'retainer_configuration'):
        pin(before[key])
    need(before['head'] == HEAD and before['status_hex'] == '' and before['planned_canonical_q_absent'] is True,
         'actual prepublication current head/clean/absence scope differs')
    counts['candidate_files'] = len(members) + 1
    counts['custody_checkpoints'] = len(snapshots)
    q = read(qpath)
    oldq = read(pin(historical['qualification']))
    need(historical['qualification']['sha256'] == '8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40', 'historical Q0465 differs')
    source = REPO / 'src/space_nav/research_e47/native_entry.py'
    tree = ast.parse(source.read_bytes())
    flags = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'FLAGS' for t in n.targets))
    inherited_keys = ('standing_user_authorization', 'source_review', 'terminal_bridge',
                      'controlled_evidence', 'controlled_audit', 'dynamic_controlled_evidence',
                      'dynamic_controlled_audit', 'test_evidence', 'qualified_worktree_snapshot', 'lifecycle_proof')
    expected = {'schema': 'ariadna-e47-continuous-qualification-v1', **before['inventory'],
                **dict.fromkeys(flags, True), **{key: oldq[key] for key in inherited_keys},
                'initial_action': 'model-validation', 'proposal': fresh['starting_plan'],
                'proposal_input': fresh['seed'],
                'lineage': {'parent_run': fresh['parent_run'], **{key: fresh[key] for key in ('prefix', 'seed', 'seed_review')}},
                'derived_selection_provenance': desc(CANDIDATE / 'derived-provenance.json'),
                'qualification_only': True, 'retained_executed': False, 'physical_validation': False, 'target_closure': False}
    if 'latest_user_authorization' in oldq:
        expected['latest_user_authorization'] = oldq['latest_user_authorization']
    need(q == expected and digest(q) == args.qualification_sha256
         and args.qualification_sha256 != historical['qualification']['sha256'], 'independent exact final Q assembly differs')
    provenance = read(CANDIDATE / 'derived-provenance.json')
    expected_provenance = {
        'schema': 'ariadna-e47-derived-selection-provenance-v1',
        'scope': 'unchanged184-open-unresolved-model-validation',
        'producer': config['producer'], 'producer_review': config['producer_review'],
        'actual_inputs': desc(CANDIDATE / 'actual-inputs.json'),
        'historical_qualification': historical['qualification'],
        'historical_published_head': historical['published_head'],
        'historical_verification': desc(CANDIDATE / 'historical-verification.json'),
        'historical_test_evidence': oldq['test_evidence'],
        'historical_qualified_worktree_snapshot': oldq['qualified_worktree_snapshot'],
        'inherited_inventory': before['inventory'], 'unchanged_scope': desc(CANDIDATE / 'unchanged-scope.json'),
        'fresh': fresh, 'selection': config['selection'], 'initial': desc(CANDIDATE / 'initial.json'),
        'before': desc(before_path), 'old_full_relabelled_as_current': False,
        'native_collection_repeated': False, 'parent_claim_transferred': False,
        'scientific_selection_execution_authorized': False,
    }
    need(provenance == expected_provenance, 'exact inherited-versus-fresh provenance differs')
    need(all(oldq[key] == value for key, value in before['inventory'].items()), 'inherited exact inventory differs')
    inventory = before['inventory']
    sources = inventory['inputs']['sources']
    need(len(sources) == 184 and digest(sources) == SOURCE_SHA, 'source184/a2db differs')
    need({p.relative_to(REPO).as_posix() for p in (REPO / 'src/space_nav').rglob('*.py')} == set(sources), 'current source path set differs')
    mapped(REPO, sources)
    mapped(REPO, inventory['retained_inputs_sha256'])
    mapped(PYTHON.parent.parent, inventory['installed_source_binary_sha256'])
    mapped(REPO, inventory['collector_source_sha256'])
    mapped(REPO, inventory['dynamic_collector_source_sha256'])
    runtime = inventory['inputs']['runtime']
    need(sha(PYTHON) == runtime['python_sha256']
         and runtime['id'] == f'CPython {platform.python_version()} ({sys.platform}; {platform.machine()})',
         'current qualified Python identity differs')
    for item in runtime['packages'].values():
        need(type(item['build']) is str and Path(item['build']).name == item['build'], 'runtime Conda build differs')
        need(sha(PYTHON.parent.parent / 'conda-meta' / (item['build'] + '.json')) == item['sha256'], 'runtime exact Conda record differs')
    full = Path(historical['full_root'])
    full_before, full_after, full_result = (read(full / name) for name in ('before.json', 'after.json', 'result.json'))
    need((full / 'before.json').read_bytes() == (full / 'after.json').read_bytes()
         and full_before == full_after and full_result['raw_wait_status'] == full_result['exit_code'] == 0
         and full_result['frozen_checkout'] is True, 'actual historical frozen Full04 raw success differs')
    test_evidence = read(pin(q['test_evidence']))
    need(test_evidence['full_result'] == full_result and test_evidence['frozen_base_head'] == full_before['head']
         and test_evidence['same_pytest_generation'] is True
         and read(pin(q['qualified_worktree_snapshot'])) == full_before, 'extra suite/snapshot fields differ from original actual full')
    for side in ('stdout', 'stderr'):
        need(sha(full / ('make.' + side)) == full_result['log_sha256'][side], 'historical raw Make stream differs')
    summaries = re.findall(r'^\d+ passed[^\n]* in \d+(?:\.\d+)?s(?: \([^\n]+\))?$', (full / 'make.stdout').read_text(), re.MULTILINE)
    need(len(summaries) == 2, 'historical portable/live summary count differs')
    for summary, lane in zip(summaries, ('portable', 'live'), strict=True):
        recorded = test_evidence[lane]
        for key, phrase in (('passed', 'passed'), ('skipped', 'skipped'), ('deselected', 'deselected'), ('xfailed', 'xfailed')):
            match = re.search(r'(\d+) ' + phrase, summary)
            need(recorded[key] == (int(match[1]) if match else 0), 'historical actual suite count differs ' + lane + '/' + key)
    native_parts = []
    for key in ('controlled_evidence', 'dynamic_controlled_evidence'):
        need(q[key] == oldq[key], 'inherited native archive descriptor differs')
        for item in q[key]['parts']:
            path = pin({'path': item['path'], 'sha256': item['sha256']})
            need(path.stat().st_size == item['bytes'], 'native part byte size differs')
            native_parts.append(desc(path))
    counts['native_parts'] = len(native_parts)
    retainer = historical['retainer_capture']
    capture(pin(retainer['process']), pin(retainer['stdout']), pin(retainer['stderr']),
            [str(PYTHON), '-IB', historical['retainer']['path'], historical['retainer_configuration']['path']])
    retainer_stdout = read(pin(retainer['stdout']), canonical=False)
    need(retainer_stdout['sha256'] == historical['qualification']['sha256'], 'actual root retainer Q binding differs')
    historical_raw = capture(CANDIDATE / 'historical-worker.process.json', CANDIDATE / 'historical-worker.stdout',
                             CANDIDATE / 'historical-worker.stderr',
                             [str(PYTHON), '-IB', str(producer), 'historical-worker', str(CONFIG), CONFIG_SHA])
    historical_verdict = read(CANDIDATE / 'historical-verification.json')
    need(historical_verdict['passed'] is True and historical_verdict['original_result'] == desc(full / 'result.json')
         and historical_verdict['original_before'] == desc(full / 'before.json')
         and historical_verdict['original_after'] == desc(full / 'after.json')
         and historical_verdict['old_snapshot_relabelled_as_current'] is False
         and historical_verdict['scientific_imports'] == [], 'actual isolated historical replay binding differs')
    scope = read(CANDIDATE / 'unchanged-scope.json')
    need(scope['document_changes'] == config['document_changes'] and scope['active_inputs_unchanged'] is True
         and scope['whole_checkout_frozen_asserted'] is False, 'current-versus-historical scope declaration differs')
    expected_current = dict(full_before['files'])
    doc_review = read(pin(config['document_review']))
    need(doc_review['schema'] == 'ariadna-e47-derived-document-changes-review-v1'
         and doc_review['reviewed'] is doc_review['passed'] is doc_review['no_preexisting_data_or_retained_evidence_changed'] is True
         and doc_review['document_changes_sha256'] == digest(config['document_changes'])
         and doc_review['source_full_before'] == desc(full / 'before.json'), 'actual b1bf document review map binding differs')
    for name, change in config['document_changes'].items():
        need(change['previous'] == expected_current.get(name), 'declared previous historical bytes differ')
        if name in full_before['files']:
            need(change['current'] is not None and name in doc_review['publication_markdown_paths']
                 and not active(name) and name.endswith('.md'), 'preexisting executable/data/evidence was changed')
        if change['current'] is None:
            expected_current.pop(name, None)
        else:
            expected_current[name] = change['current']
        if active(name):
            path = pin(change['source'])
            need(change['role'] == 'inert-evidence-copy' and name not in full_before['files']
                 and change['current'] == {'bytes': path.stat().st_size, 'sha256': sha(path)}, 'inert source-bound addition differs')
    need(scope['historical_files'] == len(full_before['files']) and scope['current_files'] == len(expected_current), 'whole scope file counts differ')
    git_env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    def git(*argv):
        return subprocess.check_output(['/usr/bin/git', '-C', str(REPO), *argv], env=git_env)
    names = {os.fsdecode(n) for n in git('ls-files', '-z', '--cached', '--others', '--exclude-standard').split(b'\0') if n}
    need(names == set(expected_current) and git('rev-parse', 'HEAD').decode().strip() == before['head']
         and git('status', '--porcelain=v1', '--untracked-files=all') == b'', 'current pre-retention repo namespace/head/status differs')
    mapped(REPO, expected_current)
    current_active = {name: expected_current[name] for name in names if active(name)}
    need(current_active == before['active_files'], 'entire current active executable/test/config closure differs')
    counts.update(current_files=len(names), current_active_files=len(current_active), document_changes=len(config['document_changes']))
    counts['historical_active_files_unchanged'] = sum(active(name) for name in full_before['files'])
    prefix, accepted_seed, seed_review, plan = (read(pin(fresh[key])) for key in ('prefix', 'seed', 'seed_review', 'starting_plan'))
    initial = read(CANDIDATE / 'initial.json')
    counter = read(pin(fresh['countersign']))
    need(counter['checked_prefix_sha256'] == digest(prefix) and counter['accepted_state_sha256'] == digest(prefix['last_state'])
         and counter['parent_custody_sha256'] == digest(before['parent_custody'])
         and prefix['last_state_sha256'] == digest(prefix['last_state']), 'genuine accepted parent prefix/state/custody binding differs')
    need(initial['model'] == accepted_seed['model'] == prefix['last_state']['model']
         and initial['model']['kind'] == 'coordinate-invalidated' and initial['model']['admitted'] is False
         and initial['model']['validation_required'] is True
         and initial['center_hex'] == accepted_seed['center_hex'] == prefix['last_state']['center_hex']
         and accepted_seed['provenance']['parent_check'] == fresh['parent_check']
         and accepted_seed['provenance']['independent_saved_countersign'] == fresh['countersign'], 'fresh accepted center/invalidated model/seed provenance differs')
    actual_all7 = read(pin({'path': str(ALL7_REVIEW), 'sha256': ALL7_REVIEW_SHA}))
    need(actual_all7['passed'] is True and actual_all7['starting_plan_sha256'] == fresh['starting_plan']['sha256']
         and actual_all7['initial_state_sha256'] == digest(initial), 'independent actual all7 review binding differs')
    need(plan['axes'] == list(range(7)) and plan['purpose'] == 'model-validation' and plan['refusal'] is None
         and plan['admitted'] is True and plan['state_sha256'] == digest(initial)
         and plan['model_sha256'] == digest(initial['model'])
         and all(plan[key] == initial[key] for key in ('center_hex', 'radius_hex', 't2', 't3'))
         and all(plan[key] == config['selection'][key] for key in ('axes', 'rationale', 'cheaper_scope_inadequacy')),
         'actual all7 model-validation plan differs')
    parent = Path(fresh['parent_run'])
    parent_map = before['parent_custody']['files']
    need(namespace(parent) == set(parent_map), 'exact current original parent namespace differs')
    mapped(parent, parent_map)
    counts['parent_files'] = len(parent_map)
    outer_map_path = pin(counter['outer_scientific_owner']['owner_files'])
    outer_map = read(outer_map_path)
    need(len(outer_map) == 64 and digest(outer_map) == '652f37462be2bfcdd38036f51e6cddd71a66b46a128398a3b15a821c7d875a4d'
         and namespace(OWNER, excluded=(parent, OWNER / 'parent-check-01')) == set(outer_map), 'original exact64 outer-owner namespace differs')
    mapped(OWNER, outer_map)
    nested_pins(counter['outer_scientific_owner'])
    counts['outer_owner_files'] = len(outer_map)
    current_claims = {str(CLAIMS / name): {'bytes': (CLAIMS / name).stat().st_size, 'sha256': sha(CLAIMS / name)}
                      for name in namespace(CLAIMS)}
    need(current_claims == before['permanent_claims']
         and not (CLAIMS / (args.qualification_sha256 + '-run.claim')).exists()
         and not (CLAIMS / (args.qualification_sha256 + '-audit.claim')).exists(), 'held claims changed or new candidate consumed')
    counts['permanent_claims'] = len(current_claims)
    cold = read(cold_path)
    prepared_path = pin(cold['genuine_prepared_base'])
    prepared = read(prepared_path)
    need(cold['schema'] == 'ariadna-e47-derived-final-q-cold-admission-v1' and cold['passed'] is True
         and cold['qualification_sha256'] == digest(q) and cold['initial_action'] == 'model-validation'
         and cold['selected_plan'] == fresh['starting_plan'] and cold['seed_review'] == fresh['seed_review']
         and cold['actual_readonly_initial_action'] is cold['genuine_preparation_used'] is True
         and cold['before'] == desc(before_path) and cold['after'] == desc(CANDIDATE / 'custody-before-candidate-write.json')
         and cold['retained_execution_authorized'] is False
         and all(cold[key] == 0 for key in ('trajectory_arc_dispatches_by_producer', 'claims_consumed', 'canonical_writes')),
         'actual final-hash common-action admission evidence differs')
    need(prepared['manifest']['qualification_sha256'] == digest(q)
         and prepared['manifest']['head'] == before['head']
         and {key: prepared['manifest'][key] for key in ('sources', 'runtime')} == q['inputs']
         and not (CANDIDATE / 'final-q-readonly').exists(), 'genuine final-hash prepared manifest or readonly absence differs')
    # Explicitly rehash all64 extras again; science.audit itself does not bind
    # their entire namespace. Other large operands use exact hash+stat custody.
    for name, expected_sha in outer_map.items():
        need(sha(OWNER / name, fresh=True) == expected_sha, 'final outer-owner byte changed')
    for name, item in list(operands.items()):
        st = Path(name).stat()
        need([st.st_size, st.st_mtime_ns, st.st_ino] == item['stat'], 'final operand identity changed ' + name)
    need(sha(CONFIG, fresh=True) == CONFIG_SHA and sha(qpath, fresh=True) == args.qualification_sha256
         and sha(members_path, fresh=True) == args.members_sha256, 'final critical original pins changed')
    need(config['intended_qualification_relative'] == 'docs/adr/experiments/0466-qualification.json'
         and not (REPO / config['intended_qualification_relative']).exists(), 'canonical retention has already occurred')
    report = {'schema': 'ariadna-e47-actual-derived-q-independent-custody-review-v1', 'passed': True,
              'candidate_qualification': desc(qpath), 'candidate_members': desc(members_path),
              'original_config': desc(CONFIG), 'producer': config['producer'], 'producer_review': config['producer_review'],
              'raw_capture': {key: desc(CAPTURE.with_suffix(suffix)) for key, suffix in (('process', '.process.json'), ('stdout', '.stdout'), ('stderr', '.stderr'))},
              'counts': counts, 'source_sha256': SOURCE_SHA, 'pre_retention_head': before['head'],
              'fresh_initial_state_sha256': digest(initial), 'fresh_accepted_state_sha256': digest(prefix['last_state']),
              'fresh_seed': fresh['seed'], 'fresh_starting_plan': fresh['starting_plan'],
              'final_q_cold_admission': desc(cold_path), 'genuine_prepared_base': desc(prepared_path),
              'scientific_imports_recorded_by_producer': cold['scientific_imports'],
              'original_outer_owner_map': desc(outer_map_path), 'all64_outer_owner_bytes_rehashed': True,
              'inherited_test_evidence': q['test_evidence'], 'inherited_qualified_snapshot': q['qualified_worktree_snapshot'],
              'native_parts': native_parts, 'historical_replay_resources': historical_raw,
              'actual_producer_resources': raw, 'new_candidate_claim_absent': True,
              'limits': ['Stdlib authentication of actual successful pinned source/process/bytes and recorded common-action admission; no expensive maintained API/admission/native replay was repeated.',
                         'Genuine preparation imports and SPICE resource queries are real work; saved-only/import-free claims are not applied to that producer stage. SPICE query count remains unavailable; trajectory dispatch is not inferred from CPU.',
                         'Historical full/suite/native/lifecycle evidence remains explicitly historical; complete post-retention tree is not equated to its frozen full snapshot.',
                         'No scope/rank/derivative/closure/scientific-success claim follows merely from the selected all7 plan; actual future measurements remain required.',
                         'Review does not retain/publish Q, pass future hosted CI/preflight, consume a claim or authorize resumption/native launch. Durable absolute dependencies remain at their original paths.'],
              'actions': {'project_imports': 0, 'project_api_reruns': 0, 'tests': 0, 'native_calls': 0,
                          'scientific_dispatches': 0, 'claims_written': 0, 'canonical_writes': 0},
              'elapsed_monotonic_s': time.monotonic() - started}
    out.mkdir()
    for name, value in (('report.json', report), ('operands.json', operands), ('inputs.json', vars(args) | {'output': str(out)})):
        with (out / name).open('xb') as stream:
            stream.write(encode(value))
    print(json.dumps({'report': {'path': str(out / 'report.json'), 'sha256': digest(report)},
                      'counts': counts, 'elapsed_monotonic_s': report['elapsed_monotonic_s']}, sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--process-sha256', required=True)
    parser.add_argument('--qualification-sha256', required=True)
    parser.add_argument('--members-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    arguments = parser.parse_args()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, 'pinned isolated -IB required')
    for value in (arguments.process_sha256, arguments.qualification_sha256, arguments.members_sha256):
        need(re.fullmatch('[0-9a-f]{64}', value) is not None, 'actual completed root SHA required')
    review(arguments)

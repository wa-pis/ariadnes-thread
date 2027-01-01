"""Finite saved-byte retention/doc review; no project imports or producer execution."""
import ast
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import time

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
R = Path('/Users/agrudin/dev/my/ariadna')
F = B / 'numerical-ci-qualification-20261231-06'
P = B / 'full06-continuation-retention-preparation-01'
A = B / 'full06-continuation-retention-actual-01'
D = B / 'full06-postfull-doc-accuracy-proposal-01'
BASE = R / 'docs/adr/experiments/0467-qualification'
OUT = Path(__file__).absolute().parent
checks = []
inputs = {}


def check(value, label):
    if not value:
        raise AssertionError(label)
    checks.append(label)


def regular(path):
    check(path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents))
          and stat.S_ISREG(path.lstat().st_mode), 'regular unlinked: ' + str(path))


def sha(path):
    regular(path)
    check(not path.is_relative_to(BASE) or path == BASE / 'members.json', 'no base payload read: ' + str(path))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'sha256': sha(path)}


def read(path):
    inputs[str(path)] = desc(path)
    return json.loads(path.read_bytes())


def pin(value):
    path = Path(value['path'])
    check(desc(path) == value, 'saved descriptor: ' + str(path))
    inputs[str(path)] = value
    return path


def capture(prefix):
    raw = read(Path(str(prefix) + '.process.json'))
    check(type(raw['raw_wait_status']) is int and raw['raw_wait_status'] == 0
          and type(raw['returncode']) is int and raw['returncode'] == 0, 'actual natural raw0: ' + str(prefix))
    streams = {}
    for key in ('stdout', 'stderr'):
        path = Path(str(prefix) + '.' + key)
        check(sha(path) == raw[key + '_sha256'], 'actual raw stream: ' + str(path))
        inputs[str(path)] = desc(path)
        streams[key] = path.read_bytes()
    check(streams['stderr'] == b'', 'actual empty stderr: ' + str(prefix))
    return raw, streams['stdout']


copy_raw, copy_stdout = capture(B / 'full06-continuation-retention-copy-01')
result = read(A / 'result.json')
check(json.loads(copy_stdout) == result and result['copy_completed'] is True, 'actual copy stdout equals saved result')
check(result['file_count'] == 224 and result['total_bytes'] == 1868753, 'actual224 files/1868753B')
mapping = read(pin(result['retention_map']))
check(result['retention_map']['sha256'] == '6e3b95b04b6ca084a16e22ce9ce2b6e43421d34852d0e8686e977fc739c3edd1', 'actual map exact root pin')
check(mapping['file_count'] == 224 and mapping['total_bytes'] == 1868753
      and mapping['qualification_or_execution_authority'] is False
      and mapping['original_descriptor_paths_rebased'] is False, 'actual map scope/authority')
config_path = B / 'full06-continuation-retention-actual-config-01.json'
check(sha(config_path) == '38a37779062f342f7c2292c2744efd3da47023920abc8b2217cbf8754d687e60', 'actual root config exact38a377')
config = read(config_path)
check(copy_raw['argv'] == ['/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12', '-IB', str(P / 'retain.py'),
      '--config', str(config_path), '--config-sha256', sha(config_path), '--output', str(A), '--copy'], 'actual reviewed copy argv')
check(pin(config['retention_source']) == P / 'retain.py'
      and config['retention_source']['sha256'] == 'ae0a445ceae8f4774aec301076f45b6993ead8ae9603911a1d1f1fcb82f314c4', 'same reviewed retainer source')
plan = read(pin(config['copy_plan']))
check(config['copy_plan']['sha256'] == '9592a8ac61b384c292881cd0f42912bdc6c60f2140becf485383c71fcd5d7baf', 'same exact218 plan')
check(config['root_freeze_released_after_successful_base_retainer'] is True, 'root actual release flag filled')
expected = list(plan['members'])
cont, ops = plan['canonical_roots']
for name in ('retain.py', 'copy-plan.json'):
    source = P / name
    expected.append({'source': desc(source), 'bytes': source.stat().st_size, 'target': cont + '/retention/' + name,
                     'role': 'inert-source-copy' if source.suffix == '.py' else 'preparation-evidence'})
expected.append({'source': desc(config_path), 'bytes': config_path.stat().st_size,
                 'target': cont + '/retention/config.actual.json', 'role': 'actual-root-bindings'})
for key, suffix in (('process', 'process.json'), ('stdout', 'stdout'), ('stderr', 'stderr')):
    source = pin(config['extra_actor_capture'][key])
    expected.append({'source': desc(source), 'bytes': source.stat().st_size,
                     'target': ops + '/extra-power-start/assertion.' + suffix, 'role': 'actual-terminal-evidence'})
check(mapping['members'] == expected, 'all ordered224 rows equal original218 plus exact6 additions')
check(len({r['target'] for r in expected}) == len({r['source']['path'] for r in expected}) == 224, 'all actual sources and destinations unique')
for row in expected:
    source = pin(row['source'])
    target = R / row['target']
    check(source.is_relative_to(B) and source.stat().st_size == row['bytes'] < 2_000_000, 'actual small source size: ' + str(source))
    check(any(target.is_relative_to(R / root) for root in (cont, ops)), 'actual target inside new selected root: ' + str(target))
    check(sha(target) == row['source']['sha256'] and target.stat().st_size == row['bytes'], 'actual identical retained copy: ' + str(target))
check(sum(r['bytes'] for r in expected) == 1868753, 'actual exact copied byte sum')
prior_map = read(pin(plan['existing_canonical_packet']))
check(not {r['target'] for r in expected} & {r['retained'] for r in prior_map['members']}, 'no old canonical packet destinations overwritten')

base_q_path = pin(config['base_qualification'])
check(base_q_path == R / 'docs/adr/experiments/0467-base-qualification.json'
      and config['base_qualification']['sha256'] == '3fd4bc47b1758ee54f10754901e14ba878acb44d8a2b42d6b38e9476a9efd6b7', 'actual base Q0467 hash')
q = read(base_q_path)
check(q['qualification_only'] is True and q['initial_action'] == 'frozen-proposal'
      and q['retained_executed'] is q['physical_validation'] is q['target_closure'] is False, 'base qualification only; no derived/science completion')
check(len(q['inputs']['sources']) == 184 and hashlib.sha256((json.dumps(q['inputs']['sources'],sort_keys=True,indent=2)+'\n').encode()).hexdigest()
      == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de', 'base exact184 source fingerprint')
members_path = pin(config['base_members'])
check(members_path == BASE / 'members.json' and config['base_members']['sha256'] ==
      '3d71ad45ede4ac8036894900b93c60d2d52f5dae76c817665374cf2775ed67b7', 'actual base members exact3d71')
base_members = read(members_path)
check(base_members['schema'] == 'ariadna-e47-qualification-retention-members-v1' and len(base_members['files']) == 241, '241 genuine base manifest entries')
logical_bytes = 0
for name, value in base_members['files'].items():
    relative = PurePosixPath(name)
    check(not relative.is_absolute() and '..' not in relative.parts and str(relative) == name, 'exact base member name: ' + name)
    path = BASE / name
    regular(path)
    check(path.stat().st_size == value['bytes'], 'base member stat-only size: ' + name)
    check(type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['sha256']), 'base member retained digest form: ' + name)
    logical_bytes += value['bytes']
check(logical_bytes == 1111498393, 'base logical bytes counted1111498393; payloads never read')
rc = read(pin(config['base_retainer_config']))
check(rc['retainer']['sha256'] == 'af36ebbca9e560bb873bed982ffcea9b15f07537c6cd2e9a45a205c8b03f20b0'
      and rc['ready_for_retention'] is True and rc['pending_external_inputs'] == []
      and rc['root_make_exit_and_frozen_verdict_confirmed'] is True, 'genuine ready Full06 final base config')
retainer_source = pin(rc['retainer'])
for value in config['base_retainer_capture'].values():
    pin(value)
base_raw, base_stdout = capture(B / 'postfull-retention-readiness-06/retainer-process')
retained = json.loads(base_stdout)
check(base_raw['argv'] == ['/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12','-IB',str(retainer_source),config['base_retainer_config']['path']], 'actual base-retainer exact argv')
check(retained['qualification'] == str(base_q_path) and retained['sha256'] == config['base_qualification']['sha256']
      and retained['same_generation_native_packages'] is retained['saved_receipt_replayed'] is True
      and retained['scientific_imports'] == retained['claims_consumed'] == 0
      and retained['native_recollected'] is retained['retained_mission_dispatch'] is False, 'actual saved-only base-retainer success')
check(abs(base_raw['elapsed_s'] - 575.620968792) < 1e-8 and base_raw['cpu_s_host_recorder'] == 558.717343, 'actual base-retainer wall/CPU matches documents')
retainer_text = retainer_source.read_text()
check(retainer_text.index('    frozen(repo, before)\n') < retainer_text.index('    output.mkdir()\n'), 'pinned base last frozen gate precedes first output mkdir')
verdict = read(pin(rc['owner_verdict']))
check(verdict['passed'] is verdict['same_pytest_generation'] is verdict['permanent_claims_unchanged'] is True
      and verdict['scientific_imports'] == [] and verdict['claims_consumed'] == 0, 'actual maintained same-generation audit scope')
check(verdict['make_result'] == read(pin(config['full_result']))
      and verdict['portable']['passed'] == 12896 and verdict['live']['passed'] == 532, 'maintained audit binds genuine Full06 result and summaries')

original = B / 'full06-first-postterminal-handoff-01/local-x-pathspec.nul'
check(sha(original) == '3893fbe8b9fb4954ca121ce1455ca56b0f99d111ac3593ef5a2f499e6826b8a2', 'original777 NUL unchanged')
old = original.read_bytes().split(b'\0')
check(old[-1] == b'' and len(old[:-1]) == len(set(old[:-1])) == 777, 'original777 exact distinct entries')
new_nul = pin(result['local_x_pathspec'])
check(result['local_x_pathspec']['sha256'] == 'dc033cee2abe3a8f2b0efd09b19c9b9971fc779855ba2592e4b4d3926e73b968', 'actual expanded NUL exactdc033')
new = new_nul.read_bytes().split(b'\0')
check(new[-1] == b'' and len(new[:-1]) == len(set(new[:-1])) == result['pathspec_count'] == 1243, 'actual1243 unique final-NUL entries')
old_set = {n.decode() for n in old[:-1]}
expected_paths = old_set - {'docs/adr/experiments/0467-qualification'}
expected_paths |= {'docs/adr/experiments/0467-qualification/' + name for name in base_members['files']}
expected_paths.add('docs/adr/experiments/0467-qualification/members.json')
expected_paths |= {row['target'] for row in expected}
expected_paths.add(str(Path(result['retention_map']['path']).relative_to(R)))
check(config['additional_publication_documents'] == [], 'no undeclared appended document list')
check([n.decode() for n in new[:-1]] == sorted(expected_paths), 'actual stage list exact776+242basefiles+225retainedfiles')
for name in expected_paths:
    check(not any(c in name for c in '*?['), 'no wildcard pathspec: ' + name)
    regular(R / name)
check(result['directory_pathspecs'] == 0 and result['git_staging_or_commit_performed'] is False, 'no directories or staging claimed by retention')

# Only parse the document updater's literal data; never import or call it.
updater = D / 'record-actual-base-q.py'
tree = ast.parse(updater.read_text())
changes = next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == 'changes' for t in n.targets))
whitelist = read(D / 'files-whitelist.json')
doc_delivery = read(D / 'delivery.json')
for row in doc_delivery['members']:
    path = D / row['path']
    check(sha(path) == row['sha256'] and path.stat().st_size == row['bytes'], 'original prose proposal member: ' + row['path'])
for label, expected_argv in (
    ('root-check-01', ['/usr/bin/git','-C',str(R),'apply','--check',str(D/'full06-doc-accuracy.patch')]),
    ('root-apply-01', ['/usr/bin/git','-C',str(R),'apply',str(D/'full06-doc-accuracy.patch')]),
    ('record-actual-base-q-01', ['/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12','-IB',str(updater)])):
    raw, body = capture(D / label)
    check(raw['argv'] == expected_argv, 'actual document command argv: ' + label)
    if label == 'record-actual-base-q-01':
        update_result = json.loads(body)
check(update_result['base_Q'] == config['base_qualification']['sha256'] and update_result['new_science_or_derived_Q_claimed'] is False, 'document update binds actual baseQ/no new science')
before = read(F / 'before.json')
check(set(changes) == {x['path'] for x in whitelist['files']} == set(update_result['updated']) and len(changes) == 5, 'exact five document scope')
patch_text = (D / 'full06-doc-accuracy.patch').read_text()
patch_names = re.findall(r'(?m)^\+\+\+ b/(.+)$', patch_text)
check(set(patch_names) == set(changes) and len(patch_names) == 5, 'actual proposal patch only exact five documents')
doc_pins = {}
for row in whitelist['files']:
    name = row['path']
    path = R / name
    final = path.read_text()
    check(sha(path) == update_result['updated'][name], 'actual five-document final hash: ' + name)
    proposed = final
    for old_text, new_text in reversed(changes[name]):
        check(proposed.count(new_text) == 1, 'unique literal actual base-update text: ' + name)
        proposed = proposed.replace(new_text, old_text)
    check(hashlib.sha256(proposed.encode()).hexdigest() == row['proposed_sha256'], 'reverse actual base update equals exact proposed document: ' + name)
    check(before['files'][name]['sha256'] == row['before_sha256'], 'proposed old document exact frozen Full06 input: ' + name)
    doc_pins[name] = desc(path)
check(len((R / 'CURRENT_STATE.md').read_text().splitlines()) < 60, 'CURRENT_STATE under60 lines')
tasks = (R / 'openspec/changes/refine-physical-trajectory/tasks.md').read_text()
check('- [ ] E47.7h:' in tasks and '- [x] E47.7h:' not in tasks, 'E47.7h remains open')
check(all(token in tasks for token in ('12896 portable', '532 live', 'Derived all-seven qualification', 'remain pending')), 'task retains actual passes and pending scientific gates')
for name in ('CURRENT_STATE.md','docs/adr/0467-partition-portable-ci-with-an-exact-union.md','docs/adr/0468-preserve-independent-test-archives-with-cow.md'):
    text = (R / name).read_text()
    check('3fd4bc47' in text and 'Full05' in text and 'remain' in text, 'actual base/historical failed05/pending scope preserved: ' + name)
check('sole cause' in (R / 'docs/adr/0468-preserve-independent-test-archives-with-cow.md').read_text(), 'no sole disk-consumption cause inferred')

# A narrow current index check; do not compare the changed post-retention tree to before.
check(sha(R / '.git/index') == before['index_sha256'], 'physical index unchanged; no staging since full')
done = subprocess.run(['git','-C',str(R),'diff','--cached','--name-only','-z'], capture_output=True,
                      check=False, env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'))
check(done.returncode == 0 and done.stdout == done.stderr == b'', 'actual cached diff empty with OPTIONAL_LOCKS0')
with (OUT / 'cached-diff.json').open('x') as stream:
    stream.write(json.dumps({'argv':['git','-C',str(R),'diff','--cached','--name-only','-z'], 'returncode':done.returncode,
        'stdout_hex':done.stdout.hex(),'stderr_hex':done.stderr.hex(),'GIT_OPTIONAL_LOCKS':'0'},sort_keys=True,indent=2)+'\n')
for path, value in list(inputs.items()):
    check(sha(Path(path)) == value['sha256'], 'reviewed saved input stable: ' + path)
report = {
    'schema':'ariadna-full06-continuation-retention-actual-independent-review-v1',
    'review_passed':True,'verdict':'ACTUAL_SELECTED_RETENTION_AND_FIVE_DOCUMENT_ACCURACY_PASS',
    'source':desc(Path(__file__).absolute()),'input_pins':inputs,'checks':len(checks),
    'actual_copy':{'raw':desc(B/'full06-continuation-retention-copy-01.process.json'),'result':desc(A/'result.json'),
        'retention_map':result['retention_map'],'files':224,'bytes':1868753,'all_source_destination_bytes_equal':True},
    'base_Q':config['base_qualification'],'base_members':config['base_members'],
    'base_manifest_stat_only':{'files':241,'logical_bytes':logical_bytes,'payload_bytes_read_or_rehashed':0},
    'stage_pathspec':{'original':desc(original),'original_paths':777,'expanded':result['local_x_pathspec'],
        'expanded_paths':1243,'directories':0,'explicit_exact_set_verified':True,'index_unchanged_and_cached_diff_empty':True},
    'five_document_final_pins':doc_pins,'document_baseQ_update_source':desc(updater),
    'actual_base_retainer':{'raw':config['base_retainer_capture']['process'],'elapsed_s':base_raw['elapsed_s'],
        'cpu_s':base_raw['cpu_s_host_recorder'],'source':rc['retainer'],'saved_only':True},
    'new_derived_Q_or_published_y_or_CI_or_preflight_or_all7_science_claimed':False,
    'limits':['Only224 small copied files and saved raw/source/JSON inputs were hashed;241 base payloads were stat-checked against the actual pinned successful-retainer members manifest, not rehashed.',
        'Root actual successful base-retainer raw and source ordering authenticate the release/last frozen gate; this review did not rerun it or import any project APIs.',
        'Historical pending descriptions in byte-identical retained preparation packets remain historical; current five publication documents record actual base retention and leave derived/publication/hosted-CI/preflight/science gates pending.',
        'Absolute external dependency descriptors remain verbatim; publication, seven real jobs, new preflight and scientific execution remain separate actual gates.'],
    'actions':{'project_imports':0,'retention_or_producer_mains':0,'native_scientific_launches':0,
        'canonical_writes':0,'index_writes':0,'claims_writes':0,'archive_payload_reads':0}}
with (OUT/'report.json').open('x') as stream:
    stream.write(json.dumps(report,sort_keys=True,indent=2)+'\n')
with (OUT/'checks.json').open('x') as stream:
    stream.write(json.dumps(checks,indent=2)+'\n')
print(json.dumps({'report':desc(OUT/'report.json'),'review_passed':True,'checks':len(checks),
    'copied_files':224,'copied_bytes':1868753,'base_payload_bytes_read':0,'canonical_writes':0},sort_keys=True))

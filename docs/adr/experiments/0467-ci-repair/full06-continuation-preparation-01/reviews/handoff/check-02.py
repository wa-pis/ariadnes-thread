"""Bounded stdlib source/consistency check; no handoff command is executed."""
import ast
import hashlib
import json
from pathlib import Path

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
F = B / 'numerical-ci-qualification-20261231-06'
H = B / 'full06-first-postterminal-handoff-01'
S = B / 'full06-support-preparation-01/bound-01'
OUT = Path(__file__).parent
PY = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12'
REC = str(B / 'hosted-ci-status-20261230-01/record-command.py')
READY = B / 'postfull-retention-readiness-06'
checks = []


def need(condition, label):
    if not condition:
        raise ValueError(label)
    checks.append(label)


def sha(path):
    if not path.is_file() or any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('nonregular operand: ' + str(path))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'sha256': sha(path)}


def read(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def pin(item):
    path = Path(item['path'])
    need(sha(path) == item['sha256'] and ('bytes' not in item or path.stat().st_size == item['bytes']), 'exact pin: ' + str(path))
    return path


checkpoint_path = B / 'full06-continuation-preparation-checkpoint-02.json'
need(sha(checkpoint_path) == 'ee5576ed46047ad05105a716f6412dcb2571b7a058c0b1244a9fd55f54ad4589', 'checkpoint02 fixed pin')
need(sha(H / 'commands-02.json') == '32e522a21c4c0556946cd2394fae56aa6d3be091a8ff84351148aafefa9f4064', 'handoff commands02 fixed pin')
need(sha(H / 'delivery-02.json') == '7f9c4471f6662cf3af2d98e755692294d73ecd71dbb53f2a41f79a0fbeeb5608', 'handoff delivery02 fixed pin')
c, h, delivery = read(checkpoint_path), read(H / 'commands-02.json'), read(H / 'delivery-02.json')
for item in delivery.values():
    if type(item) is dict and {'path', 'sha256'} <= set(item):
        pin(item)
members = read(H / 'members-02.json')
need(members['file_count'] == len(members['members']) == 4, 'four exact handoff members')
for item in members['members']:
    pin(item)
need(members['bytes'] == sum(x['bytes'] for x in members['members']), 'handoff member byte sum')
for item in c['completed_preparations'].values():
    pin(item)
for group in ('sources', 'source_reviews'):
    for item in c[group].values():
        pin(item)
expected_sources = {
    'producer': '718de4c3e999ea93ffe9ac90a255f78f3b9b13fbc10d5f6416b4b28a09895fe5',
    'auditor': 'cbb0b0a932b474cfa623b2edb2b3640891c13c287f467e0d0d9c144c0a2ae25b',
    'materializer': 'a2c54e3162aae1bf3a0e9254d11710502bda3a59aa7314a2b31b4661af5387b8',
    'retainer': '2b3a9aa8313611a6fe1546e3e22f26a7079c42dd0e3e1cbc19562ed3db7d1d17',
}
need({key: value['sha256'] for key, value in c['sources'].items()} == expected_sources, 'four exact reviewed helper identities')
need({key: value['sha256'] for key, value in c['source_reviews'].items()} == {
    'producer': '9250f17844e793375bdde78e5b3e549b49970b40d8a148ad81d459f4f69eeae1',
    'auditor': '454f04400f73d93e7a4f76760f342ceb9504dde0abcee2a4d5c1a1627a4f0a36',
    'leaves': 'd83df00c035fc7cdcd166a401e16a04141e7e948a44c9e9d10f0aba385e0f4d4'}, 'three exact independent source-review identities')
pr = read(Path(c['source_reviews']['producer']['path']))
ar = read(Path(c['source_reviews']['auditor']['path']))
lr = read(Path(c['source_reviews']['leaves']['path']))
need(pr['producer'] == {key: c['sources']['producer'][key] for key in ('path', 'sha256')}
     and pr['scope'] == 'unchanged184-full06-local-accepted-pareto-all7' and pr['reviewed'] is pr['passed'] is True, 'producer review exact source/scope coupling')
need(ar['sources']['auditor'] == {key: c['sources']['auditor'][key] for key in ('path', 'sha256')}
     and ar['source_review_passed'] is True, 'auditor review exact source coupling')
need(all(lr['sources'][name] == {key: c['sources'][name][key] for key in ('path', 'sha256')} for name in ('materializer', 'retainer'))
     and lr['source_review_passed'] is True, 'leaf review exact two-source coupling')
need(all(report['future_actual_inputs_required'] is True and report['canonical_retention_authorized'] is report['physical_execution_authorized'] is False
         for report in (pr, ar, lr)), 'source reviews grant no retention/science authority')
for path, digest in h['sources'].items():
    need(sha(Path(path)) == digest, 'handoff source pin: ' + path)
before = read(pin(h['frozen_before']))
intent = read(pin(h['intent']))
need(h['frozen_before'] == {'path': str(F / 'before.json'), 'bytes': 8900799, 'sha256': '36761fcfb62ed1c14701faa709d1ebabb27a96ce93bbafebf649e97abaf9de6f'}, 'actual frozen-before3676 identity')
need(h['intent'] == c['intent'] and h['intent']['sha256'] == '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'
     and intent['output'] == str(F) and intent['mode'] == 'full', 'actual Full06 intent4f901 coupling')
need(before['head'] == h['frozen_head'] == intent['head'] == '0b47656641fd924956f07073c8f34a38424b8657' and len(before['files']) == h['frozen_mapped_file_count'] == 16657, 'frozen head and16657 file-map count')
need(len(before['sources']) == 184 and hashlib.sha256(encode(before['sources'])).hexdigest() == h['source184_sha256'] == intent['source_sha256']
     == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de', 'exact source184/a2db saved mapping')
for name, digest in before['sources'].items():
    need(sha(REPO / name) == digest, 'current held science source: ' + name)
need({p.relative_to(REPO).as_posix() for p in (REPO / 'src/space_nav').rglob('*.py')} == set(before['sources']), 'current184 path-set equality')
need(sha(REPO / '.github/workflows/ci.yml') == before['files']['.github/workflows/ci.yml']['sha256'] == h['workflow_sha256']
     == '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae', 'actual frozen/current workflow425')
status_rows = bytes.fromhex(before['status_hex']).splitlines()
need(len(status_rows) == 775 and {row[:3] for row in status_rows} == {b' M ', b'?? '}, 'exact775 frozen status rows with unambiguous single paths')
frozen_paths = {row[3:].decode('ascii') for row in status_rows}
need(len(frozen_paths) == 775 and all(' -> ' not in name and not name.startswith('"') for name in frozen_paths), 'frozen paths unique/no quoted or rename grammar')
target_paths = {'docs/adr/experiments/0467-base-qualification.json', 'docs/adr/experiments/0467-qualification'}
raw_paths = (H / 'local-x-pathspec.nul').read_bytes()
need(raw_paths.endswith(b'\0'), 'NUL pathspec terminated')
paths = raw_paths[:-1].decode('ascii').split('\0')
need(len(paths) == len(set(paths)) == 777 and set(paths) == frozen_paths | target_paths and not frozen_paths & target_paths, 'exact775+2 future targets equals777 unique pathspec')
need(all(not name.startswith(('/', ':')) and '..' not in Path(name).parts and not any(ch in name for ch in '*?[]') for name in paths), 'literal-safe relative pathspecs/no glob or magic')
need(h['base_targets'] == sorted(target_paths) and h['stage_paths'] == c['local_x_staging_paths'] == 777
     and h['frozen_status_paths'] == 775, 'base targets and staging counts consistent')
need(sum(name.startswith('docs/adr/experiments/0468-ci-storage/') for name in frozen_paths) == h['current_canonical_0468_family_paths'] == 568, '568 frozen0468-ci-storage evidence paths')
retainer_tree = ast.parse(Path(c['sources']['retainer']['path']).read_bytes())
doc_node = next(n.value for n in retainer_tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'DOCS' for t in n.targets))
docs = ast.literal_eval(doc_node)
need(len(docs) == c['retainer_publication_mutable_docs'] == 9 and h['explicit_ninth_mutable_document'] == lr['only_added_publication_document'] in docs, 'exact9 mutable publication docs/sole0468 path')
need(docs <= set(before['files']) and h['explicit_ninth_mutable_document'] in frozen_paths, 'all nine mutable docs have frozen bytes; exact ninth is currently dirty')
need(docs - frozen_paths == {'docs/adr/0466-retain-pareto-pair-and-select-full-response-validation.md', 'openspec/ROADMAP.md'}, 'seven mutable docs dirty now; two existing unchanged docs need explicit addition if later edited')
base_config = str(READY / 'retention-config.final.json')
record = [PY, '-IB', REC]
git = ['/usr/bin/git', '-C', str(REPO)]
rgit = ['/usr/bin/env', 'GIT_OPTIONAL_LOCKS=0', *git]
expected = {
    'terminal_read': ['/bin/cat', str(F / 'result.json'), str(F / 'owner-completion.json'), str(F / 'native-owner-terminal.json')],
    'create_external_directory': ['/bin/mkdir', str(READY)],
    'audit': [*record, str(READY / 'launcher-audit'), PY, '-IB', str(S / 'full-launch.py'), 'audit'],
    'final_config': [*record, str(READY / 'configuration-process'), PY, '-IB', str(F / 'prepare-retention-config.py'), str(S / 'retention-spec.pending.json'), base_config, '--final', '--root-frozen-verdict-confirmed'],
    'final_config_review': ['/bin/cat', base_config],
    'base_retainer': [*record, str(READY / 'retainer-process'), PY, '-IB', str(F / 'retain-e47.py'), base_config],
    'local_x_review': [*rgit, 'diff', '--stat'],
    'local_x_stage': [*git, 'add', '--pathspec-from-file=' + str(H / 'local-x-pathspec.nul'), '--pathspec-file-nul'],
    'local_x_staged_review': [*rgit, 'diff', '--cached', '--name-status'],
    'local_x_commit': [*git, 'commit', '-m', 'Qualify portable CI and fixture storage repair with Full06 evidence'],
    'local_x_verify': [*rgit, 'status', '--porcelain=v1', '--untracked-files=all'],
    'local_x_head': [*rgit, 'rev-parse', 'HEAD'],
}
need(h['commands'] == expected and h['command_order'] == list(expected) and c['handoff_template_commands'] == 12, 'all12 exact typed CLI templates and order')
need(all(type(arg) is str and arg for argv in h['commands'].values() for arg in argv), 'all CLI operands typed nonempty strings')
need(h['readonly_git_environment'] == {'GIT_OPTIONAL_LOCKS': '0'} and all(h['commands'][key][:2] == rgit[:2] for key in ('local_x_review', 'local_x_staged_review', 'local_x_verify', 'local_x_head')), 'all4 read-only Git templates set OPTIONAL_LOCKS0')
prepare = (F / 'prepare-retention-config.py').read_text()
need(all(line in prepare for line in ("parser.add_argument('specification', type=Path)", "parser.add_argument('output', type=Path)", "parser.add_argument('--final', action='store_true')", "parser.add_argument('--root-frozen-verdict-confirmed', action='store_true')")), 'final_config positional SPEC/OUTPUT and two flags match held source')
need(sha(F / 'prepare-retention-config.py') == '17cb15d8999d1d8a37e71efc895d516cfc7f388d14c4b572b3d12ab40b5fcca7'
     and sha(F / 'retain-e47.py') == 'af36ebbca9e560bb873bed982ffcea9b15f07537c6cd2e9a45a205c8b03f20b0', 'held support17cb/base-retaineraf36 identities')
launch = (S / 'full-launch.py').read_text()
need('elif args.command == "audit":\n        audit()' in launch and 'choices=(' in launch, 'launcher audit existing command syntax')
need('assert cold["success"] is True and cold["cleanup_complete"] is True' in launch and 'assert verdict["passed"] is True' in launch, 'launcher audit enforces actual success and cleanup/root verdict')
need("assert before == after and result['frozen_checkout'] is result['success'] is True" in prepare
     and "assert result['exit_code'] == result['raw_wait_status'] == 0" in prepare, 'final config requires genuine frozen raw0 success')
spec = read(S / 'retention-spec.pending.json')
need(spec['full'] == str(F) and spec['dedicated_owner_intent'] == str(F / 'intent.json')
     and spec['owner_verdict'] == str(S / 'commands/root-verdict.stdout'), 'spec Full06 intent/root-verdict paths agree with audit')
retainer = (F / 'retain-e47.py').read_text()
need("parser.add_argument('configuration', type=Path)" in retainer, 'base retainer accepts one actual positional configuration')
need(all(value is None for value in h['future_actual'].values()) and h['future_authority'] is None
     and all(value is None for value in c['future_actuals'].values()), 'all handoff/checkpoint future actual results and authority null')
need(h['executed'] is h['executable_now'] is False and h['no_stage_index_canonical_project_native_claim_or_handoff_command_execution'] is True,
     'handoff explicitly unexecuted/nonexecutable now')
need(h['old_failed_Full05_handoff_will_not_be_executed'] is True and h['old_failed_Full05_outcome'] == {'success': False, 'exit_code': 2, 'raw_wait_status': 512}, 'failed05 explicitly refused; no relabelling')
failed = read(B / 'numerical-ci-qualification-20261231-05/result.json')
need(all(failed[key] == value for key, value in h['old_failed_Full05_outcome'].items()), 'old failed05 stated outcome equals actual retained result')
need(all('numerical-ci-qualification-20261231-05' not in arg and 'full05-first-postterminal-handoff' not in arg for argv in h['commands'].values() for arg in argv), 'no executable template targets oldfailed05')
need('LAST FROZEN CHECK' in h['notes_by_command']['base_retainer'] and 'AFTER retainer freeze release only' in h['notes_by_command']['local_x_review'], 'index/commit steps ordered only after actual last-frozen retainer gate')
need(h['new_current_all7_q_not_issued_by_this_step'] is h['no_push_or_ci_required_for_local_x'] is True, 'localx route remains qualification-only with later all7Q/publication gates')
need(all(sha(Path(item['path'])) == item['sha256'] for item in c['sources'].values()), 'final four helper pins stable')
report = {'schema': 'ariadna-full06-handoff-independent-source-consistency-review-v1', 'source_consistency_passed': True,
          'conditional_source_review_only': True, 'checkpoint': desc(checkpoint_path), 'handoff': desc(H / 'commands-02.json'),
          'delivery': desc(H / 'delivery-02.json'), 'sources': c['sources'], 'source_reviews': c['source_reviews'],
          'counts': {'CLI_templates': 12, 'frozen_dirty_paths': 775, 'future_base_targets': 2, 'exact_staging_pathspec': 777,
                     'source_files': 184, 'publication_mutable_docs': 9, 'checks': len(checks)},
          'mutable_docs_not_currently_dirty': sorted(docs - frozen_paths),
          'preserved_reviewer_attempts': ['01 incorrectly assumed all nine mutable docs were already dirty; actual seven dirty/two unchanged is valid, corrected only in reviewer02 without input/gate changes.'],
          'checks': checks, 'future_actual_inputs_required': True, 'physical_execution_authorized': False,
          'canonical_retention_authorized': False, 'all_handoff_steps_executed_by_review': False,
          'limits': ['Commands are typed templates, not an executor or issued permission. Actual terminal/raw0/owner cleanup/root verdict/final config/last-frozen retainer success remain mandatory.',
                     'Exact777 pathspec covers frozen775 plus two planned base targets; later authorized postfull evidence additions need explicit external list extension and staged-byte review.',
                     'Source184/workflow and listed small source/evidence pins rehashed only; no native payloads, project/runtime APIs, actual CI/Git commands or claims were accessed or executed.',
                     'Localx is qualification-only. Actual derived candidate/auditor/retention/finalpublishedy/same-head seven-job CI/preflight/native ownership remain future separate gates.']}
(OUT / 'report.json').write_text(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + '\n')
print(json.dumps({'report': desc(OUT / 'report.json'), 'checks': len(checks)}, sort_keys=True))

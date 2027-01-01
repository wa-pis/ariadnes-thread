"""Read saved text evidence and lstat exact operands; never execute a CoW helper."""
import ast
import hashlib
import json
import stat
import time
from pathlib import Path

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
P = B / 'full05-closed-fixture-cow-preparation-01'
O = Path(__file__).parent
PY = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12'
REC = B / 'hosted-ci-status-20261230-01/record-command.py'
checks = []
pins = {}


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    checks.append(name)


def desc(path):
    path = Path(path)
    st = path.lstat()
    check('regular:' + str(path), stat.S_ISREG(st.st_mode) and not path.is_symlink())
    data = path.read_bytes()
    value = {'path': str(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    pins[str(path)] = value
    return value


def verify(value):
    check('pin:' + value['path'], desc(value['path']) == {k: value[k] for k in ('path', 'bytes', 'sha256')})


def read(path):
    desc(path)
    return json.loads(Path(path).read_text())


def nested(value):
    if isinstance(value, dict):
        if set(value) >= {'path', 'bytes', 'sha256'}:
            verify(value)
        for item in value.values():
            nested(item)
    elif isinstance(value, list):
        for item in value:
            nested(item)


proposal = read(P / 'cohort-proposal.json')
check('requested proposal', pins[str(P / 'cohort-proposal.json')]['sha256'] == 'b5cf26572f2e9e53de936ca2bbb1715c065b69e1a6ca0650e3e0ad1377864514')
delivery = read(P / 'delivery.json')
check('final delivery', pins[str(P / 'delivery.json')]['sha256'] == '9193811fbe9d35bda80ff67333cbe663351c5a8d5f2777d07f2a7f580a40bb87')
nested(delivery)
members = read(P / 'members.json')
check('62 member unique catalog', len(members['members']) == 62 and len({x['path'] for x in members['members']}) == 62)
check('catalog byte count', sum(x['bytes'] for x in members['members']) == 438370)
for value in members['members']:
    check('catalog scoped path', Path(value['path']) == P / value['relative_path'])
    verify(value)
report = read(P / 'report.json')
nested(report)
context = read(P / 'source-context.json')
nested(context)
pre = read(P / 'hash-preflight.json')
raw = read(P / 'hash-preflight-process.process.json')
check('genuine raw hash process', raw['raw_wait_status'] == 0 and raw['returncode'] == 0 and raw['argv'] == [PY, '-IB', str(P / 'hash-preflight.py')])
for stream in ('stdout', 'stderr'):
    check('raw stream ' + stream, desc(P / ('hash-preflight-process.' + stream))['sha256'] == raw[stream + '_sha256'])
check('hash stderr empty', (P / 'hash-preflight-process.stderr').stat().st_size == 0)
lines = [json.loads(x) for x in (P / 'hash-preflight-process.stdout').read_text().splitlines()]
check('actual 29 ordered payload hashes and final report', lines[:-1] == [{'completed_payloads': i, 'total': 29} for i in range(1, 30)] and lines[-1] == {k: v for k, v in pre.items() if k != 'metadata_cohorts'})
check('raw hashing elapsed', 6 < raw['elapsed_s'] < 8)
rows = read(P / 'current-29-pins.json')['rows']
initial = read(P / 'initial-29-lstat.json')['rows']
check('29 independent full payload records', len(rows) == 29 and len({x['ino'] for x in rows}) == 29)
oldplan = read(B / 'full02-temp-archive-assessment-01/clone-plan-03.json')
root = B / 'numerical-ci-qualification-20261231-05/pytest/pytest-of-agrudin/pytest-0'
check('exact fixed historical suffixes', [x['path'] for x in rows] == [x.replace('numerical-ci-qualification-20261230-02', 'numerical-ci-qualification-20261231-05') for x in oldplan['paths']])
for i, row in enumerate(rows):
    check('saved individual row ' + str(i), read(P / f'payload-{i:02d}-pin.json') == row)
    path = Path(row['path'])
    check('exact closed operand class ' + str(i), path.parent.name == 'repo' and path.name == 'controls.tar.gz' and path.parent.parent.parent == root)
    check('no indirect operand ' + str(i), path.resolve() == path and not any(x.is_symlink() for x in (root, path.parent.parent, path.parent, path)))
    st = path.lstat()
    current = {'dev': st.st_dev, 'ino': st.st_ino, 'size': st.st_size, 'nlink': st.st_nlink, 'ctime_ns': st.st_ctime_ns, 'blocks': st.st_blocks, 'mode': stat.S_IMODE(st.st_mode), 'uid': st.st_uid, 'gid': st.st_gid, 'mtime_ns': st.st_mtime_ns, 'flags': st.st_flags, 'birthtime_ns': round(st.st_birthtime * 1_000_000_000)}
    expected = {**{k: row[k] for k in ('dev', 'ino', 'size', 'nlink', 'ctime_ns', 'blocks', 'birthtime_ns')}, **{k: row['preserved'][k] for k in ('mode', 'uid', 'gid', 'mtime_ns', 'flags')}}
    check('current full lstat held ' + str(i), stat.S_ISREG(st.st_mode) and current == expected and st.st_nlink == 1)
    check('initial identity held ' + str(i), all(initial[i][k] == ({**row, **row['preserved']})[k] for k in initial[i]))
check('payload totals', sum(x['size'] for x in rows) == 16017197640 and {x['size'] for x in rows} == {552317160})
before = read(P / 'protected-before.json')['rows']
after = read(P / 'protected-after.json')
check('215 protected exact before/after', len(before) == 215 and after['exactly_equal_before'] and after['rows'] == before)
for value in before:
    verify(value)
full = B / 'numerical-ci-qualification-20261231-05'
completion = read(full / 'owner-completion.json')
result = read(full / 'result.json')
terminal = read(full / 'native-owner-terminal.json')
check('genuine failed Full05 naturally closed', completion['success'] is False and completion['power_assertion_released'] is True and result['exit_code'] == 2 and result['raw_wait_status'] == 512 and terminal['termination_status'] == 2)
known_doc = read(P / 'known-full05-births.json')
nested(known_doc)
known = {**completion['known'], 'native_owner': completion['native_owner'], 'controller': completion['controller'], 'make': read(full / 'workload-start.json')['identity']}
check('saved six identities grounded in actual completion', known_doc['known'] == known)
for name in ('old-births-before.json', 'old-births-after.json'):
    births = read(P / name)
    check('saved six absent:' + name, births['all_original_six_births_absent'] and len(births['rows']) == 6 and all(x['same_original_birth_alive'] is False and x['observed_birth'] is None and x['state'] == 'ESRCH' and known[x['role']]['pid'] == x['pid'] and known[x['role']]['birth'] == x['expected_birth'] for x in births['rows']))
    advisory = births['advisory_descendant_pids_absent']
    check('advisory three absence with no invented birth:' + name, [(x['role'], x['pid']) for x in advisory] == [('conda',19243),('conda_shell',19244),('pytest',19263)] and all(x['state'] == 'ESRCH' and x['historical_birth_not_saved'] is True and x['query_returned_bytes'] == 0 and x['query_errno'] == 3 for x in advisory))
historical_full = read(full / 'before.json')
check('actual failed Full05 before/after exact', historical_full == read(full / 'after.json'))
historical = historical_full['files']
for relative, oldpin in context['historical_factory_source_pins'].items():
    check('historical factory bytes grounded ' + relative, historical[relative] == oldpin)
check('mutable auxiliary source deliberately excluded', context['current_mutable_factory_helpers_operationally_pinned'] is False and context['no_historical_factory_equality_to_future_auxiliary_patch_claimed'] is True and not any(x['path'].endswith('/tests/immutable_test_template.py') or x['path'].endswith('/tests/test_immutable_test_template.py') for x in before))
scientific = read(P / 'source184-before.json')
intent = read(full / 'intent.json')
source_map = {str(Path(x['path']).relative_to(Path('/Users/agrudin/dev/my/ariadna'))): x['sha256'] for x in scientific['rows']}
check('exact scientific184 whole map', scientific['count'] == len(scientific['rows']) == 184 and source_map == historical_full['sources'] == intent['sources'])
check('exact scientific184 aggregate digest', hashlib.sha256((json.dumps(source_map, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()).hexdigest() == scientific['source_sha256'] == intent['source_sha256'] == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de')
for operand in scientific['rows']:
    verify(operand)
original = (B / 'full02-temp-archive-assessment-01/clone-controls-02.py').read_text()
original_functions = {x.name: ast.dump(x, include_attributes=False) for x in ast.parse(original).body if isinstance(x, ast.FunctionDef)}
all_indices = []
for number, group in enumerate(proposal['cohorts'], 1):
    cp = P / f'cohort-{number:02d}'
    n = (8, 21)[number - 1]
    expected_sha = ('4851d26dbf59eb804476efe716227fbb344ac8a8b50f5496dac2b5c7c82e8f8d', '9f9a85775b2b074d5daec697b0989c6cef0cfe6a1aa90b4e3a61215b35ce7426')[number - 1]
    selected = [rows[i] for i in group['original29_indices']]
    all_indices += group['original29_indices']
    plan = read(cp / 'clone-plan.json')
    cards = read(cp / 'full-before-cards.json')
    proof = read(cp / 'source-substitution-proof.json')
    commands = read(cp / 'commands.pending.json')['commands']
    check('cohort exact membership ' + str(number), len(selected) == n and cards['rows'] == selected and plan['paths'] == [x['path'] for x in selected] and plan['original29_indices'] == group['original29_indices'])
    metadata = []
    for row in selected:
        value = row['preserved']
        metadata.append({**value, 'xattrs_hex': {k: v for k, v in value['xattrs_hex'].items() if k != 'com.apple.provenance'}, 'provenance_present': 'com.apple.provenance' in value['xattrs_hex']})
    check('uniform cohort metadata SHA size ' + str(number), len({json.dumps(x, sort_keys=True) for x in metadata}) == 1 and {x['sha256'] for x in selected} == {expected_sha} and {x['size'] for x in selected} == {552317160})
    new = (cp / 'clone-controls.py').read_text()
    independently_expected = original
    substitutions = [
        ('Bounded, reviewable CoW replacement of 29 inactive Full02 fixture copies.', f'Bounded, reviewable CoW replacement of {n} inactive Full05 cohort{number} fixture copies.'),
        ('numerical-ci-qualification-20261230-02/pytest/pytest-of-agrudin/pytest-0', 'numerical-ci-qualification-20261231-05/pytest/pytest-of-agrudin/pytest-0'),
        ('EXPECTED = "7377d17ee94ebbb1b8b77b1192611891a1f3200fff93b1105ede877c8fd204ba"', f'EXPECTED = "{expected_sha}"'),
        ('SIZE = 558594219', 'SIZE = 552317160'),
        ('if len(paths) != 29 or len(set(paths)) != 29:', f'if len(paths) != {n} or len(set(paths)) != {n}:'),
        ('expected exact29 distinct operands', f'expected exact{n} distinct operands'),
        ('len({value["ino"] for value in values}) != 29', f'len({{value["ino"] for value in values}}) != {n}'),
        ('for number in range(2, 29):', f'for number in range(2, {n}):'),
        ('ariadna-full02-private-portable-cow-v2', f'ariadna-full05-cohort{number}-private-portable-cow-v2')]
    for old, replacement in substitutions:
        check('unique substitution ' + old + str(number), independently_expected.count(old) == 1)
        independently_expected = independently_expected.replace(old, replacement)
    check('exact independent nine-substitution reproduction ' + str(number), independently_expected == new)
    new_functions = {x.name: ast.dump(x, include_attributes=False) for x in ast.parse(new).body if isinstance(x, ast.FunctionDef)}
    unchanged = [name for name in original_functions if name != 'main' and new_functions[name] == original_functions[name]]
    check('all15 nonmain AST identical ' + str(number), len(unchanged) == 15 and unchanged == proof['all_nonmain_functions_ast_identical'])
    check('bound fixed limit and own output ' + str(number), plan['minimum_control_reclaim_bytes'] == 268435456 and plan['bulk_replacements'] == n - 2 and plan['control_replacements'] == 1 and plan['root'] == str(root) and plan['helper_sha256'] == desc(cp / 'clone-controls.py')['sha256'])
    check('protected namespace exact ' + str(number), plan['protected_pins'] == before and plan['anchor'] == selected[0]['path'] and plan['control_target'] == selected[1]['path'])
    for stage, cmd in zip(('inspect', 'control', 'bulk'), commands, strict=True):
        expected = [PY, '-IB', str(cp / 'clone-controls.py'), stage, str(cp / 'clone-plan.json'), desc(cp / 'clone-plan.json')['sha256'], str(cp / (stage + '-01'))]
        if stage != 'inspect':
            predecessor = 'inspect' if stage == 'control' else 'control'
            expected += ['--receipt', str(cp / (predecessor + '-01/result.json')), '--receipt-sha256', 'UNFILLED_ACTUAL_' + predecessor.upper() + '_RESULT_SHA256']
        check('fresh exact CLI ' + str(number) + stage, cmd['argv'] == expected and cmd['not_executed'] and cmd['recorded_argv'] == [PY, '-IB', str(REC), str(cp / (stage + '-process-01')), *expected])
        check('stage absent ' + str(number) + stage, not (cp / (stage + '-01')).exists() and not (cp / (stage + '-process-01.process.json')).exists())
check('disjoint complete 29 partition', sorted(all_indices) == list(range(29)) and len(all_indices) == len(set(all_indices)))
check('no prospective authority', proposal['clone_control_bulk_executed'] is False and proposal['physical_execution_authorized'] is False and proposal['physical_reclaim_measured'] is False and proposal['metadata_normalization_permitted'] is False)
value = {
    'schema': 'ariadna-full05-two-cohort-independent-source-readiness-review-v1',
    'passed': True, 'source_and_saved_readiness_only': True,
    'checks': checks, 'check_count': len(checks), 'input_pins': list(pins.values()),
    'cohorts': [{'count': 8, 'bulk': 6}, {'count': 21, 'bulk': 19}],
    'current_lstat_29_matches_saved_actual_hash_records': True,
    'all15_nonmain_functions_ast_identical': True,
    'helper_stages_or_resource_changes_executed': False,
    'physical_execution_authorized': False,
    'limitations': [
        'The genuine recorded run hashed all29 payloads; this independent review rehashes text evidence and compares current full lstat, without a second16GB payload read.',
        'Current xattrs/ACL are represented by the authenticated saved hashes/metadata and unchanged inode/ctime; no helper or OS xattr routine was executed by this review.',
        'The exact-six birth absence is authenticated saved preflight evidence; root must refresh births/protected pins before execution.',
        'Each cohort still requires its own genuine inspect and one-file control; bulk requires its own observed control net-free>=268435456. No saving is guaranteed.',
        'Temporary clone os.utime restores that destination original held mtime only; no original mtime normalization or cross-cohort cloning is permitted.',
        'Only new-inode OS-assigned provenance VALUE may differ; independent writes, all other metadata and all unreplaced identities remain enforced.',
        'Historical factory bytes are bound to actual Full05 before; current auxiliary helper/document changes are deliberately outside the operational protected set. Scientific184 remains exact.',
        'Full05 was failed/closed and yields no qualification or scientific authority; no full-stage/clone/resource action was executed by the preparer or this reviewer.'
    ], 'time_ns': time.time_ns()
}
(O / 'report.json').write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
print(json.dumps({'passed': True, 'check_count': len(checks), 'report': desc(O / 'report.json')}, sort_keys=True))

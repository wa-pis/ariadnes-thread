"""Saved/source review only: no helper import, resource action or PID query."""
import ast
import hashlib
import json
from pathlib import Path
import stat

H = Path(__file__).parent
B = H.parent
W = B / 'full02-temp-archive-assessment-01'
P = W / 'preparation-03'
R = B / 'pareto-integration-01'
checks = []
pins = {}


def d(path):
    p = Path(path)
    data = p.read_bytes()
    return {'path': str(p), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def check(name, passed):
    assert passed, name
    checks.append(name)


def read(path):
    row = d(path)
    pins[row['path']] = row
    return json.loads(Path(path).read_text())


def pin(row):
    check('pin ' + row['path'], d(row['path']) == row)
    pins[row['path']] = row


def identity(row):
    return {k: row[k] for k in ['path', 'dev', 'ino', 'ctime_ns', 'birthtime_ns', 'size', 'sha256', 'preserved', 'nlink', 'blocks']}


def metadata(row):
    value = row['preserved']
    attrs = value['xattrs_hex']
    return {**value, 'xattrs_hex': {k: v for k, v in attrs.items() if k != 'com.apple.provenance'}, 'provenance_present': 'com.apple.provenance' in attrs}


def raw(directory, stem):
    receipt = read(directory / (stem + '.process.json'))
    check(stem + ' raw0', receipt['raw_wait_status'] == receipt['returncode'] == 0)
    for kind in ['stdout', 'stderr']:
        row = d(directory / (stem + '.' + kind))
        check(stem + kind + ' exact', row['sha256'] == receipt[kind + '_sha256'])
        pins[row['path']] = row
    check(stem + ' empty stderr', Path(directory / (stem + '.stderr')).stat().st_size == 0)
    return receipt


old = read(W / 'clone-plan-02.json')
plan = read(W / 'clone-plan-03.json')
delivery = read(W / 'delivery-03.json')
commands = read(W / 'commands-03.json')
ready = read(P / 'readiness.json')
for row in delivery['new_files'] + delivery['preserved_prior_record_pins'] + plan['protected_pins']:
    pin(row)
helper = d(W / 'clone-controls-02.py')
pin(helper)
check('helper exact reviewed c0c84ade', helper['sha256'] == old['helper_sha256'] == plan['helper_sha256'] == 'c0c84ade94a4a513f04159f12c414d1d8277097135d64795a9845e38b655565d')
check('plan exact held 2e7439f7', d(W / 'clone-plan-03.json')['sha256'] == '2e7439f7e8b4cce182477c7614fcc713a2d052d0f881f8e895e3701b72e6b67d')
expected = list(old['paths'])
expected[1], expected[2] = expected[2], expected[1]
check('exact29 set only row1 row2 swap', plan['paths'] == expected and len(set(plan['paths'])) == 29)
check('anchor and fresh target', plan['anchor'] == old['anchor'] == plan['paths'][0] and plan['control_target'] == old['paths'][2] == plan['paths'][1])
check('unchanged256MiB and one27 operation bounds', plan['minimum_control_reclaim_bytes'] == old['minimum_control_reclaim_bytes'] == 268435456 and plan['control_replacements'] == 1 and plan['bulk_replacements'] == 27)
check('unchanged provenance exception and exclusions', plan['allowed_new_inode_xattr_value_change'] == old['allowed_new_inode_xattr_value_change'] == 'com.apple.provenance' and plan['excluded'] == old['excluded'])
check('outside actual net counter required', 'outside sandbox' in plan['root_review_preconditions'][-1] and 'must itself be >=268435456' in plan['root_review_preconditions'][-1] and 'Zero or insufficient counter forbids bulk' in plan['root_review_preconditions'][-1])
root = B / 'numerical-ci-qualification-20261230-02/pytest/pytest-of-agrudin/pytest-0'
check('exact old root', plan['root'] == str(root) and root.resolve() == root)
for name in plan['paths']:
    p = Path(name)
    rel = p.relative_to(root)
    check('exact old operand ' + str(rel), len(rel.parts) == 3 and rel.parts[0].startswith('test_') and rel.parts[1:] == ('repo', 'controls.tar.gz') and not any(x.is_symlink() for x in [root, p.parent.parent, p.parent, p]))
check('protected original8 plus immutable full04 intent before', plan['protected_pins'][:8] == old['protected_pins'] and len(plan['protected_pins']) == 10)

source = Path(helper['path']).read_text()
tree = ast.parse(source)
segments = {x.name: ast.get_source_segment(source, x) for x in tree.body if isinstance(x, ast.FunctionDef)}
calls = [ast.unparse(x.func).split('.')[-1] for x in ast.walk(tree) if isinstance(x, ast.Call)]
check('no hardlinks deletion chmod chown xattr-setting process controls', not set(calls) & {'link', 'unlink', 'remove', 'rmdir', 'rmtree', 'chmod', 'chown', 'setxattr', 'removexattr', 'kill', 'killpg', 'system', 'Popen'})
check('clone nofollow ACL and atomic destination replacement', '1 | 4' in segments['clone'] and 'os.replace(temporary, destination)' in segments['replace_one'])
check('no metadata normalization except temporary utime', 'os.utime(\n        temporary,' in segments['replace_one'])
check('exact cloned payload and destination custody before rename', 'verify_payload(copied)' in segments['replace_one'] and 'same_identity(before, current)' in segments['replace_one'])
check('anchor and unreplaced identity exact', 'same_identity(before[0], after[0])' in segments['verify_final_identity'] and 'elif not same_identity(old, new)' in segments['verify_final_identity'])
check('provenance presence and raw values retained', '"provenance_present": PROVENANCE in xattrs' in segments['clone_metadata'] and '"before_hex": old' in segments['provenance_change'] and '"after_hex": new' in segments['provenance_change'])
check('postrename metadata equals verified cloned inode', 'after["preserved"] != copied["preserved"]' in segments['replace_one'])
main = segments['main']
check('bulk gate before replacements', main.index('prior["reclaimed_bytes_observed"] < plan["minimum_control_reclaim_bytes"]') < main.index('for number in range(2, 29)'))
check('same-plan predecessor and protected checks twice', 'prior["plan_sha256"] != arguments.plan_sha256' in main and 'same_identity(old, new)' in main and main.count('for protected in plan["protected_pins"]') == 2)
check('fresh direct-child output', 'arguments.output.parent.resolve() != WORK' in main and 'arguments.output.mkdir(parents=False, exist_ok=False)' in main)

inspect = read(W / 'inspect-02/result.json')
control = read(W / 'control-02/result.json')
raw(R, 'full02-cow-inspect-02')
raw(R, 'full02-cow-control-02')
check('control02 genuine one replacement zero observed net recovery', control['success'] is True and control['stage'] == 'control' and control['replacements'] == 1 and control['reclaimed_bytes_observed'] == 0)
check('control02 cannot authorize bulk03', control['reclaimed_bytes_observed'] < plan['minimum_control_reclaim_bytes'] and control['plan_sha256'] != d(W / 'clone-plan-03.json')['sha256'])
for i, (a, b) in enumerate(zip(inspect['after_pins'], control['after_pins'], strict=True)):
    check('old02 payload and independent link row' + str(i), a['sha256'] == b['sha256'] == plan['expected_payload_sha256'] and a['size'] == b['size'] == plan['expected_payload_bytes'] == 558594219 and a['nlink'] == b['nlink'] == 1)
    check('old02 allowed identity row' + str(i), (a['ino'] != b['ino'] and metadata(a) == metadata(b) and a['dev'] == b['dev']) if i == 1 else identity(a) == identity(b))
tiny = read(W / 'control-02/tiny-cow-control.json')
check('tiny same-volume independent bidirectional', tiny['independent_writes_both_directions'] is True and tiny['source']['ino'] != tiny['clone']['ino'] and tiny['source']['dev'] == tiny['clone']['dev'])
for row, expected_bytes in [(tiny['source'], b'AC' + b'A' * 8190), (tiny['clone'], b'B' + b'A' * 8191)]:
    check('saved tiny bytes ' + row['path'], Path(row['path']).read_bytes() == expected_bytes and d(row['path'])['sha256'] == row['sha256'])

raw(P, 'prepare-process')
current = read(P / 'current-29-pins.json')['rows']
check('fresh29 actual hashed identities match02', len(current) == 29 and all(identity(a) == identity(b) for a, b in zip(control['after_pins'], current, strict=True)))
check('new control original unreplaced target', identity(current[2]) == identity(inspect['after_pins'][2]))
check('upper saving estimate excludes existing clone and anchor', plan['maximum_candidate_allocated_saving_bytes'] == sum(x['blocks'] * 512 for i, x in enumerate(current) if i not in (0, 1)))
observations = []
for row in current:
    s = Path(row['path']).lstat()
    observed = {k: value for k, value in [('dev', s.st_dev), ('ino', s.st_ino), ('size', s.st_size), ('ctime_ns', s.st_ctime_ns), ('birthtime_ns', round(s.st_birthtime * 1_000_000_000)), ('nlink', s.st_nlink), ('blocks', s.st_blocks)]}
    check('current fixed lstat ' + row['path'], all(row[k] == v for k, v in observed.items()) and s.st_mtime_ns == row['preserved']['mtime_ns'] and stat.S_ISREG(s.st_mode))
    observations.append({'path': row['path'], **observed, 'mtime_ns': s.st_mtime_ns})
before = read(P / 'old-births-before.json')
after = read(P / 'old-births-after.json')
historical = read(R / 'full02-current-quiescent-cow-01.stdout')['rows']
for name, data in [('before', before), ('after', after)]:
    check(name + ' exact7 known births', [(x['pid'], x['expected_birth']) for x in data['rows']] == [(x['pid'], x['expected_birth']) for x in historical])
    check(name + ' ESRCH not ambiguous query failure', len(data['rows']) == 7 and all(x['current_birth'] is None and x['same_original_birth_alive'] is False and x['query_returned_bytes'] == 0 and x['query_errno'] == 3 and x['state'] == 'ESRCH' for x in data['rows']))
check('birth observations bracket preparation', before['time_ns'] < after['time_ns'] <= ready['time_ns'])
for cmd in commands['commands']:
    argv = cmd['direct_argv']
    check('command exact03 binding ' + cmd['stage'], argv[2] == helper['path'] and argv[3] == cmd['stage'] and argv[4] == str(W / 'clone-plan-03.json') and argv[5] == d(W / 'clone-plan-03.json')['sha256'] and argv[6] == str(W / (cmd['stage'] + '-03')) and cmd['outside_sandbox_required_for_actual_root_execution'] is True)
check('commands no02 predecessor reuse', 'inspect-02/result.json' not in json.dumps(commands) and 'control-02/result.json' not in json.dumps(commands))
for row in pins.values():
    check('final unchanged evidence custody ' + row['path'], d(row['path']) == row)
result = {'schema': 'ariadna-cow03-independent-readiness-v1', 'verdict': 'PASS prospective source/plan/readiness; actual outside-sandbox inspect/control and256MiB gate remain required', 'findings': [], 'check_count': len(checks), 'checks': checks, 'plan': d(W / 'clone-plan-03.json'), 'helper': helper, 'readiness': d(P / 'readiness.json'), 'evidence_pins': list(pins.values()), 'current_fixed29_lstat': observations, 'capacity': {'old02_observed_net_reclaim_bytes': 0, 'minimum_fresh03_control_net_reclaim_bytes': 268435456, 'actual03_capacity_or_bulk_verdict': None, 'bulk_authorized_by_this_review': False, 'rule': 'Fresh03 control actual own reclaimed_bytes_observed outside sandbox must be >=256MiB; df/Foundation supplement and never override a zero/insufficient counter.'}, 'limits': ['Actual author raw0 preparation rehashed all29 files with unchanged helper; this independent review checks saved exact byte/metadata identities plus current fixed lstat and rehashes protected/evidence files, without repeating16GB payload reads.', 'Stable identity excludes atime because reads may update it. Replaced inode/ctime/birth identity and parent-directory timestamps may change. Only replaced-new-inode OS provenance value exception is permitted; all other xattr names/bytes, ACL/mode/ownership/mtime/flags stay exact. No provenance setting/restoration/removal/disable occurs.', 'Upper block saving estimate is prospective, not observed physical recovery. Live Full04 allocation can affect net counters; no cause or guaranteed future headroom is inferred.'], 'activities': {'helper_import_or_execution': False, 'resource_actions_or_cleanup': False, 'new_PID_queries_or_global_scan': False, 'project_native_scientific_imports_or_tests': False, 'canonical_writes_or_signals': False}, 'reviewer_source': d(__file__)}
with (H / 'report.json').open('x') as stream:
    json.dump(result, stream, sort_keys=True, indent=2)
    stream.write('\n')
print(json.dumps({'verdict': result['verdict'], 'checks': len(checks), 'report': d(H / 'report.json')}, sort_keys=True))

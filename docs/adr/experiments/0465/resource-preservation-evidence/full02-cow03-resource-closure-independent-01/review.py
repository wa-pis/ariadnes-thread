"""Read retained CoW03 receipts and metadata; do not perform resource actions."""
import hashlib
import json
from pathlib import Path
import stat

H = Path(__file__).parent
B = H.parent
W = B / 'full02-temp-archive-assessment-01'
P = W / 'preparation-03'
M = B / 'full04-lifecycle-monitor-01'
checks = []
pins = {}


def d(path):
    p = Path(path)
    data = p.read_bytes()
    return {'path': str(p), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def read(path):
    row = d(path)
    pins[row['path']] = row
    return json.loads(Path(path).read_text())


def check(name, passed):
    assert passed, name
    checks.append(name)


def identity(row):
    return {k: row[k] for k in ['path', 'dev', 'ino', 'ctime_ns', 'birthtime_ns', 'size', 'sha256', 'preserved', 'nlink', 'blocks']}


def metadata(row):
    v = row['preserved']
    a = v['xattrs_hex']
    return {**v, 'xattrs_hex': {k: x for k, x in a.items() if k != 'com.apple.provenance'}, 'provenance_present': 'com.apple.provenance' in a}


def raw(directory, stem):
    receipt = read(directory / (stem + '.process.json'))
    check(stem + ' raw0', receipt['raw_wait_status'] == receipt['returncode'] == 0)
    for kind in ['stdout', 'stderr']:
        row = d(directory / (stem + '.' + kind))
        check(stem + kind + ' hash', row['sha256'] == receipt[kind + '_sha256'])
        pins[row['path']] = row
    check(stem + ' empty stderr', Path(directory / (stem + '.stderr')).stat().st_size == 0)
    return receipt


plan = read(W / 'clone-plan-03.json')
old = read(W / 'control-02/result.json')
inspect = read(W / 'inspect-03/result.json')
control = read(W / 'control-03/result.json')
check('inspect exact result pin', d(W / 'inspect-03/result.json')['sha256'] == '23ad057a39b2b1fd83be5379a8c8bb5a3b0deba5facbbb466d6dbcd7f704a578')
check('control exact result pin', d(W / 'control-03/result.json')['sha256'] == '777fa743bccad9c558f29f72bd7a591ef0200a68110bbf88116ce40bab0f91a5')
inspect_raw = raw(P, 'inspect-process')
control_raw = raw(P, 'control-process')
check('stages and held same-plan helper', inspect['success'] is True and control['success'] is True and inspect['stage'] == 'inspect' and control['stage'] == 'control' and inspect['replacements'] == 0 and control['replacements'] == 1 and inspect['helper_sha256'] == control['helper_sha256'] == plan['helper_sha256'] and inspect['plan_sha256'] == control['plan_sha256'] == d(W / 'clone-plan-03.json')['sha256'])
check('actual control argv pins actual inspect', control_raw['argv'][-1] == d(W / 'inspect-03/result.json')['sha256'] and control_raw['argv'][-3] == str(W / 'inspect-03/result.json'))
before = read(W / 'control-03/before-pins.json')['rows']
after = control['after_pins']
check('all29 ordered operands exact', len(before) == len(after) == 29 and [x['path'] for x in before] == [x['path'] for x in after] == plan['paths'])
for i, (a, b, admitted) in enumerate(zip(before, after, inspect['after_pins'], strict=True)):
    check('pre-control admitted identity row' + str(i), identity(a) == identity(admitted))
    check('payload independent file row' + str(i), a['sha256'] == b['sha256'] == plan['expected_payload_sha256'] and a['size'] == b['size'] == plan['expected_payload_bytes'] == 558594219 and a['nlink'] == b['nlink'] == 1)
    check('permitted identity row' + str(i), (a['ino'] != b['ino'] and metadata(a) == metadata(b) and a['dev'] == b['dev']) if i == 1 else identity(a) == identity(b))
    s = Path(b['path']).lstat()
    check('current fixed file metadata row' + str(i), stat.S_ISREG(s.st_mode) and s.st_ino == b['ino'] and s.st_dev == b['dev'] and s.st_size == b['size'] and s.st_ctime_ns == b['ctime_ns'] and s.st_mtime_ns == b['preserved']['mtime_ns'] and s.st_nlink == 1)
check('only old cov1 replaced', after[1]['path'] == plan['control_target'] and 'test_actual_cold_persisted_cov1/' in after[1]['path'])
check('earlier cov0 clone preserved exact', identity(old['after_pins'][1]) == identity(after[2]))
operation = read(W / 'control-03/operation-01-after.json')
clone = read(W / 'control-03/operation-01-clone.json')
check('operation binds actual before and after', identity(operation['before']) == identity(before[1]) and identity(operation['after']) == identity(after[1]) and operation['after']['ino'] == clone['ino'] and operation['after']['preserved'] == clone['preserved'])
provenance = operation['provenance']
check('OS-only provenance raw values recorded', provenance['name'] == 'com.apple.provenance' and provenance['before_hex'] == before[1]['preserved']['xattrs_hex']['com.apple.provenance'] and provenance['after_hex'] == after[1]['preserved']['xattrs_hex']['com.apple.provenance'] and provenance['written_or_restored_by_helper'] is False)
tiny = read(W / 'control-03/tiny-cow-control.json')
check('tiny independent bidirectional', tiny['independent_writes_both_directions'] is True and tiny['source']['ino'] != tiny['clone']['ino'])
for row, expected in [(tiny['source'], b'AC' + b'A' * 8190), (tiny['clone'], b'B' + b'A' * 8191)]:
    check('tiny final bytes ' + row['path'], Path(row['path']).read_bytes() == expected and d(row['path'])['sha256'] == row['sha256'])
check('net available capacity arithmetic', control['after_free_bytes'] - control['before_free_bytes'] == control['reclaimed_bytes_observed'] == 17108176896)
check('net increase exceeds entire one payload', control['reclaimed_bytes_observed'] > plan['expected_payload_bytes'])
check('net observed control threshold only', control['reclaimed_bytes_observed'] >= plan['minimum_control_reclaim_bytes'] == 268435456)
check('bulk03 not executed output absent', not (W / 'bulk-03').exists() and not (P / 'bulk-process.process.json').exists())
for row in plan['protected_pins']:
    check('protected pin ' + row['path'], d(row['path']) == row)
    pins[row['path']] = row
failed = read(P / 'failed01-temp-still-present.json')
fs = Path(failed['path']).lstat()
check('original failed01 temporary still present', fs.st_ino == failed['inode'] and fs.st_size == failed['size'])
for name in ['clone-controls.py', 'clone-plan.json', 'clone-controls-02.py', 'clone-plan-02.json', 'delivery-03.json']:
    pins[str(W / name)] = d(W / name)
monitor = read(M / 'monitor-0211.json')
summary = read(M / 'monitor-0211.summary.json')
raw(M, 'monitor-0211')
disk = raw(M, 'outside-disk-0090')
disk_body = (M / 'outside-disk-0090.stdout').read_text().splitlines()[-1].split()
available = int(disk_body[3]) * 1024
check('later saved available46.096GB', available == 46096314368)
check('live532 printed but wrapper terminal pending at0211', '532 passed, 12898 deselected in 1429.94s (0:23:49)' in monitor['make_stdout_tail'] and monitor['files_present']['result.json'] is False and monitor['files_present']['owner-completion.json'] is False and 'pending' in monitor['full_verdict'])
for row in pins.values():
    check('final unchanged evidence custody ' + row['path'], d(row['path']) == row)
report = {'schema': 'ariadna-cow03-independent-actual-resource-closure-v1', 'verdict': 'PASS actual bounded one-file control closure; no bulk03, no causal-reclamation or Q claim', 'check_count': len(checks), 'checks': checks, 'evidence_pins': list(pins.values()), 'actual_inspect': {'result': d(W / 'inspect-03/result.json'), 'raw': d(P / 'inspect-process.process.json'), 'elapsed_s': inspect_raw['elapsed_s'], 'replacements': 0}, 'actual_control': {'result': d(W / 'control-03/result.json'), 'raw': d(P / 'control-process.process.json'), 'elapsed_s': control_raw['elapsed_s'], 'replacements': 1, 'target': after[1]['path'], 'before_available_bytes': control['before_free_bytes'], 'after_available_bytes': control['after_free_bytes'], 'net_observed_available_increase_bytes': control['reclaimed_bytes_observed'], 'causal_bytes_attributed_to_cow': None, 'reason': 'Net increase exceeds the entire558594219-byte single candidate. Concurrent external capacity changes are not identified; no attribution is supported.'}, 'closure_decision': {'root_instruction': 'Root decided NO BULK03 because current disk pressure had resolved; preserve originals01/02/03 and failed temporary.', 'instruction_scope': 'Parent task direction, not a fabricated OS receipt.', 'bulk03_output_absent': True, 'bulk03_authorized_or_executed_by_reviewer': False}, 'later_disk_observation': {'available_bytes': available, 'raw': d(M / 'outside-disk-0090.process.json'), 'stdout': d(M / 'outside-disk-0090.stdout')}, 'full04_scope': {'monitor': d(M / 'monitor-0211.json'), 'live_printed_passed': 532, 'live_printed_elapsed_s': 1429.94, 'wrapper_terminal_pending_at_observation': True, 'Q_or_full_success_claim': False}, 'review_activities': {'saved_reads_and_fixed_lstat_only': True, 'helper_or_project_imports': False, 'resource_actions_cleanup_tests_native_science_or_signals': False, 'existing_artifact_or_canonical_writes': False}, 'findings': [], 'reviewer_source': d(__file__)}
with (H / 'report.json').open('x') as out:
    json.dump(report, out, sort_keys=True, indent=2)
    out.write('\n')
print(json.dumps({'verdict': report['verdict'], 'checks': len(checks), 'report': d(H / 'report.json')}, sort_keys=True))

"""Bounded review of saved Full06 gap and one targeted OS-log capture."""
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
O = B / 'full06-observations-01'
OUT = Path(__file__).parent


def sha(path):
    assert path.is_file() and not any(p.is_symlink() for p in (path, *path.parents))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size}


def read(path):
    return json.loads(path.read_bytes())


def put(name, value):
    with (OUT / name).open('x') as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n')


def capture(prefix, expected_return=0):
    process, stdout, stderr = (OUT / (prefix + ext) for ext in ('.process.json', '.stdout', '.stderr'))
    raw = read(process)
    assert raw['returncode'] == expected_return and raw['raw_wait_status'] == expected_return * 256
    assert raw['stdout_sha256'] == sha(stdout) and raw['stderr_sha256'] == sha(stderr)
    if expected_return == 0:
        assert stderr.read_bytes() == b''
    return {'process': desc(process), 'stdout': desc(stdout), 'stderr': desc(stderr), 'resources': raw}


def cpu(value):
    mins, seconds = value.split(':')
    return Decimal(mins) * 60 + Decimal(seconds)


def row(resources, pid):
    sample = next(x for x in resources['raw_samples'] if x['argv'][0] == '/bin/ps')
    assert sample['returncode'] == 0 and sample['stderr_hex'] == ''
    rows = [line.split(None, 7) for line in bytes.fromhex(sample['stdout_hex']).decode().splitlines()]
    return next(x for x in rows if int(x[0]) == pid)


paths = [O / (kind + '-' + index + '.json') for index in ('0094', '0095') for kind in ('observation', 'resources')]
pins = {str(path): desc(path) for path in paths}
a, ra, b, rb = (read(path) for path in paths)
assert a['time_ns'] == 1798774417493734000 and b['time_ns'] == 1798775307707843000
gap = Decimal(b['time_ns'] - a['time_ns']) / Decimal(10**9)
assert gap == Decimal('890.214109')
assert set(a['observations']) == set(b['observations']) == {'controller', 'make', 'native_owner', 'observer', 'power', 'worker'}
for name in a['observations']:
    first, last = a['observations'][name], b['observations'][name]
    assert first['same_birth_alive'] is last['same_birth_alive'] is True
    assert first['expected']['birth'] == last['expected']['birth']
    assert first['current']['birth'] == first['expected']['birth'] and last['current']['birth'] == last['expected']['birth']
assert a['intent'] == b['intent'] and a['intent']['sha256'] == '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'
assert a['make_stdout_bytes'] == b['make_stdout_bytes'] == 2628
assert a['progress']['stdout_snapshot_sha256'] == b['progress']['stdout_snapshot_sha256']
assert all(x['progress']['failure_error_markers'] == 0 and x['make_stderr']['bytes'] == 0 for x in (a, b))
r1, r2 = row(ra, 51928), row(rb, 51928)
assert r1[1] == r2[1] == '46744' and r1[3] == '1:56.09' and r2[3] == '2:26.13'
cpu_delta = cpu(r2[3]) - cpu(r1[3])
assert cpu_delta == Decimal('30.04')
captures = {name: capture(name) for name in ('pmset-assertions-01', 'host-zone-01', 'os-power-clock-window-01')}
captures['log-help-01'] = capture('log-help-01', expected_return=64)
pmset = (OUT / 'pmset-assertions-01.stdout').read_text()
assert re.search(r'^\s+PreventUserIdleSystemSleep\s+1\s*$', pmset, re.M)
assert re.search(r'^\s+PreventSystemSleep\s+0\s*$', pmset, re.M)
assert 'pid 46633(caffeinate)' in pmset and 'Created for PID: 46628.' in pmset
assert '+0400' in (OUT / 'host-zone-01.stdout').read_text()
events = read(OUT / 'os-power-clock-window-01.stdout')
assert type(events) is list and len(events) == 363
sleep = next(e for e in events if e['eventMessage'] == 'PMRD: System Sleep')
wake = next(e for e in events if e['eventMessage'] == 'PMRD: System Wake')
enter = next(e for e in events if e['eventMessage'] == "Entering Sleep state due to 'Maintenance Sleep'")
dark = next(e for e in events if e['eventMessage'].startswith('DarkWake from Deep Idle'))
assert sleep['timestamp'] == '2027-01-01 07:33:48.379852+0400'
assert wake['timestamp'] == '2027-01-01 07:48:08.405222+0400'
sleep_dt, wake_dt = (datetime.strptime(e['timestamp'], '%Y-%m-%d %H:%M:%S.%f%z') for e in (sleep, wake))
sleep_s = Decimal(str((wake_dt - sleep_dt).total_seconds()))
assert sleep_s == Decimal('860.02537')
assert datetime.fromisoformat(a['actual_utc']) < sleep_dt < wake_dt < datetime.fromisoformat(b['actual_utc'])
apply = [e for e in events if Path(e['processImagePath']).name in {'timed', 'timed-helper'} and 'cmd,apply,' in e['eventMessage']]
adjustments = [Decimal(re.search(r',adjust,([^,]+),', e['eventMessage']).group(1)) for e in apply]
assert len(adjustments) == 9 and max(map(abs, adjustments)) == Decimal('0.000043392')
selected = [e for e in events if e in (sleep, wake, enter, dark)
            or 'Process caffeinate.46633 Summary' in e['eventMessage']
            or e['eventMessage'].startswith('PMRD: DarkWake: sleepASAP')
            or e['eventMessage'] == 'PMRD: System sleep prevented by kPMCPUAssertion']
put('selected-os-events.json', [{key: e[key] for key in ('timestamp', 'processImagePath', 'processID', 'category', 'eventMessage', 'machTimestamp', 'bootUUID')} for e in selected])
put('input-pins.json', pins)
assert all(desc(Path(path)) == item for path, item in pins.items())
report = {
    'schema': 'ariadna-full06-observation-gap-independent-review-v1', 'evidence_review_completed': True,
    'input_pins': desc(OUT / 'input-pins.json'), 'raw_captures': captures,
    'observation_window': {'first_utc': a['actual_utc'], 'last_utc': b['actual_utc'],
        'first_time_ns': a['time_ns'], 'last_time_ns': b['time_ns'], 'time_ns_delta_s': str(gap),
        'actual_utc_field_delta_s': str((datetime.fromisoformat(b['actual_utc']) - datetime.fromisoformat(a['actual_utc'])).total_seconds()),
        'same_six_core_births_alive_at_both_samples': True, 'stdout_bytes_unchanged': 2628, 'F_and_E_markers': 0,
        'advisory_child': {'pid': 51928, 'ppid': 46744, 'first_ps_cpu': r1[3], 'last_ps_cpu': r2[3],
            'cpu_delta_s': str(cpu_delta), 'first_ps_etime': r1[2], 'last_ps_etime': r2[2],
            'exact_child_kernel_birth_saved': False, 'limitation': 'PID-only ps rows are advisory; core births are independently bound by maintained observations.'}},
    'actual_OS_log_findings': {'window_local': ['2027-01-01 07:30:00+0400', '2027-01-01 07:50:00+0400'],
        'timezone': 'Europe/Samara', 'entries_returned': 363, 'system_sleep': sleep['timestamp'],
        'system_wake': wake['timestamp'], 'system_sleep_to_wake_s': str(sleep_s),
        'sleep_entry_label': enter['eventMessage'], 'wake_label': dark['eventMessage'],
        'observation_gap_minus_OS_sleep_s': str(gap - sleep_s), 'selected_events': desc(OUT / 'selected-os-events.json'),
        'recorded_timed_adjustment_count': 9, 'maximum_absolute_recorded_timed_adjustment_s': str(max(map(abs, adjustments))),
        'no_large_clock_correction_evidence_in_returned_timed_messages': True},
    'fresh_assertion_observation': {'PreventUserIdleSystemSleep': 1, 'PreventSystemSleep': 0,
        'caffeinate_pid': 46633, 'on_behalf_of_pid': 46628, 'historical_assertion_continuity_proved': False},
    'conclusion': 'OS kernel/powerd records directly confirm a system sleep interval inside the observation gap;860.025370s of recorded sleep aligns with most of890.214109s gap. The30.188739s remainder is close to advisory childCPU+30.04s, an alignment rather than a precise scheduling proof.',
    'underlying_reason_sleep_was_allowed_despite_idle_assertion': 'unknown',
    'limitations': ['Maintenance Sleep is the recorded OS label, not a fully established underlying policy/hardware cause.',
        'Fresh pmset and one earlier powerd assertion summary do not prove uninterrupted historical assertion semantics or why this transition was allowed.',
        'No clock-jump diagnosis follows from missing observations; returned timed adjustments are small, and a filtered log query is not exhaustive proof of all system clock activity.',
        'No new scientific/native imports, settings changes, signals, app quit, tests, claims, canonical writes or qualification restart occurred. Full06 remains governed by its existing owner and freeze.'],
    'physical_or_qualification_success_claimed': False,
}
put('report.json', report)
print(json.dumps({'report': desc(OUT / 'report.json'), 'system_sleep_to_wake_s': str(sleep_s), 'gap_s': str(gap), 'underlying_policy_reason': 'unknown'}, sort_keys=True))

"""Finite review of one historical Full05 observation gap and its own OS query."""
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
O = B / 'ci-shard-integration-actual-01/full05-observations-01'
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


def rows(resources):
    sample = next(x for x in resources['raw_samples'] if x['argv'][0] == '/bin/ps')
    assert sample['returncode'] == 0 and sample['stderr_hex'] == ''
    result = [line.split(None, 6) for line in bytes.fromhex(sample['stdout_hex']).decode().splitlines()]
    return {int(row[0]): row for row in result}


paths = [O / (kind + '-' + index + '.json') for index in ('0212', '0213') for kind in ('observation', 'resources')]
pins = {str(path): desc(path) for path in paths}
a, ra, b, rb = (read(path) for path in paths)
assert a['time_ns'] == 1798760009056831000 and b['time_ns'] == 1798761084707264000
gap = Decimal(b['time_ns'] - a['time_ns']) / Decimal(10**9)
assert gap == Decimal('1075.650433')
assert a['intent'] == b['intent'] and a['intent']['sha256'] == 'ead40be25015c4ee70f950484dc680d7a3bb66413454488130148228b8366eb2'
assert set(a['observations']) == set(b['observations']) == {'controller', 'make', 'native_owner', 'observer', 'power', 'worker'}
for name in a['observations']:
    first, last = a['observations'][name], b['observations'][name]
    assert first['same_birth_alive'] is last['same_birth_alive'] is True
    assert first['expected']['birth'] == last['expected']['birth']
    assert first['current']['birth'] == first['expected']['birth'] and last['current']['birth'] == last['expected']['birth']
assert a['make_stdout_bytes'] == b['make_stdout_bytes'] == 4926
assert a['make_stdout_tail'] == b['make_stdout_tail']
first_rows, last_rows = rows(ra), rows(rb)
assert 31038 in first_rows and 31038 not in last_rows and 31126 in last_rows and 31126 not in first_rows
before_child, after_child = first_rows[31038], last_rows[31126]
assert before_child[1] == after_child[1] == '19263'
assert before_child[3] == '2:45.10' and after_child[3] == '0:24.52'
assert 'cold_ignition.py run ' in before_child[6] and 'cold_ignition.py audit ' in after_child[6]
raw = read(OUT / 'os-power-clock-window-01.process.json')
assert raw['returncode'] == raw['raw_wait_status'] == 0
assert raw['stdout_sha256'] == sha(OUT / 'os-power-clock-window-01.stdout')
assert raw['stderr_sha256'] == sha(OUT / 'os-power-clock-window-01.stderr')
assert (OUT / 'os-power-clock-window-01.stderr').read_bytes() == b''
assert raw['argv'][raw['argv'].index('--start') + 1] == '2027-01-01 03:31:29+0400'
assert raw['argv'][raw['argv'].index('--end') + 1] == '2027-01-01 03:53:25+0400'
events = read(OUT / 'os-power-clock-window-01.stdout')
assert type(events) is list and len(events) == 347
sleep = next(e for e in events if e['eventMessage'] == 'PMRD: System Sleep')
wake = next(e for e in events if e['eventMessage'] == 'PMRD: System Wake')
enter = next(e for e in events if e['eventMessage'] == "Entering Sleep state due to 'Maintenance Sleep'")
dark = next(e for e in events if e['eventMessage'].startswith('DarkWake from Deep Idle'))
assert sleep['timestamp'] == '2027-01-01 03:33:56.925485+0400'
assert wake['timestamp'] == '2027-01-01 03:51:22.270073+0400'
sleep_dt, wake_dt = (datetime.strptime(e['timestamp'], '%Y-%m-%d %H:%M:%S.%f%z') for e in (sleep, wake))
sleep_s = Decimal(str((wake_dt - sleep_dt).total_seconds()))
assert sleep_s == Decimal('1045.344588')
first_utc = datetime.fromtimestamp(a['time_ns'] // 10**9, timezone.utc).replace(microsecond=a['time_ns'] % 10**9 // 1000)
last_utc = datetime.fromtimestamp(b['time_ns'] // 10**9, timezone.utc).replace(microsecond=b['time_ns'] % 10**9 // 1000)
assert first_utc < sleep_dt < wake_dt < last_utc
apply = [e for e in events if Path(e['processImagePath']).name in {'timed', 'timed-helper'} and 'cmd,apply,' in e['eventMessage']]
adjustments = [Decimal(re.search(r',adjust,([^,]+),', e['eventMessage']).group(1)) for e in apply]
assert adjustments == [Decimal('0.002437472')]
selected = [e for e in events if e in (sleep, wake, enter, dark)
            or e['eventMessage'].startswith('PMRD: DarkWake: sleepASAP')
            or e['eventMessage'] == 'PMRD: System sleep prevented by kPMCPUAssertion']
put('selected-os-events.json', [{key: e[key] for key in ('timestamp', 'processImagePath', 'processID', 'category', 'eventMessage', 'machTimestamp', 'bootUUID')} for e in selected])
put('input-pins.json', pins)
assert all(desc(Path(path)) == item for path, item in pins.items())
report = {
    'schema': 'ariadna-full05-historical-observation-gap-independent-review-v1',
    'evidence_review_completed': True, 'historical_gap_independently_queried': True,
    'input_pins': desc(OUT / 'input-pins.json'),
    'raw_OS_query': {key: desc(OUT / ('os-power-clock-window-01.' + suffix))
        for key, suffix in (('process', 'process.json'), ('stdout', 'stdout'), ('stderr', 'stderr'))},
    'observation_window': {'first_time_ns': a['time_ns'], 'last_time_ns': b['time_ns'],
        'first_utc': first_utc.isoformat(), 'last_utc': last_utc.isoformat(), 'delta_s': str(gap),
        'same_six_core_births_alive_at_both_samples': True, 'stdout_bytes_unchanged': 4926, 'saved_stdout_tail_unchanged': True,
        'stdout_full_byte_hash_saved_in_these_observations': False,
        'advisory_child_before': {'pid': 31038, 'ppid': 19263, 'cpu': before_child[3], 'etime': before_child[2], 'phase': 'run'},
        'advisory_child_after': {'pid': 31126, 'ppid': 19263, 'cpu': after_child[3], 'etime': after_child[2], 'phase': 'audit'},
        'same_child_CPU_delta': None, 'why_no_child_delta': 'Different PIDs/phases; no CPU subtraction or inferred per-interval total is valid from these two rows.'},
    'actual_OS_log_findings': {'window_local': ['2027-01-01 03:31:29+0400', '2027-01-01 03:53:25+0400'],
        'timezone': 'Europe/Samara', 'entries_returned': 347, 'system_sleep': sleep['timestamp'], 'system_wake': wake['timestamp'],
        'system_sleep_to_wake_s': str(sleep_s), 'observation_gap_minus_OS_sleep_s': str(gap - sleep_s),
        'sleep_entry_label': enter['eventMessage'], 'wake_label': dark['eventMessage'],
        'selected_events': desc(OUT / 'selected-os-events.json'),
        'recorded_timed_adjustment_s': [str(x) for x in adjustments], 'large_clock_correction_evidence_in_returned_timed_messages': False},
    'conclusion': 'This Full05 window has its own direct kernel/powerd SystemSleep/Wake evidence.1045.344588s of recorded sleep lies inside the1075.650433s gap; the remaining30.305845s is not attributed from PID-only samples.',
    'underlying_reason_sleep_was_allowed_despite_idle_assertion': 'unknown',
    'limits': ['The result is based on one separately timed historical query, not transferred from the Full06 gap.',
        'Maintenance Sleep and rtc/Maintenance wake are recorded OS labels; why the existing idle assertion did not prevent that transition is not established by these lines.',
        'The filtered retained log query and one small timed adjustment do not prove an exhaustive absence of all clock activity.',
        'This gap review does not change the failed Full05 suite outcome or issue qualification/scientific authority.',
        'No tests, project/native APIs, new processes for scientific work, signals, settings or canonical writes occurred.'],
    'queries_executed': 1, 'scientific_or_qualification_success_claimed': False,
}
put('report.json', report)
print(json.dumps({'report': desc(OUT / 'report.json'), 'gap_s': str(gap), 'recorded_sleep_s': str(sleep_s), 'underlying_policy_reason': 'unknown'}, sort_keys=True))

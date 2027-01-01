"""Passive exact-intent Full06 observer; never controls or admits work."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import time

ROOT = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
FULL = ROOT / 'numerical-ci-qualification-20261231-06'
LAUNCHER = ROOT / 'full06-support-preparation-01/bound-01/full-launch.py'


def put(path: Path, value: object) -> None:
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')


def raw_command(argv: list[str]) -> dict:
    process = subprocess.run(argv, capture_output=True, check=False)
    return {'argv': argv, 'returncode': process.returncode,
        'stdout_hex': process.stdout.hex(), 'stderr_hex': process.stderr.hex()}


def pytest_markers(raw: bytes) -> dict:
    text = re.sub(r'\x1b\[[0-9;]*m', '', raw.decode(errors='replace'))
    counts = dict.fromkeys(('.', 's', 'F', 'E', 'f', 'x', 'X'), 0)
    last_percentage = None
    lines = 0
    for line in text.splitlines():
        match = re.fullmatch(r'([.sFEfxX]+)(?:\s+\[\s*(\d+)%\])?\s*', line)
        if match is not None:
            lines += 1
            for marker in counts:
                counts[marker] += match[1].count(marker)
            if match[2] is not None:
                last_percentage = int(match[2])
    return {'pytest_marker_counts': counts, 'failure_error_markers': counts['F'] + counts['E'],
        'last_reported_percent': last_percentage, 'progress_lines': lines,
        'stdout_snapshot_bytes': len(raw), 'stdout_snapshot_sha256': hashlib.sha256(raw).hexdigest(),
        'errno28_text_occurrences': text.count('[Errno 28]'),
        'no_space_text_occurrences': text.count('No space left on device'),
        'ENOSPC_text_occurrences': text.count('ENOSPC'),
        'scope': 'Only full lines made of pytest progress symbols are counted; traceback letters are excluded. This is observation, not a suite verdict.'}


def resources(identities: dict) -> dict:
    observations = []
    # Keep every saved PID even after its birth disappears, so terminal empty ps is retained.
    seen = {value['expected']['pid'] for value in identities.values()}
    pending = [identities['make']['expected']['pid']] if identities.get('make', {}).get('same_birth_alive') else []
    while pending:
        parent = pending.pop()
        row = raw_command(['/usr/bin/pgrep', '-P', str(parent)])
        observations.append(row)
        if row['returncode'] == 0:
            for child in map(int, bytes.fromhex(row['stdout_hex']).split()):
                if child not in seen:
                    seen.add(child)
                    pending.append(child)
    if seen:
        observations.append(raw_command(['/bin/ps', '-p', ','.join(map(str, sorted(seen))), '-o',
            'pid=,ppid=,etime=,time=,%cpu=,rss=,stat=,comm=']))
    return {'scope': 'Exact known owner PIDs and current live-Make descendants only. PID-only resource rows are advisory; birth identity comes from the maintained observation.',
        'raw_samples': observations, 'empty_raw_samples': not observations}


def disk() -> dict:
    row = raw_command(['/bin/df', '-k', str(FULL)])
    value = {'raw_df': row, 'capacity_context': 'Actual observer execution context; preserve raw return/stdout/stderr.'}
    try:
        current = os.statvfs(FULL)
        value['statvfs'] = {'available_bytes': current.f_bavail * current.f_frsize,
            'free_bytes': current.f_bfree * current.f_frsize, 'fragment_bytes': current.f_frsize}
    except OSError as error:
        value['statvfs_error'] = {'errno': error.errno, 'message': str(error)}
    return value


def summary(record: dict, resource_record: dict) -> dict:
    progress = record.get('progress') or pytest_markers(record['make_stdout_tail'].encode())
    raw_ps = next((row for row in reversed(resource_record['raw_samples'])
        if row['argv'] and row['argv'][0] == '/bin/ps'), None)
    rows = bytes.fromhex(raw_ps['stdout_hex']).decode(errors='replace').splitlines() if raw_ps is not None else []
    return {'observed_time_ns': record['time_ns'], 'stdout_bytes': record['make_stdout_bytes'],
        'last_reported_percent': progress['last_reported_percent'],
        'pytest_marker_counts': progress['pytest_marker_counts'],
        'failure_error_markers': progress['failure_error_markers'],
        'alive_by_pinned_birth': {name: item['same_birth_alive'] for name, item in record['observations'].items()},
        'terminal_files': {name: record['files_present'][name] for name in ('result.json', 'owner-completion.json', 'native-owner-terminal.json')},
        'resources_pid_ppid_etime_cpu_percent_rss_stat_comm': [line.split(maxsplit=7) for line in rows],
        'raw_ps': raw_ps, 'empty_ps_stdout': raw_ps is not None and raw_ps['stdout_hex'] == '',
        'resource_samples': len(resource_record['raw_samples']), 'disk': record.get('disk'),
        'resource_sampling_errors': [row for row in resource_record['raw_samples'] if row['returncode'] not in (0, 1)],
        'make_stderr': record.get('make_stderr'),
        'saved_terminal': record.get('saved_terminal'), 'admission_or_pass_issued': False}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--intent-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--interval-s', type=float, default=30.)
    args = parser.parse_args()
    assert re.fullmatch(r'[0-9a-f]{64}', args.intent_sha256)
    assert 15. <= args.interval_s <= 60.
    assert hashlib.sha256((FULL / 'intent.json').read_bytes()).hexdigest() == args.intent_sha256
    output = args.output.absolute()
    assert output.parent == ROOT and not output.exists()
    spec = importlib.util.spec_from_file_location('existing_full06_launcher', LAUNCHER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output.mkdir()
    sequence = 0
    while True:
        base = output / f'maintained-{sequence:04d}.json'
        module.monitor(base)
        record = json.loads(base.read_bytes())
        assert record['intent']['sha256'] == args.intent_sha256
        record['actual_utc'] = datetime.datetime.now(datetime.UTC).isoformat()
        record['historical_generation_path_not_actual_launch_date'] = str(FULL)
        record['progress'] = pytest_markers((FULL / 'make.stdout').read_bytes()) if (FULL / 'make.stdout').exists() else pytest_markers(b'')
        stderr_path = FULL / 'make.stderr'
        stderr = stderr_path.read_bytes() if stderr_path.exists() else b''
        record['make_stderr'] = {'path': str(stderr_path), 'exists': stderr_path.exists(),
            'bytes': len(stderr), 'sha256': hashlib.sha256(stderr).hexdigest(),
            'tail_hex': stderr[-4096:].hex()}
        record['disk'] = disk()
        terminal = {}
        for name in ('result.json', 'owner-completion.json', 'native-owner-terminal.json'):
            path = FULL / name
            if path.exists():
                raw = path.read_bytes()
                item = {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
                try:
                    item['value'] = json.loads(raw)
                except (UnicodeDecodeError, json.JSONDecodeError) as error:
                    item['read_error'] = str(error)
                terminal[name] = item
        record['saved_terminal'] = terminal
        resource_record = resources(record['observations'])
        path = output / f'observation-{sequence:04d}.json'
        put(path, record)
        put(output / f'resources-{sequence:04d}.json', resource_record)
        row = summary(record, resource_record)
        row.update(sequence=sequence, actual_utc=record['actual_utc'])
        print(json.dumps(row, sort_keys=True), flush=True)
        if row['terminal_files']['owner-completion.json'] and row['terminal_files']['native-owner-terminal.json'] and not any(row['alive_by_pinned_birth'].values()):
            put(output / 'observer-terminal.json', {'status': 'NATURAL_OWNER_TERMINAL_FILES_REQUIRE_ROOT_AUDIT',
                'last_observation': str(path), 'sequence': sequence, 'actual_utc': record['actual_utc']})
            return
        if record['observations'] and not any(row['alive_by_pinned_birth'].values()):
            put(output / 'observer-terminal.json', {'status': 'ALL_PINNED_IDENTITIES_ABSENT_REQUIRES_DIAGNOSIS',
                'last_observation': str(path), 'sequence': sequence, 'actual_utc': record['actual_utc']})
            return
        sequence += 1
        time.sleep(args.interval_s)


if __name__ == '__main__':
    main()

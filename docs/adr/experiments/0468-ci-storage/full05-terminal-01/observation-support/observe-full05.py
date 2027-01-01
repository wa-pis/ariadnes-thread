"""One read-only observer for this existing Full05; never controls its work."""
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import time

ROOT = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
OUT = ROOT / 'ci-shard-integration-actual-01/full05-observations-01'
LAUNCHER = ROOT / 'full05-support-preparation-01/bound-01/full-launch.py'
FULL = ROOT / 'numerical-ci-qualification-20261231-05'
INTENT_SHA = 'ead40be25015c4ee70f950484dc680d7a3bb66413454488130148228b8366eb2'


def put(path: Path, value: object) -> None:
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')


def resources(identities: dict) -> dict:
    observations = []
    seen = {value['expected']['pid'] for value in identities.values() if value['same_birth_alive']}
    pending = [identities['make']['expected']['pid']] if identities.get('make', {}).get('same_birth_alive') else []
    while pending:
        parent = pending.pop()
        argv = ['/usr/bin/pgrep', '-P', str(parent)]
        process = subprocess.run(argv, capture_output=True, check=False)
        observations.append({'argv': argv, 'returncode': process.returncode,
                             'stdout_hex': process.stdout.hex(), 'stderr_hex': process.stderr.hex()})
        if process.returncode == 0:
            children = [int(value) for value in process.stdout.split()]
            for child in children:
                if child not in seen:
                    seen.add(child)
                    pending.append(child)
    if seen:
        argv = ['/bin/ps', '-p', ','.join(map(str, sorted(seen))), '-o',
                'pid=,ppid=,etime=,time=,%cpu=,rss=,command=']
        process = subprocess.run(argv, capture_output=True, check=False)
        observations.append({'argv': argv, 'returncode': process.returncode,
                             'stdout_hex': process.stdout.hex(), 'stderr_hex': process.stderr.hex()})
    return {'scope': 'Read-only samples of known owner identities and current Make descendants; PID-only resource rows are advisory, not a birth-identity admission.', 'raw_samples': observations}


def main() -> None:
    assert hashlib.sha256((FULL / 'intent.json').read_bytes()).hexdigest() == INTENT_SHA
    OUT.mkdir(exist_ok=False)
    spec = importlib.util.spec_from_file_location('existing_full05_launcher', LAUNCHER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sequence = 0
    while True:
        path = OUT / f'observation-{sequence:04d}.json'
        module.monitor(path)
        record = json.loads(path.read_bytes())
        put(OUT / f'resources-{sequence:04d}.json', resources(record['observations']))
        percentages = re.findall(r'\[\s*(\d+)%\]', record['make_stdout_tail'])
        row = {'sequence': sequence, 'observed_time_ns': record['time_ns'],
               'stdout_bytes': record['make_stdout_bytes'],
               'last_reported_percent_in_tail': int(percentages[-1]) if percentages else None,
               'alive_by_pinned_birth': {name: item['same_birth_alive'] for name, item in record['observations'].items()},
               'result_present': record['files_present']['result.json'],
               'completion_present': record['files_present']['owner-completion.json'],
               'native_terminal_present': record['files_present']['native-owner-terminal.json'],
               'admission_or_pass_issued': False}
        print(json.dumps(row, sort_keys=True), flush=True)
        if row['completion_present'] and row['native_terminal_present'] and not any(row['alive_by_pinned_birth'].values()):
            put(OUT / 'observer-terminal.json', {'status': 'NATURAL_OWNER_TERMINAL_FILES_REQUIRE_ROOT_AUDIT', 'last_observation': str(path), 'sequence': sequence})
            return
        if record['observations'] and not any(row['alive_by_pinned_birth'].values()):
            put(OUT / 'observer-terminal.json', {'status': 'ALL_PINNED_IDENTITIES_ABSENT_REQUIRES_DIAGNOSIS', 'last_observation': str(path), 'sequence': sequence})
            return
        sequence += 1
        time.sleep(30)


if __name__ == '__main__':
    main()

"""Read only exact completed first-science identities and its transient job."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import psutil

ROOT = Path('/Users/agrudin/ariadna/e47-science-20261230/first-01')
TARGET = 'gui/501/org.ariadna.e47.science.20261230.first01'


def main() -> None:
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    out = ROOT / 'exit-verification-01'
    out.mkdir()
    spawn = json.loads((ROOT / 'supervisor/worker-spawn.json').read_bytes())
    finished = json.loads((ROOT / 'supervisor/observer-exit.json').read_bytes())
    assert finished['raw_wait_status'] == finished['returncode'] == 0
    identities = {}
    for name, pid in (('observer', finished['observer_identity']['pid']),
                      ('worker', spawn['worker_pid'])):
        try:
            psutil.Process(pid)
        except psutil.NoSuchProcess:
            identities[name] = {'pid': pid, 'pid_exists': False}
        else:
            raise AssertionError(f'{name} PID is currently present: {pid}')
    argv = ['/bin/launchctl', 'print', TARGET]
    result = subprocess.run(argv, capture_output=True, check=False)
    for name, raw in (('stdout', result.stdout), ('stderr', result.stderr)):
        with (out / name).open('xb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    value = {'schema': 'ariadna-e47-first-science-exit-verification-v1',
             'time_ns': time.time_ns(), 'identities': identities,
             'observer_exit_sha256': hashlib.sha256((ROOT / 'supervisor/observer-exit.json').read_bytes()).hexdigest(),
             'argv': argv, 'returncode': result.returncode,
             'stdout_sha256': hashlib.sha256(result.stdout).hexdigest(),
             'stderr_sha256': hashlib.sha256(result.stderr).hexdigest(),
             'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    with (out / 'result.json').open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    assert result.returncode == 113 and not result.stdout
    assert b'Could not find service' in result.stderr and TARGET.split('/')[-1].encode() in result.stderr
    for path in (out, ROOT):
        descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    print(json.dumps({'verified': True, 'returncode': result.returncode,
                      'result': str(out / 'result.json')}, sort_keys=True))


if __name__ == '__main__':
    main()

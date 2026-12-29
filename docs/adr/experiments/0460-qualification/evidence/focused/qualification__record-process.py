"""Record one explicitly requested E47 preflight or read-only publication command.

This helper has no discovery, dispatch-on-import, Git mutation or claim API.
Invoke only later with a pinned request descriptor. Every output is exclusive.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import sys
import time

PYTHON = Path('/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python').resolve(strict=True)
REPO = Path('/Users/agrudin/dev/my/ariadna')
SCHEMA = 'ariadna-e47-process-recording-request-v1'


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def unlinked(path):
    assert path.is_absolute() and '..' not in path.parts
    assert not any(p.is_symlink() for p in (path, *path.parents)), str(path)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def descriptor(path):
    unlinked(path)
    assert path.is_file()
    return {'path': str(path), 'sha256': digest(path)}


def publish(path, value):
    with path.open('xb') as stream:
        stream.write(encode(value))
        stream.flush()
        os.fsync(stream.fileno())
    sync(path.parent)


def sync(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def validate(request):
    assert type(request) is dict and set(request) == {'schema', 'kind', 'cwd', 'output', 'argv'}
    assert request['schema'] == SCHEMA and request['cwd'] == str(REPO)
    argv = request['argv']
    assert type(argv) is list and all(type(a) is str and a and '\0' not in a for a in argv)
    output = Path(request['output'])
    unlinked(output)
    assert not output.resolve().is_relative_to(REPO) and not output.exists()
    if request['kind'] == 'native-preflight':
        assert len(argv) == 9 and Path(argv[0]).resolve(strict=True) == PYTHON
        assert argv[1:5] == ['-IB', '-m', 'space_nav.research_e47.native_entry', 'preflight']
        target, repo, qualification = map(Path, argv[5:8])
        for path in (target, repo, qualification):
            unlinked(path)
        assert repo == REPO and not target.resolve().is_relative_to(REPO) and not target.exists()
        assert target != output and not target.is_relative_to(output) and not output.is_relative_to(target)
        assert qualification.is_file() and qualification.is_relative_to(REPO)
        assert re.fullmatch('[0-9a-f]{64}', argv[8]) and digest(qualification) == argv[8]
    else:
        assert request['kind'] == 'publication-read'
        assert argv[:3] == ['/usr/bin/git', '-C', str(REPO)]
        command = argv[3:]
        allowed = command == ['rev-parse', 'HEAD']
        allowed |= command in (['ls-remote', 'origin', 'refs/heads/dev'],
                              ['ls-remote', '--heads', 'origin', 'refs/heads/dev'])
        if len(command) == 2 and command[0] == 'show' and command[1].startswith('HEAD:'):
            relative = Path(command[1][5:])
            allowed |= (not relative.is_absolute() and '..' not in relative.parts
                        and relative.as_posix() == command[1][5:]
                        and command[1][5:] == 'docs/adr/experiments/0460-qualification.json')
        assert allowed, 'Only the three read-only publication proof commands are admitted'
    return output


def runtime():
    return {'python': list(sys.version_info[:3]), 'executable': str(PYTHON),
        'executable_sha256': digest(PYTHON), 'system': platform.system(),
        'release': platform.release(), 'machine': platform.machine(),
        'isolated': bool(sys.flags.isolated), 'dont_write_bytecode': bool(sys.flags.dont_write_bytecode),
        'optimize': sys.flags.optimize, 'uid': os.getuid()}


def main():
    assert (sys.implementation.name == 'cpython' and sys.version_info[:3] == (3, 12, 14)
            and Path(sys.executable).resolve(strict=True) == PYTHON
            and sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path)
    parser.add_argument('request_sha256')
    args = parser.parse_args()
    path = args.request.absolute()
    unlinked(path)
    assert path.is_file() and re.fullmatch('[0-9a-f]{64}', args.request_sha256)
    assert digest(path) == args.request_sha256
    raw = path.read_bytes()
    request = json.loads(raw)
    assert encode(request) == raw
    output = validate(request)
    output.mkdir()
    sync(output.parent)
    publish(output / 'request.json', request)
    overrides = {'PYTHONDONTWRITEBYTECODE': '1', 'GIT_OPTIONAL_LOCKS': '0'}
    started = {'schema': 'ariadna-e47-recorded-process-start-v1', 'argv': request['argv'],
        'cwd': request['cwd'], 'kind': request['kind'], 'request': descriptor(path),
        'recorder': descriptor(Path(__file__).resolve()), 'runtime': runtime(),
        'environment_overrides': overrides, 'started_unix_ns': time.time_ns()}
    publish(output / 'started.json', started)
    before = time.monotonic()
    child = None
    status = code = usage = error = None
    forwarded = []

    def forward(signum, _frame):
        forwarded.append(signum)
        if child is not None:
            try:
                os.kill(child.pid, signum)
            except ProcessLookupError:
                pass

    previous = {s: signal.signal(s, forward) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        with (output / 'stdout').open('xb') as stdout, (output / 'stderr').open('xb') as stderr:
            try:
                child = subprocess.Popen(request['argv'], cwd=request['cwd'], stdin=subprocess.DEVNULL,
                    stdout=stdout, stderr=stderr, env=dict(os.environ, **overrides), start_new_session=False)
                publish(output / 'spawn.json', {'pid': child.pid, 'argv': request['argv']})
                _, status, usage = os.wait4(child.pid, 0)
                code = os.waitstatus_to_exitcode(status)
                child.returncode = code
            except OSError as failure:
                error = {'type': type(failure).__name__, 'message': str(failure)}
            finally:
                for stream in (stdout, stderr):
                    stream.flush()
                    os.fsync(stream.fileno())
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    rss_unit = 'bytes' if sys.platform == 'darwin' else 'KiB' if sys.platform.startswith('linux') else 'unknown'
    receipt = {'schema': 'ariadna-e47-recorded-process-v1', 'argv': request['argv'],
        'cwd': request['cwd'], 'kind': request['kind'], 'pid': None if child is None else child.pid,
        'returncode': code, 'raw_wait_status': status, 'elapsed_s': time.monotonic() - before,
        'cpu_user_s': None if usage is None else usage.ru_utime,
        'cpu_system_s': None if usage is None else usage.ru_stime,
        'cpu_s': None if usage is None else usage.ru_utime + usage.ru_stime,
        'maximum_resident_set_size_raw': None if usage is None else usage.ru_maxrss,
        'maximum_resident_set_size_raw_unit': rss_unit,
        'maximum_resident_set_size_bytes': None if usage is None or rss_unit == 'unknown' else
            usage.ru_maxrss * (1024 if rss_unit == 'KiB' else 1),
        'resource_scope': 'OS wait4 usage for this child; no independently sampled process-tree sum or quota.',
        'stdout': descriptor(output / 'stdout'), 'stderr': descriptor(output / 'stderr'),
        'started': descriptor(output / 'started.json'), 'request': descriptor(output / 'request.json'),
        'forwarded_signals': forwarded, 'spawn_or_wait_error': error,
        'recorder_created_scientific_claims': False, 'recorder_changed_checkout': False,
        'child_side_effects_scope': 'Only the explicitly recorded command; preflight authority is determined by its own receipt, never this resource wrapper.'}
    publish(output / 'process.json', receipt)
    print(json.dumps({'process': descriptor(output / 'process.json'), 'stdout': receipt['stdout'],
        'stderr': receipt['stderr'], 'returncode': code}, indent=2))
    return 127 if code is None else code if code >= 0 else 128 - code


if __name__ == '__main__':
    raise SystemExit(main())

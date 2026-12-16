"""Cold supervised continuous shooting; SI/TDB/J2000/SSB inputs stay immutable."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import traceback
from typing import Any

from . import research_orbit_cli as orbit
from . import research_sensitivity_cli as saved

METHOD = 'native-continuous-centered-exact-v1'
SCHEMA = 'ariadna-continuous-shooting-request-v1'
RETAINED_PARENT = '8f29564f1804ecbb6f2401944b410f21029bbe7239e3aea4aa99bbf45714a160'
_ERRORS = (ArithmeticError, AssertionError, AttributeError, ImportError, KeyError,
           OSError, RuntimeError, SyntaxError, TypeError, ValueError)


def _pin(path: Path) -> str:
    digest = sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _file(path: Path) -> dict[str, Any] | None:
    return ({'path': path.name, 'bytes': path.stat().st_size, 'sha256': _pin(path)}
            if path.is_file() else None)


def _write(path: Path, value: dict[str, Any]) -> None:
    with path.open('xb') as stream:
        stream.write(saved._bytes(value))
        stream.flush()
        os.fsync(stream.fileno())


def _request(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    orbit._require(path == path.resolve() and path.is_file() and not path.is_symlink(),
                   'canonical continuous request')
    orbit._require(path.stat().st_size <= orbit.EXTRA_BYTES, 'bounded wrapper input')
    value = saved._read(path)
    orbit._require(set(value) == {'schema', 'method', 'admission_request'}
                   and value['schema'] == SCHEMA and value['method'] == METHOD,
                   'continuous wrapper schema/method')
    orbit._identity(value['admission_request'], 'original padded admission request')
    source = Path(value['admission_request']['path'])
    orbit._require(source.is_file() and not source.is_symlink()
                   and _pin(source) == value['admission_request']['sha256'],
                   'original padded admission request bytes')
    orbit._require(source.stat().st_size <= orbit.EXTRA_BYTES, 'bounded original admission input')
    admission = saved._read(source)
    orbit._require(admission['method'] == orbit.PADDED_EXACT_EPOCH_SPAN_METHOD
                   and admission['data_profile'] in ('retained', 'synthetic-qualification')
                   and 'continuation' in admission, 'explicit padded admission geometry')
    if admission['data_profile'] == 'retained':
        orbit._require(admission['continuation']['sha256'] == RETAINED_PARENT,
                       'fixed retained0401 block1 source')
    return value, admission


def _inputs(path: Path, request: dict[str, Any], admission: dict[str, Any]) -> dict[str, str]:
    paths = {path, Path(request['admission_request']['path'])}
    for key in ('capsules', 'references'):
        paths.update(Path(record['path']) for record in admission[key].values())
    paths.update(Path(admission[key]['path']) for key in
                 ('native_factory', 'restart', 'locality_evidence', 'continuation'))
    for key in ('source_sha256', 'scipy_source_sha256'):
        paths.update(Path(name) for name in admission[key])
    orbit._require(all(item == item.resolve() and item.is_file() and not item.is_symlink()
                       for item in paths), 'regular canonical frozen inputs')
    return {str(item): _pin(item) for item in sorted(paths)}


def _source_maps(admission: dict[str, Any]) -> None:
    orbit.entry._same(admission['source_sha256'], orbit.archive._sources(), 'continuous current source inventory')
    orbit.entry._same(admission['scipy_source_sha256'], orbit._scipy_sources(), 'continuous installed solver sources')
    factory = admission['native_factory']
    orbit.entry._same(_pin(Path(factory['path'])), factory['sha256'], 'continuous evaluator source')


def _frozen() -> dict[str, Any]:
    """Freeze tracked/untracked checkout files, including new source and tests."""
    repository = Path(__file__).resolve().parents[2]
    names = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=repository)
    return {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repository,
                                           text=True).strip(),
            'status': subprocess.check_output(['git', 'status', '--porcelain=v1'],
                                             cwd=repository, text=True),
            'files': {os.fsdecode(name): _pin(repository / os.fsdecode(name))
                      for name in sorted(set(names.split(b'\0'))) if name}}


def _worker(path: Path, output: Path) -> int:
    """Authenticate once under the original admission clock, then run unbounded."""
    started = time.monotonic()
    error: str | None = None
    passed = False
    try:
        owner = saved._read(output / 'owner-start.json')
        orbit._require(owner['pid'] == os.getppid() and owner['request_sha256'] == _pin(path),
                       'actual continuous supervisor/request join')
        wrapper, admission = _request(path)
        orbit._require(_inputs(path, wrapper, admission) == saved._read(output / 'input-before.json'),
                       'continuous worker frozen inputs')
        # load_bundle keeps its original padded method and original bounded
        # saved-only authentication clock. No old science entry is invoked.
        bundle = orbit.load_bundle(Path(wrapper['admission_request']['path']))
        if admission['data_profile'] == 'retained':
            proof = bundle['provenance']['continuation_source']
            orbit._require(bundle['seed']['id'] == 115 and proof['selected_row_id'] == 99,
                           'fixed retained genuine99/repeat115')
        _write(output / 'admission-bundle.json', bundle)
        from .research_continuous_shooting import solve
        from .research_continuous_audit import audit
        factory = orbit._factory(admission)
        solver = getattr(factory, '_e29_qualification_solver', None)
        orbit._require(solver is None or admission['data_profile'] == 'synthetic-qualification',
                       'injected solver only for explicit qualification')
        result = solve(bundle, output / 'science', factory=factory, solver=solver)
        error = result.get('first_error')
        orbit._require((output / 'science/input.json').read_bytes() == json.dumps(
                           bundle, sort_keys=True, allow_nan=False).encode(),
                       'literal original admission geometry in continuous trace')
        checked = audit(output / 'science')
        _write(output / 'independent-audit.json', checked)
        passed = (result['status'] == 'completed' and result['final_resources_verified'] is True
                  and checked['passed'] is True and checked['complete'] is True)
        if not passed and error is None:
            error = 'continuous producer or independent audit incomplete'
    except _ERRORS as exc:
        error = error or f'{type(exc).__name__}: {exc}'
        traceback.print_exc()
    finally:
        active = sys.exception()
        if active is not None:
            error = error or f'{type(active).__name__}: {active}'
        _write(output / 'worker-completion.json', {
            'schema': 'ariadna-continuous-shooting-worker-v1', 'method': METHOD,
            'pid': os.getpid(), 'parent_pid': os.getppid(), 'passed': passed,
            'first_error': error, 'started_s': started, 'finished_s': time.monotonic(),
            'admission_bundle': _file(output / 'admission-bundle.json'),
            'producer_result': _file(output / 'science/result.json'),
            'independent_audit': _file(output / 'independent-audit.json'),
            'scientific_acceptance': False, 'model_adopted': False,
            'continuous_safety_verified': False})
    return 0 if passed else 2


def run(path: Path, output: Path) -> int:
    """Supervise one real child without a research timeout or counter quota."""
    repository = Path(__file__).resolve().parents[2]
    orbit._require(output == output.resolve() and output.is_absolute()
                   and not output.is_relative_to(repository), 'fresh output outside checkout')
    output.mkdir(exist_ok=False)
    started = time.monotonic()
    error: str | None = None
    child: subprocess.Popen[bytes] | None = None
    child_exit: int | None = None
    interrupted: int | None = None
    before: dict[str, Any] | None = None
    inputs: dict[str, str] | None = None
    wrapper: dict[str, Any] | None = None
    admission: dict[str, Any] | None = None
    frozen = False
    old_handlers: dict[int, Any] = {}
    _write(output / 'owner-start.json', {
        'schema': 'ariadna-continuous-shooting-owner-start-v1', 'method': METHOD,
        'request': str(path), 'request_sha256': _pin(path) if path.is_file() else None,
        'pid': os.getpid(), 'started_s': started})

    def forward(signum: int, frame: Any) -> None:
        nonlocal interrupted
        interrupted = interrupted or signum
        if child is not None and child.poll() is None:
            child.send_signal(signum)

    try:
        wrapper, admission = _request(path)
        inputs = _inputs(path, wrapper, admission)
        _source_maps(admission)
        with (output / 'request.json').open('xb') as stream:
            stream.write(path.read_bytes())
            stream.flush()
            os.fsync(stream.fileno())
        with (output / 'admission-request.json').open('xb') as stream:
            stream.write(Path(wrapper['admission_request']['path']).read_bytes())
            stream.flush()
            os.fsync(stream.fileno())
        _write(output / 'input-before.json', inputs)
        before = _frozen()
        _write(output / 'frozen-before.json', before)
        if admission['data_profile'] == 'retained':
            orbit._require(before['status'] == '', 'clean retained continuous checkout')
        command = [sys.executable, '-I', '-B', '-m', 'space_nav.research_continuous_cli',
                   '--worker', str(path), str(output)]
        _write(output / 'child-invocation.json', {'argv': command, 'timeout_s': None,
                                                'research_limits': None})
        for signum in (signal.SIGINT, signal.SIGTERM):
            old_handlers[signum] = signal.signal(signum, forward)
        from .research_orbit_campaign import _exclusive
        with _exclusive(admission, output):
            with (output / 'worker.stdout.log').open('xb') as stdout, (output / 'worker.stderr.log').open('xb') as stderr:
                child = subprocess.Popen(command, stdout=stdout, stderr=stderr, start_new_session=True)
                _write(output / 'child-start.json', {'schema': 'ariadna-continuous-shooting-child-v1',
                       'pid': child.pid, 'parent_pid': os.getpid(), 'argv': command,
                       'started_s': time.monotonic()})
                if interrupted is not None:
                    child.send_signal(interrupted)
                child_exit = child.wait()
                for stream in (stdout, stderr):
                    stream.flush()
                    os.fsync(stream.fileno())
        if child_exit != 0:
            error = f'continuous worker exited {child_exit}'
        completion = output / 'worker-completion.json'
        if completion.is_file():
            record = saved._read(completion)
            orbit._require(record['pid'] == child.pid and record['parent_pid'] == os.getpid(),
                           'actual worker process identity')
            error = record['first_error'] or error
            orbit._require(child_exit != 0 or record['passed'] is True,
                           'successful worker completion')
        else:
            error = error or 'continuous worker completion missing'
    except _ERRORS as exc:
        error = error or f'{type(exc).__name__}: {exc}'
        traceback.print_exc()
    finally:
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            child_exit = child.wait()
        for signum, previous in old_handlers.items():
            signal.signal(signum, previous)
        active = sys.exception()
        if active is not None:
            error = error or f'{type(active).__name__}: {active}'
        try:
            after = _frozen()
            _write(output / 'frozen-after.json', after)
            after_inputs = (_inputs(path, wrapper, admission)
                            if wrapper is not None and admission is not None else {})
            _write(output / 'input-after.json', after_inputs)
            frozen = before is not None and before == after and inputs == after_inputs
            if admission is not None:
                _source_maps(admission)
            if not frozen:
                error = error or 'continuous checkout or inputs changed'
        except _ERRORS as exc:
            error = error or f'{type(exc).__name__}: {exc}'
        if interrupted is not None:
            error = error or f'continuous supervisor received signal {interrupted}'
        passed = child_exit == 0 and frozen and error is None
        _write(output / 'owner-completion.json', {
            'schema': 'ariadna-continuous-shooting-owner-v1', 'method': METHOD,
            'pid': os.getpid(), 'child_pid': None if child is None else child.pid,
            'request_sha256': _pin(output / 'request.json') if (output / 'request.json').is_file() else None,
            'admission_request_sha256': (_pin(output / 'admission-request.json')
                                         if (output / 'admission-request.json').is_file() else None),
            'child_exit_code': child_exit, 'interrupted_signal': interrupted,
            'passed': passed, 'first_error': error, 'frozen_checkout_unchanged': frozen,
            'started_s': started, 'finished_s': time.monotonic(),
            'frozen_before': _file(output / 'frozen-before.json'),
            'frozen_after': _file(output / 'frozen-after.json'),
            'input_before': _file(output / 'input-before.json'),
            'input_after': _file(output / 'input-after.json'),
            'child_start': _file(output / 'child-start.json'),
            'worker_completion': _file(output / 'worker-completion.json'),
            'stdout': _file(output / 'worker.stdout.log'), 'stderr': _file(output / 'worker.stderr.log'),
            'scientific_acceptance': False, 'model_adopted': False,
            'continuous_safety_verified': False})
    return 0 if passed else (128 + interrupted if interrupted is not None else 2)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('request', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    try:
        code = (_worker if args.worker else run)(args.request, args.output)
    except _ERRORS as exc:
        print(f'{type(exc).__name__}: {exc}', file=sys.stderr)
        return 2
    if not args.worker:
        print(json.dumps({'output': str(args.output), 'exit_code': code}, sort_keys=True))
    return code


if __name__ == '__main__':
    raise SystemExit(main())

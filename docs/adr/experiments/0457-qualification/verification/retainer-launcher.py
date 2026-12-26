"""Prepared one-shot retention launcher. Run only after reviewed positive fullMake."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

MANIFEST = Path('/private/tmp/e46-balanced-retain-command-01.json')
MANIFEST_SHA256 = '5f18fff7cd34c069327de80e1185b4979918eacb0d2a6c9be5d03ff24e983a36'
REPO = Path('/Users/agrudin/dev/my/ariadna')
ENV = os.environ | {'GIT_OPTIONAL_LOCKS': '0', 'PYTHONDONTWRITEBYTECODE': '1'}

def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            value.update(block)
    return value.hexdigest()

def read(path: Path):
    return json.loads(path.read_bytes())

def put(path: Path, value) -> None:
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')

def regular(path: Path) -> None:
    assert path.is_file() and not path.is_symlink() and path.resolve(strict=True) == path, str(path)

def main() -> None:
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
    regular(MANIFEST)
    assert sha(MANIFEST) == MANIFEST_SHA256
    manifest = read(MANIFEST)
    argv = manifest['retainer_argv']
    assert argv[:3] == [sys.executable, '-IB', '/private/tmp/e46-balanced-retain-qualification-01.py']
    for item in manifest['authority_inputs'] + manifest['focused_artifacts']:
        path = Path(item['path'])
        regular(path)
        assert sha(path) == item['sha256'], f'Prepared input changed: {path}'
    review = read(Path(manifest['review_descriptor']['path']))
    assert review['passed'] is review['reviewed'] is True
    assert any(v['path'] == argv[2] and v['sha256'] == manifest['helper_sha256'] for v in review['reviewed_inputs'])
    full = Path(manifest['full_root'])
    regular(full/'complete.json')
    assert read(full/'complete.json') == {'complete': True, 'exact_make_check_passed': True,
        'portable_and_live_passed': True, 'checkout_and_index_identical': True,
        'physical_native_fixture_count': 1, 'retained_mission_dispatch': False}
    result, started = read(full/'result.json'), read(full/'started.json')
    assert result['exit_code'] == 0 and result['interruption'] is None
    assert result['checkout_and_index_identical'] is result['complete_ordered_portable_and_live_summaries'] is True
    assert result['actual_remote_head'] == started['actual_remote_head'] == started['expected_remote_head'] == manifest['expected_remote_head']
    assert sha(full/'observer.py') == started['observer_sha256'] == manifest['observer_sha256']
    assert read(full/'snapshot-before.json') == read(full/'snapshot-after.json')
    # The helper itself rechecks every checkout byte/status/index/HEAD immediately
    # before its first repository write. No repository mutation precedes it here.
    output = Path(manifest['retention_output'])
    assert not output.exists() and not output.is_symlink()
    output.mkdir()
    start = time.monotonic()
    interruption = None
    child = None
    usage = None
    launch_error = None
    with (output/'stdout').open('xb') as stdout, (output/'stderr').open('xb') as stderr:
        try:
            child = subprocess.Popen(argv, cwd=REPO, env=ENV, stdout=stdout, stderr=stderr, start_new_session=True)
            put(output/'started.json', {'argv': argv, 'shell_display': manifest['retainer_shell_display'],
                'pid': child.pid, 'manifest_sha256': MANIFEST_SHA256,
                'helper_sha256': manifest['helper_sha256'], 'focused_artifact_count': manifest['focused_artifact_count'],
                'full_completion_sha256': sha(full/'complete.json'), 'full_result_sha256': sha(full/'result.json'),
                'environment_adjustments': {'GIT_OPTIONAL_LOCKS': '0', 'PYTHONDONTWRITEBYTECODE': '1'},
                'retainer_must_precede_repo_edits': True})
            try:
                _, status, usage = os.wait4(child.pid, 0)
            except BaseException as error:
                interruption = {'type': type(error).__name__, 'message': str(error)}
                try:
                    os.killpg(child.pid, signal.SIGINT)
                except ProcessLookupError:
                    pass
                _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
        except BaseException as error:
            launch_error = {'type': type(error).__name__, 'message': str(error)}
            if child is not None and child.returncode is None:
                try:
                    os.killpg(child.pid, signal.SIGINT)
                except ProcessLookupError:
                    pass
                _, status, usage = os.wait4(child.pid, 0)
                child.returncode = os.waitstatus_to_exitcode(status)
    elapsed = time.monotonic()-start
    final = {'argv': argv, 'exit_code': None if child is None else child.returncode,
        'interruption': interruption, 'launch_error': launch_error, 'elapsed_s': elapsed,
        'cpu_s': None if usage is None else usage.ru_utime+usage.ru_stime,
        'maximum_resident_set_size_bytes': None if usage is None else usage.ru_maxrss*(1 if sys.platform == 'darwin' else 1024),
        'resource_scope': 'Directly awaited retainer child; hashing/prelaunch validation excluded; not fullMake or science resources',
        'manifest_sha256': MANIFEST_SHA256, 'helper_sha256': manifest['helper_sha256'],
        'focused_artifact_count': manifest['focused_artifact_count'],
        'retained_mission_dispatch': False, 'receipt_replayed_by_launcher': False,
        'claims_consumed_by_launcher': False, 'native_recollected_by_launcher': False,
        'partial_retention_must_be_preserved_on_failure': True}
    put(output/'result.json', final)
    print(json.dumps(final, sort_keys=True), flush=True)
    if launch_error is not None or interruption is not None or child is None or child.returncode != 0:
        raise SystemExit(1)

if __name__ == '__main__':
    main()

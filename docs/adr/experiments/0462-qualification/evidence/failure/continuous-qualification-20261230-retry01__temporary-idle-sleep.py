"""Manual transient power-only job; no scientific dispatch or source mutation."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import plistlib
import re
import subprocess
import sys
import time

from space_nav.research_e47 import owner

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'sleep-inhibitor-full-01'
OBSERVER = ROOT / 'supervisor/observer-start.json'
LABEL = 'org.ariadna.e47.continuous.fullqualification.sleep.20261230.02'
TARGET = 'gui/' + str(os.getuid()) + '/' + LABEL
CAFFEINATE = Path('/usr/bin/caffeinate')


def raw(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def pin(path):
    with path.open('rb') as stream:
        return {'path': str(path), 'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}


def put(path, value):
    with path.open('xb') as stream:
        stream.write(raw(value))
        stream.flush()
        os.fsync(stream.fileno())


def command(folder, name, argv):
    started = time.monotonic()
    value = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, check=False)
    for key, data in (('stdout', value.stdout), ('stderr', value.stderr)):
        with (folder / (name + '.' + key)).open('xb') as stream:
            stream.write(data)
    receipt = {'argv': argv, 'returncode': value.returncode, 'elapsed_s': time.monotonic() - started,
        'stdout': pin(folder / (name + '.stdout')), 'stderr': pin(folder / (name + '.stderr'))}
    put(folder / (name + '.process.json'), receipt)
    return value


def start():
    assert not OUT.exists()
    OUT.mkdir()
    expected = json.loads(OBSERVER.read_bytes())['identity']
    assert len(sys.argv) == 3 and expected['pid'] == int(sys.argv[2])
    actual = owner.identity(int(sys.argv[2]))
    assert actual == expected and actual['ppid'] == 1
    assert actual['argv'][1:3] == ['-I', str(Path('/Users/agrudin/dev/my/ariadna/src/space_nav/research_e47/one_shot.py'))]
    put(OUT / 'observer-before.json', {'expected': expected, 'actual': actual, 'source': pin(OBSERVER)})
    assertions = command(OUT, 'assertions-before', ['/usr/bin/pmset', '-g', 'assertions'])
    assert assertions.returncode == 0 and b'(caffeinate)' not in assertions.stdout
    absent = command(OUT, 'job-before', ['/bin/launchctl', 'print', TARGET])
    assert absent.returncode == 113 and absent.stdout == b''
    missing = f'Bad request.\nCould not find service "{LABEL}" in domain for user gui: {os.getuid()}\n'
    assert absent.stderr == missing.encode()
    argv = [str(CAFFEINATE), '-i', '-w', str(actual['pid'])]
    spec = {'Label': LABEL, 'ProgramArguments': argv, 'WorkingDirectory': str(OUT),
        'StandardOutPath': str(OUT / 'caffeinate.stdout'), 'StandardErrorPath': str(OUT / 'caffeinate.stderr'),
        'RunAtLoad': False, 'KeepAlive': False, 'LaunchOnlyOnce': True,
        'AbandonProcessGroup': False, 'ProcessType': 'Standard'}
    with (OUT / 'job.plist').open('xb') as stream:
        stream.write(plistlib.dumps(spec))
    put(OUT / 'plan.json', {'schema': 'ariadna-e47-temporary-idle-sleep-assertion-v1',
        'scope': 'Current full Make qualification only; no science launch or claim.',
        'observer': actual, 'argv': argv, 'launchctl_target': TARGET, 'job': pin(OUT / 'job.plist'),
        'caffeinate': pin(CAFFEINATE), 'runtime': owner.runtime(),
        'request': pin(Path('/Users/agrudin/dev/my/ariadna/docs/adr/experiments/0460/authorization-update/user-request.txt')),
        'source': pin(Path(__file__).resolve()), 'temporary_settings_only': True,
        'changes_system_sleep_configuration': False, 'restart_or_schedule': False,
        'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()})
    loaded = False
    try:
        assert command(OUT, 'bootstrap', ['/bin/launchctl', 'bootstrap', 'gui/' + str(os.getuid()),
            str(OUT / 'job.plist')]).returncode == 0
        loaded = True
        idle = command(OUT, 'loaded-idle', ['/bin/launchctl', 'print', TARGET])
        assert idle.returncode == 0 and b'state = not running' in idle.stdout and b'runs = 0' in idle.stdout
        assert owner.identity(actual['pid']) == actual
        assert command(OUT, 'kickstart', ['/bin/launchctl', 'kickstart', TARGET]).returncode == 0
        time.sleep(0.2)
        job = command(OUT, 'job-running', ['/bin/launchctl', 'print', TARGET])
        found = re.findall(rb'(?m)^\s*pid = (\d+)\s*$', job.stdout)
        assert job.returncode == 0 and len(found) == 1
        power = owner.identity(int(found[0]))
        assert power['ppid'] == 1 and power['executable'] == str(CAFFEINATE) and power['argv'] == argv
        assert owner.identity(actual['pid']) == actual
        assertions = command(OUT, 'assertions-running', ['/usr/bin/pmset', '-g', 'assertions'])
        assert assertions.returncode == 0
        assert re.search(rb'pid ' + str(power['pid']).encode() + rb'\(caffeinate\):.*PreventUserIdleSystemSleep', assertions.stdout)
        put(OUT / 'started.json', {'schema': 'ariadna-e47-temporary-idle-sleep-started-v1',
            'observer': actual, 'power_process': power, 'plan': pin(OUT / 'plan.json'),
            'actual_parent_pid_is_launchd': True, 'qualified_observer_argv_unchanged': True,
            'assertion_observed': True, 'native_integrations': 0, 'claims_consumed': 0,
            'checkout_writes': 0, 'settings_changed': False,
            'cleanup': 'After exact observer exits, run this same helper finish; verify assertion/PID gone and bootout job.'})
    except BaseException as error:
        put(OUT / 'start-failure.json', {'type': type(error).__name__, 'message': str(error)})
        if loaded:
            command(OUT, 'failed-bootout', ['/bin/launchctl', 'bootout', TARGET])
        raise
    print(json.dumps({'started': pin(OUT / 'started.json'), 'power_pid': power['pid'],
        'observer_pid': actual['pid'], 'scientific_launch': False, 'checkout_writes': 0}, indent=2))


def finish():
    finished = OUT / 'finished'
    assert not finished.exists()
    finished.mkdir()
    started = json.loads((OUT / 'started.json').read_bytes())
    expected = started['observer']
    try:
        actual = owner.identity(expected['pid'])
    except ValueError:
        actual = None
    assert actual != expected, 'Exact full qualification observer is still active'
    put(finished / 'observer-after.json', {'original': expected, 'current': actual,
        'original_observer_exited': True})
    job = command(finished, 'job-before-cleanup', ['/bin/launchctl', 'print', TARGET])
    assert job.returncode in (0, 113) and not re.search(rb'(?m)^\s*pid = \d+\s*$', job.stdout)
    assertions = command(finished, 'assertions-after', ['/usr/bin/pmset', '-g', 'assertions'])
    assert assertions.returncode == 0 and not re.search(rb'pid ' + str(started['power_process']['pid']).encode()
        + rb'\(caffeinate\):', assertions.stdout)
    code = command(finished, 'bootout', ['/bin/launchctl', 'bootout', TARGET]).returncode
    assert code in (0, 3)
    absent = command(finished, 'job-absent', ['/bin/launchctl', 'print', TARGET])
    assert absent.returncode == 113 and absent.stdout == b''
    put(finished / 'result.json', {'schema': 'ariadna-e47-temporary-idle-sleep-cleanup-v1',
        'started': pin(OUT / 'started.json'), 'original_observer_exited': True,
        'pid_bound_assertion_released': True, 'job_absent': True, 'bootout_returncode': code,
        'settings_changed': False, 'checkout_writes': 0, 'claims_consumed': 0})
    print(json.dumps({'cleanup': pin(finished / 'result.json')}, indent=2))


assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
assert sys.version_info[:3] == (3, 12, 14)
if __name__ == '__main__':
    assert sys.argv[1:] == ['finish'] or (len(sys.argv) == 3 and sys.argv[1] == 'start')
    (start if sys.argv[1] == 'start' else finish)()

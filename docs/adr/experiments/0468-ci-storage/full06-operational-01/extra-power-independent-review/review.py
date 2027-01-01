"""One read-only maintained process-identity check of an already-started actor."""
import ast
import hashlib
from importlib.abc import MetaPathFinder
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import time

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
P = B / 'full06-extra-system-sleep-assertion-01'
OUT = Path(__file__).parent
START = B / 'full06-extra-power-start.py'
CONTROLLER = REPO / 'scripts/e47_qualification_owner.py'
IDENTITY = REPO / 'src/space_nav/research_e47/owner.py'
attempts = []


class NoScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'}:
            attempts.append(fullname)
            raise RuntimeError('scientific import refused: ' + fullname)


def audit(event, args):
    if event in {'subprocess.Popen', 'os.system', 'os.kill', 'os.killpg', 'socket.connect'}:
        raise RuntimeError('non-readonly operation refused: ' + event)
    if event == 'open':
        name, mode, flags = args
        writing = (type(mode) is str and any(c in mode for c in 'wax+')) or (type(flags) is int and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
        if writing:
            assert isinstance(name, (str, bytes, os.PathLike)) and Path(os.fsdecode(name)).parent == OUT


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


assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
sys.meta_path.insert(0, NoScience())
sys.addaudithook(audit)
assert sha(CONTROLLER) == '960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc'
assert sha(IDENTITY) == 'd8da57d560ea4b51dcf9e7490d5a7318b2cd87fdc151dcb89f28fca2a29a3c86'
start_source = START.read_text()
tree = ast.parse(start_source)
assert "identity['birth'] == [1798771547, 610622]" in start_source
assert "batt.returncode == 0 and b\"Now drawing from 'AC Power'\" in batt.stdout" in start_source
assert start_source.index("identity['birth'] ==") < start_source.index('batt = subprocess.run') < start_source.index('P.mkdir()') < start_source.index('os.execv(')
assert "['/usr/bin/caffeinate', '-s', '-w', '46628']" in start_source
assert not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in {'kill', 'killpg', 'launch', 'freeze', 'supervise'} for n in ast.walk(tree))
start = read(P / 'start.json')
assert start['argv'] == ['/usr/bin/caffeinate', '-s', '-w', '46628']
assert start['batt_returncode'] == 0 and start['settings_changes'] is False
assert start['app_coalition_independence_claimed_for_this_extra_actor'] is False
assert start['recorder_pid'] == 53257 and start['watched_identity']['pid'] == 46628
assert start['watched_identity']['birth'] == [1798771547, 610622]
assert b"Now drawing from 'AC Power'" in (P / 'batt.stdout').read_bytes() and (P / 'batt.stderr').read_bytes() == b''
raw = read(P / 'assertions-after-01.process.json')
assert raw['argv'] == ['/usr/bin/pmset', '-g', 'assertions'] and raw['returncode'] == raw['raw_wait_status'] == 0
assert raw['stdout_sha256'] == sha(P / 'assertions-after-01.stdout') and raw['stderr_sha256'] == sha(P / 'assertions-after-01.stderr')
assert (P / 'assertions-after-01.stderr').read_bytes() == b''
assertions = (P / 'assertions-after-01.stdout').read_text()
assert re.search(r'^\s+PreventSystemSleep\s+1\s*$', assertions, re.M)
assert re.search(r'^\s+PreventUserIdleSystemSleep\s+1\s*$', assertions, re.M)
assert 'pid 53260(caffeinate)' in assertions and 'pid 46633(caffeinate)' in assertions
assert assertions.count('Created for PID: 46628.') == 2
spec = importlib.util.spec_from_file_location('extra_power_actual_identity_readonly', CONTROLLER)
assert spec is not None and spec.loader is not None
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.configure_installation(B / 'qualification-owner-installation-01')
identities = {str(pid): module.identity(pid) for pid in (53260, 53257, 46628, 46633)}
actor, recorder, watched, original = (identities[str(pid)] for pid in (53260, 53257, 46628, 46633))
assert watched == start['watched_identity']
assert actor['pid'] == 53260 and actor['ppid'] == 53257 and actor['executable'] == '/usr/bin/caffeinate'
assert actor['argv'] == start['argv'] and actor['birth'][0] >= start['time_ns'] // 10**9
assert recorder['argv'][1:3] == ['-IB', str(B / 'hosted-ci-status-20261230-01/record-command.py')]
assert recorder['argv'][3:] == [str(P / 'assertion'), *start['argv']]
assert original['argv'] == ['/usr/bin/caffeinate', '-i', '-w', '46628']
assert original['birth'] == [1798771547, 731180]
assert module.identity(53260) == actor and module.identity(46628) == watched
assert attempts == []
assert not (P / 'assertion.process.json').exists()
pins = {str(path): desc(path) for path in [START, CONTROLLER, IDENTITY, P / 'start.json', P / 'batt.stdout', P / 'batt.stderr',
        P / 'assertions-after-01.process.json', P / 'assertions-after-01.stdout', P / 'assertions-after-01.stderr']}
report = {
    'schema': 'ariadna-full06-extra-system-sleep-assertion-independent-actual-review-v1',
    'actual_readonly_check_passed': True, 'observed_time_ns': time.time_ns(), 'input_pins': pins,
    'maintained_identities': identities, 'actor_kernel_birth': actor['birth'],
    'watched_exact_birth_matches_start_guard': True, 'actor_exact_argv_and_recorder_parent_match': True,
    'poststart_pmset': {'PreventSystemSleep': 1, 'PreventUserIdleSystemSleep': 1,
        'extra_actor': 53260, 'original_idle_actor': 46633, 'both_on_behalf_of': 46628},
    'original_idle_identity_unchanged': True, 'extra_actor_app_coalition_independence_claimed': False,
    'self_ending_by_existing_PID_w': True, 'actual_extra_actor_terminal_receipt_present': False,
    'actual_extra_actor_exit': 'pending; no success or cleanup exit inferred from a live process',
    'scientific_import_attempts': attempts, 'scientific_native_or_qualification_actions': 0,
    'signals_or_settings_changes': 0, 'canonical_writes': 0, 'second_actor_started': False,
    'limits': ['Only the already-started extra actor/recorder/watched observer/original idle actor were queried through the maintained process identity reader.',
        'Extra actor is a temporary auxiliary assertion, not a new qualified native owner or proof of app coalition independence.',
        'The actual -w natural exit remains pending; root must collect its original recorder terminal receipt after the watched observer exits.',
        'Source184/index full freeze proof remains the existing maintained proof; no redundant full inventory/native payload reread was performed.',
        'The reason Maintenance Sleep was previously allowed remains unknown; this actual admission proves assertion state and process identity, not that every future forced sleep is prevented.']}
put('report.json', report)
print(json.dumps({'report': desc(OUT / 'report.json'), 'actor_kernel_birth': actor['birth'], 'actual_exit': 'pending'}, sort_keys=True))

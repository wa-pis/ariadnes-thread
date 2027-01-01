"""Start a self-ending extra system-sleep assertion for this existing Full06 only."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

W = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
P = W / 'full06-extra-system-sleep-assertion-01'
OWNER = Path('/Users/agrudin/dev/my/ariadna/scripts/e47_qualification_owner.py')
PY = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12'
assert sys.flags.isolated and sys.flags.dont_write_bytecode
assert hashlib.sha256(OWNER.read_bytes()).hexdigest() == '960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc'
spec = importlib.util.spec_from_file_location('extra_power_identity_only', OWNER)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.configure_installation(str(W / 'qualification-owner-installation-01'))
identity = module.identity(46628)
assert identity['birth'] == [1798771547, 610622]
batt = subprocess.run(['/usr/bin/pmset', '-g', 'batt'], capture_output=True, check=False)
assert batt.returncode == 0 and b"Now drawing from 'AC Power'" in batt.stdout
assert not P.exists()
P.mkdir()
for name, raw in (('batt.stdout', batt.stdout), ('batt.stderr', batt.stderr)):
    with (P / name).open('xb') as stream:
        stream.write(raw)
record = {'time_ns': time.time_ns(), 'watched_identity': identity,
          'recorder_pid': os.getpid(), 'argv': ['/usr/bin/caffeinate', '-s', '-w', '46628'],
          'batt_returncode': batt.returncode, 'settings_changes': False,
          'purpose': 'Extra temporary assertion only; existing qualified owner and idle assertion remain active.',
          'app_coalition_independence_claimed_for_this_extra_actor': False}
with (P / 'start.json').open('x') as stream:
    json.dump(record, stream, sort_keys=True, indent=2)
    stream.write('\n')
os.execv(PY, [PY, '-IB', str(W / 'hosted-ci-status-20261230-01/record-command.py'),
             str(P / 'assertion'), '/usr/bin/caffeinate', '-s', '-w', '46628'])

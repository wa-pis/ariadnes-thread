"""Manually bootstrap, observe idle and kick only this prepared full-test job."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy

root = Path(__file__).resolve().parent
helper = root / 'temporary-idle-sleep.py'
assert hashlib.sha256(helper.read_bytes()).hexdigest() == '5404c4a137981d5888214ebc2897e46d1e1bc0a0164f8b990313e2d0c2f80093'
functions = runpy.run_path(str(helper), run_name='reuse_completed_command_recorder_only')
command, put, pin = (functions[name] for name in ('command', 'put', 'pin'))
preparation = json.loads((root / 'owner-preparation.json').read_bytes())
target = 'gui/' + str(os.getuid()) + '/org.ariadna.e47.continuous.fullqualification.20261230.03'
assert preparation['launchctl_target'] == target
for name in ('plan', 'job'):
    assert pin(Path(preparation[name]['path'])) == preparation[name]
output = root / 'launch-01'
output.mkdir()
absent = command(output, 'print-before', ['/bin/launchctl', 'print', target])
assert absent.returncode == 113 and absent.stdout == b''
bootstrap = command(output, 'bootstrap', ['/bin/launchctl', 'bootstrap', 'gui/' + str(os.getuid()), preparation['job']['path']])
assert bootstrap.returncode == 0
idle = command(output, 'loaded-idle', ['/bin/launchctl', 'print', target])
assert idle.returncode == 0 and b'state = not running' in idle.stdout
assert re.search(rb'(?m)^\s*runs = 0\s*$', idle.stdout)
assert not re.search(rb'(?m)^\s*pid = \d+\s*$', idle.stdout)
put(output / 'idle-proof.json', {'schema': 'ariadna-e47-full-loaded-idle-v1',
    'target': target, 'runs_observed': 0, 'active_pid_observed': False,
    'plan': preparation['plan'], 'job': preparation['job'],
    'raw_loaded_idle': pin(output / 'loaded-idle.stdout'), 'checkout_writes': 0,
    'scientific_authority': False})
kick = command(output, 'kickstart', ['/bin/launchctl', 'kickstart', target])
assert kick.returncode == 0
put(output / 'result.json', {'target': target, 'bootstrap_returncode': 0,
    'kickstart_returncode': 0, 'observed_loaded_idle_before_kick': True,
    'checkout_writes': 0, 'scientific_claims_consumed': 0})
print(json.dumps(pin(output / 'result.json'), indent=2))

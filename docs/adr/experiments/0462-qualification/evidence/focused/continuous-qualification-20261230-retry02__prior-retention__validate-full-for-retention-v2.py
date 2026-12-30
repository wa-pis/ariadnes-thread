"""Read-only final Make/freeze validation v2: durable exit0 plus loaded0 or exact absent113."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
import subprocess
import sys

Q = Path(__file__).resolve().parent
REPO = Path('/Users/agrudin/dev/my/ariadna')
EXPECTED_SOURCE = '9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c'
assert len(sys.argv) == 2 and re.fullmatch('[0-9a-f]{64}', sys.argv[1])
RETAINER_SHA = sys.argv[1]
assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
assert sys.version_info[:3] == (3, 12, 14)

def read(p):
    return json.loads(p.read_bytes())

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

assert sha(Q / 'retain-e47.py') == RETAINER_SHA
module = runpy.run_path(str(Q / 'retain-e47.py'), run_name='retention_read_only')
entry = module['entry']
before, after, result = (read(Q / n) for n in ('before.json', 'after.json', 'result.json'))
assert before == after
assert result['exit_code'] == 0 and result['frozen_checkout'] is True
assert set(result['log_sha256']) == {'make.stdout', 'make.stderr'}
assert all(sha(Q / name) == pin for name, pin in result['log_sha256'].items())
assert read(Q / 'started.json')['command'] == module['COMMAND']
module['frozen'](REPO, before)
start = read(Q / 'supervisor/observer-start.json')
spawn = read(Q / 'supervisor/worker-spawn.json')
end = read(Q / 'supervisor/observer-exit.json')
assert end['returncode'] == end['raw_wait_status'] == 0
assert start['identity'] == spawn['observer_identity'] == end['observer_identity']
assert spawn['worker_pid'] == end['worker_pid']
assert start['plan_sha256'] == spawn['plan_sha256'] == sha(Q / 'supervisor/plan.json')
assert end['worker_stdout_sha256'] == sha(Q / 'supervisor/worker.stdout')
assert end['worker_stderr_sha256'] == sha(Q / 'supervisor/worker.stderr')
assert not (Q / 'supervisor/cancel-request.json').exists()
try:
    current_observer = entry.owner.identity(start['identity']['pid'])
except ValueError:
    current_observer = None
assert current_observer != start['identity'], 'Original observer has not exited yet'
job = subprocess.run(['/bin/launchctl', 'print', 'gui/' + str(os.getuid()) + '/org.ariadna.e47.continuous.fullqualification.20261230.02'],
    stdin=subprocess.DEVNULL, capture_output=True, check=False)
if job.returncode == 0:
    assert not re.search(rb'(?m)^\s*pid = \d+\s*$', job.stdout)
    assert re.search(rb'(?m)^\s*last exit code = 0\s*$', job.stdout)
    launchctl_outcome = 'loaded completed job; launchctl last exit code0 observed'
else:
    missing = ('Bad request.\nCould not find service \"org.ariadna.e47.continuous.fullqualification.20261230.02\" in domain for user gui: '
        + str(os.getuid()) + '\n').encode()
    assert job.returncode == 113 and job.stdout == b'' and job.stderr == missing
    launchctl_outcome = 'completed LaunchOnlyOnce job absent113; no launchctl last-exit claim'
text = (Q / 'make.stdout').read_text(errors='replace')
lines = re.findall(r'^\d+ passed[^\n]* in \d+(?:\.\d+)?s(?: \([^\n]+\))?$', text, re.MULTILINE)
assert len(lines) == 2, lines
portable, live = map(module['suite'], lines)
assert live['skipped'] == live['xfailed'] == portable['xfailed'] == 0
assert portable['deselected'] == live['passed']
assert live['deselected'] == portable['passed'] + portable['skipped']
command = '/opt/homebrew/Caskroom/miniforge/base/bin/conda run --no-capture-output -n space-nav python -m pytest -q -ra '
positions = [text.index(command + '--offline\n'), text.index(lines[0]), text.index(command + '-m live\n'), text.index(lines[1])]
assert positions == sorted(set(positions))
assert text.count(command + '--offline\n') == text.count(command + '-m live\n') == 1
boundary = entry.NativeBoundary()
bundle = boundary.saved(REPO)
inventory = entry.inventory(REPO, boundary, bundle)
assert inventory == read(Q / 'source-review-01/data/inventory.json')
assert len(inventory['inputs']['sources']) == 183
assert module['digest'](inventory['inputs']['sources']) == EXPECTED_SOURCE
assert entry.owner.runtime() == inventory['lifecycle_runtime']
assert before['owner_runtime'] == inventory['lifecycle_runtime']
assert before['scientific_runtime'] == inventory['inputs']['runtime']
assert before['sources'] == inventory['inputs']['sources']
assert result['raw_wait_status'] == 0 and result['source_count'] == 183
assert result['source_sha256'] == EXPECTED_SOURCE
assert result['owner_runtime_unchanged'] is result['scientific_runtime_unchanged'] is True
for name, pin in before['external_input_sha256'].items():
    assert sha(Path(name)) == pin, name
review = read(Q / 'source-review-01/data/source-api-review.json')
assert review['schema'] == 'ariadna-e47-source-api-review-v1'
assert review['compatibility'] == inventory['source_compatibility']
assert all(review[k] is True for k in ('reviewed', 'passed', 'physical_helpers_settings_and_gates_unchanged', 'numerical_policy_change_explicit'))
fixed = module['fixture'](Q, 'test_frozen_ignition_clock_ori*', 'native-controls-pack.json')
dynamic = module['fixture'](Q, 'test_dynamic_native_prefix_*', 'dynamic-native-controls-pack.json', fixed.parent)
assert not (REPO / 'docs/adr/experiments/0462-qualification').exists()
assert not (REPO / 'docs/adr/experiments/0462-qualification.json').exists()
assert not any(n.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'} for n in sys.modules)
print(json.dumps({'schema': 'ariadna-e47-root-final-read-only-validation-v2', 'passed': True,
    'frozen_checkout': True, 'permanent_claims_unchanged': True, 'source_sha256': EXPECTED_SOURCE,
    'portable': portable, 'live': live, 'make_result': result,
    'original_observer_exited': True, 'observer_child_returncode': end['returncode'],
    'observer_launchctl_stdout': job.stdout.decode(), 'observer_launchctl_stderr': job.stderr.decode(),
    'observer_launchctl_returncode': job.returncode, 'observer_launchctl_outcome': launchctl_outcome,
    'fixed_package': str(fixed / 'native-controls-pack.json'),
    'dynamic_package': str(dynamic / 'dynamic-native-controls-pack.json'), 'same_pytest_generation': True,
    'native_collection_repeated': False, 'scientific_imports': [], 'claims_consumed': 0,
    'checkout_writes': 0}, sort_keys=True, indent=2))

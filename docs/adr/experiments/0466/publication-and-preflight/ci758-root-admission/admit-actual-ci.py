"""Bind root's actual reviewed CI758 terminal success to the current checkout."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
repo = Path('/Users/agrudin/dev/my/ariadna')
base = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
out = Path(__file__).parent
raw = base / 'exact-head-hosted-ci-monitor-01/observation-0224'
head = '6f523137e440defc64d8fa38eab77f4c5bedfa34'

def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()

def pin(path):
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}

def put(name, value):
    path = out / name
    with path.open('xb') as stream:
        stream.write(encode(value))
    return pin(path)

run_pin = pin(raw / 'run.stdout')
jobs_pin = pin(raw / 'jobs.stdout')
assert run_pin['sha256'] == '6f5685f0aec3ee11e92e28aca67ff55ef4cdef656ecfbe95d4c57fc871afd8ed'
assert jobs_pin['sha256'] == 'efcd186975cfc1d314c5e06fcdfcd6146a514cfd7914aa1edc623ffd0948253b'
for name in ('run', 'jobs'):
    receipt = json.loads((raw / (name + '.process.json')).read_bytes())
    assert receipt['raw_wait_status'] == receipt['returncode'] == 0
    assert receipt['stdout_sha256'] == pin(raw / (name + '.stdout'))['sha256']
run = json.loads((raw / 'run.stdout').read_bytes())
jobs = json.loads((raw / 'jobs.stdout').read_bytes())['jobs']
expected_jobs = {'Python quality': 163827900018, 'live regression': 163827900319,
    'portable regression': 163827900523, 'Python quality and scientific tests': 163963073335}
assert run['status'] == 'completed' and run['conclusion'] == 'success'
assert run['head_sha'] == head and run['event'] == 'push' and run['head_branch'] == 'dev'
assert {row['name']: row['id'] for row in jobs} == expected_jobs
assert all(row['status'] == 'completed' and row['conclusion'] == 'success' for row in jobs)
remote = subprocess.run(['/usr/bin/git', '--no-optional-locks', 'ls-remote', '--heads',
    'origin', 'refs/heads/dev'], cwd=repo, capture_output=True, check=True).stdout
assert remote == (head + '\trefs/heads/dev\n').encode()
with (out / 'actual-remote.stdout').open('xb') as stream:
    stream.write(remote)
common = {'repository': 'wa-pis/ariadnes-thread', 'workflow_name': 'CI',
    'workflow_path': '.github/workflows/ci.yml', 'workflow_id': 352026617,
    'published_head': head, 'run_id': 52917024781, 'run_attempt': 1}
review = {**common, 'schema': 'ariadna-e47-hosted-ci-root-review-v1',
    'reviewer_role': 'root', 'metadata_origin': 'actual-github-actions-api',
    'reviewed': True, 'passed': True,
    'workflow_sha256': 'bbb60fe364c3eb4f53efe36038c15e56accb1837f37578df2eb54ce604c3bd60',
    'run_metadata': run_pin, 'jobs_metadata': [jobs_pin], 'required_job_ids': expected_jobs}
review_pin = put('root-review.json', review)
verdict = {**common, 'schema': 'ariadna-e47-hosted-ci-root-verdict-v1', 'passed': True,
    'run_metadata': run_pin, 'jobs_metadata': [jobs_pin], 'root_review': review_pin}
verdict_pin = put('root-verdict.json', verdict)
validator = base / 'pareto-integration-01/hosted-ci-gate-current.py'
assert pin(validator)['sha256'] == '9b87c05403367b834ff0d1f01dd72e6e04ae00f7c296ee2b204cef6a8775b620'
spec = importlib.util.spec_from_file_location('e47_actual_ci_gate', validator)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
binding = module.validate_ci(repo, head, verdict_pin)
binding_pin = put('binding.json', binding)
print(json.dumps({'actual_remote': pin(out / 'actual-remote.stdout'),
    'root_review': review_pin, 'verdict': verdict_pin, 'binding': binding_pin,
    'all_four_exact_head_jobs_successfully_authenticated': True}, sort_keys=True))

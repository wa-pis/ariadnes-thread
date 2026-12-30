"""External wrapper checks: no bootstrap, kickstart or Make invocation."""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
REPO = Path('/Users/agrudin/dev/my/ariadna')
ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / 'checks-final'
PROOF = Path('/Users/agrudin/ariadna/e47-implementation-20261229/lifecycle/qualified-03/proof.json')
sys.path.insert(0, str(REPO / 'src'))
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import read
from space_nav.research_e47 import owner
from space_nav.research_e47.__main__ import sources
OUT.mkdir()
before = sources(REPO)
app = owner.identity(68882)
(OUT/'observed-client.json').write_bytes(encode({'identity': app,
    'executable_sha256': file_sha256(Path(app['executable'])), 'observed_time_ns': time.time_ns()}))
def fresh(name: str) -> Path:
    folder = OUT/name
    folder.mkdir()
    for script in ('prepare-full-owner.py', 'run-full.py'):
        shutil.copyfile(ROOT/script, folder/script)
    target = folder/'source-review-01/data/inventory.json'
    target.parent.mkdir(parents=True)
    shutil.copyfile(ROOT/'source-review-01/data/inventory.json', target)
    return folder
def run(folder: Path, script: str, args: list[str], env: dict[str, str] | None = None) -> dict:
    argv = [owner.runtime()['executable'], '-IB', str(folder/script), *args]
    started = time.monotonic()
    with (folder/'stdout').open('xb') as stdout, (folder/'stderr').open('xb') as stderr:
        child = subprocess.Popen(argv, cwd=REPO, stdout=stdout, stderr=stderr,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1') | (env or {}))
        _, status, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
    value = {'argv': argv, 'returncode': child.returncode, 'raw_wait_status': status,
        'elapsed_s': time.monotonic()-started, 'cpu_s': usage.ru_utime+usage.ru_stime,
        'stdout_sha256': file_sha256(folder/'stdout'), 'stderr_sha256': file_sha256(folder/'stderr')}
    (folder/'process.json').write_bytes(encode(value))
    return value
results = []
valid = fresh('fresh-client-preparation')
r = run(valid, 'prepare-full-owner.py', [str(PROOF), str(app['pid'])])
assert r['returncode'] == 0, (valid/'stderr').read_text()
plan = read(valid/'supervisor/plan.json')
assert plan['interactive_app_identity'] == app
assert plan['qualification_sha256'] == digest({'purpose': 'full Make qualification only', 'sources': before})
assert plan['proposal_sha256'] == file_sha256(valid/'run-full.py')
results.append({'case': 'fresh real client preparation, no launch', 'passed': True, 'process': r})
for name, args, message in (
    ('missing-pid', [str(PROOF)], 'explicitly observed current client PID'),
    ('wrong-executable', [str(PROOF), str(os.getpid())], 'current interactive client executable differs')):
    folder = fresh(name)
    r = run(folder, 'prepare-full-owner.py', args)
    assert r['returncode'] != 0 and message in (folder/'stderr').read_text()
    assert not (folder/'supervisor').exists()
    results.append({'case': name, 'passed': True, 'process': r})
for name in ('source-marker', 'recorder-pin', 'source-fingerprint'):
    folder = fresh(name)
    (folder/'supervisor').mkdir()
    altered = copy.deepcopy(plan)
    altered.update(output=str(folder/'supervisor'), argv=[owner.runtime()['executable'], '-IB',
        str(folder/'run-full.py'), str(PROOF)], proposal_sha256=file_sha256(folder/'run-full.py'))
    if name == 'source-marker': altered['qualification_sha256'] = '0'*64
    elif name == 'recorder-pin': altered['proposal_sha256'] = '0'*64
    else:
        path = folder/'run-full.py'
        path.write_text(path.read_text().replace(digest(before), '0'*64))
    path = folder/'supervisor/plan.json'
    path.write_bytes(encode(altered))
    r = run(folder, 'run-full.py', [str(PROOF)], {'ARIADNA_ONE_SHOT_PLAN': str(path)})
    message = (folder/'stderr').read_text()
    assert r['returncode'] != 0 and ('plan source, recorder or concrete operands differ' in message
                                    or 'reviewed183 source fingerprint' in message)
    assert not (folder/'started.json').exists() and not (folder/'make.stdout').exists()
    results.append({'case': name, 'passed': True, 'process': r})
assert sources(REPO) == before and not list(OUT.rglob('observer-start.json'))
value = {'schema': 'ariadna-e47-external-wrapper-checks-v1', 'passed': True, 'cases': results,
    'source_count': len(before), 'source_sha256': digest(before), 'source_unchanged': True,
    'explicit_client_pid': app['pid'], 'owner_runtime': owner.runtime(),
    'launches': 0, 'make_invocations': 0, 'native_science': 0, 'claims': 0, 'canonical_writes': 0,
    'limits': ['Valid preparation writes an isolated plan/plist only',
               'Actual launchd ownership remains a launch-time gate; no actual supervisor job launched']}
(OUT/'result.json').write_bytes(encode(value))
print(json.dumps({'passed': True, 'cases': len(results), 'source_sha256': digest(before)}))

"""Retain one cold static/propose/check sequence and its process resources."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).resolve().parent
repo = Path('/Users/agrudin/dev/my/ariadna')
python = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12'
assert len(sys.argv) == 2
source = Path(sys.argv[1]).resolve(strict=True)
assert not source.is_symlink()
pin = hashlib.sha256(source.read_bytes()).hexdigest()
sources_before = {str(path.relative_to(repo)): hashlib.sha256(path.read_bytes()).hexdigest()
                  for path in sorted((repo/'src/space_nav').rglob('*.py'))}
assert len(sources_before) == 184
source_digest = hashlib.sha256((json.dumps(sources_before,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii')).hexdigest()
assert source_digest == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
records = []
for mode, output in (('static', root/'static.json'), ('propose', root/'proposal'), ('check', root/'proposal')):
    command = [python, '-IB', str(root/'guard.py'), mode, str(output), str(repo), str(source), pin, '--radius', '1.5']
    started = time.perf_counter()
    with (root/(mode+'.stdout')).open('xb') as stdout, (root/(mode+'.stderr')).open('xb') as stderr:
        child = subprocess.Popen(command, cwd=repo, stdout=stdout, stderr=stderr,
                                 env={**os.environ, 'OPENBLAS_NUM_THREADS':'1', 'OMP_NUM_THREADS':'1',
                                      'VECLIB_MAXIMUM_THREADS':'1', 'MKL_NUM_THREADS':'1'})
        _, status, usage = os.wait4(child.pid, 0)
        code = os.waitstatus_to_exitcode(status)
        child.returncode = code
    records.append({'mode':mode, 'command':command, 'exit_code':code, 'raw_wait_status':status, 'wall_s':time.perf_counter()-started,
                    'cpu_s':usage.ru_utime+usage.ru_stime, 'maximum_rss_bytes':usage.ru_maxrss})
    if code != 0:
        break
sources_after = {str(path.relative_to(repo)): hashlib.sha256(path.read_bytes()).hexdigest()
                 for path in sorted((repo/'src/space_nav').rglob('*.py'))}
result = {'schema':'ariadna-e47-real-cold-proposal-check-v1', 'input_sha256':pin, 'input_path':str(source), 'source_digest':source_digest,
          'sources_before':sources_before, 'sources_after':sources_after,
          'sources_unchanged':sources_before==sources_after, 'records':records,
          'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'guard_sha256':hashlib.sha256((root/'guard.py').read_bytes()).hexdigest(),
          'physical_integrations':0, 'claims_consumed':0,
          'passed':len(records)==3 and all(r['exit_code']==0 for r in records) and sources_before==sources_after}
with (root/'result.json').open('x') as output:
    json.dump(result, output, sort_keys=True, separators=(',',':'), allow_nan=False)
    output.write('\n')
print(json.dumps({'passed':result['passed'], 'sources_unchanged':result['sources_unchanged'], 'records':records}, indent=2))

raise SystemExit(0 if result['passed'] else 1)

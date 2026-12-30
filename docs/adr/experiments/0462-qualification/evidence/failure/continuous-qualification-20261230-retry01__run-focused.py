"""Record integrated-source focus, lint and specification checks before freeze."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import time

repo = Path('/Users/agrudin/dev/my/ariadna')
root = Path(__file__).resolve().parent / 'pre-freeze-focused-01'
root.mkdir()
python = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12'
files = ['test_e47_continuous_bridge.py', 'test_e47_validation_entry.py', 'test_e47_coordinate_handoff.py', 'test_e47_coverage_expansion.py',
         'test_e47_frozen_compat.py', 'test_e47_imported_scope_refresh.py',
         'test_e47_optimization_scope.py', 'test_e47_parent_check.py',
         'test_e47_terminal_parent.py', 'test_e47_validation.py', 'test_e47_seed.py']
commands = [
    ('ruff', ['/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'run', '--no-capture-output', '-n', 'space-nav', 'ruff', 'check', 'src', 'tests']),
    ('openspec', ['openspec', 'validate', 'refine-physical-trajectory', '--strict']),
    ('pytest', ['/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'run', '--no-capture-output', '-n', 'space-nav', 'python', '-m', 'pytest', '-q', '-ra', '--offline', '-k', 'not actual_cold and not persisted_recursive and not semantic_starting_plan',
                *['tests/' + name for name in files],
                '--basetemp', str(root / 'pytest')]),
]
def snapshot():
    return {str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest()
            for part in ('src', 'tests') for p in sorted((repo / part).rglob('*.py'))}

before = snapshot()
records = []
env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
           PYTHONDONTWRITEBYTECODE='1', PYTEST_ADDOPTS='-o cache_dir=' + str(root / 'cache'))
for name, command in commands:
    start = time.monotonic()
    with (root / (name + '.stdout')).open('xb') as stdout, (root / (name + '.stderr')).open('xb') as stderr:
        child = subprocess.Popen(command, cwd=repo, env=env, stdout=stdout, stderr=stderr)
        _, status, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
    record = dict(name=name, command=command, raw_wait_status=status, exit_code=child.returncode,
                  elapsed_s=time.monotonic()-start, cpu_s=usage.ru_utime+usage.ru_stime,
                  maximum_rss_bytes=usage.ru_maxrss)
    records.append(record)
    print(json.dumps(record), flush=True)
    if child.returncode:
        break
after = snapshot()
result = dict(schema='ariadna-e47-integrated-focused-v1', records=records,
              source_and_test_pins_before=before, source_and_test_pins_after=after,
              passed=before == after and len(records) == len(commands)
                     and all(r['exit_code'] == 0 for r in records),
              full_qualification=False, native_science=0, claims_consumed=0)
(root / 'result.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
raise SystemExit(0 if result['passed'] else 1)

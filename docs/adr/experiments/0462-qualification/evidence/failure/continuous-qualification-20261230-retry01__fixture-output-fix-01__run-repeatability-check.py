"""Record integrated-source focus, lint and specification checks before freeze."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import time

repo = Path('/Users/agrudin/dev/my/ariadna')
root = Path(__file__).resolve().parent / 'checks'
root.mkdir()
(root/'repeat-a').mkdir()
(root/'repeat-b').mkdir()
python = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12'
commands = [
    ('ruff', ['/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'run', '--no-capture-output', '-n', 'space-nav', 'ruff', 'check', 'src', 'tests']),
    ('openspec', ['openspec', 'validate', 'refine-physical-trajectory', '--strict']),
    ('pytest-a', ['/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'run', '--no-capture-output', '-n', 'space-nav', 'python', '-m', 'pytest', '-q', '-ra', '--offline', 'tests/test_e47_continuous_bridge.py::test_actual_cold_entry_uses_isolated_sources_and_requires_binding_before_run', '--basetemp', str(root/'repeat-a'/'pytest')]),
    ('pytest-b', ['/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'run', '--no-capture-output', '-n', 'space-nav', 'python', '-m', 'pytest', '-q', '-ra', '--offline', 'tests/test_e47_continuous_bridge.py::test_actual_cold_entry_uses_isolated_sources_and_requires_binding_before_run', '--basetemp', str(root/'repeat-b'/'pytest')]),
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

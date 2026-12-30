"""Record the frozen full Make qualification and its actual process result."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

REPO = Path('/Users/agrudin/dev/my/ariadna')
OUTPUT = Path(__file__).resolve().parent


def save(name: str, value: object) -> None:
    with (OUTPUT / name).open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())


def git(*args: str) -> bytes:
    return subprocess.check_output(['git', '-C', str(REPO), *args], env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))


def snapshot() -> dict[str, object]:
    names = sorted(set(git('ls-files', '-z', '--cached', '--others', '--exclude-standard').decode().split('\0')) - {''})
    index = git('rev-parse', '--git-path', 'index').decode().strip()
    path = Path(index) if Path(index).is_absolute() else REPO / index
    claims = Path('/Users/agrudin/ariadna/e46-state/claims')
    return {'head': git('rev-parse', 'HEAD').decode().strip(),
            'status_hex': git('status', '--porcelain=v1', '--untracked-files=all').hex(),
            'index_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'semantic_index_hex': git('ls-files', '-s', '-z').hex(),
            'permanent_claims': {str(item): {'bytes': item.stat().st_size,
                'sha256': hashlib.sha256(item.read_bytes()).hexdigest()}
                for item in sorted(claims.rglob('*')) if item.is_file()},
            'files': {name: {'bytes': (REPO / name).stat().st_size,
                             'sha256': hashlib.sha256((REPO / name).read_bytes()).hexdigest()}
                      for name in names}}


from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e37.inputs import read, require
from space_nav.research_e47 import owner
from space_nav.research_e47.__main__ import sources

proof_path = Path(sys.argv[1]).resolve(strict=True)
proof_descriptor = {'path': str(proof_path), 'sha256': file_sha256(proof_path)}
proof = owner.qualification(REPO, proof_descriptor, sources(REPO))
plan_path = Path(os.environ['ARIADNA_ONE_SHOT_PLAN']).resolve(strict=True)
launch = read(plan_path)
facts = owner.collect(launch, proof)
require(facts['app']['executable'] == proof['scope']['interactive_app_identity']['executable']
        and facts['app_executable_sha256'] == proof['scope']['interactive_app_executable_sha256'],
        'full qualification interactive client executable differs')
context = owner.validate_context(launch, plan_path, file_sha256(plan_path), proof['helper_descriptor'],
    owner.runtime(), facts, launch['argv'], launch['interactive_app_identity'])
save('owner-context.json', {'proof': proof_descriptor, 'context': context,
    'scope': 'manually initiated full Make qualification; no retained scientific authority'})
before = snapshot()
save('before.json', before)
command = ['make', 'CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'ENV=space-nav', 'check']
env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
           PYTHONDONTWRITEBYTECODE='1',
           PYTEST_ADDOPTS='-o cache_dir=' + str(OUTPUT / 'pytest-cache'),
           PYTEST_DEBUG_TEMPROOT=str(OUTPUT / 'pytest'))
(OUTPUT / 'pytest').mkdir()
save('started.json', {'command': command, 'started_unix_s': time.time(), 'environment_overrides': {
    key: env[key] for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
                             'PYTHONDONTWRITEBYTECODE', 'PYTEST_ADDOPTS', 'PYTEST_DEBUG_TEMPROOT')}})
started = time.monotonic()
with (OUTPUT / 'make.stdout').open('xb') as stdout, (OUTPUT / 'make.stderr').open('xb') as stderr:
    child = subprocess.Popen(command, cwd=REPO, env=env, stdout=stdout, stderr=stderr)
    save('child.json', {'pid': child.pid})
    _, status, usage = os.wait4(child.pid, 0)
    code = os.waitstatus_to_exitcode(status)
    child.returncode = code
after = snapshot()
save('after.json', after)
save('result.json', {'exit_code': code, 'frozen_checkout': before == after,
     'elapsed_s': time.monotonic() - started, 'cpu_user_s': usage.ru_utime, 'cpu_system_s': usage.ru_stime,
     'maximum_resident_set_size_bytes': usage.ru_maxrss,
     'log_sha256': {name: hashlib.sha256((OUTPUT / name).read_bytes()).hexdigest()
                    for name in ('make.stdout', 'make.stderr')}})
raise SystemExit(code if code else 0 if before == after else 2)

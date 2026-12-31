"""Read-only quiescent snapshot; not a successful full qualification receipt."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import time
from space_nav.research_e33.native import qualification_inputs
from space_nav.research_e36.trial import digest
from space_nav.research_e47.__main__ import sources
from space_nav.research_e47 import owner

REPO = Path('/Users/agrudin/dev/my/ariadna')
ROOT = Path(__file__).resolve().parent
FULL = ROOT.parent / 'numerical-ci-qualification-20261230-02'


def pin(path: Path) -> dict:
    with path.open('rb') as stream:
        return {'bytes': path.stat().st_size,
                'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}


def git(*args: str) -> bytes:
    return subprocess.check_output(['git', '-C', str(REPO), *args],
                                   env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))


def save(name: str, value: object) -> None:
    with (ROOT / name).open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())


before = json.loads((FULL / 'before.json').read_bytes())
observed = json.loads((ROOT / 'root-observation-01.json').read_bytes())
assert not observed['original_processes_still_observed']
assert not (FULL / 'result.json').exists() and not (FULL / 'after.json').exists()
for known in observed['known_processes']:
    try:
        value = owner.identity(known['pid'])
    except ValueError:
        continue
    assert value['birth'][0] + value['birth'][1] / 1e6 != known['expected_birth_unix_s']
names = sorted(set(git('ls-files', '-z', '--cached', '--others', '--exclude-standard').decode().split('\0')) - {''})
claims = Path('/Users/agrudin/ariadna/e46-state/claims')
snapshot = {'head': git('rev-parse', 'HEAD').decode().strip(),
    'owner_runtime': owner.runtime(),
    'scientific_runtime': qualification_inputs(REPO)['runtime'],
    'sources': sources(REPO),
    'external_input_sha256': {name: pin(Path(name))['sha256'] for name in before['external_input_sha256']},
    'status_hex': git('status', '--porcelain=v1', '--untracked-files=all').hex(),
    'index_sha256': pin(REPO / '.git/index')['sha256'],
    'semantic_index_hex': git('ls-files', '-s', '-z').hex(),
    'permanent_claims': {str(path): pin(path) for path in sorted(claims.rglob('*')) if path.is_file()},
    'files': {name: pin(REPO / name) for name in names}}
save('quiescent-checkout-snapshot.json', snapshot)
request = Path('/Users/agrudin/.codex/attachments/376b7485-89a5-4880-9543-1ff2f403984f/Pasted text.txt')
with (ROOT / 'user-plan-correction.txt').open('xb') as stream:
    stream.write(request.read_bytes())
portable = '12711 passed, 53 skipped, 532 deselected in 14078.49s (3:54:38)'
assert portable in (FULL / 'make.stdout').read_text()
assert (FULL / 'make.stderr').read_bytes() == b'make: *** [test-live] Terminated: 15\n'
save('result.json', {'schema': 'ariadna-interrupted-full-qualification-preservation-v1',
    'qualified': False, 'full_success': False, 'original_full_result_exists': False,
    'portable_result': portable, 'live_result': 'interrupted; no terminal test verdict',
    'quiescent_snapshot_equals_before': snapshot == before,
    'source_count': len(snapshot['sources']), 'source_digest': digest(snapshot['sources']),
    'before': pin(FULL / 'before.json'), 'snapshot': pin(ROOT / 'quiescent-checkout-snapshot.json'),
    'observer_exit': pin(FULL / 'supervisor/observer-exit.json'),
    'cancel_request': pin(FULL / 'supervisor/cancel-request.json'),
    'power_cleanup': pin(FULL / 'sleep-inhibitor-full-01/finished/result.json'),
    'logs': {name: pin(FULL / name) for name in ('make.stdout', 'make.stderr')},
    'latest_user_request': pin(ROOT / 'user-plan-correction.txt'),
    'recorded_monotonic_ns': time.monotonic_ns(), 'recorded_unix_ns': time.time_ns(),
    'disk_free_bytes': shutil.disk_usage(REPO).free,
    'checkout_writes': 0, 'claims_consumed': 0, 'physical_integrations': 0})
print(json.dumps({'result': pin(ROOT / 'result.json'), 'equal_before': snapshot == before,
                  'files': len(names), 'source_digest': digest(snapshot['sources'])}))

"""One-off saved-prefix check observer; no scheduler, restart or claim writes."""
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

PYTHON = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python'
REPO = Path('/Users/agrudin/ariadna/e47-implementation-20261229/custody/frozen-source')
sys.path.insert(0, str(REPO / 'src'))
ROOT = Path('/Users/agrudin/ariadna/e46-recovery-20261228')
RUN = ROOT / 'science-01/run'
PREFIX = Path('/Users/agrudin/ariadna/e47-implementation-20261229/custody/prefix-check')
GUARD = Path('/Users/agrudin/ariadna/e47-implementation-20261229/custody/audit-guard.py')
GUARD_SHA256 = '564072892a79f537274cb537094fc8fdafc1cb4b04307172de0dd90baff5dd7b'
Q = 'af71f3cfbc70b3737cc8e80daaa3b0a12034e70a0d7b69dadf8baa0a9520928d'
PARENT_Q = '0baecce3d373af8842fda44e741c18a8cfe40d852a9fca50f3a327a9a993f71d'
HEAD = '9e74fa07831fad3b283495308df186c7b9173f86'
CLAIMS = Path('/Users/agrudin/ariadna/e46-state/claims')
CLAIM_PINS = {
    PARENT_Q + '-run.claim': (449, '5989dae121a442e83c25a22d5106c41dd3b085852836fea3000f5b5bd47d0ed0'),
    Q + '-run.claim': (304, '5c47ccfa84b5297aaced4287ab35160252b4e43f1850f16f439bd1073a2b7711'),
}
RECOVERY = REPO / 'src/space_nav/research_e41/continuation_recovery.py'
RECOVERY_SHA256 = 'ed5191b47ea52661d911cd9b85533f256d2cfcdd425d44ab24d9279f3ca69ef4'
COMMAND = [PYTHON, '-IB', str(GUARD), 'check', str(RUN), str(REPO)]


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def claim_snapshot(require_persistent):
    """Read exactly two immutable claims and check one audit path's absence."""
    result = {}
    for name in CLAIM_PINS:
        path = CLAIMS / name
        require_persistent(path)
        raw = path.read_bytes()
        result[str(path)] = {
            'bytes': len(raw), 'sha256': sha256(raw),
            'base64': base64.b64encode(raw).decode('ascii'),
        }
    audit = CLAIMS / (Q + '-audit.claim')
    require_persistent(audit)
    return {'run_claims': result, 'audit_claim': str(audit),
            'audit_claim_present': os.path.lexists(audit)}


def verify_claims(snapshot):
    if snapshot['audit_claim_present']:
        raise AssertionError('new qualification audit claim is present')
    for name, (size, pin) in CLAIM_PINS.items():
        descriptor = snapshot['run_claims'][str(CLAIMS / name)]
        if (descriptor['bytes'], descriptor['sha256']) != (size, pin):
            raise AssertionError('immutable run claim differs: ' + name)


def main():
    if len(sys.argv) != 1:
        raise SystemExit('this fixed one-off observer accepts no arguments')
    if not (sys.platform == 'darwin' and sys.flags.isolated
            and sys.flags.dont_write_bytecode
            and Path(sys.executable).resolve() == Path(PYTHON).resolve()):
        raise AssertionError('pinned Darwin Python -IB is required')
    if sha256(RECOVERY.read_bytes()) != RECOVERY_SHA256:
        raise AssertionError('durability helper source differs')
    from space_nav.research_e41.continuation_recovery import (
        durable_write, require_persistent, sync_ancestors, sync_directory,
    )
    for path in (Path(__file__), RUN, PREFIX, GUARD, CLAIMS):
        require_persistent(path)
    if sha256(GUARD.read_bytes()) != GUARD_SHA256:
        raise AssertionError('cold import guard differs')
    request = json.loads((RUN / 'request.json').read_bytes())
    if (request['qualification_sha256'], request['qualified_head'],
            request['recovery_parent_qualification_sha256']) != (Q, HEAD, PARENT_Q):
        raise AssertionError('saved run identity differs')
    if sha256((RUN / 'qualification.json').read_bytes()) != Q:
        raise AssertionError('archived qualification differs')
    paths = {name: Path(str(PREFIX) + suffix) for name, suffix in (
        ('stdout', '.stdout'), ('stderr', '.stderr'),
        ('started', '-started.json'), ('result', '-result.json'),
    )}
    if any(os.path.lexists(path) for path in paths.values()):
        raise FileExistsError('one-off observer output already exists')
    before = claim_snapshot(require_persistent)
    verify_claims(before)
    sync_ancestors(PREFIX.parent)
    record = {
        'schema': 'ariadna-e46-prefix-check-observer-v1',
        'command': COMMAND, 'observer_pid': os.getpid(),
        'observer_sha256': sha256(Path(__file__).read_bytes()),
        'audit_guard_sha256': GUARD_SHA256,
        'durability_helper_sha256': RECOVERY_SHA256,
        'qualification_sha256': Q, 'qualified_head': HEAD,
        'recovery_parent_qualification_sha256': PARENT_Q,
        'automatic_restart': False, 'periodic_schedule': False,
        'retained_science_dispatch': False, 'claim_acquisition': False,
        'claims_before': before,
    }
    child = None
    usage = None
    status = None
    errors = []
    after = None
    started = time.monotonic()
    with paths['stdout'].open('xb') as out, paths['stderr'].open('xb') as err:
        out.flush(); err.flush(); os.fsync(out.fileno()); os.fsync(err.fileno())
        sync_directory(PREFIX.parent)
        durable_write(paths['started'], record | {
            'utc': datetime.now(timezone.utc).isoformat(),
            'phase': 'before-child-dispatch',
        })
        try:
            child = subprocess.Popen(
                COMMAND, cwd=REPO,
                env=os.environ | {'GIT_OPTIONAL_LOCKS': '0',
                                  'PYTHONDONTWRITEBYTECODE': '1'},
                stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                start_new_session=True,
            )
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
        except Exception as exc:
            errors.append(type(exc).__name__ + ': ' + str(exc))
        finally:
            out.flush(); err.flush(); os.fsync(out.fileno()); os.fsync(err.fileno())
            sync_directory(PREFIX.parent)
    child_elapsed = time.monotonic() - started
    try:
        after = claim_snapshot(require_persistent)
        verify_claims(after)
        if after != before:
            raise AssertionError('claim snapshot changed during saved-only check')
    except Exception as exc:
        errors.append(type(exc).__name__ + ': ' + str(exc))
    child_exit = None if child is None else child.returncode
    observer_exit = 0 if child_exit == 0 and not errors else 1
    durable_write(paths['result'], record | {
        'utc': datetime.now(timezone.utc).isoformat(),
        'child_pid': None if child is None else child.pid,
        'child_exit_code': child_exit, 'wait_status': status,
        'observer_exit_code': observer_exit,
        'elapsed_s': child_elapsed,
        'cpu_s': None if usage is None else usage.ru_utime + usage.ru_stime,
        'maximum_resident_set_size_bytes': None if usage is None else usage.ru_maxrss,
        'resource_scope': 'wait4 directly awaited saved-only check; Darwin RSS bytes',
        'claims_after': after, 'claims_unchanged': after == before,
        'errors': errors,
    })
    raise SystemExit(observer_exit)


if __name__ == '__main__':
    main()

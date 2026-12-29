"""One read-only host snapshot; no launch, claim, lock acquisition or mutation."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import re
import subprocess
import time

OUT = Path(__file__).resolve().parent / 'launch-prerequisites'
REPO = Path('/Users/agrudin/dev/my/ariadna')
CLAIMS = Path('/Users/agrudin/ariadna/e46-state/claims')
OUT.mkdir()


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def put(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)


records = {}
commands = {
    'processes': ['/bin/ps', '-axo', 'pid,ppid,lstart,command'],
    'disk': ['/bin/df', '-k', '/Users/agrudin/ariadna', str(REPO)],
    'sleep-settings': ['/usr/bin/pmset', '-g', 'custom'],
    'sleep-assertions': ['/usr/bin/pmset', '-g', 'assertions'],
    'power-source': ['/usr/bin/pmset', '-g', 'batt'],
    'permanent-active-lock-openers': ['/usr/sbin/lsof', '-nP', '--', str(CLAIMS / 'active.lock')],
}
for name, argv in commands.items():
    started = time.monotonic()
    run = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, check=False)
    stdout = run.stdout
    selection = None
    if name == 'processes':
        pattern = re.compile(rb'space_nav|e4[1-7]|run-full\.py|caffeinate|tudat')
        stdout = b''.join(line + b'\n' for line in stdout.splitlines() if pattern.search(line)
            and b'capture-launch-prerequisites.py' not in line)
        selection = 'Only rows matching Ariadna/E41-E47/native/owner/power process names; full unrelated machine argv discarded.'
    put(OUT / (name + '.stdout'), stdout)
    put(OUT / (name + '.stderr'), run.stderr)
    records[name] = {'argv': argv, 'returncode': run.returncode, 'elapsed_s': time.monotonic() - started,
        'stdout_sha256': sha(OUT / (name + '.stdout')), 'stderr_sha256': sha(OUT / (name + '.stderr')),
        'stdout_selection': selection}
manual = Path('/usr/share/man/man8/caffeinate.8')
put(OUT / 'caffeinate.8', manual.read_bytes())
fs = os.statvfs('/Users/agrudin/ariadna')
claims = {}
for path in sorted(CLAIMS.rglob('*')):
    if path.is_file():
        assert not any(p.is_symlink() for p in (path, *path.parents))
        claims[str(path)] = {'bytes': path.stat().st_size, 'sha256': sha(path)}
report = {'schema': 'ariadna-e47-launch-prerequisite-readonly-snapshot-v1',
    'recorded_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'commands': records,
    'disk': {'root': '/Users/agrudin/ariadna', 'available_bytes': fs.f_bavail * fs.f_frsize,
        'free_bytes_including_reserved': fs.f_bfree * fs.f_frsize,
        'total_bytes': fs.f_blocks * fs.f_frsize, 'resource_quota': None},
    'persistent_store': {'root': '/Users/agrudin/ariadna', 'outside_tmp_and_checkout': True,
        'permanent_claim_registry': str(CLAIMS), 'claim_files': claims,
        'lease_acquired_by_snapshot': False},
    'power_documentation': {'original': str(manual), 'sha256': sha(manual),
        'retained': str(OUT / 'caffeinate.8')},
    'interpretation': ['Snapshot only: recheck immediately before scientific launch and between episodes.',
        'Active full Make and its historical native fixtures are qualification, not a retained E47 campaign.',
        'Do not start science concurrently with this qualification; sole active-run lease remains the executable exclusion gate.',
        'caffeinate -i -w observerPID can provide a temporary idle-sleep assertion, but must not wrap the qualified observer/native argv or change observer parentPID1.',
        'A separate manually initiated transient launchd power-only job may wait for the observed observerPID; verify PID birth, assertion and cleanup. It grants no scientific authority.',
        'No launcher, sleep assertion, periodic automation or system setting has been changed by this capture.'],
    'native_integrations': 0, 'claims_consumed': 0, 'checkout_writes': 0,
    'scientific_launch': False, 'sleep_assertion_created': False}
raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')
put(OUT / 'snapshot.json', raw)
print(json.dumps({'snapshot': str(OUT / 'snapshot.json'), 'sha256': sha(OUT / 'snapshot.json'),
    'available_bytes': report['disk']['available_bytes'], 'commands': {k: r['returncode'] for k, r in records.items()},
    'scientific_launch': False, 'sleep_assertion_created': False}, indent=2))

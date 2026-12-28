"""Exercise only pre-launch refusal branches; prohibit every supervisor child."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

BASE = Path('/Users/agrudin/ariadna/e46-recovery-20261228/qualification-preparation')
SUPERVISOR = BASE / 'scientific-supervisor-approved.py'
OUT = BASE / 'supervisor-refusal-01'
OUT.mkdir()
HARNESS = OUT / 'no-child.py'
HARNESS.write_text(
    'import runpy,subprocess,sys\n'
    'def forbidden(*args,**kwargs):\n'
    ' raise RuntimeError("REVIEW_FORBIDS_EVERY_CHILD_LAUNCH")\n'
    'subprocess.Popen=forbidden\n'
    'sys.argv=sys.argv[1:]\n'
    'runpy.run_path(sys.argv[0],run_name="__main__")\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def claims():
    root = Path('/Users/agrudin/ariadna/e46-state/claims')
    return {path.name: sha(path) for path in sorted(root.iterdir()) if path.is_file()}


before = claims()
rows = []
for case in ('relative-prefix', 'request-head', 'request-pin', 'archived-q'):
    fixture = OUT / case
    fixture.mkdir()
    output = fixture / 'run'
    output.mkdir()
    q = fixture / 'qualification.json'
    q.write_bytes(b'{"manufactured_refusal_only":true}\n')
    pin = sha(q)
    head = 'a' * 40
    request = {'qualified_head': 'b' * 40 if case == 'request-head' else head,
               'qualification_sha256': 'c' * 64 if case == 'request-pin' else pin}
    (output / 'request.json').write_text(json.dumps(request))
    (output / 'qualification.json').write_bytes(b'changed archived Q' if case == 'archived-q' else q.read_bytes())
    prefix = 'relative-prefix' if case == 'relative-prefix' else str(fixture / 'observer')
    command = [sys.executable, '-IB', str(HARNESS), str(SUPERVISOR), 'audit',
               str(output), str(q), pin, head, prefix]
    process = subprocess.run(command, cwd=OUT, stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=30, check=False)
    (fixture / 'refusal.stdout').write_bytes(process.stdout)
    (fixture / 'refusal.stderr').write_bytes(process.stderr)
    assert process.returncode != 0 and b'AssertionError' in process.stderr, case
    assert b'REVIEW_FORBIDS_EVERY_CHILD_LAUNCH' not in process.stderr, case
    assert not list(fixture.glob('observer*')), case
    rows.append({'case': case, 'exit_code': process.returncode,
                 'child_launch_attempted': False, 'before_claim': True,
                 'stdout_sha256': sha(fixture / 'refusal.stdout'),
                 'stderr_sha256': sha(fixture / 'refusal.stderr')})
after = claims()
assert before == after
report = {'passed': True, 'cases': rows, 'permanent_claims_unchanged': True,
          'permanent_claims_before': before, 'permanent_claims_after': after,
          'supervisor_sha256': sha(SUPERVISOR),
          'audit_guard_sha256': sha(BASE / 'audit-guard-final.py'),
          'verification_script_sha256': sha(Path(__file__)),
          'native_preflight_or_audit_children': 0, 'retained_science_dispatch': False}
(OUT / 'result.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps(report, sort_keys=True))

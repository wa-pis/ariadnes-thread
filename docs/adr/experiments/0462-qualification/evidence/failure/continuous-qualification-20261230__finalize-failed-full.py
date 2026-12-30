"""Read-only closure of the deliberately interrupted, unsuccessful full attempt."""
from pathlib import Path
import datetime
import hashlib
import json
import runpy
import time

from space_nav.research_e47 import owner

root = Path(__file__).resolve().parent
repo = Path('/Users/agrudin/dev/my/ariadna')
read = lambda name: json.loads((root / name).read_bytes())
pin = lambda path: {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
before, after, result = read('before.json'), read('after.json'), read('result.json')
assert before == after and result['frozen_checkout'] is True
assert result['exit_code'] == 2 and result['raw_wait_status'] == 512
assert read('supervisor/observer-exit.json')['returncode'] == 2
for name, value in result['log_sha256'].items():
    assert pin(root / name)['sha256'] == value
assert '42 failed, 2182 passed, 10 skipped, 532 deselected, 4 errors' in (root / 'make.stdout').read_text()
assert 'KeyboardInterrupt' in (root / 'make.stdout').read_text()
absent = {}
for pid in (28142, 28144, 28170, 28201, 28202, 28221, 32817):
    try:
        actual = owner.identity(pid)
    except ValueError as error:
        absent[str(pid)] = {'absent': True, 'diagnostic': str(error)}
    else:
        raise AssertionError(('original process must have exited', actual))
cleanup_path = root / 'sleep-inhibitor-full-01/finished/result.json'
cleanup = json.loads(cleanup_path.read_bytes())
assert cleanup['original_observer_exited'] is cleanup['pid_bound_assertion_released'] is cleanup['job_absent'] is True
retainer = root / 'retain-e47.py'
assert pin(retainer)['sha256'] == '010a9477ca4c519038222fbbada55934c80d25ebe97fb9bd1496d454d424e292'
namespace = runpy.run_path(str(retainer), run_name='failed_qualification_read_only')
namespace['frozen'](repo, before)
assert owner.runtime() == before['owner_runtime']
out = root / 'fixture-interrupt-01/final-review.json'
value = {'schema': 'ariadna-e47-interrupted-full-attempt-review-v1',
    'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'monotonic_ns': time.monotonic_ns(),
    'processes_absent': absent, 'make_result': result, 'power_cleanup': pin(cleanup_path),
    'full_qualification_completed': False, 'qualified': False,
    'reason': 'Root sent identity-bound SIGINT after repeated independent diagnosis of the manufactured interpreter-alias fixture defect; entire Make will be rerun after fixture correction.',
    'frozen_checkout_verified_before_any_fix': True, 'permanent_claims_unchanged': True,
    'elapsed_s_clock': 'monotonic; not UTC envelope',
    'clock_discontinuity_observation': pin(root / 'clock-observation-01.json'),
    'resource_scope': 'Actual Make wait4 resource usage; unreaped descendant usage is not asserted complete. Live per-process samples retained separately.',
    'test_summary': {'passed': 2182, 'failed': 42, 'errors': 4, 'skipped': 10, 'deselected': 532},
    'scientific_campaign_interrupted': False, 'checkout_writes': 0, 'claims_consumed': 0}
with out.open('x') as stream:
    json.dump(value, stream, sort_keys=True, indent=2)
    stream.write('\n')
print(json.dumps(pin(out), indent=2))

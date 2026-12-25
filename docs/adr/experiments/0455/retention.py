"""Retain the consumed E45 failure and unchanged-science recovery design."""
from pathlib import Path
import hashlib
import json
import shutil
import tarfile

repo = Path('/Users/agrudin/dev/my/ariadna')
root = repo/'docs/adr/experiments/0455'
temp = Path('/private/tmp')
run = temp/'ariadna-e45-retained-2a57e25-20261225'
ci = temp/'ariadna-e45-ci-2a57e25-attempt2-artifacts-20261225'
review = temp/'ariadna-practical-m3-20261225'
root.mkdir()
members = {}

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def put(path, data):
    with path.open('x') as stream:
        stream.write(json.dumps(data, sort_keys=True, indent=2, allow_nan=False)+'\n')

def copy(source, target):
    destination = root/target
    destination.parent.mkdir(parents=True, exist_ok=True)
    assert not destination.exists()
    shutil.copyfile(source, destination)
    assert sha(source) == sha(destination)
    members[target] = {'sha256':sha(destination), 'bytes':destination.stat().st_size,
                       'original_path':str(source)}

for path in sorted(run.rglob('*')):
    if path.is_file():
        copy(path, 'execution/'+path.relative_to(run).as_posix())
for path in sorted(ci.iterdir()):
    if path.is_file():
        copy(path, 'ci-attempt2/'+path.name)
for path in sorted((temp/'e45-2a57e25-ci-failure-attempt1').iterdir()):
    if path.is_file():
        copy(path, 'ci-attempt1/'+path.name)
observer = temp/'ariadna-e45-ci-2a57e25-attempt2-20261225'
archive = root/'ci-observer.tar.gz'
with tarfile.open(archive, 'w:gz') as stream:
    for path in sorted(observer.rglob('*')):
        if path.is_file():
            stream.add(path, arcname=path.relative_to(observer).as_posix(), recursive=False)
members[archive.name] = {'sha256':sha(archive), 'bytes':archive.stat().st_size,
                         'original_path':str(observer)}
for name in ('e41-saved-review-20261225-c.json','e41-saved-review-20261225-c.py',
             'e41-saved-review-20261225.md','m3-compute-strategy-review-01.md',
             'e45-recovery-qualification-review-01.md',
             'e45-zero-arc-failure-independent-review.json',
             'e45-zero-arc-failure-independent-review.py'):
    copy(review/name, 'reviews/'+name)
claims = Path('/var/folders/kh/0kc0tcyj5z5_lg7s2qdzc3rm0000gn/T')
pins = sorted(claims.glob('ariadna-e45-de8f6ac84ab3c08a-bee4c0399c2dca8c9d1ee38b062f4ebf01fa22c9d84275beef3352187079271c-*.claim'))
assert len(pins) == 2
for path in pins:
    copy(path, 'claims/'+path.name)
copy(Path(__file__), 'retention.py')
process = json.loads((run/'run/process.json').read_text())
assert process['status'] == 'process-error'
assert set(process['digests']) == {'base.json','first-error.json','qualification.json','request.json'}
assert not (run/'run/T2').exists() and not (run/'run/T3').exists()
result = {
 'schema':'ariadna-e45-zero-arc-result-v1',
 'measured_head':'604e155adc3dd5a4b22b68d849668072650c402c',
 'requested_CI_head':'2a57e25cf0ce5ec83a9699c367845edfcb0dc3ff',
 'CI_run':51746786608, 'CI_successful_attempt':2,
 'preflight_exit_code':0, 'run_exit_code':1, 'cold_audit_exit_code':1,
 'process_status':'process-error', 'attempted_native_arcs':0,
 'T2_T3_difference':None, 'numerical_baseline_confirmed':False,
 'physical_validation':False, 'target_closure':False, 'M3_task_3_9_closed':False,
 'consumed_run_claim':True, 'consumed_audit_claim':True,
 'preflight_outer':{'wall_s':192.86,'cpu_user_s':154.69,'cpu_system_s':31.91,'peak_rss_bytes':1198424064},
 'run_outer':{'wall_s':198.60,'cpu_user_s':161.34,'cpu_system_s':33.34,'peak_rss_bytes':1182793728},
 'cold_audit_outer':{'wall_s':0.13,'cpu_user_s':0.09,'cpu_system_s':0.01,'peak_rss_bytes':35487744},
 'outer_time_precision_s':0.01,
 'sealed_collection':{'wall_s':process['elapsed_s'],'cpu_s':process['cpu_s'],
    'bytes_before_process_json':process['retained_bytes'],
    'actual_five_file_bytes':sum(p.stat().st_size for p in (run/'run').iterdir())},
 'first_error':json.loads((run/'run/first-error.json').read_text()),
 'cold_audit_error':'E37: E45 process incomplete or evidence changed',
 'cold_audit_scientific_imports':0,
 'diagnosis':'Source-inferred dataclasses.asdict tuples versus archived JSON arrays; filtered saved scientific bytes equal. No live in-memory capture was made.',
 'recovery':'E45.4: corrected canonical manifest comparison and same admission in preflight; freshly qualified Q/output/claims, same frozen scientific recipe; preserve this consumed failure.',
 'automation':'PAUSED; no periodic restart',
 'files':members,
}
put(root/'result.json', result)
print(json.dumps({'retained_files':len(members),'result_sha256':sha(root/'result.json')}))

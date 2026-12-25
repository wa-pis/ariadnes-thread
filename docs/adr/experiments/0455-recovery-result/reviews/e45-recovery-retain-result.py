"""Preserve the completed fixed-command recovery and its independent audits."""
from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil

repo = Path('/Users/agrudin/dev/my/ariadna')
root = Path('/private/tmp/ariadna-e45-recovery-retained-20261225')
notes = Path('/private/tmp/ariadna-practical-m3-20261225')
out = repo / 'docs/adr/experiments/0455-recovery-result'

def read(path: Path):
    return json.loads(path.read_bytes())

def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def put(path: Path, value) -> None:
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')

def times(name: str):
    raw = (root / f'{name}.stderr').read_text()
    values = {key: float(re.search(rf'^{key} ([0-9.]+)$', raw, re.MULTILINE)[1])
              for key in ('real', 'user', 'sys')}
    rss = int(re.search(r'^\s*(\d+)\s+maximum resident set size$', raw, re.MULTILINE)[1])
    return {'wall_s': values['real'], 'cpu_user_s': values['user'],
            'cpu_system_s': values['sys'], 'maximum_resident_set_size_bytes': rss,
            'precision_s': 0.01, 'source': f'execution/{name}.stderr'}

assert not out.exists()
audit = read(root / 'run-audit.json')
guard = read(root / 'audit-import-guard.json')
process = read(root / 'run/process.json')
result = read(root / 'run/result.json')
packed = read(root / 'run-archive.json')
endpoint_review = read(notes / 'e45-recovery-scientific-endpoint-review-01.json')
publication = read(root / 'publication-preflight.json')
assert audit['complete'] and audit['artifact_valid'] and audit['capture_complete']
assert audit['outcome'] == 'ignition-baseline-confirmed' and audit['attempted_arcs'] == 8796
assert guard['maintained_entry_returned'] and not guard['loaded_scientific_modules']
assert not guard['blocked_import_attempts'] and guard['isolated_process'] and not guard['bytecode_writes']
assert process['status'] == 'returned' and result['complete'] and result['first_error'] is None
assert result['attempted_arcs'] == 8796 and result['ephemeris_query_count'] is None
assert all(p['complete'] and p['accepted_endpoints'] == 4398 and p['first_error'] is None
           for p in audit['profiles'])
assert endpoint_review['passed'] and len(endpoint_review['checks']) == 32
assert endpoint_review['accepted_control_changes'] == 0
assert packed['all_process_file_digests_verified'] and packed['files'] == len(process['digests']) + 1
assert sha(root/'run.tar.gz') == packed['archive_sha256']
assert packed['process_sha256'] == sha(root/'run/process.json')
assert packed['original_file_bytes'] == process['retained_bytes'] + (root/'run/process.json').stat().st_size
assert publication['head'] == publication['actual_origin_dev'] == '6b3e7aa3ae8e643ffccab6794d7ba8128be780d2'
assert publication['qualification_sha256'] == 'fe1374f866c512739451809d0f57125634d6e23b3ea674c1ecc2d8eca6aa9fb8'
phase_resources = {name: times(name) for name in ('preflight', 'run', 'audit')}
decisions = {p: read(root/f'run/{p}/indices/segment-00004397.json')['decision'] for p in ('T2','T3')}
assert all(d['accepted'] and d['archived_reference_comparison']['passed'] for d in decisions.values())
assert decisions['T3']['comparison']['passed'] and all(not d['reverse_oracle']['seam_pass'] for d in decisions.values())

out.mkdir()
for name in ('execution', 'run', 'reviews', 'archive', 'claims'):
    (out / name).mkdir()
copies = {}
def copy(source: Path, relative: str):
    target = out / relative
    assert source.is_file() and not source.is_symlink() and not target.exists()
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    assert sha(target) == sha(source)
    copies[relative] = {'bytes': target.stat().st_size, 'sha256': sha(target)}

for name in ('publication-preflight.json','preflight-completion.json','preflight.json',
             'preflight.stdout','preflight.stderr','run.stdout','run.stderr','audit.stdout','audit.stderr',
             'run-audit.json','audit-import-guard.json','cold-audit-guard.py','run-archive.json'):
    copy(root/name, 'execution/'+name)
for name in ('base.json','request.json','qualification.json','process.json','result.json',
             'T2/result.json','T3/result.json','T2/indices/segment-00004397.json','T3/indices/segment-00004397.json'):
    copy(root/'run'/name, 'run/'+name)
for name in ('e45-recovery-scientific-endpoint-review-01.json','e45-recovery-scientific-endpoint-review-01.py',
             'm3-multifidelity-strategy-review-01.md','m3-measured-baseline-supplement-01.md',
             'e45-recovery-archive-run.py','e45-recovery-retain-result.py'):
    copy(notes/name, 'reviews/'+name)
for kind, path in publication['new_claims_absent'].items():
    source = Path(path)
    claim = read(source)
    assert claim['kind'] == kind and claim['qualification_sha256'] == publication['qualification_sha256']
    assert claim['output'] == str(root/'run')
    copy(source, 'claims/'+kind+'.json')
parts, joined = [], hashlib.sha256()
with (root/'run.tar.gz').open('rb') as stream:
    ordinal = 0
    while block := stream.read(64 * 1024 * 1024):
        target = out/'archive'/f'run.tar.gz.part-{ordinal:03d}'
        with target.open('xb') as part:
            part.write(block)
        relative = target.relative_to(out).as_posix()
        pin = sha(target)
        copies[relative] = {'bytes': len(block), 'sha256': pin}
        parts.append({'path': relative, 'bytes': len(block), 'sha256': pin})
        joined.update(block)
        ordinal += 1
assert joined.hexdigest() == packed['archive_sha256']
value = {
    'schema': 'ariadna-e45-recovery-result-v1',
    'retained_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'episode': 'E45.4', 'maintained_machine_stage': 'E45.3',
    'measured_head': publication['head'], 'qualification_sha256': publication['qualification_sha256'],
    'candidate_id': 'd0004-t0001', 'units': {'position':'m','speed':'m/s','mass':'kg',
        'epoch':'TDB seconds since J2000','origin':'SSB','orientation':'J2000'},
    'preflight_exit_code': 0, 'run_exit_code': 0, 'cold_audit_exit_code': 0,
    'numerical_baseline_confirmed': True, 'accepted_control_changes': 0,
    'target_closure': False, 'physical_validation': False, 'M3_task_3_9_closed': False,
    'phase_outer_resources': phase_resources,
    'collection_inner': {k: process[k] for k in ('elapsed_s','cpu_s','maximum_resident_set_size','retained_bytes')},
    'inner_resources_scope': 'collection after authorization/preparation boundary; outer includes qualification authentication/preparation; no separately measured per-profile cost',
    'native_arc_propagations': 8796, 'native_arc_scope': '4398 forward per profile; zero new reverse/arrival/optimizer integrations',
    'ephemeris_query_count': None, 'ephemeris_query_count_status':'unavailable',
    'original_epoch_checks': sum(p['original_epoch_checks'] for p in audit['profiles']),
    'terminal_capsules': sum(p['terminal_capsules'] for p in audit['profiles']),
    'independent_cold_audit': audit, 'cold_scientific_imports':0,
    'endpoint_review_check_count':len(endpoint_review['checks']),
    'endpoint_review_timing_note':'the immutable limited endpoint review was written before the subsequently successful full cold audit',
    'profiles':{p:{'archived_reference_comparison':d['archived_reference_comparison'],
        'seam':d['reverse_oracle']['residual'],'cutoff_reserve_kg':d['reverse_oracle']['cutoff_reserve_kg'],
        'seam_pass':d['reverse_oracle']['seam_pass'],'ephemeris_words_match':d['reverse_oracle']['ephemeris_words_match']}
        for p,d in decisions.items()},
    'T2_T3_difference':decisions['T3']['comparison'],
    'archive':packed | {'parts':parts},
    'old_failure_and_claims_preserved':True,'automation':'PAUSED',
    'next_action':'prospective coherent E41 mathematical continuation, saved-J/Broyden proposal before any new stencil, strict physical acceptance unchanged',
    'files':copies,
}
put(out/'result.json', value)
print(json.dumps({'result':str(out/'result.json'),'files':len(copies),'archive_parts':len(parts),
                  'archive_sha256':joined.hexdigest(),'numerical_baseline_confirmed':True,
                  'accepted_control_changes':0,'scientific_imports':0}))

"""Retain the closed cancelled E46 campaign without changing scientific history."""
from __future__ import annotations
import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile

REPO = Path('/Users/agrudin/dev/my/ariadna')
PARENT = Path('/private/tmp/ariadna-e46-recovery-retained-20261226')
ARCHIVE = Path('/private/tmp/e46-cancelled-result-retention-01')
OUT = REPO/'docs/adr/experiments/0456-cancelled-run'
REVIEW = Path('/private/tmp/e46-cancelled-campaign-review-01.json')
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()
def put(path,value):
    with path.open('x') as stream:
        stream.write(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n')
def times(name):
    raw=(PARENT/(name+'.stderr')).read_text()
    values={key:float(re.search(r'^'+key+r' ([0-9.]+)$',raw,re.M)[1]) for key in ('real','user','sys')}
    return {'wall_s':values['real'],'cpu_user_s':values['user'],'cpu_system_s':values['sys'],
            'maximum_resident_set_size_bytes':int(re.search(r'^\s*(\d+)\s+maximum resident set size$',raw,re.M)[1]),
            'precision_s':0.01,'raw_log':'execution/'+name+'.stderr'}
process=read(PARENT/'run/process.json')
result=read(PARENT/'run/result.json')
audit=read(PARENT/'run-audit.json')
guard=read(PARENT/'cold-audit-imports.json')
archive=read(ARCHIVE/'run-archive.json')
pub=read(PARENT/'publication.json')
review=read(REVIEW)
assert process['status']=='returned' and result['outcome']=='cancelled' and result['accepted_steps']==0
assert result['current_physical_rank'] is None and not result['orbit_closure'] and not result['physical_validation']
assert audit['artifact_valid'] and all(audit[k]==v for k,v in result.items())
assert guard['maintained_entry_returned'] and not guard['loaded_scientific_modules'] and not guard['blocked_import_attempts']
assert archive['all_process_file_digests_verified'] and archive['process_sha256']==sha(PARENT/'run/process.json')
assert archive['files']==79201 and archive['original_file_bytes']==process['retained_bytes']+(PARENT/'run/process.json').stat().st_size
assert all(archive['verification'].values())
assert not OUT.exists()
OUT.mkdir()
files={}
def copy(source,name):
    target=OUT/name
    target.parent.mkdir(parents=True,exist_ok=True)
    assert source.is_file() and not source.is_symlink() and not target.exists()
    shutil.copyfile(source,target)
    assert sha(source)==sha(target)
    files[name]={'bytes':target.stat().st_size,'sha256':sha(target)}
for name in ('publication.json','publication-push.stdout','publication-push.stderr','preflight.json','preflight.stdout','preflight.stderr','run.stdout','run.stderr','audit.stdout','audit.stderr','cold-audit-imports.json','cold-audit-guard.py','run-audit.json'):
    copy(PARENT/name,'execution/'+name)
for name in ('request.json','base.json','initial.json','result.json','cancel.request'):
    copy(PARENT/'run'/name,'run/'+name)
for path in sorted((PARENT/'run/events').glob('*.json')):
    copy(path,'run/events/'+path.name)
for path in sorted((PARENT/'run/solver').glob('*/*.json')):
    copy(path,'run/solver/'+str(path.relative_to(PARENT/'run/solver')))
observations=[]
for case in sorted((PARENT/'run/observations').iterdir()):
    row=read(case/'observation.json')
    left=read(case/'left/result.json')
    assert row['status']=='complete' and row['profile']=='precision-fixed-origin-rkdp87-t2-v1'
    assert left['complete'] and left['attempted_arcs']==left['accepted_endpoints']==4398 and left['first_error'] is None
    for name in ('case.json','observation.json','resources.json','left/result.json'):
        copy(case/name,'run/observations/'+case.name+'/'+name)
    observations.append({'case':case.name,'classification':'sensitivity probe, not accepted correction',
                         'observation_file':'run/observations/'+case.name+'/observation.json',
                         **{key:row[key] for key in ('status','profile','residual','eligible','mass_pass','cutoff_reserve_kg','cutoff')},
                         'resources':read(case/'resources.json'),
                         'complete_forward_arcs':left['accepted_endpoints'],'reverse_arcs':1})
assert [v['case'] for v in observations]==['case-00000000','case-00000001','case-00000002']
for path in sorted((ARCHIVE/'archive').glob('*.part-*')):
    copy(path,'archive/'+path.name)
copy(ARCHIVE/'run-archive.json','archive/run-archive.json')
copy(ARCHIVE/'raw-file-manifest.json','archive/raw-file-manifest.json')
for source,name in ((Path('/private/tmp/e46-retain-cancelled-result-01.py'),'archive-script.py'),
                    (Path('/private/tmp/e46-retain-cancelled-result-01.stdout'),'archive.stdout'),
                    (Path('/private/tmp/e46-retain-cancelled-result-01.stderr'),'archive.stderr'),
                    (Path(__file__),'retention-script.py'),
                    (Path('/private/tmp/e46-request-scientific-redirect-01.py'),'cancel-observer.py'),
                    (Path('/private/tmp/e46-request-scientific-redirect-01.stdout'),'cancel-observer.stdout'),
                    (Path('/private/tmp/e46-request-scientific-redirect-01.stderr'),'cancel-observer.stderr'),
                    (Path('/private/tmp/e46-scientific-redirect-observation-01.json'),'cancel-observation.json')):
    copy(source,'execution/'+name)
for path in (REVIEW,REVIEW.with_suffix('.md'),
             Path('/private/tmp/e46-recovery-first-probe-static-comparison-01.json'),
             Path('/private/tmp/e46-negative-probe-prediction-comparison-01.md'),
             Path('/private/tmp/e46-component-box-counterexample-01.md')):
    copy(path,'reviews/'+path.name)
domain=hashlib.sha256(str(REPO).encode()).hexdigest()[:16]
for kind in ('run','audit'):
    path=Path(tempfile.gettempdir())/f'ariadna-e46-{domain}-{pub["qualification_sha256"]}-{kind}.claim'
    claim=read(path)
    assert claim['kind']==kind and claim['output']==str(PARENT/'run')
    copy(path,'claims/'+kind+'.json')
report={'schema':'ariadna-e46-cancelled-process-result-v1',
        'retained_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'episode':'E46.3 corrected serialized-context execution',
        'measured_head':pub['qualified_head'],'qualification_sha256':pub['qualification_sha256'],
        'candidate_id':'d0004-t0001','preflight_exit_code':0,'run_exit_code':0,'cold_audit_exit_code':0,
        'process_status':process['status'],'outcome':result['outcome'],
        'artifact_valid':audit['artifact_valid'],'accepted_control_changes':0,
        'target_closure':False,'physical_validation':False,'M3_task_3_9_closed':False,
        'current_physical_rank':None,'numerical_correction_accepted':False,
        'accepted_commands_changed':False,'accepted_fuel_change_kg':0.0,
        'observations':observations,'complete_forward_arcs':13194,'reverse_arcs':3,
        'native_arcs':13197,'original_epoch_checks':39582,'terminal_capsules':13194,
        'phase_outer_resources':{name:times(name) for name in ('preflight','run','audit')},
        'collection_inner':{key:process[key] for key in ('elapsed_s','cpu_s','maximum_resident_set_size','retained_bytes')},
        'inner_metrics_scope':'Controller process; outer preflight, interpreter/entry overhead and separate cold audit are separate. Observation RSS is process high-water, not per-case increment.',
        'ephemeris_query_count':process['ephemeris_query_count'],
        'ephemeris_query_count_status':process['ephemeris_query_count_status'],
        'archive':archive,'files':files,
        'measured_reason':'Initial scalar position-dominated affine objective chose speed worsening, although the initial predictor and an actual negative-azimuth sensitivity probe both show joint progress. Cancelled after three complete probes to revise selection before more full-ladder work.',
        'remaining_refresh_proven_useless':False,
        'probe_promoted_to_accepted':False,
        'next_action':'Prospectively qualify the smallest existing-SLSQP proposal adaptation that produces robust improvement of both original residual blocks. Preserve model, command domain and strict T2/conditional-T3/actual-unreset acceptance. Partial current response does not establish physical rank.',
        'automation':'PAUSED'}
put(OUT/'result.json',report)
print(json.dumps({'output':str(OUT),'files':len(files),'result_sha256':sha(OUT/'result.json'),
                  'archive_sha256':archive['archive_sha256'],'parts':len(archive['parts'])}))

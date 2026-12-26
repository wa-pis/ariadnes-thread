"""Retain immutable failed E46 process, without claiming physical success."""
from __future__ import annotations
import datetime,hashlib,json,pathlib,re,shutil,tempfile
repo=pathlib.Path('/Users/agrudin/dev/my/ariadna')
root=pathlib.Path('/private/tmp/ariadna-e46-retained-20261226')
out=repo/'docs/adr/experiments/0456-refused-run'
def read(p):return json.loads(p.read_bytes())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as s:
  for b in iter(lambda:s.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def put(p,v):
 with p.open('x') as s:s.write(json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n')
def times(n):
 t=(root/(n+'.stderr')).read_text();v={k:float(re.search(r'^'+k+r' ([0-9.]+)$',t,re.M)[1]) for k in ('real','user','sys')}
 return {'wall_s':v['real'],'cpu_user_s':v['user'],'cpu_system_s':v['sys'],'maximum_resident_set_size_bytes':int(re.search(r'^\s*(\d+)\s+maximum resident set size$',t,re.M)[1]),'precision_s':0.01,'raw_log':'execution/'+n+'.stderr'}
p=read(root/'run/process.json');a=read(root/'run-archive.json');e=read(root/'run/first-error.json');guard=read(root/'cold-audit-imports.json');pub=read(root/'publication.json');left=read(root/'run/observations/case-00000000/left/result.json')
assert p['status']=='process-error' and e=={'message':'E37: E45 profile context differs','type':'ValueError'}
assert a['all_process_file_digests_verified'] and a['process_sha256']==sha(root/'run/process.json') and a['original_file_bytes']==p['retained_bytes']+(root/'run/process.json').stat().st_size
assert left['complete'] and left['attempted_arcs']==left['accepted_endpoints']==4398 and left['first_error'] is None
assert not guard['maintained_entry_returned'] and not guard['blocked_import_attempts'] and not guard['loaded_scientific_modules']
assert not (root/'run/observations/case-00000000/observation.json').exists() and not (root/'run/result.json').exists() and not (root/'run-audit.json').exists()
assert pub['qualified_head']=='33ad44afcfd8c377d725c9dcc8a4fb8aaef71221' and pub['remote_verified']
assert not out.exists();out.mkdir();copied={}
def copy(s,n):
 t=out/n;t.parent.mkdir(parents=True,exist_ok=True);assert not t.exists() and s.is_file() and not s.is_symlink();shutil.copyfile(s,t);assert sha(t)==sha(s);copied[n]={'bytes':t.stat().st_size,'sha256':sha(t)}
for n in ('publication.json','publication-push.stdout','publication-push.stderr','preflight.json','preflight.stdout','preflight.stderr','run.stdout','run.stderr','audit.stdout','audit.stderr','cold-audit-imports.json','cold-audit-guard.py','run-archive.json'):copy(root/n,'execution/'+n)
for n in ('request.json','base.json','qualification.json','initial.json','process.json','first-error.json','events/event-00000000.json','solver/attempt-00000000/return-00000000.json','observations/case-00000000/case.json','observations/case-00000000/resources.json','observations/case-00000000/left/base.json','observations/case-00000000/left/result.json','observations/case-00000000/left/capture.json','observations/case-00000000/left/indices/segment-00004397.json'):
 copy(root/'run'/n,'run/'+n)
for s,n in ((pathlib.Path('/private/tmp/e46-archive-refused-run-01.py'),'archive-script.py'),(pathlib.Path('/private/tmp/e46-archive-refused-run-01.stdout'),'archive.stdout'),(pathlib.Path('/private/tmp/e46-archive-refused-run-01.stderr'),'archive.stderr'),pathlib.Path('/private/tmp/e46-retain-refusal-01.py') and (pathlib.Path('/private/tmp/e46-retain-refusal-01.py'),'retention-script.py')):copy(s,'execution/'+n)
domain=hashlib.sha256(str(repo).encode()).hexdigest()[:16]
for kind in ('run','audit'):
 c=pathlib.Path(tempfile.gettempdir())/f'ariadna-e46-{domain}-{pub["qualification_sha256"]}-{kind}.claim';v=read(c);assert v['kind']==kind and v['output']==str(root/'run');copy(c,'claims/'+kind+'.json')
parts=[];joined=hashlib.sha256()
with (root/'run.tar.gz').open('rb') as s:
 while b:=s.read(64*1024*1024):
  n=f'archive/run.tar.gz.part-{len(parts):03d}';t=out/n;t.parent.mkdir(exist_ok=True)
  with t.open('xb') as f:f.write(b)
  pin=hashlib.sha256(b).hexdigest();joined.update(b);d={'path':n,'sha256':pin,'bytes':len(b)};parts.append(d);copied[n]={'sha256':pin,'bytes':len(b)}
assert joined.hexdigest()==a['archive_sha256']
report={'schema':'ariadna-e46-refused-process-result-v1','retained_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'episode':'E46.3','measured_head':pub['qualified_head'],'qualification_sha256':pub['qualification_sha256'],'candidate_id':'d0004-t0001','preflight_exit_code':0,'run_exit_code':1,'cold_audit_exit_code':1,'process_status':p['status'],'first_error':e,'campaign_result_published':False,'accepted_control_changes':0,'physical_validation':False,'target_closure':False,'M3_task_3_9_closed':False,'full_campaign_artifact_valid':False,'native_attempts_observed':4399,'native_attempts_scope':'4398 collected forward arcs plus saved attempted reverse; complete campaign audit refused before reading them','complete_forward_claim':left,'original_cold_audit_refusal':'E37: E46 process incomplete or evidence changed','cold_scientific_imports':0,'phase_outer_resources':{n:times(n) for n in ('preflight','run','audit')},'collection_inner':{k:p[k] for k in ('elapsed_s','cpu_s','maximum_resident_set_size','retained_bytes')},'ephemeris_query_count':None,'ephemeris_query_count_status':'unavailable','archive':a|{'parts':parts},'diagnosis':'Live native-prepared manifest retains 18 tuple containers; persisted JSON has arrays. Shared strict audit compares literal base equality. Saved identity/profile agree. Canonical JSON context bytes are unchanged. This is a technical representation refusal, not physical infeasibility.','next_action':'Qualify a narrow in-process serialized-context correction with native-shaped artificial regressions; preserve consumed run/audit and negative evidence. Any corrected execution must use fresh source qualification and distinct invocation/output; do not relabel or resume this process.','automation':'PAUSED','files':copied}
put(out/'result.json',report)
print(json.dumps({'output':str(out),'files':len(copied),'archive_sha256':a['archive_sha256'],'parts':len(parts),'result_sha256':sha(out/'result.json')}))

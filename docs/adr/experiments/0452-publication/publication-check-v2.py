from pathlib import Path
import gzip,hashlib,json,math,re,subprocess,urllib.parse
r=Path('/Users/agrudin/dev/my/ariadna')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 return json.loads(p.read_text(),parse_constant=lambda v:(_ for _ in ()).throw(ValueError(v)))
def finite(v):
 if isinstance(v,float): assert math.isfinite(v)
 elif isinstance(v,dict):
  for z in v.values():finite(z)
 elif isinstance(v,list):
  for z in v:finite(z)
def words(v):
 if isinstance(v,float):return v.hex()
 if isinstance(v,list):return [words(z) for z in v]
 if isinstance(v,dict):return {k:words(z) for k,z in v.items()}
 return v
x=read(r/'docs/adr/experiments/0452-ignition-rebaseline-design.json');finite(x)
a=read(r/x['reference_authority_path']);assert sha(r/x['reference_authority_path'])==x['reference_authority_sha256']
for p,h in x['pins'].items():assert sha(r/p)==h==a['digests'][str(Path(p).relative_to('docs/adr/experiments/0445'))],p
for p,h in x['evidence_files'].items():assert sha(r/p)==h,p
for z in x['reviews'].values():assert sha(r/z['path'])==z['sha256']
assert sha(r/x['original_static_inventory']['path'])==x['original_static_inventory']['sha256']
original=read(r/x['original_static_inventory']['path'])
for k in ['references','pins','native_constructors','reference_authority_path','reference_authority_sha256','base_revision']:
 assert x[k]==original[k],k
for role,z in x['integrator_settings_by_profile_and_logical_arc'].items():
 for name,v in z.items():
  p=r/v['source_path']; assert sha(p)==v['sha256']
  saved=json.loads(gzip.decompress(p.read_bytes()))['settings'];finite(saved)
  assert v['settings']==saved and v['settings_float_words']==words(saved),(role,name)
p=r/x['plan']['path'];assert sha(p)==x['plan']['sha256']
b=gzip.decompress(p.read_bytes());assert hashlib.sha256(b).hexdigest()==x['plan']['canonical_uncompressed_sha256']
plan=json.loads(b);finite(plan);assert len(plan['segments'])==4398
assert plan['native_attempts_if_both_profiles_complete']==8796
assert plan['execution_authority'] is False
assert plan['target_closure'] is False and plan['physical_validation'] is False
assert x['execution_authority'] is False and x['implementation_status']=='unstarted'
q=read(r/'docs/adr/experiments/0450-checkpoint-qualification.json')
for p,h in q['inputs']['sources'].items():assert sha(r/p)==h,p
review=(r/'docs/adr/experiments/0452-design/source-independent-review.txt').read_text()
pins=re.findall(r'^([0-9a-f]{64})  (src/\S+)$',review,re.M)
assert len(pins)==13
for h,p in pins:assert sha(r/p)==h,p
changed=subprocess.check_output(['git','diff','--name-only'],cwd=r,text=True).splitlines()
allowed=['CURRENT_STATE.md','docs/adr/README.md','openspec/ROADMAP.md','openspec/changes/refine-physical-trajectory/design.md','openspec/changes/refine-physical-trajectory/proposal.md','openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md','openspec/changes/refine-physical-trajectory/tasks.md']
assert set(changed)==set(allowed),changed
subprocess.run(['git','diff','--check'],cwd=r,check=True)
assert len((r/'CURRENT_STATE.md').read_text().splitlines())<60
assert sha(r/'moon_to_mars.py')==hashlib.sha256(subprocess.check_output(['git','show','HEAD:moon_to_mars.py'],cwd=r)).hexdigest()
files=[r/p for p in allowed]+[r/'docs/adr/0452-design-accepted-ignition-rebaseline.md']
links=0;anchors=0
for p in files:
 s=p.read_text()
 for raw in re.findall(r'(?<!!)\[[^\]]+\]\(([^\n)]+)\)',s):
  raw=raw.split(' "',1)[0].strip('<>')
  u=urllib.parse.urlsplit(raw)
  if u.scheme or raw.startswith('//'):continue
  qpath=Path(urllib.parse.unquote(u.path))
  target=(p.parent/qpath).resolve() if u.path else p
  assert target.exists(),(str(p.relative_to(r)),raw)
  links+=1
  if u.fragment and target.is_file() and target.suffix=='.md':
   slugs=[];seen={}
   for h in re.findall(r'^#{1,6}\s+(.+?)\s*#*$',target.read_text(),re.M):
    z=re.sub(r'[^\w\- ]','',h.lower()).replace(' ','-')
    n=seen.get(z,0);seen[z]=n+1;slugs.append(z+('-'+str(n) if n else ''))
   assert urllib.parse.unquote(u.fragment) in slugs,(raw,'anchor',str(target))
   anchors+=1
# Every new JSON (including saved harness receipts) must be finite JSON.
jsons=list((r/'docs/adr/experiments/0452-design').glob('*.json'))+[r/'docs/adr/experiments/0452-ignition-rebaseline-design.json']
for p in jsons:finite(read(p))
result={'schema':'ariadna-e45-design-publication-check-v1','base_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),'passed':True,'saved_reference_pins':len(x['pins']),'unchanged_qualified_runtime_pins':len(q['inputs']['sources']),'source_review_pins':len(pins),'settings_records':6,'plan_segments_per_profile':4398,'native_attempts_if_both_complete':8796,'local_links':links,'local_anchors':anchors,'current_state_lines':len((r/'CURRENT_STATE.md').read_text().splitlines()),'runtime_changed':False,'runtime_tests_rerun':False,'native_or_spice_calls':0,'trajectory_integrations':0,'optimizer_calls':0,'physical_validation':False,'target_closure':False,'design_sha256':sha(r/'docs/adr/experiments/0452-ignition-rebaseline-design.json'),'checked_files':{str(p.relative_to(r)):sha(p) for p in files}}
Path('/private/tmp/e45-design-publication-check.json').write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='checked_files'},sort_keys=True))

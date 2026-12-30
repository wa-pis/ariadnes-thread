"""Independent saved-custody cross-check; no project imports/auditor/native/test."""
from pathlib import Path
import ast,datetime,hashlib,json,os,platform,subprocess,sys,time
ROOT=Path('/Users/agrudin/ariadna/e47-science-20261230/scoped-01')
PARENT=ROOT/'run'; CHECK=ROOT/'parent-check-01'; REPO=Path('/Users/agrudin/dev/my/ariadna')
OUT=Path(__file__).resolve().parent
SOURCE_SHA='9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c'
Q_SHA='26aeb75f091ff7a532ff3d423952ea6e45fb7cb151c5c4a965c93d23a363cc7b'
PRODUCER_SHA='31f9d9e824228453bc38b3534e4d62e51aa67022a4cf57178176a66c695095b4'
HEAD='0c0adc26fe38b72b5de6f029a0ab75a600b87711'
started=time.monotonic();checks=[]
def need(value,message):
 if not value:raise AssertionError(message)
 checks.append(message)
def encode(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 raw=p.read_bytes();v=json.loads(raw);need(encode(v)==raw,'canonical JSON '+str(p));return v
def safe(p):
 need(p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents)),'safe retained path '+str(p));return p
def pin(d):
 need(type(d)is dict and set(d)=={'path','sha256'},'exact descriptor fields')
 p=safe(Path(d['path']));need(p.is_file() and sha(p)==d['sha256'],'descriptor SHA '+str(p));return p
def desc(p):return {'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size}
receipt=read(CHECK/'receipt.json')
need(receipt['schema']=='ariadna-e47-old-generation-cold-check-v2','genuine producer schema v2')
for key in ('before','after','process','producer_source','qualification'):pin(receipt[key])
need(Path(receipt['producer_source']['path'])==REPO/'src/space_nav/research_e47/parent_check.py' and receipt['producer_source']['sha256']==PRODUCER_SHA,'exact reviewed producer31f path/SHA')
source=(REPO/'src/space_nav/research_e47/parent_check.py').read_text()
assign=next(n for n in ast.parse(source).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='DRIVER' for t in n.targets))
driver=ast.literal_eval(assign.value)
need(hashlib.sha256(driver.encode('ascii')).hexdigest()==receipt['driver_sha256']=='dd4c43c788851edda13e6665e439da4083357750f108a707214ebbf81bc69922','exact fixed driver from pinned producer AST')
need("{'tudatpy','spiceypy'}" in driver and "entry.main(['check',str(parent),str(repo)])" in driver,'driver actual maintained check and two-package guard')
need((CHECK/'before.json').read_bytes()==(CHECK/'after.json').read_bytes(),'before/after exact raw byte equality')
before=read(CHECK/'before.json');after=read(CHECK/'after.json')
need(before==after and before['logical_repo']==str(REPO) and before['parent_root']==str(PARENT) and before['qualified_head']==HEAD,'original logical repo/parent/head unchanged')
q=read(CHECK/'qualification.json');need(sha(CHECK/'qualification.json')==Q_SHA,'exact preserved old Q26aeb')
need(q['schema']=='ariadna-e47-continuous-qualification-v1' and q['initial_action']=='model-validation' and q['qualification_only'] and q['retained_executed'] is False,'old continuous qualification scope unchanged')
need(before['inputs']==q['inputs'],'before inputs equal original Q source/runtime inputs')
current_sources={str(p.relative_to(REPO)):sha(p) for p in sorted((REPO/'src/space_nav').rglob('*.py'))}
old_root=safe(Path(receipt['source_root']))
old_sources={str(p.relative_to(old_root)):sha(p) for p in sorted((old_root/'src/space_nav').rglob('*.py'))}
need(len(current_sources)==183 and current_sources==old_sources==before['inputs']['sources'],'all183 preserved/current source bytes exact')
need(hashlib.sha256(encode(current_sources)).hexdigest()==SOURCE_SHA,'exact183 source inventory9e7a496')
need(sha(REPO/'docs/adr/experiments/0462-qualification.json')==Q_SHA,'original logicalrepo Q still exact')
need(subprocess.check_output(['/usr/bin/git','-C',str(REPO),'rev-parse','HEAD'],env=dict(os.environ,GIT_OPTIONAL_LOCKS='0')).decode().strip()==HEAD,'current HEAD original0c0adc26')
runtime=before['inputs']['runtime'];python=Path('/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12')
need(tuple(sys.version_info[:3])==(3,12,14) and sys.implementation.name=='cpython' and sys.platform=='darwin' and platform.machine()=='arm64','current observer runtime CPython3.12.14 darwin arm64')
need(sha(python)==runtime['python_sha256']=='795d8316b7dabff1c64e56d5f5787caf0fe1b1e18580d34fc3a4956d501475c2','actual pinned Python binary bytes')
for name,item in runtime['packages'].items():
 record=python.parent.parent/'conda-meta'/(item['build']+'.json')
 need(record.is_file() and sha(record)==item['sha256'],'current exact Conda record '+name)
process=read(CHECK/'process.json');need(process['returncode']==0,'actual old check child exit0')
need(process['cwd']==str(REPO) and process['argv']==[str(python),'-IB','-c',driver,str(REPO),str(PARENT)],'actual child fixed argv/Python/original logical paths')
need(pin(process['executable'])==python,'child executable descriptor exact')
stdout_path=pin(process['stdout']);stderr_path=pin(process['stderr']);need(stderr_path.read_bytes()==b'','old cold child stderr empty')
output=read(stdout_path)
need(output['schema']=='ariadna-e47-old-generation-cold-output-v1' and output['entry_path']==str(REPO/'src/space_nav/research_e47/native_entry.py'),'actual cold output original entry identity')
need(output['inputs']==before['inputs'] and output['main_argv']==['check',str(PARENT),str(REPO)],'actual cold output inputs/maintained main argv')
main_raw=bytes.fromhex(output['main_stdout_hex']);main=json.loads(main_raw);need(encode(main)==main_raw and main['artifact_valid'] is True,'actual maintained main raw output artifact_valid true')
outer_path=ROOT/'parent-check-process-01/process.json'
need(sha(outer_path)=='b9772ebf36c3b903c78ebd59c31a66d599b58a99108b728bec9b04094fb26ac1','root-authenticated outer actual process SHA')
outer=read(outer_path);outer_started=read(pin(outer['started']))
for key in ('stdout','stderr'):pin(outer[key])
need(outer['returncode']==outer['raw_wait_status']==0 and Path(outer['stderr']['path']).read_bytes()==b'','outer actual OS wait4 raw0/exit0/stderr0')
expected_outer=[str(python),'-IB','-m','space_nav.research_e47.parent_check',str(REPO),str(PARENT),str(CHECK)]
need(outer['argv']==outer_started['argv']==expected_outer and outer['cwd']==outer_started['cwd']==str(REPO),'outer actual producer argv and logicalcwd')
need(outer['elapsed_clock']=='monotonic' and abs(outer['elapsed_s']-1295.43418225)<1e-6 and abs(outer['cpu_s']-1269.601233)<1e-6,'outer scopes monotonic1295.43418225 and wait4CPU1269.601233')
custody=before['parent_custody'];mapping=custody['files'];ordered=['events/event-00000000.json','events/event-00000001.json']
need(custody['ordered_events']==ordered,'ordered committed event list exactly two')
entries=list(PARENT.rglob('*'))
need(all(not p.is_symlink() and (p.is_file() or p.is_dir()) for p in entries),'no nonregular or symlink parent evidence')
files=sorted(p for p in entries if p.is_file())
need({str(p.relative_to(PARENT)) for p in files}==set(mapping),'raw parent file set exactly sealed before inventory')
raw_bytes=0
for p in files:
 need(sha(p)==mapping[str(p.relative_to(PARENT))],'raw member SHA '+str(p.relative_to(PARENT)))
 raw_bytes+=p.stat().st_size
need(len(files)==26462 and raw_bytes==831172291,'all26462 raw files/831172291 bytes exactly authenticated')
for field,name in (('process_sha256','process.json'),('base_sha256','base.json'),('request_sha256','request.json'),('qualification_sha256','qualification.json')):
 need(custody[field]==mapping[name],'custody role hash '+field)
native=read(PARENT/'process.json')
need(native['status']=='returned' and native['digests']=={n:s for n,s in mapping.items() if n!='process.json'},'actual native process seal exactly covers all other26461 files')
request=read(PARENT/'request.json');base=read(PARENT/'base.json')
need(request['qualification_sha256']==Q_SHA==base['manifest']['qualification_sha256']==custody['qualification_sha256'],'request/base/Q process context exact')
need(before['qualification']=={'path':str(REPO/request['qualification_path']),'sha256':Q_SHA},'before original qualification logical identity')
prefix=output['prefix'];need(prefix['schema']=='ariadna-e47-progress-v1' and prefix['prefix_valid'] is True and prefix['committed_events']==2 and prefix['resume_authorized'] is False,'prefix2events valid and explicitly nonresume')
need(prefix['uncommitted_event_files']==[] and prefix['unconsumed_observations']==[] and prefix['unconsumed_solver_directories']==[] and prefix['unconsumed_confirmation'] is False,'prefix no unconsumed/uncommitted activity')
state=prefix['last_state'];need(prefix['last_state_sha256']==hashlib.sha256(encode(state)).hexdigest(),'last state canonical digest exact')
initial=read(PARENT/'initial.json');refresh=read(PARENT/ordered[0]);attempt=read(PARENT/ordered[1]);result=read(PARENT/'result.json')
need(refresh['kind']=='refresh' and refresh['state_sha256']==hashlib.sha256(encode(initial)).hexdigest(),'refresh bound original initial state')
need(refresh['model']==state['model'] and refresh['outcome']=='not-started' and len(refresh['refs'])==13,'prefix exact admitted13point refreshed model')
model=state['model'];need(model['kind']=='coordinate-observed' and model['admitted'] is True and model['observed_current_response'] is True and model['validation_required'] is False,'current measured coordinate response admitted')
need(model['scope']=={'kind':'coordinate','axes':[3,4,6],'unmeasured_columns':'undefined','radius_cap_normalized':0.125} and model['widths']==[0.25,0.125] and model['physical_rank'] is None,'exact measured right scope/cap/widths no physicalrank')
need(all(state[k]==initial[k] for k in ('center_hex','t2','t3','radius_hex')) and float.fromhex(state['radius_hex'])==1.5,'accepted center/pair/radius unchanged; only measured model updated')
need(attempt['kind']=='attempt' and attempt['state_sha256']==prefix['last_state_sha256'] and attempt['outcome']=='uncertified-constrained-solution','attempt bound refreshed unchanged accepted state')
proposal=attempt['proposal'];cert=proposal['certificate']
need(proposal['classification']=='numerical-error' and proposal['admitted'] is False and cert['feasible'] is True and cert['passed'] is False and cert['gap']==1.816236565887532e-7 and cert['tolerance']==1e-7,'feasible numerical certificate refusal preserved; no certified coverage refusal')
need(all(attempt[k] is None for k in ('candidate','t3','profile','next_model')) and attempt['result']['confirmed'] is False,'no correctionT2/T3/profile/modellearning dispatch')
need(result['outcome']==main['outcome']==prefix['summary']['outcome']=='uncertified-constrained-solution' and result['accepted_steps']==main['accepted_steps']==0 and result['last_center_hex']==state['center_hex'],'actual main/result/prefix preserve numerical stop and zero accepted steps')
need(result['physical_validation'] is result['orbit_closure'] is False and prefix['physical_validation'] is False,'no closure/physicalvalidation claim')
need((CHECK/'before.json').read_bytes()==(CHECK/'after.json').read_bytes() and sha(REPO/'src/space_nav/research_e47/parent_check.py')==PRODUCER_SHA,'critical before/after/producer pins remain unchanged at review end')
report={'schema':'ariadna-scoped01-independent-cold-custody-review-v1','passed':True,'review_mode':'stdlib-only independent saved-byte/process-custody verification; no project auditor rerun',
'prior_authorship':'Reviewer authored parent_check producer/entry and some model/policy/controller code. This is algorithmic cross-verification and a fresh static countersign, not unaffiliated authorship.',
'receipt':desc(CHECK/'receipt.json'),'outer_process':desc(outer_path),'before':desc(CHECK/'before.json'),'after':desc(CHECK/'after.json'),'actual_child_process':desc(CHECK/'process.json'),'actual_child_stdout':desc(stdout_path),
'source_count':183,'source_sha256':SOURCE_SHA,'producer_sha256':PRODUCER_SHA,'driver_sha256':receipt['driver_sha256'],'qualification_sha256':Q_SHA,'logical_repo':str(REPO),'qualified_head':HEAD,
'raw_custody':{'files':len(files),'bytes':raw_bytes,'all_hashes_match':True,'native_process_seal_matches':True,'ordered_events':ordered},
'prefix':{'valid':True,'committed_events':2,'resume_authorized':False,'complete_field':prefix['complete'],'complete_field_scope':'Progress-view field; actual main artifact_valid and native process returned verified separately.','last_state_sha256':prefix['last_state_sha256'],'scope':model['scope'],'admitted':True,'accepted_center_pair_radius_unchanged':True,'model_only_refreshed':True},
'numerical_result':{'outcome':result['outcome'],'gap':cert['gap'],'tolerance':cert['tolerance'],'feasible':True,'certificate_passed':False,'physical_candidate_dispatched':False,'accepted_steps':0,'coverage_expansion_certified':False},
'resources':{'outer_elapsed_monotonic_s':outer['elapsed_s'],'outer_wait4_cpu_s':outer['cpu_s'],'outer_maximum_rss_bytes':outer['maximum_resident_set_size_raw'],'inner_elapsed_monotonic_s':process['elapsed_s'],'inner_child_cpu_s':process['child_cpu_s'],'scope_note':'Distinct outer producer and inner check child scopes, not additional scientific work or awake UTC duration.'},
'import_guard_evidence':{'saved_driver_explicitly_blocks':['tudatpy','spiceypy'],'saved_driver_numpy_scipy_absence':'not independently measured; no absence claim','this_review_project_or_scientific_imports':0},
'checks_count':len(checks),'limits':['No fresh native or numerical audit was rerun; actual pinned old maintained check output is authenticated as evidence.','Source/runtime verification covers full183 sources, Python bytes and exact pinned Conda metadata; actual old Q/native admission is evidenced by the recorded successful old main.','Static metadata/custody review does not establish physical validation or change the recorded numerical refusal.'],
'actions':{'project_auditor_reruns':0,'tests_native_solver_science':0,'canonical_run_existing_artifact_or_claim_writes':0,'new_external_review_files_only':True},
'elapsed_monotonic_s':time.monotonic()-started,'completed_observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(OUT/'checks.json').write_bytes(encode(checks));(OUT/'report.json').write_bytes(encode(report))
(OUT/'report.md').write_text('# Scoped01 original-generation cold-check custody countersign\n\nPASS. Independently authenticated the actual original logical-repo check process, fixed producer/driver/Python argv, copied and current183 source/runtime/Q identities, exact before/after bytes and all26,462 sealed raw files/831,172,291 bytes. Actual main returned artifact_valid; outer wait4 raw0/exit0/stderr0. Prefix has2committed events, valid/nonresume; admitted coordinate scope3/4/6 survives at unchanged accepted center/pair/radius. Numerical certificate refusal remains and no physical candidate was dispatched.\n\nNo project auditor, test, native, solver or scientific call was rerun. Prior authorship includes the producer/entry and model/policy/controller portions; this is algorithmic cross-verification, not unaffiliated authorship. Saved driver explicitly guards TudatPy and SPICE only; NumPy/SciPy absence was not independently measured. Review itself used standard library only.\n\nDetailed scopes, pins, limits and counts are in report.json; checks.json retains individual successful comparisons. Existing canonical/run/evidence/claims were read only.\n')
print(json.dumps({'report':desc(OUT/'report.json'),'checks_count':len(checks),'files':len(files),'bytes':raw_bytes,'elapsed_monotonic_s':report['elapsed_monotonic_s']},sort_keys=True))

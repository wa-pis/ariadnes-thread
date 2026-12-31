"""Independent read-only cold replay of actual final native artificial cases."""
from pathlib import Path
from importlib.abc import MetaPathFinder
import ctypes,hashlib,importlib.util,json,os,subprocess,sys
OUT=Path(__file__).resolve().parent;WORK=OUT.parent;REPO=Path('/Users/agrudin/dev/my/ariadna');PROOF=WORK/'science-owner-controller-01';INSTALL=WORK/'qualification-owner-installation-01'
class Guard(MetaPathFinder):
 def find_spec(self,name,path=None,target=None):
  if name.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'}:raise AssertionError('cold review forbids scientific import')
sys.meta_path.insert(0,Guard());sys.path.insert(0,str(REPO/'src'))
def forbidden(*args,**kwargs):raise AssertionError('cold review attempted OS control or live native probe')
os.kill=forbidden;ctypes.CDLL=forbidden
for name in ('Popen','run','call'):setattr(subprocess,name,forbidden)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_bytes());pin=lambda p:{'path':str(p),'sha256':sha(p)}
controller=REPO/'scripts/e47_science_owner.py';assert sha(controller)=='8283483d4cdaf055ea51d9de265a088cbe1f44de3a658ef4018821dcadcdc334'
spec=importlib.util.spec_from_file_location('independent_current_science_owner',controller);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
e=PROOF/'diagnostic-evidence-02.json';assert sha(e)=='d83e5629dab2fdc049d13f1a47608ed7d080430bf9b5b18407ff0ae7579f1c38'
evidence=read(e);implementation=m.pins(INSTALL);assert implementation==evidence['implementation']
m.diagnostics(pin(e),implementation)
before=read(PROOF/'custody-before-02.json');after=read(PROOF/'custody-after-02.json');assert before==after
assert before['implementation']==implementation
current={str(p.relative_to(REPO)):sha(p) for p in sorted((REPO/'src/space_nav').rglob('*.py'))};assert current==before['sources'] and len(current)==184
claims=Path('/Users/agrudin/ariadna/e46-state/claims');assert {str(p):pin(p) for p in sorted(claims.rglob('*')) if p.is_file()}==before['permanent_claims']
raw=read(PROOF/'artificial-diagnostics-02.process.json');assert raw['raw_wait_status']==raw['returncode']==0 and (PROOF/'artificial-diagnostics-02.stderr').read_bytes()==b''
assert raw['stdout_sha256']==sha(PROOF/'artificial-diagnostics-02.stdout') and raw['stderr_sha256']==sha(PROOF/'artificial-diagnostics-02.stderr')
core=read(WORK/'qualification-repository-owner-01/core-qualified-01/proof.json');assert core['scope']['interactive_app_identity']['executable']==implementation['native_binary']['path'] and core['scope']['interactive_app_executable_sha256']==implementation['native_binary']['sha256']
assert implementation['native_binary']['sha256']=='fbb19d42f8abf6fa01351661a7fc96cfd1b3e7e1c14a43d322a68d847f648326'
results={};scope_zero=True
for name,item in evidence['cases'].items():
 assert pin(Path(item['path']))==item;case=read(Path(item['path']));intent_path=Path(case['intent']['path']);intent=read(intent_path);out=Path(intent['output'])
 assert intent['mode']=='artificial' and intent['scientific_authority'] is False and intent['inputs'] is intent['evidence'] is None
 result=m.audit(intent_path,case['intent']['sha256']);results[name]=result
 for service in ('work','power'):
  process=read(out/(service+'-cleanup-after.process.json'));target=process['argv'][-1];uid,label=target.split('/')[1:]
  assert process['returncode']==113 and process['raw_wait_status']==113*256
  assert (out/(service+'-cleanup-after.stdout')).read_bytes()==b''
  expected='Bad request.\nCould not find service "'+label+'" in domain for user gui: '+uid+'\n'
  assert (out/(service+'-cleanup-after.stderr')).read_text()==expected
 if name=='boundary':
  frames=[read(Path(p['path'])) for p in case['samples']];duration=(frames[-1]['monotonic_ns']-frames[0]['monotonic_ns'])/1e9
  results[name]['sustained_observed_progress_s']=duration;assert duration>=30
 assert case['final_owner_same_identity_alive'] is False
assert sha(controller)==implementation['controller']['sha256']
assert not any(k.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'} for k in sys.modules)
result={'schema':'ariadna-science-owner-independent-actual-artificial-cold-review-v1','passed':True,'controller':pin(controller),'diagnostic_evidence':pin(e),'actual_process':pin(PROOF/'artificial-diagnostics-02.process.json'),'cases':results,'both_case_all_artifact_pins_rehashed':True,'raw_attribution_control_cleanup_replayed':True,'all_five_exact_saved_identities_and_heartbeat_bytes_replayed':True,'all_four_exact_service_absence_stderr_stdout_and_raw113_checked':True,'actual_source184_claims_and_implementation_custody_unchanged':True,'same_native_executable_path_and_hash_as_maintained_five_case_proof':True,'source_count':184,'source_sha256':m.helpers().digest(current),'scientific_imports':[],'OS_commands':0,'signals':0,'launches':0,'live_native_probes':0,'physical_integrations':0,'claims_consumed':0,'canonical_writes':0,'actual_new_Q_science_admission':'PENDING fullQ/CI/publication/preflight','scientific_authority':False}
with (OUT/'actual-artificial-cold-review.json').open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps({'passed':True,'controller_sha256':sha(controller),'diagnostic_evidence_sha256':sha(e),'cases':results,'OS_commands':0,'signals':0,'launches':0,'physical_integrations':0},sort_keys=True))

"""Read-only real retained descriptor and authoritative API compatibility checks."""
from pathlib import Path
from importlib.abc import MetaPathFinder
import ast,hashlib,inspect,json,runpy,sys
REPO=Path('/Users/agrudin/dev/my/ariadna');OUT=Path(__file__).resolve().parent;WORK=OUT.parent
class Guard(MetaPathFinder):
 def find_spec(self,name,path=None,target=None):
  if name.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'}:raise AssertionError('metadata review forbids '+name)
sys.meta_path.insert(0,Guard());sys.path.insert(0,str(REPO/'src'))
from space_nav.research_e47 import native_entry as entry,owner
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_bytes());pin=lambda p:{'path':str(p),'sha256':sha(p)}
source=OUT/'e47_science_owner.py';m=runpy.run_path(str(source),run_name='science_interface409cb');m['scientific_inputs'].__globals__['REPO']=REPO;m['scientific_inputs'].__globals__['HELPER']=REPO/'src/space_nav/research_e47/one_shot.py'
qpath=REPO/'docs/adr/experiments/0463-scoped-response/run/qualification.json';q=read(qpath)
proposal=owner.pin(REPO,q['proposal']);absolute={'path':str(proposal),'sha256':q['proposal']['sha256']}
assert m['verify'](absolute)==proposal and owner.pin(REPO,q['proposal'])==proposal
relative_rejected=False
try:m['verify'](q['proposal'])
except ValueError:relative_rejected=True
assert relative_rejected
proof_path=owner.pin(REPO,q['lifecycle_proof']);oldproof=read(proof_path)
newproof=read(WORK/'qualification-repository-owner-01/core-qualified-01/proof.json');app=newproof['scope']['interactive_app_identity']
intent={'mode':'science','scientific_authority':'maintained-native-admission-required','output':str(OUT/'no-launch-real-Q'),'runtime':owner.runtime()}
try:m['make_plan'](intent,OUT/'unwritten-intent.json','0'*64,app,({'qualification':pin(qpath),'proposal':absolute},{},oldproof))
except ValueError as e:assert 'another native executable' in str(e)
else:raise AssertionError('historical Q owner must not carry onto final native app')
signatures={}
for name,fn,args,kwargs in [('native_entry.authorize',entry.authorize,(REPO,qpath,sha(qpath),object(),{}),{}),('native_entry.confirmation',entry.confirmation,(REPO,{},'0'*64,'1'*64),{'standing_grant':{}}),('native_entry.initial_action',entry.initial_action,({},),{}),('owner.qualification',owner.qualification,(REPO,{},{}),{}),('owner.pin',owner.pin,(REPO,{}),{}),('owner.plan',owner.plan,({},),{}),('owner.native_argv',owner.native_argv,({},OUT/'plan.json','0'*64),{}),('owner.validate_context',owner.validate_context,({},OUT/'plan.json','0'*64,{}, {},{},[],{}),{})]:
 inspect.signature(fn).bind(*args,**kwargs);signatures[name]=str(inspect.signature(fn))
ci=WORK/'pareto-integration-01/hosted-ci-gate-current.py';original=WORK/'scoped-successor-preparation-01/correction-launch-02/hosted-ci-gate.py'
assert sha(ci)=='9b87c05403367b834ff0d1f01dd72e6e04ae00f7c296ee2b204cef6a8775b620'
a=ast.parse(original.read_text());b=ast.parse(ci.read_text())
values={}
for tree,label in [(a,'old'),(b,'current')]:
 for node in tree.body:
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='WORKFLOW_SHA256':values[label]=node.value.value;node.value=ast.Constant(value='PIN')
assert ast.dump(a,include_attributes=False)==ast.dump(b,include_attributes=False)
assert ci.read_text()==original.read_text().replace(values['old'],values['current'])
assert values['current']==sha(REPO/'.github/workflows/ci.yml')=='bbb60fe364c3eb4f53efe36038c15e56accb1837f37578df2eb54ce604c3bd60'
cm=runpy.run_path(str(ci),run_name='read_only_ci_contract');inspect.signature(cm['validate_ci']).bind(REPO,'a'*40,{'path':'/not-used','sha256':'b'*64})
assert set(cm['REQUIRED'])=={'Python quality','portable regression','live regression','Python quality and scientific tests'}
assert not any(k.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'} for k in sys.modules)
result={'schema':'ariadna-science-owner-independent-authoritative-api-check-v1','passed':True,'candidate_source':pin(source),'real_historical_Q':pin(qpath),'real_Q_proposal_relative':q['proposal'],'absolute_inputs_proposal_descriptor':absolute,'relative_descriptor_resolves_through_owner_pin':True,'science_inputs_require_absolute_external_descriptors':True,'historical_Q_app_mismatch_correctly_refused':True,'fresh_science_Q_positive_admission':'PENDING actual retained0465 Q/CI/publication; no substitution','bound_signatures':signatures,'current_CI_validator':pin(ci),'original_CI_validator':pin(original),'only_workflow_constant_changed':True,'current_workflow_sha256':values['current'],'all_four_mandatory_CI_jobs_preserved':True,'actual_CI_verdict_executed':False,'OS_commands':0,'signals':0,'launches':0,'physical_integrations':0,'claims_consumed':0,'scientific_imports':[]}
with (OUT/'authoritative-api-check.json').open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps({'passed':True,'current_CI_validator_sha256':sha(ci),'real_Q_sha256':sha(qpath),'real_proposal_path':str(proposal),'positive_science_admission_pending':True,'OS_commands':0,'signals':0,'launches':0},sort_keys=True))

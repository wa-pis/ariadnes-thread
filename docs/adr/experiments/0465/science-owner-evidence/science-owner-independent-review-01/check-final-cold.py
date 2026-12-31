"""Independent injected cold branch/API checks; OS control and science forbidden."""
from pathlib import Path
from importlib.abc import MetaPathFinder
import ast,hashlib,importlib.util,json,sys
OUT=Path(__file__).resolve().parent;REPO=Path('/Users/agrudin/dev/my/ariadna');FINAL=OUT/'final-candidate'
blocked={'numpy','scipy','tudatpy','spiceypy'}
class Guard(MetaPathFinder):
 def find_spec(self,name,path=None,target=None):
  if name.split('.')[0] in blocked:raise AssertionError('no-science review forbids '+name)
sys.meta_path.insert(0,Guard());sys.path[:0]=[str(REPO/'src'),str(REPO/'tests')]
import pytest
def load(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
science=load(FINAL/'e47_science_owner.py','review_science_a19');science.REPO=REPO;science.HELPER=REPO/'src/space_nav/research_e47/one_shot.py'
tests=load(FINAL/'test_e47_science_owner.py','review_tests_a19');tests.REPO=REPO
checks=[]
for kind,values in [('positive-startup',['before-power','before-bootstrap','before-kick']),('negative-startup',['cancel-pin','phase','worker','kick','cleanup-raw','native-exit','assertion','registration','idle','known']),('initial-action',['frozen-proposal','model-validation','coverage-expansion','terminal-confirmation']),('plan-admit',['shared-authoritative-plan']),('positive-progress',['raw-observations']),('negative-progress',['birth','power','count','pid','index','authority','prefix','flag','clock'])]:
 for value in values:
  mp=pytest.MonkeyPatch()
  def forbidden(*args,**kwargs):raise AssertionError('independent review attempted OS control')
  mp.setattr(science.os,'kill',forbidden)
  for name in ('Popen','run','call'):mp.setattr(science.helpers().subprocess,name,forbidden)
  root=OUT/'manufactured-final'/kind/value;root.mkdir(parents=True)
  artificial=tests.artificial.__wrapped__(science,root,mp)
  if kind=='positive-startup':tests.test_cold_audit_replays_unstarted_cancel_without_fabricated_worker_exit(science,artificial,value)
  elif kind=='negative-startup':tests.test_cold_unstarted_cancel_refuses_changed_saved_operands(science,artificial,value)
  elif kind=='initial-action':tests.test_all_maintained_initial_actions_use_their_own_preflight_contract(science,root,mp,value)
  elif kind=='plan-admit':tests.test_scientific_plan_uses_shared_confirmation_and_owner_admission(science,artificial,root)
  elif kind=='positive-progress':tests.test_progress_cold_replays_exact_process_observations_and_heartbeat_bytes(science,artificial)
  else:tests.test_progress_refuses_flags_that_contradict_raw_saved_observations(science,artificial,value)
  mp.undo();checks.append(kind+':'+value)
def functions(path):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(path.read_text()).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
old=functions(OUT/'e47_science_owner.py');new=functions(FINAL/'e47_science_owner.py')
changed=[n for n in old if old[n]!=new[n]];assert set(changed)=={'supervise','sample','audit','diagnostics'}
assert set(new)-set(old)=={'progress'}
assert not any(k.split('.')[0] in blocked for k in sys.modules)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
result={'schema':'ariadna-science-owner-independent-final-cold-checks-v1','passed':True,'candidate_source_sha256':sha(FINAL/'e47_science_owner.py'),'candidate_tests_sha256':sha(FINAL/'test_e47_science_owner.py'),'checks':checks,'positive_startup_phases':3,'negative_changed_startup_operand_controls':10,'maintained_initial_actions':4,'shared_plan_confirmation_native_argv_owner_admit_audit':True,'positive_raw_progress':1,'negative_changed_progress_operand_controls':9,'changed_source_functions_since_reviewed409cb':changed,'added_source_functions':['progress'],'other_reviewed_function_AST_unchanged':True,'first_finding_resolved':True,'scope':'explicitly manufactured unit records; no genuine scientific authority','OS_commands':0,'signals':0,'launches':0,'physical_integrations':0,'claims_consumed':0,'scientific_imports':[],'actual_final_artificial_diagnostics':'PENDING author native run','actual_new_Q_science_admission':'PENDING Q/CI/publication/preflight'}
with (OUT/'final-cold-checks.json').open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps({'passed':True,'checks':len(checks),'source_sha256':result['candidate_source_sha256'],'finding_resolved':True,'OS_commands':0,'signals':0,'launches':0},sort_keys=True))

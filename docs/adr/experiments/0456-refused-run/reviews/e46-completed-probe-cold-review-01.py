"""One read-only component audit; the original process stays refused."""
from __future__ import annotations
import ast,hashlib,json,os,pathlib,resource,subprocess,sys,time
from importlib.abc import MetaPathFinder
forbidden=frozenset(('tudatpy','spiceypy','numpy','scipy'));attempts=[]
class Guard(MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in forbidden:
   attempts.append(fullname);raise AssertionError('component review imported science: '+fullname)
sys.meta_path.insert(0,Guard());assert sys.flags.isolated and sys.flags.dont_write_bytecode
from space_nav.research_e41 import continuation_entry as entry
from space_nav.research_e31.tnw_refusal_contract import encode,file_sha256
from space_nav.research_e37.inputs import read
from space_nav.research_native_epoch.ladder_entry import bridge
repo=pathlib.Path('/Users/agrudin/dev/my/ariadna');root=pathlib.Path('/private/tmp/ariadna-e46-retained-20261226/run');out=pathlib.Path('/private/tmp/e46-completed-probe-cold-review-01.json')
start=time.monotonic();cpu=time.process_time();returned=False;error=None;row=None
try:
 original=read(root/'process.json');assert original['status']=='process-error'
 before={name:file_sha256(root/name) for name in ('process.json','first-error.json','request.json','base.json')}
 pin='33ad44afcfd8c377d725c9dcc8a4fb8aaef71221'
 base=read(root/'base.json')
 helpers={n:h for n,h in base['manifest']['sources'].items() if n!='src/space_nav/research_e41/continuation_store.py'}
 assert len(helpers)==169
 for n,h in helpers.items():assert file_sha256(repo/n)==h,n
 old=subprocess.check_output(['git','show',pin+':src/space_nav/research_e41/continuation_store.py'],cwd=repo,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0')).decode()
 def body(source,name):
  return ast.dump(next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
 assert body(old,'endpoint_decision')==body((repo/'src/space_nav/research_e41/continuation_store.py').read_text(),'endpoint_decision')
 boundary=entry.NativeBoundary();bundle=boundary.saved(repo);q=read(root/'qualification.json');authority=bridge(q['terminal_bridge'],bundle);request=read(root/'request.json')
 store=entry.observation_store(root,repo,boundary,bundle,base,boundary.archive(repo),None,request,authority)
 row=store._audit_fresh('case-00000000')
 assert row['status']=='complete' and row['native_audit']['artifact_valid'] and row['native_audit']['capture_complete']
 assert row['attempted_arcs']==4399 and row['native_audit']['attempted_arcs']==4398
 assert before=={name:file_sha256(root/name) for name in before}
 assert not (root/'observations/case-00000000/observation.json').exists() and not (root/'result.json').exists()
 returned=True
except BaseException as fault:
 error={'type':type(fault).__name__,'message':str(fault)};raise
finally:
 loaded=sorted(n for n in sys.modules if n.split('.')[0] in forbidden)
 record={'schema':'ariadna-e46-completed-component-review-v1','scope':'Independent component replay of saved complete first probe only; not global process admission, accepted correction or mission closure.','original_process_status':'process-error','original_cold_audit_refused':True,'returned':returned,'first_error':error,'components_verified':returned,'observation':row,'qualified_original_head':'33ad44afcfd8c377d725c9dcc8a4fb8aaef71221','current_review_base_head':'231fece9847cc5542bdf307f26fc38a0013d5e6b','current_store_sha256':file_sha256(repo/'src/space_nav/research_e41/continuation_store.py'),'unchanged_other_production_count':169,'script_sha256':file_sha256(pathlib.Path(__file__)),'elapsed_s':time.monotonic()-start,'cpu_s':time.process_time()-cpu,'maximum_resident_set_size_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'blocked_scientific_import_attempts':attempts,'loaded_scientific_modules':loaded,'new_native_or_SPICE_calls':0,'original_run_modified':False,'original_claims_reused':False,'physical_validation':False,'target_closure':False}
 with out.open('x') as stream:stream.write(json.dumps(record,sort_keys=True,indent=2,allow_nan=False)+'\n')
assert not attempts and not loaded
print(json.dumps({'components_verified':returned,'attempted_arcs_original':row['attempted_arcs'],'residual':row['residual'],'cutoff_reserve_kg':row['cutoff_reserve_kg'],'science_imports':0}))

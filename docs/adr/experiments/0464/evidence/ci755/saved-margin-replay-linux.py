from importlib.abc import MetaPathFinder
from pathlib import Path
from fractions import Fraction
import hashlib,json,os,resource,sys,time
class Guard(MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in {'tudatpy','spiceypy'}: raise ImportError(fullname)
sys.meta_path.insert(0,Guard());sys.dont_write_bytecode=True
work=Path('/input');sys.path.insert(0,'/source/src')
from space_nav.research_e47 import __main__ as saved, optimization as o
from space_nav.research_e41 import numerics as n
from space_nav.research_e31.tnw_refusal_contract import encode
start=time.monotonic();cpu=time.process_time();out=Path('/out/saved-margin-replay');out.mkdir()
v=json.loads((work/'saved-input.json').read_bytes());model,baseline,dom=saved.inputs(v)
original=json.loads((work/'saved/attempt.json').read_bytes())['proposal'];assert o.audit_prediction(model,baseline,original,dom)==original
ledger=[]
def returned(raw):
 p=out/f'return-{len(ledger):08d}.json';p.write_bytes(encode(raw));ledger.append(raw)
p=o.solve(model,baseline,dom,1.5,record_return=returned);assert p['solver_returns']==ledger
(out/'proposal.json').write_bytes(encode(p));problem=o._problem(model,baseline,dom,1.5);z=n.decode(p['offset_hex'],7);dual=n.decode(p['dual_multipliers_hex'],len(problem['rows'])+4)
f,gradient,values,derivs=o._values(problem,z);labels=[f'linear-{i}' for i in range(len(problem['rows']))]+[c['label'] for c in problem['constraints']]
diag={'constraints':[{'index':i,'label':label,'value_float':g,'lambda':lam,'float_complementarity':-g*lam,'gradient':list(a)} for i,(label,g,lam,a) in enumerate(zip(labels,values,dual,derivs,strict=True)) if lam or g>=-1e-6],'objective_gradient':list(gradient),'original_equal':p==original,'offset_equal':p['offset_hex']==original['offset_hex'],'certificate':p['certificate'],'elapsed_s':time.monotonic()-start,'cpu_s':time.process_time()-cpu,'maximum_resident_set_size_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'source_path':o.__file__,'native_imports':sorted(k for k in sys.modules if k.split('.')[0] in {'tudatpy','spiceypy'}),'authored_as_native':False,'margin':o.SOLVER_INTERIOR,'fine_reductions':p['fine_reductions'],'fine_norms':p['fine_norms'],'admitted':p['admitted'],'block_predictions_pass':p['block_predictions_pass'],'domain_margins':p['domain_margins'],'module_sha256':hashlib.sha256(Path(o.__file__).read_bytes()).hexdigest(),'solver_calls':p['solver_calls'],'solver_iterations':p['solver_iterations']}
(out/'diagnostic.json').write_bytes(encode(diag));print(json.dumps(diag,indent=2))

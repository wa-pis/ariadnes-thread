from importlib.abc import MetaPathFinder
from pathlib import Path
import hashlib,json,sys,time
class Guard(MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'}:raise ImportError(fullname)
sys.meta_path.insert(0,Guard());sys.dont_write_bytecode=True
w=Path(__file__).resolve().parent;generation=sys.argv[1];sys.path.insert(0,str(w/generation/'src'))
from space_nav.research_e47 import __main__ as saved,optimization as o
from space_nav.research_e31.tnw_refusal_contract import encode
v=json.loads((w/'saved-input.json').read_bytes());m,b,d=saved.inputs(v)
p=json.loads((w/'candidate-fixed-interior-replay-01/proposal.json').read_bytes())
assert o.audit_prediction(m,b,p,d)==p
for i,raw in enumerate(p['solver_returns']):assert (w/'candidate-fixed-interior-replay-01'/f'return-{i:08d}.json').read_bytes()==encode(raw)
blocked=sorted(k for k in sys.modules if k.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'});assert not blocked
print(json.dumps({'artifact_valid':True,'admitted':p['admitted'],'classification':p['classification'],'exact_certificate':p['certificate'],'scientific_imports':blocked,'physics_executed':False,'authored_as_native':False,'auditor_source':str(Path(o.__file__).resolve()),'auditor_source_sha256':hashlib.sha256(Path(o.__file__).read_bytes()).hexdigest()},sort_keys=True,indent=2))

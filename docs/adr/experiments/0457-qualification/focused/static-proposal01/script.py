"""Check the saved prototype command's exact plan domain, without science."""
from pathlib import Path
import hashlib,json,sys
from importlib.abc import MetaPathFinder
class Guard(MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in ('numpy','scipy','tudatpy','spiceypy'):
   raise AssertionError('static plan imported science: '+fullname)
sys.meta_path.insert(0,Guard())
from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e41 import numerics as n
from space_nav.research_e41.storage import trial_at
from space_nav.research_native_epoch.ignition_contract import trial_plan
repo=Path('/Users/agrudin/dev/my/ariadna')
paths={'prototype':repo/'docs/adr/experiments/0457-proposal-design/B-relative-block-objective-alone/result.json',
       'saved':Path('/private/tmp/e46-balanced-static-saved-01.json'),
       'base':repo/'docs/adr/experiments/0456-cancelled-run/run/base.json'}
values={k:json.loads(p.read_bytes()) for k,p in paths.items()}
proto,saved,base=(values[k] for k in ('prototype','saved','base'))
assert proto['solver_success'] and proto['physical_ray_factor_hex']==1.0.hex()
z=n.decode(proto['solver_returns'][-1]['x_hex'],7)
raw=n.words(n.Probe('saved-prototype-static-preview',z).controls(saved['center_hex']))
trial=trial_at(raw,{'epochs_tdb_s_hex':saved['trial']['epochs'],'controls_and_phase_hex':saved['center_hex']},base)
assert trial is not None
plan=trial_plan(trial.record())
assert len(plan['segments'])==4398
report={'schema':'ariadna-e46-balanced-static-proposal-v1','source_inputs_sha256':{k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in paths.items()},'raw_hex':raw,'trial':trial.record(),'plan_sha256':hashlib.sha256(encode(plan)).hexdigest(),'segments':len(plan['segments']),'native_imports':0,'optimizer_calls':0,'new_trajectory_arcs':0,'scope':'static preview of saved prototype commands only; not a new qualified proposal or physical result','static_domain_passed':True}
output=Path('/private/tmp/e46-balanced-static-proposal-01.json')
with output.open('x') as stream:stream.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n')
print(json.dumps({'static_domain_passed':True,'segments':len(plan['segments']),'new_trajectory_arcs':0}))

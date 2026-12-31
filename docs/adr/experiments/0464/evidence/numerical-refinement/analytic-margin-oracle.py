from pathlib import Path
import json,math,sys,time
sys.dont_write_bytecode=True
w=Path(__file__).resolve().parent;sys.path.insert(0,str(w/'candidate-fixed-interior-01/src'))
from space_nav.research_e47 import optimization as o
from space_nav.research_e41 import numerics as n
from space_nav.research_e31.tnw_refusal_contract import encode
out=w/'analytic-margin-oracle-01';out.mkdir();results=[]
for eps,beta in ((1e-3,math.sqrt(.1)),(1e-4,.1),(1e-5,math.sqrt(.001))):
 signed=(200.,0.,0.,.002,0.,0.,0.);base={'status':'complete','eligible':True,'cutoff_reserve_kg':100.,'residual':{'signed_rL_minus_rR_vL_minus_vR_mass_kg_hex':n.words(signed),'position_m':200.,'speed_m_s':.002,'mass_kg':0.}}
 a=[[0.]*7 for _ in range(6)];a[0][3]=-20*eps;a[1][3]=20*beta;a[3][3]=-100.
 model={'fine':a,'coarse':a,'noise':[0.,0.],'admitted':True};dom=n.Domain((0.,0.,20.,0.,0.,20.,0.),(0.,20.,100.,980.,1000.),2000.,500.,1.)
 problem=o._problem(model,base,dom,1.);cap=problem['caps'][0]/20.;c=1-cap**2;disc=eps**2-(eps**2+beta**2)*c
 upper=(eps+math.sqrt(disc))/(eps**2+beta**2)
 for margin in (1e-10,1e-12):
  o.SOLVER_INTERIOR=margin;calls=[];p=o.solve(model,base,dom,1.,record_return=calls.append)
  record={'eps':eps,'beta':beta,'margin':margin,'analytic_upper':upper,'point':float.fromhex(p['offset_hex'][3]),'admitted':p['admitted'],'reason':p['reason'],'certificate':p['certificate'],'nfev':p['solver_calls'],'nit':p['solver_iterations']};results.append(record);(out/f'result-{len(results):02d}.json').write_bytes(encode({'result':record,'proposal':p}))
(out/'summary.json').write_bytes(encode(results));print(json.dumps([dict(r,certificate={k:r['certificate'][k] for k in ('feasible','gap','passed')}) for r in results],indent=2))

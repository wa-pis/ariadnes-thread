"""Recompute the already declared first-study radii on final saved real inputs."""
import hashlib
import importlib.abc
import json
import math
from pathlib import Path
import sys
import time

class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'tudatpy','spiceypy'}:raise AssertionError('forbidden native import '+fullname)
sys.meta_path.insert(0,Guard())
from space_nav.research_e41 import numerics as n
from space_nav.research_e47 import optimization as e47,model as structured
from space_nav.research_e31.tnw_refusal_contract import encode
root=Path(__file__).parent; repo=Path('/Users/agrudin/dev/my/ariadna')
source=repo/'docs/adr/experiments/0460/observed-e46.json'
inputs=json.loads(source.read_bytes()); baseline=inputs['baseline']; model=structured.from_legacy(inputs['model'])
dom=n.domain(inputs['center_hex'],inputs['base'],baseline['trial']['epochs'])
oldpath=root.parent/'first-study.json';screenpath=root.parent/'first-proposal-screening.json'
old=json.loads(oldpath.read_bytes()); screening=json.loads(screenpath.read_bytes()); oldcases={r['radius']:r for r in old['cases']}
def inventory():return {str(p.relative_to(repo)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((repo/'src/space_nav').rglob('*.py'))}
before=inventory();records=[]
for radius in (2.,1.5,1.25,1.,.75,.5,.03125):
    start=time.perf_counter();cpu=time.process_time();proposal=e47.solve(model,baseline,dom,radius)
    assert proposal==e47.audit_prediction(model,baseline,proposal,dom)
    previous=oldcases[radius]['proposal']
    try:e47.audit_prediction(model,baseline,previous,dom); archived_audit={'passed':True}
    except (ValueError,KeyError,TypeError) as exc:archived_audit={'passed':False,'exception_type':type(exc).__name__,'reason':str(exc)}
    records.append({'radius':radius,'proposal':proposal,'wall_s':time.perf_counter()-start,'cpu_s':time.process_time()-cpu,'previous_admitted':previous['admitted'],'admission_equal':proposal['admitted']==previous['admitted'],'offset_words_equal':proposal['offset_hex']==previous['offset_hex'],'certificate_equal':proposal['certificate']==previous['certificate'],'archived_proposal_cold_audit_current_schema':archived_audit,'forecast_position_gain_m':proposal['fine_reductions'][0]*10.,'forecast_speed_gain_m_s':proposal['fine_reductions'][1]*1e-4})
rows=inputs['model']['inputs']['rows'];center=[float.fromhex(v) for v in rows[0]['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][:6]]
basevec=[float.fromhex(v) for v in baseline['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][:6]]
for record in records:
    z=[float.fromhex(v) for v in record['proposal']['offset_hex']]
    affine=[basevec[i]+(10. if i<3 else 1e-4)*sum(model['fine'][i][j]*z[j] for j in range(7)) for i in range(6)]
    levels=[]
    for level,width in enumerate(inputs['model']['widths']):
        terms=[]
        for axis in range(7):
            plus,minus=rows[1+4*axis+2*level:3+4*axis+2*level]
            pv=[float.fromhex(v) for v in plus['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][:6]]
            mv=[float.fromhex(v) for v in minus['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][:6]]
            terms.append([.5*(pv[i]+mv[i]-2*center[i])*(z[axis]/width)**2 for i in range(6)])
        signed=[affine[i]+sum(term[i] for term in terms) for i in range(6)]
        levels.append({'width':width,'abs_diagonal_sum_position_m_speed_m_s':[sum(math.hypot(*t[:3]) for t in terms),sum(math.hypot(*t[3:]) for t in terms)],'signed_diagonal_position_gain_m':math.hypot(*basevec[:3])-math.hypot(*signed[:3]),'signed_diagonal_speed_m_s':math.hypot(*signed[3:])})
    record['fresh_saved_diagonal_screen']=levels
    record['old_diagonal_screen_candidate_words_identical']=record['offset_words_equal']
after=inventory()
result={'schema':'ariadna-e47-final-first-study-verification-v1','input_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'prior_study_sha256':hashlib.sha256(oldpath.read_bytes()).hexdigest(),'prior_screening_sha256':hashlib.sha256(screenpath.read_bytes()).hexdigest(),'current_model_sha256':hashlib.sha256(encode(model)).hexdigest(),'prior_model_sha256':old['model_sha256'],'source_inventory_before':before,'source_inventory_after':after,'sources_unchanged':before==after,'records':records,'screen_recipe':'saved signed endpoint central second differences about raw stencil row0; one-half diagonal Taylor terms at exact final z; final fine affine residual plus signed terms; SI block norms; no mixed terms','forecast_only':True,'empirical_screen_not_error_bound':True,'mixed_curvature_unmeasured':True,'extrapolates_beyond_measured_stencil':True,'physical_integrations':0,'claims_consumed':0,'passed':before==after}
(root/'first-study-verification.json').write_bytes(encode(result));assert result['passed'];print(json.dumps({'passed':True,'records':[{'radius':r['radius'],'admitted':r['proposal']['admitted'],'offset_words_equal':r['offset_words_equal'],'certificate_equal':r['certificate_equal']} for r in records]},indent=2))

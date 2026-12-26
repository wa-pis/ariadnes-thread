"""Temporary saved-model SLSQP comparison; never dispatches trajectory work."""
from __future__ import annotations
import hashlib
import importlib.abc
import importlib.util
import json
import math
from pathlib import Path
import platform
import resource
import sys
import time

OUT = Path('/private/tmp/e46-two-block-math-prototype-01')
OUT.mkdir(exist_ok=False)
FORBIDDEN = ('tudatpy', 'spiceypy', 'pykep', 'space_nav')
blocked = []
class NoFlightImports(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in FORBIDDEN:
            blocked.append(fullname)
            raise ImportError('prototype forbids flight/project package import: '+fullname)
        return None
sys.meta_path.insert(0, NoFlightImports())
SOURCE = Path('/Users/agrudin/dev/my/ariadna/src/space_nav/research_e41/numerics.py')
spec = importlib.util.spec_from_file_location('saved_e46_numerics', SOURCE)
n = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = n
spec.loader.exec_module(n)
INITIAL = Path('/private/tmp/ariadna-e46-recovery-retained-20261226/run/initial.json')
CASE = Path('/private/tmp/ariadna-e46-recovery-retained-20261226/run/observations/case-00000000/case.json')
BASE = CASE.parent/'left/base.json'
initial = json.loads(INITIAL.read_bytes())
model = initial['model']
baseline = model['inputs']['baseline']
base_record = json.loads(BASE.read_bytes())
case = json.loads(CASE.read_bytes())
physical = n.domain(initial['center_hex'], base_record, case['trial']['epochs'])
fine, coarse, noise = n._model(model)
anchor = n.scaled(baseline)
initial_norms = n.norms(anchor)
radius = float.fromhex(initial['radius_hex'])
matrices = (fine, coarse)

def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')

def predicted(matrix, z):
    return tuple(a+n._dot(row, tuple(z)) for a,row in zip(anchor,matrix,strict=True))

class BlockDomain(n.Domain):
    __slots__ = ()
    def linear(self):
        rows, limits, labels = n.Domain.linear(self)
        extra=[]
        for matrix in matrices:
            for start in (0,3):
                row=tuple(math.fsum(anchor[i]*matrix[i][j] for i in range(start,start+3)) for j in range(7))
                common=max(1., *(abs(v) for v in row))
                extra.append(tuple(v/common for v in row))
        return rows+tuple(extra), limits+(0.,)*4, labels+('fine-position-descent','fine-speed-descent','coarse-position-descent','coarse-speed-descent')
    def margins(self,z):
        physical_margins=n.Domain.margins(self,z)
        values=[n.norms(predicted(matrix,z)) for matrix in matrices]
        passes=[all(a<=b for a,b in zip(value,initial_norms,strict=True)) for value in values]
        return physical_margins|{'proposal_norms':[list(v) for v in values], 'proposal_norm_limits':list(initial_norms), 'proposal_norms_nonworsening':passes, 'feasible':physical_margins['feasible'] and all(passes)}

restricted=BlockDomain(physical.center,physical.epochs_tdb_s,physical.initial_mass_kg,physical.dry_mass_kg,physical.mass_rate_kg_s)


def predicates(z, dom):
    values=[n.norms(predicted(matrix,z)) for matrix in matrices]
    reductions=[n.delta(initial_norms,value) for value in values]
    fine_pass=[values[0][i]<=1. or reductions[0][i]>5.*noise[i] for i in range(2)]
    coarse_pass=[values[1][i]<=1. or reductions[1][i]>0. for i in range(2)]
    return {'offset_hex':n.words(tuple(z)), 'offset_D':list(z), 'physical_domain':physical.margins(tuple(z)), 'selected_domain_feasible':dom.feasible(tuple(z)), 'initial_norms':list(initial_norms), 'fine_norms':list(values[0]), 'coarse_norms':list(values[1]), 'fine_reductions':list(reductions[0]), 'coarse_reductions':list(reductions[1]), 'fine_reductions_physical':[reductions[0][0]*10.,reductions[0][1]*.0001], 'coarse_reductions_physical':[reductions[1][0]*10.,reductions[1][1]*.0001], 'fine_pass':fine_pass,'coarse_pass':coarse_pass,'strict_original_prediction_predicates_pass':dom.feasible(tuple(z)) and all(abs(v)<=radius for v in z) and all(fine_pass) and all(coarse_pass) and dom.controls(tuple(z))!=dom.center}

results=[]
directory=OUT/'A-unchanged-solve-four-directional-halfspaces'
directory.mkdir()
ledger=[]
def returned(value):
    dump(directory/f'return-{len(ledger):08d}.json',value)
    ledger.append(value)
start,cpu=time.monotonic(),time.process_time()
a=n.solve(model,baseline,restricted,radius,record_return=returned)
a_result={'variant':'A-unchanged-solve-four-directional-halfspaces','elapsed_s':time.monotonic()-start,'cpu_s':time.process_time()-cpu,'maintained_solve_return':a,'prediction':None if 'offset_hex' not in a else predicates(n.decode(a['offset_hex'],7),restricted),'qualification_or_physical_admission':False}
dump(directory/'result.json',a_result)
results.append(a_result)
print(json.dumps({'variant':a_result['variant'],'elapsed_s':a_result['elapsed_s'],'action':a.get('action'),'reason':a.get('reason'),'admitted':a.get('admitted'),'ray_factor_hex':a.get('ray_factor_hex'),'prediction':a_result['prediction']},allow_nan=False),flush=True)

if a.get('admitted') is not True:
    import numpy as np
    from scipy.optimize import minimize
    import scipy
    rows,limits=n._constraints(physical,radius)
    block_scales=tuple(max(1.,v) for v in initial_norms)
    def block_values(z):
        values=[]
        for matrix in matrices:
            p=predicted(matrix,z)
            for start,scale in zip((0,3),block_scales,strict=True):
                values.append(1.-math.fsum((p[i]/scale)**2 for i in range(start,start+3)))
        return tuple(values)
    def block_jac(z):
        values=[]
        for matrix in matrices:
            p=predicted(matrix,z)
            for start,scale in zip((0,3),block_scales,strict=True):
                values.append(tuple(-2.*math.fsum((p[i]/scale)*(matrix[i][j]/scale) for i in range(start,start+3)) for j in range(7)))
        return tuple(values)
    for tag,balanced,exact_blocks in (
        ('B-relative-block-objective-alone',True,False),
        ('C-original-objective-four-exact-blocknorm-constraints',False,True),
        ('D-relative-block-objective-four-exact-blocknorm-constraints',True,True),
    ):
        directory=OUT/tag
        directory.mkdir()
        if balanced:
            work_matrix=tuple(tuple(v/block_scales[i//3] for v in row) for i,row in enumerate(fine))
            work_base=tuple(v/block_scales[i//3] for i,v in enumerate(anchor))
        else:
            work_matrix,work_base=fine,anchor
        common=n._common(work_matrix,work_base,radius)
        objective,gradient=n._objective(work_matrix,work_base,common)
        constraints=[{'type':'ineq','fun':lambda z:np.asarray(n._margins(rows,limits,tuple(z))),'jac':lambda z:-np.asarray(rows)}]
        if exact_blocks:
            constraints.append({'type':'ineq','fun':lambda z:np.asarray(block_values(tuple(z))),'jac':lambda z:np.asarray(block_jac(tuple(z)))})
        def violation(z):
            return max(n._violation(rows,limits,z),max(0.,*(-v for v in block_values(z))) if exact_blocks else 0.)
        z=(0.,)*7
        before_v,before_f=violation(z),objective(z)
        batch=64
        actual_returns=[]
        start,cpu=time.monotonic(),time.process_time()
        while True:
            result=minimize(objective,np.asarray(z),method='SLSQP',jac=gradient,bounds=[(-radius,radius)]*7,constraints=constraints,options={'maxiter':batch,'ftol':1e-14,'disp':False})
            raw=n._capture(result,batch,rows,limits,objective,gradient,physical)
            if not raw['finite']:
                raw['continue']=False
                dump(directory/f'return-{len(actual_returns):08d}.json',raw)
                actual_returns.append(raw)
                break
            current=n.decode(raw['x_hex'],7)
            after_v,after_f=violation(current),objective(current)
            continued=raw['status']==9 and n._progress(z,current,before_v,after_v,before_f,after_f)
            raw|={'continue':continued,'combined_violation_hex':after_v.hex(),'exact_block_constraint_values':list(block_values(current)) if exact_blocks else None,'exact_block_constraint_jacobian':[list(v) for v in block_jac(current)] if exact_blocks else None}
            dump(directory/f'return-{len(actual_returns):08d}.json',raw)
            actual_returns.append(raw)
            if not continued:
                break
            z,before_v,before_f=current,after_v,after_f
            batch*=2
        current=tuple(float(v) for v in result.x)
        factor=1.
        while physical.feasible(tuple(factor*v for v in current)) is not True:
            selected=tuple(factor*v for v in current)
            next_factor=factor/2.
            if not 0.<next_factor<factor or physical.controls(selected)==physical.center:
                break
            factor=next_factor
        selected=tuple(factor*v for v in current)
        measured={'variant':tag,'balanced_objective_only':balanced,'exact_blocknorm_optimizer_constraints':exact_blocks,'block_scales_gate_units':list(block_scales),'objective_common_hex':common.hex(),'elapsed_s':time.monotonic()-start,'cpu_s':time.process_time()-cpu,'solver_status':int(result.status),'solver_success':bool(result.success),'solver_message':str(result.message),'solver_returns':actual_returns,'solver_nfev':sum(v['nfev'] for v in actual_returns),'solver_nit':sum(v['nit'] for v in actual_returns),'physical_ray_factor_hex':factor.hex(),'prediction':predicates(selected,physical),'finite_step_block_constraints':list(block_values(selected)),'qualification_or_formal_prediction_or_physical_admission':False}
        dump(directory/'result.json',measured)
        results.append(measured)
        print(json.dumps({key:measured[key] for key in ('variant','elapsed_s','cpu_s','solver_status','solver_success','solver_nfev','solver_nit','prediction','finite_step_block_constraints')},allow_nan=False),flush=True)
else:
    import numpy as np
    import scipy

files=(SOURCE,INITIAL,CASE,BASE,Path(__file__))
report={'scope':'Temporary saved-data mathematical SLSQP prototype only; no trajectory/physical or qualification audit, native/SPICE call, tests, repo edits or claims. Variant A invokes unchanged n.solve including its intrinsic pure prediction-ledger path; B/C/D are explicitly labeled genuine optimizer returns with original physical prediction predicates calculated separately, not fabricated formal proposal receipts.','source_and_input_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'scipy':scipy.__version__,'options':{'method':'SLSQP','analytic_gradient':True,'bounds_radius_D':radius,'ftol':1e-14,'initial_maxiter':64,'continuation':'same existing status9 plus32ULPprogress, doubling batch; no global iteration/time quota','block_scales_gate_units':list(max(1.,v) for v in initial_norms),'threads':1},'forbidden_import_attempts':blocked,'loaded_forbidden_modules':[v for v in sys.modules if v.split('.')[0] in FORBIDDEN],'results':results,'maximum_resident_set_size_process_highwater_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'new_trajectory_arcs':0,'physical_validation':False,'target_closure':False,'observed_current_physical_rank':None}
dump(OUT/'report.json',report)
print('REPORT '+str(OUT/'report.json'),flush=True)

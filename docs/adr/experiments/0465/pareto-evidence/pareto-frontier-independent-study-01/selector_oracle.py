"""Independent convex minmax-regret oracle on the actual scoped operands.

Nominal/empirical-envelope scenarios are mathematical comparisons, not a
physical uncertainty claim. Exact support bounds independently verify each
discovered selection; no production implementation is imported.
"""
from __future__ import annotations

from fractions import Fraction as F
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import resource
import time

import numpy as np
from scipy.optimize import linprog,minimize

OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('independent_frontier_study',OUT/'study.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
h=s.h


def run(problem,scales,nadirs,kappa):
    columns=[[F(problem.model['reference']['column_uncertainty']['right'][axis][block])*F(h.GATES[block])
              for axis in h.AXES] for block in range(2)]
    def value_and_gradient(z,level,block):
        gain,grad=problem.gain(level,block,z)
        penalty=sum(float(c)*abs(x) for c,x in zip(columns[block],z))*kappa
        derivative=np.array([float(c)*(1 if x>0 else -1 if x<0 else 0)*kappa for c,x in zip(columns[block],z)])
        return (gain-penalty-nadirs[block])/scales[block],(grad-derivative)/scales[block]
    def constraints(x):
        return np.array([value_and_gradient(x[:3],level,block)[0]-x[3]
                         for level in ('fine','coarse') for block in range(2)])
    def jac(x):
        return np.array([np.r_[value_and_gradient(x[:3],level,block)[1],-1.]
                         for level in ('fine','coarse') for block in range(2)])
    attempts=[]
    starts=[[.125,-.0223,-.083],[.0472,-.0321,-.0348],[.02337,-.03224,-.02114],[.125,-.0269,-.0812]]
    for z in starts:
        x0=np.r_[z,min(value_and_gradient(z,level,block)[0] for level in ('fine','coarse') for block in range(2))]
        wall,cpu=time.monotonic(),time.process_time()
        a=minimize(lambda x:-x[3],x0,jac=lambda x:np.array([0.,0.,0.,-1.]),method='SLSQP',
            bounds=[(-problem.R,problem.R)]*3+[(None,None)],constraints={'type':'ineq','fun':constraints,'jac':jac},
            options={'ftol':1e-14,'maxiter':1000})
        attempts.append({'z':a.x[:3].tolist(),'theta':float(a.x[3]),'success':bool(a.success),'status':int(a.status),
            'message':a.message,'nit':int(a.nit),'nfev':int(a.nfev),'minimum_constraint':float(min(constraints(a.x))),
            'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu})
    best=max((a for a in attempts if a['minimum_constraint']>=-1e-9),key=lambda a:a['theta'])
    z=np.array(best['z']);q=list(map(F,map(float,z)));exact=problem.exact(z)
    primal=[];support_constants=[];support_gradients=[];support_vectors=[]
    for level in ('fine','coarse'):
        for block in range(2):
            penalty=F(kappa)*sum((c*abs(x) for c,x in zip(columns[block],q)),F())
            primal.append((exact[level][block][0]-penalty-F(nadirs[block]))/F(scales[block]))
            A=problem.data['matrices'][level][block];base=problem.data['base'][block]
            changed=[b+h.fdot(row,q) for b,row in zip(base,A)]
            upper_norm=h.sqrt_interval(h.fdot(changed,changed))[1]
            direction=[x/upper_norm for x in changed]
            assert h.fdot(direction,direction)<=1
            support_constants.append((problem.norms[block]-F(nadirs[block])-h.fdot(direction,base))/F(scales[block]))
            gradient=[(sum((A[i][j]*direction[i] for i in range(3)),F())+
                F(kappa)*columns[block][j]*(1 if q[j]>0 else -1 if q[j]<0 else 0))/F(scales[block]) for j in range(3)]
            support_gradients.append(gradient);support_vectors.append([s.pack_fraction(x) for x in direction])
    inequalities=[]
    for j in range(3):
        for sign in (1,-1):inequalities.append([float(sign*g[j]) for g in support_gradients]+[-1. if k==j else 0. for k in range(3)])
    lp=linprog(list(map(float,support_constants))+[problem.R]*3,A_ub=np.array(inequalities),b_ub=np.zeros(6),
               A_eq=np.array([[1.]*4+[0.]*3]),b_eq=np.array([1.]),bounds=[(0,None)]*7,method='highs')
    assert lp.success
    weights=list(map(F,[max(0.,float(x)) for x in lp.x[:4]]));total=sum(weights,F());weights=[x/total for x in weights]
    gradient=[sum((w*g[j] for w,g in zip(weights,support_gradients)),F()) for j in range(3)]
    upper=sum((w*c for w,c in zip(weights,support_constants)),F())+F(problem.R)*sum(map(abs,gradient))
    lower=min(primal);gap=upper-lower
    exact_feasible,verified=problem.exact_feasible(z,problem.vfloor)
    return {'scales_SI':scales,'nadir_gains_SI':nadirs,'empirical_column_envelope_multiplier':kappa,
        'z':z.tolist(),'z_hex':[float(x).hex() for x in z],
        'nominal_fine_coarse_gains_SI':{level:[float(sum(i)/2) for i in exact[level]] for level in exact},
        'theta_lower_down':h.decimal_down(lower,15),'theta_upper_up':h.decimal_up(upper,15),
        'theta_gap_up':h.decimal_up(gap,15),'exact_theta_gap_fraction':s.pack_fraction(gap),
        'regret_upper_up':h.decimal_up(1-lower,15),'exact_original_domain_and_progress_feasible':bool(exact_feasible),
        'global_optimality_gap_passes_1e_7':0<=gap<=F(1e-7),
        'dual_weights':list(map(s.pack_fraction,weights)),'norm_support_vectors':support_vectors,
        'exact_unit_norm_and_nonnegative_weight_checks':True,'weak_dual_upper_fraction':s.pack_fraction(upper),
        'all_numerical_attempts':attempts,'dual_raw_return':{'status':int(lp.status),'message':lp.message,'nit':int(lp.nit),'x':lp.x.tolist()},
        'uncertainty':h.uncertainty(problem.model,z),'diagonal_even_proxy':h.even_proxy(problem.model,z),
        'physical_or_nonlinear_guarantee':False}


def main():
    wall,cpu=time.monotonic(),time.process_time()
    model,data,event,initial,reconstruction=s.load();problem=s.Problem(model,data)
    study=json.loads((OUT/'report.json').read_text());sc=study['selection_comparison']['attainable_scales']
    cases={}
    for name,scales,nadirs in [('ideal-gain',[sc['position_ideal_m'],sc['speed_ideal_m_s']],[0.,0.]),
          ('attainable-range',[sc['position_range_m'],sc['speed_range_m_s']],[sc['position_nadir_m'],sc['speed_nadir_m_s']])]:
        for kappa in (0.,1.,2.,4.):cases[name+f'-envelope-{kappa:g}']=run(problem,scales,nadirs,kappa)
    output={'schema':'ariadna-independent-scoped-minmax-regret-oracle-v1','cases':cases,
        'proof':'Each gain norm has an exact rational supporting direction of norm<=1. L1 column penalties use a valid signed subgradient. Any nonnegative convex combination of the four utility supports bounds their minimum; exact box support bounds its global maximum. LP returns only choose valid weights; Fraction arithmetic verifies the weak bound.',
        'limits':'Envelope scenarios are conditional mathematical penalty models, not physical error bounds; cross terms remain unknown. Both normalizations are diagnostic comparisons and are not declared production policy.',
        'physical_integrations':0,'claims_consumed':0,'production_imports':0,
        'resources':{'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu,'maximum_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
        'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inputs':h.PINS}
    (OUT/'independent-selector-oracles.json').write_text(json.dumps(output,indent=2,sort_keys=True)+'\n')
    print(json.dumps({name:{k:v for k,v in x.items() if k in ('z','theta_gap_up','global_optimality_gap_passes_1e_7','nominal_fine_coarse_gains_SI','exact_original_domain_and_progress_feasible')}
        for name,x in cases.items()},indent=2))


if __name__=='__main__':main()

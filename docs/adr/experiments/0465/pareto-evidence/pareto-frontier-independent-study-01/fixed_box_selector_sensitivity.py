"""Independent fixed-box-envelope minmax sensitivity on saved scoped operands.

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
    fixed=[sum(float(c)*problem.R for c in row) for row in columns]
    def value_and_gradient(z,level,block):
        gain,grad=problem.gain(level,block,z)
        penalty=fixed[block]*kappa
        derivative=np.zeros(3)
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
            penalty=F(kappa)*sum((c*F(problem.R) for c in columns[block]),F())
            primal.append((exact[level][block][0]-penalty-F(nadirs[block]))/F(scales[block]))
            A=problem.data['matrices'][level][block];base=problem.data['base'][block]
            changed=[b+h.fdot(row,q) for b,row in zip(base,A)]
            upper_norm=h.sqrt_interval(h.fdot(changed,changed))[1]
            direction=[x/upper_norm for x in changed]
            assert h.fdot(direction,direction)<=1
            support_constants.append((problem.norms[block]-F(nadirs[block])-penalty-h.fdot(direction,base))/F(scales[block]))
            gradient=[(sum((A[i][j]*direction[i] for i in range(3)),F()))/F(scales[block]) for j in range(3)]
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
    return {'scales_SI':scales,'nadir_gains_SI':nadirs,'fixed_box_empirical_envelope_multiplier':kappa,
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
    model,data,event,initial,reconstruction=s.load()
    envelope=[sum(F(.125)*F(model['reference']['column_uncertainty']['right'][j][b])*F(h.GATES[b]) for j in h.AXES) for b in range(2)]
    cases={}
    for kappa in (0.,1.,2.,4.):
        problem=s.Problem(model,data)
        problem.posfloor+=float(envelope[0])*kappa
        problem.vfloor+=float(envelope[1])*kappa
        z,exact,discovery=problem.numerically_solve(problem.vfloor,mode='speed')
        vc=s.dual_certificate(problem,z,problem.posfloor,mode='speed')
        v=min(exact[level][1][0] for level in exact)
        problem.anchor=z
        endpoint=s.solve_point(problem,problem.vfloor)
        scales=[endpoint['worst_position_gain_m']-float(envelope[0])*kappa,float(v)-float(envelope[1])*kappa]
        a=run(problem,scales,[0.,0.],kappa)
        a['strict_study_endpoint_scales_SI']=scales
        a['speed_endpoint_certificate']=vc
        a['position_endpoint_certificate']=endpoint['certificate']
        a['strengthened_empirical_progress_passed']=all(a['nominal_fine_coarse_gains_SI'][level][b]>problem.floors[b]+kappa*float(envelope[b]) for level in ('fine','coarse') for b in range(2))
        assert a['global_optimality_gap_passes_1e_7'] and a['strengthened_empirical_progress_passed']
        cases[f'fixed-box-envelope-{kappa:g}']=a
    output={'schema':'ariadna-independent-fixed-box-selector-sensitivity-v1','cases':cases,
        'fixed_box_envelope_SI':list(map(float,envelope)),
        'proof':'Each gain norm has an exact rational supporting direction of norm<=1. Fixed envelope penalties are constants. Nonnegative convex combinations of four utility supports bound their minimum, and an exact box support bounds its global maximum. Fraction arithmetic verifies all weak bounds.',
        'limits':'Empirical conditional linear-column model only; physical curvature/cross terms unbounded. Endpoint construction uses the declared stricter independent-study 1mm/1e-12m/s interiors, so this is not bitwise production policy reproduction.',
        'all_endpoint_numerical_returns':s.ATTEMPTS,'all_endpoint_dual_returns':s.DUAL_ATTEMPTS,
        'resources':{'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu,'maximum_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
        'physical_integrations':0,'claims_consumed':0,'canonical_writes':0,'production_imports':0,
        'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'input_pins':h.PINS}
    (OUT/'independent-fixed-box-selector-sensitivity.json').write_text(json.dumps(output,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:{j:v for j,v in a.items() if j in ('z','nominal_fine_coarse_gains_SI','theta_gap_up','strengthened_empirical_progress_passed')} for k,a in cases.items()},indent=2))

if __name__=='__main__':
    try:main()
    finally:(OUT/'fixed-box-sensitivity-all-endpoint-returns.json').write_text(json.dumps({'numerical_returns':s.ATTEMPTS,'dual_returns':s.DUAL_ATTEMPTS},indent=2,sort_keys=True)+'\n')

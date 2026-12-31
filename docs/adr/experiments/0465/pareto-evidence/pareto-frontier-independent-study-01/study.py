"""Independent offline epsilon frontier and exact norm-support bounds.

External, read-only canonical inputs; no production imports or native calls.
The previously independently authored saved-data arithmetic is reused by its
explicit file path and pinned in this study. SciPy only discovers witnesses.
"""
from __future__ import annotations

from datetime import datetime, timezone
from fractions import Fraction as F
import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

import numpy as np
import scipy
from scipy.optimize import linprog, minimize, minimize_scalar

OUT = Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR'] = str(OUT/'matplotlib-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

WORK = OUT.parent
REPO = Path('/Users/agrudin/dev/my/ariadna')
REL = Path('docs/adr/experiments/0463-scoped-response')
CHECK_PATH = WORK/'published-step-independent-check-03/check.py'
spec = importlib.util.spec_from_file_location('independent_saved_arithmetic', CHECK_PATH)
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
ATTEMPTS = []
DUAL_ATTEMPTS = []
POINTS = []
INTERVALS = []
SCHEMA = 'ariadna-independent-scoped-epsilon-frontier-v1'
PLOT_TOLERANCE_M = F(5)
CERTIFICATE_GAP_M = F('0.05')


def load():
    counter = h.read(REPO/REL/'reviews/actual-scoped-response-independent-review-01/countersign.json',True)
    event0 = h.read(REPO/REL/'run/events/event-00000000.json',True)
    event1 = h.read(REPO/REL/'run/events/event-00000001.json',True)
    initial = h.read(REPO/REL/'run/initial.json',True)
    model = event0['model']
    reconstruction = h.reconstruct(model,counter)
    residual = h.decode(counter['baseline']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'])
    data = {'base':[list(map(F,residual[:3])),list(map(F,residual[3:6]))],
        'matrices':{name:[[[F(model[name][i][j])*F(h.GATES[i//3]) for j in h.AXES]
                          for i in range(3*b,3*b+3)] for b in range(2)] for name in ('fine','coarse')}}
    return model,data,event1,initial,reconstruction


def pack_fraction(value):return [str(value.numerator),str(value.denominator)]


def unpack_fraction(value):return F(*map(int,value))


class Problem:
    def __init__(self,model,data,radius=.125):
        self.model,self.data,self.R = model,data,radius
        self.base = [list(map(float,b)) for b in data['base']]
        self.matrices = {k:[[[float(v) for v in row] for row in block] for block in blocks]
                         for k,blocks in data['matrices'].items()}
        self.norms = [h.sqrt_interval(h.fdot(b,b))[1] for b in data['base']]
        self.initial = [float(v) for v in self.norms]
        self.source_base = model['baseline_scaled']
        self.source_initial = [math.hypot(*self.source_base[3*i:3*i+3]) for i in range(2)]
        self.source_caps = [max(1.,self.source_initial[i]-max(5*model['noise'][i],4096*math.ulp(self.source_initial[i]))) for i in range(2)]
        # Study-only strict interiors, below stated numerical/plot resolution.
        self.floors = [5*model['noise'][i]*h.GATES[i] for i in range(2)]
        self.position_interior_m = .001
        self.speed_interior_m_s = 1e-12
        self.posfloor = self.floors[0]+self.position_interior_m
        self.vfloor = self.floors[1]+self.speed_interior_m_s
        self.anchor = None

    def gain(self,level,block,z):
        return h.float_gain(self.base[block],self.matrices[level][block],z)

    def exact(self,z):
        q = list(map(F,map(float,z)))
        out = {}
        for level in ('fine','coarse'):
            out[level] = []
            for block in range(2):
                interval,_ = h.exact_gain(self.data['base'][block],self.data['matrices'][level][block],q)
                out[level].append(interval)
        return out

    def source_caps_pass(self,z):
        q = list(map(F,map(float,z)))
        for level in ('fine','coarse'):
            for block in range(2):
                indices=range(3*block,3*block+3)
                residual=[F(self.source_base[i])+sum((F(self.model[level][i][axis])*x
                    for axis,x in zip(h.AXES,q)),F()) for i in indices]
                if sum((v*v for v in residual),F()) > F(self.source_caps[block])**2:return False
        return True

    def exact_feasible(self,z,beta,position_floor=None):
        exact=self.exact(z)
        posfloor = self.posfloor if position_floor is None else position_floor
        return (all(abs(F(float(v)))<=F(self.R) for v in z)
            and all(exact[level][0][0]>=F(posfloor) and exact[level][1][0]>=F(beta)
                    for level in ('fine','coarse')) and self.source_caps_pass(z)),exact

    def numerically_solve(self,beta,mode='position',starts=None):
        target = 0 if mode=='position' else 1
        scale = 10000 if target==0 else .4
        if starts is None:
            starts = [np.zeros(3), np.array([.125,-.00396519,-.08986387])*min(1,self.R/.125),
                np.array([.023378418028673655,-.032235944663509784,-.021143743645672456])*min(1,self.R/.125),
                np.array([self.R,-.0269,-.0812])*min(1,self.R/.125)]
        constraints=[]
        def values(x):
            z=x[:3]
            out=[self.gain(level,target,z)[0]/scale-x[3] for level in ('fine','coarse')]
            if target==0:
                out += [self.gain(level,1,z)[0]-beta for level in ('fine','coarse')]
                out += [(self.gain(level,0,z)[0]-self.posfloor)/10000 for level in ('fine','coarse')]
            else:
                out += [(self.gain(level,0,z)[0]-self.posfloor)/10000 for level in ('fine','coarse')]
            return np.array(out)
        def jac(x):
            z=x[:3]
            out=[np.r_[self.gain(level,target,z)[1]/scale,-1.] for level in ('fine','coarse')]
            if target==0:
                out += [np.r_[self.gain(level,1,z)[1],0.] for level in ('fine','coarse')]
                out += [np.r_[self.gain(level,0,z)[1]/10000,0.] for level in ('fine','coarse')]
            else:
                out += [np.r_[self.gain(level,0,z)[1]/10000,0.] for level in ('fine','coarse')]
            return np.array(out)
        returned=[]
        for start in starts:
            start=np.clip(np.array(start,dtype=float),-self.R,self.R)
            x0=np.r_[start,min(self.gain(level,target,start)[0] for level in ('fine','coarse'))/scale]
            wall,cpu=time.monotonic(),time.process_time()
            a=minimize(lambda x:-x[3],x0,jac=lambda x:np.array([0.,0.,0.,-1.]),
                method='SLSQP',bounds=[(-self.R,self.R)]*3+[(None,None)],
                constraints={'type':'ineq','fun':values,'jac':jac},options={'ftol':1e-13,'maxiter':1000})
            row={'radius':self.R,'mode':mode,'beta_m_s':beta,'success':bool(a.success),'status':int(a.status),
                 'message':a.message,'nit':int(a.nit),'nfev':int(a.nfev),'z':a.x[:3].tolist(),
                 'epigraph_value_SI':float(a.x[3]*scale),'minimum_scaled_constraint':float(min(values(a.x))),
                 'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu}
            ATTEMPTS.append(row);returned.append(row)
        good=[a for a in returned if a['minimum_scaled_constraint']>=-1e-8]
        if not good:
            raise RuntimeError(f'No numerical return meets discovery screen: {mode}, beta={beta}, R={self.R}')
        best=max(good,key=lambda a:a['epigraph_value_SI'])
        z=np.array(best['z'])
        if mode=='speed':anchor=np.array([.0472,-.0321,-.0348])*min(1,self.R/.125)
        else:anchor=np.array(self.anchor)
        mix=0.
        while True:
            trial=z*(1-mix)+anchor*mix
            needed=self.vfloor if mode=='speed' else beta
            feasible,exact=self.exact_feasible(trial,needed)
            if feasible:break
            mix=1e-10 if mix==0 else mix*10
            if mix>.1:raise RuntimeError('No exact-feasible interior witness after numerical discovery')
        return trial,exact,{'selected_return_index':ATTEMPTS.index(best),'strict_feasibility_mix':mix}


def dual_certificate(problem,z,beta,mode='position'):
    """LP chooses a weak support bound; Fraction arithmetic proves the result."""
    objective_block=0 if mode=='position' else 1
    restricted_block=1-objective_block
    q=list(map(F,map(float,z)))
    base=problem.data['base']
    supports={}
    for level in ('fine','coarse'):
        supports[level]=[]
        for block in range(2):
            M=problem.data['matrices'][level][block]
            y=[b+h.fdot(row,q) for b,row in zip(base[block],M)]
            norm_upper=h.sqrt_interval(h.fdot(y,y))[1]
            direction=[v/norm_upper for v in y]
            assert h.fdot(direction,direction)<=1
            gradient=[sum((M[i][j]*direction[i] for i in range(3)),F()) for j in range(3)]
            supports[level].append((direction,gradient))
    objective_const=problem.norms[objective_block]
    of=supports['fine'][objective_block]
    oc=supports['coarse'][objective_block]
    objective_const-=h.fdot(oc[0],base[objective_block])
    weight_cost=h.fdot(oc[0],base[objective_block])-h.fdot(of[0],base[objective_block])
    floor=F(beta) if objective_block==0 else F(problem.posfloor)
    costs=[weight_cost]
    for level in ('fine','coarse'):
        costs.append(problem.norms[restricted_block]-floor-h.fdot(supports[level][restricted_block][0],base[restricted_block]))
    costs += [F(problem.R)]*3
    inequalities=[];rhs=[]
    for j in range(3):
        coefficients=[of[1][j]-oc[1][j],supports['fine'][restricted_block][1][j],supports['coarse'][restricted_block][1][j]]
        for sign in (1,-1):
            inequalities.append([float(sign*x) for x in coefficients]+[-1. if k==j else 0. for k in range(3)])
            rhs.append(float(-sign*oc[1][j]))
    wall,cpu=time.monotonic(),time.process_time()
    a=linprog(np.array(list(map(float,costs))),A_ub=np.array(inequalities),b_ub=np.array(rhs),
              bounds=[(0,1),(0,None),(0,None)]+[(0,None)]*3,method='highs')
    row={'radius':problem.R,'mode':mode,'beta_m_s':beta,'success':bool(a.success),'status':int(a.status),
         'message':a.message,'nit':int(a.nit),'x':None if a.x is None else a.x.tolist(),
         'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu}
    DUAL_ATTEMPTS.append(row)
    if not a.success:raise RuntimeError('Independent dual discovery LP failed')
    weight=F(min(1.,max(0.,float(a.x[0]))))
    lambdas=[F(max(0.,float(a.x[i]))) for i in (1,2)]
    coefficient=[oc[1][j]+weight*(of[1][j]-oc[1][j])+
                 sum((lam*supports[level][restricted_block][1][j]
                      for level,lam in zip(('fine','coarse'),lambdas)),F()) for j in range(3)]
    bound=objective_const+weight*weight_cost+sum((lam*cost for lam,cost in zip(lambdas,costs[1:3])),F())
    bound+=F(problem.R)*sum(map(abs,coefficient))
    return {'mode':mode,'upper_bound_fraction':pack_fraction(bound),'upper_bound_SI_up':h.decimal_up(bound,12),
        'objective_unit':'m' if objective_block==0 else 'm/s',
        'restricted_floor_unit':'m/s' if objective_block==0 else 'm',
        'dual_multiplier_unit':'s' if objective_block==0 else '1/s',
        'weight_fine':pack_fraction(weight),'weight_coarse':pack_fraction(1-weight),
        'multipliers':list(map(pack_fraction,lambdas)),'slope_wrt_restricted_gain_floor':pack_fraction(-sum(lambdas,F())),
        'norm_support_vectors':{level:[[pack_fraction(v) for v in supports[level][block][0]] for block in range(2)]
                                for level in ('fine','coarse')},
        'support_coefficient':list(map(pack_fraction,coefficient)),
        'all_unit_vector_squared_inequalities_exact':True,'nonnegative_dual_weights_exact':True,
        'bound_arithmetic_exact':True,'physical_nonlinear_bound':False}


def packed_point(problem,z,exact,beta,certificate,discovery):
    lower=min(exact[level][0][0] for level in ('fine','coarse'))
    speed_lower=min(exact[level][1][0] for level in ('fine','coarse'))
    upper=unpack_fraction(certificate['upper_bound_fraction'])
    gains={level:{'position_gain_m':float(sum(exact[level][0])/2),'speed_gain_m_s':float(sum(exact[level][1])/2),
                   'gain_enclosures':[[h.decimal_down(i[0],18),h.decimal_up(i[1],18)] for i in exact[level]]}
           for level in ('fine','coarse')}
    gradients={level:[problem.gain(level,block,z)[1].tolist() for block in range(2)] for level in ('fine','coarse')}
    point={'radius':problem.R,'beta_m_s':beta,'z':list(map(float,z)),'z_hex':[float(v).hex() for v in z],
        'gains':gains,'worst_position_gain_lower_fraction':pack_fraction(lower),
        'worst_position_gain_m':float(lower),'worst_speed_gain_lower_m_s':float(speed_lower),
        'position_dual_gap_m_up':h.decimal_up(upper-lower,12),
        'certificate':certificate,'discovery':discovery,'gradients':gradients,
        'exact_original_gate_caps_passed':problem.source_caps_pass(z),
        'uncertainty':h.uncertainty(problem.model,z),'diagonal_even_proxy':h.even_proxy(problem.model,z),
        'active_box_axes':[h.AXES[j] for j,v in enumerate(z) if problem.R-abs(v)<1e-7],
        'active_position_levels':[k for k in gains if gains[k]['position_gain_m']-float(lower)<.01],
        'active_speed_levels':[k for k in gains if gains[k]['speed_gain_m_s']-beta<1e-6],
        'original_position_cap_margin_m':min(gains[k]['position_gain_m']-problem.floors[0] for k in gains),
        'speed_margin_m_s':float(speed_lower)-beta}
    POINTS.append(point)
    return point


def solve_point(problem,beta,starts=None):
    z,exact,discovery=problem.numerically_solve(beta,starts=starts)
    cert=dual_certificate(problem,z,beta)
    p=packed_point(problem,z,exact,beta,cert,discovery)
    if unpack_fraction(cert['upper_bound_fraction'])-unpack_fraction(p['worst_position_gain_lower_fraction'])>CERTIFICATE_GAP_M:
        # Preserve the first discovery and try warm starts from its witness.
        z,exact,discovery=problem.numerically_solve(beta,starts=[z,np.array(problem.anchor),np.array(z)*.999])
        cert=dual_certificate(problem,z,beta)
        p=packed_point(problem,z,exact,beta,cert,discovery)
        if unpack_fraction(cert['upper_bound_fraction'])-unpack_fraction(p['worst_position_gain_lower_fraction'])>CERTIFICATE_GAP_M:
            raise RuntimeError(f'Point support gap exceeds declared .05m at beta={beta}, R={problem.R}')
    return p


def interval_bound(left,right):
    bl,br=map(F,(left['beta_m_s'],right['beta_m_s']))
    ll=unpack_fraction(left['worst_position_gain_lower_fraction']);lr=unpack_fraction(right['worst_position_gain_lower_fraction'])
    ul=unpack_fraction(left['certificate']['upper_bound_fraction']);ur=unpack_fraction(right['certificate']['upper_bound_fraction'])
    sl=unpack_fraction(left['certificate']['slope_wrt_restricted_gain_floor'])
    sr=unpack_fraction(right['certificate']['slope_wrt_restricted_gain_floor'])
    candidates=[bl,br]
    if sl!=sr:
        cross=(ur-sr*br-ul+sl*bl)/(sl-sr)
        if bl<cross<br:candidates.append(cross)
    def gap(beta):
        upper=min(ul+sl*(beta-bl),ur+sr*(beta-br))
        lower=ll+(lr-ll)*(beta-bl)/(br-bl)
        return upper-lower
    worst=max(candidates,key=gap)
    return {'left_beta':float(bl),'right_beta':float(br),
        'uniform_chord_gap_m_up':h.decimal_up(gap(worst),12),
        'uniform_chord_gap_fraction':pack_fraction(gap(worst)),
        'refine_beta':float(worst),'proof':'Exact upper endpoint dual support lines minus feasible convex-combination chord; concavity and convex feasible sets.'}


def frontier(problem,adaptive=True):
    # Speed ideal range: original position caps are retained during discovery.
    z,exact,discovery=problem.numerically_solve(problem.vfloor,mode='speed')
    speed_cert=dual_certificate(problem,z,problem.posfloor,mode='speed')
    speed_lower=min(exact[level][1][0] for level in ('fine','coarse'))
    problem.anchor=z
    beta_min=problem.vfloor
    beta_max=float(speed_lower)-1e-8
    if beta_max<=beta_min:raise RuntimeError('No joint attainable speed interval')
    fractions=[0.,.1,.25,.5,.75,.9,.95,.98,.99,.995,1.] if adaptive else [0.,.5,.9,.98,1.]
    points=[]
    for fraction in fractions:
        beta=beta_min+(beta_max-beta_min)*fraction
        points.append(solve_point(problem,beta))
    if adaptive:
        while True:
            points.sort(key=lambda p:p['beta_m_s'])
            intervals=[interval_bound(a,b) for a,b in zip(points[:-1],points[1:])]
            pending=[i for i in intervals if unpack_fraction(i['uniform_chord_gap_fraction'])>PLOT_TOLERANCE_M]
            if not pending:break
            chosen=max(pending,key=lambda i:unpack_fraction(i['uniform_chord_gap_fraction']))
            beta=chosen['refine_beta']
            if beta<=chosen['left_beta'] or beta>=chosen['right_beta']:
                beta=(chosen['left_beta']+chosen['right_beta'])/2
            near=min(points,key=lambda p:abs(p['beta_m_s']-beta))
            points.append(solve_point(problem,beta,starts=[near['z'],problem.anchor,np.array(near['z'])*.999]))
        INTERVALS.extend([dict(radius=problem.R,**i) for i in intervals])
    return {'radius':problem.R,'points':sorted(points,key=lambda p:p['beta_m_s']),
        'beta_min_m_s':beta_min,'beta_max_inner_m_s':beta_max,
        'speed_ideal_lower_m_s':h.decimal_down(speed_lower,15),
        'speed_ideal_upper_m_s':speed_cert['upper_bound_SI_up'],
        'speed_ideal_certificate':speed_cert,'speed_ideal_witness_z':z.tolist(),
        'speed_discovery':discovery,'uniform_plot_tolerance_m':float(PLOT_TOLERANCE_M) if adaptive else None}


def alternatives(problem,event1):
    original=h.decode(event1['proposal']['offset_hex'])
    old=[original[j] for j in h.AXES]
    new_path=WORK/'scoped-numerical-ci-integration-01/cold-scoped-proposal-01/proposal/proposal.json'
    new=h.read(new_path)['proposal']
    repaired=[h.decode(new['offset_hex'])[j] for j in h.AXES]
    named={'old-E47-published':old,'repaired-E47-unpublished':repaired}
    named.update({k:[float(x) for x in v] for k,v in h.POINTS.items()})
    # Same objective formula, adapted to the measured current scope; this is not
    # a replay of E46's different seven-control historical physical center.
    def objective(z):
        return .5*sum((1-problem.gain('fine',i,z)[0]/problem.initial[i])**2 for i in range(2))
    def gradient(z):
        return sum((-(1-problem.gain('fine',i,z)[0]/problem.initial[i])/problem.initial[i]*problem.gain('fine',i,z)[1]
                    for i in range(2)),np.zeros(3))
    wall,cpu=time.monotonic(),time.process_time()
    a=minimize(objective,np.zeros(3),jac=gradient,method='SLSQP',bounds=[(-problem.R,problem.R)]*3,
               options={'ftol':1e-14,'maxiter':1000})
    ATTEMPTS.append({'mode':'E46-relative-block-objective-adapted-scope-only','radius':problem.R,
        'z':a.x.tolist(),'objective':float(a.fun),'success':bool(a.success),'status':int(a.status),
        'message':a.message,'nit':int(a.nit),'nfev':int(a.nfev),'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu})
    named['E46-objective-current-scope-counterfactual']=a.x.tolist()
    records={}
    for name,z in named.items():
        exact=problem.exact(z)
        records[name]={'z':z,'z_hex':[float(v).hex() for v in z],
            'fine_coarse_gains_SI':{level:[float(sum(interval)/2) for interval in values] for level,values in exact.items()},
            'worst_position_gain_m':float(min(exact[level][0][0] for level in exact)),
            'worst_speed_gain_m_s':float(min(exact[level][1][0] for level in exact)),
            'original_gate_caps_pass':problem.source_caps_pass(z),'objective':objective(z),
            'uncertainty':h.uncertainty(problem.model,z),'diagonal_even_proxy':h.even_proxy(problem.model,z)}
    return records


def selection_comparison(problem,front,alternatives):
    points=front['points']
    p_ideal=points[0]['worst_position_gain_m'];p_nadir=points[-1]['worst_position_gain_m']
    v_ideal=front['beta_max_inner_m_s'];v_nadir=front['beta_min_m_s']
    scales={'position_ideal_m':p_ideal,'position_nadir_m':p_nadir,'speed_ideal_m_s':v_ideal,'speed_nadir_m_s':v_nadir,
            'position_range_m':p_ideal-p_nadir,'speed_range_m_s':v_ideal-v_nadir}
    def metrics(p,v,penalty_pos=0,penalty_vel=0):
        up=(p-penalty_pos-p_nadir)/(p_ideal-p_nadir);uv=(v-penalty_vel-v_nadir)/(v_ideal-v_nadir)
        return {'position_utility':up,'speed_utility':uv,'minmax_regret':max(1-up,1-uv),
            'ideal_distance':math.hypot(1-up,1-uv),'knee_chord_distance':(up+uv-1)/math.sqrt(2)}
    selected={}
    for criterion,reverse in [('minmax_regret',False),('ideal_distance',False),('knee_chord_distance',True)]:
        p=(max if reverse else min)(points,key=lambda x:metrics(x['worst_position_gain_m'],x['worst_speed_gain_lower_m_s'])[criterion])
        selected[criterion]={'beta_m_s':p['beta_m_s'],'z':p['z'],'worst_position_gain_m':p['worst_position_gain_m'],
            'worst_speed_gain_m_s':p['worst_speed_gain_lower_m_s'],'metrics':metrics(p['worst_position_gain_m'],p['worst_speed_gain_lower_m_s'])}
    grid_selections=selected
    continuous={}
    cache={F(p['beta_m_s']):p for p in points}
    def at(beta):
        beta=float(beta)
        key=F(beta)
        if key not in cache:
            near=min(cache.values(),key=lambda p:abs(p['beta_m_s']-beta))
            cache[key]=solve_point(problem,beta,starts=[near['z'],problem.anchor,np.array(near['z'])*.999])
        return cache[key]
    def chosen_record(point):
        return {'beta_m_s':point['beta_m_s'],'z':point['z'],
            'worst_position_gain_m':point['worst_position_gain_m'],
            'worst_speed_gain_m_s':point['worst_speed_gain_lower_m_s'],
            'metrics':metrics(point['worst_position_gain_m'],point['worst_speed_gain_lower_m_s']),
            'certificate':point['certificate'],'position_dual_gap_m_up':point['position_dual_gap_m_up']}
    # Equal regret on two attainable ranges has one crossing on a decreasing
    # frontier. Bisection evaluates the actual epsilon frontier, not a coarse
    # sample index; all witness/certificate returns remain retained.
    lower,upper=front['beta_min_m_s'],front['beta_max_inner_m_s']
    while True:
        point=at((lower+upper)/2)
        m=metrics(point['worst_position_gain_m'],point['worst_speed_gain_lower_m_s'])
        difference=m['position_utility']-m['speed_utility']
        if abs(difference)<=1e-5:break
        if difference>0:lower=point['beta_m_s']
        else:upper=point['beta_m_s']
    continuous['minmax_regret']=chosen_record(point)
    for criterion,sign in [('ideal_distance',1),('knee_chord_distance',-1)]:
        def loss(beta):
            point=at(beta)
            return sign*metrics(point['worst_position_gain_m'],point['worst_speed_gain_lower_m_s'])[criterion]
        wall,cpu=time.monotonic(),time.process_time()
        answer=minimize_scalar(loss,bounds=(front['beta_min_m_s'],front['beta_max_inner_m_s']),method='bounded',
                               options={'xatol':1e-7,'maxiter':1000})
        ATTEMPTS.append({'mode':'continuous-'+criterion,'radius':problem.R,'success':bool(answer.success),
            'status':int(answer.status),'message':answer.message,'nfev':int(answer.nfev),
            'beta_m_s':float(answer.x),'metric':float(answer.fun),
            'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu})
        continuous[criterion]=chosen_record(at(answer.x))
    for name,a in alternatives.items():a['attainable_range_metrics']=metrics(a['worst_position_gain_m'],a['worst_speed_gain_m_s'])
    noise=[]
    for kappa in (0.,1.,2.,4.):
        for criterion,reverse in [('minmax_regret',False),('ideal_distance',False),('knee_chord_distance',True)]:
            def metric(point):
                ep,ev=point['uncertainty']['column_envelope_SI']
                return metrics(point['worst_position_gain_m'],point['worst_speed_gain_lower_m_s'],kappa*ep,kappa*ev)[criterion]
            p=(max if reverse else min)(points,key=metric)
            noise.append({'column_envelope_multiplier':kappa,'criterion':criterion,'beta_m_s':p['beta_m_s'],
                'z':p['z'],'nominal_position_gain_m':p['worst_position_gain_m'],'nominal_speed_gain_m_s':p['worst_speed_gain_lower_m_s'],
                'penalized_metric':metric(p),'conditional_penalty_scenario_not_physical_bound':True})
    return {'attainable_scales':scales,'grid_selections':grid_selections,'continuous_selections':continuous,
            'column_envelope_penalty_sensitivity':noise,
            'selection_resolution':{'uniform_frontier_chord_error_m':5.,'max_position_utility_error':5/(p_ideal-p_nadir)},
            'selection_policy_claim':'Diagnostic comparisons, not a production policy or statistical probability.'}


def context_and_cost():
    rel=Path('docs/adr/experiments/0461-first-correction')
    initial=h.read(REPO/rel/'selected-native/initial.json',True)
    event=h.read(REPO/rel/'selected-native/events/event-00000000.json',True)
    diagnostic=h.read(REPO/rel/'diagnostics/first-t2-endpoint-defect-01/diagnostic.json',True)
    assert hashlib.sha256((REPO/rel/'selected-native/initial.json').read_bytes()).hexdigest()==diagnostic['inputs']['initial']['sha256']
    actual=diagnostic['inputs']['actual_T2']
    observation=h.read(Path(actual['path']),expected=actual['sha256'])
    model=initial['model'];rows=model['inputs']['legacy_observed']['inputs']['rows']
    z=h.decode(event['proposal']['offset_hex'])
    assert list(event['proposal']['offset_hex'])==diagnostic['frozen_offset_hex']
    decomposition={}
    for side in ('left','right'):
        old=h.decode(rows[0][side+'_state_hex']);new=h.decode(observation[side+'_state_hex'])
        decomposition[side]={}
        for level in ('fine','coarse'):
            J=model['endpoint_response'][side][level]
            action=[h.dot(row,z)*h.GATES[i//3] for i,row in enumerate(J)]
            defect=[(a-b)-d for a,b,d in zip(new[:6],old[:6],action)]
            decomposition[side][level]={'signed_actual_minus_affine_endpoint_defect_SI':defect,
                'position_norm_m':math.hypot(*defect[:3]),'speed_norm_m_s':math.hypot(*defect[3:])}
    assert abs(decomposition['left']['fine']['position_norm_m']-130124601.383435)<1.
    historical_columns=[]
    for axis in range(7):
        historical_columns.append({'axis':axis,'fine_position_column_norm_m_per_normalized_unit':math.hypot(*(model['fine'][i][axis]*10 for i in range(3))),
            'fine_speed_column_norm_m_s_per_normalized_unit':math.hypot(*(model['fine'][i][axis]*1e-4 for i in range(3,6))),
            'center':'historical E46 accepted baseline before first E47 mixed correction; NOT current center'})
    return {'authenticated_first_E47_endpoint_defects':decomposition,'historical_measured_columns':historical_columns,
        'historical_matrix_comparability':'Full seven-control measured response at another center; not reused as current derivatives or overlaid as a current frontier.',
        'measured_scoped_stencil':{'new_arcs':4410,'reused_native_arcs':48378,'new_signed_probes':12,'baseline_reused':True},
        'conditional_costs_at_F_4398':{'arrival_axes_3_4_6':'F+12 = 4410 new arcs (observed)',
            'departure_axes_0_1_2':'12F+12 = 52788 new arcs if each probe rebuilds F and one reverse; duration may change F',
            'one_forward_affecting_direction_two_widths':'4F+4 = 17596, conditional; a directional contract would need prospective qualification',
            'full_seven_control_two_widths':'17F+28 = 74794, conditional, not executed; duration may change F',
            'independent_fresh_T2_T3_pair':'2(F+1) = 8798 observed for first E47 pair; any future reuse requires its actual custody/admission contract'},
        'scientific_utility_assessment':[
            'Arrival-only is cheapest measured refresh and yields rigorous local affine tradeoffs, but its approximately15.8km speed-preserving reach is tiny against8.847e9m residual and cannot repair unmeasured forward response.',
            'Partial departure0/1/2 or informative forward directions can test the endpoint with the dominant prior forecast defect, but benefit at the current center is unknown until measured. Arrival duration5 also affects forward endpoint and cannot be omitted from that causal caveat.',
            'A full measured Jacobian costs more once and can reveal cross-control opportunities; neither current full rank nor improved physical convergence follows in advance.',
            'Repeated cheap arrival corrections require changed-center response remeasurement and physical T2/T3 checks; count neither linear iterations nor guaranteed savings from a local bound.',
            'Broader or directional measurement requires the authorized prospective protocol and fresh qualified source; numerical failure alone is not physical subspace insufficiency.']}


def plots(front,sensitivities,alternatives,selection):
    plt.rcParams.update({'figure.dpi':140,'font.size':10,'axes.grid':True,'grid.alpha':.22})
    x=np.array([p['worst_speed_gain_lower_m_s'] for p in front['points']]);y=np.array([p['worst_position_gain_m'] for p in front['points']])/1000
    labels={'old-E47-published':'Original E47','repaired-E47-unpublished':'Repaired E47','P2':'P2 control point'}
    def overlay(ax):
        for name,label in labels.items():
            a=alternatives[name];ax.scatter([a['worst_speed_gain_m_s']],[a['worst_position_gain_m']/1000],s=40,label=label,zorder=4)
        for name,s in selection['continuous_selections'].items():
            ax.scatter([s['worst_speed_gain_m_s']],[s['worst_position_gain_m']/1000],marker='x',s=55,label=name)
    fig,ax=plt.subplots(figsize=(8,5));ax.plot(x,y,'o-',ms=2,label='Joint epsilon frontier');overlay(ax)
    ax.set(xlabel='Worst fine/coarse speed improvement (m/s)',ylabel='Worst position improvement (km)',title='Saved scoped affine frontier; no physical validation');ax.legend(fontsize=8);fig.tight_layout();fig.savefig(OUT/'01-position-vs-speed.png');plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,5));ax.plot(x,y,'o-',ms=3);overlay(ax)
    ax.set(xlim=(front['beta_max_inner_m_s']*.975,front['beta_max_inner_m_s']*1.00002),ylim=(-.02,4),xlabel='Worst speed improvement (m/s)',ylabel='Worst position improvement (km)',title='Near the attainable speed maximum');ax.legend(fontsize=8);fig.tight_layout();fig.savefig(OUT/'02-speed-maximum-zoom.png');plt.close(fig)
    fig,(ax,bx)=plt.subplots(1,2,figsize=(11,4.6));ax.plot(x,y,'-',label='Joint frontier');overlay(ax)
    ax.set(xlabel='Worst speed gain (m/s)',ylabel='Worst position gain (km)',title='Original and repaired selection');ax.legend(fontsize=7)
    pts=front['points'];sc=selection['attainable_scales'];u=[(p['worst_position_gain_m']-sc['position_nadir_m'])/sc['position_range_m'] for p in pts];v=[(p['worst_speed_gain_lower_m_s']-sc['speed_nadir_m_s'])/sc['speed_range_m_s'] for p in pts]
    bx.plot(v,u);bx.plot([0,1],[1,0],'--',color='gray',label='Endpoint chord');bx.set(xlabel='Attainable speed utility',ylabel='Attainable position utility',title='Attainable-range normalization');bx.legend(fontsize=8);fig.tight_layout();fig.savefig(OUT/'03-original-point-and-normalized-front.png');plt.close(fig)
    fig,(ax,bx)=plt.subplots(2,1,figsize=(8,6),sharex=True)
    ax.plot(x,[p['gains']['fine']['position_gain_m']-p['gains']['coarse']['position_gain_m'] for p in pts]);bx.plot(x,[(p['gains']['fine']['speed_gain_m_s']-p['gains']['coarse']['speed_gain_m_s'])*1e6 for p in pts]);
    ax.set(ylabel='Fine minus coarse position gain (m)',title='Resolution disagreement is not a nonlinear error bound');bx.set(xlabel='Worst speed improvement (m/s)',ylabel='Fine minus coarse speed gain (micrometres/s)');fig.tight_layout();fig.savefig(OUT/'04-fine-coarse-disagreement.png');plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,5));
    for f in sensitivities+[front]:ax.plot([p['worst_speed_gain_lower_m_s'] for p in f['points']],[p['worst_position_gain_m']/1000 for p in f['points']],'o-',ms=3,label=f'R={f["radius"]:.5f}')
    ax.set(xlabel='Worst speed improvement (m/s)',ylabel='Worst position improvement (km)',title='Trust-box sensitivity within the measured cap');ax.legend();fig.tight_layout();fig.savefig(OUT/'05-trust-cap-sensitivity.png');plt.close(fig)
    fig,(ax,bx)=plt.subplots(2,1,figsize=(9,6.5),sharex=True)
    names=['box z3','box z4','box z6','position fine','position coarse','speed fine','speed coarse']
    active=np.array([[float(axis in p['active_box_axes']) for axis in h.AXES]+[float(k in p['active_position_levels']) for k in ('fine','coarse')]+[float(k in p['active_speed_levels']) for k in ('fine','coarse')] for p in pts]).T
    edges=np.r_[x[0],(x[:-1]+x[1:])/2,x[-1]]
    ax.pcolormesh(edges,np.arange(8)-.5,active,cmap='Blues',vmin=0,vmax=1,shading='flat');ax.set(yticks=range(7),yticklabels=names,title='Active constraints; open blocks have no active closed-block envelope gate')
    bx.plot(x,[p['uncertainty']['column_envelope_SI'][0] for p in pts],label='Empirical column position envelope (m)');bx.plot(x,[p['diagonal_even_proxy']['fine']['norms_SI'][0] for p in pts],label='Diagonal even proxy position norm (m)');bx.set(xlabel='Worst speed improvement (m/s)',ylabel='Diagnostic residual scale (m)');bx.legend(fontsize=8);fig.tight_layout();fig.savefig(OUT/'06-active-constraints-and-uncertainty.png');plt.close(fig)


def main():
    wall,cpu=time.monotonic(),time.process_time()
    model,data,event1,initial,reconstruction=load()
    problem=Problem(model,data)
    front=frontier(problem,True)
    alternatives_data=alternatives(problem,event1)
    comparison=selection_comparison(problem,front,alternatives_data)
    sensitivities=[]
    for radius in (.03125,.0625,.09375):sensitivities.append(frontier(Problem(model,data,radius),True))
    context=context_and_cost()
    plots(front,sensitivities,alternatives_data,comparison)
    report={'schema':SCHEMA,'reviewed_at_utc':datetime.now(timezone.utc).isoformat(),'reviewer':'/root/published_step_check_v2',
        'method':'Independent epsilon-constraint numerical witness search; exact Fraction primal checks and independently optimized norm-support weak dual upper bounds. No production imports, native calls, physical integrations or claims.',
        'physical_integrations':0,'claims_consumed':0,'canonical_writes':0,
        'raw_reconstruction':reconstruction,'frontier':front,'sensitivity_frontiers':sensitivities,
        'algorithm_comparisons':alternatives_data,'selection_comparison':comparison,'scientific_utility_and_cost':context,
        'prospective_numerical_resolution':{'point_primal_dual_gap_limit_m':str(CERTIFICATE_GAP_M),
            'uniform_concave_front_chord_error_limit_m':str(PLOT_TOLERANCE_M),
            'strict_study_position_interior_m':problem.position_interior_m,'strict_study_speed_interior_m_s':problem.speed_interior_m_s,
            'speed_endpoint_plot_interior_m_s':1e-8,'quota':'None; adaptive refinement stops by certified numerical resolution.'},
        'uncertainty_limitations':'Column envelopes and diagonal even proxies are empirical diagnostics. Closed-block envelope screens have no active rows because both blocks are open. Cross terms and higher-order physical forecast error are not bounded.',
        'resources':{'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu,
            'maximum_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            'numerical_attempts':len(ATTEMPTS),'failed_numerical_returns':sum(not a['success'] for a in ATTEMPTS),
            'dual_attempts':len(DUAL_ATTEMPTS),'failed_dual_returns':sum(not a['success'] for a in DUAL_ATTEMPTS)}}
    (OUT/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    (OUT/'all-numerical-returns.json').write_text(json.dumps(ATTEMPTS,indent=2,sort_keys=True)+'\n')
    (OUT/'all-dual-returns.json').write_text(json.dumps(DUAL_ATTEMPTS,indent=2,sort_keys=True)+'\n')
    (OUT/'interpolation-certificates.json').write_text(json.dumps(INTERVALS,indent=2,sort_keys=True)+'\n')
    with (OUT/'frontier-SI.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['beta_m_s','z3','z4','z6','position_fine_m','position_coarse_m','speed_fine_m_s','speed_coarse_m_s','worst_position_m','worst_speed_m_s','dual_gap_m'])
        for p in front['points']:writer.writerow([p['beta_m_s'],*p['z'],p['gains']['fine']['position_gain_m'],p['gains']['coarse']['position_gain_m'],p['gains']['fine']['speed_gain_m_s'],p['gains']['coarse']['speed_gain_m_s'],p['worst_position_gain_m'],p['worst_speed_gain_lower_m_s'],p['position_dual_gap_m_up']])
    pins={'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'reused_independent_arithmetic':{'path':str(CHECK_PATH),'sha256':hashlib.sha256(CHECK_PATH.read_bytes()).hexdigest()},
        'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__,'matplotlib':matplotlib.__version__,'inputs':h.PINS}
    (OUT/'pins.json').write_text(json.dumps(pins,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'frontier_points':len(front['points']),'ranges':comparison['attainable_scales'],
        'selections':{k:{j:v for j,v in x.items() if j!='certificate'} for k,x in comparison['continuous_selections'].items()},'resources':report['resources']},indent=2))


if __name__=='__main__':main()

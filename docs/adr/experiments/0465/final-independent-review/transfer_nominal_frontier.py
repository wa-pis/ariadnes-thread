"""Re-evaluate a retained nominal frontier dual bound at the final point.

All arithmetic is stdlib rational/integer sqrt; this neither solves nor plots.
The upper bound uses a larger trust box, so physical-domain restrictions cannot
invalidate it. It is an affine nominal certificate, not a physical bound.
"""
import argparse
from fractions import Fraction as F
import hashlib
import json
from math import isqrt
from pathlib import Path
import sys
ROOT=Path('/Users/agrudin/ariadna/e47-implementation-20261229');OLD=ROOT/'pareto-frontier-independent-study-01';REPAIR=ROOT/'pareto-numerical-repair-01';REPO=Path('/Users/agrudin/dev/my/ariadna')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(v):
    if isinstance(v,F):return [str(v.numerator),str(v.denominator)]
    if isinstance(v,(list,tuple)):return [pack(x)for x in v]
    if isinstance(v,dict):return {k:pack(x)for k,x in v.items()}
    return v
def unpack(v):
    if isinstance(v,list)and len(v)==2 and all(isinstance(x,str)for x in v):return F(*map(int,v))
    if isinstance(v,list):return [unpack(x)for x in v]
    if isinstance(v,dict):return {k:unpack(x)for k,x in v.items()}
    return v
def dot(a,b):
    assert len(a)==len(b)
    return sum((x*y for x,y in zip(a,b)),F())
def enclosure(v):
    q=dot(v,v);grid=10**40;n=isqrt(q.numerator*grid*grid//q.denominator)
    lo,hi=F(n,grid),F(n+1,grid);assert lo*lo<=q<=hi*hi
    return lo,hi

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();assert not args.output.exists()
    seedp=ROOT/'scoped-numerical-ci-integration-01/actual-seed-assembly-02/accepted-e47-seed.json';seed=json.loads(seedp.read_text());m=seed['model']
    eventp=REPO/'docs/adr/experiments/0463-scoped-response/run/events/event-00000000.json';event=json.loads(eventp.read_text());assert m['fine']==event['model']['fine'] and m['coarse']==event['model']['coarse']
    counterp=REPO/'docs/adr/experiments/0463-scoped-response/reviews/actual-scoped-response-independent-review-01/countersign.json';counter=json.loads(counterp.read_text())
    raw=counter['baseline']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'];assert raw==seed['baseline']['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex']
    base=[[F(float.fromhex(x))for x in raw[3*b:3*b+3]]for b in range(2)];axes=(3,4,6);gates=(F(10.),F(.0001))
    a={level:[[[F(m[level][i][j])*gates[b]for j in axes]for i in range(3*b,3*b+3)]for b in range(2)]for level in('fine','coarse')}
    bp=[enclosure(v)[1]for v in base]
    extp=OLD/'new-default-independent-extension.json';ext=json.loads(extp.read_text());eff=ext['nominal_frontier_efficiency'];cert=unpack(eff['certified_frontier_point']['certificate']);beta=F(eff['beta_m_s'])
    u=cert['norm_support_vectors'];weights=[cert['weight_fine'],cert['weight_coarse']];lam=cert['multipliers']
    assert all(w>=0 for w in weights+lam)and sum(weights)==1
    assert all(dot(v,v)<=1 for blocks in u.values()for v in blocks)
    coefficient=[sum((w*dot([a[level][0][i][j]for i in range(3)],u[level][0])+l*dot([a[level][1][i][j]for i in range(3)],u[level][1])for level,w,l in zip(('fine','coarse'),weights,lam)),F())for j in range(3)]
    bound=bp[0]-sum((w*dot(u[level][0],base[0])for level,w in zip(('fine','coarse'),weights)),F())
    bound+=sum((l*(bp[1]-beta-dot(u[level][1],base[1]))for level,l in zip(('fine','coarse'),lam)),F())+F(.125)*sum(map(abs,coefficient))
    assert bound==cert['upper_bound_fraction'] and coefficient==cert['support_coefficient']
    proposalp=REPAIR/'final-scoped-proposal-01.json';q=json.loads(proposalp.read_text())['proposal'];assert q['admitted'];z=[F(float.fromhex(q['offset_hex'][j]))for j in axes];assert all(abs(v)<=F(.125)for v in z)
    gains={level:[[enclosure(base[b])[0]-enclosure([c+dot(row,z)for c,row in zip(base[b],a[level][b])])[1],enclosure(base[b])[1]-enclosure([c+dot(row,z)for c,row in zip(base[b],a[level][b])])[0]]for b in range(2)]for level in('fine','coarse')}
    position_lower=min(x[0][0]for x in gains.values());speed_lower=min(x[1][0]for x in gains.values());assert speed_lower>=beta
    improvement=bound-position_lower;assert improvement>=0
    assert not any(k.split('.')[0]in{'numpy','scipy','space_nav','tudatpy','spiceypy','moon_to_mars'}for k in sys.modules)
    out={'schema':'independent-final-nominal-frontier-bound-transfer-v1','inputs':[{'path':str(x),'sha256':sha(x)}for x in(seedp,eventp,counterp,extp,proposalp)],'driver_sha256':sha(Path(__file__)),
         'gains_SI_exact_enclosures':gains,'final_worst_position_gain_lower_m':position_lower,'final_worst_speed_gain_lower_m_s':speed_lower,
         'retained_restricted_speed_floor_m_s':beta,'final_speed_lower_at_least_retained_floor':True,'retained_bound_recomputed_exactly':True,
         'position_improvement_upper_at_final_speed_m':improvement,'position_improvement_upper_at_final_speed_m_float':float(improvement),
         'scope':'Nominal saved fine/coarse affine response on measured axes 3/4/6 within +/-0.125. No empirical-uncertainty or nonlinear physical frontier claim.',
         'no_project_or_third_party_imports':True,'physical_integrations':0,'claims_consumed':0}
    args.output.write_text(json.dumps(pack(out),indent=2,sort_keys=True)+'\n');print(json.dumps({'retained_bound_recomputed_exactly':True,'position_improvement_upper_m':float(improvement),'speed_lower_m_s':float(speed_lower)}))
if __name__=='__main__':main()

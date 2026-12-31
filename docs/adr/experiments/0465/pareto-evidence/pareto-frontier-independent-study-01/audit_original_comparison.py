"""Independently re-evaluate retained E46/E47 saved points and exact E47 gaps."""
from __future__ import annotations

from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import subprocess

REPO=Path('/Users/agrudin/dev/my/ariadna')
OUT=Path(__file__).resolve().parent
HEAD='ea9676c41b8e8c8bee094aca5467e86aaec9e5b4'
PINS=[]
D=(math.radians(1),math.radians(1),10.,math.radians(1),math.radians(1),10.,math.radians(1))


def read(rel):
    raw=(REPO/rel).read_bytes()
    original=subprocess.run(['git','show',f'{HEAD}:{rel}'],cwd=REPO,capture_output=True,check=True).stdout
    assert raw==original
    PINS.append({'path':str(REPO/rel),'sha256':hashlib.sha256(raw).hexdigest(),'matches_published_blob':True})
    return json.loads(raw)


def dot(a,b):return math.fsum(x*y for x,y in zip(a,b))


def qvalue(A,b,z):
    rows=[list(map(F,row)) for row in A]
    residual=[F(v)+sum((a*x for a,x in zip(row,z)),F()) for row,v in zip(rows,b)]
    return sum((x*x for x in residual),F())/2,[sum((row[j]*x for row,x in zip(rows,residual)),F()) for j in range(7)]


def linear(data,radius):
    center=[float.fromhex(x) for x in data['center_hex']]
    epochs=[float.fromhex(x) for x in data['baseline']['trial']['epochs']]
    domain=data['domain'];rows=[];limits=[]
    def add(row,limit):
        scale=max(1.,abs(limit),*(abs(x) for x in row));rows.append([x/scale for x in row]);limits.append(limit/scale)
    for i in (1,4):
        for sign in (-1.,1.):add([sign*D[i] if j==i else 0. for j in range(7)],math.pi/2-sign*center[i])
    for i,span in ((2,F(epochs[2])-F(epochs[0])),(5,F(epochs[4])-F(epochs[2]))):
        add([-D[i] if j==i else 0. for j in range(7)],center[i])
        add([D[i] if j==i else 0. for j in range(7)],float(span-F(center[i])))
    q=domain['mass_rate_kg_s']
    add([q*D[j] if j in (2,5) else 0. for j in range(7)],
        float(F(domain['initial_mass_kg'])-F(domain['dry_mass_kg'])-F(q)*(F(center[2])+F(center[5]))))
    common=max(1.,radius)
    for i in range(7):
        for sign in (1.,-1.):rows.append([sign/common if j==i else 0. for j in range(7)]);limits.append(radius/common)
    return rows,limits


def audit(data,record):
    p=record['proposal'];z=[float.fromhex(x) for x in p['offset_hex']];q=list(map(F,z))
    base=data['model']['baseline_scaled'];model=data['model'];initial=[math.hypot(*base[3*i:3*i+3]) for i in range(2)]
    checks={}
    for level in ('fine','coarse'):
        residual=[b+dot(row,z) for b,row in zip(base,model[level])]
        norms=[math.hypot(*residual[3*i:3*i+3]) for i in range(2)]
        checks[level+'_norm_words']=norms==p[level+'_norms']
        checks[level+'_reduction_words']=[a-b for a,b in zip(initial,norms)]==p[level+'_reductions']
    if record['method']=='E47':
        scales=[max(1.,x) for x in initial]
        A=[[v/scales[i//3] for v in row] for i,row in enumerate(model['fine'])]
        b=[v/scales[i//3] for i,v in enumerate(base)]
        objective,gradient=qvalue(A,b,q)
        rows,limits=linear(data,record['radius'])
        values=[sum((F(a)*x for a,x in zip(row,q)),F())-F(limit) for row,limit in zip(rows,limits)]
        derivatives=[list(map(F,row)) for row in rows]
        caps=[max(1.,initial[i]-max(5*model['noise'][i],4096*math.ulp(initial[i]))) for i in range(2)]
        for level in ('fine','coarse'):
            for block in range(2):
                idx=range(3*block,3*block+3)
                A=[[v/scales[block] for v in model[level][i]] for i in idx]
                b=[base[i]/scales[block] for i in idx]
                value,derivative=qvalue(A,b,q)
                values.append(value-F(caps[block]/scales[block])**2/2);derivatives.append(derivative)
        dual=list(map(F,[float.fromhex(x) for x in p['dual_multipliers_hex']]))
        stationarity=[gradient[j]+sum((v*row[j] for v,row in zip(dual,derivatives)),F()) for j in range(7)]
        complementarity=[-v*g for v,g in zip(dual,values)]
        support=sum((F(record['radius'])*abs(s)+s*x for s,x in zip(stationarity,q)),F())
        gap=sum(complementarity,F())+support
        certificate=p['certificate']
        checks.update({'exact_gap_fraction':[str(gap.numerator),str(gap.denominator)]==certificate['gap_fraction'],
            'exact_lower_rounding':float(objective-gap)==certificate['lower_bound'],
            'exact_objective_rounding':float(objective)==certificate['objective'],
            'exact_feasibility':all(x<=0 for x in values) and all(abs(x)<=F(record['radius']) for x in q),
            'nonnegative_dual':all(x>=0 for x in dual),
            'unchanged_gap_test':(0<=gap<=F(1e-7)*max(F(1),abs(objective)))==certificate['passed']})
    return {'method':record['method'],'radius':record['radius'],'checks':checks,'passed':all(checks.values())}


def main():
    data=read('docs/adr/experiments/0460/observed-e46.json')
    comparison=read('docs/adr/experiments/0460-qualification/cold-saved/comparison.json')
    assert PINS[0]['sha256']==comparison['input_sha256']=='88288ba6d7719e9d6db0c2e7c1e45521ed645328caf4de90c3325d7b8e4f6b63'
    records=[audit(data,r) for r in comparison['records']]
    output={'schema':'ariadna-independent-retained-e46-e47-comparison-arithmetic-audit-v1',
        'records':records,'passed':all(r['passed'] for r in records),'inputs':PINS,
        'physical_integrations':0,'project_imports':0,'claims_consumed':0,
        'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (OUT/'retained-original-comparison-independent-audit.json').write_text(json.dumps(output,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'passed':output['passed'],'failures':[r for r in records if not r['passed']]},indent=2))


if __name__=='__main__':main()

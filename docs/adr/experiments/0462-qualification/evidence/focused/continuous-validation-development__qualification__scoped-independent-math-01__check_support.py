"""Independent stdlib Fraction oracle for a computational scoped box extension."""
from fractions import Fraction as F
from importlib.abc import MetaPathFinder
import hashlib
import itertools
import json
from pathlib import Path
import random
import sys

class Guard(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'}:
            raise AssertionError('scientific import '+fullname)
sys.meta_path.insert(0, Guard())
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src'))
from space_nav.research_e47.optimization import _exact_certificate

rng = random.Random(470346)
axes = (3,4,6)
box = (F(0),F(0),F(0),F(1,8),F(1,8),F(0),F(1,8))
points = [tuple(F(value,32) for value in reduced) for reduced in itertools.product(range(-4,5), repeat=3)]

def qvalue(matrix, base, x):
    return sum((b+sum((a*v for a,v in zip(row,x)), F()))**2 for row,b in zip(matrix,base))/2

def qgrad(matrix, base, x):
    residual = [b+sum((a*v for a,v in zip(row,x)),F()) for row,b in zip(matrix,base)]
    return tuple(sum((row[j]*v for row,v in zip(matrix,residual)),F()) for j in range(3))

def embed(row):
    return tuple(float(row[axes.index(j)]) if j in axes else 0.0 for j in range(7))

def draw():
    return F(rng.randint(-8,8),8)

results=[]
for index in range(12):
    matrix=tuple(tuple(draw() for _ in range(3)) for _ in range(6))
    base=tuple(draw() for _ in range(6))
    linear=tuple(tuple(draw() for _ in range(3)) for _ in range(4))
    limits=tuple(F(1,4)+sum(abs(a)*F(1,8) for a in row) for row in linear)
    curved=tuple(tuple(draw() for _ in range(3)) for _ in range(3))
    curved_base=tuple(draw() for _ in range(3))
    cap=F(4)
    lam=tuple(F(rng.randint(0,8),8) for _ in range(5))
    z=points[rng.randrange(len(points))]
    fz=qvalue(matrix,base,z)
    gz=[sum((a*x for a,x in zip(row,z)),F())-b for row,b in zip(linear,limits)]
    gz.append(qvalue(curved,curved_base,z)-cap**2/2)
    grad=qgrad(matrix,base,z)
    cg=qgrad(curved,curved_base,z)
    station=tuple(grad[j]+sum((lam[k]*linear[k][j] for k in range(4)),F())+lam[4]*cg[j] for j in range(3))
    lag=fz+sum((v*g for v,g in zip(lam,gz)),F())
    independent_lower=lag-sum((F(1,8)*abs(g)+g*x for g,x in zip(station,z)),F())
    domain=[]
    for x in points:
        g=[sum((a*v for a,v in zip(row,x)),F())-b for row,b in zip(linear,limits)]
        g.append(qvalue(curved,curved_base,x)-cap**2/2)
        if all(value<=0 for value in g):
            fx=qvalue(matrix,base,x)
            assert fx>=independent_lower
            domain.append(fx)
    assert len(domain)==len(points)
    full_rows=[]
    for k,row in enumerate(linear):
        expanded=list(embed(row))
        expanded[k if k<3 else 5]=float(F(k+1,8))
        full_rows.append(tuple(expanded))
    problem={'scope':{'kind':'coordinate','axes':list(axes),'unmeasured_columns':'undefined','radius_cap_normalized':.125},
        'axes':axes,'radius':1.5,'box_halfwidths':tuple(float(v) for v in box),
        'objective_matrix':tuple(embed(row) for row in matrix),'objective_base':tuple(float(v) for v in base),
        'rows':tuple(full_rows),'limits':tuple(float(v) for v in limits),
        'constraints':[{'matrix':tuple(embed(row) for row in curved),
                        'base':tuple(float(v) for v in curved_base),'cap':float(cap)}]}
    certificate=_exact_certificate(problem,embed(z),tuple(float(v) for v in lam))
    numerator,denominator=certificate['gap_fraction']
    lower=fz-F(int(numerator),int(denominator))
    assert lower==independent_lower
    assert certificate['feasible'] is True
    assert certificate['full_seven_control_optimality_claim'] is False
    results.append({'case':index,'feasible_grid_points':len(domain),'independent_lower_fraction':[str(lower.numerator),str(lower.denominator)],
                    'minimum_grid_objective_fraction':[str(min(domain).numerator),str(min(domain).denominator)],
                    'lower_exactly_matches_reduced_oracle':True})
print(json.dumps({'schema':'ariadna-e47-independent-scoped-box-oracle-v1','passed':True,
    'cases':results,'total_feasible_grid_points':sum(value['feasible_grid_points'] for value in results),
    'undefined_axes_fixed_exactly': [0,1,2,5], 'active_halfwidth':'1/8', 'controller_global_radius':'3/2',
    'scope':'Independent exact Fraction reduced-dimension derivation and exhaustive feasible rational grid; finite check supports implementation, not a physical nonlinear bound.',
    'science_imports_blocked':['numpy','scipy','tudatpy','spiceypy'],'native_dispatches':0},sort_keys=True,indent=2))

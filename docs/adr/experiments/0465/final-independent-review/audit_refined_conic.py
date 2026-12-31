#!/usr/bin/env python3
"""Independent exact certificate verification, reading JSON without project imports.

A convex diagonal quadratic objective exceeds its tangent at any point. Add
nonnegative multiples of row inequalities and unit-ball norm support inequalities
to that tangent, then minimize the resulting affine function over the exact box.
This gives a rigorous constrained objective lower bound without stationarity or
complementarity assumptions. Primal cones are checked by exact squared norms
only after checking the cap is nonnegative. Supplied norm support vectors are
accepted only if their exact squared norm is at most one; no production
normalization routine is reproduced or trusted.
"""
import argparse
import decimal
import math
import hashlib
import json
import pathlib
import resource
import sys
import time
from fractions import Fraction as F


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def unpack(v):
    if isinstance(v, list) and len(v) == 2 and all(isinstance(a, str) for a in v):
        return F(int(v[0]), int(v[1]))
    if isinstance(v, list):
        return [unpack(a) for a in v]
    if isinstance(v, dict):
        return {k: unpack(a) for k, a in v.items()}
    return v


def pack(v):
    return [str(v.numerator), str(v.denominator)]


def dot(a, b):
    assert len(a) == len(b)
    return sum((x * y for x, y in zip(a, b)), F())


def proposals(v, path="$", seen=None):
    if seen is None:
        seen = set()
    if isinstance(v, dict):
        if isinstance(v.get("selection"), dict) and isinstance(v["selection"].get("stages"), list):
            key = hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()
            if key not in seen:
                seen.add(key)
                yield path, v
            return
        for k, a in v.items():
            yield from proposals(a, path + "." + k, seen)
    elif isinstance(v, list):
        for i, a in enumerate(v):
            yield from proposals(a, path + "[" + str(i) + "]", seen)


def proof(packed_problem, packed_x, packed_dual, saved):
    p, x, dual = unpack(packed_problem), unpack(packed_x), unpack(packed_dual)
    supports = unpack(saved["norm_supports"])
    n = p["dimension"]
    bounds, rows, limits, cones = p["bounds"], p["rows"], p["limits"], p["cones"]
    c, q = p["linear"], p["quadratic"]
    assert len(x) == len(bounds) == len(c) == len(q) == n
    assert len(rows) == len(limits) and all(len(r) == n for r in rows)
    assert all(len(b) == 2 and b[0] <= b[1] for b in bounds)
    assert len(dual) == len(rows) + len(cones) and len(supports) == len(cones)
    convex, nonnegative = all(a >= 0 for a in q), all(a >= 0 for a in dual)
    objective = dot(c, x) + sum((a * b * b / 2 for a, b in zip(q, x)), F())
    gradient = [a + b * v for a, b, v in zip(c, q, x)]
    constant, stat = objective - dot(gradient, x), list(gradient)
    violations = [max(lo - v, v - hi) for v, (lo, hi) in zip(x, bounds)]
    for row, limit, weight in zip(rows, limits, dual[:len(rows)]):
        violations.append(dot(row, x) - limit)
        constant -= weight * limit
        stat = [s + weight * a for s, a in zip(stat, row)]
    checks = []
    for cone, u, weight in zip(cones, supports, dual[len(rows):]):
        assert len(cone["slope"]) == n
        assert len(cone["base"]) == len(cone["matrix"]) == len(u)
        assert all(len(row) == n for row in cone["matrix"])
        y = [b + dot(row, x) for b, row in zip(cone["base"], cone["matrix"])]
        cap = cone["cap"] + dot(cone["slope"], x)
        checks.append({"cap_nonnegative": cap >= 0,
                       "squared_feasible": dot(y, y) <= cap * cap,
                       "dual_ball_feasible": dot(u, u) <= 1})
        constant += weight * (dot(u, cone["base"]) - cone["cap"])
        for j in range(n):
            stat[j] += weight * (sum((a * row[j] for a, row in zip(u, cone["matrix"])), F()) - cone["slope"][j])
    lower = constant + sum((min(lo * s, hi * s) for (lo, hi), s in zip(bounds, stat)), F())
    gap = objective - lower
    # The published implementation contract supplies a binary64 literal 1e-7.
    # Preserve its exact rational value; decimal 1/10000000 differs slightly.
    tolerance = F.from_float(1e-7) * max(F(1), abs(objective))
    feasible = all(v <= 0 for v in violations) and all(all(c.values()) for c in checks)
    passed = convex and nonnegative and feasible and 0 <= gap <= tolerance
    comparisons = {}
    for k, v in {"objective": objective, "lower_bound": lower, "gap": gap}.items():
        comparisons[k + "_fraction"] = unpack(saved[k + "_fraction"]) == v
        comparisons[k + "_float"] = saved[k] == float(v)
    comparisons.update({"method": saved["method"] == "exact-rational-lorentz-box-lower-bound-v1",
        "full_seven_control_optimality_claim": saved["full_seven_control_optimality_claim"] == all(b != [F(), F()] for b in bounds[:7]),
        "tolerance": saved["tolerance"] == float(tolerance),
        "stationarity_inf": saved["stationarity_inf"] == float(max(map(abs, stat), default=F())),
        "linear_box_violation": saved["linear_box_violation"] == float(max(F(), *violations)),
        "cone_checks": saved["cone_checks"] == checks,
        "feasible": saved["feasible"] == feasible, "passed": saved["passed"] == passed,
        "physical_accuracy_claim_false": saved["physical_accuracy_claim"] is False})
    return {"problem_kind": p["kind"], "block": p["block"], "dimension": n,
        "convex_objective": convex, "dual_multipliers_nonnegative": nonnegative,
        "valid_lower_bound": convex and nonnegative and all(c["dual_ball_feasible"] for c in checks),
        "primal_feasible": feasible, "certificate_passed": passed,
        "objective": pack(objective), "lower_bound": pack(lower), "gap": pack(gap),
        "gap_float": float(gap), "tolerance_float": float(tolerance),
        "cone_checks": checks, "receipt_comparisons": comparisons,
        "receipt_recomputed_exactly": all(comparisons.values())}


def enclosure(v):
    """Independent decimal sqrt followed by exact adjacent binary64 checks."""
    square=dot(v,v)
    if not square:return F(),F()
    with decimal.localcontext() as ctx:
        ctx.prec=100
        z=float((decimal.Decimal(square.numerator)/decimal.Decimal(square.denominator)).sqrt())
    while F(z)**2>square:z=math.nextafter(z,-math.inf)
    while F(math.nextafter(z,math.inf))**2<square:z=math.nextafter(z,math.inf)
    lo=F(z);hi=lo if lo*lo==square else F(math.nextafter(z,math.inf))
    assert lo*lo<=square<=hi*hi
    return lo,hi


def words(values):return [float(v).hex() for v in values]
def residual(c,x):return [b+dot(r,x) for b,r in zip(c['base'],c['matrix'])]


def radial_supports(p,x):
    result=[]
    for c in p['cones']:
        v=residual(c,x);h=math.hypot(*(float(a) for a in v))
        u=[F(float(a)/h) for a in v] if h else [F()]*len(v)
        if dot(u,u)>1:
            upper=enclosure(u)[1];u=[a/upper for a in u]
        assert dot(u,u)<=1
        result.append(u)
    return result


def objective(p,x):
    return dot(p['linear'],x)+sum((q*v*v/2 for q,v in zip(p['quadratic'],x)),F())


def lower_bound(p,x,weights,supports):
    grad=[c+q*v for c,q,v in zip(p['linear'],p['quadratic'],x)]
    constant=objective(p,x)-dot(grad,x);stat=list(grad);k=len(p['rows'])
    for row,limit,w in zip(p['rows'],p['limits'],weights[:k]):
        constant-=w*limit;stat=[a+w*b for a,b in zip(stat,row)]
    for c,u,w in zip(p['cones'],supports,weights[k:]):
        constant+=w*(dot(u,c['base'])-c['cap'])
        stat=[a+w*(sum((v*r[j] for v,r in zip(u,c['matrix'])),F())-c['slope'][j]) for j,a in enumerate(stat)]
    return constant+sum((min(a*lo,a*hi) for a,(lo,hi) in zip(stat,p['bounds'])),F())


def dual_ledger(p,candidate):
    """Check every raw dual return and its deterministic exact-gap selection."""
    x=candidate['point'];supports=radial_supports(p,x)
    assert candidate['certificate']['norm_supports']==supports
    rows=list(p['rows'])+[[sum((u*r[j] for u,r in zip(v,c['matrix'])),F())-c['slope'][j]
        for j in range(p['dimension'])] for c,v in zip(p['cones'],supports)]
    scales=[max(math.hypot(*(float(a) for a in r)),math.ulp(1.0)) for r in rows]
    chosen=[F()]*len(rows);best=objective(p,x)-lower_bound(p,x,chosen,supports)
    returns=candidate['dual_returns']
    for index,row in enumerate(returns):
        if row['method']=='active-nnls':
            assert index==0 and row['status'] in ('returned','numerical-refusal')
            if row['status']=='returned':
                assert set(row)=={'method','status','residual','multipliers_hex'}
                assert type(row['residual']) in (float,int) and math.isfinite(row['residual']) and row['residual']>=0
            else:assert set(row)=={'method','status','message'} and type(row['message']) is str
        else:
            assert row['method']=='conic-support-box-linear-program' and index==len(returns)-1
            fields={'method','status','success','message','nit'}
            if 'raw_x_hex' in row:fields|={'raw_x_hex','multipliers_hex'}
            assert set(row)==fields and type(row['status']) is int and type(row['success']) is bool
            assert type(row['message']) is str and type(row['nit']) is int and row['nit']>=0
        if 'multipliers_hex' not in row:continue
        values=[float.fromhex(v) for v in row['multipliers_hex']]
        assert len(values)==len(rows) and all(math.isfinite(v) and v>=0 for v in values)
        if row['method']=='conic-support-box-linear-program':
            raw=[float.fromhex(v) for v in row['raw_x_hex']]
            assert len(raw)==len(rows)+p['dimension'] and all(math.isfinite(v) for v in raw)
            assert words(max(0.,v/s) for v,s in zip(raw,scales))==row['multipliers_hex']
        weights=list(map(F,values));gap=objective(p,x)-lower_bound(p,x,weights,supports)
        if gap<best:chosen,best=weights,gap
    assert chosen==candidate['dual_multipliers']
    return len(returns)


def float_values(p,x):
    value=math.fsum(float(c)*v+float(q)*v*v/2 for c,q,v in zip(p['linear'],p['quadratic'],x))
    gradient=[float(c)+float(q)*v for c,q,v in zip(p['linear'],p['quadratic'],x)]
    values=[math.fsum(float(a)*v for a,v in zip(row,x))-float(b) for row,b in zip(p['rows'],p['limits'])]
    for c in p['cones']:
        y=[float(b)+math.fsum(float(a)*v for a,v in zip(row,x)) for b,row in zip(c['base'],c['matrix'])]
        values.append(math.hypot(*y)-(float(c['cap'])+math.fsum(float(a)*v for a,v in zip(c['slope'],x))))
    assert all(math.isfinite(v) for v in [value,*gradient,*values])
    return value,gradient,values


def raw_ledger(p,attempt,seed,interior,widths):
    t=list(map(float,widths))+[1.]*(p['dimension']-7)
    safe=[float(a)/b if b else 0. for a,b in zip(seed,t)];batch=64;refusal=None
    def raw(q):return [a*b for a,b in zip(t,q)]
    for index,r in enumerate(attempt['solver_returns']):
        assert set(r)=={'stage','coordinate_hex','finite','status','success','message','nit','nfev','njev','maxiter','raw_fun_hex','raw_jac_hex','interior_hex'}
        assert r['stage']==p['kind'] and r['interior_hex']==words(interior)
        assert type(r['status']) is int and type(r['success']) is bool and type(r['finite']) is bool
        assert type(r['message']) is str and type(r['maxiter']) is int and r['maxiter']==batch
        assert all(type(r[k]) is int and r[k]>=0 for k in ('nit','nfev','njev'))
        q=[float.fromhex(v) for v in r['coordinate_hex']];j=[float.fromhex(v) for v in r['raw_jac_hex']];f=float.fromhex(r['raw_fun_hex'])
        finite=len(q)==len(j)==p['dimension'] and all(math.isfinite(v) for v in [*q,*j,f])
        assert r['finite']==finite
        if not finite:
            assert index==len(attempt['solver_returns'])-1;refusal='solver-nonfinite-or-malformed';break
        try:new,g,new_g=float_values(p,raw(q))
        except (ValueError,OverflowError):
            assert index==len(attempt['solver_returns'])-1;refusal='solver-affine-overflow';break
        assert f.hex()==new.hex() and words(j)==words(a*b for a,b in zip(g,t))
        old,_,old_g=float_values(p,raw(safe));ov,nv=max(0.,*old_g),max(0.,*new_g)
        vu=32*math.ulp(max(1.,abs(ov),abs(nv)));fu=32*math.ulp(max(1.,abs(old),abs(new)))
        progress=words(safe)!=words(q) and (ov-nv>vu or (nv<=ov and old-new>fu))
        assert (r['status']==9 and progress)==(index<len(attempt['solver_returns'])-1)
        safe=q;batch*=2
    assert attempt['solver_returns'] and attempt['numerical_refusal']==refusal
    z=[F(max(-float(w),min(float(w),float(w)*q))) for w,q in zip(widths,safe)]
    seed_q=[float(a)/b if b else 0. for a,b in zip(seed,t)]
    seed_z=[F(max(-float(w),min(float(w),float(w)*q))) for w,q in zip(widths,seed_q)]
    candidates=attempt['candidate_proofs'];assert candidates[0]['source']=='solver-return' and candidates[0]['point'][:7]==z
    assert 1<=len(candidates)<=2
    if len(candidates)==2:
        assert candidates[1]['source']=='stage-seed' and candidates[1]['point'][:7]==seed_z
        assert not candidates[0]['certificate']['passed'] and refusal is None and candidates[0]['point']!=candidates[1]['point']
    elif not candidates[0]['certificate']['passed'] and refusal is None:
        assert candidates[0]['point'][:7]==seed_z
    chosen=next((c for c in candidates if c['certificate']['passed']),candidates[0])
    for k in ('point','dual_returns','dual_multipliers','certificate'):assert attempt[k]==chosen[k]
    return len(attempt['solver_returns'])


def merit(p,c):
    x=c['point'];v=[max(F(),lo-a,a-hi) for a,(lo,hi) in zip(x,p['bounds'])]
    v += [max(F(),dot(r,x)-b) for r,b in zip(p['rows'],p['limits'])]
    v += [max(F(),enclosure(residual(cn,x))[1]-cn['cap']-dot(cn['slope'],x)) for cn in p['cones']]
    return max(F(),c['certificate']['gap_fraction'])+(1+sum(c['dual_multipliers'],F()))*max(v,default=F())


def next_guard(p,c,interior):
    x=c['point'];out=list(interior)
    if not c['certificate']['feasible']:
        for i,cn in enumerate(p['cones']):
            violation=enclosure(residual(cn,x))[1]-cn['cap']-dot(cn['slope'],x)
            if violation>0:out[i]=max(interior[i]*2,interior[i]+2*float(violation))
    else:
        share=F(c['certificate']['tolerance'])/(4*len(p['cones']))
        for i,w in enumerate(c['dual_multipliers'][len(p['rows']):]):
            if w:out[i]=min(interior[i],float(share/w))
    return out if all(math.isfinite(v) and v>=0 for v in out) and out!=interior else None


def audit(path, value):
    stages=[];u=unpack(value);widths=[hi for lo,hi in u['selection']['stages'][0]['problem']['bounds'][:7]]
    seed=[F()]*8;flat=[]
    for i,(s,packed_s) in enumerate(zip(u['selection']['stages'],value['selection']['stages'])):
        p=s['problem'];interior=[min(1e-12,32*math.ulp(max(1.,abs(float(c['cap']+dot(c['slope'],seed)))))) for c in p['cones']]
        assert s['refinement']=='certificate-driven-conic-interior-v1' and s['attempts']
        checked_attempts=[];seen=set();previous=None
        for j,(a,packed_a) in enumerate(zip(s['attempts'],packed_s['attempts'])):
            assert set(a)=={'problem','point','candidate_proofs','solver_returns','dual_returns','dual_multipliers','certificate','numerical_refusal'}
            assert a['problem']==p
            raw_count=raw_ledger(p,a,seed,interior,widths)
            main=proof(packed_a['problem'],packed_a['point'],packed_a['dual_multipliers'],packed_a['certificate'])
            candidates=[];dual_count=0
            for c,packed_c in zip(a['candidate_proofs'],packed_a['candidate_proofs']):
                assert set(c)=={'source','point','dual_returns','dual_multipliers','certificate'}
                dual_count+=dual_ledger(p,c)
                q=proof(packed_a['problem'],packed_c['point'],packed_c['dual_multipliers'],packed_c['certificate'])
                q['source']=c['source'];candidates.append(q)
            assert main['receipt_recomputed_exactly'] and all(c['receipt_recomputed_exactly'] for c in candidates)
            end=a['certificate']['passed'] or a['numerical_refusal'] is not None
            pick=min(a['candidate_proofs'],key=lambda c:merit(p,c));m=merit(p,pick)
            proposed=None;reason='passed' if a['certificate']['passed'] else ('numerical-refusal' if a['numerical_refusal'] else None)
            if not end:
                if previous is not None and m>=previous:reason='merit-stagnation';end=True
                else:
                    previous=m;proposed=next_guard(p,pick,interior)
                    if proposed is None:reason='unchanged-or-nonfinite-guard';end=True
                    elif tuple(words(proposed)) in seen:reason='repeated-guard';end=True
            assert end==(j==len(s['attempts'])-1)
            checked_attempts.append({'index':j,'interior_hex':words(interior),'main':main,'candidate_proofs':candidates,
                'merit':pack(m),'exit_reason':reason,'raw_solver_returns':raw_count,'raw_dual_returns':dual_count,'all_bindings_verified':True})
            if not end:
                seen.add(tuple(words(interior)));interior=proposed
        for k in ('problem','point','candidate_proofs','dual_returns','dual_multipliers','certificate','numerical_refusal'):
            assert s[k]==s['attempts'][-1][k]
        assert s['solver_returns']==[r for a in s['attempts'] for r in a['solver_returns']]
        flat+=s['solver_returns']
        main=checked_attempts[-1]['main'];candidates=checked_attempts[-1]['candidate_proofs']
        stages.append({'index':i,'main':main,'candidate_proofs':candidates,'attempts':checked_attempts,
            'numerical_refusal':s['numerical_refusal'],'solver_returns':len(s['solver_returns']),
            'unsuccessful_solver_returns':sum(not r['success'] for r in s['solver_returns']),
            'verified':True})
        if p['kind'] in ('regret','position-polish','velocity-polish'):seed=s['point'][:7]+[F()]
    assert u['solver_returns']==flat and u['solver_calls']==sum(r['nfev'] for r in flat)
    assert u['solver_iterations']==sum(r['nit'] for r in flat)
    assert u['solver_status']==flat[-1]['status'] and u['solver_success']==flat[-1]['success']
    assert u['certificate']==u['selection']['stages'][-1]['certificate']
    allpass=all(s['main']['certificate_passed'] for s in stages)
    assert not u['admitted'] or (len(stages)==5 and allpass and u['physical_validation'] is False)
    return {'json_path':path,'objective_kind':value.get('objective_kind'),'radius':value.get('radius'),
        'admitted':value.get('admitted'),'action':value.get('action'),'reason':value.get('reason'),
        'all_stage_receipts_recomputed_exactly':True,'ordered_raw_ledgers_bound':True,
        'all_stage_certificates_pass':allpass,'admitted_implies_all_stage_certificates':not value.get('admitted',False) or allpass,'stages':stages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", action="append", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists(), "Preserve prior receipts"
    wall, cpu = time.monotonic(), time.process_time()
    inputs = [{"path": str(p.resolve()), "sha256": sha(p),
               "proposals": [audit(trail, value) for trail, value in proposals(json.loads(p.read_text()))]}
              for p in args.input]
    found = [p for item in inputs for p in item["proposals"]]
    result = {"schema": "independent-exact-conic-certificate-audit-v1",
        "scope": "Serialized affine/quadratic conic programs only; no physical accuracy or nonlinear guarantee.",
        "driver": {"path": str(pathlib.Path(__file__).resolve()), "sha256": sha(pathlib.Path(__file__))},
        "no_project_or_third_party_imports": not any(k.split('.')[0] in {
            "numpy", "scipy", "space_nav", "moon_to_mars", "tudatpy", "spiceypy"} for k in sys.modules),
        "inputs": inputs, "summary": {"proposal_count": len(found),
            "stage_count": sum(len(p["stages"]) for p in found),
            "candidate_proof_count": sum(len(a["candidate_proofs"]) for p in found for s in p["stages"] for a in s["attempts"]),
            "attempt_count": sum(len(s["attempts"]) for p in found for s in p["stages"]),
            "raw_solver_return_count": sum(s["solver_returns"] for p in found for s in p["stages"]),
            "raw_dual_return_count": sum(a["raw_dual_returns"] for p in found for s in p["stages"] for a in s["attempts"]),
            "passing_proposals": sum(p["all_stage_certificates_pass"] for p in found),
            "all_receipts_recomputed_exactly": bool(found) and all(p["all_stage_receipts_recomputed_exactly"] for p in found),
            "all_admitted_have_passing_stage_certificates": all(p["admitted_implies_all_stage_certificates"] for p in found)},
        "resources": {"wall_s": time.monotonic() - wall, "cpu_s": time.process_time() - cpu,
            "maximum_rss_native": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}}
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result["summary"], sort_keys=True))
    assert result["summary"]["all_receipts_recomputed_exactly"]
    assert result["summary"]["all_admitted_have_passing_stage_certificates"]
    assert result["no_project_or_third_party_imports"]


if __name__ == "__main__":
    main()

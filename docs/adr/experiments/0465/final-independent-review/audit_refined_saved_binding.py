#!/usr/bin/env python3
"""Independent stdlib saved-input binding for the conic programs, without solves.

Reconstruct original signed observation matrices, endpoint column uncertainty,
physical domain rows, original progress caps, scoped/full trust boxes and every
endpoint/regret/ordered-polish cone. Exact conic proof arithmetic is separately
checked by audit_new_conic.py. Neither checker bounds nonlinear response.
"""
import argparse, decimal, hashlib, json, math, pathlib, resource, sys, time
from fractions import Fraction as F

ROOT=pathlib.Path('/Users/agrudin/ariadna/e47-implementation-20261229')
WORK=ROOT/'pareto-numerical-repair-01'
SAVED=[(ROOT/'scoped-numerical-ci-integration-01/actual-seed-assembly-02/accepted-e47-seed.json',
        'e136e60df326ec6342a4a52335c5e1b837aba7ddd0cd211ca515845cede176e1'),
       (pathlib.Path('/Users/agrudin/dev/my/ariadna/docs/adr/experiments/0460/observed-e46.json'),
        '88288ba6d7719e9d6db0c2e7c1e45521ed645328caf4de90c3325d7b8e4f6b63')]
G=(10.,.0001)
SUPPORT={'left':(0,1,2,5),'right':(2,3,4,5,6)}
D=(math.radians(1),math.radians(1),10.,math.radians(1),math.radians(1),10.,math.radians(1))

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def unpack(v):
    if isinstance(v,list) and len(v)==2 and all(isinstance(a,str)for a in v): return F(int(v[0]),int(v[1]))
    if isinstance(v,list): return [unpack(a)for a in v]
    if isinstance(v,dict): return {k:unpack(a)for k,a in v.items()}
    return v
def pack(v):
    if isinstance(v,F): return [str(v.numerator),str(v.denominator)]
    if isinstance(v,(list,tuple)): return [pack(a)for a in v]
    if isinstance(v,dict): return {k:pack(a)for k,a in v.items()}
    return v
def dot(a,b):
    assert len(a)==len(b)
    return sum((x*y for x,y in zip(a,b)),F())
def norm(v):
    q=dot(v,v)
    if q==0:return [F(),F()]
    with decimal.localcontext()as ctx:
        ctx.prec=100
        x=float((decimal.Decimal(q.numerator)/decimal.Decimal(q.denominator)).sqrt())
    while F(x)**2>q:x=math.nextafter(x,-math.inf)
    while F(math.nextafter(x,math.inf))**2<q:x=math.nextafter(x,math.inf)
    lo=F(x);hi=lo if lo*lo==q else F(math.nextafter(x,math.inf))
    assert lo*lo<=q<=hi*hi
    return [lo,hi]
def scaled(row):
    words=row['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex']
    return [float.fromhex(v)/G[i//3]for i,v in enumerate(words[:6])]

def reference(data):
    m=data['model'];inputs=m['inputs'];scoped='scope'in m
    axes=m['scope']['axes']if scoped else list(range(7))
    rows,widths=inputs['rows'],m['widths'];offsets=inputs.get('represented_offsets')
    assert len(rows)==1+4*len(axes)
    matrices,uncertainties,enoise={},{},{}
    for side,support in SUPPORT.items():
        state=[float.fromhex(v)for v in rows[0][side+'_state_hex'][:6]]
        noise=[max(m['noise'][b],inputs['profile_anchor'][side+'_profile_spread'][unit]/G[b],
                   math.hypot(*(2*math.ulp(v)for v in state[3*b:3*b+3]))/G[b])
               for b,unit in enumerate(('position_m','speed_m_s'))]
        levels={}
        for level,name in enumerate(('coarse','fine')):
            a=[[0.]*7 for _ in range(6)]
            for k,axis in enumerate(axes):
                plus=1+4*k+2*level
                first,second=([float.fromhex(v)for v in rows[j][side+'_state_hex'][:6]]for j in(plus,plus+1))
                span=offsets[plus][axis]-offsets[plus+1][axis]if scoped else 2*widths[level]
                for i in range(6):a[i][axis]=((first[i]-second[i])/G[i//3])/span
            levels[name]=a
        u=[[None,None]for _ in range(7)]if scoped else [[0.,0.]for _ in range(7)]
        for k,axis in enumerate(axes):
            half=(offsets[3+4*k][axis]-offsets[4+4*k][axis])/2 if scoped else widths[1]
            for b in range(2):
                fine,coarse=([levels[level][i][axis]for i in range(3*b,3*b+3)]for level in('fine','coarse'))
                rounding=4096*math.ulp(max(1.,*(abs(v)for v in fine+coarse)))
                u[axis][b]=math.hypot(*(a-b for a,b in zip(fine,coarse)))+(math.sqrt(2)*noise[b]/half+rounding)
        matrices[side]={name:[[v if axis in support else 0. for axis,v in enumerate(row)]for row in a]
                        for name,a in levels.items()}
        uncertainties[side],enoise[side]=u,noise
    if scoped:
        assert uncertainties==m['reference']['column_uncertainty']
        assert enoise==m['reference']['endpoint_noise']
        assert matrices==m['endpoint_response']
        for level in('fine','coarse'):
            assert [[a-b for a,b in zip(left,right)]for left,right in
                    zip(matrices['left'][level],matrices['right'][level])]==m[level]
    else:
        # Legacy residual secants scale signed residuals first; endpoint
        # reference derivatives have a separate specified rounding sequence.
        for level,name in enumerate(('coarse','fine')):
            assert [[(scaled(rows[1+4*j+2*level])[i]-scaled(rows[2+4*j+2*level])[i])/(2*widths[level])
                     for j in range(7)]for i in range(6)]==m[name]
    assert m['baseline_scaled']==scaled(data['baseline'])
    return uncertainties

def domain(data,radius):
    d=data['domain'];center=[float.fromhex(v)for v in data['center_hex']]
    epochs=[float.fromhex(v)for v in data['baseline']['trial']['epochs']]
    assert d['center_hex']==data['center_hex']and d['epochs_tdb_s_hex']==data['baseline']['trial']['epochs']
    assert d['initial_mass_kg']==float.fromhex(data['base']['seed']['initial_mass_kg_hex'])
    assert d['dry_mass_kg']==float.fromhex(data['base']['seed']['dry_mass_kg_hex'])
    assert d['mass_rate_kg_s']==float.fromhex(data['base']['mass_rate'])
    rows,limits=[],[]
    def add(a,b):
        s=max(1.,abs(b),*(abs(v)for v in a));rows.append([F(v/s)for v in a]);limits.append(F(b/s))
    for axis in(1,4):
        for sign in(-1.,1.):add([sign*D[axis]if i==axis else 0. for i in range(7)],math.pi/2-sign*center[axis])
    for axis,span in((2,F(epochs[2])-F(epochs[0])),(5,F(epochs[4])-F(epochs[2]))):
        add([-D[axis]if i==axis else 0. for i in range(7)],center[axis])
        add([D[axis]if i==axis else 0. for i in range(7)],float(span-F(center[axis])))
    rate=d['mass_rate_kg_s'];remaining=F(d['initial_mass_kg'])-F(d['dry_mass_kg'])-F(rate)*(F(center[2])+F(center[5]))
    add([rate*D[i]if i in(2,5)else 0. for i in range(7)],float(remaining))
    common=max(1.,radius)
    for axis in range(7):
        for sign in(1.,-1.):
            rows.append([F(sign/common if i==axis else 0.)for i in range(7)]);limits.append(F(radius/common))
    return rows,limits

def check(data,u,proposal):
    m=data['model'];radius=proposal['radius'];scoped='scope'in m
    axes=m['scope']['axes']if scoped else list(range(7))
    active=min(radius,m['scope']['radius_cap_normalized'])if scoped else radius
    widths=[F(active)if j in axes else F()for j in range(7)]
    assert not scoped or(active<=.125 and axes==[3,4,6])
    rows,limits=domain(data,active);baseline=scaled(data['baseline'])
    initial=[math.hypot(*baseline[3*b:3*b+3])for b in range(2)]
    closed=[data['baseline']['residual'][unit]<=G[b]for b,unit in enumerate(('position_m','speed_m_s'))]
    assert closed==[False,False]
    scales=[F(max(1.,v))for v in initial]
    caps=[F(max(1.,initial[b]-max(5*m['noise'][b],4096*math.ulp(initial[b]))))for b in range(2)]
    base=list(map(F,baseline));a={key:[list(map(F,row))for row in m[key]]for key in('fine','coarse')}
    envelope=[sum((widths[j]*F(u[side][j][b])for side,support in SUPPORT.items()for j in axes if j in support),F())for b in range(2)]
    basebounds=[norm(base[3*b:3*b+3])for b in range(2)]
    movement=[sum((widths[j]*max(norm([a[level][i][j]for i in range(3*b,3*b+3)])[1]for level in a)
                   for j in range(7)),F())for b in range(2)]
    s=unpack(proposal['selection'])
    assert s['empirical_box_envelope']==envelope and s['baseline_norm_enclosures']==basebounds and s['movement_bounds']==movement
    assert proposal['response_scope']==m.get('scope')
    def upper(z,b):return max(norm([base[i]+dot(a[level][i],z)for i in range(3*b,3*b+3)])[1]for level in a)+envelope[b]
    def gainscale(b):
        x=F(1)
        while x<movement[b]:x*=2
        while x/2>=movement[b]:x/=2
        return x
    def cone(b,level,target,slope,scale):
        return {'base':[v/scale for v in base[3*b:3*b+3]],
                'matrix':[[v/scale for v in row]+[F()]for row in a[level][3*b:3*b+3]],
                'cap':(target-envelope[b])/scale,'slope':[F()]*7+[slope/scale],'label':level+'-'+str(b)}
    endpoints,targets,results=[],None,[]
    order=['endpoint-0','endpoint-1','regret','position-polish','velocity-polish']
    for index,stage in enumerate(s['stages']):
        p=stage['problem'];kind=order[index];block=None if kind=='regret'else(1 if kind in('endpoint-1','velocity-polish')else 0)
        assert p['kind']==kind and p['block']==block and p['dimension']==8
        assert p['bounds']==[[-w,w]for w in widths]+[[F(),F(1)]]
        expected=[cone(b,level,caps[b],F(),scales[b])for level in('fine','coarse')for b in range(2)]
        if kind=='regret':
            expected +=[cone(b,level,endpoints[b]['upper'],endpoints[b]['gain'],endpoints[b]['gain'])
                        for level in('fine','coarse')for b in range(2)]
            assert p['gain_scale']is None
        else:
            scale=gainscale(block);assert p['gain_scale']==scale
            expected +=[cone(block,level,basebounds[block][0],-scale,scale)for level in('fine','coarse')]
        if targets is not None:expected +=[cone(b,level,targets[b],F(),scales[b])for level in('fine','coarse')for b in range(2)]
        assert p['cones']==expected
        variable=[c for c in expected if any(c['slope'])]
        assert p['rows']==[r+[F()]for r in rows]+[[-v for v in c['slope']]for c in variable]
        assert p['limits']==limits+[c['cap']for c in variable]
        for attempt in stage['attempts']:
            assert attempt['problem']==p
            for proof in attempt['candidate_proofs']:
                point=proof['point']
                if kind=='regret':
                    assert point[-1]==max(F(),*[(upper(point[:7],b)-endpoints[b]['upper'])/endpoints[b]['gain']for b in range(2)])
                else:assert point[-1]==(basebounds[block][0]-upper(point[:7],block))/p['gain_scale']
        assert p['linear']==[F()]*7+[F(1 if kind=='regret'else -1)]and p['quadratic']==[F()]*8
        point=stage['point']
        if kind=='regret':
            tau=point[-1];assert tau==max(F(),*[(upper(point[:7],b)-endpoints[b]['upper'])/endpoints[b]['gain']for b in range(2)])
            targets=[e['upper']+tau*e['gain']for e in endpoints]
        else:assert point[-1]==(basebounds[block][0]-upper(point[:7],block))/p['gain_scale']
        if index<2 and stage['certificate']['passed']and stage['numerical_refusal']is None:
            hi=upper(point[:7],block)
            item={'upper':hi,'gain':basebounds[block][0]-hi,
                  'lower':max(F(),basebounds[block][0]+p['gain_scale']*unpack(stage['certificate']['lower_bound_fraction']))}
            assert item['gain']>0 and item['lower']<=item['upper'];endpoints.append(item)
        if index>=3:targets=[min(targets[b],upper(point[:7],b))for b in range(2)]
        results.append({'kind':kind,'all_operands_bound_to_saved_input':True,'core_cap_count':4,'additional_cones':len(expected)-4,'implied_cap_rows':len(variable),'attempt_count':len(stage['attempts']),'candidate_proof_count':sum(len(a['candidate_proofs'])for a in stage['attempts'])})
    assert s['endpoints']==endpoints
    assert s['endpoint_regret_uncertainty_upper']==max(((e['upper']-e['lower'])/e['gain']for e in endpoints),default=F())
    assert proposal['offset_hex']==[float(v).hex()for v in s['stages'][-1]['point'][:7]]
    assert proposal['original_offset_hex']==proposal['offset_hex']
    if len(results)>=3 and s['stages'][2]['certificate']['passed']:
        regret=s['stages'][2];tau=regret['point'][-1];lower=unpack(regret['certificate']['lower_bound_fraction'])
        z=s['stages'][-1]['point'][:7]
        final=max((upper(z,b)-endpoints[b]['upper'])/endpoints[b]['gain']for b in range(2))
        assert s['compromise']=={'tau_feasible_upper':tau,'tau_optimum_lower':lower,'derived_velocity_gain_floor':(1-tau)*endpoints[1]['gain'],'final_regret_upper':final,'selection_regret_loss_upper':max(F(),final-lower)}
    else:assert s['compromise']is None
    return {'radius':radius,'scoped':scoped,'axes':axes,'active_radius':active,'baseline_closed_blocks':closed,
            'empirical_box_envelope_gate_units':pack(envelope),'original_progress_caps_gate_units':pack(caps),
            'undefined_complement_fixed_in_box':scoped,'stage_count':len(results),'stages':results,'all_checks_passed':True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scoped-proposal',type=pathlib.Path,default=WORK/'final-scoped-proposal-01.json')
    p.add_argument('--e46-comparison',type=pathlib.Path,default=WORK/'final-historical-01.json')
    p.add_argument('--output',type=pathlib.Path,required=True);args=p.parse_args();assert not args.output.exists()
    wall,cpu=time.monotonic(),time.process_time();data=[]
    for path,digest in SAVED:
        assert sha(path)==digest
        raw=json.loads(path.read_text());data.append((raw,reference(raw)))
    scoped=json.loads(args.scoped_proposal.read_text());assert scoped['input_sha256']==SAVED[0][1]
    cases=[check(*data[0],scoped['proposal'])]
    comparison=json.loads(args.e46_comparison.read_text());assert comparison['input']['sha256']==SAVED[1][1]
    for row in comparison['records']:
        if row['method']=='new-E47-default':cases.append(check(*data[1],row['proposal']))
    result={'schema':'independent-saved-finite-model-conic-semantic-binding-v1',
            'scope':'Saved finite affine response, original progress/domain/trust and empirical uncertainty. Cross terms and nonlinear physics remain unbounded.',
            'inputs':[{'path':str(path),'sha256':digest}for path,digest in SAVED]+[
                {'path':str(path.resolve()),'sha256':sha(path)}for path in(args.scoped_proposal,args.e46_comparison)],
            'driver_sha256':sha(pathlib.Path(__file__)),'cases':cases,'case_count':len(cases),
            'stage_count':sum(c['stage_count']for c in cases),'all_checks_passed':all(c['all_checks_passed']for c in cases),
            'no_project_or_third_party_imports':not any(k.split('.')[0]in{'numpy','scipy','space_nav','moon_to_mars','tudatpy','spiceypy'}for k in sys.modules),
            'resources':{'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu,'maximum_rss_native':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}}
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result[k]for k in('case_count','stage_count','all_checks_passed','no_project_or_third_party_imports')}))
    assert result['no_project_or_third_party_imports']
if __name__=='__main__':main()

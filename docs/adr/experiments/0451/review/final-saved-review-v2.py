"""Independent stdlib saved-data comparisons; never imports maintained science/auditors."""
import gzip, hashlib, json, math, struct, subprocess
from fractions import Fraction as F
from pathlib import Path
R=Path('/private/tmp/ariadna-e44-retained-3unsf6af'); run=R/'run'; repo=Path('/Users/agrudin/dev/my/ariadna')
read=lambda p: json.loads(p.read_bytes())
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
compact=lambda v: json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
digest=lambda v: hashlib.sha256(compact(v)).hexdigest()
vec=lambda words: [float.fromhex(v) for v in words]
frac=lambda word:F(float.fromhex(word))
def split(v):
    assert v['status']=='exact' and v['type']=='tudatpy.kernel.astro.time_representation.Time'
    assert type(v['full_periods']) is int
    p=v['full_periods']; s=float.fromhex(v['seconds_into_period_hex']); assert math.isfinite(s)
    rt=v['roundtrip']; assert rt['equal']=={'type':'builtins.bool','status':'value','value':True}
    assert rt['zero_native_equal']==rt['equal'] and float.fromhex(rt['zero_projected']['hex'])==0
    return p,s

def total(v):
    h,s=split(v); return F(h*3600)+F(s)

def same(a,b): return split(a)==split(b)

def norm(h,s):
    # Pinned modulo: floor rounded quotient, then rounded remainder. Inputs here
    # use a quotient of -1, 0 or +1, whose product with 3600 is exact.
    if s<0 or s>=3600:
        q=math.floor(float(F(s)/3600)); s=float(F(s)-q*3600); h+=q
    return h,s

def source(target,previous):
    h,s=split(target); k,p=split(previous)
    internal=norm(h-k,float(F(s)-F(p)))
    scalar=float(F(internal[0]*3600)+F(internal[1]))
    step=norm(0,scalar)
    added=norm(k+step[0],float(F(p)+F(step[1])))
    copied=norm(*added)
    return internal,scalar,step,added,copied

def native_matches(v,pair): assert split(v)==pair

def check_model(m,pair):
    assert m['full_periods']==pair[0] and m['seconds_into_period_hex']==pair[1].hex()
    assert F(m['total_s_rational'])==F(pair[0]*3600)+F(pair[1])

request=read(run/'request.json'); process=read(run/'process.json'); base=read(run/'base.json')
q=read(run/'qualification.json'); saved=read(R/'saved.json'); plan={k:v for k,v in saved.items() if k not in ('compatibility','design_sha256')}
assert hashlib.sha256((json.dumps(plan,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii')).hexdigest()==request['plan_sha256']==q['plan_sha256']
assert request['qualified_head']=='238e52338bbcebedbbe14864c9e1595b4ed0935b'
assert sha(run/'qualification.json')==request['qualification_sha256']=='c33a1904efc14dbe060de83678040a8ad159400986cd932ea01d9fdd9f3fba21'
assert (run/'qualification.json').read_bytes()==subprocess.check_output(['git','-C',str(repo),'show',request['qualified_head']+':'+request['qualification_path']])
assert q['inputs']=={k:base['manifest'][k] for k in ('runtime','sources')}
assert all(sha(repo/p)==h for p,h in q['inputs']['sources'].items())
actual={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and p!=run/'process.json'}
assert process['status']=='returned' and actual==process['digests']
assert process['retained_bytes']==sum((run/p).stat().st_size for p in actual)
assert read(R/'run-process-outer.json')['exit_code']==read(R/'audit-process-outer.json')['exit_code']==0
assert (R/'audit.stdout').read_bytes()==b'science-imports:0\n' and (R/'audit.stderr').read_bytes()==b''
result=read(run/'result.json'); audited=read(R/'run-audit.json')
assert result['complete'] is True and result['attempted_arcs']==50
assert audited['artifact_valid'] is audited['capture_complete'] is audited['complete'] is True
assert audited['outcome']=='checkpoint-profiles-confirmed'
for obj in (result,audited): assert obj['target_closure'] is obj['physical_validation'] is False
assert audited['direct_internal_observation'] is False
assert result['ephemeris_query_count'] is None and result['ephemeris_query_count_status']=='unavailable'
designpath=repo/'docs/adr/experiments/0450-exact-hour-coast-design.json'; design=read(designpath)
assert sha(designpath)==saved['design_sha256']==q['design_sha256']
assert all(sha(repo/p)==h for p,h in design['retained_inputs_sha256'].items())
segments=saved['segments']; assert len(segments)==25
prefixkeys=('name','settings','entry','attempted','complete','native_epochs','end','origin','checks','history','last_admissible','first_rejected','termination_samples')
oldburn=json.loads(gzip.decompress((repo/'docs/adr/experiments/0449/run/flight/arc-0.json.gz').read_bytes()))
summary={'qualification_sha256':request['qualification_sha256'],'qualified_head':request['qualified_head'],'run_process_sha256':sha(run/'process.json'),'root_result_sha256':sha(run/'result.json'),'audit_sha256':sha(R/'run-audit.json'),'sealed_files_excluding_process':len(actual),'sealed_bytes_excluding_process':process['retained_bytes'],'runtime_pins':len(q['inputs']['sources']),'profiles':{},'comparisons':[]}
endpoints={}; oldend=None
for role in ('T2','T3'):
    folder=run/role; cap=read(folder/'capture.json'); pr=read(folder/'result.json'); profile=saved['profiles'][role]['id']
    assert read(folder/'base.json')==base
    assert pr==result['profiles'][0 if role=='T2' else 1]
    assert pr['complete'] is True and pr['first_error'] is None and pr['accepted_endpoints']==pr['attempted_arcs']==pr['arc_records']==25
    assert pr['row']['error'] is None and pr['row']['publication_errors']==[] and pr['row']['status']=='complete'
    admission,=pr['row']['capture']['admissions']; binding=admission['binding']
    assert binding['startup_ordinal']==2 and binding['spacecraft_getter_si_hex']==binding['initial_ssb_si_hex'] and binding['central_getter_si_hex']==binding['central_reference_si_hex']
    assert cap['status']=='armed' and cap['first_failure'] is None and cap['capture_errors']==[]
    assert cap['terminal']['status']=='complete' and cap['terminal']['capture_errors']==[] and cap['terminal']['pending']==[]
    assert len(cap['checks'])==75 and len(cap['terminal']['capsules'])==25
    assert cap['identity']['source_sha256']==q['inputs']['sources'] and cap['identity']['profile']==profile
    checks=[]
    for ordinal,receipt in enumerate(cap['checks']):
        path=folder/'epoch-capture'/receipt['path']; assert sha(path)==receipt['sha256']
        e=read(path); i=ordinal//3; segment=segments[i]
        assert e['ordinal']==ordinal and e['identity']==cap['identity'] and e['capture']=={'status':'complete','errors':[]} and e['verdict']=='passed' and e['original_error'] is None
        assert e['scope']['arc']==segment['name'] and e['scope']['arc_ordinal']==i and e['scope']['metadata']['index']==i
        assert (e['kind'],e['scope']['boundary'])==(('native-start','start'),('exact-receipt','start'),('exact-receipt','end'))[ordinal%3]
        word=segment['end_epoch_tdb_s_hex' if ordinal%3==2 else 'start_epoch_tdb_s_hex']
        assert e['scheduled']['hex']==word
        actualnative,expected=e['operands']['actual'],e['operands']['expected']
        assert same(actualnative,expected) and total(actualnative)==F(float.fromhex(word))
        if e['kind']=='exact-receipt':
            assert e['results']['equal']=={'type':'builtins.bool','status':'value','value':True}
            assert total(e['operands']['difference'])==0 and float.fromhex(e['results']['offset']['hex'])==0
            assert e['results']['projected']['type']=='builtins.float' and e['results']['projected']['hex']==word
            assert all(v=={'type':'builtins.bool','status':'value','value':False} for v in e['predicates'].values())
        else: assert e['results']['not_equal']=={'type':'builtins.bool','status':'value','value':False}
        checks.append(e)
    stats={'native_checks':75,'terminal_capsules':25,'arcs':25,'history_rows':0,'termination_samples':0,'hour_domains':0,'same_hour_even_domains':0,'origin_install':0,'origin_reuse':0,'predecessor_remainders_s':[],'last_domain':None,'mass_word':None}
    previous=None; coast_origin=None; endpoints[role]=[]
    radii={s['body']:s['guard_radius_m'] for s in base['manifest']['forces']['collision']['surfaces']}; dry=float.fromhex(base['seed']['dry_mass_kg_hex'])
    for i,segment in enumerate(segments):
        arc=json.loads(gzip.decompress((folder/f'flight/arc-{i}.json.gz').read_bytes())); d=read(folder/f'decisions/segment-{i:02}.json')
        assert arc['segment']==segment and arc['complete'] is arc['attempted'] is True and arc['first_rejected'] is None
        assert d['index']==i and d['accepted'] is True
        proof=d['proof']; assert all(proof[k] is True for k in ('artifact_valid','capture_complete','epoch_gate_passed','domain_valid','source_sequence_consistent','conditional_internal_attribution','qualified_for_next_dispatch'))
        assert proof['classification']=='qualified-endpoint' and proof['first_error'] is None and proof['errors']==[] and proof['direct_internal_observation'] is False
        terminal=proof['terminal_audit']; assert terminal['history_bound'] is terminal['epoch_witness_bound'] is terminal['clone_replay_valid'] is True
        fp=saved['profiles'][role]; branch=fp['departure_burn' if i==0 else 'coast']
        expectedsettings={k:fp[k] for k in ('coefficient_set','minimum_step_handling','accept_nan_step','accept_infinity_step','assess_termination_on_minor_steps')}
        expectedsettings.update(relative_tolerance=float.fromhex(fp['relative_tolerance_hex']),absolute_tolerances_si=vec(fp['absolute_tolerances_si_hex']))
        expectedsettings.update({k[:-4]:float.fromhex(v) for k,v in branch.items()})
        assert arc['settings']==expectedsettings
        entry=[*base['seed']['initial_state_si_hex'],base['seed']['initial_mass_kg_hex']] if previous is None else previous['end']
        assert arc['entry']==entry and arc['history'][0]['vehicle']==entry and arc['history'][-1]['vehicle']==arc['end']
        assert arc['history'][0]['epoch']==segment['start_epoch_tdb_s_hex'] and arc['history'][-1]['epoch']==segment['end_epoch_tdb_s_hex']
        assert arc['last_admissible']==arc['history'][-1] and arc['checks']>=len(arc['history'])
        assert [x['epoch'] for x in arc['history']]==sorted((x['epoch'] for x in arc['history']),key=float.fromhex)
        stats['history_rows']+=len(arc['history']);stats['termination_samples']+=len(arc['termination_samples'])
        for row in [*arc['history'],*arc['termination_samples']]:
            x=vec(row['vehicle']); assert all(map(math.isfinite,x)) and x[-1]>=dry
            assert float.fromhex(segment['start_epoch_tdb_s_hex'])<=float.fromhex(row['epoch'])<=float.fromhex(segment['end_epoch_tdb_s_hex'])
            assert all(math.dist(x[:3],vec(row['positions'][body]))>=radius for body,radius in radii.items())
        h=arc['native_handoff']; assert same(h['current_first'],checks[3*i]['operands']['actual']) and h['current_end']==checks[3*i+2]['operands']['actual']
        if previous is None: assert h['previous_end'] is h['equal'] is h['components_equal'] is None
        else:
            assert h['previous_end']==previous['native_handoff']['current_end']==h['current_first']
            assert h['equal']=={'type':'builtins.bool','status':'value','value':True} and h['components_equal'] is True
        if i==1:coast_origin=entry[:3]
        center=entry[:3] if i==0 else coast_origin; origin,=arc['origin']
        local=['0x0.0p+0']*3+entry[3:] if i<=1 else previous['local_end_si_hex']
        assert arc['local_entry_si_hex']==origin['initial_local_state_si_hex']==local
        assert origin['terminal_local_state_si_hex']==arc['local_end_si_hex'] and origin['origin_position_m_hex']==center
        for key,ssb in (('local_entry_si_hex',entry),('local_end_si_hex',arc['end'])):
            x=vec(arc[key]); assert [v.hex() for v in [*(a+b for a,b in zip(x[:3],vec(center))),*x[3:]]]==ssb
        if i:
            assert all(x['vehicle'][-1]==entry[-1] for x in arc['history']) and arc['end'][-1]==arc['local_end_si_hex'][-1]==entry[-1]
            assert arc['origin_action']==('install' if i==1 else 'reuse')
            ob=arc['origin_binding']; assert ob['origin_position_m_hex']==center and ob['constant_state_si_hex']==center+['0x0.0p+0']*3 and ob['body_identity_checked'] is ob['ephemeris_identity_checked'] is True
            stats['origin_install' if i==1 else 'origin_reuse']+=1;stats['mass_word']=entry[-1]
        else:
            assert arc['origin_action']=='burn' and arc['origin_binding'] is None
            rate=float.fromhex(base['seed']['thrust_n_hex'])/(9.80665*float.fromhex(base['seed']['isp_s_hex'])); used=rate*(float.fromhex(segment['end_epoch_tdb_s_hex'])-float.fromhex(segment['start_epoch_tdb_s_hex']))
            assert abs(float.fromhex(entry[-1])-float.fromhex(arc['end'][-1])-used)<=max(1e-8,1e-11*used)
            if role=='T2':
                assert {k:arc[k] for k in prefixkeys}=={k:oldburn[k] for k in prefixkeys} and d['prefix_match'] is True
                summary['T2_burn_scientific_prefix_exact']=True
        receipt=cap['terminal']['capsules'][i]; path=folder/'epoch-capture'/receipt['path']; assert sha(path)==receipt['sha256']
        c=read(path); assert c['capture']=={'status':'complete','errors':[]} and c['scope']==checks[3*i+2]['scope'] and c['identity']==cap['identity']
        assert terminal['canonical_record_sha256']==digest(c)
        assert c['epoch_witness']['sha256']==sha(folder/'epoch-capture'/c['epoch_witness']['path']) and c['epoch_witness']['ordinal']==3*i+2
        assert c['settings']['before']==c['settings']['after']
        assert c['settings']['before']['constructor']['settings']==arc['settings']
        rows=c['saved']['ordered_local_rows']; assert len(rows)==len(arc['history'])==c['saved']['count'] and c['saved']['ordinals']==[len(rows)-2,len(rows)-1]
        assert c['saved']['direction']==1 and c['saved']['adjacent'] is True and c['saved']['terminal_is_epoch_actual']=={'type':'builtins.bool','status':'value','value':True}
        assert digest(rows)==c['saved']['ordered_local_rows_sha256']
        ssb=[]
        for row,hist in zip(rows,arc['history']):
            x=vec(row['local_si_hex']); v=[w.hex() for w in [*(a+b for a,b in zip(x[:3],vec(center))),*x[3:]]]
            assert row['epoch_tdb_s_hex']==hist['epoch'] and v==hist['vehicle'];ssb.append({'epoch_tdb_s_hex':row['epoch_tdb_s_hex'],'vehicle':v})
        assert digest(ssb)==c['saved']['ordered_ssb_rows_sha256']
        for label,j in (('predecessor',-2),('terminal',-1)):
            tail=c['saved'][label]; assert tail['local_si_hex']==rows[j]['local_si_hex'] and tail['ssb_si_hex']==ssb[j]['vehicle'] and float(total(tail['native'])).hex()==rows[j]['epoch_tdb_s_hex']==tail['projected']['hex']
        prev=c['saved']['predecessor']['native'];target=c['replay']['scheduled'];actualnative=c['saved']['terminal']['native']; assert actualnative==checks[3*i+2]['operands']['actual']
        internal,scalar,step,added,copied=source(target,prev)
        assert copied==split(actualnative)==split(target) and added==copied
        replay=c['replay']; native_matches(replay['subtraction'],internal);assert replay['scalar_step']['hex']==scalar.hex();native_matches(replay['step_time'],step);native_matches(replay['clone_after'],added)
        assert replay['clone_before']==replay['saved_predecessor_after']==prev and replay['saved_terminal_after']==actualnative
        assert replay['returned']=={'type':'builtins.NoneType','status':'value','value':None} and replay['returned_native'] is None and replay['return_is_clone']=={'type':'builtins.bool','status':'value','value':False}
        modeled=terminal['witnesses']['source_sequence']
        for key,value in (('internal_difference',internal),('step_time',step),('inplace_result',added),('saved_after_copy',copied)):check_model(modeled[key],value)
        assert modeled['scalar_step_hex']==scalar.hex() and modeled['inplace_minus_scheduled_s_rational']=='0'
        if i:
            H,p=split(prev);T,s=split(target); domain=proof['domain'];m=domain['model']
            assert F(m['mathematical_step_s_rational'])==total(target)-total(prev)
            assert F(m['scalar_rounding_error_s_rational'])==F(scalar)-(total(target)-total(prev))
            if i<24:
                assert T==H+1 and s==0 and (p==0 or float(1e-5)<=p<3600)
                stats['hour_domains']+=1;stats['predecessor_remainders_s'].append(p)
            else:
                assert H==T and 0<=p<=s<3600 and s>0 and struct.unpack('>Q',struct.pack('>d',s))[0]%2==0
                stats['same_hour_even_domains']+=1;stats['last_domain']={'predecessor_full_hours':H,'predecessor_seconds_hex':p.hex(),'target_seconds_hex':s.hex(),'sterbenz':s/2<=p<=s,'scalar_step_hex':scalar.hex(),'scalar_rounding_error_s_rational':m['scalar_rounding_error_s_rational']}
            assert domain['domain_valid'] is domain['modeled_endpoint_matches_target'] is True and m['copy_stable'] is True
        else:assert proof['domain']['reason']=='original-burn-no-hour-lemma'
        endpoints[role].append({'end':arc['end'],'native_epochs':arc['native_epochs']})
        if role=='T3':
            ref=endpoints['T2'][i];a=vec(ref['end']);b=vec(arc['end']);assert ref['native_epochs']==arc['native_epochs']
            delta={'segment_index':i,'epoch_tdb_s_hex':segment['end_epoch_tdb_s_hex'],'position_m':math.dist(a[:3],b[:3]),'velocity_m_s':math.dist(a[3:6],b[3:6]),'mass_kg':abs(a[-1]-b[-1])}
            delta['passed']=delta['position_m']<=10 and delta['velocity_m_s']<=0.0001 and delta['mass_kg']<=1e-6
            assert d['comparison']==delta and delta['passed'] is True;summary['comparisons'].append(delta)
        else:assert d['comparison'] is None
        previous=arc
    stats['hour_predecessor_min_s']=min(stats.pop('predecessor_remainders_s'));stats['final_end']=endpoints[role][-1]['end'];summary['profiles'][role]=stats
summary['maxima']={k:max(summary['comparisons'],key=lambda x:x[k]) for k in ('position_m','velocity_m_s','mass_kg')}
summary['process']=process|{'digests_count':len(process['digests'])};summary['process'].pop('digests')
summary['no_material_blocker_found']=True
out=R/'final-saved-review-summary.json'
with out.open('x') as stream:json.dump(summary,stream,sort_keys=True,indent=2,allow_nan=False);stream.write('\n')
print(json.dumps({k:v for k,v in summary.items() if k not in ('comparisons','process')},indent=2,sort_keys=True))

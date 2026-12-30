"""Independent saved-data arithmetic review; standard library only."""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib, json, math, sys
from pathlib import Path
R=Path('/Users/agrudin/ariadna/e47-science-20261230/scoped-01/run')
P=Path('/Users/agrudin/dev/my/ariadna')
O=Path(__file__).resolve().parent
G=(10.0,0.0001)
D=tuple(10.0 if i in (2,5) else math.radians(1.0) for i in range(7))
A=(3,4,6)
SUP={'left':(0,1,2,5),'right':(2,3,4,5,6)}
checks=[]
files={}
def enc(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii')
def sha(x):return hashlib.sha256(enc(x)).hexdigest()
def read(p):
 b=p.read_bytes();files[str(p)]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)};return json.loads(b)
def ck(name,ok):checks.append({'name':name,'passed':bool(ok)})
def dec(x):return tuple(float.fromhex(v) for v in x)
def words(x):return [float(v).hex() for v in x]
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def norms(x):return [math.hypot(*x[:3]),math.hypot(*x[3:6])]
def ep(row,side):return dec(row[side+'_state_hex'])[:6]
def ed(a,b,side):return tuple(x/G[i//3] for i,x in enumerate(sub(ep(a,side),ep(b,side))))
def scaled(row):return tuple(x/G[i//3] for i,x in enumerate(dec(row['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'])[:6]))
def compact(row):return {k:row[k] for k in ('residual','left_state_hex','right_state_hex')}
def ro(*x):return 4096.0*math.ulp(max(1.0,*(abs(v) for v in x)))
def domain(raw,epochs,base):
 first,_,day,_,cut=epochs;e=(first,first+raw[2],day,cut-raw[5],cut)
 m,d,q=map(F,(float.fromhex(base['seed']['initial_mass_kg_hex']),float.fromhex(base['seed']['dry_mass_kg_hex']),float.fromhex(base['mass_rate'])))
 analytic=m-d-q*(F(raw[2])+F(raw[5]));represented=m-d-q*(F(e[1])-F(first)+F(cut)-F(e[3]))
 return {'feasible':all(a<b for a,b in zip(e[:-1],e[1:])) and all(abs(raw[j])<=math.pi/2 for j in (1,4)) and raw[2]>0 and raw[5]>0 and analytic>0 and represented>0,'controls_and_phase_hex':words(raw),'epochs_tdb_s_hex':words(e),'time_margins_s':[b-a for a,b in zip(e[:-1],e[1:])],'elevation_margins_rad':[math.pi/2-abs(raw[j]) for j in (1,4)],'analytic_reserve_kg':float(analytic),'represented_reserve_kg':float(represented)}
e=read(R/'events/event-00000000.json');initial=read(R/'initial.json');plan=read(R/'validation-plans/refresh-00000000.json');base=read(R/'base.json');request=read(R/'request.json');q=read(P/'docs/adr/experiments/0462-qualification.json')
m=e['model'];inp=m['inputs'];rows=inp['rows'];center=dec(initial['center_hex']);epochs=dec(plan['probes'][0]['margins']['epochs_tdb_s_hex'])
ck('admitted scoped refresh',e['kind']=='refresh' and e['outcome']=='not-started' and m['admitted'])
ck('plan byte digest',e['validation_plan']['sha256']==files[str(R/'validation-plans/refresh-00000000.json')]['sha256'])
ck('initial state/model binding',e['state_sha256']==sha(initial)==plan['state_sha256'] and plan['model_sha256']==sha(initial['model']))
ck('scope,widths,global radius and local cap',inp['axes']==list(A)==plan['axes'] and m['kind']=='coordinate-observed' and m['scope']==plan['scope'] and m['widths']==[0.25,0.125] and float.fromhex(initial['radius_hex'])==1.5 and m['scope']['radius_cap_normalized']==0.125 and m['scope']['unmeasured_columns']=='undefined')
ck('accepted baseline reused in13 rows',len(rows)==len(e['refs'])==13 and e['refs'][0]==initial['t2'] and rows[0]==compact(initial['model']['inputs']['actual']))
ck('Q and source pins',request['qualification_sha256']==files[str(P/'docs/adr/experiments/0462-qualification.json')]['sha256']=='26aeb75f091ff7a532ff3d423952ea6e45fb7cb151c5c4a965c93d23a363cc7b' and request['qualified_head']=='0c0adc26fe38b72b5de6f029a0ab75a600b87711' and request['source_compatibility']['new_sources_sha256']=='9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c')
for name in ('model.py','validation.py','optimization.py','trust.py'):
 p=P/'src/space_nav/research_e47'/name;b=p.read_bytes();files[str(p)]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)};ck(name+' pinned bytes',files[str(p)]['sha256']==request['source_compatibility']['new'][str(p.relative_to(P))])
offsets=[];summaries=[];totals={'attempted_arcs':0,'reused_native_arcs':0}
for i,p in enumerate(plan['probes']):
 nominal=dec(p['offset_hex']);raw=dec(p['controls_hex']);z=tuple((x-c)/d for x,c,d in zip(raw,center,D));offsets.append(z)
 expected=tuple(c if v==0 else c+d*v for c,d,v in zip(center,D,nominal))
 ck(f'probe{i} represented words',words(expected)==p['controls_hex'] and words(z)==p['represented_offset_hex'] and list(z)==inp['represented_offsets'][i])
 ck(f'probe{i} inactive words exact',all(p['controls_hex'][j]==initial['center_hex'][j] and z[j]==0 for j in (0,1,2,5)))
 ck(f'probe{i} independent Domain margins',domain(raw,epochs,base)==p['margins'] and p['margins']['feasible'])
 if i:
  path=R/'observations'/f'case-{i-1:08d}';case=read(path/'case.json');ob=read(path/'observation.json')
  ck(f'row{i} complete T2 at plan words',ob['status']=='complete' and ob['role']==case['role']=='T2' and case['raw_hex']==p['controls_hex'] and compact(ob)==rows[i])
  for k in totals:totals[k]+=ob[k]
  summaries.append({'index':i,'ref':e['refs'][i],'name':p['name'],'represented_offset_hex':words(z),'position_m':ob['residual']['position_m'],'speed_m_s':ob['residual']['speed_m_s'],'attempted_arcs':ob['attempted_arcs'],'reused_native_arcs':ob['reused_native_arcs']})
anchor=inp['profile_anchor'];original=anchor['states']['T2'];left=dec(original['left_state_hex']);right=dec(original['right_state_hex']);ref=sub(left,right);replay=norms(sub(scaled(rows[0]),scaled(original)));physical=[]
for block,unit in enumerate(('position_m','speed_m_s')):
 ulps=math.hypot(*(math.ulp(left[k])+math.ulp(right[k])+math.ulp(ref[k]) for k in range(3*block,3*block+3)))
 spread=math.fsum(anchor[s+'_profile_spread'][unit] for s in ('left','right'));physical.append(max(spread/G[block],replay[block],ulps/G[block]))
noise=[max(a,b) for a,b in zip(physical,inp['noise_floor'])]
enoise={s:[max(noise[b],anchor[s+'_profile_spread'][unit]/G[b],math.hypot(*(2*math.ulp(v) for v in ep(rows[0],s)[3*b:3*b+3]))/G[b]) for b,unit in enumerate(('position_m','speed_m_s'))] for s in SUP}
ck('retained residual noise recomputed',noise==m['noise'] and inp['noise_floor']==initial['model']['noise'])
ck('endpoint noise recomputed',enoise==m['reference']['endpoint_noise'])
response={};uncertainty={};fixed={};even={};structural=[];fixedfail=[];columns=[]
for side,support in SUP.items():
 measured={};response[side]={};uncertainty[side]=[[None,None] for _ in range(7)];even[side]={};fixed[side]={'applies':not any(j in support for j in A),'comparisons':[]}
 if fixed[side]['applies']:
  baseline=ep(rows[0],side)
  for index,row in enumerate(rows[1:],1):
   endpoint=ep(row,side);difference=ed(row,rows[0],side)
   for b in range(2):
    indices=range(3*b,3*b+3);error=math.hypot(*(difference[i] for i in indices));allow=2*enoise[side][b]+ro(*(value/G[b] for i in indices for value in (baseline[i],endpoint[i])))
    item={'row':index,'block':b,'error':error,'empirical_allowance':allow,'passed':error<=allow};fixed[side]['comparisons'].append(item)
    if error>allow:fixedfail.append({'side':side,**item})
 for k,j in enumerate(A):
  even[side][str(j)]={}
  for level,key in enumerate(('coarse','fine')):
   plus=1+4*k+2*level;a,b,c=(ep(rows[x],side) for x in (plus,plus+1,0));v=tuple(math.fsum((x/2,y/2,-z))/G[i//3] for i,(x,y,z) in enumerate(zip(a,b,c)))
   even[side][str(j)][key]={'signed_gate_units_hex':words(v),'norms_gate_units':norms(v)}
 for level,key in enumerate(('coarse','fine')):
  matrix=[[0.0]*7 for _ in range(6)]
  for k,j in enumerate(A):
   plus=1+4*k+2*level;span=offsets[plus][j]-offsets[plus+1][j]
   for i,v in enumerate(ed(rows[plus],rows[plus+1],side)):matrix[i][j]=v/span
  measured[key]=matrix;response[side][key]=[[v if j in support else 0.0 for j,v in enumerate(row)] for row in matrix]
 for k,j in enumerate(A):
  h=(offsets[3+4*k][j]-offsets[4+4*k][j])/2;item={'side':side,'axis':j,'represented_fine_halfspan':h,'fine_column':[row[j] for row in measured['fine']],'coarse_column':[row[j] for row in measured['coarse']],'blocks':[]}
  for b in range(2):
   fine=[row[j] for row in measured['fine'][3*b:3*b+3]];coarse=[row[j] for row in measured['coarse'][3*b:3*b+3]];obs=math.sqrt(2)*enoise[side][b]/h+ro(*fine,*coarse);disagree=math.hypot(*sub(fine,coarse));uncertainty[side][j][b]=disagree+obs
   item['blocks'].append({'block':b,'fine_norm':math.hypot(*fine),'coarse_norm':math.hypot(*coarse),'fine_coarse_disagreement':disagree,'observation_allowance':obs,'column_uncertainty':disagree+obs})
   if j not in support and max(math.hypot(*fine),math.hypot(*coarse))>obs:structural.append({'side':side,'axis':j,'block':b,'bound':obs})
  columns.append(item)
matrices={key:[list(sub(l,r)) for l,r in zip(response['left'][key],response['right'][key])] for key in ('fine','coarse')}
ck('endpoint fine/coarse columns exactly recomputed',response==m['endpoint_response'])
ck('residual fine/coarse columns exactly recomputed',all(matrices[k]==m[k] for k in matrices))
ck('uncertainty columns and undefined complement',uncertainty==m['reference']['column_uncertainty'])
ck('fixed endpoint accepted-baseline screen',fixed==m['diagnostics']['fixed_endpoint_baseline_screen'] and fixedfail==m['diagnostics']['fixed_endpoint_failures'])
ck('signed even response diagnostics',even==m['diagnostics']['even_response'])
ck('structural dependency screen',structural==m['diagnostics']['structural_failures'])
ck('no physical rank or curvature claim',m['physical_rank'] is None and m['diagnostics']['even_response_is_not_a_curvature_bound'] and m['diagnostics']['inactive_matrix_entries_are_computational_placeholders'])
spectral={};svdmat={**matrices,'difference':[list(sub(a,b)) for a,b in zip(matrices['fine'],matrices['coarse'])]}
for key,matrix in svdmat.items():
 witness=m['spectra'][key];u,v,vt=witness['u'],witness['values'],witness['vt'];tol=4096*math.ulp(1.0);scale=max(1.0,*(abs(x) for row in matrix for x in row))
 orth=max(abs(math.fsum(a*b for a,b in zip(x,y))-float(i==j)) for basis in (list(zip(*u)),vt) for i,x in enumerate(basis) for j,y in enumerate(basis))
 recon=max(abs(matrix[i][j]/scale-math.fsum(u[i][k]*(v[k]/scale)*vt[k][j] for k in range(6))) for i in range(6) for j in range(7))
 spectral[key]={'orthogonality_max_error':orth,'scaled_reconstruction_max_error':recon,'arithmetic_tolerance':tol};ck(key+' SVD arithmetic witness',orth<=tol and recon<=tol and v==sorted(v,reverse=True) and all(x>=0 for x in v))
resolution=m['spectra']['difference']['values'][0]+math.sqrt(14)*max(noise)/m['widths'][1];rank=sum(x>resolution for x in m['spectra']['fine']['values']);condition=m['spectra']['fine']['values'][0]/m['spectra']['fine']['values'][rank-1] if rank else None
ck('scope spectral summary',resolution==m['surrogate_resolution_floor'] and rank==m['surrogate_rank'] and condition==m['surrogate_condition'])
# Independently rebuild the represented affine constrained problem and exact witness.
attempt=read(R/'events/event-00000001.json');proposal=attempt['proposal'];z=dec(proposal['offset_hex']);lam=dec(proposal['dual_multipliers_hex']);baseline=scaled(rows[0]);initialnorm=norms(baseline);scales=[max(1.0,x) for x in initialnorm];closed=[rows[0]['residual'][k]<=g for k,g in zip(('position_m','speed_m_s'),G)]
caps=[1-5*noise[i] if closed[i] else max(1.0,initialnorm[i]-max(5*noise[i],4096*math.ulp(initialnorm[i]))) for i in range(2)]
linear=[];limits=[];labels=[]
def add(coef,limit,label):
 common=max(1.0,abs(limit),*(abs(v) for v in coef));linear.append(tuple(v/common for v in coef));limits.append(limit/common);labels.append(label)
for j in (1,4):
 for sign in (-1.0,1.0):add(tuple(sign*D[j] if k==j else 0.0 for k in range(7)),math.pi/2-sign*center[j],f'elevation-{j}-{sign}')
first,_,day,_,cut=epochs
for j,span in ((2,F(day)-F(first)),(5,F(cut)-F(day))):
 add(tuple(-D[j] if k==j else 0.0 for k in range(7)),center[j],f'positive-duration-{j}')
 add(tuple(D[j] if k==j else 0.0 for k in range(7)),float(span-F(center[j])),f'ordered-epoch-{j}')
rate=float.fromhex(base['mass_rate']);m0=float.fromhex(base['seed']['initial_mass_kg_hex']);dry=float.fromhex(base['seed']['dry_mass_kg_hex'])
add(tuple(rate*D[j] if j in (2,5) else 0.0 for j in range(7)),float(F(m0)-F(dry)-F(rate)*(F(center[2])+F(center[5]))),'coupled-total-propellant')
for j in range(7):
 for sign in (1.0,-1.0):linear.append(tuple(sign if k==j else 0.0 for k in range(7)));limits.append(0.125);labels.append(f'trust-{j}-{sign}')
qz=tuple(map(F,z))
def quadratic(matrix,base):
 qm=[tuple(map(F,row)) for row in matrix];res=[F(b)+sum((a*x for a,x in zip(row,qz)),F()) for b,row in zip(base,qm)]
 value=sum((v*v for v in res),F())/2;gradient=tuple(sum((row[j]*v for row,v in zip(qm,res)),F()) for j in range(7));return value,gradient
objective_matrix=[tuple(v/scales[i//3] for v in row) for i,row in enumerate(matrices['fine']) if not closed[i//3]]
objective_base=[v/scales[i//3] for i,v in enumerate(baseline) if not closed[i//3]]
objective,gradient=quadratic(objective_matrix,objective_base)
values=[sum((F(a)*x for a,x in zip(row,qz)),F())-F(b) for row,b in zip(linear,limits)];derivatives=[tuple(map(F,row)) for row in linear]
for level in ('fine','coarse'):
 for block in range(2):
  indices=range(3*block,3*block+3);mat=[tuple(v/scales[block] for v in matrices[level][i]) for i in indices];bas=[baseline[i]/scales[block] for i in indices];val,der=quadratic(mat,bas);values.append(val-F(caps[block]/scales[block])**2/2);derivatives.append(der);labels.append(f'{level}-{block}')
qlam=tuple(map(F,lam));stationarity=tuple(gradient[j]+sum((v*row[j] for v,row in zip(qlam,derivatives)),F()) for j in range(7));lagrangian=objective+sum((v*g for v,g in zip(qlam,values)),F());halfwidth=tuple(F(0.125) if j in A else F() for j in range(7));support=sum((h*abs(v)+v*x for h,v,x in zip(halfwidth,stationarity,qz)),F());lower=lagrangian-support;gap=objective-lower;box=[abs(x)-h for x,h in zip(qz,halfwidth)];feasible=all(v<=0 for v in values+box);tolerance=F(1e-7)*max(F(1),abs(objective));complementarity=max(abs(v*g) for v,g in zip(qlam,values))
certificate={'method':'exact-rational-convex-scoped-box-lower-bound-v1','feasible':feasible,'objective':float(objective),'lower_bound':float(lower),'gap':float(gap),'gap_fraction':[str(gap.numerator),str(gap.denominator)],'tolerance':float(tolerance),'stationarity_inf':float(max(abs(stationarity[j]) for j in A)),'primal_violation':float(max(F(),*values,*box)),'complementarity_inf':float(complementarity),'passed':feasible and F()<=gap<=tolerance,'response_scope':m['scope'],'box_halfwidths_hex':words(halfwidth),'full_gradient_stationarity_inf':float(max(map(abs,stationarity))),'full_seven_control_optimality_claim':False}
ck('exact rational certificate independently identical',certificate==proposal['certificate'])
ck('nonnegative dual and fixed inactive point',len(lam)==len(values) and all(v>=0 for v in lam) and all(z[j]==0 for j in (0,1,2,5)))
ck('numerical refusal classified without dispatch',proposal['admitted'] is False and proposal['classification']=='numerical-error' and proposal['reason']=='uncertified-constrained-solution' and proposal['numerical_refusal'] is None and not certificate['passed'] and all(attempt[k] is None for k in ('candidate','t3','profile','next_model')))
forecast={level:[b+math.fsum(a*x for a,x in zip(row,z)) for b,row in zip(baseline,matrices[level])] for level in ('fine','coarse')};predicted={level:norms(v) for level,v in forecast.items()};reductions={level:[a-b for a,b in zip(initialnorm,v)] for level,v in predicted.items()}
ck('affine forecast norms and reductions',all(predicted[level]==proposal[level+'_norms'] and reductions[level]==proposal[level+'_reductions'] for level in predicted) and initialnorm==proposal['initial_norms'])
passes=[all(predicted[level][i]<=1.0 for level in predicted) if closed[i] else (predicted['fine'][i]<=1 or reductions['fine'][i]>5*noise[i]) and (predicted['coarse'][i]<=1 or reductions['coarse'][i]>0) for i in range(2)]
ck('block useful-progress screens',passes==proposal['block_predictions_pass'])
ck('constraint caps and scoped box operands',caps==proposal['constraint_operands']['caps_gate_units'] and words(halfwidth)==proposal['constraint_operands']['box_halfwidths_hex'])
ck('proposal Domain margins',domain(tuple(c if x==0 else c+d*x for c,d,x in zip(center,D,z)),epochs,base)==proposal['domain_margins'])
for i,item in enumerate(proposal['solver_returns']):
 path=R/attempt['solver_directory']/f'return-{i:08d}.json';returned=read(path);ck(f'actual optimizer return{i} preserved in ledger',returned==item)
decomposition={'sum_complementarity':float(-sum((v*g for v,g in zip(qlam,values)),F())),'box_support_stationarity_correction':float(support),'sum_is_exact_gap':-sum((v*g for v,g in zip(qlam,values)),F())+support==gap,'terms':[{'label':label,'constraint_exact_as_float':float(g),'multiplier':float(v),'minus_lambda_g':float(-v*g)} for label,g,v in zip(labels,values,qlam) if v!=0]}
ck('certificate decomposition exact',decomposition['sum_is_exact_gap'])
result=read(R/'result.json');ck('accepted state retained with zero steps',result['accepted_steps']==0 and result['last_center_hex']==initial['center_hex'] and result['last_t2']==initial['t2'] and result['last_t3']==initial['t3'] and result['current_physical_rank'] is None and result['outcome']=='uncertified-constrained-solution')
ck('reviewed inputs stayed byte identical',all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v['sha256'] for p,v in files.items()))
report={'schema':'ariadna-independent-scoped-response-review-v1','reviewed_at_utc':datetime.now(timezone.utc).isoformat(),'reviewer':'/root/scoped_math_review','prior_authorship':'none in this thread','run_root':str(R),'method':'Independent saved-data formula checks using only stdlib. No project imports, native/scientific calls, ODE, optimizer or project auditor execution.','python':sys.version,'passed':all(x['passed'] for x in checks),'checks':checks,'input_files':files,'row_summaries':summaries,'native_counts_from_saved_rows_only':totals,'baseline':rows[0]['residual'],'noise_gate_units':noise,'endpoint_noise_gate_units':enoise,'column_diagnostics':columns,'fixed_endpoint_baseline_screen':fixed,'even_response':even,'SVD_arithmetic_checks':spectral,'scope_spectral_summary':{'surrogate_rank':rank,'condition':condition,'resolution_floor':resolution},'first_proposal':{'event':str(R/'events/event-00000001.json'),'classification':proposal['classification'],'reason':proposal['reason'],'offset_hex':proposal['offset_hex'],'independent_certificate':certificate,'gap_decomposition':decomposition,'predicted_norms':predicted,'reductions':reductions,'block_screens':passes},'limits':['Diagnostic T2 stencil measurements are not accepted trajectory corrections. The accepted baseline is reused, not a fresh T2/T3 pair.','Three measured columns and computational zero complement entries do not establish full-seven-control or physical rank.','Fine/coarse disagreement, retained observation noise, even response and the0.125 local cap are empirical screens, not curvature or physical error bounds.','Numerical certification failure is not a certified restricted-subspace refusal and cannot justify full-coverage expansion by itself.','No further numerical search was performed; a tighter interior is a proposed numerical remedy, not independently executed proof of repair here.','The campaign, future corrections, final actual unreset arrival, physical validation and mission safety remain outside this review.','Raw native files, recursive historical custody, owner lifecycle, full Q membership and actual remote state were not independently audited here.']}
for name,value in (('countersign.json',report),('reviewed-event-00000000.json',e),('reviewed-event-00000001.json',attempt)):
 with (O/name).open('xb') as stream:stream.write(enc(value))
print(json.dumps({'passed':report['passed'],'checks':len(checks),'failures':[x['name'] for x in checks if not x['passed']],'native_counts':totals,'certificate':certificate,'decomposition':decomposition},indent=2))

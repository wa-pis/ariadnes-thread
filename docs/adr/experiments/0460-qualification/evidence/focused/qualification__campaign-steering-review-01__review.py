"""Read/hash retained research; no solver, scientific imports, native arcs or checkout writes."""
from collections import Counter
from decimal import Decimal, localcontext
import hashlib,json,math,time
from pathlib import Path
B=Path('/Users/agrudin/ariadna/e47-implementation-20261229');O=Path(__file__).parent
R=Path('/Users/agrudin/dev/my/ariadna');C=Path('/Users/agrudin/ariadna/e46-convergence-analysis-20261229');V=Path('/Users/agrudin/ariadna/e46-velocity-constraint-analysis')
G=Path('/Users/agrudin/.codex/attachments/29b581a2-14d9-402f-bbbc-ac3ac6c872a8/Pasted text.txt')
def load(p):return json.loads(p.read_bytes())
def desc(p):return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def members(root,rows,key):
 bad=[str(root/x[key]) for x in rows if not (root/x[key]).is_file() or desc(root/x[key])['sha256']!=x['sha256'] or (root/x[key]).stat().st_size!=x['bytes']]
 return {'entries':len(rows),'bytes':sum(x['bytes'] for x in rows),'mismatches':bad,'passed':not bad}
t=time.monotonic();assert desc(G)['sha256']=='0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa'
assert 'Дополнительного подтверждения от меня не требуется.' in G.read_text()
p_path=B/'optimization/cold-final-03/proposal/proposal.json';p=load(p_path)
assert len(p['sources'])==181 and all(desc(R/name)['sha256']==pin for name,pin in p['sources'].items())
checks={'original_manifest':members(C,load(C/'MANIFEST.json')['files'],'path'),'velocity_inputs':members(V/'inputs',load(V/'inputs/manifest.json')['files'],'snapshot')}
s=load(V/'oracle/summary-final.json');checks['corrected_oracle']=members(V/'oracle',s['retained_artifacts'],'path');assert all(x['passed'] for x in checks.values())
assert desc(V/'inputs/datasets.json')['sha256']==s['input_sha256'];assert desc(V/'oracle/results-corrected-02.json')['sha256']==s['result_sha256']
x=load(R/'docs/adr/experiments/0460/observed-e46.json');ds=load(V/'inputs/datasets.json')['datasets'];assert len(ds)==1
same={k:ds[0]['model'][k]==x['model'][k] for k in ('fine','coarse','noise')};assert all(same.values())
e=load(C/'local_experiments.json');assert len(e['experiments'])==328 and len(e['centres'])==7
h=load(V/'history/historical_analysis.json');hist=[]
for row in h['all_available_scalar_events']:
 if row['event'] in (6,7):
  with localcontext() as ctx:
   ctx.prec=70;actual=row['logged_actual_improvement_SI'];forecast=row['forecasts']['fine']['logged_improvement_SI'];ratios={key:str(Decimal(actual[key])/Decimal(forecast[key])) for key in actual}
  hist.append({key:row[key] for key in ('event','candidate','initial_SI','actual_SI','actual_action_logged','actual_confirmed_logged','provenance','t3')}|{'radius':row['proposal']['radius'],'forecast_SI':row['forecasts']['fine']['predicted_SI'],'forecast_reduction_SI':forecast,'actual_reduction_SI':actual,'actual_over_forecast_scalar_reduction':ratios,'raw_authenticated_for_E47':False,'offset_words_available':False,'signed_vectors_available':False})
excerpts=[]
for item in h['provenance']['source_manifest'][:3]:
 d=desc(Path(item['path']));assert d['sha256']==item['sha256'];excerpts.append(d)
study=load(B/'optimization/cold-final-03/first-study-verification.json');radii=[]
for row in study['records']:
 q=row['proposal'];diag=row['fresh_saved_diagonal_screen'][1]
 radii.append({'radius':row['radius'],'admitted':q['admitted'],'reason':q.get('reason'),'primal_feasible':q['certificate']['feasible'],'fine_gain_position_m':q['fine_reductions'][0]*10,'fine_speed_m_s':q['fine_norms'][1]*1e-4,'diagonal_hypothesis_gain_position_m':diag['signed_diagonal_position_gain_m'],'diagonal_hypothesis_speed_m_s':diag['signed_diagonal_speed_m_s'],'absolute_diagonal_sum_SI':diag['abs_diagonal_sum_position_m_speed_m_s']})
a=[float.fromhex(v) for v in next(r for r in study['records'] if r['radius']==1.5)['proposal']['offset_hex']];b=[float.fromhex(v) for v in next(r for r in study['records'] if r['radius']==2)['proposal']['offset_hex']]
names=['CONVERGENCE_ANALYSIS.md','MATHEMATICAL_MODEL.md','RECOMMENDED_NEXT_STEP.md','FULL_REFRESH_ANALYSIS.md','LOCAL_EXPERIMENT_ANALYSIS.md','NUMERICAL_REVIEW.md','HYPOTHESES.md','EXPERIMENT_RESULTS.json','local_experiments.json','MANIFEST.json']
velocity_names=['RECOMMENDED_EXPERIMENT.md','RESULTS.json','inputs/manifest.json','inputs/datasets.json','oracle/summary-final.json','oracle/results-corrected-02.json','history/HISTORICAL_ANALYSIS.md','history/historical_analysis.json','history/ORACLE_REVIEW.md','history/oracle_review_metrics.json']
o=load(V/'oracle/results-corrected-02.json')
result={'schema':'ariadna-e47-new-campaign-grant-evidence-review-v1','authorization':desc(G),'user_campaign_authorized':True,'additional_user_confirmation_required':False,'authorization_condition':'successful qualification/publication/runtime/scientific admission, storage and conflicting-campaign checks','full_qualification_complete':False,'qualified_continuous_campaign_entry_available':False,'current_source181_scope':'first saved candidate then reserved durable stop; full-campaign policy superseded by new grant','physical_validation':False,'new_offline_solver_comparisons':0,'E47_native_integrations_during_review':0,'claims_consumed_during_review':0,'scientific_imports':[],'checkout_writes':False,'manifest_checks':checks,'same84matrices_and_noise':same,'original_offline_comparisons_reused':328,'original_saved_centres':7,'corrected_oracle_rows':len(o['rows']),'corrected_oracle_method_counts':dict(Counter(r['method'] for r in o['rows'])),'corrected_oracle_R4':s['R4_comparison'],'corrected_oracle_limitations':s['limitations'],'historical_scalar_only':hist,'excerpt_descriptors':excerpts,'original_public_JSONL_rehashed':False,'historical_raw_replayed':False,'selected_radius':1.5,'selected_first_proposal':desc(p_path),'selected_proposal_changed':False,'first_proposal_record':desc(B/'optimization/cold-final-03/first-proposal.json'),'source_count':181,'sources_unchanged':True,'source_inventory_sha256':load(B/'optimization/cold-final-03/verification.json')['source_inventory_sha256'],'radii':radii,'offset_r1_5_r2_cosine':math.fsum(x*y for x,y in zip(a,b))/math.hypot(*a)/math.hypot(*b),'offset_r1_5_r2_linf':max(abs(x-y) for x,y in zip(a,b)),'selection_scope':'informative justified choice among seven previously studied candidates, not a physical/global optimum','diagonal_and_empirical_envelopes_are_error_bounds':False,'mixed_curvature_measured':False,'one_reverse_arrival_angle_probe_requires_same_context_exact_forward':True,'cross_context_forward_reuse':False,'new_context_cache_empty':True,'full_T2_arcs_without_reuse':4399,'conditional_T3_arcs':4399,'original_inputs':[desc(C/name) for name in names],'additional_velocity_inputs':[desc(V/name) for name in velocity_names],'elapsed_s':time.monotonic()-t}
with (O/'review.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2,sort_keys=True);f.write('\n')
print(json.dumps({'path':str(O/'review.json'),'checks':checks,'radii':radii,'history':hist,'seconds':time.monotonic()-t},ensure_ascii=False))

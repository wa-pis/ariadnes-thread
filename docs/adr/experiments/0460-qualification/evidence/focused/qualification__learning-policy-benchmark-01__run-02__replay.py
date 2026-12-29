"""Replay predeclared retrospective matrix policies; no propagation or solver sweep."""
from __future__ import annotations
from copy import deepcopy
import hashlib,json,math,os,sys,time
from pathlib import Path
class NoPropagation:
 def find_spec(self,fullname,path=None,target=None):
  if any(fullname==name or fullname.startswith(name+'.') for name in ('tudatpy','spiceypy','scipy')):raise ImportError('Physical/solver import blocked: '+fullname)
sys.meta_path.insert(0,NoPropagation())
import numpy as np
O=Path(__file__).parent;R=Path('/Users/agrudin/dev/my/ariadna');D=json.loads((O/'inputs.json').read_bytes());A=json.loads((O/'protocol-addendum.json').read_bytes())
assert hashlib.sha256((O/'inputs.json').read_bytes()).hexdigest()==A['inputs_sha256']
G=(10.,1e-4);S={'left':(0,1,2,5),'right':(2,3,4,5,6)};L=('coarse','fine');AXES=range(7);GROUPS=A['groups'];start=time.monotonic()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def endpoint(row,side):return tuple(float.fromhex(x) for x in row[side+'_state_hex'][:6])
def endpoint_y(previous,accepted,side):return tuple((a-b)/G[i//3] for i,(a,b) in enumerate(zip(endpoint(accepted,side),endpoint(previous,side))))
def scaled(row):return tuple(float.fromhex(x)/G[i//3] for i,x in enumerate(row['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][:6]))
def displacement(inputs):return tuple((float.fromhex(b)-float.fromhex(a))/d for a,b,d in zip(inputs['previous_center_hex'],inputs['center_hex'],(math.pi/180,math.pi/180,10.,math.pi/180,math.pi/180,10.,math.pi/180)))
def good(matrix,s,y,support=tuple(AXES)):
 den=math.fsum(s[j]*s[j] for j in support);assert den>0
 defect=tuple(y[i]-math.fsum(float(matrix[i,j])*s[j] for j in support) for i in range(6))
 return np.array([[float(matrix[i,j])+defect[i]*s[j]/den if j in support else float(matrix[i,j]) for j in AXES] for i in range(6)])
def stencil(rows,widths):
 return {side:{key:np.array([[(endpoint_y(rows[1+4*j+2*level+0],rows[1+4*j+2*level+1],side)[i]*-1)/(2.*widths[level]) for j in AXES] for i in range(6)]) for level,key in enumerate(L)} for side in S}
def residual(model,key):return model['left'][key]-model['right'][key]
def project(model):
 result=deepcopy(model)
 for side in S:
  for key in L:
   for j in AXES:
    if j not in S[side]:result[side][key][:,j]=0.
 return result
initial=D['initial']['model'];old=stencil(D['E41_rows'],D['E41_model']['widths']);roots=deepcopy(old);bridge=initial['inputs'];s=displacement(bridge)
for side in S:
 y=endpoint_y(bridge['previous'],bridge['accepted'],side)
 for key in L:roots[side][key]=good(roots[side][key],s,y)
held=stencil(D['heldout_observed']['inputs']['rows'],D['heldout_observed']['widths'])
canonical={key:np.array(initial[key]) for key in L};legacy_checks=[]
for item in D['accepted_secants']:
 q=item['inputs'];s=displacement(q);y=tuple(a-b for a,b in zip(scaled(q['accepted']),scaled(q['previous'])))
 for key in L:canonical[key]=good(canonical[key],s,y)
 check={key:canonical[key].tolist()==item['expected_matrices'][key] for key in L};assert all(check.values());legacy_checks.append(check)
bounds={}
for side in S:
 bounds[side]=[[math.hypot(*(float(old[side]['fine'][i,j]-old[side]['coarse'][i,j]) for i in range(3*b,3*b+3)))+math.sqrt(2.)*max(initial['noise'][b],bridge['profile_anchor'][side+'_profile_spread'][('position_m','speed_m_s')[b]]/G[b])/initial['widths'][1]+4096.*math.ulp(max(1.,*(abs(float(old[side][key][i,j])) for key in L for i in range(3*b,3*b+3)))) for b in range(2)] for j in AXES]
def fits(model,root):return all(math.hypot(*(float(model[side][key][i,j]-root[side][key][i,j]) for i in range(3*b,3*b+3)))<=bounds[side][j][b] for side in S for key in L for j in AXES for b in range(2))
def blend(previous,candidate,alpha):
 if alpha==1.:return deepcopy(candidate)
 if alpha==0.:return deepcopy(previous)
 return {side:{key:previous[side][key]+alpha*(candidate[side][key]-previous[side][key]) for key in L} for side in S}
def maximum_alpha(previous,candidate,root):
 if fits(candidate,root):return 1.,0
 alpha=1.
 for side in S:
  for key in L:
   for j in AXES:
    for b in range(2):
     v=[float(previous[side][key][i,j]-root[side][key][i,j]) for i in range(3*b,3*b+3)];d=[float(candidate[side][key][i,j]-previous[side][key][i,j]) for i in range(3*b,3*b+3)]
     aa=math.fsum(x*x for x in d);bb=math.fsum(x*y for x,y in zip(v,d));cc=math.fsum(x*x for x in v)-bounds[side][j][b]**2
     if aa>0.:alpha=min(alpha,max(0.,(-bb+math.sqrt(max(0.,bb*bb-aa*cc)))/aa))
 count=0
 while alpha>0. and not fits(blend(previous,candidate,alpha),root):alpha=math.nextafter(alpha,0.);count+=1
 return alpha,count
policies={};logs={}
for structured in (False,True):
 for mode in ('good','guarded','damped'):
  name='endpoint_'+('structured_' if structured else 'unstructured_')+mode;root=project(roots) if structured else deepcopy(roots);current=deepcopy(root);log=[]
  for item in D['accepted_secants']:
   q=item['inputs'];s=displacement(q);candidate={side:{key:good(current[side][key],s,endpoint_y(q['previous'],q['accepted'],side),S[side] if structured else tuple(AXES)) for key in L} for side in S}
   alpha,rounding=(1.,0) if mode=='good' else ((1.,0) if fits(candidate,root) else (0.,0)) if mode=='guarded' else maximum_alpha(current,candidate,root)
   current=blend(current,candidate,alpha);log.append({'event':item['event'],'alpha':alpha,'validation_required':alpha<1.,'boundary_nextafter_steps':rounding,'cumulative_root_envelope_passed':fits(current,root)})
  policies[name]=current;logs[name]=log
policies['frozen_initial']=roots;policies['legacy_aggregate_good']=deepcopy(policies['endpoint_unstructured_good'])
base=policies['endpoint_structured_good'];partial=deepcopy(base)
for side in S:
 for key in L:partial[side][key][:,:5]=held[side][key][:,:5]
policies['partial_0_to_4']=partial;roles={name:'retrospective_update_policy' for name in policies};roles['partial_0_to_4']='target-information hybrid; axes5/6 stale'
for radius,words in D['fixed_directions'].items():
 direction=tuple(float.fromhex(x) for x in words);fixed=deepcopy(base)
 for side in S:
  for key in L:
   action=tuple(math.fsum(float(held[side][key][i,j])*direction[j] for j in AXES) for i in range(6));fixed[side][key]=good(base[side][key],direction,action,S[side])
 name='directional_'+radius;policies[name]=fixed;roles[name]='target-information one-direction fit; no validation outside that subspace'
policies['full_observed']=held;roles['full_observed']='target-information full reference; zero error by construction'
base_scaled=np.array(scaled(D['baseline']));rows=[]
for name,model in policies.items():
 combined={key:canonical[key] if name=='legacy_aggregate_good' else residual(model,key) for key in L};metrics={}
 for source in ('left','right','residual'):
  per_level={}
  for key in L:
   matrix=combined[key] if source=='residual' else model[source][key];target=residual(held,key) if source=='residual' else held[source][key];error=matrix-target
   columns=[{'axis':j,'error_SI':[math.hypot(*(float(error[i,j])*G[b] for i in range(3*b,3*b+3))) for b in range(2)],'relative_error':[math.hypot(*(float(error[i,j]) for i in range(3*b,3*b+3)))/norm if (norm:=math.hypot(*(float(target[i,j]) for i in range(3*b,3*b+3))))>0 else None for b in range(2)]} for j in AXES]
   groups={group:[float(np.linalg.norm(error[3*b:3*b+3,axes]))*G[b] for b in range(2)] for group,axes in GROUPS.items()}
   values=np.linalg.svd(matrix,compute_uv=False);per_level[key]={'column_errors':columns,'group_errors_SI':groups,'all_columns_error_SI':[float(np.linalg.norm(error[3*b:3*b+3]))*G[b] for b in range(2)],'gate_scaled_singular_values':values.tolist(),'gate_scaled_condition':float(values[0]/values[-1]) if values[-1]>0 else None,'SI_block_singular_values':[np.linalg.svd(matrix[3*b:3*b+3]*G[b],compute_uv=False).tolist() for b in range(2)]}
  metrics[source]=per_level
 directions={}
 for radius,words in D['fixed_directions'].items():
  z=np.array([float.fromhex(x) for x in words]);directions[radius]={}
  for key in L:
   err=(combined[key]-residual(held,key))@z;pred=base_scaled+combined[key]@z
   directions[radius][key]={'affine_direction_error_SI':[math.hypot(*err[3*b:3*b+3])*G[b] for b in range(2)],'predicted_residual_norms_SI':[math.hypot(*pred[3*b:3*b+3])*G[b] for b in range(2)],'not_a_physical_prediction_validation':True}
 rows.append({'method':name,'role':roles[name],'metrics':metrics,'fixed_direction_scores':directions,'updates':logs.get(name,[]),'physical_rank':None})
source_after={path:digest(R/path) for path in D['source_map']};assert source_after==D['source_map']
output={'schema':'ariadna-e47-retrospective-learning-benchmark-v1','protocol_sha256':digest(O/'protocol.json'),'addendum_sha256':digest(O/'protocol-addendum.json'),'inputs_sha256':digest(O/'inputs.json'),'script_sha256':digest(Path(__file__)),'runtime':{'python':sys.version,'numpy':np.__version__,'blas_thread_env':{key:os.environ.get(key) for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS')},'nice':os.getpriority(os.PRIO_PROCESS,0)},'legacy_four_updates_exact':legacy_checks,'initial_endpoint_aggregate_difference_max_gate_units':{key:float(np.max(np.abs(residual(roots,key)-np.array(initial[key])))) for key in L},'legacy_endpoint_aggregate_difference_max_gate_units':{key:float(np.max(np.abs(residual(policies['endpoint_unstructured_good'],key)-canonical[key]))) for key in L},'root_envelope':bounds,'policies':rows,'source181_unchanged':True,'first_proposal_unchanged':digest(Path(D['selected_proposal_descriptor']['path']))==D['selected_proposal_descriptor']['sha256'],'new_native_integrations':0,'claims_consumed':0,'new_328_sweep':False,'physical_validation':False,'elapsed_s':time.monotonic()-start,'limitations':['Retrospective known case6 diagnostics, not blinded prospective comparison.','Learning policies use same historical controls/secants; heldout target enters only scores and explicitly labelled information comparators.','Old root envelope can reject genuine curvature; no guarantee of best derivative accuracy.','Endpoint decomposition is reconstructed, not an extra historical legacy authority.','Directional agreement is by construction and valid only for the measured direction.','No current or lost closed-speed physical rank or mission feasibility is inferred.']}
assert output['first_proposal_unchanged']
with (O/'results.json').open('x') as stream:json.dump(output,stream,sort_keys=True,indent=2,allow_nan=False);stream.write('\n')
print(json.dumps({'path':str(O/'results.json'),'policy_count':len(rows),'elapsed_s':output['elapsed_s'],'legacy_exact':legacy_checks,'source181_unchanged':True,'native_integrations':0},sort_keys=True))

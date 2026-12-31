"""Cold-replay final helper04 against actual immutable pre-full inputs."""
from pathlib import Path
import ast,hashlib,json,runpy,sys
RUN=Path(__file__).resolve().parent;WORK=RUN.parent;REPO=Path('/Users/agrudin/dev/my/ariadna')
BOUND=WORK/'pareto-successor-preparation-01/bound-selected-184-04';OWNER=WORK/'qualification-repository-owner-01';INSTALL=WORK/'qualification-owner-installation-01'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_bytes());pin=lambda p:{'path':str(p),'sha256':sha(p)}
encode=lambda x:(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii')
write=lambda p,x:p.open('xb').write(encode(x))
assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,14)
inv=read(RUN/'source-review-01/data/inventory.json');old=read(RUN/'result.json');pre=read(RUN/'preexecution-review.json')
assert {str(p.relative_to(REPO)):sha(p) for p in sorted((REPO/'src/space_nav').rglob('*.py'))}==inv['inputs']['sources']==pre['sources']
assert len(inv['inputs']['sources'])==184
materialization=read(BOUND/'materialization.json')
for name,desc in materialization['files'].items():
 p=BOUND/name;assert sha(p)==desc['sha256']
 if p.suffix=='.py':ast.parse(p.read_text(),filename=str(p))
retainer=runpy.run_path(str(BOUND/'retain-e47.py'),run_name='pre_full_current_owner_guard')
controller=REPO/'scripts/e47_qualification_owner.py';assert sha(controller)=='960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc'
m=runpy.run_path(str(controller),run_name='pre_full_current_owner_replay');m['configure_installation'](INSTALL)
e=OWNER/'diagnostic-evidence-04.json';c=OWNER/'core-qualified-01/proof.json'
assert sha(e)=='e1ca04d97bba39eb08f8675035b6b87f6f1708946ffde925aa10b6db06321be6'
assert sha(c)=='4b9e7338e695354074e66a4847dec4a8f592c24154250a9716a9b63620ffc363'
evidence=m['evidence'](e);assert set(evidence['cases'])=={'boundary','explicit_cancel','descendant_cancel'}
assert evidence['implementation']==m['implementation_pins']()
assert m['component_proof'](c,inv['inputs']['sources'])==pin(c)
proof=read(c);native=evidence['implementation']['native_binary']
assert native['sha256']=='fbb19d42f8abf6fa01351661a7fc96cfd1b3e7e1c14a43d322a68d847f648326'
plans=0
for casepin in proof['cases'].values():
 assert pin(Path(casepin['path']))==casepin
 case=read(Path(casepin['path']))
 found=[x for x in case['artifacts'] if Path(x['path']).name=='plan.json'];assert found
 for item in found:
  p=Path(item['path']);assert pin(p)==item and read(p)['interactive_app_identity']['executable']==native['path'];plans+=1
assert m['scientific_runtime']()==inv['inputs']['runtime'] and m['owner'].runtime()==inv['lifecycle_runtime']
full_like=read(OWNER/'full-like-snapshot-check-04.json');assert full_like['all_checks_true'] and all(full_like['checks'].values())
assert full_like['actual_inventory']==pin(RUN/'source-review-01/data/inventory.json')
assert full_like['controller']==pin(controller) and full_like['component_proof']==pin(c) and full_like['diagnostic_evidence']==pin(e)
assert pin(Path(full_like['snapshot']['path']))==full_like['snapshot']
for item in old['retained_inputs'].values():assert pin(Path(item['path']))==item
for item in old['actual_processes'].values():assert pin(Path(item['path']))==item
claims=Path('/Users/agrudin/ariadna/e46-state/claims')
assert {str(p.relative_to(claims)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(claims.rglob('*')) if p.is_file()}==pre['permanent_claims_before']
assert not any(n.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'} for n in sys.modules)
replay={'schema':'ariadna-final-repository-owner-pre-full-cold-replay-v2','passed':True,'controller':pin(controller),'installation':str(INSTALL),'native_binary':native,'diagnostic_evidence':pin(e),'component_proof':pin(c),'all_three_final_diagnostic_cases_recomputed_from_raw':True,'fresh_maintained_five_case_qualification_replayed':True,'all_component_case_plans_match_final_native_path':True,'component_case_plans':plans,'scientific_runtime_matches_actual_inventory':True,'owner_runtime_matches_actual_inventory':True,'source_count':184,'source_sha256':old['source_sha256'],'full_like_snapshot_check':pin(OWNER/'full-like-snapshot-check-04.json'),'full_like_snapshot':full_like['snapshot'],'old_f41_owner_replay_superseded_for_full_gate':True,'scientific_imports':[],'claims_consumed':0,'physical_integrations':0,'canonical_writes':0}
write(RUN/'owner-final-replay-04.json',replay)
current={**old,'schema':'ariadna-e47-genuine-current184-pre-full-result-v2','prior_actual_scope_result':pin(RUN/'result.json'),'final_owner_cold_replay':pin(RUN/'owner-final-replay-04.json'),'current_bound_adapters':pin(BOUND/'materialization.json'),'root_source_api_review':pin(RUN/'source-review-01/data/source-api-review.json'),'all_source184_genuine_receipts_preserved':True,'full_gate_helper_is_current960573_with_fresh04':True}
write(RUN/'result-04.json',current)
print(json.dumps({'passed':True,'current_result':pin(RUN/'result-04.json'),'current_owner_replay':pin(RUN/'owner-final-replay-04.json'),'helper_sha256':sha(controller),'diagnostic04_sha256':sha(e),'native_binary_sha256':native['sha256'],'full_qualification_completed':False,'claims_consumed':0,'physical_integrations':0},sort_keys=True))

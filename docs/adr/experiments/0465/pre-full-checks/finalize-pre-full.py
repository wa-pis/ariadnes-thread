"""Finalize external actual pre-full receipts; never retain Q or launch work."""
from pathlib import Path
import ast,hashlib,json,runpy,sys
RUN=Path(__file__).resolve().parent
WORK=RUN.parent
REPO=Path('/Users/agrudin/dev/my/ariadna')
BOUND=WORK/'pareto-successor-preparation-01/bound-selected-184-03'
OWNER=WORK/'qualification-repository-owner-01'
INSTALL=WORK/'qualification-owner-installation-01'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
encode=lambda x:(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii')
read=lambda p:json.loads(p.read_bytes())
pin=lambda p:{'path':str(p),'sha256':sha(p)}
write=lambda p,x:p.open('xb').write(encode(x))
assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,14)
pre=read(RUN/'preexecution-review.json');inv=read(RUN/'source-review-01/data/inventory.json')
seed=read(RUN/'seed-01/result.json');cold=read(RUN/'cold-01/result.json');frozen=read(RUN/'frozen-admission-01/result.json')
processes={name:read(RUN/(name+'-process.process.json')) for name in ('assemble','cold','frozen','inventory')}
assert all(p['raw_wait_status']==p['returncode']==0 for p in processes.values())
assert all((RUN/(name+'-process.stderr')).read_bytes()==b'' for name in processes)
assert all(r['passed'] is True for r in (seed,cold,frozen))
assert frozen['initial_state_unchanged'] is frozen['source_runtime_unchanged'] is True
assert frozen['native_dispatches']==frozen['optimizer_calls']==frozen['claims']==frozen['canonical_writes']==0
assert frozen['scientific_imports']==frozen['forbidden_import_attempts']==[]
assert frozen['source_count']==seed['candidate_sources_count']==len(inv['inputs']['sources'])==184
assert frozen['source_sha256']==seed['candidate_sources_sha256']==cold['source_digest']==pre['source_sha256']
assert all(read(RUN/dirname/'inputs-before.json')==read(RUN/dirname/'inputs-after.json')==inv['inputs'] for dirname in ('seed-01','frozen-admission-01'))
assert read(RUN/'seed-01/initial.json')==read(RUN/'frozen-admission-01/initial.json')
assert frozen['static_seed_result']==pin(RUN/'seed-01/result.json')
assert frozen['proposal']==pin(RUN/'cold-01/proposal/proposal.json')
assert frozen['lineage']==seed['lineage']
for key in ('seed','prefix','seed_review'):assert pin(Path(seed['lineage'][key]['path']))==seed['lineage'][key]
claims=Path('/Users/agrudin/ariadna/e46-state/claims')
assert {str(p.relative_to(claims)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(claims.rglob('*')) if p.is_file()}==pre['permanent_claims_before']
assert {str(p.relative_to(REPO)):sha(p) for p in sorted((REPO/'src/space_nav').rglob('*.py'))}==pre['sources']
materialization=read(BOUND/'materialization.json')
for name,desc in materialization['files'].items():
 path=BOUND/name;assert sha(path)==desc['sha256']
 if path.suffix=='.py':ast.parse(path.read_text(),filename=str(path))
 if path.suffix=='.json':read(path)
retainer=runpy.run_path(str(BOUND/'retain-e47.py'),run_name='pre_full_read_only_owner_replay')
controller=REPO/'scripts/e47_qualification_owner.py'
assert sha(controller)=='f41bd0c621d271685d0aade66adbbfa0d9573e11b9bf281673c8d9ba7fd22615'
module=runpy.run_path(str(controller),run_name='pre_full_final_owner_cold_replay')
module['configure_installation'](INSTALL)
evidence_path=OWNER/'diagnostic-evidence-03.json';component_path=OWNER/'core-qualified-01/proof.json'
assert sha(evidence_path)=='06b36c8da594bc7a4b8631498bcc797e8dfe097c19f6f2d2fff747ca74aaf7c1'
assert sha(component_path)=='4b9e7338e695354074e66a4847dec4a8f592c24154250a9716a9b63620ffc363'
evidence=module['evidence'](evidence_path)
assert set(evidence['cases'])=={'boundary','explicit_cancel','descendant_cancel'}
assert module['component_proof'](component_path,inv['inputs']['sources'])==pin(component_path)
assert module['scientific_runtime']()==inv['inputs']['runtime'] and module['owner'].runtime()==inv['lifecycle_runtime']
assert evidence['implementation']==module['implementation_pins']()
full_like=read(OWNER/'full-like-snapshot-check.json')
assert full_like['all_checks_true'] and all(full_like['checks'].values())
assert full_like['actual_inventory']==pin(RUN/'source-review-01/data/inventory.json')
assert full_like['controller']==pin(controller) and full_like['component_proof']==pin(component_path) and full_like['diagnostic_evidence']==pin(evidence_path)
assert not any(n.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'} for n in sys.modules)
write(RUN/'owner-final-replay.json',{'schema':'ariadna-final-repository-owner-pre-full-cold-replay-v1','passed':True,'controller':pin(controller),'installation':str(INSTALL),'native_binary':evidence['implementation']['native_binary'],'diagnostic_evidence':pin(evidence_path),'component_proof':pin(component_path),'all_three_diagnostic_cases_recomputed_from_raw':True,'fresh_maintained_five_case_qualification_replayed':True,'scientific_runtime_matches_actual_inventory':True,'owner_runtime_matches_actual_inventory':True,'full_like_snapshot_check':pin(OWNER/'full-like-snapshot-check.json'),'source_count':184,'source_sha256':pre['source_sha256'],'scientific_imports':[],'claims_consumed':0,'physical_integrations':0,'canonical_writes':0})
review_path=RUN/'source-review-01/data/source-api-review.json';review=read(review_path)
assert review['compatibility']==inv['source_compatibility'] and all(review[k] is True for k in ('reviewed','passed','physical_helpers_settings_and_gates_unchanged','numerical_policy_change_explicit'))
staged=RUN/'retained-inputs-01';staged.mkdir()
originals={name:RUN/'seed-01'/name for name in ('accepted-e47-seed.json','checked-prefix.json','seed-review.json')}
originals['proposal.json']=RUN/'cold-01/proposal/proposal.json'
files={}
for name,original in originals.items():
 with (staged/name).open('xb') as f:f.write(original.read_bytes())
 assert (staged/name).read_bytes()==original.read_bytes()
 files[name]={'bytes':original.stat().st_size,'sha256':sha(original),'original':pin(original)}
custody={'schema':'ariadna-e47-scoped-successor-input-custody-v1','source_digest':pre['source_sha256'],'initial_action':'frozen-proposal','actual_static_result':pin(RUN/'seed-01/result.json'),'actual_frozen_proposal_result':pin(RUN/'frozen-admission-01/result.json'),'files':files}
write(staged/'input-custody.json',custody)
proposal=read(RUN/'cold-01/proposal/proposal.json')['proposal']
summary={'schema':'ariadna-e47-genuine-current184-pre-full-result-v1','passed':True,'source_count':184,'source_sha256':pre['source_sha256'],'parent_run':seed['lineage']['parent_run'],'parent_receipt':seed['parent_check'],'parent_countersign':seed['countersign'],'original_parent_custody_unchanged':True,'permanent_claims_unchanged':True,'actual_saved_seed':pin(RUN/'seed-01/result.json'),'actual_cold':pin(RUN/'cold-01/result.json'),'actual_frozen_admission':pin(RUN/'frozen-admission-01/result.json'),'actual_processes':{n:pin(RUN/(n+'-process.process.json')) for n in processes},'metadata_inventory':pin(RUN/'source-review-01/data/inventory.json'),'root_source_api_review':pin(review_path),'final_owner_cold_replay':pin(RUN/'owner-final-replay.json'),'retained_inputs':{name:pin(staged/name) for name in [*originals,'input-custody.json']},'recipe':proposal['objective_kind'],'offset_hex':proposal['offset_hex'],'stage_gaps':[s['certificate']['gap'] for s in proposal['selection']['stages']],'final_gap':proposal['certificate']['gap'],'all_three_genuine_phases_raw_zero':True,'all_three_genuine_phase_stderr_empty':True,'source_runtime_and_initial_state_unchanged':True,'native_dispatches':0,'physical_integrations':0,'physical_validation':False,'claims_consumed':0,'canonical_writes':0,'full_qualification_completed':False,'qualified':False,'retained_execution_authorized':False}
write(RUN/'result.json',summary)
write(RUN/'members.json',{'schema':'ariadna-e47-genuine-current184-pre-full-members-v1','files':{str(p.relative_to(RUN)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(RUN.rglob('*')) if p.is_file()}})
print(json.dumps({'passed':True,'result':pin(RUN/'result.json'),'staged_external_inputs':str(staged),'input_custody_sha256':sha(staged/'input-custody.json'),'final_owner_replay':pin(RUN/'owner-final-replay.json'),'full_qualification_completed':False,'physical_integrations':0,'claims_consumed':0,'canonical_writes':0},sort_keys=True))

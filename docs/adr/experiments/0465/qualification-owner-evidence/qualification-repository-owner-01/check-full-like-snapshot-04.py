"""Metadata-only proof-enabled full-like snapshot; never launches Make."""
import builtins,importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
blocked={'numpy','scipy','tudatpy','spiceypy'};original=builtins.__import__
def guarded(name,*args,**kwargs):
    if name.split('.')[0] in blocked:raise AssertionError('forbidden scientific import '+name)
    return original(name,*args,**kwargs)
builtins.__import__=guarded
W=Path(__file__).resolve().parent;P=W.parent;REPO=Path('/Users/agrudin/dev/my/ariadna')
spec=importlib.util.spec_from_file_location('final_repository_owner',REPO/'scripts/e47_qualification_owner.py')
L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L);L.configure_installation(P/'qualification-owner-installation-01')
intent=L.read(W/'diagnostic-boundary-04/run/intent.json')
intent['component_proof']=L.component_proof(W/'core-qualified-01/proof.json',L.sources())
intent['diagnostic_evidence']=L.filepin(W/'diagnostic-evidence-04.json')
intent['mode']='full';intent['purpose']='IN-MEMORY METADATA SNAPSHOT ONLY; no Make, no frozen full intent or qualification'
L.evidence(intent['diagnostic_evidence']['path'])
snapshot=L.snapshot(intent);L.put(W/'full-like-snapshot-04.json',snapshot)
index=Path(L.git('rev-parse','--git-path','index').decode().strip())
if not index.is_absolute():index=REPO/index
inventory_path=P/'pareto-pre-full-actual-01/source-review-01/data/inventory.json';inventory=L.read(inventory_path)
checks={'actual_git_index_pin':snapshot['index_sha256']==L.filepin(index)['sha256'],'fresh_component_proof_operand':snapshot['external_pins']['component_proof']==intent['component_proof'],'core_operands_present':len([k for k in snapshot['external_pins'] if k.startswith('core_operand_')])>5,'scientific_runtime_matches_actual_inventory':snapshot['scientific_runtime']==inventory['inputs']['runtime'],'owner_runtime_matches_actual_inventory':snapshot['owner_runtime']==inventory['lifecycle_runtime'],'source_inventory_matches_actual_inventory':snapshot['sources']==inventory['inputs']['sources'],'no_scientific_imports':not [k for k in sys.modules if k.split('.')[0] in blocked]}
result={'schema':'ariadna-proof-enabled-full-like-snapshot-check-v1','scope':'metadata-only in-memory full-like intent; actual maintained proof and all raw operands; no full freeze, Make or scientific execution','controller':L.filepin(REPO/'scripts/e47_qualification_owner.py'),'component_proof':intent['component_proof'],'diagnostic_evidence':intent['diagnostic_evidence'],'snapshot':L.filepin(W/'full-like-snapshot-04.json'),'actual_inventory':L.filepin(inventory_path),'checks':checks,'all_checks_true':all(checks.values()),'blocked_scientific_imports':sorted(blocked),'full_launched':False,'physical_integrations':0,'claims_consumed':0}
L.put(W/'full-like-snapshot-check-04.json',result);print(json.dumps(result,sort_keys=True));assert result['all_checks_true']

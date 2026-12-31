"""Metadata-only actual E47 inventory and full-worker runtime comparison."""
from pathlib import Path
from importlib.abc import MetaPathFinder
import hashlib,json,runpy,sys,time
REPO=Path('/Users/agrudin/dev/my/ariadna')
OUT=Path(__file__).resolve().parent/'source-review-01/data'
blocked={'numpy','scipy','tudatpy','spiceypy'}
attempted=[]
class Guard(MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in blocked:
   attempted.append(fullname);raise RuntimeError('metadata-only inventory forbids '+fullname)
sys.meta_path.insert(0,Guard());sys.path.insert(0,str(REPO/'src'))
from space_nav.research_e47 import native_entry,owner
from space_nav.research_e31.tnw_refusal_contract import encode,file_sha256
from space_nav.research_e36.trial import digest
assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,14)
OUT.mkdir(parents=True)
started=time.monotonic()
boundary=native_entry.NativeBoundary();bundle=boundary.saved(REPO)
inventory=native_entry.inventory(REPO,boundary,bundle)
assert len(inventory['inputs']['sources'])==184 and digest(inventory['inputs']['sources'])=='a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
with (OUT/'inventory.json').open('xb') as f:f.write(encode(inventory))
controller=REPO/'scripts/e47_qualification_owner.py'
pin=file_sha256(controller)
module=runpy.run_path(str(controller),run_name='metadata_only_runtime_comparison')
actual_scientific=module['scientific_runtime']();actual_owner=module['owner'].runtime()
assert file_sha256(controller)==pin
assert actual_scientific==inventory['inputs']['runtime']
assert actual_owner==inventory['lifecycle_runtime']==owner.runtime()
assert not attempted and not any(n.split('.')[0] in blocked for n in sys.modules)
result={'schema':'ariadna-e47-full-worker-runtime-inventory-comparison-v1','passed':True,'inventory':{'path':str(OUT/'inventory.json'),'sha256':file_sha256(OUT/'inventory.json')},'controller':{'path':str(controller),'sha256':pin},'source_count':184,'source_sha256':digest(inventory['inputs']['sources']),'scientific_runtime':actual_scientific,'owner_runtime':actual_owner,'scientific_runtime_matches_actual_inventory':True,'owner_runtime_matches_actual_inventory':True,'scientific_imports':[],'forbidden_import_attempts':attempted,'elapsed_s':time.monotonic()-started,'source_api_reviewed':False,'native_dispatches':0,'physical_integrations':0,'claims_consumed':0,'canonical_writes':0}
with (OUT/'runtime-comparison.json').open('xb') as f:f.write(encode(result))
print(json.dumps({'passed':True,'inventory':result['inventory'],'controller':result['controller'],'scientific_runtime_matches_actual_inventory':True,'owner_runtime_matches_actual_inventory':True,'elapsed_s':result['elapsed_s']},sort_keys=True))

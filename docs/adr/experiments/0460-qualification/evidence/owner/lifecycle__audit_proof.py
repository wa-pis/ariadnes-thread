"""Cold standard-library-only replay of actual artificial OS qualification."""
import builtins
import json
import sys
from pathlib import Path
sys.dont_write_bytecode=True
blocked={'numpy','scipy','tudatpy','spiceypy'}
original=builtins.__import__
def guarded(name,*args,**kwargs):
    if name.split('.')[0] in blocked:raise AssertionError('forbidden scientific import '+name)
    return original(name,*args,**kwargs)
builtins.__import__=guarded
repo=Path('/Users/agrudin/dev/my/ariadna');sys.path.insert(0,str(repo/'src'))
from space_nav.research_e47 import owner
folder=Path(sys.argv[1]);proof=folder/'proof.json'
def inventory():return {str(p.relative_to(repo)):owner.file_sha256(p) for p in sorted((repo/'src/space_nav').rglob('*.py'))}
before=inventory(); value=owner.qualification(repo,{'path':str(proof),'sha256':owner.file_sha256(proof)},before);after=inventory()
result={'schema':'ariadna-e47-cold-lifecycle-proof-audit-v1','proof_sha256':owner.file_sha256(proof),'source_inventory_before':before,'source_inventory_after':after,'sources_unchanged':before==after,'blocked_imports':sorted(blocked),'loaded_scientific_modules':[k for k in sys.modules if k.split('.')[0] in blocked],'passed':before==after,'physical_integrations':0,'claims_consumed':0}
(folder/'cold-audit.json').write_bytes(owner.encode(result));assert result['passed'] and not result['loaded_scientific_modules'];print(json.dumps({'passed':True,'proof_sha256':result['proof_sha256'],'sources_unchanged':True}))

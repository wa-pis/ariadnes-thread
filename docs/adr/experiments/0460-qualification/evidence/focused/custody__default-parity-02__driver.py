from pathlib import Path
import builtins,hashlib,json,sys
repo,output=map(Path,sys.argv[1:])
sys.path[:0]=[str(repo/'src'),str(repo/'tests')]
original=builtins.__import__
def guarded(name,*args,**kwargs):
    if name.split('.')[0] in {'tudatpy','spiceypy','scipy'}:raise AssertionError('forbidden physical/optimizer import '+name)
    return original(name,*args,**kwargs)
builtins.__import__=guarded
from test_e46_continuation_controller import setup,analytic_solver
from space_nav.research_e41 import continuation as c
scenarios=('normal','reject-first','native-refusal','profile-refusal','surrogate-stop','unresolved-refresh','cancel-before-t2')
results={}
for scenario in scenarios:
    root=output/scenario
    root.mkdir(parents=True)
    bundle,base,value,store=setup()
    store.reject_first=scenario=='reject-first'
    store.fail_native=scenario=='native-refusal'
    store.fail_profile=scenario=='profile-refusal'
    store.constant_response=scenario=='unresolved-refresh'
    calls=0
    def solver(model,row,dom,radius):
        global calls
        calls+=1
        proposed=analytic_solver(model,row,dom,radius,zero=scenario=='unresolved-refresh' or (scenario=='surrogate-stop' and calls==1))
        if scenario=='cancel-before-t2':(root/'cancel.request').write_text('cancel')
        return proposed
    result=c.drive(root,bundle,base,store,value,solver=solver)
    store.observe=lambda *args:(_ for _ in ()).throw(AssertionError('audit dispatched'))
    store.confirm=lambda *args:(_ for _ in ()).throw(AssertionError('audit confirmed'))
    assert c.audit(root,bundle,base,store)==result
    results[scenario]={'result':result,'calls':store.calls,'confirmations':store.confirmations,'files':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*')) if p.is_file()}}
(output/'result.json').write_text(json.dumps(results,sort_keys=True,indent=2)+'\n')

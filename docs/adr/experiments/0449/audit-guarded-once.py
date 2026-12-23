"""One independent cold saved-only maintained audit; no native imports."""
import builtins,datetime,json,resource,runpy,sys,time
from importlib.abc import MetaPathFinder
from pathlib import Path
parent=Path(__file__).resolve().parent
repo=Path('/Users/agrudin/dev/my/ariadna')
invocation=json.loads((parent/'run-invocation.json').read_bytes())
assert invocation['interruption'] is None
assert json.loads((parent/'run/process.json').read_bytes())['status']=='returned'
args=['space_nav.research_native_epoch','audit',str(parent/'run'),str(repo),'--terminal']
started=datetime.datetime.now(datetime.timezone.utc).isoformat()
with (parent/'audit-dispatch.claim').open('x') as stream:
    json.dump({'started_utc':started,'argv':args,'retry':False},stream,indent=2);stream.write('\n')
blocked={'tudatpy','spiceypy','scipy','numpy'}
attempts=[]
class Cold(MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in blocked:
            attempts.append(fullname)
            raise ImportError('E43 cold audit forbids scientific/native import: '+fullname)
sys.meta_path.insert(0,Cold())
original_import=builtins.__import__
def guarded_import(name,globals=None,locals=None,fromlist=(),level=0):
    if name.split('.')[0] in blocked:
        attempts.append(name)
        raise ImportError('E43 cold audit forbids scientific/native import: '+name)
    return original_import(name,globals,locals,fromlist,level)
builtins.__import__=guarded_import
sys.argv=args
wall,cpu=time.monotonic(),time.process_time()
error=None
try:
    runpy.run_module('space_nav.research_native_epoch',run_name='__main__')
    assert not attempts
    assert not any(name.split('.')[0] in blocked for name in sys.modules)
except BaseException as fault:
    error={'type':type(fault).__name__,'message':str(fault)}
    raise
finally:
    imported=sorted(name for name in sys.modules if name.split('.')[0] in blocked)
    value={'argv':args,'started_utc':started,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'elapsed_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu,
           'maximum_resident_set_size_darwin_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
           'forbidden_import_attempts':attempts,'forbidden_imported_modules':imported,
           'first_error':error,'automatic_retry':False}
    with (parent/'audit-invocation.json').open('x') as stream:
        json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
    print(json.dumps(value,sort_keys=True),flush=True)

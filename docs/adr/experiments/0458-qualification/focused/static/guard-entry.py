from importlib.abc import MetaPathFinder
import json
from pathlib import Path
import resource
import sys
import time
class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy'):
            raise AssertionError('saved entry imported scientific runtime: '+fullname)
sys.meta_path.insert(0, ForbidScience())
assert sys.flags.isolated and sys.flags.dont_write_bytecode
from space_nav.research_e41.continuation_entry import main
start,cpu=time.monotonic(),time.process_time()
main()
assert not any(k.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for k in sys.modules)
print(json.dumps({'scientific_imports':0,'elapsed_s':time.monotonic()-start,'cpu_s':time.process_time()-cpu,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}),flush=True)

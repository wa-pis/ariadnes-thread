import builtins
import datetime
import json
from pathlib import Path
import resource
import runpy
import sys
import time

parent = Path('/private/tmp/ariadna-e42-capture-wqhsl3ja')
repo = Path('/Users/agrudin/dev/my/ariadna')
args = ['space_nav.research_native_epoch', 'audit', str(parent / 'run'), str(repo)]
started = datetime.datetime.now(datetime.timezone.utc).isoformat()
with (parent / 'audit-dispatch.claim').open('x') as stream:
    json.dump({'started_utc': started, 'argv': args, 'retry': False}, stream, indent=2)
    stream.write('\n')
original_import = builtins.__import__
blocked = {'tudatpy', 'spiceypy', 'scipy'}
attempts = []
def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
    if name.split('.')[0] in blocked:
        attempts.append(name)
        raise ImportError('E42 cold audit forbids scientific/native import: ' + name)
    return original_import(name, globals, locals, fromlist, level)
builtins.__import__ = guarded_import
sys.argv = args
wall, cpu = time.monotonic(), time.process_time()
error = None
try:
    runpy.run_module('space_nav.research_native_epoch', run_name='__main__')
except BaseException as fault:
    error = {'type': type(fault).__name__, 'message': str(fault)}
    raise
finally:
    imported = sorted(name for name in sys.modules if name.split('.')[0] in blocked)
    record = {
        'argv': args, 'started_utc': started,
        'ended_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'elapsed_s': time.monotonic() - wall, 'cpu_s': time.process_time() - cpu,
        'maximum_resident_set_size_darwin_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        'forbidden_import_attempts': attempts, 'forbidden_imported_modules': imported,
        'first_error': error, 'automatic_retry': False,
    }
    with (parent / 'audit-invocation.json').open('x') as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps(record, allow_nan=False))

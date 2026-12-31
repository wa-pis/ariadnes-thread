"""Read only birth-checked current descendants of Full03's owned Make."""
import ctypes
import importlib.util
import json
from pathlib import Path
import subprocess
import time

BASE = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
FULL = BASE / 'numerical-ci-qualification-20261230-03'
spec = importlib.util.spec_from_file_location('resource_owner', '/Users/agrudin/dev/my/ariadna/scripts/e47_qualification_owner.py')
assert spec is not None and spec.loader is not None
owner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner)
initial = owner.read(FULL / 'workload-start.json')['identity']
root = owner.identity(initial['pid'])
keys = ('pid', 'ppid', 'birth', 'coalitions')
assert all(root[key] == initial[key] for key in keys)
library = ctypes.CDLL('/usr/lib/libproc.dylib', use_errno=True)
probe = library.proc_listchildpids
probe.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
probe.restype = ctypes.c_int
identities = [root]
offset = 0
while offset < len(identities):
    parent = identities[offset]
    offset += 1
    assert all(owner.identity(parent['pid'])[k] == parent[k] for k in keys)
    capacity = 32
    while True:
        buffer = (ctypes.c_int * capacity)()
        count = probe(parent['pid'], buffer, ctypes.sizeof(buffer))
        found = [int(value) for value in buffer if value > 0]
        assert 0 <= count == len(found), (count, len(found))
        if count < capacity:
            break
        capacity *= 2
    assert all(owner.identity(parent['pid'])[k] == parent[k] for k in keys)
    for pid in found:
        child = owner.identity(pid)
        assert child['ppid'] == parent['pid']
        assert not any(child['pid'] == old['pid'] for old in identities)
        identities.append(child)
for value in identities:
    assert all(owner.identity(value['pid'])[k] == value[k] for k in keys)
argv = ['/bin/ps', '-p', ','.join(str(v['pid']) for v in identities), '-o', 'pid=,ppid=,etime=,time=,%cpu=,rss=,comm=']
process = subprocess.run(argv, capture_output=True, check=False)
assert process.returncode == 0, process.stderr.decode()
record = {'scope': 'Read-only scoped descendants of actual Full03 Make; no global PID enumeration or signals',
          'time_ns': time.time_ns(), 'initial_make': initial, 'identities': identities,
          'ps_argv': argv, 'ps_returncode': process.returncode,
          'ps_stdout': process.stdout.decode(), 'ps_stderr': process.stderr.decode(),
          'same_birth_after': {str(v['pid']): all(owner.identity(v['pid'])[k] == v[k] for k in keys) for v in identities}}
path = BASE / 'pareto-integration-01/full03-owned-resource-02.json'
with path.open('x') as stream:
    json.dump(record, stream, indent=2, sort_keys=True)
    stream.write('\n')
print(json.dumps({'record': str(path), 'owned_processes': len(identities), 'ps_stdout': record['ps_stdout'], 'same_birth_after': record['same_birth_after']}, indent=2))

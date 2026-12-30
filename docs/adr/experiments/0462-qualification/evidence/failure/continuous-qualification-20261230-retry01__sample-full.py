"""Read only this qualification's launchd process descendants and log progress."""
from pathlib import Path
import ctypes as c
import datetime
import json
import time

import psutil

from space_nav.research_e47 import owner

root = Path(__file__).resolve().parent
started = json.loads((root / 'supervisor/observer-start.json').read_bytes())
expected = started['identity']
assert owner.identity(expected['pid']) == expected
library = c.CDLL('/usr/lib/libproc.dylib', use_errno=True)
library.proc_listchildpids.argtypes = [c.c_int, c.c_void_p, c.c_int]
library.proc_listchildpids.restype = c.c_int
queue = [expected['pid']]
rows = []
while queue:
    pid = queue.pop(0)
    try:
        identity = owner.identity(pid)
        process = psutil.Process(pid)
        cpu = process.cpu_times()
        rows.append({'identity': identity, 'status': process.status(),
                     'cpu_user_s': cpu.user, 'cpu_system_s': cpu.system,
                     'rss_bytes': process.memory_info().rss})
        children = (c.c_int * 4096)()
        size = library.proc_listchildpids(pid, children, c.sizeof(children))
        assert 0 <= size < c.sizeof(children)
        for child in children:
            if child > 0:
                try:
                    if owner.identity(child)['ppid'] == pid:
                        queue.append(child)
                except ValueError:
                    pass
    except (ValueError, psutil.NoSuchProcess):
        continue
    assert len(rows) + len(queue) < 4096
assert owner.identity(expected['pid']) == expected
stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
value = {'schema': 'ariadna-e47-full-live-process-sample-v1', 'utc': stamp,
         'monotonic_ns': time.monotonic_ns(), 'root_identity': expected, 'processes': rows,
         'scope': 'Exact launchd observer and children queried by parent PID only; active process CPU/RSS, not completed-tree lifetime totals.',
         'active_cpu_s': sum(row['cpu_user_s'] + row['cpu_system_s'] for row in rows),
         'active_rss_bytes': sum(row['rss_bytes'] for row in rows),
         'checkout_writes': 0, 'scientific_dispatches': 0}
directory = root / 'monitor'
directory.mkdir(exist_ok=True)
path = directory / (str(value['monotonic_ns']) + '.json')
with path.open('x') as output:
    json.dump(value, output, sort_keys=True, indent=2)
    output.write('\n')
print(json.dumps({'sample': str(path), 'utc': stamp,
                  'active_cpu_s': value['active_cpu_s'], 'active_rss_bytes': value['active_rss_bytes'],
                  'pids': [row['identity']['pid'] for row in rows]}, indent=2))

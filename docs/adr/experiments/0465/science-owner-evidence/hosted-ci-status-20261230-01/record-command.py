"""Exclusive raw subprocess capture for this external numerical diagnosis."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time

prefix = Path(sys.argv[1])
argv = sys.argv[2:]
start = time.monotonic()
with prefix.with_suffix('.stdout').open('xb') as stdout:
    with prefix.with_suffix('.stderr').open('xb') as stderr:
        child = subprocess.Popen(argv, stdout=stdout, stderr=stderr)
        pid, status, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
result = {'argv': argv, 'pid': pid, 'raw_wait_status': status,
          'returncode': child.returncode, 'elapsed_s': time.monotonic() - start,
          'cpu_s_host_recorder': usage.ru_utime + usage.ru_stime,
          'maxrss_bytes_host_recorder': usage.ru_maxrss,
          'resource_scope': 'direct host child; excludes virtual-machine process resources',
          'stdout_sha256': hashlib.sha256(prefix.with_suffix('.stdout').read_bytes()).hexdigest(),
          'stderr_sha256': hashlib.sha256(prefix.with_suffix('.stderr').read_bytes()).hexdigest()}
with prefix.with_suffix('.process.json').open('x') as output:
    json.dump(result, output, sort_keys=True, indent=2)
    output.write('\n')
print(json.dumps(result, sort_keys=True))
raise SystemExit(child.returncode)

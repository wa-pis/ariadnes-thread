"""Preserve one command's exact logs and OS-measured child resources; no retry or timeout."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time

prefix = Path(sys.argv[1])
command = sys.argv[2:]
assert command and prefix.parent.is_dir()
started = datetime.now(timezone.utc).isoformat()
start = time.monotonic()
with prefix.with_suffix('.stdout').open('xb') as stdout, prefix.with_suffix('.stderr').open('xb') as stderr:
    child = subprocess.Popen(command, cwd='/Users/agrudin/dev/my/ariadna', stdout=stdout, stderr=stderr)
    with prefix.with_suffix('.started.json').open('x') as stream:
        stream.write(json.dumps({'started_at_utc': started, 'command': command, 'pid': child.pid,
                                 'timeout_added': False, 'retry': False}, sort_keys=True, indent=2) + '\n')
    _, status, usage = os.wait4(child.pid, 0)
    child.returncode = os.waitstatus_to_exitcode(status)
    elapsed = time.monotonic() - start
record = {'schema': 'ariadna-e45-external-process-resources-v1',
          'started_at_utc': started, 'completed_at_utc': datetime.now(timezone.utc).isoformat(),
          'command': command, 'pid': child.pid, 'returncode': child.returncode,
          'elapsed_s': elapsed, 'cpu_user_s': usage.ru_utime,
          'cpu_system_s': usage.ru_stime, 'cpu_total_s': usage.ru_utime + usage.ru_stime,
          'maximum_resident_set_size_bytes': usage.ru_maxrss,
          'rss_definition': 'wait4 child rusage on Darwin; bytes',
          'timeout_added': False, 'retry': False}
with prefix.with_suffix('.resources.json').open('x') as stream:
    stream.write(json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + '\n')
print(json.dumps(record, sort_keys=True), flush=True)
raise SystemExit(child.returncode)

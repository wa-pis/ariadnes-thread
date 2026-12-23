import datetime
import json
from pathlib import Path
import resource
import subprocess
import time

parent = Path('/private/tmp/ariadna-e42-capture-wqhsl3ja')
repo = Path('/Users/agrudin/dev/my/ariadna')
command = [
    '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python', '-IB', '-m',
    'space_nav.research_native_epoch', 'run', str(parent / 'run'), str(repo),
    str(repo / 'docs/adr/experiments/0446-native-epoch-qualification.json'),
    '5ea6bdfd94e7ff6978a2519069ae16871956e298af7fdc62c062c2ef6c0fc0fd',
]
started = datetime.datetime.now(datetime.timezone.utc).isoformat()
with (parent / 'native-dispatch.claim').open('x') as stream:
    json.dump({'started_utc': started, 'command': command, 'retry': False}, stream, indent=2)
    stream.write('\n')
wall = time.monotonic()
print('E42.3 single native diagnostic starting', flush=True)
with (parent / 'run.stdout').open('xb') as stdout, (parent / 'run.stderr').open('xb') as stderr:
    result = subprocess.run(command, cwd=repo, stdout=stdout, stderr=stderr, check=False)
usage = resource.getrusage(resource.RUSAGE_CHILDREN)
record = {
    'command': command, 'cwd': str(repo), 'started_utc': started,
    'ended_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'exit_code': result.returncode, 'elapsed_s': time.monotonic() - wall,
    'child_user_cpu_s': usage.ru_utime, 'child_system_cpu_s': usage.ru_stime,
    'maximum_child_resident_set_size_darwin_bytes': usage.ru_maxrss,
    'ephemeris_query_count': None,
    'ephemeris_query_count_status': 'not instrumented; arc count is not query count',
    'automatic_retry': False,
}
with (parent / 'run-invocation.json').open('x') as stream:
    json.dump(record, stream, indent=2, allow_nan=False)
    stream.write('\n')
print(json.dumps(record, allow_nan=False), flush=True)
raise SystemExit(result.returncode)

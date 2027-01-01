"""Display current passive Full06 progress without printing raw ps hex."""
import json
from pathlib import Path

ROOT = Path('/Users/agrudin/ariadna/e47-implementation-20261229/full06-observations-01')
paths = [p for p in sorted(ROOT.glob('observation-*.json'))
         if (ROOT / p.name.replace('observation-', 'resources-')).is_file()]
if not paths:
    print(json.dumps({'status': 'NO_COMPLETE_OBSERVATION'}))
else:
    path = paths[-1]
    row = json.loads(path.read_bytes())
    resources = json.loads((ROOT / path.name.replace('observation-', 'resources-')).read_bytes())
    ps = next((r for r in reversed(resources['raw_samples']) if r['argv'][0] == '/bin/ps'), None)
    lines = bytes.fromhex(ps['stdout_hex']).decode(errors='replace').splitlines() if ps else []
    print(json.dumps({'observation': path.name, 'utc': row['actual_utc'],
        'percent': row['progress']['last_reported_percent'],
        'markers': row['progress']['pytest_marker_counts'], 'stdout_bytes': row['make_stdout_bytes'],
        'available_bytes': row['disk'].get('statvfs', {}).get('available_bytes'),
        'alive_by_pinned_birth': {k: v['same_birth_alive'] for k, v in row['observations'].items()},
        'terminal_files': {n: row['files_present'][n] for n in ('result.json', 'owner-completion.json', 'native-owner-terminal.json')},
        'last_process_advisory': lines[-1].split()[:7] if lines else []}))

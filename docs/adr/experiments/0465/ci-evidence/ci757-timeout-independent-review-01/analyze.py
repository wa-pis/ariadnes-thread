"""Read retained hosted data only; no tests, network or canonical mutations."""
from collections import defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sys

base = Path('/Users/agrudin/ariadna')
log = base / 'e47-implementation-20261229/ci757-terminal-review-01/portable-log-download-01.stdout'
prior = base / 'ci-performance-20261228/portable-variance-01/run-52577678747/validation-portable-52577678747-1'
starts = []
for line in log.read_text().splitlines():
    match = re.search(r'^(\S+).*CI start: (tests/.+?)\s*$', line)
    if match:
        starts.append((match.group(2), datetime.fromisoformat(match.group(1).replace('Z', '+00:00'))))
times = defaultdict(float)
for line in (prior / 'pytest/events.jsonl').open():
    event = json.loads(line)
    if event['event'] == 'collection':
        selected = event['nodeids']
    if event['event'] == 'report':
        times[event['nodeid']] += event['duration_s']
modules = defaultdict(float)
common = []
new = []
for index, (node, started) in enumerate(starts[:-1]):
    elapsed = (starts[index + 1][1] - started).total_seconds()
    modules[node.split('::')[0]] += elapsed
    (common if node in times else new).append((node, elapsed, times.get(node)))
cut = selected.index(starts[-1][0])
result = {'started_nodes': len(starts), 'last_started': starts[-1][0],
    'log_sha256': hashlib.sha256(log.read_bytes()).hexdigest(),
    'prior_events_sha256': hashlib.sha256((prior / 'pytest/events.jsonl').read_bytes()).hexdigest(),
    'e47_module_seconds': sum(value for name, value in modules.items() if name.startswith('tests/test_e47')),
    'all_new_node_seconds': sum(value for node, value, old in new),
    'matched_start_interval_s': sum(value for node, value, old in common),
    'prior_matched_phase_s': sum(old for node, value, old in common),
    'prior_tail_nodes': len(selected) - cut,
    'prior_tail_phase_s': sum(times[node] for node in selected[cut:]),
    'limits': 'Historical reference; different revisions/runners and scopes, no duration bound or causal attribution.'}
output = Path(sys.argv[1])
with output.open('x') as stream:
    json.dump(result, stream, indent=2, sort_keys=True)
    stream.write('\n')
print(json.dumps(result, indent=2))

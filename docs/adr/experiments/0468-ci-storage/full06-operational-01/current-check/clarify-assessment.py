"""Clarify prose against already saved facts; do not repeat any current probes."""
import hashlib
import json
from pathlib import Path

P = Path(__file__).parent
raw = (P / 'report.json').read_bytes()
assert hashlib.sha256(raw).hexdigest() == '4267a9d85653fa27152543ed476818a34906f6bb31f1323dd045e89c11ea4172'
value = json.loads(raw)
assert all(row['stdout_bytes_delta'] == 0 and not row['child_PID_changed'] for row in value['intervals'])
value['assessment'] = 'Recorded same-child CPU advancement shows active work in the sampled Full06 chain. Within these three samples stdout did not grow and the child did not change. Inspected records give no basis for a complete deadlock or a second real campaign launch.'
value['editorial_correction'] = 'The prior generic assessment mentioned child turnover/stdout progress; actual selected169–171 facts show CPU progress only. All observation/pin checks and raw receipts are unchanged; no probe repeated.'
path = P / 'report-02.json'
with path.open('x') as stream:
    stream.write(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n')
print(json.dumps({'report': {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}, 'original_actual_review_unchanged': True}, sort_keys=True))

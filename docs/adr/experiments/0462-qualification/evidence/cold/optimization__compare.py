"""Offline E46/E47 comparison using the authenticated retained projection."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import time

from space_nav.research_e41 import numerics as n
from space_nav.research_e47 import optimization as e47

repo = Path('/Users/agrudin/dev/my/ariadna')
source = repo/'docs/adr/experiments/0460/observed-e46.json'
inputs = json.loads(source.read_text())
model, baseline = inputs['model'], inputs['baseline']
dom = n.domain(inputs['center_hex'], inputs['base'], baseline['trial']['epochs'])
records = []
for radius in (8.0, 4.0, 2.0, 1.0, 0.5, 0.03125, 0.0009765625, 0.00048828125):
    for name in ('E46', 'E47'):
        wall, cpu = time.perf_counter(), time.process_time()
        if name == 'E46':
            result = n.solve(model, baseline, dom, radius, balance_blocks=True)
            replay = n.audit_prediction(model, baseline, result, dom)
        else:
            result = e47.solve(model, baseline, dom, radius)
            replay = e47.audit_prediction(model, baseline, result, dom)
        assert result == replay
        records.append({'method': name, 'radius': radius, 'proposal': result,
                        'wall_s': time.perf_counter()-wall, 'cpu_s': time.process_time()-cpu,
                        'physical_position_improvement_m': None,
                        'forecast_position_improvement_m': result.get('fine_reductions', [None])[0]*10.0,
                        'forecast_speed_change_m_s': -result.get('fine_reductions', [None, None])[1]*1e-4})
output = {'schema': 'ariadna-e47-offline-optimization-comparison-v1',
          'input_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
          'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'sources': {str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in (repo/'src/space_nav/research_e47/optimization.py',
                                repo/'src/space_nav/research_e41/numerics.py')},
          'native_integrations': 0, 'claims_consumed': 0, 'forecast_only': True,
          'cost_scope': 'sequential cold-first E46 import; remaining warm; proposal plus independent audit',
          'records': records}
destination = repo/'docs/adr/experiments/0460/optimization-comparison-v2.json'
with destination.open('x') as stream:
    json.dump(output, stream, sort_keys=True, separators=(',', ':'), allow_nan=False)
    stream.write('\n')
print(json.dumps([{'method': r['method'], 'radius': r['radius'], 'admitted': r['proposal']['admitted'],
                  'forecast_position_improvement_m': r['forecast_position_improvement_m'],
                  'forecast_speed_change_m_s': r['forecast_speed_change_m_s'],
                  'wall_s': r['wall_s'], 'cpu_s': r['cpu_s']} for r in records], indent=2))

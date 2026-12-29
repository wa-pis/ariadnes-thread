"""Repeat the declared eight-radius comparison on final production sources."""
from __future__ import annotations

import hashlib
import importlib.abc
import json
from pathlib import Path
import sys
import time


class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'tudatpy', 'spiceypy'}:
            raise AssertionError('forbidden native import '+fullname)


sys.meta_path.insert(0, Guard())
from space_nav.research_e41 import numerics as n
from space_nav.research_e47 import optimization as e47, model as structured

root = Path(__file__).resolve().parent
repo = Path('/Users/agrudin/dev/my/ariadna')
source = repo/'docs/adr/experiments/0460/observed-e46.json'
inputs = json.loads(source.read_bytes())
baseline = inputs['baseline']
legacy_model = inputs['model']
new_model = structured.from_legacy(legacy_model)
assert all(new_model[key] == legacy_model[key] for key in ('fine', 'coarse', 'noise'))
dom = n.domain(inputs['center_hex'], inputs['base'], baseline['trial']['epochs'])
before = {str(path.relative_to(repo)):hashlib.sha256(path.read_bytes()).hexdigest()
          for path in sorted((repo/'src/space_nav').rglob('*.py'))}
records = []
for radius in (8.0, 4.0, 2.0, 1.0, 0.5, 0.03125, 0.0009765625, 0.00048828125):
    for name in ('E46', 'E47'):
        wall, cpu = time.perf_counter(), time.process_time()
        if name == 'E46':
            result = n.solve(legacy_model, baseline, dom, radius, balance_blocks=True)
            replay = n.audit_prediction(legacy_model, baseline, result, dom)
        else:
            result = e47.solve(new_model, baseline, dom, radius)
            replay = e47.audit_prediction(new_model, baseline, result, dom)
        assert result == replay
        records.append({'method':name,'radius':radius,'proposal':result,
                        'wall_s':time.perf_counter()-wall,'cpu_s':time.process_time()-cpu,
                        'physical_position_improvement_m':None,
                        'forecast_position_improvement_m':result['fine_reductions'][0]*10.0,
                        'forecast_speed_change_m_s':-result['fine_reductions'][1]*1e-4})
after = {str(path.relative_to(repo)):hashlib.sha256(path.read_bytes()).hexdigest()
         for path in sorted((repo/'src/space_nav').rglob('*.py'))}
output = {'schema':'ariadna-e47-final-offline-optimization-comparison-v1',
          'input_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
          'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'sources_before':before,'sources_after':after,'sources_unchanged':before==after,
          'matrices_and_noise_identical':True,'native_integrations':0,'claims_consumed':0,
          'forecast_only':True,'cost_scope':'proposal plus audit; first E46 includes imports, remaining calls warm; one BLAS thread',
          'records':records,'passed':before==after and all(r['proposal']['admitted'] for r in records if r['method']=='E47')}
with (root/'comparison.json').open('x') as stream:
    json.dump(output,stream,sort_keys=True,separators=(',',':'),allow_nan=False)
    stream.write('\n')
print(json.dumps({'passed':output['passed'],'records':len(records),'sources_unchanged':before==after,
                  'E47_position_gains_m':[r['forecast_position_improvement_m'] for r in records if r['method']=='E47']},indent=2))

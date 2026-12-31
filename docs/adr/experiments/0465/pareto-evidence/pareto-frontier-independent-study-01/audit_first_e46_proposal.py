"""Authenticate and recompute the retained original E47 radius-1.5 proposal."""
import hashlib
import importlib.util
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('independent_old_arithmetic',OUT/'audit_original_comparison.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
data=a.read('docs/adr/experiments/0460/observed-e46.json')
packet=a.read('docs/adr/experiments/0460-qualification/cold-saved/proposal/proposal.json')
assert packet['input_sha256']==a.PINS[0]['sha256']
p=packet['proposal'];assert p['radius']==1.5
record={'method':'E47','radius':1.5,'proposal':p}
audit=a.audit(data,record)
output={'schema':'ariadna-independent-retained-e47-e46-center-first-proposal-audit-v1',
    'audit':audit,'passed':audit['passed'],'proposal':p,'inputs':a.PINS,
    'fine_forecast_position_gain_m':p['fine_reductions'][0]*10.,
    'fine_forecast_speed_gain_m_s':p['fine_reductions'][1]*1e-4,
    'coarse_forecast_position_gain_m':p['coarse_reductions'][0]*10.,
    'coarse_forecast_speed_gain_m_s':p['coarse_reductions'][1]*1e-4,
    'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'physical_integrations':0,'claims_consumed':0,'project_imports':0}
(OUT/'retained-first-e46-center-proposal-independent-audit.json').write_text(json.dumps(output,indent=2,sort_keys=True)+'\n')
assert audit['passed']
print(json.dumps(audit,indent=2))

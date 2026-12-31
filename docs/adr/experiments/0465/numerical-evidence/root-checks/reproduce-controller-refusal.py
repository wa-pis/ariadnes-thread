"""Finite artificial controller reproduction; no native evaluator or claims."""
import json
from pathlib import Path
import sys

repo = Path('/Users/agrudin/dev/my/ariadna')
sys.path.insert(0, str(repo / 'tests'))
from space_nav.research_e41 import continuation, numerics as n
from space_nav.research_e47 import optimization, native_entry as entry
from test_e47_model import _fixture
from test_e47_policy import EndpointStore

root = Path(sys.argv[1])
assert not root.exists()
response, _, _ = _fixture()
center = n.words((0., 0., 200., 0., 0., 200., 0.))
base = {'seed': {'initial_mass_kg_hex': (2000.).hex(), 'dry_mass_kg_hex': (500.).hex()},
        'mass_rate': (1.).hex()}
bundle = {'anchor': {'epochs_tdb_s_hex': n.words((0., 200., 1000., 9800., 10000.))}}
store = EndpointStore(center, bundle, base)
store.records['baseline-T3']['frozen'] = store.records['baseline-T2']['row']['cutoff']
store.records['baseline-T3']['row']['cutoff'] = store.records['baseline-T2']['row']['cutoff']
initial = {'center_hex': center, 't2': 'baseline-T2', 't3': 'baseline-T3',
           'model': response, 'radius_hex': (2.).hex()}
dom = continuation._domain(center, bundle, base)
proposal = optimization.solve(response, store.row('baseline-T2'), dom, 2.)
result = continuation.drive(root, bundle, base, store, initial,
    solver=entry._solver(proposal, follow=True),
    policy=entry.execution_policy({'schema': entry.CONTINUOUS_SCHEMA}))
(root / 'artificial-observations.json').write_text(json.dumps(store.records, indent=2)+'\n')
print(json.dumps(result, indent=2))
for path in sorted((root / 'events').glob('*.json')):
    event = entry.read(path)
    if 'proposal' in event:
        p = event['proposal']
        print(path.name, p['initial_norms'], p['admitted'], p.get('reason'),
              [(s['problem']['kind'], s['certificate']['feasible'], s['certificate']['gap'])
               for s in p.get('selection', {}).get('stages', [])])

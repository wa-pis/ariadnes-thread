"""No-optimizer/no-native E47 model comparison on the measured E46 case6."""
import builtins
import hashlib
import json
from pathlib import Path
import resource
import time

started = time.monotonic()
cpu = time.process_time()
original_import = builtins.__import__
attempted = []


def guard(name, *args, **kwargs):
    if name.split('.')[0] in ('numpy', 'scipy', 'spiceypy', 'tudatpy'):
        attempted.append(name)
        raise AssertionError('forbidden scientific import ' + name)
    return original_import(name, *args, **kwargs)


builtins.__import__ = guard
from space_nav.research_e47 import model as m

root = Path('/Users/agrudin/ariadna/e46-convergence-analysis-20261229/snapshots')
observed_path = root / 'recovery_derived/event-00000005.compact.json'
surrogate_path = root / 'recovery/events/event-00000003.json'
old = json.loads(observed_path.read_bytes())['model']
surrogate = json.loads(surrogate_path.read_bytes())['next_model']
converted = m.from_legacy(old)
assert m.audit(converted) == converted
comparison = m.compare_with_observed(surrogate, converted)
result = {'schema': 'ariadna-e47-saved-endpoint-comparison-v1',
    'model_source_sha256': hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest(),
    'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'observed_conversion_admitted': converted['admitted'],
    'legacy_matrices_exactly_preserved': all(converted[k] == old[k] for k in ('fine', 'coarse')),
    'inputs': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (observed_path, surrogate_path)},
    'comparison': comparison, 'forbidden_imports': attempted,
    'physical_integrations': 0, 'claims_consumed': 0,
    'wall_s': time.monotonic() - started, 'cpu_s': time.process_time() - cpu,
    'rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
output = Path('/Users/agrudin/ariadna/e47-implementation-20261229/model/saved-response-check.json')
output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps({key: value for key, value in result.items() if key != 'comparison'}, indent=2))
print('suspect_axes', comparison['suspect_axes'])
for row in comparison['metrics']:
    if row['level'] == 'fine' and row['block'] == 0:
        print('fine position axis', row['axis'], 'relative error', row['relative_error'])

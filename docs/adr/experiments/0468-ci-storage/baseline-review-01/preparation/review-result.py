"""Read-only result check; no collection, pytest or project import."""
import ast
import hashlib
import json
from pathlib import Path

P = Path(__file__).parent
B = P.parent
R = Path('/Users/agrudin/dev/my/ariadna')


def sha(path):
    assert path.is_file() and not path.is_symlink()
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pin(path):
    return {'path': str(path), 'sha256': sha(path)}


def read(path):
    sha(path)
    return json.loads(path.read_text())


old = read(P / 'prior-reviewed-weights.json')
new = read(P / 'reviewed-weights-03.json')
assert sha(P / 'prior-reviewed-weights.json') == 'ba5b79243e03276ac1eb3d383ce34fb3d2d16713417a795a688ea0a2f1806f3f'
assert sha(P / 'reviewed-weights-03.json') == '06d22acba1b1d564316036a601be09b3403c1b505885f2ce6aeffd354f8bf200'
assert all(new[key] == old[key] for key in old if key not in ('baseline_portable_count', 'baseline_portable_sorted_sha256', 'baseline_rebinding'))
assert new['baseline_rebinding']['previous_rebinding'] == old['baseline_rebinding']
assert new['baseline_rebinding']['original_weights'] == pin(P / 'prior-reviewed-weights.json')
assert old['baseline_portable_count'] == 12934 and new['baseline_portable_count'] == 12949
assert new['baseline_rebinding']['previous_baseline_count'] == 12934
assert new['baseline_rebinding']['previous_baseline_sorted_sha256'] == old['baseline_portable_sorted_sha256']
counts, extra = {}, {}
inputs = []
for lane in ('all', 'portable', 'live', 'archive'):
    previous_pin = old['baseline_rebinding']['inputs'][lane]['inventory']
    prior = Path(previous_pin['path'])
    assert pin(prior) == previous_pin
    current = B / 'full05-fixture-cow-fix-integration-01/collections' / (lane + '.after')
    a, b = prior.read_text().splitlines(), current.read_text().splitlines()
    assert len(set(a)) == len(a) and len(set(b)) == len(b) and set(a) <= set(b)
    extra[lane] = sorted(set(b) - set(a))
    counts[lane] = len(b)
    inputs.extend([pin(prior), pin(current)])
assert counts == {'all': 13481, 'portable': 12949, 'live': 532, 'archive': 53}
assert extra['all'] == extra['portable'] == new['baseline_rebinding']['incremental_new_nodes']
assert len(extra['portable']) == 15 and not extra['live'] and not extra['archive']
assert all(node.split('::', 1)[0] == 'tests/test_immutable_test_template.py' for node in extra['portable'])
assert len(new['baseline_rebinding']['new_nodes']) == 51
raw = read(P / 'rebind-03-process.process.json')
assert raw['raw_wait_status'] == raw['returncode'] == 0
for stream in ('stdout', 'stderr'):
    assert sha(P / ('rebind-03-process.' + stream)) == raw[stream + '_sha256']
stdout = read(P / 'rebind-03-process.stdout')
assert stdout['external_weights'] == pin(P / 'reviewed-weights-03.json')
assert stdout['actual_incremental_additions'] == 15 and stdout['actual_additions_from_original_CI758'] == 51
functions = lambda f: {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(f.read_text()).body if isinstance(n, ast.FunctionDef)}
before = functions(P / 'original-rebind-02.py')
after = functions(P / 'rebind-portable-baseline-03.py')
assert set(before) == set(after)
assert all(before[name] == after[name] for name in before if name != 'main')
historical = read(B / 'numerical-ci-qualification-20261231-05/before.json')['files']
algorithms = []
for relative in ('scripts/ci_runner.py', 'scripts/ci_shards.py', 'scripts/ci_shard_evidence.py'):
    path = R / relative
    assert sha(path) == historical[relative]['sha256']
    algorithms.append(pin(path))
report = {'passed': True, 'scope': 'Actual external baseline rebinding, preserving CI758 and previous12934 whole inventory; no CI/execution authority.', 'source': pin(P / 'rebind-portable-baseline-03.py'), 'original_source': pin(P / 'original-rebind-02.py'), 'previous_weights': pin(P / 'prior-reviewed-weights.json'), 'external_weights': pin(P / 'reviewed-weights-03.json'), 'actual_raw': pin(P / 'rebind-03-process.process.json'), 'counts': counts, 'incremental_nodes': extra['portable'], 'incremental_count': 15, 'all51_added_from_original_CI758_preserved': True, 'all359_scheduling_weight_entries_unchanged': len(old['weights_s']) == len(new['weights_s']) == 359 and old['weights_s'] == new['weights_s'], 'other_top_level_cost_policy_reference_fields_unchanged': True, 'previous_provenance_nested_exactly': True, 'all4_lane_input_pins': inputs, 'unchanged_scheduling_sources': algorithms, 'collection_not_repeated': True, 'canonical_writes': False, 'limits': ['Relative recorded scripts/ci_runner.py argv is explicitly bound to pinned current repository runner source; the original recorder does not serialize its cwd.', 'Original previous weights are retained at an immutable external snapshot, avoiding a stale canonical descriptor after adoption.', 'Collection establishes inventory only; actual hostedCI and full qualification outcomes are not inferred.']}
(P / 'review-report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({'passed': True, 'report': pin(P / 'review-report.json')}))

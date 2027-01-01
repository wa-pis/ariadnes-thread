"""Saved-data/source-only review of the genuine extended portable baseline."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
R = Path('/Users/agrudin/dev/my/ariadna')
P = B / 'ci-portable-sharding-preparation-02'
I = B / 'ci-shard-integration-actual-01'
O = B / 'ci-portable-baseline-independent-review-01'
A = B / 'ci758-portable-analysis-01/artifact'


def pin(path):
    assert path.is_file() and not path.is_symlink(), str(path)
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def digest(value):
    return hashlib.sha256((json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')).hexdigest()


def capture(prefix):
    process = load(Path(str(prefix) + '.process.json'))
    assert process['raw_wait_status'] == process['returncode'] == 0
    rows = {name: pin(Path(str(prefix) + '.' + name)) for name in ('process.json', 'stdout', 'stderr')}
    assert rows['stdout']['sha256'] == process['stdout_sha256']
    assert rows['stderr']['sha256'] == process['stderr_sha256'] and rows['stderr']['bytes'] == 0
    return process, rows


held = load(P / 'held-source-pins.json')
for name in ('scripts/ci_shards.py', 'scripts/ci_shard_evidence.py', 'tests/test_ci_shards.py',
             'tests/test_ci_observability.py', 'tests/test_ci_performance.py', '.github/workflows/ci.yml'):
    assert pin(R / name)['sha256'] == held[name]['sha256']
helper = P / 'rebind-portable-baseline-02.py'
assert pin(helper)['sha256'] == '4e376cca5e4b7c4f0d160e66abd3460ca1801cd447a692e93a564b0c20c737ce'
assert (P / 'rebind-portable-baseline.py').read_text().replace("expected_tail = ['-IB',", "expected_tail = ['-B',") == helper.read_text()
process, collect_raw = capture(I / 'collect-02')
assert process['argv'][1:] == ['-B', str(R / 'scripts/ci_runner.py'), 'collect', '--output', str(I / 'collections')]
rebind, rebind_raw = capture(I / 'baseline-rebind-01')
assert rebind['argv'][2] == str(helper)
_, focused_raw = capture(I / 'focused-01')
assert '182 passed' in (I / 'focused-01.stdout').read_text()
_, original_raw = capture(O / 'original-oem-source-01')
mapping = load(I / 'oem-bijection.json')
assert pin(I / 'oem-bijection.json')['sha256'] == '7ec7843c5f71c928084ebd59ea215c9a3e8a0e823e7a3099c953e225eb706be0'
original_ast = ast.parse((O / 'original-oem-source-01.stdout').read_text())
current_ast = ast.parse((R / 'tests/test_r1_oem_reader.py').read_text())
function = next(node for node in current_ast.body if isinstance(node, ast.FunctionDef) and node.name == 'test_file_limits_and_truncation')
decorator = next(node for node in function.decorator_list if isinstance(node, ast.Call))
keyword = next(node for node in decorator.keywords if node.arg == 'ids')
labels = ast.literal_eval(keyword.value)
decorator.keywords.remove(keyword)
assert ast.dump(original_ast, include_attributes=False) == ast.dump(current_ast, include_attributes=False)
old = {name: (A / (name + '.after')).read_text().splitlines() for name in ('all', 'portable', 'live', 'archive')}
prefix = 'tests/test_r1_oem_reader.py::test_file_limits_and_truncation['
oem = [node for node in old['portable'] if node.startswith(prefix)]
assert len(oem) == len(labels) == len(mapping) == len(set(mapping.values())) == 7
assert mapping == dict(zip(oem, [prefix + label + ']' for label in labels], strict=True))
new, new_inputs = {}, {}
lanes = {'all': [], 'portable': ['--offline'], 'live': ['-m', 'live'], 'archive': ['--run-archive', '-m', 'archive']}
for name, options in lanes.items():
    root = I / 'collections'
    nodes = (root / (name + '.after')).read_text().splitlines()
    raw = load(root / ('collect-' + name + '.after.result.json'))
    summary = load(root / ('collect-' + name + '.after/summary.json'))
    assert nodes and len(nodes) == len(set(nodes)) and '' not in nodes
    assert raw['returncode'] == summary['exitstatus'] == 0 and not summary['collection_errors']
    assert raw['command'] == [process['argv'][0], '-m', 'pytest', '-p', 'ci_report', '--collect-only', '-q', *options]
    assert nodes == summary['selected'] == (root / ('collect-' + name + '.after/nodeids.txt')).read_text().splitlines()
    new[name] = nodes
    new_inputs[name] = [pin(root / (name + '.after')), pin(root / ('collect-' + name + '.after.result.json')),
                        pin(root / ('collect-' + name + '.after/summary.json')), pin(root / ('collect-' + name + '.after/nodeids.txt'))]
sets = {name: set(nodes) for name, nodes in new.items()}
assert not sets['portable'] & sets['live'] and sets['portable'] | sets['live'] == sets['all'] and sets['archive'] <= sets['all']
added = {}
for name in lanes:
    preserved = {mapping.get(node, node) for node in old[name]}
    assert preserved <= sets[name]
    added[name] = sets[name] - preserved
assert not added['live'] and not added['archive'] and added['all'] == added['portable']
assert len(added['portable']) == 36 and all(node.startswith('tests/test_ci_shards.py::') for node in added['portable'])
weights = load(I / 'reviewed-weights.json')
original = load(P / 'prototype/scripts/ci_portable_shard_weights.json')
assert weights['baseline_portable_count'] == len(new['portable']) == 12934
assert weights['baseline_portable_sorted_sha256'] == digest(sorted(new['portable']))
assert {k: v for k, v in weights.items() if k != 'baseline_rebinding' and not k.startswith('baseline_portable_')} == {
    k: v for k, v in original.items() if not k.startswith('baseline_portable_')}
assert weights['baseline_rebinding']['new_nodes'] == sorted(added['portable'])
assert weights['baseline_rebinding']['ci_pass_or_execution_authority'] is False
files = list(dict.fromkeys(node.split('::', 1)[0] for node in new['portable']))
totals, assignment = [0., 0., 0.], {}
for name in sorted(files, key=lambda value: (-weights['weights_s'].get(value, 1.), value)):
    i = min(range(3), key=lambda value: (totals[value], value))
    assignment[name] = i
    totals[i] += weights['weights_s'].get(name, 1.)
parts = [[node for node in new['portable'] if assignment[node.split('::', 1)[0]] == i] for i in range(3)]
assert len(set(node for part in parts for node in part)) == 12934
assert Counter(node for part in parts for node in part) == Counter(new['portable'])
result = {'schema': 'ariadna-genuine-portable-baseline-independent-review-v1', 'passed': True,
          'weights': pin(I / 'reviewed-weights.json'), 'helper': pin(helper), 'bijection': pin(I / 'oem-bijection.json'),
          'current_counts': {name: len(nodes) for name, nodes in new.items()},
          'new_portable_nodes': 36, 'manufactured_controls_total_including_two_existing_workflow_tests': 38,
          'all_old_mapped_nodes_preserved': True, 'OEM_entire_module_AST_unchanged_except_sole_ids_keyword': True,
          'unchanged_scheduling_weights_and_provenance': True, 'exact_disjoint_whole_file_union': True,
          'partition_nodes': [len(part) for part in parts], 'partition_files': [sum(value == i for value in assignment.values()) for i in range(3)],
          'raw_collection': collect_raw, 'raw_rebind': rebind_raw, 'raw_focused182': focused_raw,
          'original_git_source': original_raw, 'genuine_collection_inputs': new_inputs,
          'new_CI_or_scientific_authority': False, 'project_or_test_or_native_execution_by_review': False, 'canonical_writes': 0}
(O / 'report.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps(result, sort_keys=True))

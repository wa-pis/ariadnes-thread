"""Narrow immutable-provenance delta after the completed actual baseline review."""
import hashlib
import json
from pathlib import Path

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
O = B / 'ci-portable-baseline-independent-review-01'
I = B / 'ci-shard-integration-actual-01'
P = B / 'ci-portable-sharding-preparation-02'


def pin(path):
    assert path.is_file() and not path.is_symlink()
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


baseline = load(O / 'report.json')
assert baseline['passed'] is True
first, final = load(I / 'reviewed-weights.json'), load(I / 'reviewed-weights-02.json')
immutable = P / 'prototype/scripts/ci_portable_shard_weights.json'
assert pin(immutable)['sha256'] == 'a98c3c9a646d90e583d11de567b29525a61fef303c40fa4e7e57b1debab003b3'
assert first['baseline_rebinding']['original_weights']['path'] == '/Users/agrudin/dev/my/ariadna/scripts/ci_portable_shard_weights.json'
first['baseline_rebinding']['original_weights']['path'] = str(immutable)
assert first == final
process = load(I / 'baseline-rebind-02.process.json')
assert process['returncode'] == process['raw_wait_status'] == 0
assert process['argv'][2] == str(P / 'rebind-portable-baseline-02.py')
argv = process['argv']
assert argv[argv.index('--weights') + 1] == str(immutable)
assert argv[argv.index('--weights-sha256') + 1] == pin(immutable)['sha256']
assert argv[argv.index('--collection-process') + 1] == str(I / 'collect-02.process.json')
assert argv[argv.index('--collection-process-sha256') + 1] == pin(I / 'collect-02.process.json')['sha256']
assert argv[argv.index('--bijection-sha256') + 1] == baseline['bijection']['sha256']
assert argv[argv.index('--output') + 1] == str(I / 'reviewed-weights-02.json')
raw = {suffix: pin(I / ('baseline-rebind-02.' + suffix)) for suffix in ('process.json', 'stdout', 'stderr')}
assert raw['stdout']['sha256'] == process['stdout_sha256']
assert raw['stderr']['sha256'] == process['stderr_sha256'] and raw['stderr']['bytes'] == 0
assert pin(P / 'rebind-portable-baseline-02.py')['sha256'] == baseline['helper']['sha256']
for rows in baseline['genuine_collection_inputs'].values():
    for row in rows:
        assert pin(Path(row['path'])) == row
report = {'schema': 'ariadna-genuine-portable-baseline-independent-final-target-v1', 'passed': True,
          'actual_adoption_target': pin(I / 'reviewed-weights-02.json'),
          'original_completed_finite_review': pin(O / 'report.json'),
          'original_actual_raw_review': pin(O / 'review-01.process.json'),
          'delta': 'Only baseline_rebinding.original_weights.path now binds unchanged immutable held02 old weights; all other JSON equal.',
          'immutable_original_weights': pin(immutable), 'raw_final_rebind': raw,
          'current_counts': baseline['current_counts'], 'new_portable_nodes': 36,
          'partition_nodes': baseline['partition_nodes'], 'partition_files': baseline['partition_files'],
          'exact_disjoint_whole_file_union': True, 'same_genuine_collection_bytes': True,
          'new_CI_or_scientific_authority': False, 'canonical_writes': 0,
          'project_or_test_or_native_execution': False}
(O / 'report-02.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps(report, sort_keys=True))

"""Independently verify the exact collected baseline extension and scheduling."""
import hashlib
import json
from pathlib import Path
import sys

W = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
R = Path('/Users/agrudin/dev/my/ariadna')
P = W / 'portable-baseline-rebind-storage-copy-preparation-01'
C = W / 'full05-fixture-cow-fix-integration-01/collections'


def sha(path):
    assert path.is_file() and not path.is_symlink()
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def main():
    candidate = P / 'reviewed-weights-03.json'
    previous_path = P / 'prior-reviewed-weights.json'
    assert sha(candidate) == '06d22acba1b1d564316036a601be09b3403c1b505885f2ce6aeffd354f8bf200'
    assert sha(previous_path) == 'ba5b79243e03276ac1eb3d383ce34fb3d2d16713417a795a688ea0a2f1806f3f'
    assert sha(R / 'scripts/ci_portable_shard_weights.json') == sha(previous_path)
    old, new = read(previous_path), read(candidate)
    changed = {'baseline_portable_count', 'baseline_portable_sorted_sha256', 'baseline_rebinding'}
    assert old.keys() == new.keys()
    assert all(old[k] == new[k] for k in old.keys() - changed)
    assert new['baseline_rebinding']['previous_rebinding'] == old['baseline_rebinding']
    lanes = {}
    old_lanes = {}
    for lane in ('all', 'portable', 'live', 'archive'):
        descriptor = old['baseline_rebinding']['inputs'][lane]['inventory']
        previous = Path(descriptor['path'])
        assert sha(previous) == descriptor['sha256']
        prior = previous.read_text().splitlines()
        current = (C / (lane + '.after')).read_text().splitlines()
        assert len(prior) == len(set(prior)) and len(current) == len(set(current))
        assert set(prior) <= set(current)
        lanes[lane], old_lanes[lane] = current, prior
    delta = set(lanes['portable']) - set(old_lanes['portable'])
    assert len(delta) == 15
    assert all(n.startswith('tests/test_immutable_test_template.py::') for n in delta)
    assert set(lanes['all']) - set(old_lanes['all']) == delta
    assert lanes['live'] == old_lanes['live'] and lanes['archive'] == old_lanes['archive']
    assert new['baseline_rebinding']['incremental_new_nodes'] == sorted(delta)
    process = read(W / 'full05-fixture-cow-fix-integration-01/collect-01.process.json')
    assert process['returncode'] == process['raw_wait_status'] == 0
    assert process['argv'][1:] == ['-B', 'scripts/ci_runner.py', 'collect', '--output', str(C)]
    for stream in ('stdout', 'stderr'):
        assert sha(W / ('full05-fixture-cow-fix-integration-01/collect-01.' + stream)) == process[stream + '_sha256']
    # Execute the maintained planner against the genuine current inventories.
    sys.path.insert(0, str(R / 'scripts'))
    import ci_shards
    plan = ci_shards.plan_for(C, candidate)
    selected = [ci_shards.selected(plan, lanes, shard) for shard in range(3)]
    sets = [set(nodes) for nodes in selected]
    assert all(not sets[a] & sets[b] for a, b in ((0, 1), (0, 2), (1, 2)))
    assert set.union(*sets) == set(lanes['portable'])
    assert sum(map(len, selected)) == len(lanes['portable']) == 12949
    report = {'success': True, 'candidate_sha256': sha(candidate),
              'all_previous_nodes_preserved': True, 'incremental_nodes': sorted(delta),
              'weights_and_scheduling_unchanged': True, 'live_and_archive_exact': True,
              'counts': {k: len(v) for k, v in lanes.items()},
              'partition_counts': list(map(len, selected)),
              'same_run_ci_or_qualification_authority': False,
              'relative_collection_cwd': 'Root executed in canonical repository; recorder does not serialize cwd.'}
    path = W / 'portable-baseline-root-review-03.json'
    with path.open('x') as output:
        json.dump(report, output, indent=2, sort_keys=True)
        output.write('\n')
    print(json.dumps({'report': str(path), 'sha256': sha(path),
                      'counts': report['counts'], 'partitions': report['partition_counts']}))


if __name__ == '__main__':
    main()

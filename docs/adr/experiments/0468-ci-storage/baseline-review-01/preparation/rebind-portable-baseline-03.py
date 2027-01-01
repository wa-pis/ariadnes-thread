"""Review-root-supplied OEM bijection and genuine new collections; emit external weights only."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path('/Users/agrudin/dev/my/ariadna')
OEM = 'tests/test_r1_oem_reader.py::test_file_limits_and_truncation['
LABELS = ['empty', 'missing-final-lf', 'truncated-prefix', 'extra-meta-start',
          'non-ascii', 'over-file-limit', 'overlong-originator']
LANES = {'all': [], 'portable': ['--offline'], 'live': ['-m', 'live'],
         'archive': ['--run-archive', '-m', 'archive']}
ORIGINAL = {
    'all': '7220a77bb6b19c2b3f8c67a8a956ce1d8fd7e4f7cfa75d2ff07fff10d2b8ae6d',
    'portable': '76f0656f2969aac1067b756584eae1aee132aa73dce54d351c51eff191f4dc58',
    'live': '1828546b7794641e79e69ed58787c2a201084d3fb90b4735eb71368847c2b659',
    'archive': '2a3bbc77ab91dc040f537a09ed23735d4321a9658e68835e0432f31eb7951835'}


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    need(path.is_file() and not path.is_symlink(), 'regular evidence required: ' + str(path))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    sha(path)
    return json.loads(path.read_bytes())


def digest(value):
    return hashlib.sha256((json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')).hexdigest()


def pin(path):
    return {'path': str(path), 'sha256': sha(path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('new', 'bijection', 'weights', 'collection-process', 'output', 'runner'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('bijection-sha256', 'weights-sha256', 'collection-process-sha256', 'runner-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    root = args.new.resolve()
    output = args.output.resolve()
    need(not output.exists() and not output.is_relative_to(REPO), 'fresh external output required')
    mapping = read(args.bijection)
    need(sha(args.bijection) == args.bijection_sha256, 'root-reviewed bijection SHA differs')
    need(isinstance(mapping, dict) and len(mapping) == 7, 'exact seven old-to-new IDs required')
    old_root = HERE.parent / 'ci758-portable-analysis-01/artifact'
    old = {}
    for name, expected in ORIGINAL.items():
        path = old_root / (name + '.after')
        need(sha(path) == expected, 'original CI758 inventory changed')
        old[name] = path.read_text().splitlines()
    old_oem = [node for node in old['portable'] if node.startswith(OEM)]
    need(len(old_oem) == 7 and set(mapping) == set(old_oem), 'bijection omits/changes old OEM cases')
    need(mapping == dict(zip(old_oem, [OEM + label + ']' for label in LABELS], strict=True)),
         'bijection differs from unchanged parameter order and seven explicit labels')
    need(len(set(mapping.values())) == 7, 'bijection has duplicate targets')
    process = read(args.collection_process)
    need(sha(args.collection_process) == args.collection_process_sha256, 'actual collection receipt SHA differs')
    need(process['returncode'] == process['raw_wait_status'] == 0, 'genuine collection did not succeed')
    need(args.runner.resolve() == REPO / 'scripts/ci_runner.py' and sha(args.runner) == args.runner_sha256,
         'explicit current runner source pin differs')
    expected_tail = ['-B', 'scripts/ci_runner.py', 'collect', '--output', str(root)]
    need(process['argv'][1:] == expected_tail, 'actual collection argv differs')
    prefix = str(args.collection_process).removesuffix('.process.json')
    need(prefix != str(args.collection_process), 'recorder process suffix required')
    for stream in ('stdout', 'stderr'):
        need(sha(Path(prefix + '.' + stream)) == process[stream + '_sha256'], 'collection raw stream differs')
    inventories = {}
    inputs = {'collection_process': pin(args.collection_process), 'bijection': pin(args.bijection),
              'runner_source': pin(args.runner)}
    for name, options in LANES.items():
        path = root / (name + '.after')
        nodes = path.read_text().splitlines()
        need(nodes and len(nodes) == len(set(nodes)) and '' not in nodes, 'empty/duplicate new inventory')
        report = root / ('collect-' + name + '.after')
        raw_path = root / ('collect-' + name + '.after.result.json')
        raw, summary = read(raw_path), read(report / 'summary.json')
        need(raw['returncode'] == summary['exitstatus'] == 0 and not summary['collection_errors'],
             'raw new collection failed')
        need(raw['command'] == [process['argv'][0], '-m', 'pytest', '-p', 'ci_report', '--collect-only', '-q', *options],
             'new collection command/selection differs')
        need(nodes == summary['selected'] == (report / 'nodeids.txt').read_text().splitlines(),
             'raw new collection identities differ')
        inventories[name] = nodes
        inputs[name] = {'inventory': pin(path), 'result': pin(raw_path),
                        'summary': pin(report / 'summary.json'), 'nodeids': pin(report / 'nodeids.txt')}
    sets = {name: set(nodes) for name, nodes in inventories.items()}
    need(not sets['portable'] & sets['live'] and sets['portable'] | sets['live'] == sets['all']
         and sets['archive'] <= sets['all'], 'four new collection partition differs')
    weights = read(args.weights)
    need(sha(args.weights) == args.weights_sha256, 'previous weights SHA differs')
    need(weights['schema'] == 'ariadna-ci-portable-file-weights-v1'
         and weights['baseline_portable_count'] == 12934, 'previous reviewed baseline differs')
    previous = weights['baseline_rebinding']
    previous_sets = {}
    for name in LANES:
        item = previous['inputs'][name]['inventory']
        path = Path(item['path'])
        need(sha(path) == item['sha256'], 'prior actual inventory changed')
        prior_nodes = path.read_text().splitlines()
        need(prior_nodes and len(prior_nodes) == len(set(prior_nodes)), 'prior inventory duplicate/empty')
        previous_sets[name] = set(prior_nodes)
        need(previous_sets[name] <= sets[name], 'previous reviewed node omitted from ' + name)
    need(len(previous_sets['portable']) == weights['baseline_portable_count']
         and digest(sorted(previous_sets['portable'])) == weights['baseline_portable_sorted_sha256'],
         'previous baseline identity differs')
    added, incremental = {}, {}
    for name in LANES:
        preserved = {mapping.get(node, node) for node in old[name]}
        need(preserved <= previous_sets[name] <= sets[name], 'old mapped/previous node omitted from ' + name)
        added[name] = sets[name] - preserved
        incremental[name] = sets[name] - previous_sets[name]
        need(all(node.split('::', 1)[0] in ('tests/test_ci_shards.py', 'tests/test_immutable_test_template.py')
                 for node in added[name]), 'unreviewed new test module')
    need(not added['live'] and not added['archive'] and added['all'] == added['portable']
         and not incremental['live'] and not incremental['archive']
         and incremental['all'] == incremental['portable'] and incremental['portable'],
         'live/archive changed or new module coverage differs')
    result = dict(weights)
    result['baseline_portable_count'] = len(inventories['portable'])
    result['baseline_portable_sorted_sha256'] = digest(sorted(inventories['portable']))
    result['baseline_rebinding'] = {
        'scope': 'Original CI758 OEM bijection plus preserved reviewed12934 baseline and genuinely collected shard/immutable-template infrastructure additions.',
        'original_weights': pin(args.weights), 'inputs': inputs,
        'previous_rebinding': previous,
        'previous_baseline_count': weights['baseline_portable_count'],
        'previous_baseline_sorted_sha256': weights['baseline_portable_sorted_sha256'],
        'incremental_new_nodes': sorted(incremental['portable']),
        'previous_baseline_preserved': True,
        'relative_runner_binding': 'Exact recorded relative argv plus explicit pinned REPO/scripts/ci_runner.py source; recorder does not serialize cwd.',
        'unchanged_live_archive': True, 'mapped_original_nodes_preserved': True,
        'new_nodes': sorted(added['portable']), 'new_counts': {n: len(v) for n, v in inventories.items()},
        'ci_pass_or_execution_authority': False}
    for key in weights.keys() - {'baseline_portable_count', 'baseline_portable_sorted_sha256', 'baseline_rebinding'}:
        need(result[key] == weights[key], 'scheduling weights/provenance changed')
    with output.open('x') as stream:
        stream.write(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n')
    print(json.dumps({'external_weights': pin(output), 'counts': result['baseline_rebinding']['new_counts'],
                      'actual_additions_from_original_CI758': len(added['portable']),
                      'actual_incremental_additions': len(incremental['portable']), 'ci_pass_or_execution_authority': False}, sort_keys=True))


if __name__ == '__main__':
    main()

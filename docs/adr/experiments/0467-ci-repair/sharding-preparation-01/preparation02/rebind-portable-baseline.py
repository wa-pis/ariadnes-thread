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
    for name in ('new', 'bijection', 'weights', 'collection-process', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('bijection-sha256', 'weights-sha256', 'collection-process-sha256'):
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
    expected_tail = ['-IB', str(REPO / 'scripts/ci_runner.py'), 'collect', '--output', str(root)]
    need(process['argv'][1:] == expected_tail, 'actual collection argv differs')
    prefix = str(args.collection_process).removesuffix('.process.json')
    need(prefix != str(args.collection_process), 'recorder process suffix required')
    for stream in ('stdout', 'stderr'):
        need(sha(Path(prefix + '.' + stream)) == process[stream + '_sha256'], 'collection raw stream differs')
    inventories = {}
    inputs = {'collection_process': pin(args.collection_process), 'bijection': pin(args.bijection)}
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
    added = {}
    for name in LANES:
        preserved = {mapping.get(node, node) for node in old[name]}
        need(preserved <= sets[name], 'old mapped node omitted from ' + name)
        added[name] = sets[name] - preserved
        need(all(node.startswith('tests/test_ci_shards.py::') for node in added[name]), 'unreviewed new test module')
    need(not added['live'] and not added['archive'] and added['all'] == added['portable'] and added['all'],
         'live/archive changed or new module coverage differs')
    weights = read(args.weights)
    need(sha(args.weights) == args.weights_sha256, 'original weights SHA differs')
    need(weights['schema'] == 'ariadna-ci-portable-file-weights-v1'
         and weights['baseline_portable_count'] == len(old['portable']) == 12898
         and weights['baseline_portable_sorted_sha256'] == digest(sorted(old['portable'])), 'original baseline differs')
    result = dict(weights)
    result['baseline_portable_count'] = len(inventories['portable'])
    result['baseline_portable_sorted_sha256'] = digest(sorted(inventories['portable']))
    result['baseline_rebinding'] = {
        'scope': 'Root-reviewed seven OEM IDs-only bijection plus genuinely collected new shard infrastructure tests.',
        'original_weights': pin(args.weights), 'inputs': inputs,
        'unchanged_live_archive': True, 'mapped_original_nodes_preserved': True,
        'new_nodes': sorted(added['portable']), 'new_counts': {n: len(v) for n, v in inventories.items()},
        'ci_pass_or_execution_authority': False}
    for key in weights.keys() - {'baseline_portable_count', 'baseline_portable_sorted_sha256'}:
        need(result[key] == weights[key], 'scheduling weights/provenance changed')
    with output.open('x') as stream:
        stream.write(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n')
    print(json.dumps({'external_weights': pin(output), 'counts': result['baseline_rebinding']['new_counts'],
                      'actual_additions': len(added['portable']), 'ci_pass_or_execution_authority': False}, sort_keys=True))


if __name__ == '__main__':
    main()

"""Retain completed Full06 preparation and binding before checkout freeze."""
import hashlib
import json
from pathlib import Path
import shutil

W = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
R = Path('/Users/agrudin/dev/my/ariadna')
P = W / 'full06-support-preparation-01'
D = R / 'docs/adr/experiments/0468-ci-storage/full06-preparation-01'


def sha(path):
    assert path.is_file() and not path.is_symlink(), path
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert sha(P / 'delivery.json') == '7aeb4b4acf0d198dda57aee4c87a9dd05daebcc9f0a28764aaf1a9630a7fc61f'
    assert sha(P / 'members.json') == '93f009f389055e96c01ec3c731d2784d4d361529b8b77d325c3cf0a194b09b59'
    selected = {}
    for row in json.loads((P / 'members.json').read_bytes())['members']:
        path = Path(row['path'])
        assert sha(path) == row['sha256']
        selected[path] = Path('preparation') / path.relative_to(P)
    for name in ('delivery.json', 'members.json'):
        selected[P / name] = Path('preparation') / name
    review = W / 'full06-binder-independent-review-01'
    assert sha(review / 'report.json') == '8a9f2974cf725bf7183fe2121ac1a4425c2397a3b3b91d441f5534cc2757a1bb'
    for path in review.iterdir():
        assert path.is_file()
        selected[path] = Path('binder-independent-review') / path.name
    bound = P / 'bound-01'
    for row in json.loads((bound / 'members.json').read_bytes())['files']:
        path = Path(row['path'])
        assert sha(path) == row['sha256']
        selected[path] = Path('root-binding') / path.relative_to(bound)
    selected[bound / 'members.json'] = Path('root-binding/members.json')
    for prefix in ('full06-bind-01', 'full06-prepare-01', 'full06-remote-before-01', 'full06-openspec-before-01'):
        for suffix in ('process.json', 'stdout', 'stderr'):
            path = W / (prefix + '.' + suffix)
            selected[path] = Path('root-records') / path.name
    selected[Path(__file__)] = Path('retention-source.py')
    frozen = [(s, d, sha(s), s.stat().st_size) for s, d in selected.items()]
    assert not D.exists() and len({str(d) for _, d, _, _ in frozen}) == len(frozen)
    D.mkdir(parents=True, exist_ok=False)
    rows = []
    for source, relative, digest, size in frozen:
        assert sha(source) == digest
        target = D / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with source.open('rb') as src, target.open('xb') as dst:
            shutil.copyfileobj(src, dst)
        assert sha(target) == digest and target.stat().st_size == size
        rows.append({'source': str(source), 'retained': str(target.relative_to(R)),
                     'sha256': digest, 'bytes': size})
    report = {'schema': 'ariadna-exact-evidence-retention-v1', 'file_count': len(rows),
              'bytes': sum(row['bytes'] for row in rows), 'members': rows,
              'original_descriptors_rebased': False, 'full_intent_or_workload_launched': False,
              'qualification_or_execution_authority': False}
    path = D / 'retention-map.json'
    with path.open('x') as output:
        json.dump(report, output, indent=2, sort_keys=True)
        output.write('\n')
    print(json.dumps({'files': len(rows), 'bytes': report['bytes'], 'sha256': sha(path)}))


if __name__ == '__main__':
    main()

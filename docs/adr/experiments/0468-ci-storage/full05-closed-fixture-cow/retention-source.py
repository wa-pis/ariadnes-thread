"""Retain the completed exact closed-fixture operations as immutable byte copies."""
import hashlib
import json
from pathlib import Path
import shutil

W = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
R = Path('/Users/agrudin/dev/my/ariadna')
P = W / 'full05-closed-fixture-cow-actual-01'
D = R / 'docs/adr/experiments/0468-ci-storage/full05-closed-fixture-cow'


def sha(path):
    assert path.is_file() and not path.is_symlink(), path
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    plan_path = P / 'retention-plan.json'
    assert sha(plan_path) == 'a2af954927212e8cf333435521d4ffe54d9a5e3b125c3da714614482dd60cbc3'
    assert sha(P / 'delivery.json') == '1d8c39a8f67acf2374b5ef36dd32726146ed43a81f111454267e8fdf4d44bc3d'
    plan = json.loads(plan_path.read_bytes())
    assert plan['target_root'] == str(D) and plan['member_count'] == 255
    assert not plan['old_fixture_payloads_included'] and not D.exists()
    entries = []
    for row in plan['members']:
        source, target = Path(row['path']), Path(row['target_path'])
        assert source.is_relative_to(W) and target == D / row['relative_target']
        assert target.is_relative_to(D) and sha(source) == row['sha256']
        assert source.stat().st_size == row['bytes']
        entries.append((source, target, row['sha256'], row['bytes']))
    for name in ('retention-plan.json', 'retention-plan.txt', 'members.json', 'delivery.json'):
        source = P / name
        entries.append((source, D / P.name / name, sha(source), source.stat().st_size))
    entries.append((Path(__file__), D / 'retention-source.py', sha(Path(__file__)), Path(__file__).stat().st_size))
    assert len({str(t) for _, t, _, _ in entries}) == len(entries)
    D.mkdir(parents=True, exist_ok=False)
    retained = []
    for source, target, digest, size in entries:
        assert sha(source) == digest
        target.parent.mkdir(parents=True, exist_ok=True)
        with source.open('rb') as src, target.open('xb') as dst:
            shutil.copyfileobj(src, dst)
        assert sha(target) == digest and target.stat().st_size == size
        retained.append({'source': str(source), 'retained': str(target.relative_to(R)),
                         'sha256': digest, 'bytes': size})
    report = {'schema': 'ariadna-exact-evidence-retention-v1', 'file_count': len(retained),
              'bytes': sum(row['bytes'] for row in retained), 'members': retained,
              'original_descriptors_rebased': False, 'old_fixture_payloads_copied': False,
              'qualification_or_execution_authority': False,
              'independent_actual_review': 'Retain separately upon completed review; this map records byte identity only.'}
    target = D / 'retention-map.json'
    with target.open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({'files': len(retained), 'bytes': report['bytes'],
                      'retention_map': str(target), 'sha256': sha(target)}))


if __name__ == '__main__':
    main()

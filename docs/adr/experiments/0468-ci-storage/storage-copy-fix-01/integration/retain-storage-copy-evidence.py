"""Copy explicit completed storage-copy evidence without changing its descriptors."""
import hashlib
import json
from pathlib import Path
import shutil

WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
DEST = REPO / 'docs/adr/experiments/0468-ci-storage/storage-copy-fix-01'


def sha(path):
    assert path.is_file() and not path.is_symlink(), path
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert not DEST.exists()
    selected = {}
    for folder, label, expected in (
        ('full05-fixture-cow-fix-preparation-01', 'preparation', '32cf29f2b41e6af5ed9a7498fa55cc90baf7265778af7688e66847e6f026dc5b'),
        ('full05-fixture-cow-fix-independent-review-01', 'review', None),
    ):
        root = WORK / folder
        if expected:
            assert sha(root / 'delivery.json') == expected
        members = json.loads((root / 'members.json').read_bytes())
        for item in members['members']:
            path = Path(item['path'])
            assert sha(path) == item['sha256']
            selected[path] = Path(label) / path.relative_to(root)
        for name in ('delivery.json', 'members.json'):
            selected[root / name] = Path(label) / name
        # Preserve private-write payloads as well as their original path descriptors.
        for item in members.get('fresh_probe_payloads_retained_externally', []):
            path = Path(item['path'])
            assert sha(path) == item['sha256']
            selected[path] = Path(label) / path.relative_to(root)
    root = WORK / 'full05-fixture-cow-fix-integration-01'
    for path in root.iterdir():
        if path.is_file() and not path.is_symlink():
            selected[path] = Path('integration') / path.name
    collections = root / 'collections'
    for path in collections.rglob('*'):
        if path.is_file() and not path.is_symlink():
            selected[path] = Path('integration/collections') / path.relative_to(collections)
    frozen = [(path, rel, sha(path), path.stat().st_size)
              for path, rel in sorted(selected.items(), key=lambda row: str(row[1]))]
    assert len({str(rel) for _, rel, _, _ in frozen}) == len(frozen)
    DEST.mkdir(parents=True, exist_ok=False)
    rows = []
    for path, rel, digest, size in frozen:
        assert sha(path) == digest
        target = DEST / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        with path.open('rb') as source, target.open('xb') as sink:
            shutil.copyfileobj(source, sink)
        assert sha(target) == digest and target.stat().st_size == size
        rows.append({'source': str(path), 'retained': str(target.relative_to(REPO)),
                     'sha256': digest, 'bytes': size})
    report = {'schema': 'ariadna-exact-evidence-retention-v1',
              'file_count': len(rows), 'bytes': sum(r['bytes'] for r in rows),
              'descriptors_rebased': False, 'qualification_or_execution_authority': False,
              'members': rows}
    output = DEST / 'retention-map.json'
    with output.open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({'files': len(rows), 'bytes': report['bytes'],
                      'retention_map': str(output), 'sha256': sha(output)}))


if __name__ == '__main__':
    main()

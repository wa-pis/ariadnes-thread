from pathlib import Path
import hashlib, json, shutil

repo = Path('/Users/agrudin/dev/my/ariadna')
out = Path('/private/tmp/ariadna-e43-qualification-z8gk3qg5')
dest = repo/'docs/adr/experiments/0448-qualification'
baseline = json.loads((out/'snapshot-before-portable.json').read_bytes())
for name in ('snapshot-after-portable.json','snapshot-after-live.json','snapshot-final.json'):
    assert json.loads((out/name).read_bytes()) == baseline
for name, pin in baseline['files'].items():
    assert hashlib.sha256((repo/name).read_bytes()).hexdigest() == pin, name
assert json.loads((out/'full-complete.json').read_bytes())['complete'] is True

def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    raw=source.read_bytes()
    if target.exists():
        assert target.read_bytes()==raw, str(target)
    else:
        with target.open('xb') as stream: stream.write(raw)

for source in sorted(out.iterdir()):
    if source.is_file(): copy(source,dest/'verification'/source.name)
for label, parent in (('controlled-v2',out/'controlled-v2-tmp'),('full-live-controls',out/'live-tmp')):
    paths=[p for p in parent.glob('test_frozen_time_and_known_rol*') if p.is_dir() and not p.is_symlink()]
    assert len(paths)==1, paths
    root=paths[0]
    for source in sorted(root.rglob('*')):
        assert not source.is_symlink()
        if source.is_file(): copy(source,dest/label/source.relative_to(root))
for source in sorted(Path('/private/tmp').glob('e43-*')):
    if source.is_file() and source.suffix in ('.log','.txt'):
        copy(source,dest/'development-and-reviews'/source.name)
print(json.dumps({'packaged_files':sum(p.is_file() for p in dest.rglob('*')),
                  'packaged_bytes':sum(p.stat().st_size for p in dest.rglob('*') if p.is_file()),
                  'frozen_checkout_unchanged_before_packaging':True},sort_keys=True))

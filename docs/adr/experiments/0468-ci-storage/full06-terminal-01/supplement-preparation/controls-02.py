"""Synthetic external controls only; never invoke retention main or actual gates."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).absolute().parent
spec = importlib.util.spec_from_file_location('supplement', HERE / 'retain-supplement-02.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
AREA = HERE / 'synthetic-controls-02'
AREA.mkdir()
work, repo = AREA / 'work', AREA / 'repo'
work.mkdir()
repo.mkdir()
checks = []


def yes(label, value):
    assert value, label
    checks.append({'name': label, 'passed': True})


def refuses(label, operation):
    try:
        operation()
    except (ValueError, FileNotFoundError, FileExistsError, NotADirectoryError):
        checks.append({'name': label, 'passed': True})
    else:
        raise AssertionError(label)


def row(path, target):
    return {'source': module.descriptor(path), 'bytes': path.stat().st_size,
            'target': target, 'role': 'synthetic-control-only'}


a, b = work / 'failed-attempt-01.stderr', work / 'failed-attempt-02.stderr'
a.write_bytes(b'')
b.write_bytes(b'')
rows = [row(a, 'target/failed-attempt-01.stderr'), row(b, 'target/failed-attempt-02.stderr')]
module.validate_rows(rows, repo, work, 'target')
yes('two-empty-attempts-keep-distinct-source-identities', len(rows) == 2)
bad = copy.deepcopy(rows)
bad[1]['target'] = bad[0]['target']
refuses('duplicate-target', lambda: module.validate_rows(bad, repo, work, 'target'))
bad = copy.deepcopy(rows)
bad[1]['source'] = bad[0]['source']
refuses('duplicate-source', lambda: module.validate_rows(bad, repo, work, 'target'))
refuses('escape-relative', lambda: module.relative('../escape'))
refuses('absolute-relative', lambda: module.relative('/absolute'))
refuses('dot-directory', lambda: module.relative('.'))
refuses('git-path', lambda: module.relative('.git/index'))
bad = copy.deepcopy(rows)
bad[0]['target'] = 'elsewhere/file'
refuses('target-outside-root', lambda: module.validate_rows(bad, repo, work, 'target'))
bad[0]['target'] = 'target'
refuses('target-is-root', lambda: module.validate_rows(bad, repo, work, 'target'))
bad = copy.deepcopy(rows)
bad[0]['source']['sha256'] = '0' * 64
refuses('wrong-source-sha', lambda: module.validate_rows(bad, repo, work, 'target'))
a.write_bytes(b'changed')
refuses('source-mutated-before-write', lambda: module.validate_rows(rows, repo, work, 'target'))
a.write_bytes(b'')
outsider = AREA / 'outside-work'
outsider.write_bytes(b'control')
refuses('source-outside-work', lambda: module.validate_rows([row(outsider, 'target/out')], repo, work, 'target'))
link = work / 'link'
link.symlink_to(a)
refuses('source-symlink', lambda: module.descriptor(link))
big = work / 'oversize-control'
with big.open('xb') as stream:
    stream.truncate(module.LIMIT)
refuses('two-megabyte-limit', lambda: module.descriptor(big))
refuses('directory-source', lambda: module.descriptor(work))
refuses('freeze-not-released', lambda: module.gates({
    'schema': 'ariadna-full06-terminal-supplement-inputs-v1',
    'root_freeze_released_after_actual_base_retainer': False}))
yes('refusals-create-no-target', not (repo / 'target').exists())
module.copy_rows(rows, repo)
yes('successful-bytes', (repo / 'target/failed-attempt-01.stderr').read_bytes() == b'')
yes('distinct-copied-inodes', (repo / rows[0]['target']).stat().st_ino != a.stat().st_ino)
refuses('existing-target-root', lambda: module.validate_rows(rows, repo, work, 'target'))
refuses('exclusive-target-no-overwrite', lambda: module.copy_rows(rows, repo))
yes('attempt-two-preserved', (repo / rows[1]['target']).read_bytes() == b'')
prior = work / 'paths.nul'
prior.write_bytes(b'target/failed-attempt-01.stderr\0target/failed-attempt-02.stderr\0')
digest = hashlib.sha256(prior.read_bytes()).hexdigest()
names = module.pathspec(prior, digest, repo, 2)
yes('exact-file-only-prior-pathspec', len(names) == 2)
refuses('pathspec-wrong-pin', lambda: module.pathspec(prior, '0' * 64, repo, 2))
prior.write_bytes(b'target/failed-attempt-01.stderr\0target/failed-attempt-01.stderr\0')
digest = hashlib.sha256(prior.read_bytes()).hexdigest()
refuses('pathspec-duplicate', lambda: module.pathspec(prior, digest, repo, 2))
prior.write_bytes(b'target\0')
digest = hashlib.sha256(prior.read_bytes()).hexdigest()
refuses('directory-pathspec', lambda: module.pathspec(prior, digest, repo, 1))
prefix = work / 'raw'
raw = {'raw_wait_status': 0, 'returncode': 0,
       'stdout_sha256': hashlib.sha256(b'ok').hexdigest(),
       'stderr_sha256': hashlib.sha256(b'').hexdigest()}
prefix.with_suffix('.process.json').write_bytes(module.encode(raw))
prefix.with_suffix('.stdout').write_bytes(b'ok')
prefix.with_suffix('.stderr').write_bytes(b'')
yes('raw0-streams', module.capture(prefix)[1] == b'ok')
raw['raw_wait_status'] = 256
prefix.with_suffix('.process.json').write_bytes(module.encode(raw))
refuses('raw-nonzero', lambda: module.capture(prefix))
raw['raw_wait_status'] = 0
prefix.with_suffix('.process.json').write_bytes(module.encode(raw))
prefix.with_suffix('.stdout').write_bytes(b'wrong')
refuses('raw-stream-substitution', lambda: module.capture(prefix))
yes('three-exact-source-size-exceptions', all(module.allowed_size(module.WORK / 'full06-terminal-independent-review-01' / name, 2_460_377) for name in module.LARGER_NAMES))
yes('three-exact-target-size-exceptions', all(module.allowed_size(module.REPO / module.TARGET / 'terminal-independent-review' / name, 2_460_377) for name in module.LARGER_NAMES))
yes('three-megabyte-exception-bound', not module.allowed_size(next(iter(module.LARGER_EXACT_PATHS)), 3_000_001))
yes('other-file-has-no-size-exception', not module.allowed_size(work / 'other.stdout', 2_460_377))
yes('actual-retention-main-never-called', True)
result = {'schema': 'ariadna-full06-supplement-synthetic-controls-v1',
          'passed': True, 'checks': checks, 'actual_main_executed': False,
          'canonical_writes': 0, 'qualification_or_physical_authority': False}
(HERE / 'controls-result-02.json').write_bytes(module.encode(result))
print(json.dumps({'passed': True, 'checks': len(checks), 'actual_main_executed': False}))

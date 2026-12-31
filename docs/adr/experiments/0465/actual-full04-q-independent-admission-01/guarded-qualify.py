"""Run only the maintained cold qualify mode against the actual retained Q."""
import hashlib
from importlib.abc import MetaPathFinder
import json
import os
from pathlib import Path
import sys

REPO = Path('/Users/agrudin/dev/my/ariadna')
ROOT = Path('/Users/agrudin/ariadna/e47-implementation-20261229/actual-full04-q-independent-admission-01')
Q_PATH = REPO / 'docs/adr/experiments/0465-qualification.json'
Q_SHA = '8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40'
CLAIMS = Path('/Users/agrudin/ariadna/e46-state/claims')
BLOCKED = {'numpy', 'scipy', 'tudatpy', 'spiceypy', 'moon_to_mars'}
ATTEMPTS = []
WRITES = []


def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in BLOCKED:
            ATTEMPTS.append(fullname)
            raise AssertionError('cold admission attempted scientific import: ' + fullname)


def protected(raw):
    if not isinstance(raw, (str, bytes, os.PathLike)):
        return False
    path = Path(os.fsdecode(raw)).absolute()
    return path == REPO or path.is_relative_to(REPO) or path == CLAIMS or path.is_relative_to(CLAIMS)


def audit(event, args):
    mutate = False
    paths = []
    if event == 'open':
        raw, mode, flags = args
        mutate = ((isinstance(mode, str) and any(c in mode for c in 'wax+'))
                  or (isinstance(flags, int) and bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))))
        paths = [raw]
    elif event in {'os.remove', 'os.rmdir', 'os.mkdir', 'os.chmod', 'os.truncate', 'os.utime'}:
        mutate, paths = True, [args[0]]
    elif event in {'os.rename', 'os.link', 'os.symlink'}:
        mutate, paths = True, list(args[:2])
    if mutate and any(protected(path) for path in paths):
        WRITES.append({'event': event, 'paths': [str(path) for path in paths]})
        raise AssertionError('cold admission attempted checkout/claims mutation')


def claim_pins():
    return {str(path): sha(path) for path in sorted(CLAIMS.rglob('*')) if path.is_file()}


def closure(q):
    before_path = REPO / q['qualified_worktree_snapshot']['path']
    assert sha(before_path) == q['qualified_worktree_snapshot']['sha256']
    saved = json.loads(before_path.read_bytes())
    profile = {path: value for path, value in saved['files'].items()
               if path.startswith(('src/space_nav/', 'tests/', 'scripts/', '.github/workflows/'))
               or path in {'Makefile', 'pyproject.toml', 'environment.yml', 'pytest.ini', 'setup.cfg', 'setup.py'}}
    current = {}
    for path, value in profile.items():
        actual = REPO / path
        assert actual.is_file() and not actual.is_symlink(), path
        assert actual.stat().st_size == value['bytes'] and sha(actual) == value['sha256'], path
        current[path] = value
    current_sources = {path.relative_to(REPO).as_posix(): sha(path)
                       for path in sorted((REPO / 'src/space_nav').rglob('*.py'))}
    assert current_sources == q['inputs']['sources'] and len(current_sources) == 184
    current_tests = {path.relative_to(REPO).as_posix() for path in (REPO / 'tests').rglob('*.py')}
    saved_tests = {path for path in profile if path.startswith('tests/') and path.endswith('.py')}
    assert current_tests == saved_tests
    return {'profile_files': current, 'sources': current_sources,
            'test_python_files': sorted(current_tests), 'permanent_claims': claim_pins()}


assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
assert ROOT.is_dir() and not ROOT.is_relative_to(REPO)
sys.meta_path.insert(0, ForbidScience())
sys.addaudithook(audit)
assert sha(Q_PATH) == Q_SHA
q = json.loads(Q_PATH.read_bytes())
before = closure(q)
with (ROOT / 'closure-before.json').open('x') as stream:
    json.dump(before, stream, indent=2, sort_keys=True)
    stream.write('\n')

from space_nav.research_e47 import native_entry as entry

entry.main(['qualify', str(ROOT / 'maintained-qualification.json'), str(REPO), str(Q_PATH), Q_SHA])

after = closure(q)
assert before == after
assert sha(Q_PATH) == Q_SHA
assert not ATTEMPTS and not WRITES
loaded = sorted(name for name in sys.modules if name.split('.')[0] in BLOCKED)
assert loaded == []
accepted = json.loads((ROOT / 'maintained-qualification.json').read_bytes())
assert accepted == {'qualification_valid': True, 'qualification_sha256': Q_SHA,
                    'retained_execution_authorized': False, 'physical_validation': False}
assert entry.digest(q['inputs']['sources']) == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
report = {'schema': 'ariadna-actual-full04-independent-cold-Q-admission-v1',
          'qualification': {'path': str(Q_PATH), 'sha256': Q_SHA},
          'maintained_entry': 'space_nav.research_e47.native_entry.main(mode=qualify)',
          'actual_boundary': 'NativeBoundary; no overrides', 'receipt_passed': True,
          'initial_action': entry.initial_action(q), 'continuous': entry.continuous(q),
          'source_count': 184, 'source_sha256': entry.digest(q['inputs']['sources']),
          'profile_file_count': len(before['profile_files']), 'test_python_count': len(before['test_python_files']),
          'closure_before_after_equal': True, 'permanent_claims_before_after_equal': True,
          'permanent_claim_count': len(before['permanent_claims']),
          'scientific_imports': loaded, 'forbidden_import_attempts': ATTEMPTS,
          'checkout_or_claim_write_attempts': WRITES, 'claims_consumed': 0,
          'native_recollected': False, 'mission_dispatch': False,
          'authorize_called': False, 'prepare_initial_action_called': False,
          'scope': 'Actual Q receipt admission only; no publication/CI/scientific preflight or physical validation claimed.',
          'maintained_output_sha256': sha(ROOT / 'maintained-qualification.json'),
          'closure_before_sha256': sha(ROOT / 'closure-before.json')}
with (ROOT / 'result.json').open('x') as stream:
    json.dump(report, stream, indent=2, sort_keys=True)
    stream.write('\n')
print(json.dumps(report, sort_keys=True))

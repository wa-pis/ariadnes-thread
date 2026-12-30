"""Record the one saved-only first-parent independent review; no science entry."""
from importlib.abc import MetaPathFinder
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

class Guard(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'}:
            raise AssertionError('scientific import: ' + fullname)
sys.meta_path.insert(0, Guard())
ROOT = Path('/Users/agrudin/ariadna/e47-science-20261230/first-01')
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
OUT = ROOT / 'parent-check-independent-review-01'
SCRIPT = WORK / 'continuous-development/audit-genuine-first-parent.py'
SCRIPT_SHA = '6ee6968ccb793317d373904b9e5277f5e3225118deeb67117c4498b92217ef1b'
RECEIPT = ROOT / 'parent-check-01/receipt.json'
RECEIPT_SHA = '69adec6852817d1a5c7d309b79527bb859959b9bc9517dac579d19bbaa26883c'
HEAD = 'a2a52af1c1c937c28312ec55d1be302c961b2bcc'

def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def pin(path):
    return {'path': str(path), 'sha256': sha(path)}

def publish(path, value):
    with path.open('xb') as stream:
        stream.write(encode(value))
        stream.flush()
        os.fsync(stream.fileno())

def snapshot(label):
    results = {}
    for name, tail in [('head', ['rev-parse', 'HEAD']), ('status', ['status', '--porcelain=v1', '-z', '--untracked-files=all'])]:
        argv = ['/usr/bin/git', '-C', str(REPO), *tail]
        p = subprocess.run(argv, capture_output=True, check=False, env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
        for stream, raw in [('stdout', p.stdout), ('stderr', p.stderr)]:
            with (OUT / (label + '-git-' + name + '.' + stream)).open('xb') as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
        assert p.returncode == 0
        results[name] = {'argv': argv, 'returncode': p.returncode,
                         'stdout': pin(OUT / (label + '-git-' + name + '.stdout')),
                         'stderr': pin(OUT / (label + '-git-' + name + '.stderr'))}
        assert p.stdout == (HEAD + '\n').encode() if name == 'head' else p.stdout == b''
    q = json.loads((REPO / 'docs/adr/experiments/0460-qualification.json').read_bytes())
    sources = {name: sha(REPO / name) for name in q['inputs']['sources']}
    assert sources == q['inputs']['sources'] and len(sources) == 181
    claims = {str(p): {'bytes': p.stat().st_size, 'sha256': sha(p)}
              for p in Path('/Users/agrudin/ariadna/e46-state/claims').rglob('*') if p.is_file()}
    value = {'head': HEAD, 'git': results, 'sources': sources, 'permanent_claims': claims,
             'qualification': pin(REPO / 'docs/adr/experiments/0460-qualification.json')}
    publish(OUT / (label + '.json'), value)
    return value

def main():
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
    assert sys.version_info[:3] == (3, 12, 14)
    assert sha(SCRIPT) == SCRIPT_SHA and sha(RECEIPT) == RECEIPT_SHA
    OUT.mkdir()
    before = snapshot('before')
    argv = [sys.executable, '-IB', str(SCRIPT), str(RECEIPT), RECEIPT_SHA]
    started = time.monotonic()
    with (OUT / 'stdout').open('xb') as stdout, (OUT / 'stderr').open('xb') as stderr:
        child = subprocess.Popen(argv, cwd=WORK, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
        _, status, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
        for stream in (stdout, stderr):
            stream.flush()
            os.fsync(stream.fileno())
    elapsed = time.monotonic() - started
    after = snapshot('after')
    immutable = all(before[k] == after[k] for k in ['head', 'sources', 'permanent_claims', 'qualification'])
    value = {'schema': 'ariadna-e47-genuine-first-parent-independent-review-process-v1',
        'argv': argv, 'cwd': str(WORK), 'returncode': child.returncode, 'raw_wait_status': status,
        'elapsed_s': elapsed, 'cpu_user_s': usage.ru_utime, 'cpu_system_s': usage.ru_stime,
        'cpu_s': usage.ru_utime + usage.ru_stime, 'maximum_resident_set_size_bytes': usage.ru_maxrss,
        'stdout': pin(OUT / 'stdout'), 'stderr': pin(OUT / 'stderr'),
        'before': pin(OUT / 'before.json'), 'after': pin(OUT / 'after.json'),
        'source_head_claims_unchanged': immutable, 'script': pin(SCRIPT), 'wrapper': pin(Path(__file__)),
        'old_checker_receipt': pin(RECEIPT), 'scientific_imports': [], 'native_calls': 0,
        'claims_consumed': 0, 'checkout_parent_producer_writes': 0,
        'scope': 'Actual wait4 resource accounting for saved-only independent spine/custody review; original native old-generation main(check) evidence remains separate.'}
    publish(OUT / 'process.json', value)
    assert child.returncode == 0 and immutable
    report = json.loads((OUT / 'stdout').read_bytes())
    assert report['passed'] is True
    print(encode({'process': pin(OUT / 'process.json'), 'review': pin(OUT / 'stdout'), 'returncode': child.returncode}).decode(), end='')

if __name__ == '__main__':
    main()

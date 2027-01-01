"""Finite source/recorded artificial-probe review; never execute candidate code."""
import ast
import difflib
import hashlib
import json
import stat
from pathlib import Path

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
P = B / 'full05-fixture-cow-fix-preparation-01'
R = Path('/Users/agrudin/dev/my/ariadna')
O = Path(__file__).parent
checks = []
pins = {}


def check(name, value):
    if not value:
        raise AssertionError(name)
    checks.append(name)


def pin(path):
    path = Path(path)
    value = path.lstat()
    check('regular ' + str(path), stat.S_ISREG(value.st_mode) and not path.is_symlink())
    data = path.read_bytes()
    result = {'path': str(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    pins[str(path)] = result
    return result


def read(path):
    pin(path)
    return json.loads(Path(path).read_text())


def functions(path):
    return {f.name: f for f in ast.parse(Path(path).read_text()).body if isinstance(f, ast.FunctionDef)}


original = read(P / 'original-source-pins.json')
for value in original['sources']:
    check('original canonical pin unchanged ' + value['path'], pin(value['path']) == value)
helper = P / 'candidate/tests/immutable_test_template.py'
tests = P / 'candidate/tests/test_immutable_test_template.py'
check('held helper', pin(helper)['sha256'] == 'fdcaee02d9fbb5831f0d565412bc42ea0d5ac2f017a90af58e92968c4a4771b6')
check('held tests', pin(tests)['sha256'] == '551186f5b4fc317cc3a32450ed656836095c1f48a074037c057cf11781053db8')
check('held patch', pin(P / 'fixture-copy-cow.patch')['sha256'] == '6b60bc3ec9d7af3525b030a494ffcdf9f0df516ce5a4ca1ac1c377d08d07307a')
expected_patch = ''
for relative in ('tests/immutable_test_template.py', 'tests/test_immutable_test_template.py'):
    expected_patch += ''.join(difflib.unified_diff((R / relative).read_text().splitlines(True), (P / 'candidate' / relative).read_text().splitlines(True), fromfile='a/' + relative, tofile='b/' + relative))
check('patch is exact two-file diff against current bytes', expected_patch == (P / 'fixture-copy-cow.patch').read_text())
old = functions(R / 'tests/immutable_test_template.py')
new = functions(helper)
for name in old:
    a = ast.dump(old[name], include_attributes=False)
    if name == 'copy_template':
        cloned = ast.parse(ast.unparse(new[name])).body[0]
        call = cloned.body[-1].value.args[0]
        check('sole copy_template keyword addition', isinstance(call, ast.Call) and len(call.keywords) == 1 and call.keywords[0].arg == 'copy_function' and isinstance(call.keywords[0].value, ast.Name) and call.keywords[0].value.id == '_copy_template_file')
        call.keywords = []
        check('existing path/disjoint guards exact AST', ast.dump(cloned, include_attributes=False) == a)
    else:
        check('guard inventory/context exact AST ' + name, ast.dump(new[name], include_attributes=False) == a)
check('only two new helper functions', set(new) - set(old) == {'_clone_file', '_copy_template_file'})
old_tests = functions(R / 'tests/test_immutable_test_template.py')
new_tests = functions(tests)
for name in old_tests:
    check('every preexisting test exact AST ' + name, ast.dump(old_tests[name], include_attributes=False) == ast.dump(new_tests[name], include_attributes=False))
text = helper.read_text()
check('lazy Darwin C symbols', not any(isinstance(n, (ast.Import, ast.ImportFrom)) and any(alias.name == 'ctypes' for alias in n.names) for n in ast.parse(text).body) and 'import ctypes' in ast.get_source_segment(text, new['_clone_file']))
check('narrow selection exact predicate', 'sys.platform == "darwin" and original.name == "controls.tar.gz"' in text and 'stat.S_ISREG(metadata.st_mode) and metadata.st_size >= _CLONE_MIN_BYTES' in text and '_CLONE_MIN_BYTES = 8 * 1024 * 1024' in text)
check('only unsupported fallbacks', '(errno.EXDEV, errno.ENOTSUP, errno.ENOSYS, errno.EINVAL)' in text and 'return shutil.copy2(source, destination)' in text and 'shutil.copystat(original, copied)' in text)
check('clone ABI nofollow ACL and explicit errno', 'clone.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]' in text and 'clone.restype = ctypes.c_int' in text and '1 | 4' in text and 'ctypes.get_errno()' in text)
check('no hardlinks or replacement/deletion APIs', not any(isinstance(n, ast.Attribute) and n.attr in {'link', 'hardlink_to', 'replace', 'unlink', 'remove', 'rmtree'} for n in ast.walk(ast.parse(text))))
captures = {}
for prefix in ('focused-01', 'ruff-01', 'actual-copy-probe-process-01'):
    raw = read(P / (prefix + '.process.json'))
    check('natural raw0 ' + prefix, raw['raw_wait_status'] == 0 and raw['returncode'] == 0)
    for stream in ('stdout', 'stderr'):
        value = pin(P / (prefix + '.' + stream))
        check('raw stream bound ' + prefix + stream, value['sha256'] == raw[stream + '_sha256'])
    check('empty stderr ' + prefix, (P / (prefix + '.stderr')).stat().st_size == 0)
    captures[prefix] = raw
check('actual focused 26 passed', (P / 'focused-01.stdout').read_text().splitlines()[-1] == '26 passed in 0.53s')
check('actual Ruff passed', (P / 'ruff-01.stdout').read_text().strip() == 'All checks passed!')
probe_source = (P / 'actual-copy-probe.py').read_text()
pin(P / 'actual-copy-probe.py')
probe = P / 'actual-copy-probe-01'
pr = read(probe / 'report.json')
check('probe stdout exact report', json.loads((P / 'actual-copy-probe-process-01.stdout').read_text()) == pr)
check('probe exact held source and actual clone success', pr['candidate_source']['path'] == str(helper) and pr['candidate_source']['sha256'] == pin(helper)['sha256'] and pr['actual_clonefile_success_count'] == 2 and pr['ordinary_fallback_count'] == 0 and pr['private_future_writes_source_and_both_copies'])
check('probe records actual lowlevel call before success append', probe_source.index('actual_clone(original, destination)') < probe_source.index('calls.append(') and 'helper._clone_file = observed_clone' in probe_source)
before = read(probe / 'source-before.json')
copied = read(probe / 'copies-before-private-writes.json')
after = read(probe / 'copies-after-private-writes.json')['rows']
check('recorded three independent same volume', len(copied['rows']) == len(after) == 3 and len({r['ino'] for r in copied['rows']}) == 3 and len({r['dev'] for r in copied['rows']}) == 1 and len(copied['actual_clone_calls']) == 2)
held = lambda r: {**r['preserved'], 'xattrs_hex': {k: v for k, v in r['preserved']['xattrs_hex'].items() if k != 'com.apple.provenance'}, 'provenance_present': 'com.apple.provenance' in r['preserved']['xattrs_hex']}
check('source held identity unchanged by clones excluding read atime', all(before[k] == copied['rows'][0][k] for k in before if k != 'atime_ns'))
for row in copied['rows']:
    check('all held metadata/bytes equal before private writes ' + row['path'], held(row) == held(before) and row['sha256'] == before['sha256'] and row['size'] == 8388608 and row['nlink'] == 1 and row['preserved']['xattrs_hex']['org.ariadna.fixture-copy-probe'] == b'fresh-artificial-only'.hex())
size = 8388608
expected = (b'AC' + b'A' * (size - 2), b'B' + b'A' * (size - 1), b'AAD' + b'A' * (size - 3))
for row, payload in zip(after, expected, strict=True):
    path = Path(row['path'])
    check('only fresh own synthetic probe payload', path in (probe / 'source/controls.tar.gz', probe / 'first/controls.tar.gz', probe / 'second/controls.tar.gz'))
    value = pin(path)
    check('current actual private bytes ' + str(path), value['bytes'] == size and value['sha256'] == row['sha256'] == hashlib.sha256(payload).hexdigest())
    s = path.lstat()
    check('current private probe inode held ' + str(path), s.st_ino == row['ino'] and s.st_dev == row['dev'] and s.st_nlink == row['nlink'] == 1 and s.st_ctime_ns == row['ctime_ns'])
for value in original['sources']:
    check('original unchanged after review ' + value['path'], pin(value['path']) == value)
value = {'schema': 'ariadna-test-fixture-cow-copy-independent-source-record-review-v1', 'passed': True, 'scope': 'Held source and actual finite artificial-only focused/Ruff/APFS-probe evidence; no candidate execution by reviewer.', 'check_count': len(checks), 'checks': checks, 'inputs': list(pins.values()), 'captures': captures, 'new_test_functions': sorted(set(new_tests) - set(old_tests)), 'findings': ['Narrow Darwin-only regular controls.tar.gz>=8MiB selection; ordinary copy2 branch retained elsewhere.', 'Existing inventory/context/disjointness guards and all prior test bodies remain AST-identical; only copytree copy_function is added.', 'Actual probe recorded two successful clonefile calls without fallback; three fresh independent same-volume inodes retain held metadata/customxattr and allow private writes.', 'Only unsupported-filesystem/ABI fallback errors trigger ordinary copy2; ENOSPC/EACCES/EIO/EEXIST remain failures.', 'No source/canonical/original fixture transformations were performed by this review.'], 'limits': ['Finite focused26 and fresh3x8MiB probes are not a full-suite or future hosted-CI qualification.', 'The review rehashes only24MiB of newly manufactured probe bytes, never old fixture archives or scientific payloads.', 'No full-suite saving guarantee or exclusive causal capacity claim; remaining deep ZIP fixture allocations still require actual storage readiness.', 'A subsequent changed test/helper scope needs its own genuine qualification. No production/source184 behavior or physical/scientific authority is changed by this patch.']}
(O / 'report.json').write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
print(json.dumps({'passed': True, 'checks': len(checks), 'report': pin(O / 'report.json')}, sort_keys=True))

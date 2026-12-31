"""Read-only stdlib custody check; does not import project code or send signals."""
import ast
import copy
import difflib
import hashlib
import json
from pathlib import Path

BASE = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
HERE = Path(__file__).parent
HELD = BASE / 'full03-watchdog-independent-investigation-02'
CHECKS = []


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(name, condition):
    assert condition, name
    CHECKS.append(name)


def descriptor(path):
    check('regular non-symlink ' + str(path), path.is_file() and not path.is_symlink())
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}


expected = {
    'candidate_test.py': '9a1201906ccd26212dfef943d682c7827033ffd20d8371bbf33cfb8a24746fa3',
    'candidate-test-only.patch': '5f7ab72e0a0d8e9a80d86d1f7a214731e585faa01ca073155a2967ee3d9d97bf',
    'candidate-negative-controls.py': '069dd5a8b5d92d82a71146e89e1957f0416414d8016eeb3dbba29868012996bc',
    'candidate-negative-controls.json': '32728e3840fda52786ffeb18bd7d362a4995619254c6998d50acab5a3cf7be3d',
    'candidate-negative-controls-01.process.json': '097c23f4b54c1ae13ad6471c95c5d855cbdac6034553f5fe28174b66c2b68588',
    'candidate-isolated-01.process.json': 'f3be7f6d93c26e8dd3d71e0452dfeb0f8f19437f3f7a0f379a731966b8d36b02',
}
pins = {}
for name, wanted in expected.items():
    pins[name] = descriptor(HELD / name)
    check('exact author pin ' + name, pins[name]['sha256'] == wanted)

members = json.loads((HELD / 'members.json').read_text())
seen = set()
for row in members['members']:
    relative = Path(row['path'])
    check('safe unique member ' + row['path'],
          not relative.is_absolute() and '..' not in relative.parts and row['path'] not in seen)
    seen.add(row['path'])
    actual = descriptor(HELD / relative)
    check('member bytes ' + row['path'], actual['bytes'] == row['bytes'] and actual['sha256'] == row['sha256'])
check('held member manifest complete', members['complete'] is True and len(seen) == 15)
pins['held02_members'] = descriptor(HELD / 'members.json')

before = json.loads((HELD / 'before-source-pins.json').read_text())
check('before and after source lists identical', before == json.loads((HELD / 'after-source-pins.json').read_text()))
source_pins = {}
for relative, wanted in before.items():
    actual = descriptor(REPO / relative)
    check('canonical still frozen ' + relative, actual['sha256'] == wanted)
    source_pins[relative] = actual
source_pins['tests/test_research_sensitivity_derived.py'] = descriptor(REPO / 'tests/test_research_sensitivity_derived.py')
source_pins['tests/conftest.py'] = descriptor(REPO / 'tests/conftest.py')

target = 'test_watchdog_is_active_before_first_request_read'
test_path = REPO / 'tests/test_research_central_trial_cli.py'
original = test_path.read_text()
old_tree = ast.parse(original)
new_tree = ast.parse((HELD / 'candidate_test.py').read_text())
old = next(n for n in old_tree.body if isinstance(n, ast.FunctionDef) and n.name == target)
new = next(n for n in new_tree.body if isinstance(n, ast.FunctionDef) and n.name == target)
old_lines = original.splitlines(keepends=True)
replacement = ast.get_source_segment((HELD / 'candidate_test.py').read_text(), new) + '\n'
proposed = ''.join(old_lines[:old.lineno - 1]) + replacement + ''.join(old_lines[old.end_lineno:])
actual_diff = ''.join(difflib.unified_diff(original.splitlines(keepends=True), proposed.splitlines(keepends=True),
                                       fromfile='a/tests/test_research_central_trial_cli.py',
                                       tofile='b/tests/test_research_central_trial_cli.py'))
check('exact in-memory patch', actual_diff == (HELD / 'candidate-test-only.patch').read_text())
masked_old, masked_new = copy.deepcopy(old_tree), ast.parse(proposed)
for tree in (masked_old, masked_new):
    next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == target).body = [ast.Pass()]
check('only existing target body differs', ast.dump(masked_old) == ast.dump(masked_new))
caps_tree = ast.parse((REPO / 'src/space_nav/research_central_trial_cli.py').read_text())
caps = next(ast.literal_eval(n.value) for n in caps_tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == '_CAPS' for t in n.targets))
check('actual production caps unchanged', caps == {'construct': 60., 'proposal-audit': 60., 'native': 180., 'result-audit': 60., 'total': 420.})

for prefix in ('candidate-isolated-01', 'candidate-negative-controls-01'):
    process = json.loads((HELD / (prefix + '.process.json')).read_text())
    check('natural success ' + prefix, process['raw_wait_status'] == 0 and process['returncode'] == 0)
    check('actual 3.12 isolated Python ' + prefix, process['argv'][:2] == [
        '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12', '-IB'])
    for stream in ('stdout', 'stderr'):
        path = HELD / (prefix + '.' + stream)
        check('raw stream bound ' + prefix + '.' + stream, sha(path) == process[stream + '_sha256'])
    check('empty stderr ' + prefix, not (HELD / (prefix + '.stderr')).read_bytes())
    if prefix == 'candidate-isolated-01':
        check('single external node, offline and no cache', process['argv'][2:] == [
            str(HELD / 'run-external-pytest.py'), '-q', '-p', 'no:cacheprovider', '--offline',
            '--basetemp=' + str(HELD / 'candidate-isolated-basetemp'),
            str(HELD / 'candidate_test.py') + '::' + target])
        check('positive stream confirms exactly one pass', '1 passed' in (HELD / (prefix + '.stdout')).read_text())
    else:
        check('exact held negative source invoked', process['argv'][2:] == [str(HELD / 'candidate-negative-controls.py')])

negative = json.loads((HELD / 'candidate-negative-controls.json').read_text())
expected_failures = {
    'unarmed-before-request': (21, "assert 0 < remaining <= trial._CAPS['total'] and interval == 0"),
    'nonraising-handler': (28, "raise AssertionError('watchdog signal handler did not interrupt the request')"),
    'blocked-before-request': (24, 'assert signal.SIGALRM not in signal.pthread_sigmask(signal.SIG_BLOCK, set())'),
    'timer-leak': (38, 'assert signal.getitimer(signal.ITIMER_REAL) == timer'),
    'handler-not-restored': (39, 'assert signal.getsignal(signal.SIGALRM) is sentinel'),
    'omit-entry-unblock': (24, 'assert signal.SIGALRM not in signal.pthread_sigmask(signal.SIG_BLOCK, set())'),
    'omit-blocked-mask-restoration': (40, 'assert signal.pthread_sigmask(signal.SIG_BLOCK, set()) == mask | {signal.SIGALRM}'),
}
check('exact seven distinct controls', negative['count'] == 7 and len(negative['controls']) == 7
      and {r['damage'] for r in negative['controls']} == set(expected_failures))
candidate_lines = (HELD / 'candidate_test.py').read_text().splitlines()
for row in negative['controls']:
    line, code = expected_failures[row['damage']]
    check('specific oracle refusal ' + row['damage'], row['refused'] is True and row['exception'] == 'AssertionError'
          and row['candidate_frame'] == {'line': line, 'code': code} and candidate_lines[line - 1].strip() == code)
check('negative report candidate bound', negative['candidate_sha256'] == expected['candidate_test.py'])
check('negative report restored all private state', negative['all_private_signal_states_restored'] is True
      and negative['real_primitives_used_for_safety_cleanup'] is True)
negative_stdout = json.loads((HELD / 'candidate-negative-controls-01.stdout').read_text())
check('negative raw stream agrees', negative_stdout == {'passed': True, 'negative_controls': 7, 'all_private_signal_states_restored': True})

output = {
    'schema': 'ariadna-first-request-watchdog-independent-custody-v1',
    'passed': True,
    'checks': CHECKS,
    'check_count': len(CHECKS),
    'candidate_and_author_evidence': pins,
    'canonical_source_pins': source_pins,
    'canonical_patch_applied': False,
    'project_imports': 0,
    'scientific_or_native_operations': 0,
    'signals_sent_by_reviewer': 0,
    'test_runs_by_reviewer': 0,
    'full_failure_cause_confirmed': False,
    'limitation': 'Verifies saved author execution/custody and patch scope; source semantics independently reviewed separately. Actual Full03 traceback remains required.',
}
with (HERE / 'custody-checks.json').open('x') as stream:
    stream.write(json.dumps(output, sort_keys=True, indent=2) + '\n')
print(json.dumps({'passed': True, 'read_only_custody_checks': len(CHECKS), 'project_imports': 0, 'test_runs': 0}))

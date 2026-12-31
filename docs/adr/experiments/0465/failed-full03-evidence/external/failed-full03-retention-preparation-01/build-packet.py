"""Build external historical catalog; never copies to the repository."""
import ast
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
from decimal import Decimal

BASE = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
HERE = Path(__file__).parent
FULL = BASE / 'numerical-ci-qualification-20261230-03'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def desc(path):
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path.read_bytes())}


def put(name, value):
    with (HERE / name).open('x') as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2) + '\n')


before = json.loads((FULL / 'before.json').read_text())
test = 'tests/test_research_central_trial_cli.py'
head = before['head']
command = ['git', '-C', str(REPO), 'show', head + ':' + test]
git = subprocess.run(command, capture_output=True)
assert git.returncode == 0 and not git.stderr
assert len(git.stdout) == before['files'][test]['bytes'] and sha(git.stdout) == before['files'][test]['sha256']
with (HERE / 'original-test-from-git.py').open('xb') as stream:
    stream.write(git.stdout)
with (HERE / 'original-git.stderr').open('xb') as stream:
    stream.write(git.stderr)
put('original-git.process.json', {'argv': command, 'returncode': git.returncode,
    'capture_scope': 'stdlib subprocess read-only Git blob; no fabricated raw wait status or timer metrics',
    'stdout_file': desc(HERE / 'original-test-from-git.py'), 'stderr_file': desc(HERE / 'original-git.stderr'),
    'authenticated_against_actual_full_before_map': True})

candidate = BASE / 'full03-watchdog-independent-investigation-02/candidate_test.py'
target = 'test_watchdog_is_active_before_first_request_read'
old = git.stdout.decode()
old_node = next(n for n in ast.parse(old).body if isinstance(n, ast.FunctionDef) and n.name == target)
new_node = next(n for n in ast.parse(candidate.read_text()).body if isinstance(n, ast.FunctionDef) and n.name == target)
lines = old.splitlines(keepends=True)
patched = ''.join(lines[:old_node.lineno - 1]) + ast.get_source_segment(candidate.read_text(), new_node) + '\n' + ''.join(lines[old_node.end_lineno:])
assert patched.encode() == (REPO / test).read_bytes()
patch = ''.join(difflib.unified_diff(old.splitlines(keepends=True), patched.splitlines(keepends=True),
    fromfile='a/' + test, tofile='b/' + test))
assert patch == (BASE / 'full03-watchdog-independent-investigation-02/candidate-test-only.patch').read_text()
with (HERE / 'corrected-test-snapshot.py').open('xb') as stream:
    stream.write(patched.encode())

result = json.loads((FULL / 'result.json').read_text())
last = json.loads((BASE / 'full03-lifecycle-monitor-01/monitor-0200.details.json').read_text())
prior = json.loads((BASE / 'full03-lifecycle-monitor-01/monitor-0199.details.json').read_text())
facts = {
    'schema': 'ariadna-full03-authenticated-historical-failure-facts-v1',
    'qualification_passed': False, 'scientific_execution_authorized': False,
    'actual_pytest': {'failed': 1, 'passed': 12844, 'skipped': 53, 'deselected': 532, 'elapsed_s': '10199.59',
        'failed_node': 'tests/test_research_central_trial_cli.py::' + target, 'failure_line': 208,
        'failure_assertion': 'time.monotonic()-started < .15',
        'observed_elapsed_s': str(Decimal('120977.251116') - Decimal('120977.089244458')),
        'expected_TimeoutError_was_caught': True,
        'cause_limit': 'Actual trace proves only the elapsed assertion failed after expected TimeoutError. It does not identify OS clock, cold import or host scheduling as cause.'},
    'actual_Make': {'raw_wait_status': result['raw_wait_status'], 'exit_code': result['exit_code'],
        'elapsed_s': str(result['elapsed_s']), 'cpu_user_s': str(result['cpu_user_s']),
        'cpu_system_s': str(result['cpu_system_s']),
        'cpu_total_s': str(Decimal(str(result['cpu_user_s'])) + Decimal(str(result['cpu_system_s']))),
        'maxrss_bytes': result['maxrss_bytes'], 'cancelled_signals': result['cancelled_signals']},
    'head': head, 'original_test_from_actual_Git_head': desc(HERE / 'original-test-from-git.py'),
    'original_source_map_entry': before['files'][test], 'exact_held02_patch_applied_by_root': True,
    'corrected_test_snapshot': desc(HERE / 'corrected-test-snapshot.py'),
    'root_postpatch_focused_scope': '35 passed: full central-trial module plus four unchanged derived actual-expiry nodes; not a full-suite result',
    'observational_gap': {'monitor0199_utc': prior['utc'], 'monitor0200_utc': last['utc'],
        'scope': 'Saved monitor snapshots bound the observation interval only; date/timestamp differences are not evidence of an OS clock cause.'},
    'terminal_observations': {'exact_six_births_gone': not any(last['births'].values()),
        'global_process_scan': last['global_process_scan'], 'signals_sent_by_monitor': last['signals_sent']},
    'original_external_full_tree_preserved': True, 'pytest_tree_traversed_or_hashed_by_producer': False,
    'canonical_writes_by_producer': 0, 'new_science_or_physical_integrations_by_producer': 0,
    'earlier_watchdog_review_pending_trace_text_retained_as_historical': True,
}
put('facts.json', facts)

selected = []
for path in sorted(FULL.iterdir()):
    if path.is_file() and not path.is_symlink():
        selected.append(path)
    elif path.name not in {'pytest', 'pytest-cache'}:
        assert path.name in {'supervisor', 'power', 'source-review-01'}
        selected.extend(p for p in path.rglob('*') if p.is_file())
for name in ('full03-watchdog-independent-investigation-01', 'full03-watchdog-independent-investigation-02',
             'watchdog-first-request-independent-review-01', 'qualification-full-launch-preparation-01'):
    selected.extend(p for p in (BASE / name).iterdir() if p.is_file())
integration = BASE / 'pareto-integration-01'
for stem in ('full03-terminal-owner-audit-01', 'full03-current-frozen-gate-01', 'full03-failure-collection-01',
             'full03-owned-resources-02', 'full-launch-01', 'full-monitor-process-03', 'watchdog-actual-focused-01'):
    selected.extend(integration / (stem + ext) for ext in ('.process.json', '.stdout', '.stderr'))
selected.extend(integration / name for name in ('full03-failure-node-inference-01.json',
    'full03-owned-resource-02.json', 'read-full03-owned-resources-02.py', 'full-observation-03.json'))
monitor = BASE / 'full03-lifecycle-monitor-01'
for number in ('0199', '0200'):
    selected.extend(monitor / ('monitor-' + number + ext) for ext in ('.json', '.details.json', '.host.stdout', '.host.stderr'))
selected.extend(p for p in monitor.iterdir() if p.is_file() and not p.name.startswith('monitor-'))
selected.extend(HERE / name for name in ('original-test-from-git.py', 'original-git.stderr', 'original-git.process.json',
    'corrected-test-snapshot.py', 'facts.json', 'README.md', 'retain-failed-full03.py', 'build-packet.py'))
assert len(selected) == len(set(selected))
spec = importlib.util.spec_from_file_location('external_historical_retainer', HERE / 'retain-failed-full03.py')
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
rows = []
for path in sorted(selected):
    data = helper.screened(path)
    rows.append({'source': str(path), 'destination': 'external/' + str(path.relative_to(BASE)),
                 'bytes': len(data), 'sha256': sha(data)})
put('selected-members.json', {'schema': 'ariadna-failed-full03-selected-members-v1', 'qualification_passed': False,
    'member_count': len(rows), 'total_bytes': sum(row['bytes'] for row in rows), 'members': rows,
    'source_selection': 'All regular failed-full root and supervisor/power/source-review support, both watchdog roots/raw, independent review, selected exact root receipts, terminal monitors0199/0200 and original launch preparation. No pytest/cache traversal.',
    'self_excluded': True})
put('proposal.json', {'schema': 'ariadna-failed-full03-retention-proposal-v1', 'destination': str(helper.DEST),
    'qualification_passed': False, 'canonical_copy_executed': False,
    'catalog': desc(HERE / 'selected-members.json'), 'helper': desc(HERE / 'retain-failed-full03.py'),
    'facts': desc(HERE / 'facts.json'),
    'unarchived_scope': [str(FULL / 'pytest'), str(FULL / 'pytest-cache'),
        'Watchdog isolated basetemp directories; unchanged original external fixtures remain local, were neither traversed/hashed here nor deleted.',
        'Lifecycle monitor snapshots0001-0198 remain external; selected0199/0200 show the last observed progress and terminal boundary.'],
    'external_dependencies': ['Historical receipt absolute paths, installed native app/binary, Python/runtime/kernel paths, original pytest fixtures and previous qualification proofs remain original external operands; this textual packet alone is not standalone replay authority.',
        'Full source inventory and frozen checkout are pinned by before/after; only the failed test blob and corrected test bytes are additionally saved as code here. Historical Git head remains required for broader source reconstruction.',
        'Credential screening detects explicit high-confidence signatures only and is not a guarantee of absence.',
        'Copy is exclusive but not atomic; failure after mkdir leaves partial evidence without final retention-manifest; retry refuses existing destination. No cleanup/deletion is automated.'],
    'copy_guards': ['Exact explicit root review pins helper/catalog/proposal.', 'Actual failed result, natural raw status512, original trace/counts and Make streams unchanged.',
        'Before equals after; root actual cold audit cleanup true/success false and freeze gate six exact births gone/claims unchanged.',
        'Current four permanent claim bytes/path set unchanged, no canonical0465 Q, no failed03 retainer receipt.',
        'No Full04 intent yet: copying is forbidden after the fresh freeze begins.', 'Every selected UTF8 regular non-symlink byte pin and screening passes before/after copy.']})
put('root-review.template.json', {'schema': 'ariadna-failed-full03-retention-review-v1', 'reviewer': 'root',
    'verdict': 'PENDING', 'canonical_copy_authorized': False, 'qualification_passed': False,
    'physical_execution_authorized': False, 'helper': desc(HERE / 'retain-failed-full03.py'),
    'catalog': desc(HERE / 'selected-members.json'), 'proposal': desc(HERE / 'proposal.json')})
print(json.dumps({'external_packet_built': True, 'member_count': len(rows), 'total_bytes': sum(r['bytes'] for r in rows),
                  'catalog': desc(HERE / 'selected-members.json'), 'proposal': desc(HERE / 'proposal.json')}))

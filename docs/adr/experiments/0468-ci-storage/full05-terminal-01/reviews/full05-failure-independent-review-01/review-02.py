"""Bounded stdlib-only forensic reconstruction of natural failed Full05."""
import collections
import hashlib
import json
import re
import stat
from pathlib import Path

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
F = B / 'numerical-ci-qualification-20261231-05'
R = Path('/Users/agrudin/dev/my/ariadna')
O = Path(__file__).parent
OBS = B / 'ci-shard-integration-actual-01/full05-observations-01'
pins = {}
checks = []


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    checks.append(name)


def pin(path):
    path = Path(path)
    info = path.lstat()
    check('regular input ' + str(path), stat.S_ISREG(info.st_mode) and not path.is_symlink())
    data = path.read_bytes()
    value = {'path': str(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    pins[str(path)] = value
    return value


def read(path):
    pin(path)
    return json.loads(Path(path).read_text())


stdout = F / 'make.stdout'
stderr = F / 'make.stderr'
rawlog = stdout.read_bytes()
lines = rawlog.decode().splitlines()
result = read(F / 'result.json')
check('genuine natural failure result', result['exit_code'] == 2 and result['raw_wait_status'] == 512 and result['success'] is False and result['cancelled_signals'] == [])
check('frozen lifecycle flags', result['frozen_checkout'] is True and result['diagnostic_lifecycle_frozen'] is True and result['source_count'] == 184 and result['source_sha256'] == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de')
for stream in ('stdout', 'stderr'):
    check('raw Make stream ' + stream, pin(F / ('make.' + stream))['sha256'] == result['log_sha256'][stream])
check('actual Make stderr', stderr.read_text() == 'ERROR conda.cli.main_run:execute(148): `conda run python -m pytest -q -ra --offline` failed. (See above for error)\nmake: *** [test-unit] Error 1\n')
summary = {kind: [(i + 1, line.split(' ', 1)[1]) for i, line in enumerate(lines) if line.startswith(kind + ' ')] for kind in ('ERROR', 'FAILED')}
check('exact80 unique nodes', len(summary['ERROR']) == 72 and len(summary['FAILED']) == 8 and len({node for rows in summary.values() for _, node in rows}) == 80)
check('actual final counts', lines[-1] == '8 failed, 12801 passed, 53 skipped, 532 deselected, 72 errors in 14445.60s (4:00:45)')
progress = ''.join(line.split(' ')[0] for line in lines if re.fullmatch(r'[.sFE]+(?: +\[ *\d+%\])?', line))
check('independent entire progress count', collections.Counter(progress) == {'.': 12801, 's': 53, 'F': 8, 'E': 72})
failure_start = next(i for i, line in enumerate(lines) if line.startswith('===') and 'FAILURES' in line)
summary_start = next(i for i, line in enumerate(lines) if line.startswith('===') and 'short test summary' in line)
headers = [(i, re.fullmatch(r'_+ (test_.+?) _+', lines[i]).group(1)) for i in range(failure_start + 1, summary_start) if re.fullmatch(r'_+ (test_.+?) _+', lines[i])]
check('all8 failure traceback headers', len(headers) == 8)
failures = []
for number, (start, name) in enumerate(headers):
    end = headers[number + 1][0] if number + 1 < len(headers) else summary_start
    section = lines[start:end]
    matches = [(line, node) for line, node in summary['FAILED'] if node.split('::')[-1] == name]
    check('unique FAILED traceback-to-node binding ' + name, len(matches) == 1)
    exception_rows = [(start + i + 1, line) for i, line in enumerate(section) if line.startswith('E ') and line[1:].strip()]
    check('every failure exception explicit Errno28 ' + name, exception_rows and all('OSError: [Errno 28] No space left on device' in value for _, value in exception_rows))
    site = 'directory mkdir' if name == 'test_cold_timeout_preserves_failure_and_stops_before_checker' else 'artificial ZIP write'
    check('direct write or mkdir first cause ' + name, 'os.mkdir(self, mode)' in '\n'.join(section) if site == 'directory mkdir' else 'self._fileobj.write(data)' in '\n'.join(section))
    failures.append({'nodeid': matches[0][1], 'summary_line': matches[0][0], 'section_first_line': start + 1, 'section_last_line': end, 'first_cause': 'explicit OSError [Errno28] ENOSPC', 'operation': site, 'first_errno28_line': exception_rows[0][0], 'all_errno28_exception_lines': [line for line, _ in exception_rows], 'independent_assertion_failure_observed': False, 'secondary_zip_close_exceptions': len(exception_rows) - 1})
peer_path = B / 'full05-error-sections-independent-review-01/report.json'
check('independent72 map pin', pin(peer_path)['sha256'] == '208e8f2d4b0cff42f6026c09438c7feba0843985253a91d1d12e249f4bf121a6')
peer = read(peer_path)
check('peer exact72 summary nodes', {x['nodeid'] for x in peer['error_node_map']} == {node for _, node in summary['ERROR']})
for item in peer['error_node_map']:
    section = lines[item['section_first_line'] - 1:item['section_last_line']]
    check('immediate tmp_path failure ' + item['nodeid'], 'could not create numbered dir' in '\n'.join(section) and 'after 10 tries' in '\n'.join(section) and not any('AssertionError' in line or '[Errno 28]' in line for line in section))
    check('actual suppressed errno ' + item['nodeid'], lines[item['swallowing_except_line'] - 1].strip() == 'except Exception:' and lines[item['swallowing_except_line']].strip() == 'pass')
completion = read(F / 'owner-completion.json')
terminal = read(F / 'native-owner-terminal.json')
check('actual failed completion and cleanup', completion['success'] is False and completion['cancelled'] is False and completion['power_assertion_released'] is True and not any(completion['final_same_identities'].values()) and len(completion['cleanup']) == 2 and all(x['print_after'] == 113 for x in completion['cleanup']))
check('actual raw failed owner receipt', completion['receipt']['raw_wait_status'] == 512 and completion['receipt']['returncode'] == 2 and terminal['termination_status'] == 2)
before = read(F / 'before.json')
after = read(F / 'after.json')
check('entire saved frozen checkout before equals after', before == after)
check('no failedFull05 baseQ', not (R / 'docs/adr/experiments/0467-base-qualification.json').exists())
make = read(F / 'workload-start.json')['identity']
known = {**completion['known'], 'native_owner': completion['native_owner'], 'controller': completion['controller'], 'make': make}
last = read(OBS / 'observation-0469.json')
check('all6 actual saved postterminal births absent', set(last['observations']) == set(known) and all(last['observations'][role]['expected'] == identity and last['observations'][role]['same_birth_alive'] is False and last['observations'][role]['current'] is None for role, identity in known.items()))
check('postterminal observation complete', last['make_stdout_bytes'] == len(rawlog) and all(last['files_present'].values()))
check('postterminal observation exact tail', rawlog.decode().endswith(last['make_stdout_tail']))
early = []
for ordinal, expected in ((304, (0, 0)), (305, (8, 72))):
    value = read(OBS / f'observation-{ordinal:04d}.json')
    prefix = rawlog[:value['make_stdout_bytes']].decode()
    check('saved append-only progress tail ' + str(ordinal), prefix.endswith(value['make_stdout_tail']))
    marks = ''.join(line.split(' ')[0] for line in prefix.splitlines() if re.fullmatch(r'[.sFE]+(?: +\[ *\d+%\])?', line))
    check('saved progress failures/errors ' + str(ordinal), (marks.count('F'), marks.count('E')) == expected)
    early.append({'observation': ordinal, 'pin': pin(OBS / f'observation-{ordinal:04d}.json'), 'time_ns': value['time_ns'], 'make_stdout_bytes': value['make_stdout_bytes'], 'failed_markers': expected[0], 'error_markers': expected[1]})
bulk = read(B / 'full02-temp-archive-assessment-01/bulk-04/started.json')
check('all80 markers preceded first bulk recovery', early[1]['time_ns'] < bulk['time_ns'])
source_paths = ['Makefile', 'tests/test_research_affine_closure_cli.py', 'tests/test_research_native_closure_cli.py', 'tests/test_research_central_response_cli.py', 'tests/test_research_central_trial_cli.py', 'tests/test_research_production_lock.py']
source_pins = []
for relative in source_paths:
    if relative not in before['files']:
        continue
    value = pin(R / relative)
    check('frozen cited source ' + relative, {k: value[k] for k in ('bytes', 'sha256')} == before['files'][relative])
    source_pins.append(value)
make_text = (R / 'Makefile').read_text()
check('live blocked by failing unit target', 'test: test-unit test-live' in make_text and '-m live' not in stdout.read_text() and '-q -ra --offline' in stdout.read_text())
value = {
    'schema': 'ariadna-full05-natural-failure-independent-forensic-review-v1',
    'review_completed': True, 'full05_passed': False, 'qualification_issued': False,
    'result': result, 'pytest_counts': {'failed': 8, 'passed': 12801, 'skipped': 53, 'deselected': 532, 'errors': 72, 'selected': 12934, 'elapsed_s': 14445.60},
    'failure_node_map': failures, 'error_node_map': peer['error_node_map'],
    'direct_failed_causes': {'explicit_errno28': 8, 'artificial_zip_writes': 7, 'directory_mkdir': 1, 'independent_assertion_failures_observed': 0},
    'error_causes': {'tmp_path_setup_retry_exhaustion': 72, 'direct_errno28_logged': 0, 'test_body_executed': False, 'underlying_mkdir_errno': 'suppressed by pytest; ENOSPC association is contextual inference, not directly logged for these72'},
    'progress_observations': early, 'first_bulk_started': {'pin': pin(B / 'full02-temp-archive-assessment-01/bulk-04/started.json'), 'time_ns': bulk['time_ns'], 'after_all80_saved_observation_s': (bulk['time_ns'] - early[1]['time_ns']) / 1e9},
    'time_limits': 'All80 markers appeared between saved0304 and0305 before recovery bulk began. Exact per-test wall times were not recorded. Saved times are observational ordering only; no OS-clock or suspension cause is asserted.',
    'live_suite_run': False, 'cleanup': {'saved_completion_power_released': True, 'saved_both_jobs_absent113': True, 'postterminal0469_all6_exact_births_absent': True, 'observation': pin(OBS / 'observation-0469.json'), 'new_pid_queries_or_signals': False},
    'saved_before_after_identical': True, 'permanent_claims_saved_before_after_identical': True,
    'source_pins': source_pins, 'input_pins': list(pins.values()), 'checks': checks, 'check_count': len(checks),
    'limits': ['First reviewer attempt required a self.mkdir spelling absent from the actual pathlib traceback; corrected only to the displayed os.mkdir(self, mode); failed raw/source are preserved.', 'No tests/project/native/scientific APIs, restart, source change, claim, Q production, resource transformation, or fixture-directory walk.', 'Original Full05 logs, failed outputs and all completed computations remain untouched externally.', '8 direct ENOSPC failures and72 generic tmp_path errors are distinguished; no unsupported claim that every underlying mkdir errno was28.', 'No independent scientific or timer assertion failed in displayed tracebacks; setup errors did not exercise their test bodies. This does not certify their behavior under sufficient storage.', 'A failed Full05 cannot provide the proposed successfulFull05 qualification base; a later run would require its own genuine completed evidence.']
}
(O / 'report.json').write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
print(json.dumps({'review_completed': True, 'full05_passed': False, 'checks': len(checks), 'report': pin(O / 'report.json')}, sort_keys=True))

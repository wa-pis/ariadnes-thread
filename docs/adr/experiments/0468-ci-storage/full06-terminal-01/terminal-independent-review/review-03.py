"""Finite read-only Full06 terminal/raw/frozen-scope check; no project imports."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
F = B / 'numerical-ci-qualification-20261231-06'
R = Path('/Users/agrudin/dev/my/ariadna')
O = B / 'full06-observations-01'
OUT = Path(__file__).absolute().parent
pins = {}
checks = []


def check(value, label):
    if not value:
        raise AssertionError(label)
    checks.append(label)


def sha(path):
    check(path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)), 'regular unlinked: ' + str(path))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size}


def read(path):
    pins[str(path)] = desc(path)
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def pin(value):
    path = Path(value['path'])
    check(sha(path) == value['sha256'], 'exact pinned bytes: ' + str(path))
    pins[str(path)] = desc(path)
    return path


def actual_command(label, argv, expected=0):
    label = 'third-' + label
    start = time.time_ns()
    done = subprocess.run(argv, capture_output=True, check=False, env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
    for suffix, data in (('stdout', done.stdout), ('stderr', done.stderr)):
        with (OUT / (label + '.' + suffix)).open('xb') as stream:
            stream.write(data)
    record = {'argv': argv, 'returncode': done.returncode, 'time_ns_before': start,
              'time_ns_after': time.time_ns(), 'GIT_OPTIONAL_LOCKS': '0',
              'stdout': desc(OUT / (label + '.stdout')), 'stderr': desc(OUT / (label + '.stderr'))}
    with (OUT / (label + '.json')).open('x') as stream:
        stream.write(json.dumps(record, sort_keys=True, indent=2) + '\n')
    check(done.returncode == expected and done.stderr == b'', 'actual read-only command: ' + label)
    return done.stdout, record


# Capture the cheap current frozen scope first, while root still holds the freeze.
frozen_window_start = time.time_ns()
before = read(F / 'before.json')
after = read(F / 'after.json')
check(sha(F / 'before.json') == sha(F / 'after.json') ==
      '36761fcfb62ed1c14701faa709d1ebabb27a96ce93bbafebf649e97abaf9de6f', 'exact equal before/after original SHA')
check(before == after, 'original frozen JSON equality')
check(sha(R / '.git/index') == before['index_sha256'], 'current physical index unchanged')
head, head_raw = actual_command('git-head', ['git', '-C', str(R), 'rev-parse', 'HEAD'])
check(head.decode().strip() == before['head'], 'current HEAD unchanged')
status, status_raw = actual_command('git-status', ['git', '-C', str(R), 'status', '--porcelain=v1', '--untracked-files=all'])
check(status.hex() == before['status_hex'], 'current raw porcelain status unchanged')
index, index_raw = actual_command('git-semantic-index', ['git', '-C', str(R), 'ls-files', '-s', '-z'])
check(index.hex() == before['semantic_index_hex'], 'current semantic index unchanged')
sources = before['sources']
check(len(sources) == 184 and hashlib.sha256(encode(sources)).hexdigest() ==
      'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de', 'saved source184 fingerprint')
check({p.relative_to(R).as_posix() for p in (R / 'src/space_nav').rglob('*.py')} == set(sources), 'current exact184 Python path set')
for name, digest in sources.items():
    check(sha(R / name) == digest, 'current184 source bytes: ' + name)
check(sha(R / '.github/workflows/ci.yml') == before['files']['.github/workflows/ci.yml']['sha256'] ==
      '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae', 'current workflow exact4255118')
claims = before['permanent_claims']
check(len(claims) == 5, 'five frozen permanent claims')
claim_root = Path('/Users/agrudin/ariadna/e46-state/claims')
check({str(p) for p in claim_root.rglob('*') if p.is_file()} == set(claims), 'current exact permanent-claim path set')
for path, value in claims.items():
    current = desc(Path(path))
    check(current['sha256'] == value['sha256'] and current['bytes'] == value['bytes'], 'permanent claim unchanged: ' + path)
frozen_window_end = time.time_ns()

intent = read(F / 'intent.json')
intent_sha = '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'
check(sha(F / 'intent.json') == intent_sha and intent['mode'] == 'full' and intent['sources'] == sources, 'actual exact Full06 intent')
for value in intent['pins'].values():
    pin(value)
pin(intent['component_proof'])
pin(intent['diagnostic_evidence'])
result = read(F / 'result.json')
completion = read(F / 'owner-completion.json')
terminal = read(F / 'native-owner-terminal.json')
release = read(F / 'release.json')
admission = read(pin(release['admission']))
plan = read(pin(release['plan']))
check(result['schema'] == 'ariadna-full-qualification-work-result-v1' and result['mode'] == 'full'
      and result['success'] is True and result['frozen_checkout'] is True
      and result['diagnostic_lifecycle_frozen'] is True and result['cancelled_signals'] == []
      and result['raw_wait_status'] == result['exit_code'] == 0
      and result['intent_sha256'] == intent_sha and result['source_count'] == 184
      and result['source_sha256'] == hashlib.sha256(encode(sources)).hexdigest(), 'actual successful frozen Make result')
check(result['command'] == ['make', 'CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'ENV=space-nav', 'check'], 'exact maintained full Make command')
check(read(F / 'workload-start.json')['argv'] == result['command'], 'actual workload argv matches result')
for suffix in ('stdout', 'stderr'):
    check(sha(F / ('make.' + suffix)) == result['log_sha256'][suffix], 'actual Make stream hash: ' + suffix)
check((F / 'make.stderr').read_bytes() == b'', 'actual Make stderr empty')
stdout = (F / 'make.stdout').read_text()
portable = re.findall(r'(?m)^12896 passed, 53 skipped, 532 deselected in ([0-9.]+)s', stdout)
live = re.findall(r'(?m)^532 passed, 12949 deselected in ([0-9.]+)s', stdout)
check(portable == ['11079.21'] and live == ['1234.93'], 'actual unique portable and live successful summaries')
check(stdout.index('12896 passed, 53 skipped, 532 deselected') < stdout.index('532 passed, 12949 deselected'), 'portable precedes actual live completion')
check('ENOSPC' not in stdout and 'No space left on device' not in stdout, 'no ENOSPC in actual completed Make stdout')
known = release['identities']
check(completion['schema'] == 'ariadna-finite-owner-completion-v1'
      and completion['success'] is True and completion['cancelled'] is False
      and completion['intent_sha256'] == intent_sha and completion['worker_result'] == result
      and completion['known'] == known and completion['power_assertion_released'] is True,
      'actual successful owner completion bound to work release')
check(admission['native_owner'] == completion['native_owner'] and admission['controller'] == completion['controller'], 'admitted native/controller exact identity continuity')
check(terminal['termination_reason'] == 1 and terminal['termination_status'] == 0
      and terminal['owner_pid'] == completion['native_owner']['pid']
      and terminal['controller_pid'] == completion['controller']['pid'], 'actual natural native terminal reason1/status0')
check(set(completion['final_same_identities']) == {'observer', 'worker', 'power'}
      and all(v is False for v in completion['final_same_identities'].values()), 'owner final original births gone')
start = read(F / 'supervisor/observer-start.json')
spawn = read(F / 'supervisor/worker-spawn.json')
end = read(F / 'supervisor/observer-exit.json')
check(start['identity'] == spawn['observer_identity'] == end['observer_identity'] == known['observer'], 'observer exact birth continuity start/spawn/end')
check(start['plan_sha256'] == spawn['plan_sha256'] == sha(F / 'supervisor/plan.json'), 'actual supervisor plan digest continuity')
check(spawn['argv'] == known['worker']['argv'] and spawn['worker_pid'] == end['worker_pid'] == known['worker']['pid'], 'actual spawned worker identity binding')
check(end == completion['receipt'] and end['raw_wait_status'] == end['returncode'] == 0, 'actual observer natural raw0 receipt')
for suffix in ('stdout', 'stderr'):
    check(sha(F / 'supervisor' / ('worker.' + suffix)) == end['worker_' + suffix + '_sha256'], 'actual worker raw stream: ' + suffix)
check(len(completion['cleanup']) == 2, 'two maintained jobs cleaned')
for i, item in enumerate(completion['cleanup']):
    check(item['print_after'] == 113, 'recorded job absent: ' + str(i))
    raw = read(F / ('cleanup-after-' + str(i) + '.process.json'))
    check(raw['argv'] == ['/bin/launchctl', 'print', item['target']] and raw['returncode'] == 113, 'actual cleanup launchctl113: ' + str(i))
    for suffix in ('stdout', 'stderr'):
        path = F / ('cleanup-after-' + str(i) + '.' + suffix)
        pins[str(path)] = desc(path)
    check((F / ('cleanup-after-' + str(i) + '.stdout')).read_bytes() == b'', 'cleanup stdout empty: ' + str(i))
    domain, _, label = item['target'].rpartition('/')
    expected_error = 'Bad request.\nCould not find service "' + label + '" in domain for user gui: ' + domain.split('/')[1] + '\n'
    check((F / ('cleanup-after-' + str(i) + '.stderr')).read_text() == expected_error, 'exact actual absent-job stderr: ' + str(i))
for name in ('work-bootstrap', 'work-kickstart', 'power-bootstrap', 'power-kickstart'):
    raw = read(F / (name + '.process.json'))
    check(raw['raw_wait_status'] == raw['returncode'] == 0 and raw['registration_error'] is None
          and raw['registration']['responsible_pid'] == completion['native_owner']['pid']
          and raw['registration']['identity']['coalitions'] == completion['native_owner']['coalitions'], 'actual native-attributed job registration: ' + name)
power_before = pin(release['power_assertions']).read_bytes()
power_after = (F / 'power-assertions-final.stdout').read_bytes()
power_raw = read(F / 'power-assertions-final.process.json')
check(power_raw['returncode'] == power_raw['raw_wait_status'] == 0
      and power_raw['argv'] == ['/usr/bin/pmset', '-g', 'assertions'], 'actual final power raw argv/status')
pins[str(F / 'power-assertions-final.stdout')] = desc(F / 'power-assertions-final.stdout')
pins[str(F / 'power-assertions-final.stderr')] = desc(F / 'power-assertions-final.stderr')
check((F / 'power-assertions-final.stderr').read_bytes() == b'', 'actual final power stderr empty')
check(('pid ' + str(known['power']['pid']) + '(').encode() in power_before
      and ('pid ' + str(known['power']['pid']) + '(').encode() not in power_after, 'qualified idle assertion released')
for name in ('cancel.json', 'cancel-forwarded.json', 'worker-cancel-forwarded.json', 'supervisor/cancel-request.json'):
    check(not (F / name).exists(), 'no explicit cancellation marker: ' + name)

extra_dir = B / 'full06-extra-system-sleep-assertion-01'
extra = read(extra_dir / 'assertion.process.json')
extra_start = read(extra_dir / 'start.json')
check(extra['raw_wait_status'] == extra['returncode'] == 0 and extra['pid'] == 53260
      and extra['argv'] == extra_start['argv'] == ['/usr/bin/caffeinate', '-s', '-w', '46628']
      and extra_start['watched_identity'] == known['observer'], 'actual extra actor natural raw0 after exact watched owner')
for suffix in ('stdout', 'stderr'):
    check(sha(extra_dir / ('assertion.' + suffix)) == extra[suffix + '_sha256']
          and (extra_dir / ('assertion.' + suffix)).read_bytes() == b'', 'extra actor final empty stream: ' + suffix)
obs_terminal = read(O / 'observer-terminal.json')
check(obs_terminal['status'] == 'NATURAL_OWNER_TERMINAL_FILES_REQUIRE_ROOT_AUDIT' and obs_terminal['sequence'] == 409, 'passive observer terminal record')
last = read(Path(obs_terminal['last_observation']))
check(all(v['same_birth_alive'] is False and v['current'] is None for v in last['observations'].values())
      and set(last['observations']) == {'native_owner', 'controller', 'observer', 'worker', 'power', 'make'}, 'all six admitted core births absent in saved terminal observation0409')
for key, value in last['saved_terminal'].items():
    check(sha(F / key) == value['sha256'] and read(F / key) == value['value'], 'terminal observation exact completed bytes: ' + key)
expected = last['observations']
check(expected['native_owner']['expected'] == completion['native_owner']
      and expected['controller']['expected'] == completion['controller']
      and all(expected[k]['expected'] == known[k] for k in ('observer', 'worker', 'power')),
      'terminal six-birth namespace tied to actual owner chain')
check(last['progress']['failure_error_markers'] == 0 and last['progress']['ENOSPC_text_occurrences'] == 0,
      'terminal passive F/E and ENOSPC zero')
pids = sorted({v['expected']['pid'] for v in expected.values()} | {53260, 53906})
ps_raw = read(OUT / 'exact-pids-01.process.json')
check(ps_raw['argv'] == ['/bin/ps', '-p', ','.join(map(str, pids)), '-o', 'pid=,ppid=,etime=,time=,stat=,command=']
      and ps_raw['returncode'] == 1 and ps_raw['raw_wait_status'] == 256, 'fresh exact absent PID query actual expected1')
for suffix in ('stdout', 'stderr'):
    check(sha(OUT / ('exact-pids-01.' + suffix)) == ps_raw[suffix + '_sha256']
          and (OUT / ('exact-pids-01.' + suffix)).read_bytes() == b'', 'fresh exact PID query empty stream: ' + suffix)
# Recheck only held small scope; later authorized base-retainer additions are outside this time window.
check(sha(R / '.git/index') == before['index_sha256'], 'physical index still frozen at end')
for path, value in list(pins.items()):
    check(sha(Path(path)) == value['sha256'], 'saved input stable: ' + path)
report = {
    'schema': 'ariadna-full06-terminal-independent-readonly-review-v1',
    'review_passed': True, 'verdict': 'ACTUAL_FULL06_NATURAL_SUCCESS_FROZEN_SCOPE_AND_CLEANUP_CONFIRMED',
    'source': desc(Path(__file__).absolute()), 'input_pins': pins, 'checks': len(checks),
    'frozen_read_window_ns': [frozen_window_start, frozen_window_end],
    'before_after_sha256': sha(F / 'before.json'),
    'current_frozen_scope': {'head': before['head'], 'physical_index': before['index_sha256'],
        'raw_status_equals_before': True, 'semantic_index_equals_before': True, 'source_count': 184,
        'source_sha256': result['source_sha256'], 'workflow_sha256': sha(R / '.github/workflows/ci.yml'),
        'five_permanent_claim_paths_and_bytes_unchanged': True},
    'make': {'result': desc(F / 'result.json'), 'stdout': desc(F / 'make.stdout'), 'stderr': desc(F / 'make.stderr'),
        'raw_wait_status': 0, 'exit_code': 0, 'elapsed_s': result['elapsed_s'],
        'cpu_user_s': result['cpu_user_s'], 'cpu_system_s': result['cpu_system_s'], 'maxrss_bytes': result['maxrss_bytes'],
        'portable': {'passed': 12896, 'skipped': 53, 'deselected': 532, 'elapsed_s': 11079.21},
        'live': {'passed': 532, 'deselected': 12949, 'elapsed_s': 1234.93}},
    'native_terminal': terminal, 'owner_completion': desc(F / 'owner-completion.json'),
    'all_six_original_core_births_absent_in_saved_terminal0409': True,
    'fresh_exact_pids_absent': pids, 'fresh_exact_pid_raw': ps_raw,
    'extra_actor': {'process': desc(extra_dir / 'assertion.process.json'), 'raw_wait_status': 0,
        'returncode': 0, 'elapsed_s': extra['elapsed_s'], 'pid': 53260,
        'watched_identity': known['observer'], 'qualified_owner_replaced_or_relabelled': False},
    'preserved_reviewer_attempt': {'source': desc(OUT / 'review.py'), 'raw': desc(OUT / 'actual-review-01.process.json'), 'reason': 'Maintained OS capture schema has no stream digest keys; direct expected cleanup bytes and pinned final power streams replace only that reviewer assumption.'},
    'preserved_sandbox_ps_attempt': {'source': desc(OUT / 'review-02.py'), 'raw': desc(OUT / 'actual-review-02.process.json'), 'reason': 'Sandbox denied exact ps; actual read-only eight-PID recorder was rerun outside sandbox, returned expected1 with empty streams, and is replayed here.'},
    'base_retainer_last_frozen_gate': 'PENDING_ROOT_ACTUAL_SUCCESS; canonical freeze remains held',
    'base_qualification_or_physical_authority_issued_by_review': False,
    'limits': ['Finite saved/raw/metadata and small-source review; no large native archives, whole checkout or16GB payload hash replay.',
        'Existing lifecycle/source pins and actual registration/cleanup chain authenticated without importing or rerunning the production owner audit or component proof.',
        'Fresh ps absence is a targeted PID-only observation; original kernel births are bound by maintained saved observation0409.',
        'No global process enumeration or new scientific-run search; this review grants no qualification, publication, CI, preflight or physics authority.',
        'Current Git/status/source observations are tied to the reported frozen-read time window; later root-authorized base-retainer output additions are not compared to the old complete tree.'],
    'actions': {'project_imports': 0, 'scientific_native_qualification_launches': 0, 'signals': 0,
        'settings_changes': 0, 'canonical_writes': 0, 'index_writes': 0, 'claims_writes': 0}}
with (OUT / 'report.json').open('x') as stream:
    stream.write(json.dumps(report, sort_keys=True, indent=2) + '\n')
with (OUT / 'checks.json').open('x') as stream:
    stream.write(json.dumps(checks, indent=2) + '\n')
print(json.dumps({'report': desc(OUT / 'report.json'), 'review_passed': True, 'checks': len(checks),
                  'portable_passed': 12896, 'live_passed': 532, 'canonical_writes': 0}, sort_keys=True))

"""Saved-byte adaptation of scoped01 review; invoke only after genuine terminal.

No project imports, native probes, signals, admission, claims or dispatch. The
caller supplies actual completed raw capture descriptors, never prospective
success. All output is new/external and is written only after stable rechecks.
"""
from pathlib import Path
import argparse
import ast
import datetime
import hashlib
import json
import os
import platform
import plistlib
import re
import subprocess
import sys
import time

OWNER = Path('/Users/agrudin/ariadna/e47-science-20261230/pareto-01')
PARENT = OWNER / 'run'
CHECK = OWNER / 'parent-check-01'
REPO = Path('/Users/agrudin/dev/my/ariadna')
PYTHON = Path('/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12')
HEAD = '6f523137e440defc64d8fa38eab77f4c5bedfa34'
SOURCE_SHA = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
Q_PATH = REPO / 'docs/adr/experiments/0465-qualification.json'
Q_SHA = '8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40'
PROPOSAL_SHA = '12691ff0f2b91025c97e95e15bc2e9b34e22593699a461eb3156d69126489565'
PRODUCER = REPO / 'src/space_nav/research_e47/parent_check.py'
PRODUCER_SHA = '31f9d9e824228453bc38b3534e4d62e51aa67022a4cf57178176a66c695095b4'
DRIVER_SHA = 'dd4c43c788851edda13e6665e439da4083357750f108a707214ebbf81bc69922'
INTENT_SHA = '02a501385b711a6a836f133abdfa801343fab77dd8e095d1f7503636c01db772'
PLAN_SHA = '325bab27f9d2ccdcf839f949156859ef249d13f799610d16c7b5e0f692ef1fcf'
NATIVE_SHA = 'fbb19d42f8abf6fa01351661a7fc96cfd1b3e7e1c14a43d322a68d847f648326'
FIXED = {
    'scripts/e47_science_owner.py': '8283483d4cdaf055ea51d9de265a088cbe1f44de3a658ef4018821dcadcdc334',
    'scripts/e47_qualification_owner.py': '960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc',
    'src/space_nav/research_e47/one_shot.py': '4377f14cd96f3c063137270c3b67726a0cc7330125b4f038f19c5a9927cc8f15',
    'src/space_nav/research_e47/owner.py': 'd8da57d560ea4b51dcf9e7490d5a7318b2cd87fdc151dcb89f28fca2a29a3c86',
    'src/space_nav/research_e47/native_entry.py': '188eb67fe1939b1479c34e26b622bd4f432fc60917a801e99bb2a76a5e2a7a8e',
    '.github/workflows/ci.yml': 'bbb60fe364c3eb4f53efe36038c15e56accb1837f37578df2eb54ce604c3bd60',
}
checks = []
operands = {}


def need(value, message):
    if not value:
        raise AssertionError(message)
    checks.append(message)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def safe(path):
    need(path.is_absolute() and '..' not in path.parts
         and not any(p.is_symlink() for p in (path, *path.parents)), 'safe path ' + str(path))
    return path


def sha(path):
    safe(path)
    need(path.is_file(), 'regular file ' + str(path))
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def descriptor(path):
    return {'path': str(path), 'sha256': sha(path)}


def remember(path, expected=None):
    actual = sha(path)
    need(expected is None or actual == expected, 'bound bytes ' + str(path))
    key = str(path)
    need(key not in operands or operands[key]['sha256'] == actual, 'stable repeated operand ' + key)
    operands[key] = {'sha256': actual, 'bytes': path.stat().st_size}
    return path


def pin(value):
    need(type(value) is dict and set(value) == {'path', 'sha256'}
         and type(value['path']) is str and type(value['sha256']) is str
         and re.fullmatch('[0-9a-f]{64}', value['sha256']) is not None, 'exact descriptor fields')
    return remember(Path(value['path']), value['sha256'])


def read(path, canonical=True):
    remember(path)
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == operands[str(path)]['sha256'], 'same read bytes ' + str(path))
    value = json.loads(raw)
    need(type(value) is dict and (not canonical or encode(value) == raw), 'JSON representation ' + str(path))
    return value


def tree(root, excluded=()):
    safe(root)
    need(root.is_dir(), 'directory ' + str(root))
    result = {}
    for folder, directories, files in os.walk(root, followlinks=False):
        base = Path(folder)
        directories[:] = sorted(d for d in directories if base / d not in excluded)
        for name in [*directories, *files]:
            path = base / name
            need(not path.is_symlink() and (path.is_dir() or path.is_file()), 'regular namespace ' + str(path))
        for name in sorted(files):
            path = remember(base / name)
            result[path.relative_to(root).as_posix()] = operands[str(path)]['sha256']
    return result


def raw_capture(capture, argv):
    """The two already-used recorders, explicitly bound to supplied streams."""
    need(type(capture) is dict and set(capture) == {'process', 'stdout', 'stderr'}, 'actual capture descriptor set')
    process, stdout, stderr = (pin(capture[k]) for k in ('process', 'stdout', 'stderr'))
    raw = read(process)
    need(type(raw.get('returncode')) is int and type(raw.get('raw_wait_status')) is int
         and raw['returncode'] == raw['raw_wait_status'] == 0
         and raw['argv'] == argv and stderr.read_bytes() == b'', 'completed actual capture argv/raw0/exit0/stderr0')
    if 'started' in raw:
        started = read(pin(raw['started']))
        need(pin(raw['stdout']) == stdout and pin(raw['stderr']) == stderr
             and raw['cwd'] == started['cwd'] == str(REPO) and started['argv'] == argv
             and raw['elapsed_clock'] == 'monotonic', 'started/terminal recorder bindings')
    else:
        need(raw['stdout_sha256'] == sha(stdout) and raw['stderr_sha256'] == sha(stderr)
             and type(raw['elapsed_s']) in (int, float) and raw['elapsed_s'] >= 0,
             'raw host-recorder stream/time bindings')
    return raw, stdout


def operation(name, argv, code):
    raw = read(OWNER / (name + '.process.json'))
    # Maintained operation() has sibling raw streams but no stream hash fields;
    # they are authenticated by the complete independently captured owner map.
    need(raw['argv'] == argv and type(raw['returncode']) is int
         and raw['returncode'] == code and raw['raw_wait_status'] == code * 256,
         'saved OS operation ' + name)
    remember(OWNER / (name + '.stdout'))
    remember(OWNER / (name + '.stderr'))
    return raw


def job_text(raw, target, observer, argv, path):
    found = re.search(r'(?ms)^\s*arguments = \{\s*\n(.*?)^\s*\}', raw)
    need(raw.startswith(target + ' = {')
         and re.findall(r'(?m)^\s*pid = (\d+)\s*$', raw) == [str(observer['pid'])]
         and re.findall(r'(?m)^\s*path = (.+)\s*$', raw) == [str(path)]
         and found is not None
         and [s.strip() for s in found[1].splitlines() if s.strip()] == argv,
         'observed launchd job/argv/path binding')


def external_descriptors(value):
    """Pin explicit outer inputs, without reinterpreting their success flags."""
    if type(value) is dict:
        if set(value) == {'path', 'sha256'}:
            pin(value)
        else:
            for item in value.values():
                external_descriptors(item)
    elif type(value) is list:
        for item in value:
            external_descriptors(item)


def owner_checks(config, request, native_process):
    # Full outer namespace includes all registration, raw streams and cleanup;
    # science and cold-check trees are separately bound below.
    outer_map = tree(OWNER, excluded=(PARENT, CHECK))
    pin(config['owner_completion'])
    pin(config['native_terminal'])
    need(config['owner_completion']['path'] == str(OWNER / 'owner-completion.json')
         and config['native_terminal']['path'] == str(OWNER / 'native-owner-terminal.json'),
         'actual exact terminal owner paths')
    intent = read(remember(OWNER / 'intent.json', INTENT_SHA))
    need(intent['schema'] == 'ariadna-finite-science-owner-intent-v1'
         and intent['mode'] == 'science' and intent['repo'] == str(REPO)
         and intent['output'] == str(OWNER) and intent['restart'] is False
         and intent['schedule'] is False and intent['timeout_seconds'] is None
         and intent['scientific_authority'] == 'maintained-native-admission-required',
         'truthful one-shot scientific intent')
    for value in intent['pins'].values():
        pin(value)
    need(intent['pins']['native_binary']['sha256'] == NATIVE_SHA
         and intent['pins']['controller'] == descriptor(REPO / 'scripts/e47_science_owner.py')
         and intent['pins']['lifecycle_helpers'] == descriptor(REPO / 'scripts/e47_qualification_owner.py'),
         'final native/controller/helper identities')
    inputs = read(pin(intent['inputs']))
    external_descriptors(inputs)
    pin(intent['evidence'])
    external_descriptors(read(pin(intent['evidence'])))
    need(inputs['schema'] == 'ariadna-e47-science-owner-inputs-v1'
         and inputs['qualification'] == {'path': str(Q_PATH), 'sha256': Q_SHA}
         and inputs['proposal']['sha256'] == PROPOSAL_SHA and inputs['head'] == HEAD
         and inputs['source_count'] == 184 and inputs['source_sha256'] == SOURCE_SHA
         and inputs['runtime'] == intent['runtime'], 'actual launch inputs/Q/source/runtime/head')
    live = read(OWNER / 'live-admission.json')
    release = read(OWNER / 'work-release.json')
    completion = read(pin(config['owner_completion']))
    terminal = read(pin(config['native_terminal']), canonical=False)
    ready = read(OWNER / 'native-owner-ready.json', canonical=False)
    app, controller = live['native_owner'], live['controller']
    known = release['known']
    need(live['intent'] == descriptor(OWNER / 'intent.json')
         and live['requester'] == intent['requester']
         and release['intent_sha256'] == INTENT_SHA
         and set(known) == {'observer', 'worker', 'power'}, 'actual live/release/known binding')
    need(app['pid'] == 75981 and app['birth'] == [1798718320, 79060]
         and controller['pid'] == 75982 and controller['birth'] == [1798718320, 163501]
         and app['ppid'] == 1 and controller['ppid'] == app['pid']
         and controller['coalitions'] == app['coalitions'] == [90965, 90966]
         and all(a != b for a, b in zip(app['coalitions'], intent['requester']['coalitions'], strict=True))
         and app['executable'] == intent['pins']['native_binary']['path'], 'actual initial native births/ownership/coalitions')
    need(ready['intent_sha256'] == INTENT_SHA and ready['pid'] == ready['responsible_pid'] == app['pid']
         and ready['controller_pid'] == controller['pid'] and ready['ppid'] == 1,
         'native-ready original responsible owner')
    plan_path = OWNER / 'supervisor/plan.json'
    need(pin(release['plan']) == remember(plan_path, PLAN_SHA), 'released exact actual plan')
    plan = read(plan_path)
    approved_path = OWNER / 'supervisor/confirmation.json'
    approved = read(approved_path)
    need(plan['interactive_app_identity'] == app and plan['cwd'] == str(REPO)
         and plan['output'] == str(OWNER / 'supervisor')
         and plan['qualification_sha256'] == Q_SHA and plan['proposal_sha256'] == PROPOSAL_SHA,
         'exact plan native app/output/authority')
    expected_plan = [str(PYTHON), '-IB', '-m', 'space_nav.research_e47.native_entry', 'run',
                     str(PARENT), str(REPO), str(Q_PATH), Q_SHA, '--confirmation', str(approved_path)]
    worker_argv = expected_plan + ['--confirmation-sha256', sha(approved_path),
                                  '--launch-plan', str(plan_path), '--launch-plan-sha256', PLAN_SHA]
    need(plan['argv'] == expected_plan and approved == request['confirmation']
         and approved['launch_plan'] == descriptor(plan_path)
         and approved['qualification_sha256'] == Q_SHA and approved['proposal_sha256'] == PROPOSAL_SHA
         and approved['full_campaign_authorized'] is True, 'actual plan/confirmation/request binding')
    observer, worker, power = (known[k] for k in ('observer', 'worker', 'power'))
    observer_argv = [str(PYTHON), '-I', str(REPO / 'src/space_nav/research_e47/one_shot.py'), str(plan_path)]
    need(observer['pid'] == 76232 and worker['pid'] == 76235 and power['pid'] == 76224
         and observer['ppid'] == power['ppid'] == 1 and worker['ppid'] == observer['pid']
         and worker['birth'] >= observer['birth']
         and worker['coalitions'] == observer['coalitions'] == [90977, 90978]
         and observer['argv'] == observer_argv and worker['argv'] == worker_argv
         and all(a != b for a, b in zip(observer['coalitions'], app['coalitions'], strict=True)),
         'released observer/worker/power and actual full native argv')
    start = read(OWNER / 'supervisor/observer-start.json')
    spawn = read(OWNER / 'supervisor/worker-spawn.json')
    observed_exit = read(OWNER / 'supervisor/observer-exit.json')
    need(start['identity'] == spawn['observer_identity'] == observed_exit['observer_identity'] == observer
         and start['helper_sha256'] == FIXED['src/space_nav/research_e47/one_shot.py']
         and start['plan_sha256'] == spawn['plan_sha256'] == PLAN_SHA
         and spawn['argv'] == worker_argv and spawn['worker_pid'] == observed_exit['worker_pid'] == worker['pid'],
         'actual observer start/spawn/raw-exit identities')
    need(type(observed_exit['raw_wait_status']) is int and type(observed_exit['returncode']) is int
         and observed_exit['raw_wait_status'] == observed_exit['returncode'] == 0
         and all(observed_exit['worker_' + side + '_sha256'] == sha(OWNER / 'supervisor' / ('worker.' + side))
                 for side in ('stdout', 'stderr')), 'science actual worker raw0/exit0/both streams')
    context = request['ownership']
    facts = context['facts']
    need(context['schema'] == 'ariadna-e47-observed-lifecycle-context-v1'
         and context['plan'] == plan and context['plan_path'] == str(plan_path)
         and context['plan_sha256'] == PLAN_SHA and context['argv'] == worker_argv
         and context['helper'] == intent['pins']['helper']
         and facts['self'] == worker and facts['parent'] == observer and facts['app'] == app
         and facts['app_executable_sha256'] == NATIVE_SHA and facts['runtime'] == intent['runtime']
         and facts['observer_started'] == start
         and native_process['ownership_sha256'] == digest(context), 'actual archived scientific worker admission context')
    job = OWNER / 'supervisor/job.plist'
    plist = plistlib.loads(job.read_bytes())
    need(plist == facts['job_plist'] and plist['ProgramArguments'] == observer_argv
         and plist['RunAtLoad'] is plist['KeepAlive'] is False and plist['LaunchOnlyOnce'] is True,
         'saved one-shot job plist and archived facts')
    target = f"gui/{plan['uid']}/{plan['label']}"
    job_text(facts['job_print'], target, observer, observer_argv, job)
    job_text(start['launchctl_print'], target, observer, observer_argv, job)
    for service in ('work', 'power'):
        target = f"gui/{plan['uid']}/{intent['label']}.{service}"
        job = OWNER / ('supervisor' if service == 'work' else 'power') / 'job.plist'
        for action in ('bootstrap', 'kickstart'):
            argv = (['/bin/launchctl', 'bootstrap', f"gui/{plan['uid']}", str(job)]
                    if action == 'bootstrap' else ['/bin/launchctl', 'kickstart', target])
            raw = operation(service + '-' + action, argv, 0)
            need(raw['registration_error'] is None
                 and raw['registration']['responsible_pid'] == app['pid']
                 and raw['registration']['identity']['coalitions'] == app['coalitions'],
                 'native registration attribution ' + service + '-' + action)
        operation(service + '-cleanup-after', ['/bin/launchctl', 'print', target], 113)
        cleanup = completion['cleanup' if service == 'work' else 'power_cleanup']
        need(cleanup['target'] == target and cleanup['print_after'] == 113, 'recorded exact owned service absence')
    power_admission = read(OWNER / 'power-admission.json')
    final_assertions = operation('power-assertions-final', ['/usr/bin/pmset', '-g', 'assertions'], 0)
    del final_assertions
    marker = ('pid ' + str(power['pid']) + '(').encode()
    need(power_admission['identity'] == power and power_admission['native_owner'] == app
         and power_admission['argv'] == power['argv'] == ['/usr/bin/caffeinate', '-i', '-w', str(app['pid'])]
         and marker in pin(power_admission['assertions']).read_bytes()
         and marker not in (OWNER / 'power-assertions-final.stdout').read_bytes(), 'temporary power assertion admitted then absent')
    need(completion['intent_sha256'] == INTENT_SHA and completion['native_owner'] == app
         and completion['controller'] == controller and completion['known'] == known
         and completion['receipt'] == observed_exit and completion['worker_started'] is True
         and completion['cancelled'] is False and completion['success'] is True
         and completion['power_assertion_released'] is True
         and set(completion['final_same_identities']) == set(known)
         and all(value is False for value in completion['final_same_identities'].values())
         and not any((OWNER / name).exists() for name in ('cancel.json', 'cancel-forwarded.json', 'cancel-before-start.json')),
         'natural successful owner completion and exact saved cleanup operands')
    need(terminal['owner_pid'] == app['pid'] and terminal['controller_pid'] == controller['pid']
         and terminal['termination_reason'] == 1 and terminal['termination_status'] == 0,
         'actual compact native terminal controller exit0')
    # No live-process absence claim is derived from these saved booleans alone.
    return outer_map


def event_state(prefix, mapping):
    state = json.loads(encode(read(PARENT / 'initial.json')))
    accepted = 0
    terminal_outcome = 'not-started'
    ordered = sorted(name for name in mapping if name.startswith('events/'))
    committed = [name for name in ordered if not (Path(name).name.startswith('.tnw-refusal-') and name.endswith('.tmp'))]
    events = []
    for index, name in enumerate(committed):
        need(name == f'events/event-{index:08d}.json' and terminal_outcome == 'not-started', 'ordered contiguous event before terminal ' + name)
        event = read(PARENT / name)
        need(event['state_sha256'] == digest(state), 'event bound accepted pre-state ' + name)
        kind = event['kind']
        if kind == 'refresh':
            if event['model'] is not None:
                state['model'] = event['model']
            terminal_outcome = event['outcome']
        elif kind == 'attempt':
            terminal_outcome = event['outcome']
            ledger = event['proposal'].get('solver_returns', [])
            relative = f'solver/attempt-{index:08d}'
            need(event['solver_directory'] == relative, 'solver directory belongs to event index')
            expected = {relative + f'/return-{i:08d}.json' for i in range(len(ledger))}
            need({name for name in mapping if name.startswith(relative + '/')} == expected, 'entire actual solver-return ledger namespace')
            for i, value in enumerate(ledger):
                path = PARENT / relative / f'return-{i:08d}.json'
                need(path.read_bytes() == encode(value), 'raw ordered solver-return bytes ' + str(i))
            if terminal_outcome == 'not-started':
                state['radius_hex'] = event['transition']['radius_hex']
                if event['result']['confirmed'] and event['candidate'] is not None and event['t3'] is not None:
                    need(event['profile']['admitted'] is event['profile']['pass'] is True, 'accepted T2/T3 profile admitted')
                    cases = []
                    for ref in (event['candidate'], event['t3']):
                        need(type(ref) is str and re.fullmatch(r'case-[0-9]{8,}', ref) is not None, 'local new accepted physical reference')
                        cases.append(read(PARENT / 'observations' / ref / 'case.json'))
                    need(cases[0]['raw_hex'] == cases[1]['raw_hex'], 'accepted actual T2/T3 raw control equality')
                    state.update(center_hex=cases[0]['raw_hex'], t2=event['candidate'], t3=event['t3'])
                    accepted += 1
                    if event['next_model'] is not None:
                        state['model'] = event['next_model']
        elif kind == 'cancel':
            terminal_outcome = 'cancelled'
        elif kind in ('center-stop', 'refresh-stop', 'experiment-stop'):
            terminal_outcome = event['reason']
        elif kind == 'confirmation':
            terminal_outcome = event['outcome']
        else:
            raise AssertionError('unreviewed event kind ' + repr(kind))
        events.append({'path': name, 'kind': kind, 'outcome': terminal_outcome,
                       'resulting_state_sha256': digest(state)})
    need(prefix['committed_events'] == len(committed) and prefix['last_state'] == state
         and prefix['last_state_sha256'] == digest(state), 'independent recorded event/state chain equals actual checked prefix')
    summary = prefix['summary']
    need(summary['accepted_steps'] == accepted and summary['outcome'] == terminal_outcome
         and summary['last_center_hex'] == state['center_hex']
         and summary['last_t2'] == state['t2'] and summary['last_t3'] == state['t3'],
         'actual accepted state/count/outcome summary')
    return ordered, events


def review(config_path):
    started = time.monotonic()
    config = read(config_path)
    need(set(config) == {'schema', 'completed_parent_check', 'parent_check', 'parent_check_capture',
                        'owner_completion', 'native_terminal', 'output'}
         and config['schema'] == 'ariadna-e47-pareto01-cold-countersign-inputs-v1'
         and config['completed_parent_check'] is True, 'actual completed-input contract; no prospective receipt')
    out = safe(Path(config['output']))
    need(not out.exists() and out.parent.is_dir() and not out.is_relative_to(REPO)
         and not out.is_relative_to(OWNER), 'fresh external review output only')
    # Refuse before reading the scientific run if native/controller termination
    # or the actual owner success/cleanup publication has not yet occurred.
    need(config['owner_completion']['path'] == str(OWNER / 'owner-completion.json')
         and config['native_terminal']['path'] == str(OWNER / 'native-owner-terminal.json'),
         'terminal gate original exact paths')
    gated_completion = read(pin(config['owner_completion']))
    gated_native = read(pin(config['native_terminal']), canonical=False)
    need(gated_completion['intent_sha256'] == INTENT_SHA
         and gated_completion['worker_started'] is True and gated_completion['success'] is True
         and gated_completion['cancelled'] is False
         and gated_native['owner_pid'] == 75981 and gated_native['controller_pid'] == 75982
         and gated_native['termination_reason'] == 1 and gated_native['termination_status'] == 0,
         'actual natural successful terminal gate before any scientific run read')
    need(pin(config['parent_check']) == CHECK / 'receipt.json', 'exact fresh actual maintained check receipt')
    for relative, expected in FIXED.items():
        remember(REPO / relative, expected)
    receipt = read(CHECK / 'receipt.json')
    need(receipt['schema'] == 'ariadna-e47-old-generation-cold-check-v2', 'genuine producer v2 schema')
    for key in ('before', 'after', 'process', 'producer_source', 'qualification'):
        pin(receipt[key])
    need(receipt['producer_source'] == {'path': str(PRODUCER), 'sha256': PRODUCER_SHA}, 'exact reviewed producer31f')
    source = PRODUCER.read_text()
    assignment = next(node for node in ast.parse(source).body if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == 'DRIVER' for target in node.targets))
    driver = ast.literal_eval(assignment.value)
    need(hashlib.sha256(driver.encode('ascii')).hexdigest() == receipt['driver_sha256'] == DRIVER_SHA
         and "{'tudatpy','spiceypy'}" in driver
         and "entry.main(['check',str(parent),str(repo)])" in driver, 'exact maintained driver and explicit two-package guard')
    before, after = read(pin(receipt['before'])), read(pin(receipt['after']))
    need(pin(receipt['before']).read_bytes() == pin(receipt['after']).read_bytes()
         and before == after and before['logical_repo'] == str(REPO)
         and before['parent_root'] == str(PARENT) and before['qualified_head'] == HEAD,
         'unchanged exact before/after original logical paths/head')
    q = read(pin(receipt['qualification']))
    need(receipt['qualification']['sha256'] == Q_SHA and sha(Q_PATH) == Q_SHA
         and q['schema'] == 'ariadna-e47-continuous-qualification-v1'
         and q['initial_action'] == 'frozen-proposal' and q['qualification_only'] is True
         and q['retained_executed'] is False and q['proposal']['sha256'] == PROPOSAL_SHA
         and before['inputs'] == q['inputs'], 'actual original Q0465/action/proposal/source/runtime')
    remember(Q_PATH, Q_SHA)
    sources = {path.relative_to(REPO).as_posix(): sha(path) for path in sorted((REPO / 'src/space_nav').rglob('*.py'))}
    old_root = safe(Path(receipt['source_root']))
    old_sources = {path.relative_to(old_root).as_posix(): sha(path) for path in sorted((old_root / 'src/space_nav').rglob('*.py'))}
    need(len(sources) == 184 and sources == old_sources == before['inputs']['sources']
         and digest(sources) == SOURCE_SHA, 'all184 current/preserved exact source inventory a2db')
    for name in sources:
        remember(REPO / name, sources[name])
        remember(old_root / name, sources[name])
    git_env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    def git(*args):
        return subprocess.check_output(['/usr/bin/git', '-C', str(REPO), *args], env=git_env)
    need(git('rev-parse', 'HEAD').decode().strip() == HEAD, 'original actual published HEAD6f')
    need(git('show', HEAD + ':docs/adr/experiments/0465-qualification.json') == Q_PATH.read_bytes(), 'original Q actual Git-head blob exact')
    runtime = before['inputs']['runtime']
    need(tuple(sys.version_info[:3]) == (3, 12, 14) and sys.implementation.name == 'cpython'
         and sys.platform == 'darwin' and platform.machine() == 'arm64', 'review interpreter CPython3.12.14 darwin arm64')
    need(runtime['id'] == 'CPython 3.12.14 (darwin; arm64)'
         and sha(PYTHON) == runtime['python_sha256'] == '795d8316b7dabff1c64e56d5f5787caf0fe1b1e18580d34fc3a4956d501475c2',
         'actual scientific runtime interpreter bytes')
    remember(PYTHON, runtime['python_sha256'])
    for name, item in runtime['packages'].items():
        need(type(item['build']) is str and Path(item['build']).name == item['build'], 'safe exact Conda build ' + name)
        remember(PYTHON.parent.parent / 'conda-meta' / (item['build'] + '.json'), item['sha256'])
    process = read(pin(receipt['process']))
    need(type(process['returncode']) is int and process['returncode'] == 0
         and process['cwd'] == str(REPO)
         and process['argv'] == [str(PYTHON), '-IB', '-c', driver, str(REPO), str(PARENT)]
         and pin(process['executable']) == PYTHON, 'actual cold child fixed operands/exit0')
    stdout, stderr = pin(process['stdout']), pin(process['stderr'])
    need(stderr.read_bytes() == b'', 'actual cold child empty stderr')
    output = read(stdout)
    need(output['schema'] == 'ariadna-e47-old-generation-cold-output-v1'
         and output['entry_path'] == str(REPO / 'src/space_nav/research_e47/native_entry.py')
         and output['inputs'] == before['inputs'] and output['main_argv'] == ['check', str(PARENT), str(REPO)],
         'actual maintained cold output identity/operands')
    main_raw = bytes.fromhex(output['main_stdout_hex'])
    main = json.loads(main_raw)
    need(encode(main) == main_raw and main.get('artifact_valid') is True, 'actual maintained main canonical artifact-valid output')
    expected_outer = [str(PYTHON), '-IB', '-m', 'space_nav.research_e47.parent_check', str(REPO), str(PARENT), str(CHECK)]
    outer, _ = raw_capture(config['parent_check_capture'], expected_outer)
    custody = before['parent_custody']
    mapping = tree(PARENT)
    need(mapping == custody['files'], 'entire actual raw parent namespace and all bytes match before custody')
    for field, name in (('process_sha256', 'process.json'), ('base_sha256', 'base.json'),
                        ('request_sha256', 'request.json'), ('qualification_sha256', 'qualification.json')):
        need(custody[field] == mapping[name], 'custody role binding ' + field)
    native_process = read(PARENT / 'process.json')
    need(native_process['status'] == 'returned'
         and native_process['digests'] == {name: value for name, value in mapping.items() if name != 'process.json'},
         'actual native returned process seal covers entire other namespace')
    need(native_process['retained_bytes'] == sum((PARENT / name).stat().st_size for name in mapping if name != 'process.json')
         and all(type(native_process[key]) in (int, float) and native_process[key] >= 0
                 for key in ('elapsed_s', 'cpu_s')), 'actual native retained-byte accounting and resource scope')
    request, base = read(PARENT / 'request.json'), read(PARENT / 'base.json')
    need(request['qualification_sha256'] == base['manifest']['qualification_sha256'] == custody['qualification_sha256'] == Q_SHA
         and request['qualification_path'] == 'docs/adr/experiments/0465-qualification.json'
         and request['qualified_head'] == base['manifest']['head'] == HEAD
         and {key: base['manifest'][key] for key in ('sources', 'runtime')} == q['inputs']
         and before['qualification'] == {'path': str(Q_PATH), 'sha256': Q_SHA}, 'original request/base/Q/head/input closure')
    prefix = output['prefix']
    need(prefix['schema'] == 'ariadna-e47-progress-v1' and prefix['prefix_valid'] is True
         and prefix['complete'] is False and prefix['resume_authorized'] is False
         and prefix['physical_validation'] is False
         and prefix['uncommitted_event_files'] == prefix['unconsumed_observations'] == prefix['unconsumed_solver_directories'] == []
         and prefix['unconsumed_confirmation'] is False, 'complete sealed run has valid nonresuming clean prefix')
    ordered, events = event_state(prefix, mapping)
    need(custody['ordered_events'] == ordered, 'custody exact ordered event namespace')
    result = read(PARENT / 'result.json')
    need(result == prefix['summary'] and all(main.get(key) == value for key, value in result.items())
         and all(main[key] == native_process[key] for key in ('elapsed_s', 'cpu_s', 'retained_bytes'))
         and result['physical_validation'] is False, 'actual main/result/checked summary exact; no physical-validation claim')
    owner_map = owner_checks(config, request, native_process)
    # Rehash complete sets and every external dependency at both custody ends.
    need(tree(PARENT) == mapping and tree(OWNER, excluded=(PARENT, CHECK)) == owner_map,
         'entire parent and outer scientific owner sets stable through review')
    need({p.relative_to(REPO).as_posix() for p in (REPO / 'src/space_nav').rglob('*.py')} == set(sources), 'unchanged final source path set')
    initial_operands = dict(operands)
    for name, item in initial_operands.items():
        need(sha(Path(name)) == item['sha256'] and Path(name).stat().st_size == item['bytes'], 'final exact operand ' + name)
    need(git('rev-parse', 'HEAD').decode().strip() == HEAD, 'final actual HEAD unchanged')
    report = {
        'schema': 'ariadna-e47-pareto01-independent-cold-custody-review-v1',
        'passed': True, 'review_mode': 'stdlib-only saved-byte/raw-process custody and recorded state-chain replay',
        'prior_authorship': 'Reviewer authored scientific-owner controller and portions of parent_check/entry/model/policy/controller. This is independent arithmetic/custody cross-verification, not unaffiliated authorship.',
        'parent_check': config['parent_check'], 'parent_check_capture': config['parent_check_capture'],
        'qualification': {'path': str(Q_PATH), 'sha256': Q_SHA}, 'head': HEAD,
        'source_count': 184, 'source_sha256': SOURCE_SHA, 'driver_sha256': DRIVER_SHA,
        'outer_owner_completion': config['owner_completion'], 'outer_native_terminal': config['native_terminal'],
        'raw_parent': {'files': len(mapping), 'bytes': sum((PARENT / name).stat().st_size for name in mapping), 'custody_sha256': digest(custody)},
        'outer_owner': {'files': len(owner_map), 'namespace_sha256': digest(owner_map), 'recorded_services_absent': True,
                        'saved_birth_cleanup_and_power_released': True, 'fresh_live_absence_probes': 0},
        'checked_prefix_sha256': digest(prefix), 'accepted_state_sha256': digest(prefix['last_state']),
        'actual_result': result, 'recorded_event_state_chain': events,
        'resources': {'outer_parent_check': outer, 'inner_elapsed_s': process['elapsed_s'], 'inner_child_cpu_s': process['child_cpu_s'],
                      'outer_cwd_evidence': 'recorded by started/terminal recorder' if 'cwd' in outer else 'not recorded by host recorder; inner pinned producer child has exact recorded logical cwd',
                      'scope': 'Distinct parent-check process scopes; not additional physical integration or awake UTC duration.'},
        'limits': ['Numerical/native/policy acceptance semantics are evidenced by the genuine pinned maintained cold check; they were not independently rerun.',
                   'Q suite/snapshot/native qualification are inherited only under exact Q8f545; this review does not relabel old qualification or replace its prior explicit custody review.',
                   'The saved driver guards TudatPy and SPICE only; no claim that NumPy/SciPy were absent from the saved child.',
                   'Cleanup is replayed from exact raw job/power terminal receipts and recorded birth checks; no new OS process probes were performed.',
                   'No new qualification, scope-selection rationale, resumption, admission, launch, physical validation or closure authority is issued.'],
        'actions': {'project_imports': 0, 'project_auditor_reruns': 0, 'tests_native_solver_science': 0,
                    'existing_artifact_or_claim_writes': 0, 'signals': 0},
        'checks_count': len(checks), 'elapsed_monotonic_s': time.monotonic() - started,
        'completed_observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    def captured(path):
        return {'path': str(path), 'sha256': initial_operands[str(path)]['sha256']}
    countersign = {'schema': 'ariadna-e47-derived-selection-parent-countersign-v1',
                  'reviewed': True, 'passed': True, 'independent_review': True,
                  'parent_run': str(PARENT), 'parent_check': config['parent_check'],
                  'qualification': {'path': str(Q_PATH), 'sha256': Q_SHA},
                  'source_sha256': SOURCE_SHA, 'checked_prefix_sha256': digest(prefix),
                  'accepted_state_sha256': digest(prefix['last_state']), 'parent_custody_sha256': digest(custody),
                  'native_dispatch_authorized': False, 'resumption_authorized': False,
                  'independent_review_report': {'path': str(out / 'report.json'), 'sha256': digest(report)},
                  'review_operands': {'path': str(out / 'operands.json'), 'sha256': digest(initial_operands)},
                  'parent_check_capture': config['parent_check_capture'],
                  'outer_scientific_owner': {
                      'intent': captured(OWNER / 'intent.json'),
                      'live_admission': captured(OWNER / 'live-admission.json'),
                      'work_release': captured(OWNER / 'work-release.json'),
                      'scientific_worker_admission_request': captured(PARENT / 'request.json'),
                      'raw_worker_exit': captured(OWNER / 'supervisor/observer-exit.json'),
                      'owner_completion': config['owner_completion'],
                      'native_terminal': config['native_terminal'],
                      'owner_files': {'path': str(out / 'outer-owner-files.json'), 'sha256': digest(owner_map)},
                  }}
    out.mkdir()
    for name, value in {'report.json': report, 'countersign.json': countersign,
                        'checked-prefix.json': prefix, 'checks.json': checks,
                        'operands.json': initial_operands, 'inputs.json': config,
                        'outer-owner-files.json': owner_map}.items():
        with (out / name).open('xb') as stream:
            stream.write(encode(value))
    print(json.dumps({'report': {'path': str(out / 'report.json'), 'sha256': digest(report)},
                      'countersign': {'path': str(out / 'countersign.json'), 'sha256': digest(countersign)},
                      'checks_count': len(checks), 'files': len(mapping)}, sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('actual_completed_inputs', type=Path)
    args = parser.parse_args()
    if not sys.flags.isolated:
        raise ValueError('isolated Python required')
    review(args.actual_completed_inputs)

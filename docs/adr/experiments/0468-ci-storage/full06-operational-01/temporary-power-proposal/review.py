"""Read-only evidence review; writes a proposal but never starts caffeinate."""
import hashlib
import json
from pathlib import Path
import re

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
OUT = Path(__file__).parent


def sha(path):
    assert path.is_file() and not any(p.is_symlink() for p in (path, *path.parents))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size}


def put(name, value):
    with (OUT / name).open('x') as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n')


captures = {}
for prefix in ('pmset-batt-01', 'man-path-01', 'man-caffeinate-01'):
    process, stdout, stderr = (OUT / (prefix + ext) for ext in ('.process.json', '.stdout', '.stderr'))
    raw = json.loads(process.read_bytes())
    assert raw['returncode'] == raw['raw_wait_status'] == 0
    assert raw['stdout_sha256'] == sha(stdout) and raw['stderr_sha256'] == sha(stderr) and stderr.read_bytes() == b''
    captures[prefix] = {key: desc(path) for key, path in (('process', process), ('stdout', stdout), ('stderr', stderr))}
power = (OUT / 'pmset-batt-01.stdout').read_text()
assert "Now drawing from 'AC Power'" in power and '80%; AC attached; not charging' in power
manual = Path((OUT / 'man-path-01.stdout').read_text().strip())
assert manual == Path('/usr/share/man/man8/caffeinate.8')
manual_before = desc(manual)
with (OUT / 'caffeinate.installed.8').open('xb') as stream:
    stream.write(manual.read_bytes())
assert desc(manual) == manual_before and sha(OUT / 'caffeinate.installed.8') == manual_before['sha256']
rendered = (OUT / 'man-caffeinate-01.stdout').read_text()
while '\b' in rendered:
    rendered = re.sub(r'.\x08', '', rendered)
assert '-i      Create an assertion to prevent the system from idle sleeping.' in rendered
assert 'assertion is valid only when system is running on AC power.' in rendered
assert 'Once the\n             the process exits, the assertion is also released.' in rendered
assert 'is ignored when used with utility option.' in rendered
with (OUT / 'caffeinate-man-plain.txt').open('x') as stream:
    stream.write(rendered)
observation = B / 'full06-observations-01/observation-0095.json'
obs = json.loads(observation.read_bytes())
owner = obs['observations']['observer']
assert owner['same_birth_alive'] is True and owner['current']['pid'] == 46628
assert owner['current']['birth'] == owner['expected']['birth'] == [1798771547, 610622]
report = {
    'schema': 'ariadna-full06-temporary-power-assertion-readonly-proposal-v1',
    'evidence_review_completed': True, 'captures': captures,
    'installed_manual': manual_before, 'saved_manual': desc(OUT / 'caffeinate.installed.8'),
    'plain_manual': desc(OUT / 'caffeinate-man-plain.txt'),
    'actual_power_observation': {'source': 'AC Power', 'battery_percent': 80, 'AC_attached': True, 'charging': False,
        'limitation': 'Single current read-only sample; continuous future AC supply is not proved.'},
    'manual_semantics': {'-i': 'Prevents idle system sleep.', '-s': 'Prevents system sleep; valid only while running on AC power.',
        '-w PID': 'Waits for the specified process to exit and releases the assertion on that exit; ignored if a utility command is supplied.'},
    'minimal_proposed_argv_not_executed': ['/usr/bin/caffeinate', '-s', '-w', '46628'],
    'proposed_target': {'pid': 46628, 'expected_kernel_birth': [1798771547, 610622],
        'saved_identity_operand': desc(observation), 'identity_role': 'Maintained Full06 one_shot observer; no PID-only assumption of current liveness.',
        'required_before_any_root_execution': 'Reconfirm this exact live kernel birth from the current maintained observer immediately before starting; refuse stale/reused PID.'},
    'scope': 'One temporary auxiliary PreventSystemSleep assertion for the already-running observer lifetime, on current AC power. Existing native owner, controller, worker and existing-idle assertion are unchanged.',
    'self_ending_contract': 'No utility command, schedule or arbitrary timeout. The -w target natural exit releases this proposed assertion; record its actual PID/assertion and natural raw exit if root later executes it.',
    'assertion_started': False, 'settings_changed': False, 'user_activity_or_display_forced': False,
    'native_action_or_signal': False, 'canonical_writes': 0,
    'limits': ['Manual semantics make -s applicable to the observed AC source, but this proposal does not demonstrate that it will block every OS-directed or externally forced sleep transition.',
        'The recorded Maintenance Sleep and later wake are established facts. Why that sleep was allowed with the existing -i assertion remains unknown; the semantic distinction does not by itself prove the historical cause.',
        'No new assertion was started. No settings, display/user-activity flags, native owner actions, qualification steps or claims were changed.'],
}
put('report.json', report)
print(json.dumps({'report': desc(OUT / 'report.json'), 'proposed_argv': report['minimal_proposed_argv_not_executed'], 'assertion_started': False}, sort_keys=True))

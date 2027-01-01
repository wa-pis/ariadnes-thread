"""One compact read-only check of the latest three complete saved observations."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import time

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
F = B / 'numerical-ci-qualification-20261231-06'
O = B / 'full06-observations-01'
OUT = Path(__file__).parent


def sha(path):
    assert path.is_file() and not any(p.is_symlink() for p in (path, *path.parents))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size}


def read(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def cpu(value):
    fields = value.split(':')
    return sum(Decimal(value) * (60 ** (len(fields) - i - 1)) for i, value in enumerate(fields))


def process_rows(resources):
    raw = next(x for x in resources['raw_samples'] if x['argv'][0] == '/bin/ps')
    assert raw['returncode'] == 0 and raw['stderr_hex'] == ''
    rows = [line.split(None, 7) for line in bytes.fromhex(raw['stdout_hex']).decode().splitlines()]
    return {int(row[0]): row for row in rows}


# Only this known nonrecursive observation directory is enumerated.
observations = {p.stem.split('-')[-1]: p for p in O.iterdir() if p.is_file() and p.name.startswith('observation-') and p.suffix == '.json'}
resources = {p.stem.split('-')[-1]: p for p in O.iterdir() if p.is_file() and p.name.startswith('resources-') and p.suffix == '.json'}
indices = sorted(observations.keys() & resources.keys())[-3:]
assert len(indices) == 3
pins = {str(path): desc(path) for index in indices for path in (observations[index], resources[index])}
saved = [(read(observations[index]), read(resources[index])) for index in indices]
summaries = []
core = {'controller', 'make', 'native_owner', 'observer', 'power', 'worker'}
expected = saved[0][0]['observations']
for index, (obs, data) in zip(indices, saved, strict=True):
    assert set(obs['observations']) == core
    for name in core:
        value = obs['observations'][name]
        assert value['same_birth_alive'] is True
        assert value['current']['birth'] == value['expected']['birth'] == expected[name]['expected']['birth']
        assert value['current']['pid'] == value['expected']['pid'] == expected[name]['expected']['pid']
    assert obs['intent']['sha256'] == '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'
    rows = process_rows(data)
    pytest_children = [row for row in rows.values() if row[1] == '46744']
    assert len(pytest_children) == 1
    child = pytest_children[0]
    progress = obs['progress']
    summaries.append({'index': index, 'time_ns': obs['time_ns'], 'utc': obs['actual_utc'],
        'percent': progress['last_reported_percent'], 'stdout_bytes': obs['make_stdout_bytes'],
        'markers': progress['pytest_marker_counts'], 'F_and_E': progress['failure_error_markers'],
        'ENOSPC_text_occurrences': progress['ENOSPC_text_occurrences'],
        'available_bytes': obs['disk']['statvfs']['available_bytes'],
        'terminal_files': {name: obs['files_present'][name] for name in ('result.json', 'owner-completion.json', 'native-owner-terminal.json')},
        'advisory_child': {'pid': int(child[0]), 'ppid': int(child[1]), 'etime': child[2], 'cpu': child[3],
            'percent_CPU': child[4], 'rss_KiB': int(child[5]), 'state': child[6], 'comm': child[7]},
        'core_same_birth_alive': {name: obs['observations'][name]['same_birth_alive'] for name in sorted(core)}})
intervals = []
for first, last in zip(summaries, summaries[1:]):
    a, b = first['advisory_child'], last['advisory_child']
    same = all(a[key] == b[key] for key in ('pid', 'ppid', 'comm'))
    intervals.append({'from': first['index'], 'to': last['index'],
        'wall_ns_delta_s': str(Decimal(last['time_ns'] - first['time_ns']) / Decimal(10**9)),
        'stdout_bytes_delta': last['stdout_bytes'] - first['stdout_bytes'], 'child_PID_changed': a['pid'] != b['pid'],
        'same_advisory_child_CPU_delta_s': str(cpu(b['cpu']) - cpu(a['cpu'])) if same else None,
        'exact_child_kernel_birth_saved': False})
progress_seen = any(x['stdout_bytes_delta'] > 0 or x['child_PID_changed']
                    or (x['same_advisory_child_CPU_delta_s'] is not None and Decimal(x['same_advisory_child_CPU_delta_s']) > 0) for x in intervals)
assert progress_seen
assert sha(F / 'before.json') == '36761fcfb62ed1c14701faa709d1ebabb27a96ce93bbafebf649e97abaf9de6f'
before = read(F / 'before.json')
assert sha(F / 'intent.json') == '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'
assert sha(REPO / '.git/index') == before['index_sha256']
sources = before['sources']
assert len(sources) == 184 and hashlib.sha256(encode(sources)).hexdigest() == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
assert {p.relative_to(REPO).as_posix() for p in (REPO / 'src/space_nav').rglob('*.py')} == set(sources)
assert all(sha(REPO / name) == digest for name, digest in sources.items())
assert sha(REPO / '.github/workflows/ci.yml') == before['files']['.github/workflows/ci.yml']['sha256'] == '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae'
assert all(desc(Path(path)) == pin for path, pin in pins.items())
report = {
    'schema': 'ariadna-full06-current-independent-readonly-check-v1', 'evidence_check_completed': True,
    'review_time_ns': time.time_ns(), 'selected_last_three_complete_at_start': indices, 'input_pins': pins,
    'observations': summaries, 'intervals': intervals,
    'frozen_small_scope': {'before': desc(F / 'before.json'), 'intent': desc(F / 'intent.json'),
        'index_sha256': before['index_sha256'], 'current_index_matches_frozen': True,
        'source_count': 184, 'source_sha256': 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de',
        'current_source_path_set_and_bytes_equal': True, 'workflow_matches_frozen': True,
        'full_checkout_or_native_archive_rehash_repeated': False},
    'facts': {'all_six_original_core_births_alive_in_all_three_samples': True,
        'recorded_CPU_or_child_or_stdout_progress': progress_seen,
        'all_sampled_F_and_E_zero': all(x['F_and_E'] == 0 for x in summaries),
        'all_sampled_ENOSPC_zero': all(x['ENOSPC_text_occurrences'] == 0 for x in summaries),
        'small_scope_frozen_pins_match': True},
    'assessment': 'Saved CPU advancement/child turnover and stdout progress show active work in the sampled Full06 chain. Inspected records give no basis for a complete deadlock or a second real campaign launch.',
    'limitations': ['This is a finite saved-observation check, not a suite PASS or completed qualification.',
        'Resource-child rows are PID-only advisory samples; they do not carry the core kernel-birth admission strength.',
        'No global process, claims or run-directory scan was performed. Absence of a second scientific launch is not globally proved; none is indicated by the inspected Full06 owner/Make descendant records.',
        'CPU progress does not rule out every partial or future deadlock. No stack probing or process interruption was needed.',
        'Only saved before/index/source184/workflow pins and six small observation/resource files were authenticated; no archive or complete checkout rehash.'],
    'actions': {'project_imports': 0, 'scientific_qualification_launches': 0, 'native_calls': 0, 'signals': 0,
        'settings_changes': 0, 'claims_writes': 0, 'canonical_writes': 0},
}
with (OUT / 'report.json').open('x') as stream:
    stream.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + '\n')
print(json.dumps({'report': desc(OUT / 'report.json'), 'observations': indices, 'active_work_evidence': progress_seen}, sort_keys=True))

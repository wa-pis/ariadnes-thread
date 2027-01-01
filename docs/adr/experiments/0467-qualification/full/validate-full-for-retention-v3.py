"""Read-only full Make, finite registration owner and same-generation admission."""
from pathlib import Path
import hashlib
import json
import re
import runpy
import subprocess
import sys
from typing import Any

Q = Path(__file__).resolve().parent
REPO = Path('/Users/agrudin/dev/my/ariadna')
EXPECTED_SOURCE = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
EXPECTED_WORKFLOW = '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae'
assert len(sys.argv) == 4 and re.fullmatch('[0-9a-f]{64}', sys.argv[1])
assert all(value and not Path(value).is_absolute() and '..' not in Path(value).parts for value in sys.argv[2:])
assert sys.argv[2:] == ['docs/adr/experiments/0467-qualification', 'docs/adr/experiments/0467-base-qualification.json']
assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
assert sys.version_info[:3] == (3, 12, 14)


def read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


assert sha(Q / 'retain-e47.py') == sys.argv[1]
module = runpy.run_path(str(Q / 'retain-e47.py'), run_name='retention_read_only')
entry = module['entry']
before, after, result = (read(Q / name) for name in ('before.json', 'after.json', 'result.json'))
assert before == after
assert result['schema'] == 'ariadna-full-qualification-work-result-v1' and result['mode'] == 'full'
assert result['success'] is result['frozen_checkout'] is True
assert result['exit_code'] == result['raw_wait_status'] == 0 and result['cancelled_signals'] == []
assert set(result['log_sha256']) == {'stdout', 'stderr'}
assert all(sha(Q / ('make.' + name)) == pin for name, pin in result['log_sha256'].items())
assert result['command'] == read(Q / 'workload-start.json')['argv'] == module['COMMAND']
assert before['files']['.github/workflows/ci.yml']['sha256'] == EXPECTED_WORKFLOW
assert sha(REPO / '.github/workflows/ci.yml') == EXPECTED_WORKFLOW
module['frozen'](REPO, before)
finite = module['finite_owner_receipts'](Q)
intent = read(Q / 'intent.json')
assert before['sources'] == intent['sources']
assert before['owner_runtime'] == intent['runtime']
assert before['scientific_runtime'] == intent['scientific_runtime']
for name in ('native_owner', 'controller', 'observer'):
    try:
        current = entry.owner.identity(finite[name]['pid'])
    except ValueError:
        current = None
    assert current != finite[name], name + ' still has its original kernel birth'
launch = read(Q / 'supervisor/plan.json')
target = 'gui/' + str(launch['uid']) + '/' + launch['label']
job = subprocess.run(['/bin/launchctl', 'print', target],
    stdin=subprocess.DEVNULL, capture_output=True, check=False)
missing = 'Bad request.\nCould not find service "' + launch['label'] + '" in domain for user gui: ' + str(launch['uid']) + '\n'
assert job.returncode == 113 and job.stdout == b'' and job.stderr == missing.encode()
power = read(Q / 'release.json')['identities']['power']
assertions = subprocess.run(['/usr/bin/pmset', '-g', 'assertions'],
    stdin=subprocess.DEVNULL, capture_output=True, check=False)
assert assertions.returncode == 0
assert ('pid ' + str(power['pid']) + '(').encode() not in assertions.stdout
text = (Q / 'make.stdout').read_text(errors='replace')
lines = re.findall(r'^\d+ passed[^\n]* in \d+(?:\.\d+)?s(?: \([^\n]+\))?$', text, re.MULTILINE)
assert len(lines) == 2, lines
portable, live = map(module['suite'], lines)
assert live['skipped'] == live['xfailed'] == portable['xfailed'] == 0
assert portable['deselected'] == live['passed']
assert live['deselected'] == portable['passed'] + portable['skipped']
command = '/opt/homebrew/Caskroom/miniforge/base/bin/conda run --no-capture-output -n space-nav python -m pytest -q -ra '
positions = [text.index(command + '--offline\n'), text.index(lines[0]), text.index(command + '-m live\n'), text.index(lines[1])]
assert positions == sorted(set(positions))
assert text.count(command + '--offline\n') == text.count(command + '-m live\n') == 1
boundary = entry.NativeBoundary()
bundle = boundary.saved(REPO)
inventory = entry.inventory(REPO, boundary, bundle)
assert inventory == read(Q / 'source-review-01/data/inventory.json')
assert len(inventory['inputs']['sources']) == 184
assert module['digest'](inventory['inputs']['sources']) == EXPECTED_SOURCE
assert before['owner_runtime'] == inventory['lifecycle_runtime'] == entry.owner.runtime()
assert before['scientific_runtime'] == inventory['inputs']['runtime']
assert before['sources'] == inventory['inputs']['sources']
assert result['source_count'] == 184 and result['source_sha256'] == EXPECTED_SOURCE
for item in before['external_pins'].values():
    module['pinned'](item)
review = read(Q / 'source-review-01/data/source-api-review.json')
assert review['schema'] == 'ariadna-e47-source-api-review-v1'
assert review['compatibility'] == inventory['source_compatibility']
assert review['source_count'] == 184 and review['source_sha256'] == EXPECTED_SOURCE
assert all(review[key] is True for key in ('reviewed', 'passed',
    'physical_helpers_settings_and_gates_unchanged', 'numerical_policy_change_explicit'))
fixed = module['fixture'](Q, 'test_frozen_ignition_clock_ori*', 'native-controls-pack.json')
dynamic = module['fixture'](Q, 'test_dynamic_native_prefix_*', 'dynamic-native-controls-pack.json', fixed.parent)
assert not (REPO / sys.argv[2]).exists() and not (REPO / sys.argv[3]).exists()
assert not any(name.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'} for name in sys.modules)
print(json.dumps({'schema': 'ariadna-e47-root-final-read-only-validation-v3', 'passed': True,
    'frozen_checkout': True, 'permanent_claims_unchanged': True, 'source_sha256': EXPECTED_SOURCE,
    'workflow_sha256': EXPECTED_WORKFLOW, 'portable': portable, 'live': live, 'make_result': result,
    'original_observer_exited': True, 'dedicated_owner_exited': True,
    'attribution_contract_replayed': True, 'finite_owner': finite,
    'observer_child_returncode': 0, 'observer_launchctl_stdout': job.stdout.decode(),
    'observer_launchctl_stderr': job.stderr.decode(), 'observer_launchctl_returncode': job.returncode,
    'observer_launchctl_outcome': 'dedicated-owner cleanup complete; exact target absent113',
    'fixed_package': str(fixed / 'native-controls-pack.json'),
    'dynamic_package': str(dynamic / 'dynamic-native-controls-pack.json'),
    'same_pytest_generation': True, 'native_collection_repeated': False,
    'scientific_imports': [], 'claims_consumed': 0, 'checkout_writes': 0}, sort_keys=True, indent=2))

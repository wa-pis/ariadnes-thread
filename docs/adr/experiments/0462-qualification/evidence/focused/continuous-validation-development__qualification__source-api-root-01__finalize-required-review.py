"""Read-only canonical E47 inventory and source/API review; no authority."""
from importlib.abc import MetaPathFinder
import json
import os
from pathlib import Path
import subprocess
import sys

REPO = Path('/Users/agrudin/dev/my/ariadna')
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
HERE = WORK / 'continuous-validation-development/qualification/source-api-root-01'
FORBIDDEN = {'numpy', 'scipy', 'tudatpy', 'spiceypy'}
attempts = []


class NoScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in FORBIDDEN:
            attempts.append(fullname)
            raise AssertionError('review attempted scientific import: ' + fullname)


assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
sys.meta_path.insert(0, NoScience())
sys.path.insert(0, str(REPO / 'src'))
os.environ['GIT_OPTIONAL_LOCKS'] = '0'
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e47 import native_entry as entry
from space_nav.research_e41 import continuation_entry as legacy

assert Path(entry.__file__).resolve() == REPO / 'src/space_nav/research_e47/native_entry.py'
out = Path(sys.argv[1]).absolute()
assert not out.exists() and not out.resolve().is_relative_to(REPO)
out.mkdir()


def descriptor(path):
    assert path.is_file() and not any(p.is_symlink() for p in (path, *path.parents))
    return {'path': str(path), 'sha256': file_sha256(path)}


def write(name, value):
    path = out / name
    with path.open('xb') as stream:
        stream.write(encode(value))
        stream.flush()
        os.fsync(stream.fileno())
    return path


counter_path = HERE / 'source-api-countersign-final.json'
static_path = HERE / 'real-static-final-review.json'
counter = json.loads(counter_path.read_bytes())
assert file_sha256(counter_path) == '233c184d81740963ce901677a0e4c22bb7327c06dcbe3c1fdb1fb2c7b3cdbedc'
assert file_sha256(static_path) == 'ec45cf5da76410d70d8ac53e4b5878efc97e43e3f8382d268b8f511b6167e15e'
boundary = entry.NativeBoundary()
bundle = boundary.saved(REPO)
inventory = entry.inventory(REPO, boundary, bundle)
current = inventory['inputs']['sources']
assert current == json.loads((HERE / 'source-inventory-final.json').read_bytes())
assert len(current) == 183 and digest(current) == '9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c'
assert inventory['source_compatibility'] == counter['prospective_native_compatibility']
previous = json.loads((REPO / entry.PRIOR_Q).read_bytes())['inputs']['sources']
unchanged = {n: p for n, p in previous.items() if current.get(n) == p}
assert len(previous) == 171 and len(unchanged) == 170
assert len(inventory['source_compatibility']['new']) == 12
assert set(inventory['source_compatibility']['changed_from_E46']) == {'src/space_nav/research_e41/continuation.py'}
first = json.loads((REPO / 'docs/adr/experiments/0460-qualification.json').read_bytes())
assert inventory['inputs']['runtime'] == first['inputs']['runtime']
old_inventory = json.loads((WORK / 'qualification/inventory-final.json').read_bytes())
for key in ('collector_source_sha256', 'dynamic_collector_source_sha256'):
    assert inventory[key] == old_inventory[key]
collections = (current, inventory['collector_source_sha256'], inventory['dynamic_collector_source_sha256'])
assert all(file_sha256(REPO / n) == p for values in collections for n, p in values.items())
assert current == inventory['proposal_sources']
try:
    legacy.compatibility(REPO, current, bundle)
except ValueError as error:
    assert str(error) == 'E37: E46 undeclared executable change'
    refusal = str(error)
else:
    raise AssertionError('historical E46 guard accepted current E47')
head = subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD']).decode().strip()
status = subprocess.check_output(['git', '-C', str(REPO), 'status', '--porcelain=v1', '--untracked-files=all'])
provenance = write('git-provenance.json', {'head': head, 'status_porcelain_hex': status.hex(),
    'source_identity': 'Exact current working-tree bytes. HEAD is historical provenance, not a claim that these source bytes were committed there.'})
inventory_path = write('inventory.json', inventory)
review = {'schema': 'ariadna-e47-source-api-review-v1',
    'compatibility': inventory['source_compatibility'], 'reviewed': True, 'passed': True,
    'physical_helpers_settings_and_gates_unchanged': True, 'numerical_policy_change_explicit': True,
    'reviewer': 'custody_ci collaborating agent; read-only current-source/API review with disclosed prior authorship',
    'review_author_overlap': ['Original first181 seed.py and some seed/owner artificial tests; current scoped/terminal changes authored root/model.'],
    'independent_scope': 'Current model/optimization/validation/policy/controller/parent_check and native terminal modifications independently reviewed. Root separately reviewed seed/owner/native; model numerical review is author-disclosed. Team peer review, not unaffiliated certification.',
    'independent_countersign': descriptor(counter_path), 'real_parent_static_countersign': descriptor(static_path),
    'source_inventory': descriptor(inventory_path), 'source_count': len(current),
    'new_sources_sha256': digest(current), 'prior_source_count': len(previous),
    'unchanged_prior_source_count': len(unchanged), 'unchanged_prior_sources_sha256': digest(unchanged),
    'changed_prior_sources': inventory['source_compatibility']['changed_from_E46'],
    'new_sources': inventory['source_compatibility']['new'],
    'collector_source_sha256': inventory['collector_source_sha256'],
    'dynamic_collector_source_sha256': inventory['dynamic_collector_source_sha256'],
    'canonical_inventory_verified': True, 'all_source_and_collector_bytes_match_review_snapshot': True,
    'collectors_byte_identical_to_first181': True, 'runtime_byte_identity_to_first181': True,
    'measured_dirty_worktree_base_head': head, 'git_provenance': descriptor(provenance),
    'source_identity_provenance': 'Exact canonical working-tree183 bytes match reviewed external snapshot. No assertion that dirty implementation bytes were in recorded HEAD; full-before comparison remains the final retainer responsibility.',
    'prior_qualification': descriptor(REPO / entry.PRIOR_Q),
    'historical_E46_guard': {'accepted_current_E47_sources': False, 'observed_refusal': refusal, 'production_whitelist_widened': False},
    'reviewed_api_contracts': [{'result': 'PASS', 'evidence': item} for item in counter['contracts_reviewed']],
    'findings': counter['findings'], 'material_new_issues_found': [],
    'evidence': {'source_api': descriptor(counter_path), 'genuine_final_static': descriptor(static_path),
        'canonical_integration': descriptor(WORK / 'continuous-qualification-20261230/integration-01.json'),
        'review_producer': descriptor(Path(__file__).resolve())},
    'limits': ['Complete frozen183 portable/live/native qualification and cold routes remain separate gates; this review claims no full-suite success.',
        'Synthetic evaluator/native-proof callbacks, OS/Git and old-process facts in focused tests are disclosed; genuine real-parent static review is saved-only, not new science.',
        'Scoped zeros are computational placeholders, complement undefined; rank is surrogate only. Fine/coarse/noise and local cap empirical, not curvature/global-progress proof.',
        'Old raw evidence retains original absolute paths/source/runtime/Q/process identity; no old claim or cross-context observation cache authority transferred.',
        'Existing standing user grant authorizes continued campaign without another confirmation question. Fresh qualifiedQ, published provenance, actual preflight and qualified owner still precede successor science.',
        'Source hashes are frozen local operational custody, not adversarial executable attestation against a privileged concurrent writer.'],
    'scientific_imports': [], 'native_dispatches': 0, 'physical_integrations': 0,
    'claims_consumed': 0, 'checkout_writes': 0, 'full_qualification_claimed': False,
    'retained_execution_authorized': False, 'physical_validation': False}
review_path = write('source-api-review.json', review)
admitted = entry.reviewed_sources(REPO, descriptor(review_path), inventory['source_compatibility'])
assert admitted['reviewed'] is True
after = entry.inventory(REPO, boundary, bundle)
assert after == inventory and all(file_sha256(REPO / n) == p for values in collections for n, p in values.items())
write('inventory-after.json', after)
assert not attempts and not any(n.split('.')[0] in FORBIDDEN for n in sys.modules)
result = {'schema': 'ariadna-e47-actual-canonical-source-review-result-v1', 'passed': True,
    'inventory': descriptor(inventory_path), 'source_review': descriptor(review_path),
    'sources_sha256': digest(current), 'source_count': len(current),
    'source_runtime_collectors_unchanged': True, 'common_reviewed_sources_accepted': True,
    'scientific_imports': [], 'forbidden_import_attempts': attempts, 'native_dispatches': 0,
    'physical_integrations': 0, 'claims_consumed': 0, 'checkout_writes': 0,
    'full_qualification_claimed': False, 'retained_execution_authorized': False}
result_path = write('result.json', result)
print(json.dumps({'passed': True, 'result': descriptor(result_path), 'inventory': descriptor(inventory_path), 'source_review': descriptor(review_path)}, sort_keys=True))

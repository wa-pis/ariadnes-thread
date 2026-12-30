"""Re-admit unchanged genuine seed under current sources, with no authority.

Only descriptive source/resource metadata and its review projection change.
The actual NativeBoundary.store/open_seed reconstructs the entire review and
rejects any discrepancy; this projection is never a separate admission path.
"""
from __future__ import annotations
import copy
import importlib.abc
import json
from pathlib import Path
import resource
import sys
import time

SOURCE = Path('/Users/agrudin/ariadna/e47-implementation-20261229/continuous-validation-development')
REPO = Path('/Users/agrudin/dev/my/ariadna')
OLD = SOURCE / 'qualification/real-e47-parent-static/attempt-01/data'
FORBIDDEN = {'numpy', 'scipy', 'tudatpy', 'spiceypy'}
attempted_imports: list[str] = []
class NoScience(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname: str, path: object = None, target: object = None) -> None:
        if fullname.split('.')[0] in FORBIDDEN:
            attempted_imports.append(fullname)
            raise RuntimeError('saved-only reopen forbids scientific import: ' + fullname)
sys.meta_path.insert(0, NoScience())
sys.path.insert(0, str(SOURCE / 'src'))
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import read
from space_nav.research_e47 import native_entry, parent_check, seed, validation
from space_nav.research_e47 import __main__ as saved
from space_nav.research_native_epoch.ladder_entry import bridge
assert Path(native_entry.__file__).resolve() == SOURCE / 'src/space_nav/research_e47/native_entry.py'
assert Path(validation.__file__).resolve() == SOURCE / 'src/space_nav/research_e47/validation.py'
out = Path(sys.argv[1]).absolute()
out.mkdir()
started, cpu = time.monotonic(), time.process_time()
descriptor = lambda path: {'path': str(path), 'sha256': file_sha256(path)}
def write(name: str, value: object) -> Path:
    path = out / name
    path.write_bytes(encode(value))
    return path
adapter = native_entry.NativeBoundary()
inputs_before, canonical_before = adapter.inputs(SOURCE), parent_check.sources(REPO)
assert len(inputs_before['sources']) == 183 and len(canonical_before) == 181
old_result = read(OLD / 'result.json')
assert old_result['passed'] is True and old_result['qualified'] is False
lineage = copy.deepcopy(old_result['lineage'])
for name in ('prefix', 'seed', 'seed_review'):
    native_entry.descriptor(REPO, lineage[name])
source = read(Path(lineage['seed']['path']))
original_review = read(Path(lineage['seed_review']['path']))
base = read(OLD / 'descriptive-new-base.json')
assert base['manifest']['runtime'] == inputs_before['runtime']
pin = digest({'purpose': 'saved-only-e47-parent-current-source-no-authority', 'inputs': inputs_before})
base['manifest'].update(head=saved.head(REPO), sources=inputs_before['sources'], qualification_sha256=pin)
base['seed']['resources'].update(source_sha256=digest(inputs_before['sources']), qualification_sha256=pin)
base['seed']['resources_sha256'] = digest(base['seed']['resources'])
request = read(OLD / 'descriptive-new-request.json') | {'qualification_sha256': pin}
review = copy.deepcopy(original_review)
review['source_compatibility'] = seed._source_compatibility(source['base']['manifest']['sources'],
    inputs_before['sources'], e47_parent=True)
assert review['new_physical_context_sha256'] == digest(seed._physical_context(base, pin))
assert review['new_runtime_sha256'] == digest(inputs_before['runtime'])
lineage['seed_review'] = descriptor(write('seed-review.json', review))
write('inputs-before.json', inputs_before)
write('canonical-source-before.json', canonical_before)
write('descriptive-new-base.json', base)
write('descriptive-new-request.json', request)
write('lineage.json', lineage)
write('driver.json', descriptor(Path(__file__).resolve()))
print('unchanged genuine seed/prefix pinned; descriptive review projected for common revalidation', flush=True)
bundle, archive = adapter.saved(REPO), adapter.archive(REPO)
parent_root = Path(lineage['parent_run'])
authority = bridge(read(parent_root / 'qualification.json')['terminal_bridge'], bundle)
opened, initial = adapter.store(out / 'readonly', REPO, bundle, base, archive, None,
                               request, authority, lineage)
assert opened.seed_review == review
assert initial == read(OLD / 'initial.json')
assert not (out / 'readonly').exists() and not opened.cache
write('initial.json', initial)
old_plan = read(OLD / 'starting-validation-plan.json')
plan = validation.starting_plan(initial, opened.bundle, base, opened,
                               axes=old_plan['axes'], rationale=old_plan['rationale'])
assert encode(plan) == encode(old_plan) and plan['admitted'] and len(plan['probes']) == 13
plan_path = write('starting-validation-plan.json', plan)
inputs_after, canonical_after = adapter.inputs(SOURCE), parent_check.sources(REPO)
write('inputs-after.json', inputs_after)
write('canonical-source-after.json', canonical_after)
assert inputs_before == inputs_after and canonical_before == canonical_after
check = parent_check.load(source['provenance']['parent_check'])
assert parent_check.custody(parent_root) == parent_check.load(check['before'])['parent_custody']
assert not attempted_imports and not (set(sys.modules) & FORBIDDEN)
assert not (out / 'readonly').exists() and not opened.cache
result = {'schema': 'ariadna-e47-genuine-parent-current-source-static-v1', 'passed': True,
    'actual_native_boundary_store': True, 'actual_open_seed_review_reconstruction': True,
    'preliminary_review_source_projection_is_admission': False,
    'original_static_result': descriptor(OLD / 'result.json'), 'lineage': lineage,
    'original_seed_and_prefix_bytes_reused': True, 'initial_state_unchanged': True,
    'plan_bytes_unchanged': True, 'plan': descriptor(plan_path), 'represented_points': 13,
    'candidate_sources_count': 183, 'candidate_sources_sha256': digest(inputs_before['sources']),
    'runtime_sha256': digest(inputs_before['runtime']), 'source_runtime_unchanged': True,
    'canonical_sources_sha256': digest(canonical_before), 'parent_custody_unchanged': True,
    'global_radius_hex': initial['radius_hex'], 'local_cap': plan['scope']['radius_cap_normalized'],
    'selected_axes': plan['axes'], 'widths': plan['widths'], 'static_admitted': True,
    'initial_model_kind': initial['model']['kind'], 'initial_model_admitted': initial['model']['admitted'],
    'qualified': False, 'qualification_authority': False, 'retained_execution_authorized': False,
    'physical_validation': False, 'native_dispatches': 0, 'optimizer_calls': 0, 'claims': 0,
    'canonical_writes': 0, 'scientific_imports': [], 'forbidden_import_attempts': attempted_imports,
    'elapsed_s': time.monotonic()-started, 'cpu_s': time.process_time()-cpu,
    'maximum_resident_set_size_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
write('result.json', result)
print(json.dumps({k: result[k] for k in ('passed', 'candidate_sources_sha256', 'represented_points',
    'elapsed_s', 'cpu_s', 'maximum_resident_set_size_bytes')}, sort_keys=True))

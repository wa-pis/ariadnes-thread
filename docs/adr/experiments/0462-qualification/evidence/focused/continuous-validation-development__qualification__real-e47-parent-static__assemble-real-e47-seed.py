"""Saved-only real E47 parent assembly; descriptive metadata grants no authority."""
from __future__ import annotations
import copy
import gc
import importlib.abc
import json
from pathlib import Path
import resource
import sys
import time

SOURCE = Path('/Users/agrudin/ariadna/e47-implementation-20261229/continuous-validation-development')
REPO = Path('/Users/agrudin/dev/my/ariadna')
PARENT = Path('/Users/agrudin/ariadna/e47-science-20261230/first-01/run')
RECEIPT = PARENT.parent / 'parent-check-01/receipt.json'
COUNTERSIGN = PARENT.parent / 'parent-check-independent-review-01/countersign.json'
FORBIDDEN = {'numpy', 'scipy', 'tudatpy', 'spiceypy'}
attempted_imports: list[str] = []

class NoScience(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname: str, path: object = None, target: object = None) -> None:
        if fullname.split('.')[0] in FORBIDDEN:
            attempted_imports.append(fullname)
            raise RuntimeError('saved-only assembly forbids scientific import: ' + fullname)

sys.meta_path.insert(0, NoScience())
sys.path.insert(0, str(SOURCE / 'src'))
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import read
from space_nav.research_e41 import continuation, continuation_model as legacy
from space_nav.research_e47 import native_entry, parent_check, seed, validation
from space_nav.research_e47 import __main__ as saved
from space_nav.research_native_epoch.ladder_entry import bridge

assert Path(native_entry.__file__).resolve() == SOURCE / 'src/space_nav/research_e47/native_entry.py'
assert Path(seed.__file__).resolve() == SOURCE / 'src/space_nav/research_e47/seed.py'
assert Path(validation.__file__).resolve() == SOURCE / 'src/space_nav/research_e47/validation.py'
out = Path(sys.argv[1]).absolute()
out.mkdir()
started, cpu = time.monotonic(), time.process_time()
adapter = native_entry.NativeBoundary()
inputs_before = adapter.inputs(SOURCE)
canonical_before = parent_check.sources(REPO)
assert len(inputs_before['sources']) == 183 and len(canonical_before) == 181
descriptor = lambda path: {'path': str(path), 'sha256': file_sha256(path)}
def write(name: str, value: object) -> Path:
    path = out / name
    path.write_bytes(encode(value))
    return path
write('inputs-before.json', inputs_before)
write('canonical-source-before.json', canonical_before)
write('driver.json', descriptor(Path(__file__).resolve()))
assert file_sha256(RECEIPT) == '69adec6852817d1a5c7d309b79527bb859959b9bc9517dac579d19bbaa26883c'
assert file_sha256(COUNTERSIGN) == '9bfadd2496e892b010d3e578d1018c2194e0a6099bb793a967b1c17c85c5ae8c'
checked = parent_check.load(descriptor(RECEIPT))
prefix = parent_check.validate(checked, parent=PARENT)
state = prefix['last_state']
assert prefix['committed_events'] == 2 and state['radius_hex'] == (1.5).hex()
assert not state['model']['admitted'] and state['model']['validation_required']
assert state['model']['validation_plan']['axes'] == list(range(7))
prefix_path = write('checked-prefix.json', prefix)
print('checked genuine old-generation receipt/prefix', flush=True)
bundle, archive = adapter.saved(REPO), adapter.archive(REPO)
parent = adapter.parent_store(PARENT, REPO, bundle, archive)
parent_base = copy.deepcopy(parent.base)
t2, t3 = (parent.row(state[key]) for key in ('t2', 't3'))
profile = parent.profiles(state['t2'], state['t3'])
assert continuation._pair_failure(t2, t3, profile) is None and not continuation.campaign.closed(t2)
paths = {role: seed.physical_path(parent, state[role.lower()]) / 'observation.json' for role in ('T2', 'T3')}
assert all(encode(seed._project(read(paths[role]))) == encode(seed._project(row))
           for role, row in (('T2', t2), ('T3', t3)))
assert inputs_before['runtime'] == parent_base['manifest']['runtime']
epochs, center = list(t2['trial']['epochs']), list(state['center_hex'])
source = {'schema': seed.E47_INPUT, 'center_hex': center, 'radius_hex': state['radius_hex'],
    'model': seed._model_projection(state['model']), 'baseline': seed._project(t2), 't3': seed._project(t3),
    'domain': {'center_hex': center, 'epochs_tdb_s_hex': epochs,
               'initial_mass_kg': float.fromhex(parent_base['seed']['initial_mass_kg_hex']),
               'dry_mass_kg': float.fromhex(parent_base['seed']['dry_mass_kg_hex']),
               'mass_rate_kg_s': float.fromhex(parent_base['mass_rate'])},
    'base': parent_base, 'profile_anchor': legacy._anchor(profile['profile_anchor']),
    'scientific_conventions': {'epoch': 'TDB seconds since J2000', 'origin': 'SSB',
        'orientation': 'J2000', 'units': 'SI', 'matrix_columns': 'seven existing normalized controls',
        'matrix_rows': 'position/10 m then velocity/1e-4 m/s'},
    'provenance': {'parent_check': descriptor(RECEIPT), 'independent_saved_countersign': descriptor(COUNTERSIGN),
                   'observation_inputs': {role: descriptor(path) for role, path in paths.items()}}}
seed_path = write('accepted-e47-seed.json', source)
base = copy.deepcopy(parent_base)
unqualified_pin = digest({'purpose': 'saved-only-e47-parent-static-no-authority', 'inputs': inputs_before})
base['manifest'].update(head=saved.head(REPO), sources=inputs_before['sources'], qualification_sha256=unqualified_pin)
base['seed']['resources'].update(source_sha256=digest(inputs_before['sources']), qualification_sha256=unqualified_pin)
base['seed']['resources_sha256'] = digest(base['seed']['resources'])
request = {'qualification_sha256': unqualified_pin, 'stage': 'E47-saved-only-assembly',
           'retained_execution_authorized': False, 'qualified': False}
authority = bridge(read(PARENT / 'qualification.json')['terminal_bridge'], bundle)
review = seed.review_inputs(parent, prefix, source, base, request, authority)
review_path = write('seed-review.json', review)
write('descriptive-new-base.json', base)
write('descriptive-new-request.json', request)
write('source-compatibility.json', review['source_compatibility'])
lineage = {'parent_run': str(PARENT), 'prefix': descriptor(prefix_path),
           'seed': descriptor(seed_path), 'seed_review': descriptor(review_path)}
write('lineage.json', lineage)
print('actual parent and seed review reconstructed', flush=True)
del parent, profile, t2, t3
gc.collect()
opened, initial = adapter.store(out / 'readonly', REPO, bundle, base, archive, None, request, authority, lineage)
assert not (out / 'readonly').exists() and not opened.cache
assert initial['model'] == source['model'] and initial['center_hex'] == center
assert initial['radius_hex'] == (1.5).hex() and opened.bundle['anchor']['epochs_tdb_s_hex'] == epochs
initial_path = write('initial.json', initial)
rationale = ('The accepted center has no admitted seven-control response. Choose cheaper right-only '
    'axes3,4,6 measurements with left controls0,1,2,5 fixed. The saved right endpoint defect also exceeds '
    'its measured envelope. Twelve signed two-width observations support only a measured3 scope with '
    'exact inactive offsets and an empirical fine-width cap, without seven-control rank or progress claims.')
plan = validation.starting_plan(initial, opened.bundle, base, opened, axes=[3, 4, 6], rationale=rationale)
assert plan['admitted'] and plan['new_observations'] == 12 and len(plan['probes']) == 13
assert plan['widths'] == [0.25, 0.125] and plan['scope']['radius_cap_normalized'] == 0.125
assert all(row['margins']['feasible'] and all(row['controls_hex'][axis] == center[axis]
    for axis in (0, 1, 2, 5)) for row in plan['probes'])
assert initial['model'] == source['model'] and not initial['model']['admitted']
plan_path = write('starting-validation-plan.json', plan)
inputs_after, canonical_after = adapter.inputs(SOURCE), parent_check.sources(REPO)
write('inputs-after.json', inputs_after)
write('canonical-source-after.json', canonical_after)
assert inputs_after == inputs_before, 'candidate source/runtime drift during assembly'
assert canonical_after == canonical_before, 'canonical source drift during assembly'
assert parent_check.custody(PARENT) == parent_check.load(checked['before'])['parent_custody']
assert not attempted_imports and not (set(sys.modules) & FORBIDDEN)
assert not (out / 'readonly').exists() and not opened.cache
result = {'schema': 'ariadna-e47-genuine-parent-static-assembly-v1', 'passed': True,
    'actual_native_boundary_parent_store': True, 'actual_native_boundary_store': True,
    'actual_seed_review_inputs': True, 'actual_starting_plan': True,
    'candidate_sources_count': 183, 'candidate_sources_sha256': digest(inputs_before['sources']),
    'candidate_runtime_sha256': digest(inputs_before['runtime']),
    'canonical_sources_count': 181, 'canonical_sources_sha256': digest(canonical_before),
    'source_runtime_unchanged': True, 'parent_custody_unchanged': True,
    'parent_check': descriptor(RECEIPT), 'countersign': descriptor(COUNTERSIGN), 'lineage': lineage,
    'initial': descriptor(initial_path), 'plan': descriptor(plan_path), 'represented_points': 13,
    'static_admitted': True, 'selected_axes': plan['axes'], 'widths': plan['widths'],
    'global_radius_hex': initial['radius_hex'], 'local_cap': 0.125,
    'initial_model_kind': initial['model']['kind'], 'initial_model_admitted': False,
    'new_qualification_is_authority': False, 'qualified': False, 'retained_execution_authorized': False,
    'physical_validation': False, 'scientific_imports': [], 'forbidden_import_attempts': attempted_imports,
    'native_dispatches': 0, 'optimizer_calls': 0, 'claims': 0, 'canonical_writes': 0,
    'elapsed_s': time.monotonic()-started, 'cpu_s': time.process_time()-cpu,
    'maximum_resident_set_size_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
write('result.json', result)
print(json.dumps({k: result[k] for k in ('passed', 'candidate_sources_sha256', 'represented_points',
    'elapsed_s', 'cpu_s', 'maximum_resident_set_size_bytes')}, sort_keys=True))

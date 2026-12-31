"""Saved-only accepted E47 parent assembly and selected all7 model-validation plan; no authority."""
from __future__ import annotations
import copy
import hashlib
import os
import gc
import importlib.abc
import json
from pathlib import Path
import resource
import sys
import time

SOURCE = Path('/Users/agrudin/dev/my/ariadna')
REPO = Path('/Users/agrudin/dev/my/ariadna')
PARENT = Path('/Users/agrudin/ariadna/e47-science-20261230/pareto-01/run')
SOURCE_DIGEST = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
Q_DIGEST = '8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40'
NEW_Q = 'docs/adr/experiments/0466-qualification.json'
SELECTION_SHA = 'baca9ecbe9993be3b8cecd19c016c04c188a6dd3e39161e06b90d33dd7fedf4b'

def std_need(condition, message):
    if not condition:
        raise ValueError(message)

def std_encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')

def std_digest(value):
    return hashlib.sha256(std_encode(value)).hexdigest()

def std_file(path):
    std_need(path.is_absolute() and os.path.normpath(str(path)) == str(path)
             and path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)),
             'unsafe saved input')
    return path.read_bytes()

def std_pin(item):
    std_need(type(item) is dict and set(item) == {'path', 'sha256'}
             and type(item['path']) is str and type(item['sha256']) is str
             and len(item['sha256']) == 64, 'missing actual pinned operand')
    path = Path(item['path'])
    std_need(hashlib.sha256(std_file(path)).hexdigest() == item['sha256'], 'saved input pin differs')
    return path

def std_read(item):
    return json.loads(std_file(std_pin(item)))

# These guards precede sys.path, every project import, mkdir and preparation.
std_need(sys.flags.isolated and sys.flags.dont_write_bytecode and len(sys.argv) == 3,
         'requires pinned Python -IB and actual input path/digest')
CONFIG_PATH = Path(sys.argv[1])
CONFIG_RAW = std_file(CONFIG_PATH)
std_need(hashlib.sha256(CONFIG_RAW).hexdigest() == sys.argv[2], 'actual config digest differs')
CONFIG = json.loads(CONFIG_RAW)
std_need(CONFIG['schema'] == 'ariadna-e47-accepted-all7-assembly-inputs-v1'
         and CONFIG['after_actual_parent_check_and_countersign'] is True,
         'actual completed parent check and independent countersign are required')
std_need(CONFIG['repo'] == str(REPO) and CONFIG['parent_run'] == str(PARENT)
         and CONFIG['intended_qualification_relative'] == NEW_Q,
         'assembly original parent or intended newQ differs')
std_need(not (REPO / NEW_Q).exists() and not (REPO / 'docs/adr/experiments/0466').exists(),
         'planned0466 Q/data already exist')
OUTPUT = Path(CONFIG['output'])
std_need(OUTPUT.is_absolute() and os.path.normpath(str(OUTPUT)) == str(OUTPUT)
         and not any(p.is_symlink() for p in (OUTPUT, *OUTPUT.parents))
         and not OUTPUT.exists() and not OUTPUT.is_relative_to(REPO)
         and not OUTPUT.is_relative_to(PARENT) and not PARENT.is_relative_to(OUTPUT)
         and not OUTPUT.is_relative_to(Path('/Users/agrudin/ariadna/e46-state/claims')),
         'fresh exclusive external output required')
SELECTION_PATH = std_pin(CONFIG['selection'])
std_need(CONFIG['selection']['sha256'] == SELECTION_SHA,
         'root actual-result all7 selection pin differs')
SELECTED = json.loads(std_file(SELECTION_PATH))
std_need(SELECTED['axes'] == list(range(7)) and SELECTED['action'] == 'model-validation'
         and all(type(SELECTED[k]) is str and bool(SELECTED[k].strip())
                 for k in ('rationale', 'cheaper_scope_inadequacy')), 'explicit selected all7 rationale required')
for declaration in SELECTED['actual_inputs'].values():
    std_pin(declaration)
Q_PATH = std_pin(CONFIG['parent_qualification'])
std_need(Q_PATH == REPO / 'docs/adr/experiments/0465-qualification.json'
         and CONFIG['parent_qualification']['sha256'] == Q_DIGEST
         and SELECTED['actual_inputs']['qualification'] == CONFIG['parent_qualification']
         and hashlib.sha256(std_file(PARENT / 'qualification.json')).hexdigest() == Q_DIGEST,
         'original parent Q0465 differs')
Q = json.loads(std_file(Q_PATH))
EXPECTED_SOURCES = {p.relative_to(REPO).as_posix(): hashlib.sha256(std_file(p)).hexdigest()
                    for p in sorted((REPO / 'src/space_nav').rglob('*.py'))}
std_need(EXPECTED_SOURCES == Q['inputs']['sources'] and len(EXPECTED_SOURCES) == 184
         and std_digest(EXPECTED_SOURCES) == SOURCE_DIGEST, 'current184 source gate before imports')
RECEIPT = std_pin(CONFIG['parent_check'])
std_need(RECEIPT == PARENT.parent / 'parent-check-01/receipt.json', 'genuine new parent receipt path differs')
RAW_CHECK = json.loads(std_file(RECEIPT))
std_need(RAW_CHECK['schema'] == 'ariadna-e47-old-generation-cold-check-v2', 'genuine parent receipt schema differs')
RAW_BEFORE, RAW_AFTER = std_read(RAW_CHECK['before']), std_read(RAW_CHECK['after'])
RAW_PROCESS = std_read(RAW_CHECK['process'])
std_need(RAW_CHECK['producer_source'] == {'path': str(REPO / 'src/space_nav/research_e47/parent_check.py'),
         'sha256': EXPECTED_SOURCES['src/space_nav/research_e47/parent_check.py']}
         and RAW_PROCESS['executable']['path'] == str(Path(sys.executable))
         and RAW_PROCESS['executable']['sha256'] == Q['inputs']['runtime']['python_sha256']
         and type(RAW_PROCESS['returncode']) is int,
         'actual maintained parent producer and pinned interpreter required')
std_need(RAW_CHECK['driver_sha256'] == 'dd4c43c788851edda13e6665e439da4083357750f108a707214ebbf81bc69922'
         and RAW_PROCESS['argv'][:3] == [str(Path(sys.executable)), '-IB', '-c']
         and RAW_PROCESS['argv'][4:] == [str(REPO), str(PARENT)]
         and hashlib.sha256(RAW_PROCESS['argv'][3].encode('ascii')).hexdigest() == 'dd4c43c788851edda13e6665e439da4083357750f108a707214ebbf81bc69922',
         'exact maintained saved-parent cold driver command required')
RAW_STDOUT = std_read(RAW_PROCESS['stdout'])
std_pin(RAW_PROCESS['stderr'])
std_pin(RAW_PROCESS['executable'])
std_pin(RAW_CHECK['producer_source'])
std_need(RAW_PROCESS['returncode'] == 0 and RAW_BEFORE == RAW_AFTER
         and RAW_BEFORE['parent_root'] == str(PARENT) and RAW_BEFORE['inputs'] == Q['inputs']
         and RAW_CHECK['qualification']['sha256'] == Q_DIGEST,
         'actual completed unchanged current184/Q0465 cold parent receipt required')
std_need(hashlib.sha256(std_file(std_pin(RAW_CHECK['qualification']))).hexdigest() == Q_DIGEST,
         'genuine parent check captured original Q differs')
RAW_PREFIX = RAW_STDOUT['prefix']
RAW_STATE = RAW_PREFIX['last_state']
std_need(RAW_PREFIX['prefix_valid'] is True and RAW_PREFIX['complete'] is False
         and RAW_PREFIX['resume_authorized'] is False
         and RAW_PREFIX['last_state_sha256'] == std_digest(RAW_STATE)
         and RAW_STATE['model']['kind'] == 'coordinate-invalidated'
         and RAW_STATE['model']['admitted'] is False
         and RAW_STATE['model']['validation_required'] is True,
         'actual accepted unresolved coordinate-invalidated model required')
COUNTERSIGN = std_pin(CONFIG['countersign'])
RAW_COUNTERSIGN = json.loads(std_file(COUNTERSIGN))
std_need(RAW_COUNTERSIGN['schema'] == 'ariadna-e47-derived-selection-parent-countersign-v1'
         and all(RAW_COUNTERSIGN.get(k) is True for k in ('reviewed','passed','independent_review'))
         and RAW_COUNTERSIGN['parent_run'] == str(PARENT)
         and RAW_COUNTERSIGN['qualification'] == CONFIG['parent_qualification']
         and RAW_COUNTERSIGN['parent_check'] == CONFIG['parent_check']
         and RAW_COUNTERSIGN['checked_prefix_sha256'] == std_digest(RAW_PREFIX)
         and RAW_COUNTERSIGN['accepted_state_sha256'] == std_digest(RAW_STATE)
         and RAW_COUNTERSIGN['parent_custody_sha256'] == std_digest(RAW_BEFORE['parent_custody'])
         and RAW_COUNTERSIGN['source_sha256'] == SOURCE_DIGEST
         and RAW_COUNTERSIGN['native_dispatch_authorized'] is False
         and RAW_COUNTERSIGN['resumption_authorized'] is False,
         'genuine independent exact new-parent countersign required before project imports')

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
out = OUTPUT
out.mkdir()
started, cpu = time.monotonic(), time.process_time()
adapter = native_entry.NativeBoundary()
inputs_before = adapter.inputs(SOURCE)
canonical_before = parent_check.sources(REPO)
assert len(inputs_before['sources']) == 184 and len(canonical_before) == 184
descriptor = lambda path: {'path': str(path), 'sha256': file_sha256(path)}
def write(name: str, value: object) -> Path:
    path = out / name
    path.write_bytes(encode(value))
    return path
write('inputs-before.json', inputs_before)
write('canonical-source-before.json', canonical_before)
write('driver.json', descriptor(Path(__file__).resolve()))
assert descriptor(RECEIPT) == CONFIG['parent_check']
assert descriptor(COUNTERSIGN) == CONFIG['countersign']
checked = parent_check.load(descriptor(RECEIPT))
prefix = parent_check.validate(checked, parent=PARENT)
state = prefix['last_state']
assert prefix == RAW_PREFIX and prefix['committed_events'] > 0 and state['radius_hex'] == (1.5).hex()
assert state['model']['admitted'] is False and state['model']['validation_required'] is True
assert state['model']['kind'] == 'coordinate-invalidated'
assert state['model']['scope']['axes'] == [3, 4, 6]
assert digest(inputs_before['sources']) == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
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
# Preserve the actual unresolved model; selection is a pure maintained plan.
assert initial['model']['admitted'] is False and initial['model']['validation_required'] is True
assert native_entry.continuation_needs(opened, initial) == ['maintained-targeted-model-validation-required']
current, observed, dom = saved.inputs(source)
assert current == initial['model']
assert dom == continuation._domain(initial['center_hex'], opened.bundle, base)
assert dom.margins((0.0,) * 7)['feasible']
starting_plan = validation.starting_plan(initial, opened.bundle, base, opened,
    axes=SELECTED['axes'], rationale=SELECTED['rationale'],
    cheaper_scope_inadequacy=SELECTED['cheaper_scope_inadequacy'],
    purpose='model-validation', refusal=None)
assert starting_plan['purpose'] == 'model-validation' and starting_plan['axes'] == list(range(7))
assert starting_plan['admitted'] is True and starting_plan['refusal'] is None
plan_path = write('starting-plan.json', starting_plan)
forward_arcs = source['baseline']['native_audit']['attempted_arcs']
conditional_cost = (starting_plan['cost']['forward_families_fresh_alias_episode'] * forward_arcs
                    + starting_plan['cost']['reverse_arrival_arcs'])
assert not (REPO / NEW_Q).exists() and not (REPO / 'docs/adr/experiments/0466').exists()
assert file_sha256(CONFIG_PATH) == sys.argv[2]
assert descriptor(RECEIPT) == CONFIG['parent_check'] and descriptor(COUNTERSIGN) == CONFIG['countersign']
assert file_sha256(SELECTION_PATH) == SELECTION_SHA
inputs_after, canonical_after = adapter.inputs(SOURCE), parent_check.sources(REPO)
write('inputs-after.json', inputs_after)
write('canonical-source-after.json', canonical_after)
assert inputs_after == inputs_before, 'candidate source/runtime drift during assembly'
assert canonical_after == canonical_before, 'canonical source drift during assembly'
assert parent_check.custody(PARENT) == parent_check.load(checked['before'])['parent_custody']
assert not attempted_imports and not (set(sys.modules) & FORBIDDEN)
assert not (out / 'readonly').exists() and not opened.cache
result = {'schema': 'ariadna-e47-genuine-accepted-all7-parent-static-v1', 'passed': True,
    'actual_native_boundary_parent_store': True, 'actual_native_boundary_store': True,
    'actual_seed_review_inputs': True, 'actual_open_seed_review_reconstruction': True,
    'candidate_sources_count': 184, 'candidate_sources_sha256': digest(inputs_before['sources']),
    'runtime_sha256': digest(inputs_before['runtime']),
    'canonical_sources_count': 184, 'canonical_sources_sha256': digest(canonical_before),
    'source_runtime_unchanged': True, 'parent_custody_unchanged': True,
    'parent_check': descriptor(RECEIPT), 'countersign': descriptor(COUNTERSIGN), 'lineage': lineage,
    'initial': descriptor(initial_path), 'global_radius_hex': initial['radius_hex'],
    'local_cap': starting_plan['scoped_local_radius_cap_normalized'],
    'selected_axes': starting_plan['axes'], 'widths': starting_plan['widths'],
    'starting_plan': descriptor(plan_path), 'starting_plan_admitted': starting_plan['admitted'],
    'conditional_cost': {'forward_family_arcs': forward_arcs,
        'forward_families': starting_plan['cost']['forward_families_fresh_alias_episode'],
        'reverse_arcs': starting_plan['cost']['reverse_arrival_arcs'],
        'complete_row_arc_total': conditional_cost, 'conditional_on_complete_rows': True},
    'intended_qualification_relative': NEW_Q,
    'initial_model_kind': initial['model']['kind'], 'initial_model_admitted': False,
    'initial_model_validation_required': True,
    'proposed_initial_action': 'model-validation', 'static_admitted': False,
    'new_qualification_is_authority': False, 'qualified': False, 'qualification_authority': False,
    'retained_execution_authorized': False, 'physical_validation': False,
    'scientific_imports': [], 'forbidden_import_attempts': attempted_imports,
    'native_dispatches': 0, 'optimizer_calls': 0, 'claims': 0, 'canonical_writes': 0,
    'new_validation_plans': 1, 'prior_native_cache_authority_reused': False,
    'elapsed_s': time.monotonic()-started, 'cpu_s': time.process_time()-cpu,
    'maximum_resident_set_size_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
write('result.json', result)
print(json.dumps({k: result[k] for k in ('passed', 'candidate_sources_sha256',
    'initial_model_kind', 'initial_model_admitted', 'elapsed_s', 'cpu_s')}, sort_keys=True))

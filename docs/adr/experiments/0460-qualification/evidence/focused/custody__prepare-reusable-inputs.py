"""Extract authenticated compact saved inputs; no optimizer or native imports."""
from pathlib import Path
import datetime
import hashlib
import json
import sys

ROOT = Path('/Users/agrudin/ariadna/e47-implementation-20261229/custody')
REPO = Path('/Users/agrudin/dev/my/ariadna')
ANALYSIS = Path('/Users/agrudin/ariadna/e46-convergence-analysis-20261229')
RUN = Path('/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run')
OUT = REPO / 'docs/adr/experiments/0460'


def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def pin(path):
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}


def read(path):
    return json.loads(path.read_bytes())


compact_path = ANALYSIS / 'snapshots/recovery_derived/event-00000005.compact.json'
compact = read(compact_path)
event_path = RUN / 'events/event-00000005.json'
event = read(event_path)
assert sha(event_path) == compact['_extraction']['source_sha256']
assert event_path.stat().st_size == compact['_extraction']['source_bytes']
omitted = {}
for path in compact['_extraction']['omitted_evidence_paths']:
    keys = path.split('.')
    target = event
    for key in keys[:-1]:
        target = target[key]
    value = target.pop(keys[-1])
    omitted[path] = {'entries': len(value), 'canonical_json_utf8_sha256': hashlib.sha256(canonical(value)).hexdigest()}
assert all(event[k] == compact[k] for k in ('kind', 'model', 'outcome', 'refs', 'state_sha256'))

observations = {}
observation_pins = {}
for method, case in (('T2', 'case-00000006'), ('T3', 'case-00000007')):
    path = RUN / 'observations' / case / 'observation.json'
    value = read(path)
    omitted_boundaries = value.pop('left_boundaries')
    observations[method] = value
    observation_pins[method] = pin(path) | {
        'case': pin(path.parent / 'case.json'),
        'omitted_left_boundaries_count': len(omitted_boundaries),
        'omitted_left_boundaries_canonical_json_utf8_sha256': hashlib.sha256(canonical(omitted_boundaries)).hexdigest(),
        'projection': 'Every original observation field except left_boundaries is retained without arithmetic changes.',
    }
case = read(RUN / 'observations/case-00000006/case.json')
base_path = RUN / 'base.json'
base = read(base_path)
model = compact['model']
baseline = observations['T2']
assert all(model['inputs']['baseline'][k] == baseline[k] for k in model['inputs']['baseline'])
assert model['inputs']['rows'][0] == model['inputs']['baseline']
assert baseline['trial'] == observations['T3']['trial']
assert case['raw_hex'] == baseline['trial']['controls_hex'] + [baseline['trial']['phase_hex']]
assert float.fromhex(base['seed']['initial_mass_kg_hex']) == 2000.0
assert float.fromhex(base['seed']['dry_mass_kg_hex']) == 500.0
assert len(model['inputs']['rows']) == 29
assert len(model['fine']) == len(model['coarse']) == 6
assert all(len(row) == 7 for matrix in (model['fine'], model['coarse']) for row in matrix)

prefix_receipt = ROOT / 'frozen-source/docs/adr/experiments/0459-interruption/final-prefix-result.json'
source_model_paths = sorted((ROOT / 'frozen-source/src/space_nav').rglob('*.py'))
source_pin = {str(path.relative_to(ROOT / 'frozen-source')): sha(path) for path in source_model_paths}
assert source_pin == base['manifest']['sources']
value = {
    'schema': 'ariadna-e47-authenticated-observed-e46-input-v1',
    'scientific_conventions': {'units': 'SI', 'epoch': 'TDB seconds since J2000', 'origin': 'SSB', 'orientation': 'J2000', 'matrix_rows': 'position/10 m then velocity/1e-4 m/s', 'matrix_columns': 'seven existing normalized control coordinates'},
    'provenance': {
        'original_run': str(RUN),
        'original_process_status': 'interrupted; no complete process seal',
        'physical_dispatch': False,
        'execution_authority': False,
        'native_integrations_for_extraction': 0,
        'optimizer_calls_for_extraction': 0,
        'source_head': 'bc662f135d0fe88ef49eaa9d1893be103e7da135',
        'qualified_physical_source_head': base['manifest']['head'],
        'qualified_physical_sources_exact': True,
        'original_event': pin(event_path),
        'compact_event': pin(compact_path),
        'compact_extraction': compact['_extraction'],
        'omitted_event_evidence_maps': omitted,
        'observation_inputs': observation_pins,
        'base': pin(base_path),
        'historical_independent_prefix_receipt': pin(prefix_receipt),
        'analysis_manifest': pin(ANALYSIS / 'MANIFEST.json'),
        'fresh_static_integrity': pin(ROOT / 'static-input-integrity-v2.json'),
        'limitations': [
            'The two evidence maps are omitted from this numerical projection; original full event bytes remain pinned and retained.',
            'Observation left_boundaries arrays are omitted with canonical hashes; all endpoint words and remaining original fields are retained.',
            'The saved accepted center has open position and velocity blocks. It is not the unavailable historical near8.26 closed-speed center.',
            'Physical rank remains null in the historical model. No new physical result or dispatch authority is supplied.',
            'The fresh complete nonclaiming prefix replay is separate from this static extraction; the linked ADR0459 receipt is historical evidence.',
        ],
    },
    'event': {k: compact[k] for k in ('kind', 'outcome', 'refs', 'state_sha256')},
    'center_hex': case['raw_hex'],
    'domain': {
        'center_hex': case['raw_hex'],
        'epochs_tdb_s_hex': baseline['trial']['epochs'],
        'initial_mass_kg': 2000.0,
        'dry_mass_kg': 500.0,
        'mass_rate_kg_s': float.fromhex(base['mass_rate']),
    },
    'model': model,
    'baseline': baseline,
    't3': observations['T3'],
    'base': base,
    'profile_anchor': model['inputs']['profile_anchor'],
}
assert not any(name.split('.')[0] in ('numpy', 'scipy', 'tudatpy', 'spiceypy') for name in sys.modules)
OUT.mkdir(parents=True, exist_ok=True)
with (OUT / 'observed-e46.json').open('x') as output:
    json.dump(value, output, sort_keys=True, indent=2, allow_nan=False)
    output.write('\n')

experiment = read(ANALYSIS / 'EXPERIMENT_RESULTS.json')
assert len(experiment['local_experiments']['experiments']) == 328
names = ('CONVERGENCE_ANALYSIS.md', 'RECOMMENDED_NEXT_STEP.md', 'FULL_REFRESH_ANALYSIS.md', 'MATHEMATICAL_MODEL.md', 'LOCAL_EXPERIMENT_ANALYSIS.md', 'EXPERIMENT_RESULTS.json', 'full_refresh_results.json', 'local_experiments.json', 'MANIFEST.json', 'SOURCE_INTEGRITY.json', 'ARTIFACT_VERIFICATION.json')
reference = {
    'schema': 'ariadna-e47-independent-e46-analysis-reference-v1',
    'analysis_root': str(ANALYSIS),
    'offline_comparison_count': 328,
    'comparison_location': 'EXPERIMENT_RESULTS.json local_experiments.experiments',
    'evidence_class': 'Saved affine/analytic comparisons; not new physical trajectory results.',
    'original_sources_and_results_immutable': True,
    'source_head': read(ANALYSIS / 'MANIFEST.json')['source_head'],
    'manifest_entries': len(read(ANALYSIS / 'MANIFEST.json')['files']),
    'verified_manifest_mismatches': read(ROOT / 'static-input-integrity-v2.json')['manifest_mismatches'],
    'references': {name: pin(ANALYSIS / name) for name in names},
    'no_native_dispatch': True,
    'no_claim_acquisition': True,
}
with (OUT / 'independent-analysis-reference.json').open('x') as output:
    json.dump(reference, output, sort_keys=True, indent=2, allow_nan=False)
    output.write('\n')
report = {'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'producer': pin(Path(__file__)), 'outputs': [pin(OUT / name) for name in ('observed-e46.json', 'independent-analysis-reference.json')], 'observed_rows': 29, 'matrix_values': 84, 'analysis_comparisons': 328, 'all171_production_source_pins_match_original': True, 'retained_native_integrations': 0, 'optimizer_calls': 0, 'scientific_imports': 0, 'claims_acquired': 0}
(ROOT / 'reusable-input-preparation.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))

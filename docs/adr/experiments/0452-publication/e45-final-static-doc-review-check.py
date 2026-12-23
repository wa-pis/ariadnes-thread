"""Read-only saved-byte publication review. No project/native imports."""
import gzip
import hashlib
import json
import math
import struct
import sys
from fractions import Fraction
from pathlib import Path

REPO = Path('/Users/agrudin/dev/my/ariadna')
WRAPPER = REPO / 'docs/adr/experiments/0452-ignition-rebaseline-design.json'
ADR = REPO / 'docs/adr/0452-design-accepted-ignition-rebaseline.md'
SPEC = REPO / 'openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pairs(values):
    result = {}
    for key, value in values:
        assert key not in result, ('duplicate JSON key', key)
        result[key] = value
    return result


def reject_nonfinite(value):
    raise AssertionError(('nonfinite JSON value', value))


def read(path):
    raw = path.read_bytes()
    if path.suffix == '.gz':
        raw = gzip.decompress(raw)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=reject_nonfinite)


def exact(value):
    if type(value) is float:
        assert math.isfinite(value)
        return ('float', value.hex())
    if type(value) is dict:
        return ('dict', tuple((k, exact(v)) for k, v in sorted(value.items())))
    if type(value) is list:
        return ('list', tuple(exact(v) for v in value))
    return (type(value).__name__, value)


def words(value):
    if type(value) is float:
        assert math.isfinite(value)
        return value.hex()
    if type(value) is dict:
        return {key: words(item) for key, item in value.items()}
    if type(value) is list:
        return [words(item) for item in value]
    return value


d = read(WRAPPER)
original_path = REPO / d['original_static_inventory']['path']
original = read(original_path)
assert sha(original_path) == d['original_static_inventory']['sha256'] == '739adf1061ace17c98cd7a048b0f3f16a57e86902ee40c3a3df8409ad9b9827f'
assert original_path.read_bytes() == Path('/private/tmp/e45-static-design-inputs.json').read_bytes()
for key in original:
    if key not in ('schema', 'plan'):
        assert exact(d[key]) == exact(original[key]), ('original inventory changed', key)
assert d['schema'] == 'ariadna-e45-ignition-rebaseline-design-v1'
assert original['schema'] == 'ariadna-e45-design-inputs-static-v1'
assert exact({k: v for k, v in d['plan'].items() if k != 'path'}) == exact({k: v for k, v in original['plan'].items() if k != 'path'})
assert d['plan']['path'] == 'docs/adr/experiments/0452-ignition-plan.json.gz'
assert original['plan']['path'] == 'e45-static-ignition-plan.json.gz'
for name, digest in d['evidence_files'].items():
    assert sha(REPO / name) == digest, ('published evidence hash', name)
external = {
    'static-independent-review.txt': '/private/tmp/e45-design-static-independent-review.txt',
    'static-independent-review.py': '/private/tmp/e45-design-static-independent-review.py',
    'static-independent-review.stdout': '/private/tmp/e45-design-static-independent-review.stdout',
    'static-independent-review.stderr': '/private/tmp/e45-design-static-independent-review.stderr',
    'static-independent-review-result.json': '/private/tmp/e45-design-static-independent-review-result.json',
    'manual-display-path-error.json': '/private/tmp/e45-design-static-independent-review-manual-hash-path-error.json',
}
for name, source in external.items():
    assert (REPO / 'docs/adr/experiments/0452-design' / name).read_bytes() == Path(source).read_bytes(), ('external review copy', name)
for review in d['reviews'].values():
    assert sha(REPO / review['path']) == review['sha256']
authority_path = REPO / d['reference_authority_path']
assert sha(authority_path) == d['reference_authority_sha256'] == '1258c686886de592781d6fc4621d06cf9dd255b07bc9616983b7521b62736c86'
retention = read(authority_path)
assert len(d['pins']) == 18
for name, digest in d['pins'].items():
    assert sha(REPO / name) == digest
    assert retention['digests'][name.removeprefix('docs/adr/experiments/0445/')] == digest
    assert 'case-00000030' in name or 'case-00000031' in name

profile_settings = {}
for role, case in (('T2', 30), ('T3', 31)):
    ref = d['references'][role]
    case_dir = REPO / f'docs/adr/experiments/0445/campaign/observations/case-{case:08d}'
    assert ref['case'] == case
    assert ref['profile'] == read(case_dir / 'pair/left/profile.json')['profile'] == f'precision-fixed-origin-rkdp87-{role.lower()}-v1'
    context_path = case_dir / 'context.json'
    assert sha(context_path) == ref['original_context_sha256']
    assert exact(read(context_path)['manifest']['sources']) == exact(ref['old_source_pins'])
    trial_path = case_dir / 'pair/trial.json'
    assert sha(trial_path) == 'e8a980c426dc52d546cb2ad65c8777d3a643532020dddd027523a344d9d60f78'
    assert exact(read(trial_path)) == exact(ref['trial'])
    assert set(d['integrator_settings_by_profile_and_logical_arc'][role]) == {'departure-burn', 'day-coast', 'transit-coast'}
    profile_settings[role] = {}
    for index, name, field in ((0, 'departure-burn', 'burn_end7_hex'), (1, 'day-coast', 'day_end7_hex'), (2, 'transit-coast', 'ignition_end7_hex')):
        path = case_dir / f'pair/left/arc-{index}.json.gz'
        arc = read(path)
        record = d['integrator_settings_by_profile_and_logical_arc'][role][name]
        assert set(record) == {'settings', 'settings_float_words', 'sha256', 'source_path'}
        assert record['source_path'] == str(path.relative_to(REPO))
        assert record['sha256'] == sha(path) == d['pins'][record['source_path']]
        assert arc['name'] == name
        assert exact(record['settings']) == exact(arc['settings']), ('settings changed', role, name)
        assert exact(record['settings_float_words']) == exact(words(arc['settings'])), ('settings hex changed', role, name)
        assert arc['complete'] is True and ref[field] == arc['end'] == arc['history'][-1]['vehicle']
        profile_settings[role][name] = {'initial_step_s': arc['settings']['initial_step_s'], 'maximum_step_s': arc['settings']['maximum_step_s']}
    right = read(case_dir / 'pair/right/arc.json.gz')
    assert right['status'] == 'complete' and right['error'] is None
    assert right['entry'] == ref['reverse_entry7_hex']
    assert right['end'] == right['history'][-1]['vehicle'] == ref['reverse_ignition7_hex']

common = d['references']['T2']['reverse_entry7_hex']
assert common == d['references']['T3']['reverse_entry7_hex'] == d['frozen_reverse_oracle']['common_T2_cutoff7_hex']
assert read(REPO / 'docs/adr/experiments/0445/campaign/observations/case-00000031/case.json')['frozen'] == common
assert d['frozen_reverse_oracle']['T3_uses_same_frozen_T2_cutoff7'] is True
assert d['frozen_reverse_oracle']['historical_engine_equality_assumed'] is False
assert d['frozen_reverse_oracle']['fresh_burn_mass_word_parity_required'] is True
assert d['frozen_reverse_oracle']['fresh_ignition_ephemeris_word_parity_required'] is True
assert d['frozen_reverse_oracle']['fresh_reviewed_source_compatibility_required'] is True

plan_path = REPO / d['plan']['path']
assert plan_path.read_bytes() == Path('/private/tmp/e45-static-ignition-plan.json.gz').read_bytes()
assert sha(plan_path) == d['plan']['sha256'] == '1933c97fa912f3f46831abad0c8d7d8de26cd888a133a7f63aa7f40b2e49581d'
raw_plan = gzip.decompress(plan_path.read_bytes())
assert hashlib.sha256(raw_plan).hexdigest() == d['plan']['canonical_uncompressed_sha256'] == 'dbff439062c31509fc693f2377a61b4736448020b18f11efd1382c0d475da8cb'
plan = read(plan_path)
assert len(plan['segments']) == plan['segments_per_complete_profile'] == 4398
assert plan['native_attempts_if_both_profiles_complete'] == 8796
assert exact(plan['trial']) == exact(d['references']['T2']['trial'])
for label, word in zip(('start', 'cutoff', 'day', 'ignition', 'finish'), plan['trial']['epochs']):
    total = Fraction(float.fromhex(word))
    hours = total // 3600
    seconds = total - 3600 * hours
    c = d['native_constructors'][label]
    assert c['full_hours'] == hours
    assert Fraction(c['seconds_rational']) == seconds
    assert Fraction(c['total_rational']) == total
    assert Fraction(float.fromhex(c['seconds_into_hour_hex'])) == seconds
    assert 0 <= seconds < 3600
    even = struct.unpack('>Q', struct.pack('>d', float(seconds)))[0] % 2 == 0
    assert c['remainder_even_significand'] is even
assert d['native_constructors']['ignition']['seconds_into_hour_hex'] == '0x1.1e53b55300000p+9'
assert d['native_constructors']['day']['seconds_into_hour_hex'] == '0x1.2dabd6ab00000p+11'
assert plan['execution_authority'] is plan['physical_validation'] is plan['target_closure'] is False
assert d['execution_authority'] is False and d['implementation_status'] == 'unstarted'
assert d['runtime_changes'] is d['runtime_tests_run'] is False
assert d['native_or_spice_calls'] == d['optimizer_calls'] == d['trajectory_integrations'] == 0
assert d['scientific_imported_modules'] == []
assert exact(d['comparisons']) == exact({'inclusive': True, 'mass_limit_kg': 1e-6, 'not_new_scientific_tolerances': True, 'position_limit_m': 10.0, 'targets': ['all common T2/T3 checkpoints', 'fresh versus archived same-profile day7', 'fresh versus archived same-profile ignition7'], 'velocity_limit_m_s': 0.0001})
assert d['design_time_measurements']['new_state_predictions'] == 0
assert d['design_time_measurements']['direct_hidden_cpp_observation'] is False
assert d['design_time_measurements']['physical_validation'] is d['design_time_measurements']['target_closure'] is False
for path in (ADR, SPEC):
    text = path.read_text()
    assert '(H+1,+0)' in text and '(H,p)' in text
assert not any(k.split('.')[0] in ('space_nav', 'numpy', 'scipy', 'tudatpy', 'spiceypy') for k in sys.modules)
print(json.dumps({'verdict': 'PASS', 'wrapper_sha256': sha(WRAPPER), 'adr_sha256': sha(ADR), 'spec_sha256': sha(SPEC), 'original_inventory_sha256': sha(original_path), 'reference_pins': len(d['pins']), 'integrator_records': 6, 'settings_exact_types_and_binary64_words': True, 'profile_settings': profile_settings, 'plan_sha256': sha(plan_path), 'plan_raw_sha256': hashlib.sha256(raw_plan).hexdigest(), 'segments_per_profile': 4398, 'two_profiles_if_complete': 8796, 'original_review_copies_unchanged': True, 'whole_hour_target_adjacent_hour_explicit': True, 'common_frozen_T2_reverse_entry7': True, 'no_project_or_science_imports': True}, indent=2, sort_keys=True))

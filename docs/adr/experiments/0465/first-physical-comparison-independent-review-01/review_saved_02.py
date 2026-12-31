"""Independent saved-data review; stdlib arithmetic and file reads only."""

import csv
from fractions import Fraction
import hashlib
import json
from math import isclose, isqrt, sqrt
from pathlib import Path

OUT = Path(__file__).parent
PACKET = OUT.parent / 'first-physical-comparison-preregistration-01'
REPO = Path('/Users/agrudin/dev/my/ariadna')
ROOT = REPO / 'docs/adr/experiments'
checks = []


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    checks.append(name)


def read(path):
    return json.loads(Path(path).read_text())


def descriptor(path):
    path = Path(path)
    data = path.read_bytes()
    return {'path': str(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def pin(row):
    p = Path(row['path'])
    check('regular non-symlink ' + str(p), p.is_file() and not p.is_symlink())
    observed = descriptor(p)
    check('byte pin ' + str(p), observed['sha256'] == row['sha256'] and observed['bytes'] == row['bytes'])
    return observed


def fraction(pair):
    return Fraction(int(pair[0]), int(pair[1]))


def word(text):
    return Fraction(float.fromhex(text))


def bounds(q, grid):
    k = isqrt(q.numerator * grid * grid // q.denominator)
    low = Fraction(k, grid)
    return low, low if low * low == q else Fraction(k + 1, grid)


def norm_bounds(vector, grid):
    return bounds(sum((x * x for x in vector), Fraction()), grid)


manifest_pin = descriptor(PACKET / 'manifest.json')
manifest = read(manifest_pin['path'])
packet_pins = [pin(p) for p in manifest['output_pins']]
check('all six packet outputs enumerated', len(packet_pins) == 6)
check('all packet files covered including manifest', {p.name for p in PACKET.iterdir()} == {'manifest.json'} | {Path(x['path']).name for x in packet_pins})
main_pins = [pin(p) for p in manifest['input_pins']]
raw_pins = [pin(p) for p in manifest['original_raw_inputs_rehashed_against_retained_authentication']]
check('17 principal inputs and 18 original authenticated raw operands', len(main_pins) == 17 and len(raw_pins) == 18)
prior_pins = read(ROOT / '0465/pareto-evidence/published-step-independent-check-03/pins.json')['inputs']
check('all 18 raw operands match retained authentication descriptors', [(x['path'], x['sha256'], x['bytes']) for x in raw_pins] == [(x['path'], x['sha256'], x['bytes']) for x in prior_pins])

c = read(PACKET / 'comparison.json')
w = read(PACKET / 'saved-model-words.json')
seed = read(ROOT / '0465/accepted-e47-seed.json')
event0 = read(ROOT / '0463-scoped-response/run/events/event-00000000.json')
original = read(ROOT / '0463-scoped-response/run/events/event-00000001.json')
new = read(ROOT / '0465/proposal.json')
repaired = read(OUT.parent / 'scoped-numerical-ci-integration-01/cold-scoped-proposal-01/proposal/proposal.json')
intent = read(c['immutable_context']['running_full04_intent']['path'])
custody = read(ROOT / '0465/input-custody.json')
prior03 = read(ROOT / '0465/pareto-evidence/published-step-independent-check-03/report.json')
extension = read(ROOT / '0465/pareto-evidence/pareto-frontier-independent-study-01/new-default-independent-extension.json')
proposals = [original, repaired, new]
check('three distinct point identities', [x['point'] for x in c['points']] == ['published-original', 'repaired-legacy-unpublished', 'pareto-current'])
check('published repaired and current offsets distinct', len({tuple(x['offset_hex']) for x in c['points']}) == 3)
check('published repaired and current represented controls distinct', len({tuple(x['represented_controls_and_phase_hex']) for x in c['points']}) == 3)
check('no physical validation asserted', all(x['physical_validation_claim'] is False for x in c['points']))
check('all 57 per-point actual fields null', all(len(x['actual']) == 19 and all(v is None for v in x['actual'].values()) for x in c['points']))
check('future authority entirely null', all(v is None for v in c['future_authority'].values()))
check('P2 actual result null', c['illustrative_P2']['actual_result'] is None)

baseline = c['baseline_accepted']
check('accepted center bound to seed', baseline['center_hex'] == seed['center_hex'])
check('controller radius distinct from measured box', baseline['controller_radius'] == float.fromhex(seed['radius_hex']) == 1.5 and c['model_scope']['local_box_infinity_radius'] == 0.125)
extra_raw = []
for label, key in [('T2', 'baseline'), ('T3', 't3')]:
    b = seed[key]
    expected = {'position_m': b['residual']['position_m'], 'speed_m_s': b['residual']['speed_m_s'], 'cutoff_reserve_kg': b['cutoff_reserve_kg']}
    check(label + ' baseline exact stored seed words', baseline[label] == expected)
    operand = seed['provenance']['observation_inputs'][label]
    observed = descriptor(operand['path'])
    check(label + ' original observation hash', observed['sha256'] == operand['sha256'])
    extra_raw.append(observed)
    raw = read(operand['path'])
    check(label + ' original observation metrics and profile lineage', raw['residual'] == b['residual'] and raw['cutoff_reserve_kg'] == b['cutoff_reserve_kg'] and raw['profile'] == b['profile'])
check('requested pre-step T2 position speed reserve', baseline['T2'] == {'position_m': 8847136868.446993, 'speed_m_s': 15.090393837281411, 'cutoff_reserve_kg': 159.93371319719733})
check('T3 has a distinct baseline and profile', baseline['T3'] != baseline['T2'] and seed['t3']['profile'] != seed['baseline']['profile'])

for key in ['baseline_scaled', 'fine', 'coarse', 'noise', 'scope', 'widths']:
    check('unchanged published model ' + key, seed['model'][key] == event0['model'][key])
check('scope active axes and undefined complement honest', c['model_scope']['active_axes'] == seed['model']['scope']['axes'] == [3, 4, 6] and c['model_scope']['frozen_complement'] == [0, 1, 2, 5] and 'undefined' in c['model_scope']['complement_derivatives'])
check('rank left unmeasured', c['model_scope']['rank'] is None)
check('saved model scope and widths bound', w['scope'] == seed['model']['scope'] and w['widths'] == seed['model']['widths'])
for key in ['fine', 'coarse']:
    check('saved ' + key + ' matrix exact words', w[key + '_gate_matrix_hex'] == [[v.hex() for v in row] for row in seed['model'][key]])
check('saved baseline scaled words', w['baseline_scaled_hex'] == [v.hex() for v in seed['model']['baseline_scaled']])
check('saved physical signed baseline words', w['baseline_signed_SI_hex'] == seed['baseline']['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][:6])
check('saved noise words', w['noise_gate_hex'] == [v.hex() for v in seed['model']['noise']])
check('SI row gates fixed exact binary64 words', [float.fromhex(v) for v in w['SI_row_gates_hex']] == [10.0, 1e-4])
check('noise SI conversion and five noise', c['model_scope']['noise_SI'] == [seed['model']['noise'][i] * [10.0, 1e-4][i] for i in range(2)] and c['model_scope']['five_noise_SI'] == [5 * seed['model']['noise'][i] * [10.0, 1e-4][i] for i in range(2)])

check('seed and proposal custody exact', custody['files']['accepted-e47-seed.json']['sha256'] == c['immutable_context']['seed']['sha256'] and custody['files']['proposal.json']['sha256'] == c['immutable_context']['proposal']['sha256'])
check('current source map matches frozen full04', new['sources'] == intent['sources'] and len(new['sources']) == intent['source_count'] == c['immutable_context']['source_count'] == 184)
check('source digest bound to frozen full04 and custody', c['immutable_context']['source_sha256'] == intent['source_sha256'] == custody['source_digest'] == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de')
check('repaired 183-source identity not current184', len(repaired['sources']) == 183 and repaired['sources'] != new['sources'] and c['points'][1]['source']['source_sha256'] == 'b3e90d2a19c9179734c18caf7e5549e17f4e85d2f55c127ea45d427735243b2e')
check('published event actually refused before correction T2', original['candidate'] is None and original['result']['confirmed'] is False and original['t3'] is None and original['proposal']['action'] == original['transition']['action'] == 'stop' and original['proposal']['admitted'] is False)

grid = int(w['sqrt_interval_grid_denominator'])
base_vector = [word(x) for x in w['baseline_signed_SI_hex']]
gates = [word(x) for x in w['SI_row_gates_hex']]
replays = []
for i, (row, source) in enumerate(zip(c['points'], proposals)):
    proposal = source['proposal']
    name = row['point']
    check(name + ' saved source offset and controls bound', row['offset_hex'] == proposal['offset_hex'] == w['point_offsets_hex'][name] and row['represented_controls_and_phase_hex'] == proposal['domain_margins']['controls_and_phase_hex'])
    z = [word(v) for v in row['offset_hex']]
    check(name + ' active coordinates match saved words', row['active_normalized_coordinates'] == [float(z[j]) for j in [3, 4, 6]])
    check(name + ' frozen complement and measured box', all(z[j] == 0 for j in [0, 1, 2, 5]) and max(abs(x) for x in z) <= Fraction(1, 8))
    cert = proposal['certificate']
    shown = row['certificate']
    gap = fraction(cert['gap_fraction'])
    check(name + ' certificate exact gap and unchanged tolerance', shown['gap_fraction'] == cert['gap_fraction'] and shown['gap'] == cert['gap'] == float(gap) and shown['tolerance'] == cert['tolerance'] == 1e-7 and shown['tolerance_hex'] == cert['tolerance'].hex())
    check(name + ' certificate pass refusal threshold', shown['saved_feasible'] == cert['feasible'] and shown['saved_passed'] == cert['passed'] and shown['exact_gap_threshold_comparison_passed'] == (gap <= Fraction(cert['tolerance'])) and cert['passed'] == (i != 0))
    for level in ['fine', 'coarse']:
        matrix = [[word(v) for v in line] for line in w[level + '_gate_matrix_hex']]
        for block, field in enumerate(['position_gain_m', 'speed_gain_m_s']):
            old_v = base_vector[3 * block:3 * block + 3]
            new_v = [base_vector[j] + gates[block] * sum((matrix[j][k] * z[k] for k in range(7)), Fraction()) for j in range(3 * block, 3 * block + 3)]
            blo, bup = norm_bounds(old_v, grid)
            nlo, nup = norm_bounds(new_v, grid)
            low, high = blo - nup, bup - nlo
            stated = row['independent_SI_replay'][level][field]
            check(name + ' ' + level + ' ' + field + ' exact sqrt enclosure', low == fraction(stated['lower_fraction']) and high == fraction(stated['upper_fraction']) and low == Fraction(stated['lower_decimal']) and high == Fraction(stated['upper_decimal']))
            check(name + ' ' + level + ' ' + field + ' rounded midpoint', stated['midpoint_float'] == float((low + high) / 2))
            receipt = proposal[level + '_reductions'][block] * float(gates[block])
            check(name + ' ' + level + ' ' + field + ' saved receipt conversion', row['saved_receipt_forecast_SI'][level][field] == receipt)
            check(name + ' ' + level + ' ' + field + ' primary forecast basis distinct', row['primary_forecast_SI'][level][field] == (receipt if i == 2 else stated['midpoint_float']))
            replays.append({'point': name, 'level': level, 'quantity': field, 'exact_midpoint_float': stated['midpoint_float'], 'receipt': receipt})

stage_gaps = []
stages = new['proposal']['selection']['stages']
check('all five current stage certificates retained', len(stages) == len(c['new_pareto_all_five_stage_certificates']) == 5)
for stage, shown in zip(stages, c['new_pareto_all_five_stage_certificates']):
    cert = stage['certificate']
    gap = fraction(cert['objective_fraction']) - fraction(cert['lower_bound_fraction'])
    check(shown['stage'] + ' exact objective minus bound gap', gap == fraction(cert['gap_fraction']) == fraction(shown['gap_fraction']) and float(gap) == shown['gap'] == cert['gap'])
    check(shown['stage'] + ' threshold and feasibility labels', gap <= Fraction(1e-7) and cert['passed'] is True and cert['feasible'] is True and shown['exact_gap_threshold_comparison_passed'] is True and shown['stage'] == stage['problem']['kind'])
    stage_gaps.append({'stage': shown['stage'], 'gap': float(gap)})

envelope = new['proposal']['selection']['empirical_box_envelope']
check('whole-box empirical envelope SI rounding', all(isclose(c['empirical_diagnostics']['whole_box_column_envelope_SI'][i], float(fraction(envelope[i]) * gates[i]), rel_tol=0.0, abs_tol=4e-15 if i == 0 else 1e-18) for i in range(2)))
check('diagnostic limits explicit', c['empirical_diagnostics']['physical_error_bound'] is False and c['empirical_diagnostics']['unmeasured_cross_terms'] is True and 'not a physical bound' in c['empirical_diagnostics']['current_proxy_method'])
prior = c['empirical_diagnostics']['recorded_prior_review_proxy']
check('prior proxy source and point not current relabel', prior['source_sha256'] == extension['production_source_sha256'] != c['immutable_context']['source_sha256'] and prior['prior_offset_hex'] == extension['new_selector']['z_hex'] != c['points'][2]['offset_hex'][3:5] + [c['points'][2]['offset_hex'][6]])
check('prior proxy norm values preserved', prior['norms_SI'] == {level: extension['new_selector']['diagonal_even_proxy'][level]['norms_SI'] for level in ['coarse', 'fine']})
proxy_replay = {}
z = [word(v) for v in c['points'][2]['offset_hex']]
for level, width in [('coarse', Fraction(1, 4)), ('fine', Fraction(1, 8))]:
    vectors = seed['model']['diagnostics']['even_response']
    result = []
    for j in range(6):
        value = sum(((word(vectors['left'][str(k)][level]['signed_gate_units_hex'][j]) - word(vectors['right'][str(k)][level]['signed_gate_units_hex'][j])) * (z[k] / width) ** 2 for k in [3, 4, 6]), Fraction())
        result.append(value * gates[j // 3])
    norms = [sqrt(float(sum(v * v for v in result[3 * i:3 * i + 3]))) for i in range(2)]
    check(level + ' diagonal current-offset proxy independently replayed', all(isclose(norms[i], c['empirical_diagnostics']['current_offset_diagonal_even_residual_vector_norm_SI'][level][i], rel_tol=2e-15, abs_tol=2e-14 if i == 0 else 2e-17) for i in range(2)))
    proxy_replay[level] = norms

p2 = next(x for x in prior03['points'] if x['name'] == 'P2')
check('P2 remains historical illustrative forecast', c['illustrative_P2']['fine_position_gain_m'] == p2['levels']['fine']['position_gain_m'] and c['illustrative_P2']['fine_speed_gain_m_s'] == p2['levels']['fine']['speed_gain_m_s'] and p2['certified_production_candidate'] is False)
check('P2 reported ratios retain original comparison', c['illustrative_P2']['fine_position_gain_ratio_to_published_original'] == prior03['comparison']['P2_position_gain_ratio_to_original'] and c['illustrative_P2']['fine_speed_percent_of_published_original'] == prior03['comparison']['P2_speed_gain_fraction_of_original'] * 100)
with (PACKET / 'comparison.csv').open() as stream:
    csv_rows = list(csv.DictReader(stream))
check('CSV exact three identities', [x['point'] for x in csv_rows] == [x['point'] for x in c['points']])
for tab, point in zip(csv_rows, c['points']):
    check(point['point'] + ' CSV actual fields null', all(value == 'null' for key, value in tab.items() if key.startswith('actual_')))
    for level in ['fine', 'coarse']:
        for field in ['position_gain_m', 'speed_gain_m_s']:
            check(point['point'] + ' CSV ' + level + ' ' + field, float(tab[level + '_' + field]) == point['primary_forecast_SI'][level][field])

for row in [manifest_pin] + packet_pins + main_pins + raw_pins + extra_raw:
    observed = descriptor(row['path'])
    check('final unchanged custody ' + row['path'], observed == row)

report = {'schema': 'ariadna-first-physical-comparison-independent-review-v1', 'verdict': 'PASS saved-data preregistration; no physical result or qualification authority', 'packet_manifest': manifest_pin, 'checks': checks, 'check_count': len(checks), 'principal_input_count': len(main_pins), 'authenticated_raw_input_count': len(raw_pins), 'packet_output_count': len(packet_pins), 'baseline': baseline, 'replays': replays, 'stage_gaps': stage_gaps, 'current_offset_proxy_independent_replay': proxy_replay, 'findings': [], 'limits': ['The original published event is a certificate refusal, not an observed physical correction.', 'Current and repaired certificates concern distinct local numerical points. This review rechecks serialized gap arithmetic and source binding, not all original primal/dual proof construction; final-independent-review remains the separately pinned full proof.', 'SI forecasts preserve receipt-versus-stable-replay precision distinctions. The empirical envelope and even-response vector proxies do not bound nonlinear physical error.', 'Source/runtime/full04 bindings are frozen provenance only. No Full04 success/Q/publication/CI/preflight/native or physical authority is inferred.', 'All paths remain original absolute local dependencies; retained data were read, not relocated or rewritten.'], 'activities': {'stdlib_only': True, 'project_imports': 0, 'scientific_api_or_native_dispatches': 0, 'tests': 0, 'claims': 0, 'signals': 0, 'canonical_writes': 0}, 'input_pins': main_pins, 'raw_input_pins': raw_pins, 'additional_baseline_observation_pins': extra_raw, 'packet_output_pins': packet_pins, 'reviewer_source': descriptor(__file__)}
with (OUT / 'report.json').open('x') as stream:
    json.dump(report, stream, sort_keys=True, indent=2)
    stream.write('\n')
print(json.dumps({'verdict': report['verdict'], 'checks': len(checks), 'report': descriptor(OUT / 'report.json')}, sort_keys=True))

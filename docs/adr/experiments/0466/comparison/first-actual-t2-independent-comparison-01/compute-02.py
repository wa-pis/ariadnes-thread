"""Independent saved-data arithmetic only; never imports project or native code."""
import hashlib
import json
import math
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
OUT = Path(__file__).parent
PREREG = WORK / 'first-physical-comparison-preregistration-01'
OBS = Path('/Users/agrudin/ariadna/e47-science-20261230/pareto-01/run/observations/case-00000000')
CHECKS = []
PINS = []
GRID = 10 ** 50


def require(value, message):
    if not value:
        raise ValueError(message)
    CHECKS.append(message)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    require(path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)),
            'regular unsymlinked input: ' + str(path))
    raw = path.read_bytes()
    PINS.append({'path': str(path), 'sha256': sha(raw), 'bytes': len(raw)})
    return json.loads(raw)


def fraction(word):
    return Fraction.from_float(float.fromhex(word))


def dec(value):
    return Decimal(value.numerator) / Decimal(value.denominator)


def number(value):
    return {'decimal': str(value), 'float': float(value)}


def norm_interval(vector):
    square = sum((x*x for x in vector), Fraction())
    floor = math.isqrt(square.numerator * GRID * GRID // square.denominator)
    return Fraction(floor, GRID), Fraction(floor + 1, GRID)


def norm(vector):
    left, right = norm_interval(vector)
    return (dec(left) + dec(right)) / 2


def interval(left, right):
    return {'lower_decimal': str(dec(left)), 'upper_decimal': str(dec(right)),
            'midpoint': number((dec(left) + dec(right)) / 2)}


def gain(before, after):
    a, b = norm_interval(before), norm_interval(after)
    return interval(a[0] - b[1], a[1] - b[0])


def vector_numbers(vector):
    return [number(dec(x)) for x in vector]


with localcontext() as context:
    context.prec = 100
    registration = read(PREREG / 'comparison.json')
    words = read(PREREG / 'saved-model-words.json')
    qualification = read(REPO / 'docs/adr/experiments/0465-qualification.json')
    seed = read(REPO / 'docs/adr/experiments/0465/accepted-e47-seed.json')
    proposal = read(REPO / 'docs/adr/experiments/0465/proposal.json')
    case = read(OBS / 'case.json')
    observation = read(OBS / 'observation.json')
    resources = read(OBS / 'resources.json')
    pins = {item['path']: item for item in PINS}
    point = next(row for row in registration['points'] if row['point'] == 'pareto-current')
    q_pin = pins[str(REPO / 'docs/adr/experiments/0465-qualification.json')]
    seed_pin = pins[str(REPO / qualification['proposal_input']['path'])]
    proposal_pin = pins[str(REPO / qualification['proposal']['path'])]
    require(q_pin['sha256'] == '8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40', 'exact actual Q8f545')
    require(pins[str(OBS / 'observation.json')]['sha256'] == 'e15d5ff1e1883bf3bda9d1cd59e0de05ef4719d69a4927be0252811ee40874cf', 'exact completed immutable T2 marker e15d5ff1')
    for item in (registration['immutable_context']['seed'], words['source_seed']):
        require(item == seed_pin, 'preregistered exact seed descriptor')
    require(seed_pin['sha256'] == qualification['proposal_input']['sha256'] == proposal['input_sha256'], 'Q/proposal bind exact seed')
    require(registration['immutable_context']['proposal'] == proposal_pin == point['proposal_artifact'], 'registration binds exact current proposal descriptor')
    require(proposal_pin['sha256'] == qualification['proposal']['sha256'], 'Q binds exact proposal')
    sources = qualification['inputs']['sources']
    require(len(sources) == 184 and sha(encode(sources)) == registration['immutable_context']['source_sha256']
            == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
            and proposal['sources'] == sources, 'Q/proposal/preregistration exact source184 map (metadata, no source imports)')
    require(seed['center_hex'] == registration['baseline_accepted']['center_hex'], 'exact accepted center')
    require(point['offset_hex'] == words['point_offsets_hex']['pareto-current'] == proposal['proposal']['offset_hex'], 'exact registered normalized point')
    require(case['raw_hex'] == point['represented_controls_and_phase_hex'], 'actual seven raw control/phase words equal registered point')
    require(all(case['raw_hex'][i] == seed['center_hex'][i] for i in (0, 1, 2, 5)), 'frozen complement unchanged')
    require(case['role'] == observation['role'] == 'T2' and case['trial'] == observation['trial'], 'actual case/observation T2 and trial equality')
    require(case['raw_hex'] == case['trial']['controls_hex'] + [case['trial']['phase_hex']], 'actual raw point equals trial words')
    require(case['context_sha256'] == observation['exact_context_sha256'], 'case/observation exact context equality')
    require(observation['status'] == 'complete' and observation['error'] is None, 'T2 observation completed without recorded error')
    resource_binding = {'observation_resource_sha256': observation['resource_sha256'], 'runtime_resources_json_sha256': pins[str(OBS / 'resources.json')]['sha256'], 'equal': observation['resource_sha256'] == pins[str(OBS / 'resources.json')]['sha256'], 'semantic_binding_not_assumed': True}
    require(words['baseline_signed_SI_hex'] == seed['baseline']['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][:6], 'exact baseline signed SI words from seed')
    require(words['baseline_scaled_hex'] == [x.hex() for x in seed['model']['baseline_scaled']], 'saved scaled baseline words agree with seed model')
    for resolution in ('coarse', 'fine'):
        require(words[resolution + '_gate_matrix_hex'] == [[x.hex() for x in row] for row in seed['model'][resolution]], 'exact ' + resolution + ' matrix words from seed')
    require(seed['model']['scope'] == words['scope'] and words['scope']['axes'] == [3, 4, 6], 'actual saved scoped346 model')
    baseline = list(map(fraction, words['baseline_signed_SI_hex']))
    actual = list(map(fraction, observation['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][:6]))
    offset = list(map(fraction, words['point_offsets_hex']['pareto-current']))
    row_gates = list(map(fraction, words['SI_row_gates_hex']))
    blocks = ((0, 3, 'position_m', 'position_gain_m'), (3, 6, 'speed_m_s', 'speed_gain_m_s'))
    actual_norms = [norm(actual[a:b]) for a, b, _, _ in blocks]
    baseline_norms = [norm(baseline[a:b]) for a, b, _, _ in blocks]
    actual_gains = [gain(baseline[a:b], actual[a:b]) for a, b, _, _ in blocks]
    actual_gain_values = [Decimal(x['midpoint']['decimal']) for x in actual_gains]
    results = {}
    for resolution in ('coarse', 'fine'):
        matrix = [[fraction(x) for x in row] for row in words[resolution + '_gate_matrix_hex']]
        changes = [sum((m*z for m, z in zip(row, offset)), Fraction()) * row_gates[i // 3]
                   for i, row in enumerate(matrix)]
        affine = [x+y for x, y in zip(baseline, changes)]
        defect = [x-y for x, y in zip(actual, affine)]
        stable_gains = [gain(baseline[a:b], affine[a:b]) for a, b, _, _ in blocks]
        block_results = {}
        for i, (a, b, norm_name, gain_name) in enumerate(blocks):
            stable = Decimal(stable_gains[i]['midpoint']['decimal'])
            published = point['primary_forecast_SI'][resolution][gain_name]
            receipt = dec(Fraction.from_float(published))
            saved_stable = point['independent_SI_replay'][resolution][gain_name]
            require(Decimal(saved_stable['lower_decimal']) <= stable <= Decimal(saved_stable['upper_decimal']), 'independent stable SI ' + resolution + '/' + gain_name + ' matches preregistered interval')
            require(published == proposal['proposal'][resolution + '_reductions'][i] * float(row_gates[i]), 'primary ' + resolution + '/' + gain_name + ' equals saved gate reduction converted once')
            block_results[norm_name] = {
                'affine_norm': number(norm(affine[a:b])), 'stable_affine_gain': stable_gains[i],
                'primary_receipt_gain': number(receipt),
                'actual_gain_minus_primary_receipt_gain': number(actual_gain_values[i] - receipt),
                'actual_gain_divided_by_primary_receipt_gain': number(actual_gain_values[i] / receipt),
                'actual_gain_minus_stable_affine_gain': number(actual_gain_values[i] - stable),
                'actual_gain_divided_by_stable_affine_gain': number(actual_gain_values[i] / stable),
                'actual_norm_minus_affine_norm': number(actual_norms[i] - norm(affine[a:b])),
                'actual_minus_affine_vector_defect_norm': number(norm(defect[a:b])),
            }
        results[resolution] = {'signed_affine_endpoint_SI': vector_numbers(affine),
                               'actual_minus_affine_vector_SI': vector_numbers(defect),
                               'block_results': block_results}
    actual_reserve = Fraction.from_float(observation['cutoff_reserve_kg'])
    baseline_reserve = Fraction.from_float(seed['baseline']['cutoff_reserve_kg'])
    report = {
        'schema': 'ariadna-independent-provisional-actual-T2-comparison-v1',
        'status': 'PROVISIONAL_T2_ONLY_EVENT_NOT_YET_COMMITTED',
        'method': 'Only listed saved JSON operands and Python stdlib. Every binary64 signed word, matrix, gate and offset lifted exactly to Fraction; exact rational products/sums; independent integer-isqrt norm enclosures on1e50 grid;100-digit Decimal display/ratios. Author compare.py was neither read nor copied.',
        'input_pins': PINS, 'checks': CHECKS, 'point': point['point'],
        'actual_signed_SI': vector_numbers(actual),
        'baseline_norms': [number(x) for x in baseline_norms],
        'actual_norms': [number(x) for x in actual_norms],
        'saved_scalar_norms': {k: observation['residual'][k] for k in ('position_m', 'speed_m_s')},
        'actual_gain_position_m': actual_gains[0], 'actual_gain_speed_m_s': actual_gains[1],
        'resolution_comparisons': results,
        'reserve_and_mass': {
            'observed_cutoff_reserve_kg': observation['cutoff_reserve_kg'],
            'accepted_baseline_cutoff_reserve_kg': seed['baseline']['cutoff_reserve_kg'],
            'actual_minus_baseline_reserve_kg': number(dec(actual_reserve - baseline_reserve)),
            'extra_fuel_consumed_relative_to_baseline_cutoff_kg': number(dec(baseline_reserve - actual_reserve)),
            'actual_minus_analytic_reserve_kg': number(dec(actual_reserve - Fraction.from_float(observation['trial']['analytic_reserve_kg']))),
            'signed_endpoint_mass_residual_kg': number(dec(fraction(observation['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][6]))),
            'observed_absolute_endpoint_mass_residual_kg': observation['residual']['mass_kg'],
            'whole_mission_fuel_change_not_inferred': True,
        },
        'recorded_cost': {'attempted_arcs': observation['attempted_arcs'],
                          'reused_native_arcs': observation['reused_native_arcs'],
                          'forward_source': observation['forward_source'],
                          'native_audit_attempted_arcs': observation['native_audit']['attempted_arcs'],
                          'native_audit_accepted_endpoints': observation['native_audit']['accepted_endpoints'],
                          'resources': resources, 'resource_field_comparison': resource_binding, 'scope': 'one separately recorded completed T2 case resource file only; not worker/preparation/pair totals'},
        'limitations': [
            'T3 is still running according to root; no pair acceptance, committed event, trust-radius/model update, closure or campaign continuation verdict is asserted.',
            'The completed marker hash, exact seven controls, case/observation context and Q/seed/proposal/source-map chain were checked; runtime resources.json is separately pinned. Its SHA differs from observation.resource_sha256, whose semantics are not established by these allowed saved operands. These three actual case files contain no Q/source descriptor, so independently rebuilding their run-level Q/source/context authority requires the later genuine parent receipt; no missing run-level binding was invented.',
            'Source184 equality here is equality of pinned Q/proposal/preregistered source maps, not a new whole source-tree audit.',
            'Empirical column envelopes, diagonal even-response proxies and fine/coarse agreement are diagnostics, not bounds on this physical result or the vector defects.',
            'Fine/coarse refer to model resolutions, not physical T2/T3. Only this T2 baseline is used.',
            'No project/native imports, optimizer, dispatch, integration, tests, claims, live process operations or canonical writes occurred.',
        ],
    }
    path = OUT / 'report.json'
    with path.open('xb') as stream:
        stream.write(encode(report))
    print(json.dumps({'report': {'path': str(path), 'sha256': sha(path.read_bytes())},
                      'checks_count': len(CHECKS),
                      'actual_gains': [x['midpoint'] for x in actual_gains],
                      'fine': results['fine']['block_results'],
                      'coarse': results['coarse']['block_results'],
                      'recorded_cost': report['recorded_cost'],
                      'reserve_change_kg': float(actual_reserve - baseline_reserve)}, sort_keys=True))

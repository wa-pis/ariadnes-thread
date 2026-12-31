"""Read saved E47 operands and independently reconstruct their arithmetic.

No project modules or project helpers are imported or executed. The sole
subprocess interface reads specified Git blobs; all writes are beside this file.
"""
from __future__ import annotations

from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

REPO = Path('/Users/agrudin/dev/my/ariadna')
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
OUT = Path(__file__).resolve().parent
PUBLISHED = 'ea9676c41b8e8c8bee094aca5467e86aaec9e5b4'
REL = Path('docs/adr/experiments/0463-scoped-response')
D = (math.radians(1), math.radians(1), 10., math.radians(1),
     math.radians(1), 10., math.radians(1))
GATES = (10., 1e-4)
PINS = []


def read_json(path, published=False):
    raw = path.read_bytes()
    pin = {'path': str(path), 'bytes': len(raw),
           'sha256': hashlib.sha256(raw).hexdigest()}
    if published:
        rel = str(path.relative_to(REPO))
        blob = subprocess.run(['git', 'show', f'{PUBLISHED}:{rel}'],
                              cwd=REPO, check=True, capture_output=True).stdout
        pin['published_blob_sha256'] = hashlib.sha256(blob).hexdigest()
        pin['matches_published_blob'] = raw == blob
        assert raw == blob, rel
    PINS.append(pin)
    return json.loads(raw)


def decode(words):
    return tuple(float.fromhex(x) for x in words)


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b))


def affine(rows, base, z):
    return tuple(b + dot(row, z) for row, b in zip(rows, base))


def quadratic_float(rows, base, z):
    r = affine(rows, base, z)
    return dot(r, r)/2, tuple(math.fsum(row[j]*v for row, v in zip(rows, r))
                             for j in range(7))


def quadratic_exact(rows, base, z):
    a = [list(map(F, row)) for row in rows]
    r = [F(b)+sum((v*x for v, x in zip(row, z)), F())
         for row, b in zip(a, base)]
    return (sum((v*v for v in r), F())/2,
            [sum((row[j]*v for row, v in zip(a, r)), F()) for j in range(7)])


def sqrt_bracket(square):
    """Rationally verify enclosing binary64 bounds around a norm."""
    guess = math.sqrt(float(square))
    lo, hi = guess, guess
    while F(lo)**2 > square:
        lo = math.nextafter(lo, -math.inf)
    while F(hi)**2 < square:
        hi = math.nextafter(hi, math.inf)
    assert F(lo)**2 <= square <= F(hi)**2
    return lo, hi


def domain_rows(center, epochs, mass0, dry, rate):
    rows, limits = [], []
    def add(row, limit):
        scale = max(1., abs(limit), *(abs(x) for x in row))
        rows.append(tuple(x/scale for x in row))
        limits.append(limit/scale)
    for axis in (1, 4):
        for sign in (-1., 1.):
            add(tuple(sign*D[axis] if j == axis else 0. for j in range(7)),
                math.pi/2-sign*center[axis])
    for axis, span in ((2, F(epochs[2])-F(epochs[0])),
                       (5, F(epochs[4])-F(epochs[2]))):
        add(tuple(-D[axis] if j == axis else 0. for j in range(7)), center[axis])
        add(tuple(D[axis] if j == axis else 0. for j in range(7)),
            float(span-F(center[axis])))
    add(tuple(rate*D[j] if j in (2, 5) else 0. for j in range(7)),
        float(F(mass0)-F(dry)-F(rate)*(F(center[2])+F(center[5]))))
    for axis in range(7):
        for sign in (1., -1.):
            rows.append(tuple(sign if j == axis else 0. for j in range(7)))
            limits.append(.125)
    return rows, limits


def stencil_check(model):
    inputs = model['inputs']
    rows, offsets = inputs['rows'], inputs['represented_offsets']
    all_match = True
    measured = {}
    for level, name in enumerate(('coarse', 'fine')):
        sides = {}
        for side in ('left', 'right'):
            matrix = [[0.]*7 for _ in range(6)]
            for k, axis in enumerate((3, 4, 6)):
                plus = 1+4*k+2*level
                states_p = decode(rows[plus][side+'_state_hex'])
                states_m = decode(rows[plus+1][side+'_state_hex'])
                span = offsets[plus][axis]-offsets[plus+1][axis]
                for i in range(6):
                    matrix[i][axis] = ((states_p[i]-states_m[i])/GATES[i//3])/span
            sides[side] = matrix
        joined = [[a-b for a, b in zip(l, r)]
                  for l, r in zip(sides['left'], sides['right'])]
        all_match &= joined == model[name]
        measured[name] = joined
    residual = decode(rows[0]['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'])
    scaled = [v/GATES[i//3] for i, v in enumerate(residual[:6])]
    return {'row_count': len(rows), 'matrix_words_match_saved': all_match,
            'baseline_scaled_matches_saved': scaled == model['baseline_scaled'],
            'fine_matrix': measured['fine'], 'coarse_matrix': measured['coarse']}


def proposal_check(model, prop, center, epochs, mass0, dry, rate):
    z = decode(prop['offset_hex'])
    q = tuple(map(F, z))
    base = tuple(model['baseline_scaled'])
    initial = tuple(math.hypot(*base[3*i:3*i+3]) for i in range(2))
    scales = tuple(max(1., v) for v in initial)
    caps = tuple(max(1., initial[i]-max(5*model['noise'][i], 4096*math.ulp(initial[i])))
                 for i in range(2))
    objective_rows = [tuple(v/scales[i//3] for v in row)
                      for i, row in enumerate(model['fine'])]
    objective_base = [v/scales[i//3] for i, v in enumerate(base)]
    objective, gradient = quadratic_exact(objective_rows, objective_base, q)
    ffloat, gfloat = quadratic_float(objective_rows, objective_base, z)
    rows, limits = domain_rows(center, epochs, mass0, dry, rate)
    exact_values = [sum((F(a)*x for a, x in zip(row, q)), F())-F(b)
                    for row, b in zip(rows, limits)]
    exact_gradients = [tuple(map(F, row)) for row in rows]
    float_values = [dot(row, z)-b for row, b in zip(rows, limits)]
    float_gradients = list(rows)
    predictions = []
    for level in ('fine', 'coarse'):
        original_r = affine(model[level], base, z)
        for block in range(2):
            idx = range(3*block, 3*block+3)
            a = [tuple(v/scales[block] for v in model[level][i]) for i in idx]
            b = [base[i]/scales[block] for i in idx]
            v, g = quadratic_exact(a, b, q)
            exact_values.append(v-F(caps[block]/scales[block])**2/2)
            exact_gradients.append(g)
            vf, gf = quadratic_float(a, b, z)
            capf = caps[block]/scales[block]
            float_values.append(vf-capf*capf/2)
            float_gradients.append(gf)
            norm = math.hypot(*original_r[3*block:3*block+3])
            reduction = initial[block]-norm
            exact_residual = [F(base[i])+sum((F(a)*x for a, x in
                              zip(model[level][i], q)), F()) for i in idx]
            bracket = sqrt_bracket(sum((v*v for v in exact_residual), F()))
            gain_low = float((F(initial[block])-F(bracket[1]))*F(GATES[block]))
            predictions.append({'level': level, 'block': block,
                'gate_unit': '10 m' if block == 0 else '0.0001 m/s',
                'reported_norm_matches_float': norm == prop[level+'_norms'][block],
                'reported_reduction_matches_float': reduction == prop[level+'_reductions'][block],
                'gate_normalized_norm': norm,
                'reported_gain_physical_units': reduction*GATES[block],
                'exact_unrounded_affine_norm_bracket_gate_units': list(bracket),
                'gain_lower_bound_relative_to_saved_initial_norm_physical_units': gain_low,
                'five_noise_physical_units': 5*model['noise'][block]*GATES[block],
                'fine_gain_above_five_noise_physical_units':
                    reduction*GATES[block]-5*model['noise'][block]*GATES[block],
                'exact_original_affine_cap_feasible':
                    sum((v*v for v in exact_residual), F()) <= F(caps[block])**2})
    dual = tuple(map(F, decode(prop['dual_multipliers_hex'])))
    stationarity = [gradient[j]+sum((v*g[j] for v, g in zip(dual, exact_gradients)), F())
                    for j in range(7)]
    complementarity = [-v*g for v, g in zip(dual, exact_values)]
    widths = [F(.125) if j in (3, 4, 6) else F() for j in range(7)]
    support = sum((w*abs(s)+s*x for w, s, x in zip(widths, stationarity, q)), F())
    gap = sum(complementarity, F())+support
    lower = objective-gap
    feasible = all(v <= 0 for v in exact_values) and all(abs(x) <= w for x, w in zip(q, widths))
    cert = prop['certificate']
    checks = {
        'scope_axes_and_cap_match': prop['response_scope'] == model['scope'],
        'global_radius_unchanged': prop['radius'] == 1.5,
        'inactive_offset_words_exact_zero': all(z[j] == 0 for j in (0, 1, 2, 5)),
        'caps_match': list(caps) == prop['constraint_operands']['caps_gate_units'],
        'initial_norms_match': list(initial) == prop['initial_norms'],
        'objective_float_arithmetic_matches': ffloat.hex() == prop['arithmetic']['objective_hex'],
        'gradient_float_arithmetic_matches': [v.hex() for v in gfloat] == prop['arithmetic']['gradient_hex'],
        'constraints_float_arithmetic_match': [v.hex() for v in float_values] == prop['arithmetic']['constraints_hex'],
        'constraint_gradients_float_arithmetic_match': [[v.hex() for v in row] for row in float_gradients]
            == prop['arithmetic']['constraint_gradients_hex'],
        'objective_exact_rounding_matches': float(objective) == cert['objective'],
        'gap_fraction_matches': [str(gap.numerator), str(gap.denominator)] == cert['gap_fraction'],
        'gap_rounding_matches': float(gap) == cert['gap'],
        'lower_bound_rounding_matches': float(lower) == cert['lower_bound'],
        'exact_feasibility_matches': feasible == cert['feasible'],
        'all_dual_nonnegative': all(v >= 0 for v in dual),
        'stationarity_matches': float(max(map(abs, stationarity))) == cert['stationarity_inf'],
        'complementarity_matches': float(max(map(abs, complementarity))) == cert['complementarity_inf'],
        'certificate_pass_matches': (feasible and 0 <= gap <= F(1e-7)*max(F(1), abs(objective))) == cert['passed'],
        'all_prediction_float_words_match': all(x['reported_norm_matches_float'] and
                 x['reported_reduction_matches_float'] for x in predictions),
    }
    transform = [[float.fromhex(v) for v in row] for row in prop['coordinate_transform_hex']]
    raw = prop['solver_returns'][-1]
    raw_z = decode(raw['coordinate_hex'])
    checks['raw_solver_point_maps_to_selected_offset'] = [dot(row, raw_z) for row in transform] == list(z)
    controls = tuple(c if x == 0 else c+d*x for c, d, x in zip(center, D, z))
    represented_epochs = (epochs[0], epochs[0]+controls[2], epochs[2],
                          epochs[4]-controls[5], epochs[4])
    analytic_reserve = F(mass0)-F(dry)-F(rate)*(F(controls[2])+F(controls[5]))
    represented_reserve = F(mass0)-F(dry)-F(rate)*(F(represented_epochs[1])-F(epochs[0])
                          +F(epochs[4])-F(represented_epochs[3]))
    checks['represented_controls_match'] = [x.hex() for x in controls] == prop['domain_margins']['controls_and_phase_hex']
    checks['analytic_reserve_matches'] = float(analytic_reserve) == prop['domain_margins']['analytic_reserve_kg']
    checks['represented_reserve_matches'] = float(represented_reserve) == prop['domain_margins']['represented_reserve_kg']
    return {'checks': checks, 'all_checks_passed': all(checks.values()),
        'point_scope': prop['point_scope'], 'classification': prop['classification'],
        'admitted': prop['admitted'], 'action': prop['action'], 'reason': prop['reason'],
        'offset_hex': prop['offset_hex'], 'offset_normalized': list(z),
        'raw_solver_coordinate_hex': raw['coordinate_hex'],
        'objective': float(objective), 'lower_bound': float(lower), 'gap': float(gap),
        'tolerance': cert['tolerance'], 'certificate_passed': cert['passed'],
        'complementarity_sum': float(sum(complementarity, F())),
        'box_support_stationarity_term': float(support),
        'nonzero_dual_rows': [{'index': i, 'multiplier': float(v),
            'exact_constraint_as_float': float(exact_values[i]),
            'minus_lambda_g': float(complementarity[i])} for i, v in enumerate(dual) if v],
        'forecasts': predictions}


def main():
    counter = read_json(REPO/REL/'reviews/actual-scoped-response-independent-review-01/countersign.json', True)
    initial = read_json(REPO/REL/'run/initial.json', True)
    event0 = read_json(REPO/REL/'run/events/event-00000000.json', True)
    event1 = read_json(REPO/REL/'run/events/event-00000001.json', True)
    base = read_json(REPO/REL/'run/base.json', True)
    model, prop = event0['model'], event1['proposal']
    center = decode(initial['center_hex'])
    epochs = decode(prop['domain_margins']['epochs_tdb_s_hex'])
    mass0 = float.fromhex(base['seed']['initial_mass_kg_hex'])
    dry = float.fromhex(base['seed']['dry_mass_kg_hex'])
    rate = float.fromhex(base['mass_rate'])
    stencil = stencil_check(model)
    published = proposal_check(model, prop, center, epochs, mass0, dry, rate)
    cold = WORK/'scoped-numerical-ci-integration-01/cold-scoped-proposal-01'
    cold_result = read_json(cold/'result.json')
    new_packet = read_json(cold/'proposal/proposal.json')
    new_seed = read_json(Path(cold_result['input_path']))
    prior_review = read_json(WORK/'ci755-independent-oracle-01/actual-proposal-independent-06.json')
    new = proposal_check(new_seed['model'], new_packet['proposal'], center, epochs, mass0, dry, rate)
    operative_state = dict(initial, model=model)
    operative_digest = hashlib.sha256((json.dumps(operative_state, indent=2,
                                     sort_keys=True)+'\n').encode()).hexdigest()
    prior_pin_map = {x['path']: x['sha256'] for x in prior_review['inputs']}
    checked_new_paths = [cold/'result.json', cold/'proposal/proposal.json',
                         Path(cold_result['input_path'])]
    bind = {
        'event0_binds_initial_sha256': event0['state_sha256'] == hashlib.sha256((REPO/REL/'run/initial.json').read_bytes()).hexdigest(),
        'countersign_event1_byte_digest_matches': counter['input_files'][counter['run_root']+'/events/event-00000001.json']['sha256']
            == hashlib.sha256((REPO/REL/'run/events/event-00000001.json').read_bytes()).hexdigest(),
        'countersign_initial_byte_digest_matches': counter['input_files'][counter['run_root']+'/initial.json']['sha256']
            == hashlib.sha256((REPO/REL/'run/initial.json').read_bytes()).hexdigest(),
        'initial_model_is_not_admitted': initial['model']['admitted'] is False,
        'event0_model_is_admitted': model['admitted'] is True,
        'event1_state_digest_binds_initial_with_event0_model': event1['state_sha256'] == operative_digest,
        'published_candidate_is_none': event1['candidate'] is None,
        'published_confirmed_is_false': event1['result']['confirmed'] is False,
        'published_t3_is_none': event1['t3'] is None,
        'new_model_matches_published_operative_model': new_seed['model'] == model,
        'new_center_matches_published': new_seed['center_hex'] == initial['center_hex'],
        'new_radius_matches_published': new_seed['radius_hex'] == initial['radius_hex'],
        'new_no_physical_integrations_or_claims': cold_result['physical_integrations'] == 0 and cold_result['claims_consumed'] == 0,
        'new_source_digest_is_distinct_b3e': cold_result['source_digest'] == 'b3e90d2a19c9179734c18caf7e5549e17f4e85d2f55c127ea45d427735243b2e',
        'new_prior_review_gap_matches': prior_review['exact_certificate']['gap'] == new['gap'],
        'new_inputs_match_prior_independent_review_hashes': all(
            hashlib.sha256(p.read_bytes()).hexdigest() == prior_pin_map[str(p)]
            for p in checked_new_paths),
    }
    report = {'schema': 'ariadna-independent-published-scoped-step-check-v1',
        'reviewer': '/root/published_step_check_v2', 'prior_authorship': 'None of the source, original reviews, or proposal artifacts.',
        'reviewed_at_utc': datetime.now(timezone.utc).isoformat(),
        'published_commit': PUBLISHED,
        'method': 'Stdlib byte hashes and read-only git show; independently derived float affine/normalized quadratic arithmetic and exact Fraction supporting-hyperplane bound. No project imports, helpers, tests, native calls, optimizer, physical integrations, or canonical writes.',
        'input_binding_checks': bind,
        'stencil': stencil,
        'baseline': {'position_m': counter['baseline']['position_m'],
            'speed_m_s': counter['baseline']['speed_m_s'],
            'accepted_physical_cutoff_reserve_kg': new_seed['baseline']['cutoff_reserve_kg'],
            'global_radius': 1.5, 'local_cap': .125, 'active_axes': [3,4,6]},
        'published_proposal': published, 'new_unpublished_proposal': new,
        'all_checks_passed': all(bind.values()) and stencil['matrix_words_match_saved']
            and stencil['baseline_scaled_matches_saved'] and published['all_checks_passed'] and new['all_checks_passed'],
        'limits': [
            'The latest user message was truncated; no missing claim, requirement, or changed step-selection method is inferred.',
            'The published solver point is feasible but uncertified; its successful raw optimizer status never made it an admitted correction.',
            'The new proposal uses unpublished changed runtime source despite its JSON head field retaining the published checkpoint hash; it is not the original published proposal.',
            'Forecasts concern the saved local affine model. Five-noise and column envelopes are empirical screens, not physical accuracy or curvature bounds.',
            'A certified restricted local numerical point does not show full-seven-control optimality, physical rank, measured trajectory progress, or mission closure.',
            'Full source/native Q, hosted CI, successor preflight and a new correction are outside this saved-data check.']}
    (OUT/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    pins = {'driver_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'python': sys.version, 'inputs': PINS}
    (OUT/'pins.json').write_text(json.dumps(pins, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'all_checks_passed': report['all_checks_passed'],
          'binding_failures': [k for k,v in bind.items() if not v],
          'published_failures': [k for k,v in published['checks'].items() if not v],
          'new_failures': [k for k,v in new['checks'].items() if not v],
          'published_gap': published['gap'], 'new_gap': new['gap']}, indent=2))


if __name__ == '__main__':
    main()

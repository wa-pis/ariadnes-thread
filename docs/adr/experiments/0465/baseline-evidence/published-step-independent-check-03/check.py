"""Independent saved-observation E47 tradeoff and exact affine bound review.

Only external artifacts are written. SciPy is used to discover numerical
witnesses; exact rational support inequalities provide the upper bounds.
No Ariadna module or helper is imported, and no native operation is invoked.
"""
from __future__ import annotations

from datetime import datetime, timezone
from fractions import Fraction as F
from math import isqrt
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
import scipy
from scipy.optimize import minimize

REPO = Path('/Users/agrudin/dev/my/ariadna')
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
OUT = Path(__file__).resolve().parent
PUBLISHED = 'ea9676c41b8e8c8bee094aca5467e86aaec9e5b4'
REL = Path('docs/adr/experiments/0463-scoped-response')
AXES = (3, 4, 6)
GATES = (10., 1e-4)
ANGLE = math.radians(1.)
D = (ANGLE, ANGLE, 10., ANGLE, ANGLE, 10., ANGLE)
POINTS = {'P1': ('0.0327', '-0.0322', '-0.0265'),
          'P2': ('0.0472', '-0.0321', '-0.0348'),
          'P3': ('0.0761', '-0.0319', '-0.0514'),
          'P4': ('0.1051', '-0.0317', '-0.0680'),
          'P5': ('0.1250', '-0.0269', '-0.0812')}
PINS = []


def read(path, published=False, expected=None):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    pin = {'path': str(path), 'bytes': len(data), 'sha256': digest}
    if expected is not None:
        assert digest == expected, str(path)
        pin['matches_original_saved_digest'] = True
    if published:
        blob = subprocess.run(['git', 'show', f'{PUBLISHED}:{path.relative_to(REPO)}'],
                              cwd=REPO, capture_output=True, check=True).stdout
        assert data == blob, str(path)
        pin['matches_published_blob'] = True
    PINS.append(pin)
    return json.loads(data)


def decode(words):
    return tuple(float.fromhex(x) for x in words)


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b))


def fdot(a, b):
    return sum((x*y for x, y in zip(a, b)), F())


def sqrt_interval(square, digits=40):
    """Exact decimal-grid enclosure; no floating square root is trusted."""
    grid = 10**digits
    n = isqrt(square.numerator*grid*grid//square.denominator)
    lo, hi = F(n, grid), F(n+1, grid)
    assert lo*lo <= square <= hi*hi
    return lo, hi


def frac(word):
    return [str(word.numerator), str(word.denominator)]


def decimal_up(value, digits=9):
    grid = 10**digits
    n = -((-value.numerator*grid)//value.denominator)
    sign = '-' if n < 0 else ''
    n = abs(n)
    return f'{sign}{n//grid}.{n%grid:0{digits}d}'


def exact_gain(base, matrix, z):
    changed = [b+fdot(row, z) for b, row in zip(base, matrix)]
    old = sqrt_interval(fdot(base, base))
    new = sqrt_interval(fdot(changed, changed))
    return (old[0]-new[1], old[1]-new[0]), changed


def decimal_down(value, digits=9):
    grid = 10**digits
    n = value.numerator*grid//value.denominator
    sign = '-' if n < 0 else ''
    n = abs(n)
    return f'{sign}{n//grid}.{n%grid:0{digits}d}'


def float_gain(base, matrix, z):
    delta = [dot(row, z) for row in matrix]
    changed = [b+d for b, d in zip(base, delta)]
    norm = math.hypot(*changed)
    # Stable norm difference avoids cancellation of billion-metre terms.
    gain = (-2*dot(base, delta)-dot(delta, delta))/(math.hypot(*base)+norm)
    gradient = [-math.fsum(matrix[i][j]*changed[i] for i in range(3))/norm for j in range(3)]
    return gain, np.array(gradient)


def reconstruct(model, counter):
    rows = model['inputs']['rows']
    offsets = model['inputs']['represented_offsets']
    observations = []
    for i in range(12):
        p = Path(counter['run_root'])/f'observations/case-{i:08d}/observation.json'
        o = read(p, expected=counter['input_files'][str(p)]['sha256'])
        extracted = {k: o[k] for k in ('left_state_hex', 'right_state_hex', 'residual')}
        assert extracted == rows[i+1]
        states = [decode(o[k+'_state_hex']) for k in ('left', 'right')]
        residual = tuple(a-b for a, b in zip(*states))
        assert [v.hex() for v in residual] == o['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex']
        assert math.hypot(*residual[:3]) == o['residual']['position_m']
        assert math.hypot(*residual[3:6]) == o['residual']['speed_m_s']
        observations.append({'case': i, 'bytes_authenticated': True, 'signed_residual_matches': True})
    original = Path('/Users/agrudin/ariadna/e47-science-20261230/first-01/run/observations/case-00000000/observation.json')
    original_digest = model['inputs']['provenance']['evidence'][str(original)]
    baseline = read(original, expected=original_digest)
    assert {k: baseline[k] for k in ('left_state_hex', 'right_state_hex', 'residual')} == rows[0]
    rebuilt = {}
    direct_si = {}
    endpoints = {}
    for level, name in enumerate(('coarse', 'fine')):
        sides, direct = {}, {}
        for side in ('left', 'right'):
            matrix = [[0.]*7 for _ in range(6)]
            si = [[0.]*3 for _ in range(6)]
            for k, axis in enumerate(AXES):
                plus = 1+4*k+2*level
                p = decode(rows[plus][side+'_state_hex'])
                m = decode(rows[plus+1][side+'_state_hex'])
                span = offsets[plus][axis]-offsets[plus+1][axis]
                for i in range(6):
                    matrix[i][axis] = ((p[i]-m[i])/GATES[i//3])/span
                    si[i][k] = (p[i]-m[i])/span
            sides[side], direct[side] = matrix, si
        rebuilt[name] = [[a-b for a, b in zip(l, r)] for l, r in zip(sides['left'], sides['right'])]
        direct_si[name] = [[a-b for a, b in zip(l, r)] for l, r in zip(direct['left'], direct['right'])]
        endpoints[name] = sides
        assert rebuilt[name] == model[name]
    max_si_rounding = max(abs(model[name][i][axis]*GATES[i//3]-direct_si[name][i][k])
        for name in ('fine', 'coarse') for i in range(6) for k, axis in enumerate(AXES))
    uncertainty_match = True
    for side in ('left','right'):
        for k, axis in enumerate(AXES):
            half_span = (offsets[3+4*k][axis]-offsets[4+4*k][axis])/2
            for block in range(2):
                fine = [endpoints['fine'][side][i][axis] for i in range(3*block,3*block+3)]
                coarse = [endpoints['coarse'][side][i][axis] for i in range(3*block,3*block+3)]
                allowance = (math.sqrt(2)*model['reference']['endpoint_noise'][side][block]/half_span
                             +4096*math.ulp(max(1.,*(abs(v) for v in fine+coarse))))
                bound = math.hypot(*(a-b for a,b in zip(fine,coarse)))+allowance
                uncertainty_match &= bound == model['reference']['column_uncertainty'][side][axis][block]
    assert uncertainty_match
    return {'authenticated_new_observations': observations, 'authenticated_baseline': True,
            'fine_and_coarse_words_reconstructed_exactly': True,
            'sign': 'Jleft - Jright; positive norm reduction means improvement',
            'SI_conversion': 'position rows times 10 m; velocity rows times binary64 1e-4 m/s, once',
            'max_absolute_direct_SI_vs_gate_conversion_rounding': max_si_rounding,
            'column_uncertainty_reconstructed_exactly': uncertainty_match,
            'direct_SI_derivatives': direct_si,
            'unmeasured_complement': 'undefined physically; held fixed, not inferred zero'}


def uncertainty(model, z):
    envelope = [0., 0.]
    # Only right endpoint has measured dependence on the selected arrival axes.
    for k, axis in enumerate(AXES):
        for block in range(2):
            envelope[block] += model['reference']['column_uncertainty']['right'][axis][block]*abs(z[k])
    return {'column_envelope_gate_units': envelope,
            'column_envelope_SI': [envelope[i]*GATES[i] for i in range(2)],
            'closed_block_screen_passed': True,
            'closed_block_screen_has_active_rows': False,
            'formal_physical_or_curvature_bound': False}


def even_proxy(model, z):
    inputs = model['inputs']
    rows, offsets = inputs['rows'], inputs['represented_offsets']
    residuals = [decode(row['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'])[:6] for row in rows]
    result = {}
    for level, name in enumerate(('coarse', 'fine')):
        correction = [0.]*6
        for k, axis in enumerate(AXES):
            plus = 1+4*k+2*level
            h = (offsets[plus][axis]-offsets[plus+1][axis])/2
            for i in range(6):
                even = math.fsum((residuals[plus][i]/2, residuals[plus+1][i]/2, -residuals[0][i]))
                correction[i] += even*(z[k]/h)**2
        result[name] = {'diagonal_even_response_correction_SI': correction,
                        'norms_SI': [math.hypot(*correction[:3]), math.hypot(*correction[3:])],
                        'unmeasured_cross_terms': True, 'rigorous_error_bound': False}
    return result


def evaluate_point(name, z, model, data, center, epochs, mass0, dry, rate):
    fz = list(map(F, z))
    zfull = [0.]*7
    for axis, value in zip(AXES, z):
        zfull[axis] = value
    controls = [c if x == 0 else c+d*x for c, d, x in zip(center, D, zfull)]
    represented_offset = [(x-c)/d for x,c,d in zip(controls,center,D)]
    times = [epochs[0], epochs[0]+controls[2], epochs[2], epochs[4]-controls[5], epochs[4]]
    analytic = F(mass0)-F(dry)-F(rate)*(F(controls[2])+F(controls[5]))
    represented = F(mass0)-F(dry)-F(rate)*(F(times[1])-F(times[0])+F(times[4])-F(times[3]))
    levels = {}
    for level in ('fine', 'coarse'):
        gains = []
        residuals = []
        intervals = []
        for block in range(2):
            interval, residual = exact_gain(data['base'][block], data['matrices'][level][block], fz)
            gains.append(float((interval[0]+interval[1])/2))
            residuals += residual
            intervals.append([decimal_down(interval[0], 18), decimal_up(interval[1], 18)])
        levels[level] = {'position_gain_m': gains[0], 'speed_gain_m_s': gains[1],
                         'exact_gain_enclosure_decimal_endpoints': intervals,
                         'position_progress_gate_passed': gains[0] > (5*model['noise'][0]*10 if level == 'fine' else 0),
                         'velocity_progress_gate_passed': gains[1] > (5*model['noise'][1]*1e-4 if level == 'fine' else 0),
                         'strong_original_five_noise_caps_both_blocks_passed':
                            gains[0] > 5*model['noise'][0]*10 and gains[1] > 5*model['noise'][1]*1e-4}
    fine = levels['fine']
    P, V = [math.hypot(*map(float, b)) for b in data['base']]
    objective = .5*((1-fine['position_gain_m']/P)**2+(1-fine['speed_gain_m_s']/V)**2)
    uncertainty_result = uncertainty(model, z)
    epochs_unchanged = all(a.hex() == b.hex() for a,b in zip(times, epochs))
    checks = {'within_local_box': all(abs(F(v)) <= F(.125) for v in z),
              'represented_within_local_box': all(abs(F(v)) <= F(.125) for v in represented_offset),
              'inactive_controls_words_fixed': all(controls[j].hex() == center[j].hex() for j in (0,1,2,5)),
              'epochs_words_unchanged': epochs_unchanged,
              'epoch_order': all(a < b for a,b in zip(times[:-1],times[1:])),
              'elevations_feasible': all(abs(controls[j]) <= math.pi/2 for j in (1,4)),
              'durations_positive': all(controls[j] > 0 for j in (2,5)),
              'analytic_fuel_positive': analytic > 0, 'represented_fuel_positive': represented > 0,
              'both_level_both_original_prediction_gates': all(
                  x['position_progress_gate_passed'] and x['velocity_progress_gate_passed'] and
                  x['strong_original_five_noise_caps_both_blocks_passed'] for x in levels.values()),
              'existing_uncertainty_screen_passed': uncertainty_result['closed_block_screen_passed']}
    return {'name': name, 'z': z, 'z_hex': [v.hex() for v in z],
        'levels': levels, 'checks': checks, 'all_domain_and_gate_checks_passed': all(checks.values()),
        'represented_controls_hex': [v.hex() for v in controls],
        'represented_normalized_offsets': represented_offset,
        'max_nominal_to_represented_offset_difference': max(abs(a-b) for a,b in zip(represented_offset,zfull)),
        'represented_epochs_tdb_s_hex': [v.hex() for v in times],
        'time_margins_s': [b-a for a,b in zip(times[:-1], times[1:])],
        'elevation_margins_rad': [math.pi/2-abs(controls[j]) for j in (1,4)],
        'analytic_reserve_kg': float(analytic), 'represented_reserve_kg': float(represented),
        'joint_normalized_fine_objective': objective,
        'uncertainty_screen': uncertainty_result, 'diagonal_even_proxy': even_proxy(model,z),
        'fine_coarse_gain_disagreement_SI': [abs(levels['fine'][k]-levels['coarse'][k])
                   for k in ('position_gain_m','speed_gain_m_s')],
        'certified_production_candidate': False, 'physical_validation': False}


def solve_endpoints(data, model):
    bases = [list(map(float, b)) for b in data['base']]
    matrices = {k: [[[float(v) for v in row] for row in block] for block in blocks]
                for k, blocks in data['matrices'].items()}
    def gain(level, block, z):
        return float_gain(bases[block], matrices[level][block], z)
    starts = [np.zeros(3), np.array([.125,-.00396519,-.08986387]),
              np.array([.023378418028673655,-.032235944663509784,-.021143743645672456]),
              np.array([.125,-.0269,-.0812])]
    solves = {}
    for name, levels, speed_floor in [('fine-no-speed',('fine',),None),
         ('coarse-no-speed',('coarse',),None), ('fine-speed-nonworsening',('fine',),0.),
         ('coarse-speed-nonworsening',('coarse',),0.),
         ('joint-speed-nonworsening',('fine','coarse'),0.),
         ('joint-original-noise-progress',('fine','coarse'),5*model['noise'][1]*1e-4)]:
        def fun(x): return -x[3]
        def jac(x): return np.array([0.,0.,0.,-1.])
        def cons(x):
            out = [gain(level,0,x[:3])[0]/10000-x[3] for level in levels]
            if speed_floor is not None: out += [gain(level,1,x[:3])[0]-speed_floor for level in levels]
            return np.array(out)
        def cjac(x):
            out = [np.r_[gain(level,0,x[:3])[1]/10000,-1.] for level in levels]
            if speed_floor is not None: out += [np.r_[gain(level,1,x[:3])[1],0.] for level in levels]
            return np.array(out)
        attempts = []
        for start in starts:
            x0 = np.r_[start, min(gain(level,0,start)[0] for level in levels)/10000]
            answer = minimize(fun, x0, jac=jac, method='SLSQP', bounds=[(-.125,.125)]*3+[(None,None)],
                constraints={'type':'ineq','fun':cons,'jac':cjac}, options={'ftol':1e-13,'maxiter':1000})
            attempts.append({'success': bool(answer.success), 'status': int(answer.status),
                'message': answer.message, 'nit': int(answer.nit), 'nfev': int(answer.nfev),
                'z': answer.x[:3].tolist(), 't_m': float(answer.x[3]*10000),
                'minimum_solver_constraint': float(min(cons(answer.x)))})
        suitable = [x for x in attempts if x['minimum_solver_constraint'] >= -1e-9]
        assert suitable, name
        best = max(suitable, key=lambda x: x['t_m'])
        z = np.array(best['z'])*(1-1e-9) if speed_floor is not None else np.array(best['z'])
        # This saved point is verified exactly below; solver status is not proof.
        exact = {}
        exact_intervals = {}
        position_lower_bounds = []
        exact_speed_feasible = True
        for level in levels:
            exact[level] = {}
            exact_intervals[level] = {}
            for block in range(2):
                interval, _ = exact_gain(data['base'][block], data['matrices'][level][block], list(map(F,z)))
                exact[level]['position_gain_m' if block == 0 else 'speed_gain_m_s'] = float(interval[0])
                exact_intervals[level]['position_gain_m' if block == 0 else 'speed_gain_m_s'] = [
                    decimal_down(interval[0],18),decimal_up(interval[1],18)]
                if block == 0:position_lower_bounds.append(interval[0])
                if block == 1 and speed_floor is not None:
                    exact_speed_feasible &= interval[0] >= F(speed_floor)
        exact_feasible = all(abs(F(float(v))) <= F(.125) for v in z)
        if speed_floor is not None:
            exact_feasible &= exact_speed_feasible
        solves[name] = {'levels': list(levels), 'speed_floor_m_s': speed_floor,
            'attempts': attempts, 'witness_z': z.tolist(), 'witness_z_hex': [float(v).hex() for v in z],
            'witness_gains_lower': exact, 'witness_exact_feasible': bool(exact_feasible),
            'witness_gain_enclosures_decimal': exact_intervals,
            'witness_min_position_gain_lower_m_decimal': decimal_down(min(position_lower_bounds)),
            'witness_min_position_gain_lower_m': min(x['position_gain_m'] for x in exact.values()),
            'global_optimum_proven_by_solver': False}
    return solves


def support_certificate(data, name, position_weights, speed_multipliers, z0):
    """Exact weak dual inequality with rational vectors having norm <= 1."""
    r, v = data['base']
    P = sqrt_interval(fdot(r,r))[1]
    V = sqrt_interval(fdot(v,v))[1]
    constant = P
    coefficient = [F(),F(),F()]
    witnesses = {}
    for level, weight in position_weights.items():
        A = data['matrices'][level][0]
        y = [x+fdot(row,z0) for x,row in zip(r,A)]
        divisor = sqrt_interval(fdot(y,y))[1]
        a = [x/divisor for x in y]
        assert fdot(a,a) <= 1
        constant -= weight*fdot(a,r)
        for j in range(3):coefficient[j] += weight*sum((A[i][j]*a[i] for i in range(3)),F())
        witnesses[level] = {'a': [frac(x) for x in a], 'a_norm_squared_le_one': True,
                            'position_weight': frac(weight)}
    for level, multiplier in speed_multipliers.items():
        B = data['matrices'][level][1]
        y = [x+fdot(row,z0) for x,row in zip(v,B)]
        divisor = sqrt_interval(fdot(y,y))[1]
        b = [x/divisor for x in y]
        assert fdot(b,b) <= 1 and multiplier >= 0
        constant += multiplier*(V-fdot(b,v))
        for j in range(3):coefficient[j] += multiplier*sum((B[i][j]*b[i] for i in range(3)),F())
        witnesses.setdefault(level,{})['b'] = [frac(x) for x in b]
        witnesses[level]['speed_multiplier_s'] = frac(multiplier)
        witnesses[level]['b_norm_squared_le_one'] = True
    assert sum(position_weights.values(),F()) == 1
    bound = constant+F(.125)*sum(map(abs,coefficient))
    return {'name': name, 'valid_for_levels_position': list(position_weights),
        'valid_under_speed_nonworsening_levels': list(speed_multipliers),
        'bound_m_rounded_up': decimal_up(bound), 'bound_m_as_float': float(bound),
        'exact_upper_bound_m_fraction': frac(bound),
        'witness_z0': [frac(x) for x in z0], 'witnesses': witnesses,
        'exact_support_coefficient_m': [frac(x) for x in coefficient],
        'rigorous_for_saved_affine_operands': True, 'nonlinear_physical_bound': False}


def main():
    counter = read(REPO/REL/'reviews/actual-scoped-response-independent-review-01/countersign.json',True)
    event0 = read(REPO/REL/'run/events/event-00000000.json',True)
    event1 = read(REPO/REL/'run/events/event-00000001.json',True)
    initial = read(REPO/REL/'run/initial.json',True)
    base = read(REPO/REL/'run/base.json',True)
    model = event0['model']
    raw_reconstruction = reconstruct(model,counter)
    residual = decode(counter['baseline']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'])
    data = {'base': [list(map(F,residual[:3])), list(map(F,residual[3:6]))],
            'matrices': {name: [[[F(model[name][i][j])*F(GATES[i//3]) for j in AXES]
                         for i in range(3*b,3*b+3)] for b in range(2)] for name in ('fine','coarse')}}
    center = decode(initial['center_hex'])
    epochs = decode(event1['proposal']['domain_margins']['epochs_tdb_s_hex'])
    mass0 = float.fromhex(base['seed']['initial_mass_kg_hex'])
    dry = float.fromhex(base['seed']['dry_mass_kg_hex'])
    rate = float.fromhex(base['mass_rate'])
    points = [evaluate_point(name,[float(x) for x in values],model,data,center,epochs,mass0,dry,rate)
              for name,values in POINTS.items()]
    original_z = [decode(event1['proposal']['offset_hex'])[axis] for axis in AXES]
    original = evaluate_point('published-original',original_z,model,data,center,epochs,mass0,dry,rate)
    numerical = solve_endpoints(data,model)
    support = []
    for level in ('fine','coarse'):
        support.append(support_certificate(data,level+'-no-speed',{level:F(1)}, {}, [F(),F(),F()]))
    supplied_z = list(map(F,('0.125','-0.00396519','-0.08986387')))
    supplied_lambda = F('6585.1752468')
    for level in ('coarse','fine'):
        support.append(support_certificate(data,level+'-supplied-speed-support',
                                          {level:F(1)},{level:supplied_lambda},supplied_z))
        z = list(map(F,numerical[level+'-speed-nonworsening']['witness_z']))
        A,B = data['matrices'][level]
        r,v = data['base']
        ya=[x+fdot(row,z) for x,row in zip(r,A)]
        yb=[x+fdot(row,z) for x,row in zip(v,B)]
        an=float(sqrt_interval(fdot(ya,ya))[1]);bn=float(sqrt_interval(fdot(yb,yb))[1])
        ga=[sum(float(A[i][j])*float(ya[i])/an for i in range(3)) for j in range(3)]
        gb=[sum(float(B[i][j])*float(yb[i])/bn for i in range(3)) for j in range(3)]
        lam=max(0.,sum(-ga[j]/gb[j] for j in (1,2))/2)
        support.append(support_certificate(data,level+'-optimized-speed-support',
                                          {level:F(1)},{level:F(lam)},z))
    # Any bound valid for one of the jointly constrained levels bounds the joint
    # min-improvement objective. This avoids presenting a numerical endpoint as proof.
    joint = min((x for x in support if x['valid_under_speed_nonworsening_levels']),
                key=lambda x:F(*map(int,x['exact_upper_bound_m_fraction'])))
    P = float(sqrt_interval(fdot(data['base'][0],data['base'][0]))[1])
    p2 = points[1]
    comparison = {'P2_position_gain_ratio_to_original': p2['levels']['fine']['position_gain_m']/original['levels']['fine']['position_gain_m'],
        'P2_speed_gain_fraction_of_original': p2['levels']['fine']['speed_gain_m_s']/original['levels']['fine']['speed_gain_m_s'],
        'current_relative_position_progress': original['levels']['fine']['position_gain_m']/P,
        'P2_relative_position_progress': p2['levels']['fine']['position_gain_m']/P,
        'original_objective': original['joint_normalized_fine_objective'],
        'P2_objective': p2['joint_normalized_fine_objective'],
        'current_objective_prefers_original_to_P2': original['joint_normalized_fine_objective'] < p2['joint_normalized_fine_objective']}
    report={'schema':'ariadna-independent-e47-pareto-points-support-bounds-v1',
        'reviewer':'/root/published_step_check_v2','reviewed_at_utc':datetime.now(timezone.utc).isoformat(),
        'published_commit':PUBLISHED,'physical_integrations_performed':0,'claims_consumed':0,
        'raw_observation_reconstruction':raw_reconstruction,'original':original,'points':points,
        'comparison':comparison,'numerical_endpoints':numerical,
        'rigorous_local_bounds':[{'name':x['name'],'upper_bound_m':x['bound_m_rounded_up']} for x in support],
        'joint_robust_conservative_speed_nonworsening_upper_bound_m':joint['bound_m_rounded_up'],
        'joint_bound_follows_from':joint['name'],
        'all_P1_P5_domain_gate_checks_passed':all(x['all_domain_and_gate_checks_passed'] for x in points),
        'bounds_proof':'For ||a||<=1, ||b||<=1 and lambda>=0, Delta_r<=P-a.r+lambda*(V-b.v)-(A^T a+lambda B^T b).z. The box support gives +R*||A^T a+lambda B^T b||_1. P,V use exact rational upper sqrt enclosures; a,b are rational under-unit vectors. All arithmetic in the bound is exact Fraction. A single-level bound applies conservatively to joint worst-case improvement under both speed constraints.',
        'limitations':['P1-P5 are control points, not claimed Pareto optima or production-certified proposals.',
            'Both blocks are open; the existing closed-block column uncertainty screen has no active rows and passes vacuously. Its envelope is empirical and supplies no nonlinear guarantee.',
            'Diagonal even-response proxies omit cross terms and unobserved higher-order behavior; no rigorous nonlinear prediction error bound is established.',
            'Numerical solver endpoints supply feasible lower witnesses only after exact checks; support inequalities independently supply upper bounds.',
            'Local bounds apply only to the saved affine response and local infinity box .125. They are not global physical bounds or iteration-count predictions.',
            'No full-seven-control rank, unmeasured derivative, production readiness, physical correction, mission closure or source/native qualification is asserted.']}
    (OUT/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    (OUT/'certificates.json').write_text(json.dumps(support,indent=2,sort_keys=True)+'\n')
    pins={'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__,'inputs':PINS}
    (OUT/'pins.json').write_text(json.dumps(pins,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'all_P1_P5_domain_gate_checks_passed':report['all_P1_P5_domain_gate_checks_passed'],
        'comparison':comparison,'bounds':report['rigorous_local_bounds'],
        'numerical_endpoints':{k:{'z':v['witness_z'],'gain_m':v['witness_min_position_gain_lower_m'],
                                    'exact_feasible':v['witness_exact_feasible']} for k,v in numerical.items()}},indent=2))


if __name__=='__main__':main()

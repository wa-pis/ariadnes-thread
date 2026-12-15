"""Independent saved-only E29 orbit-boundary and trace checks.

No producer target arithmetic, optimization, ephemeris or dynamics is imported.
The high-precision oracle checks the mathematical goal; binary-word checks then
reconstruct the delivered target's rounding policy separately.
"""
from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
import json
import math
import time
from typing import Any

from . import research_native_closure_audit as native
from . import research_central_trial_audit as physical

_METHOD = 'native-trf-lsmr-free-mars-phase-v1'
_BOUNDARY = 'f0-free-mars-phase-v1'
_SCALES = (1000., 1000., 1000., .01, .01, .01)
_XSCALES = (.25, .25, .1, .25, .25, .1, .25)
_PI = Decimal('3.141592653589793238462643383279502884197169399375105820974944592307816406286208998628034825342117067982148086513282306647')
_GOAL_FIELDS = {'schema', 'boundary', 'epoch_tdb_s', 'origin', 'orientation', 'time_scale',
                'position_unit', 'velocity_unit', 'body_state_si', 'semi_major_axis_m',
                'eccentricity', 'inclination_rad', 'raan_rad', 'argument_of_periapsis_rad', 'gm_m3_s2'}


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError('E29 audit: '+label)


def _bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, allow_nan=False)+'\n').encode()


def _same(value: Any, expected: Any, label: str) -> None:
    _require(_bytes(value) == _bytes(expected), label)


def check_solver_recipe(settings: dict[str, Any]) -> None:
    """Independently pin ADR0386's LSMR recipe, including option types."""
    expected = {'method': 'trf', 'tr_solver': 'lsmr', 'loss': 'linear', 'x_scale': list(_XSCALES),
                'ftol': 1e-8, 'xtol': 1e-8, 'gtol': 1e-8, 'max_nfev': 18,
                'verbose': 0, 'workers': None,
                'tr_options': {'regularize': True, 'damp': 0.0, 'atol': 1e-12, 'btol': 1e-12,
                               'conlim': 1e8, 'maxiter': 7, 'show': False}}
    _same(settings, expected, 'pinned TRF+LSMR recipe')


def _pin(value: Any) -> str:
    return sha256(_bytes(value)).hexdigest()


def _float(value: Any, label: str = 'number') -> float:
    _require(type(value) in (int, float), label)
    result = float(value)
    _require(math.isfinite(result), 'finite '+label)
    return result


def _vector(value: Any, count: int = 6, label: str = 'vector') -> list[float]:
    _require(type(value) is list and len(value) == count, label)
    return [_float(item, label) for item in value]


def _words(value: Any, count: int = 6, label: str = 'words') -> list[float]:
    _require(type(value) is list and len(value) == count, label)
    result = []
    for word in value:
        _require(type(word) is str, label)
        number = float.fromhex(word)
        _require(math.isfinite(number) and number.hex() == word, 'canonical finite '+label)
        result.append(number)
    return result


def _hex(values: list[float]) -> list[str]:
    return [value.hex() for value in values]


def _fraction_vector(value: Any, count: int = 6) -> list[Fraction]:
    return [Fraction(item) for item in _vector(value, count)]


def _cost(values: Any) -> Fraction:
    return sum((item*item for item in _fraction_vector(values)), Fraction())/2


def _norm(values: list[Decimal]) -> Decimal:
    return sum((value*value for value in values), Decimal()).sqrt()


def _sin_cos(angle: Decimal) -> tuple[Decimal, Decimal]:
    angle %= 2*_PI
    if angle > _PI:
        angle -= 2*_PI
    sine = term_s = angle
    cosine = term_c = Decimal(1)
    square = angle*angle
    for n in range(1, 200):
        term_s *= -square/Decimal(2*n*(2*n+1))
        term_c *= -square/Decimal((2*n-1)*(2*n))
        sine += term_s
        cosine += term_c
        if abs(term_s) < Decimal('1e-105') and abs(term_c) < Decimal('1e-105'):
            return sine, cosine
    raise ValueError('E29 audit: independent trig oracle convergence')


def _goal(value: Any) -> dict[str, Any]:
    _require(type(value) is dict and set(value) == _GOAL_FIELDS, 'goal fields')
    for key, wanted in [('schema', 'ariadna-e29-orbit-goal-v1'), ('boundary', _BOUNDARY),
                        ('origin', 'SSB'), ('orientation', 'J2000'), ('time_scale', 'TDB'),
                        ('position_unit', 'm'), ('velocity_unit', 'm/s')]:
        _same(value[key], wanted, 'goal '+key)
    _vector(value['body_state_si'])
    for key in ('epoch_tdb_s', 'semi_major_axis_m', 'eccentricity', 'inclination_rad',
                'raan_rad', 'argument_of_periapsis_rad', 'gm_m3_s2'):
        _float(value[key], key)
    _require(value['semi_major_axis_m'] > 0 and value['gm_m3_s2'] > 0 and
             0 <= value['eccentricity'] < 1 and 0 <= value['inclination_rad'] <= math.pi,
             'elliptic prograde-convention goal domain')
    _require(all(0 <= value[key] < math.tau for key in ('raan_rad', 'argument_of_periapsis_rad')), 'canonical orbit angles')
    p = value['semi_major_axis_m']*(1-value['eccentricity']*value['eccentricity'])
    _require(math.isfinite(p) and p > 0, 'finite positive orbit semilatus rectum')
    return value


def oracle_target(goal: dict[str, Any], phase_rad: float, *, precision: int = 90) -> tuple[list[Decimal], list[Decimal]]:
    """Independent Decimal state and analytic derivative in SI per radian."""
    _goal(goal)
    phase = _float(phase_rad, 'phase')
    _require(0 <= phase < math.tau, 'canonical phase')
    with localcontext() as context:
        context.prec = precision
        a, e, mu = [Decimal.from_float(float(goal[key])) for key in (
            'semi_major_axis_m', 'eccentricity', 'gm_m3_s2')]
        so, co = _sin_cos(Decimal.from_float(float(goal['raan_rad'])))
        si, ci = _sin_cos(Decimal.from_float(float(goal['inclination_rad'])))
        sw, cw = _sin_cos(Decimal.from_float(float(goal['argument_of_periapsis_rad'])))
        sf, cf = _sin_cos(Decimal.from_float(phase))
        # Independently build the in-plane unit axes rather than use producer Q.
        first = [co*cw-so*sw*ci, so*cw+co*sw*ci, sw*si]
        second = [-co*sw-so*cw*ci, -so*sw+co*cw*ci, cw*si]
        p = a*(1-e*e)
        den = 1+e*cf
        radius = p/den
        dr = p*e*sf/(den*den)
        speed = (mu/p).sqrt()
        x, y = radius*cf, radius*sf
        vx, vy = -speed*sf, speed*(e+cf)
        dx, dy = dr*cf-radius*sf, dr*sf+radius*cf
        dvx, dvy = -speed*cf, -speed*sf
        body = [Decimal.from_float(item) for item in _vector(goal['body_state_si'])]
        state = [body[k]+first[k]*x+second[k]*y for k in range(3)]
        state += [body[k+3]+first[k]*vx+second[k]*vy for k in range(3)]
        derivative = [first[k]*dx+second[k]*dy for k in range(3)]
        derivative += [first[k]*dvx+second[k]*dvy for k in range(3)]
        return state, derivative


def _phase(phi0: float, offset: float) -> tuple[float, float]:
    total = float(Fraction(phi0)+Fraction(offset))
    phase = total % math.tau
    return total, 0. if phase in (0., math.tau) else phase


def _binary_target(goal: dict[str, Any], phase: float) -> tuple[list[float], list[float]]:
    """Independent replay of the declared binary64 PQW operation recipe."""
    eccentricity = float(goal['eccentricity'])
    p = float(goal['semi_major_axis_m'])*(1-eccentricity*eccentricity)
    cf, sf = math.cos(phase), math.sin(phase)
    denominator = 1+eccentricity*cf
    radius = p/denominator
    radial_prime = p*eccentricity*sf/(denominator*denominator)
    factor = math.sqrt(float(goal['gm_m3_s2'])/p)
    co, so = math.cos(goal['raan_rad']), math.sin(goal['raan_rad'])
    ci, si = math.cos(goal['inclination_rad']), math.sin(goal['inclination_rad'])
    cw, sw = math.cos(goal['argument_of_periapsis_rad']), math.sin(goal['argument_of_periapsis_rad'])
    axes = [(co*cw-so*sw*ci, -co*sw-so*cw*ci),
            (so*cw+co*sw*ci, -so*sw+co*cw*ci), (sw*si, cw*si)]
    local = [(radius*cf, radius*sf), (-factor*sf, factor*(eccentricity+cf))]
    prime = [(radial_prime*cf-radius*sf, radial_prime*sf+radius*cf), (-factor*cf, -factor*sf)]
    translated = [a*x+b*y for x, y in local for a, b in axes]
    derivative = [a*x+b*y for x, y in prime for a, b in axes]
    return [body+value for body, value in zip(_vector(goal['body_state_si']), translated)], derivative


def check_observation(goal: dict[str, Any], final_state_si: Any, observation: dict[str, Any]) -> None:
    """Check one delivered common-phase target and exact two-round residual."""
    _require(type(observation) is dict, 'orbit observation')
    phase = _float(observation['phase_rad'], 'phase')
    _require(0 <= phase < math.tau and phase.hex() != '-0x0.0p+0', 'canonical positive-zero phase')
    _same(observation['phase_hex'], phase.hex(), 'canonical phase word')
    target = _vector(observation['target_state_si'])
    derivative = _vector(observation['derivative_si_per_rad'])
    expected, expected_d = oracle_target(goal, phase)
    binary_state, binary_derivative = _binary_target(goal, phase)
    _same(_hex(target), _hex(binary_state), 'prescribed target binary words')
    _same(_hex(derivative), _hex(binary_derivative), 'prescribed derivative binary words')
    with localcontext() as context:
        context.prec = 90
        for actual, wanted, label in ((target, expected, 'state'), (derivative, expected_d, 'derivative')):
            differences = [Decimal.from_float(value)-ref for value, ref in zip(actual, wanted)]
            _require(_norm(differences[:3]) <= Decimal('0.001') and
                     _norm(differences[3:]) <= Decimal('0.000001'), 'independent orbital '+label+' parity')
    final = _vector(final_state_si)
    residual = [float(Fraction(left)-Fraction(right)) for left, right in zip(final, target)]
    scaled = [float(Fraction(value)/Fraction(unit)) for value, unit in zip(residual, _SCALES)]
    _same(_hex(_vector(observation['residual_si'])), _hex(residual), 'rounded SI orbit residual words')
    _same(_hex(_vector(observation['scaled_residual'])), _hex(scaled), 'rounded scaled orbit residual words')


def _plateaus(costs: list[Fraction]) -> list[list[int]]:
    n = len(costs)
    if all(value == costs[0] for value in costs):
        return []
    groups = []
    seen: set[int] = set()
    for origin in range(n):
        if origin in seen:
            continue
        component = {origin}
        pending = [origin]
        while pending:
            index = pending.pop()
            for neighbor in ((index-1) % n, (index+1) % n):
                if neighbor not in component and costs[neighbor] == costs[index]:
                    component.add(neighbor)
                    pending.append(neighbor)
        seen.update(component)
        outside = {neighbor for index in component for neighbor in ((index-1) % n, (index+1) % n)
                   if neighbor not in component}
        if all(costs[origin] < costs[index] for index in outside):
            groups.append(sorted(component))
    return sorted(groups, key=min)


def check_initializer(goal: dict[str, Any], endpoint_si: list[float], trace: dict[str, Any],
                      tick: Callable[[], None] = lambda: None) -> None:
    """Replay saved initializer evidence without another scalar optimizer call."""
    _require(type(trace) is dict and trace['schema'] == 'ariadna-e29-initializer-v1', 'initializer schema')
    visits = trace['visits']
    _require(type(visits) is list and type(trace['attempts']) is int and
             len(visits) <= trace['attempts'] <= 8192, 'initializer accounting')
    completed = trace['status'] == 'completed'
    _require(trace['status'] in ('completed', 'failed'), 'initializer status')
    _require(trace['first_error'] is None if completed else bool(trace['first_error']), 'initializer failure reason')
    for index, visit in enumerate(visits):
        tick()
        _require(type(visit) is dict and type(visit['index']) is int and visit['index'] == index, 'initializer append order')
        raw = _float(visit['unwrapped_phase_rad'], 'initializer raw phase')
        _same(visit['unwrapped_phase_hex'], raw.hex(), 'initializer raw phase word')
        _, phase = _phase(0., raw)
        _same(visit['phase_hex'], phase.hex(), 'initializer common canonical phase')
        check_observation(goal, endpoint_si, visit)
        cost = _cost(visit['scaled_residual'])
        _same(visit['cost_fraction'], str(cost), 'initializer exact recorded cost')
        _same(float(visit['cost']).hex(), float(cost).hex(), 'initializer rounded scalar cost')
        if index < 4096:
            _require(visit['stage'] == 'grid' and visit['grid_index'] == index, 'whole ordered cyclic grid')
            _same(raw.hex(), (math.tau*index/4096).hex(), 'fixed binary grid phase')
        else:
            _require(visit['stage'] in ('refinement', 'readback') and visit['grid_index'] is not None, 'post-grid local visit')
    if not completed:
        _require(trace['selected_visit'] is None and trace['selected_phase_rad'] is None and
                 trace['selected_phase_hex'] is None, 'no partial initializer promotion')
        return
    _require(trace['attempts'] == len(visits) and len(visits) >= 4096, 'complete initializer work')
    grid_costs = [_cost(visit['scaled_residual']) for visit in visits[:4096]]
    expected = _plateaus(grid_costs)
    brackets = trace['brackets']
    _require(type(brackets) is list and len(brackets) <= 32 and len(brackets) == len(expected), 'all bounded local-minimum brackets')
    for actual, group in zip(brackets, expected):
        _require(type(actual['grid_index']) is int and actual['grid_index'] == min(group), 'canonical plateau representative')
        _same(sorted(actual['plateau_indices']), group, 'entire cyclic plateau')
        lo, hi = _float(actual['lower_rad']), _float(actual['upper_rad'])
        _require(lo < hi and hi-lo <= math.tau, 'finite unwrapped local bracket')
        indices = set(group)
        edges = [index for index in group if (index-1) % 4096 not in indices]
        _require(len(edges) == 1, 'one connected cyclic plateau')
        left = edges[0]-1
        right = left+len(group)+1
        # All members are covered and both immediate outside neighbors bound it.
        expected_lo, expected_hi = math.tau*left/4096, math.tau*right/4096
        shift = round((lo-expected_lo)/math.tau)
        _require(abs((lo-expected_lo)-shift*math.tau) < 1e-12 and
                 abs((hi-expected_hi)-shift*math.tau) < 1e-12, 'immediate plateau-neighbor bracket')
    _require(all(visit['grid_index'] in {bracket['grid_index'] for bracket in brackets} for visit in visits[4096:]), 'every post-grid visit belongs to one declared bracket')
    refinements = trace['refinements']
    _require(type(refinements) is list and len(refinements) == len(brackets), 'one refinement per bracket')
    for refinement, bracket in zip(refinements, brackets):
        tick()
        grid = bracket['grid_index']
        _same(refinement['grid_index'], grid, 'refinement bracket identity')
        _same(refinement['bounds_rad'], [bracket['lower_rad'], bracket['upper_rad']], 'fixed scalar bounds')
        _require(refinement['success'] is True and type(refinement['status']) is int and refinement['status'] == 0
                 and type(refinement['nit']) is int and 0 <= refinement['nit'] <= 100 and
                 type(refinement['nfev']) is int and 0 <= refinement['nfev'] <= 100, 'genuine completed bounded scalar refinement')
        group_visits = [visit for visit in visits[4096:] if visit['grid_index'] == grid]
        calls = [visit for visit in group_visits if visit['stage'] == 'refinement']
        readbacks = [visit for visit in group_visits if visit['stage'] == 'readback']
        _require(len(calls) == refinement['nfev'] and len(readbacks) == 1, 'scalar calls and charged readback')
        for visit in group_visits:
            _require(bracket['lower_rad'] <= visit['unwrapped_phase_rad'] <= bracket['upper_rad'], 'scalar visit in frozen bracket')
        _same(refinement['x'], readbacks[0]['unwrapped_phase_rad'], 'returned scalar point')
        _same(refinement['fun'], readbacks[0]['cost'], 'returned scalar cost')
    expected_visit = min(range(len(visits)), key=lambda index: (_cost(visits[index]['scaled_residual']),
                         visits[index]['phase_rad'], index))
    _require(type(trace['selected_visit']) is int and trace['selected_visit'] == expected_visit, 'best evaluated point with deterministic ties')
    _same(trace['selected_phase_rad'], visits[expected_visit]['phase_rad'], 'selected phase value')
    _same(trace['selected_phase_hex'], visits[expected_visit]['phase_hex'], 'selected phase word')


def _near(actual: Any, expected: float, label: str) -> None:
    value = _float(actual, label)
    _require(abs(value-expected) <= 1e-7+1e-12*abs(expected), label)


def check_svd(matrix: list[list[float]], residual: list[float], report: dict[str, Any], count: int) -> None:
    """Check full factors and scaling without computing another SVD."""
    scales = list(_XSCALES[:count])
    expected = [[float(value)*float(scale) for value, scale in zip(row, scales)] for row in matrix]
    actual = report['matrix_scaled']
    _require(type(actual) is list and len(actual) == 6, 'SVD six rows')
    _same([_hex(_vector(row, count)) for row in actual], [_hex(row) for row in expected], 'SVD control scale exactly once')
    _same(report['control_scales'], scales, 'fixed control scales')
    _same(report['row_scales'], list(_SCALES), 'fixed residual scales')
    u = [_vector(row) for row in report['u']]
    vh = [_vector(row, count) for row in report['vh']]
    singular = _vector(report['singular_values'])
    _require(len(u) == 6 and len(vh) == count and all(value >= 0 for value in singular)
             and singular == sorted(singular, reverse=True), 'full SVD shapes and sorted singular values')
    for axes, transpose, size in ((u, True, 6), (vh, False, count)):
        error = 0.
        for i in range(size):
            for j in range(size):
                value = math.fsum(axes[k][i]*axes[k][j] if transpose else axes[i][k]*axes[j][k]
                                  for k in range(size))
                error += (value-float(i == j))**2
        _require(math.sqrt(error) <= 1e-10, 'SVD factor orthogonality')
    discrepancy = math.sqrt(math.fsum((expected[i][j]-math.fsum(u[i][k]*singular[k]*vh[k][j]
                                               for k in range(6)))**2 for i in range(6) for j in range(count)))
    norm = math.sqrt(math.fsum(value*value for row in expected for value in row))
    _require(discrepancy/max(1., norm) <= 1e-10, 'SVD normalized reconstruction')
    threshold = math.ulp(1.)*max(6, count)*singular[0]
    _same(report['rank_threshold'], threshold, 'fixed numerical rank threshold')
    rank = sum(value > threshold for value in singular)
    _same(report['numerical_rank'], rank, 'numerical rank')
    if rank == 6:
        _near(report['condition_number'], singular[0]/singular[-1], 'full-row condition number')
        _require(report['condition_reason'] is None, 'defined condition reason')
    else:
        _require(report['condition_number'] is None and type(report['condition_reason']) is str
                 and bool(report['condition_reason']), 'undefined condition with reason')
    projected = _vector(report['projected_residual'])
    for i, value in enumerate(projected):
        _near(value, math.fsum(u[k][i]*residual[k] for k in range(6)), 'left singular residual projection')


def _cross(a: list[float], b: list[float]) -> list[float]:
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def check_endpoint(goal: dict[str, Any], inputs: dict[str, Any], row: dict[str, Any], report: dict[str, Any]) -> None:
    """Independently interpret one saved endpoint, without conservation claims."""
    relative = [float(Fraction(left)-Fraction(right)) for left, right in
                zip(_vector(row['final_state_si']), _vector(goal['body_state_si']))]
    _same(_hex(_vector(report['relative_state_si'])), _hex(relative), 'body-relative endpoint words')
    r, v = relative[:3], relative[3:]
    radius, speed = math.hypot(*r), math.hypot(*v)
    momentum = _cross(r, v)
    hnorm = math.hypot(*momentum)
    normal = [math.sin(goal['inclination_rad'])*math.sin(goal['raan_rad']),
              -math.sin(goal['inclination_rad'])*math.cos(goal['raan_rad']), math.cos(goal['inclination_rad'])]
    expected: dict[str, Any] = {'angular_momentum_m2_s': momentum,
        'mass_headroom_kg': float(Fraction(row['final_mass_kg'])-Fraction(inputs['dry_mass_kg'])),
        'plane_miss_m': abs(math.fsum(a*b for a, b in zip(r, normal)))}
    if radius > 0:
        radial = math.fsum(a*b for a, b in zip(r, v))/radius
        expected.update(specific_energy_m2_s2=.5*speed*speed-goal['gm_m3_s2']/radius,
                        radial_velocity_m_s=radial,
                        transverse_velocity_m_s=hnorm/radius)
        cross = _cross(v, momentum)
        expected['eccentricity_vector'] = [value/goal['gm_m3_s2']-component/radius for value, component in zip(cross, r)]
    else:
        expected.update(specific_energy_m2_s2=None, radial_velocity_m_s=None,
                        transverse_velocity_m_s=None, eccentricity_vector=None)
    expected['plane_angle_rad'] = (math.acos(max(-1., min(1., math.fsum(a*b for a, b in zip(momentum, normal))/hnorm)))
                                   if hnorm > 0 else None)
    spacecraft = inputs.get('native', {}).get('prior', {}).get('scenario', {}).get('spacecraft', {})
    isp = spacecraft.get('isp_s')
    expected['ideal_delta_v_headroom_m_s'] = (9.80665*_float(isp, 'spacecraft Isp')*math.log(row['final_mass_kg']/inputs['dry_mass_kg'])
                                             if isp is not None else None)
    reasons = report['null_reasons']
    _require(type(reasons) is dict, 'endpoint undefined reasons')
    for key, wanted in expected.items():
        value = report[key]
        if wanted is None:
            _require(value is None and type(reasons.get(key)) is str and bool(reasons[key]), 'undefined endpoint '+key)
        elif type(wanted) is list:
            values = _vector(value, len(wanted))
            for actual, expected_value in zip(values, wanted):
                _near(actual, expected_value, 'endpoint '+key)
        else:
            _near(value, wanted, 'endpoint '+key)
    _require(all(report[key] is None for key in reasons), 'null reasons only for undefined quantities')
    if 'original_f0_miss' in report:
        _near(report['original_f0_miss']['position_m'], math.hypot(*row['residual_si'][:3]), 'original F0 position miss')
        _near(report['original_f0_miss']['velocity_m_s'], math.hypot(*row['residual_si'][3:]), 'original F0 velocity miss')


def _base_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    proof = {name: value for name, value in bundle['provenance'].items()
             if type(value) is str and len(value) == 64}
    return {'schema': 'ariadna-e26-input-v1', 'method': 'native-trf-central-continuation-v1',
            'inputs': bundle['inputs'], 'seed': bundle['seed'],
            'provenance': proof or {'bundle_sha256': _pin(bundle)}}


def _closed(observation: dict[str, Any]) -> bool:
    values = _fraction_vector(observation['residual_si'])
    return (sum(value*value for value in values[:3]) <= Fraction(1000)**2 and
            sum(value*value for value in values[3:]) <= Fraction(.01)**2)


def _prediction(center: dict[str, Any], matrix: list[list[float]], point: list[float],
                *, baseline: dict[str, Any] | None = None, physical_only: bool = False) -> dict[str, Any]:
    count = 6 if physical_only else 7
    origin = _words(center['parameters_hex'], 7)
    delta = [Fraction(point[i])-Fraction(origin[i]) for i in range(count)]
    response = [sum((Fraction(row[i])*delta[i] for i in range(count)), Fraction()) for row in matrix]
    base = _fraction_vector((center if baseline is None else baseline)['scaled_residual'])
    predicted = [a+b for a, b in zip(base, response)]
    reduction = (sum(value*value for value in base)-sum(value*value for value in predicted))/2
    return {'actual_delta_hex': [float(value).hex() for value in delta],
            'response_scaled': [float(value) for value in response],
            'predicted_scaled': [float(value) for value in predicted],
            'predicted_reduction': float(reduction)}


def _comparison(base: dict[str, Any], trial: dict[str, Any], prediction: dict[str, Any],
                base_id: int, trial_id: int) -> dict[str, Any]:
    delta = _cost(base['scaled_residual'])-_cost(trial['scaled_residual'])
    before, after = [_fraction_vector(row['residual_si']) for row in (base, trial)]
    nonregress = all(sum(value*value for value in after[start:start+3]) <=
                    sum(value*value for value in before[start:start+3]) for start in (0, 3))
    model_base = _fraction_vector(base['scaled_residual'])
    # Reconstruct the prediction from supplied matrix words rather than rounded
    # predicted_reduction metadata. Caller adds an exact-rational internal key.
    reduction = prediction['_exact_reduction']
    positive = reduction > 0
    ratio = delta/reduction if positive else None
    passed = positive and delta > Fraction(1, 1000) and ratio >= Fraction(1, 4) and nonregress
    del model_base
    return {'baseline_row_id': base_id, 'trial_row_id': trial_id,
            'predicted_reduction': float(reduction), 'actual_reduction': float(delta),
            'quality_ratio': float(ratio) if ratio is not None else None,
            'nonregression_both': nonregress, 'progress_passed': bool(passed),
            'prediction_reason': None if positive else 'nonpositive predicted reduction'}


def _progress_prediction(center: dict[str, Any], baseline: dict[str, Any], matrix: list[list[float]],
                         point: list[float], physical_only: bool) -> dict[str, Any]:
    count = 6 if physical_only else 7
    origin = _words(center['parameters_hex'], 7)
    delta = [Fraction(point[i])-Fraction(origin[i]) for i in range(count)]
    response = [sum((Fraction(row[i])*delta[i] for i in range(count)), Fraction()) for row in matrix]
    base = _fraction_vector(baseline['scaled_residual'])
    predicted = [a+b for a, b in zip(base, response)]
    return {'_exact_reduction': (sum(value*value for value in base)-sum(value*value for value in predicted))/2}


def _retarget(goal: dict[str, Any], row: dict[str, Any], phase: float,
              target_words: list[float]) -> dict[str, Any]:
    # Target words were separately matched against the independent formula;
    # retargeting is an exact replay of the declared two binary rounding stages.
    residual = [float(Fraction(left)-Fraction(right)) for left, right in
                zip(_vector(row['final_state_si']), target_words)]
    return {'residual_si': residual,
            'scaled_residual': [float(Fraction(value)/Fraction(unit)) for value, unit in zip(residual, _SCALES)]}


def check_progress(result: dict[str, Any], goal: dict[str, Any], observations: dict[int, dict[str, Any]]) -> None:
    """Check joint and frozen-delivered-phase command attribution separately."""
    expected: dict[str, Any] = {}
    selected_id = result['selected_row_id']
    chosen = observations[selected_id] if selected_id is not None else None
    center_id = chosen['prediction']['center_id'] if chosen is not None and chosen['prediction'] is not None else None
    ids = result['verification']
    ready = center_id is not None and ids['center_last_id'] is not None and ids['returned_repeat_id'] is not None
    for name in ('joint', 'command'):
        comparisons = []
        if ready:
            center = observations[center_id]
            matrix = result['jacobians'][chosen['prediction']['jacobian_id']]['matrix']
            point = _words(chosen['parameters_hex'], 7)
            pairs = [(center_id, selected_id), (ids['center_last_id'], ids['returned_repeat_id'])]
            for base_id, trial_id in pairs:
                base, trial = observations[base_id], observations[trial_id]
                if name == 'command':
                    base = _retarget(goal, result['rows'][base_id], chosen['phase_rad'], chosen['target_state_si'])
                    trial = _retarget(goal, result['rows'][trial_id], chosen['phase_rad'], chosen['target_state_si'])
                prediction = _progress_prediction(center, base, matrix, point, name == 'command')
                comparisons.append(_comparison(base, trial, prediction, base_id, trial_id))
        expected[name] = {'comparisons': comparisons, 'progress_passed': bool(comparisons) and
                          all(item['progress_passed'] for item in comparisons),
                          'reason': None if comparisons else 'no completed prediction baseline'}
    expected['joint_progress_passed'] = expected['joint']['progress_passed']
    expected['command_progress_passed'] = expected['joint']['progress_passed'] and expected['command']['progress_passed']
    _same(result['progress'], expected, 'independent joint and frozen-phase command progress')


def _audit(bundle: dict[str, Any], result: dict[str, Any], tick: Callable[[], None]) -> dict[str, Any]:
    _require(type(bundle) is dict and set(bundle) == {'schema', 'method', 'inputs', 'seed', 'provenance', 'goal'} and bundle['schema'] == 'ariadna-e29-input-v1' and
             bundle['method'] == _METHOD, 'bundle schema/method')
    _bytes(bundle)
    goal = _goal(bundle['goal'])
    _require(bundle['provenance'].get('data_profile') in ('retained', 'synthetic-qualification'), 'declared retained or qualification profile')
    zero_state, _ = _binary_target(goal, 0.)
    fixed_target = _vector(bundle['inputs']['target_state_si'])
    _require(math.dist(zero_state[:3], fixed_target[:3]) <= .001 and math.dist(zero_state[3:], fixed_target[3:]) <= 1e-6, 'absolute zero phase preserves old F0 target')
    inputs, spans_d, lower_d, upper_d = native._input(_base_bundle(bundle))
    spans = [float(value) for value in spans_d]
    lower, upper = [float(value) for value in lower_d]+[-math.tau], [float(value) for value in upper_d]+[math.tau]
    _require(type(result) is dict and result['schema'] == 'ariadna-e29-native-result-v1' and
             result['method'] == _METHOD, 'result schema/method')
    _bytes(result)
    check_solver_recipe(result['solver_settings'])
    complete = result['status'] == 'completed'
    _require(result['status'] in ('completed', 'partial-failed', 'preflight-refused') and
             (result['first_error'] is None if complete else type(result['first_error']) is str and bool(result['first_error'])),
             'native status/error')
    _same(result['bundle_sha256'], _pin(bundle), 'whole E29 bundle pin')
    for key in ('context',):
        _same(result[key], inputs[key], 'fixed '+key)
    _same(result['goal'], goal, 'fixed goal')
    _same(result['qualification_only'], bundle['provenance']['data_profile'] == 'synthetic-qualification', 'qualification cannot promote retained science')
    _same(result['provenance'], bundle['provenance'], 'fixed input provenance')
    for name in ('scientific_acceptance', 'model_adopted', 'continuous_safety_verified'):
        _require(result[name] is False, 'research-only '+name)
    check_initializer(goal, bundle['seed']['final_state_si'], result['initializer'], tick)
    if result['initializer']['status'] == 'failed':
        _require(not complete and result['rows'] == [] and result['observations'] == [] and
                 result['solver_calls'] == 0 and result['native_evaluations'] == 0 and
                 result['control_attempts'] == result['attempted_arcs'] == result['completed_arcs'] == 0 and
                 result['optimizer'] is None and result['selected_row_id'] is None and
                 result['phase0_rad'] is None and result['phase0_hex'] is None and
                 result['closure_candidate'] is False and result['final_resources_verified'] is False,
                 'failed initializer cannot dispatch or promote native work')
        _, _, timely = native._clocks(result, False)
        return {'schema': 'ariadna-e29-audit-v1', 'status': 'passed-partial-orbit-evidence-only',
                'passed': True, 'complete': False, 'qualification_only': result['qualification_only'], 'bundle_sha256': _pin(bundle), 'result_sha256': _pin(result),
                'native_evaluations': 0, 'attempted_arcs': 0,
                'initializer_attempts': result['initializer']['attempts'], 'jacobian_batches': 0,
                'joint_progress_passed': False, 'command_progress_passed': False,
                'confirmed_closure': False, 'timely': timely, 'scientific_acceptance': False,
                'model_adopted': False, 'continuous_safety_verified': False}
    phase0 = _float(result['phase0_rad'], 'initializer phase origin')
    _same(result['phase0_hex'], phase0.hex(), 'phase origin word')
    _same(result['phase0_hex'], result['initializer']['selected_phase_hex'], 'selected initializer used')
    _same(result['seed_parameters_hex'], bundle['seed']['parameters_hex']+[0.0.hex()], 'original seed plus zero offset')
    _same(result['seed_controls_hex'], bundle['seed']['controls_hex'], 'original physical seed command')
    _same(result['h_hex'], _hex(spans), 'fixed physical central spans')
    _same(result['bounds'], {'lower_hex': _hex(lower), 'upper_hex': _hex(upper)}, 'seven-variable inset chart')
    for key, cap in [('solver_calls', 1), ('objective_requests', 18), ('native_evaluations', 239),
                     ('control_attempts', 239), ('attempted_arcs', 717), ('completed_arcs', 717)]:
        _require(type(result[key]) is int and 0 <= result[key] <= cap, 'shared cap '+key)
    rows = result['rows']
    _require(type(rows) is list and len(rows) == result['native_evaluations'], 'every native attempt retained')
    began, ended, timely = native._clocks(result, complete)
    completed = []
    for index, row in enumerate(rows):
        tick()
        _require(type(row['id']) is int and row['id'] == index and row['index'] == index, 'native row append order')
        _require((row['role'] == 'seed-first') == (index == 0), 'one initial seed first')
        _require(row['role'] in ('seed-first', 'objective', 'probe', 'returned-repeat', 'center-last', 'seed-last', 'returned-tighter'),
                 'declared native role')
        _require(row['prediction'] is None, 'native F0 row has no new-boundary prediction')
        _require(row['profile'] == ('tighter' if row['role'] == 'returned-tighter' else 'nominal'), 'profile follows role')
        good = native._row(row, inputs, began, ended)
        completed.append(good)
        _require(good or not complete and index == len(rows)-1 and bool(row.get('error') or row.get('reason')),
                 'first partial native failure stops')
        if index:
            _require(rows[index-1]['finished_monotonic_s'] <= row['started_monotonic_s'], 'sequential native rows')
        if row['role'] in ('objective', 'probe'):
            _require(index+1+4 <= 239, 'four confirmations reserved before solver/probe dispatch')
        if row['role'] == 'objective':
            _require(all(lo <= value <= hi for value, lo, hi in zip(_words(row['parameters_hex']), lower, upper)), 'physical objective inset')
    for key in ('control_attempts', 'attempted_arcs', 'completed_arcs'):
        _same(result[key], sum(row[key] for row in rows), 'charged partial '+key)
    objectives = [index for index, row in enumerate(rows) if row['role'] == 'objective']
    _require(len(objectives) <= result['objective_requests'] <= len(objectives)+int(not complete), 'objective request accounting')
    if rows and completed[0]:
        for key in ('parameters_hex', 'controls_hex', 'final_state_si', 'residual_si', 'scaled_residual', 'final_mass_kg'):
            _same(rows[0][key], bundle['seed'][key], 'fresh original seed identity '+key)
        native._replay_gate(native._replay(rows[0], bundle['seed']))
    native_data = inputs.get('native', {})
    for key, expected in [('source_sha256', native_data.get('prior', {}).get('source_sha256', {})),
                          ('resource_sha256', native_data.get('preflight', {}).get('resource_sha256', {})),
                          ('conda_record_sha256', native_data.get('preflight', {}).get('conda_record_sha256', {}))]:
        _same(result[key], expected, 'original physical '+key)
    supplied = result['observations']
    _require(type(supplied) is list and len(supplied) == sum(completed), 'one observation per completed native row')
    observations = {}
    for observation in supplied:
        tick()
        index = observation['source_row_id']
        _require(type(index) is int and 0 <= index < len(rows) and completed[index] and index not in observations,
                 'unique completed physical observation source')
        row = rows[index]
        _require(observation['id'] == index and observation['role'] == row['role'], 'observation identity/role')
        parameters = _vector(observation['parameters'], 7)
        _same(observation['parameters_hex'], _hex(parameters), 'observation parameter words')
        _same(observation['parameters_hex'][:6], row['parameters_hex'], 'original six physical words')
        _require(all(lo <= value <= hi for lo, value, hi in zip(lower, parameters, upper)) or row['role'] == 'probe',
                 'seven-variable solver bounds')
        _same(observation['phase0_hex'], phase0.hex(), 'fixed phase origin')
        _same(observation['offset_hex'], parameters[-1].hex(), 'unwrapped phase step')
        total, phase = _phase(phase0, parameters[-1])
        _same(observation['sum_hex'], total.hex(), 'phase sum word')
        _same(observation['phase_hex'], phase.hex(), 'phase canonicalization')
        check_observation(goal, row['final_state_si'], observation)
        observations[index] = observation
    _same(list(observations), [i for i, good in enumerate(completed) if good], 'sequential complete observation order')
    plans = result['observation_plans']
    _require(type(plans) is list and len(rows) <= len(plans) <= len(rows)+int(not complete), 'one predispatch observation plan per native attempt')
    for index, plan in enumerate(plans):
        _require(type(plan['source_row_id']) is int and plan['source_row_id'] == index, 'predispatch plan append order')
        if index in observations:
            actual = {key: observations[index][key] for key in plan}
            _same(plan, actual, 'frozen predispatch orbit observation plan')
    models = {}
    used_probes = []
    batches = result['jacobians']
    _require(type(batches) is list and len(batches) <= 18, 'eighteen Jacobian attempts')
    for index, batch in enumerate(batches):
        tick()
        _require(type(batch['id']) is int and batch['id'] == index, 'Jacobian append order')
        center_id = batch['center_id']
        _require(type(center_id) is int and center_id in observations and rows[center_id]['role'] == 'objective', 'completed nonprobe Jacobian center')
        _same(batch['center_observation_id'], center_id, 'Jacobian orbit center identity')
        center = observations[center_id]
        point = _words(rows[center_id]['parameters_hex'])
        plan, offsets = [], {'+': [], '-': []}
        for axis in range(6):
            for sign, direction in [('+', 1), ('-', -1)]:
                values = list(point)
                values[axis] = float(Fraction(point[axis])+direction*Fraction(spans[axis]))
                delta = Fraction(values[axis])-Fraction(point[axis])
                _require(delta*direction > 0, 'noncollapsed central probe')
                offsets[sign].append(float(delta).hex())
                mapped = physical._physical([Decimal.from_float(value) for value in values], inputs)
                plan.append({'axis': axis, 'sign': sign, 'parameters_hex': _hex(values), 'controls_hex': [float(value).hex() for value in mapped]})
        _same(batch['probe_plan'], plan, 'all twelve original physical probes')
        _same(batch['plus_offset_hex'], offsets['+'], 'actual plus offsets')
        _same(batch['minus_offset_hex'], offsets['-'], 'actual minus offsets')
        ids = batch['probe_ids']
        _require(type(ids) is list and len(ids) <= 12 and all(type(value) is int for value in ids) and
                 (not ids or ids[0] > center_id and ids == list(range(ids[0], ids[0]+len(ids)))), 'fresh contiguous twelve probes')
        for row_id, planned in zip(ids, plan):
            _require(0 <= row_id < len(rows) and rows[row_id]['role'] == 'probe' and rows[row_id]['parent'] == center_id, 'probe row identity')
            for key, value in planned.items():
                _same(rows[row_id][key], value, 'original probe '+key)
            if row_id in observations:
                _same(observations[row_id]['phase_hex'], center['phase_hex'], 'one frozen phase for all probes')
                _same(observations[row_id]['parameters_hex'][6], center['parameters_hex'][6], 'frozen unwrapped probe offset')
        if ids:
            _require(max(value for value in objectives if value < ids[0]) == center_id, 'latest completed nonprobe before fresh Jacobian batch')
        used_probes.extend(ids)
        if batch['status'] != 'completed':
            _require(not complete and index == len(batches)-1 and batch['status'] in ('failed', 'planned') and
                     batch['matrix'] is None and batch['matrix_hex'] is None, 'no partial matrix substitution')
            continue
        _require(len(ids) == 12 and all(row_id in observations for row_id in ids) and batch['first_error'] is None,
                 'completed twelve-probe matrix')
        matrix = [[0.]*7 for _ in range(6)]
        for axis in range(6):
            plus, minus = [observations[row_id] for row_id in ids[2*axis:2*axis+2]]
            span = Fraction(_words(plus['parameters_hex'], 7)[axis])-Fraction(_words(minus['parameters_hex'], 7)[axis])
            for component, (a, b) in enumerate(zip(plus['scaled_residual'], minus['scaled_residual'])):
                matrix[component][axis] = float((Fraction(a)-Fraction(b))/span)
        for component, (derivative, scale) in enumerate(zip(center['derivative_si_per_rad'], _SCALES)):
            matrix[component][6] = -float(derivative)/float(scale)
        _same(batch['matrix_hex'], [_hex(row) for row in matrix], 'seven-column rounded matrix words')
        _same([_hex(_vector(row, 7)) for row in batch['matrix']], batch['matrix_hex'], 'supplied matrix words')
        check_svd([row[:6] for row in matrix], center['scaled_residual'], batch['diagnostics']['six'], 6)
        check_svd(matrix, center['scaled_residual'], batch['diagnostics']['seven'], 7)
        models[index] = (center_id, matrix, ids[-1])
    _same(used_probes, [index for index, row in enumerate(rows) if row['role'] == 'probe'], 'all native probes charged once')
    for index, observation in observations.items():
        if rows[index]['role'] != 'objective':
            _require(observation['prediction'] is None, 'non-objective has no prediction')
            continue
        available = [key for key, (_, _, last) in models.items() if last < index]
        if not available:
            _require(observation['prediction'] is None, 'first objective has no invented prediction')
        else:
            model_id = max(available)
            center_id, matrix, _ = models[model_id]
            calculated = _prediction(observations[center_id], matrix, _words(observation['parameters_hex'], 7))
            _same(observation['prediction'], {'jacobian_id': model_id, 'center_id': center_id, **calculated}, 'frozen causal seven-variable prediction')
    for role, key in [('objective', 'best_objective_id'), ('probe', 'best_probe_id')]:
        choices = [index for index in observations if rows[index]['role'] == role]
        expected = min(choices, key=lambda value: _cost(observations[value]['scaled_residual'])) if choices else None
        _same(result[key], expected, 'separate best measured '+role)
    optimizer = result['optimizer']
    selected_id = result['selected_row_id']
    verification = result['verification']
    _same(sorted(verification), sorted(['returned_repeat_id', 'center_last_id', 'seed_last_id', 'returned_tighter_id']), 'four verification identities')
    confirmed = False
    if optimizer is None:
        _require(not complete and selected_id is None and all(value is None for value in verification.values()) and result['closure_candidate'] is False, 'no returned candidate fallback')
    else:
        returned = _words(optimizer['x_hex'], 7)
        _same(_hex(_vector(optimizer['x'], 7)), optimizer['x_hex'], 'actual optimizer return words')
        matches = [index for index in objectives if index in observations and observations[index]['parameters_hex'] == optimizer['x_hex']]
        _require(matches and type(selected_id) is int and selected_id == matches[-1], 'actual latest matching nonprobe return')
        chosen = observations[selected_id]
        _same(_hex(_vector(optimizer['fun'])), _hex(chosen['scaled_residual']), 'optimizer final new-goal residual')
        _vector(optimizer['grad'], 7)
        _require(type(optimizer['active_mask']) is list and len(optimizer['active_mask']) == 7 and
                 all(type(value) is int and value in (-1, 0, 1) for value in optimizer['active_mask']), 'seven-variable active mask')
        _require(type(optimizer['status']) is int and optimizer['status'] in (-2, 0, 1, 2, 3, 4) and
                 type(optimizer['success']) is bool and optimizer['success'] is (optimizer['status'] > 0) and
                 type(optimizer['message']) is str, 'genuine raw termination')
        _same(optimizer['nfev'], result['objective_requests'], 'actual objective requests')
        _same(optimizer['njev'], len(models), 'actual supplied Jacobians')
        _require(result['solver_calls'] == 1, 'single solver call')
        _same(result['termination'], {-2: 'callback-stop', 0: 'solver-limit', 1: 'stationary', 2: 'cost-stagnation', 3: 'step-stagnation', 4: 'cost-step-stagnation'}[optimizer['status']] if complete else result['termination'], 'termination classification')
        _near(optimizer['cost'], float(_cost(chosen['scaled_residual'])), 'actual solver cost metadata')
        _require(_float(optimizer['optimality'], 'optimizer optimality') >= 0, 'nonnegative optimality')
        _require(all(lo <= value <= hi for lo, value, hi in zip(lower, returned, upper)), 'returned inset bounds')
        if complete:
            _require(type(verification['returned_repeat_id']) is int and type(verification['seed_last_id']) is int,
                     'returned and seed repeat required')
        roles = [('returned_repeat_id', selected_id), ('seed_last_id', 0)]
        if chosen['prediction'] is not None:
            roles.insert(1, ('center_last_id', chosen['prediction']['center_id']))
        else:
            _require(verification['center_last_id'] is None, 'no invented prediction-center replay')
        for key, original_id in roles:
            repeat_id = verification[key]
            if repeat_id is None:
                _require(not complete, 'complete requires '+key)
                continue
            _require(type(repeat_id) is int and repeat_id in observations and rows[repeat_id]['role'] == key.removesuffix('_id').replace('_', '-')
                     and rows[repeat_id]['parent'] == original_id, 'confirmation row '+key)
            _same(observations[repeat_id]['parameters_hex'], observations[original_id]['parameters_hex'], 'frozen confirmation parameters')
            native._replay_gate(native._replay(rows[repeat_id], rows[original_id]))
        verification_ids = [index for index, row in enumerate(rows) if row['role'] not in ('seed-first', 'objective', 'probe')]
        _require(not verification_ids or verification_ids == list(range(verification_ids[0], len(rows))), 'confirmations follow all optimization work')
        expected_roles = ['returned-repeat'] + (['center-last'] if chosen['prediction'] is not None else []) + ['seed-last']
        repeat_id = verification['returned_repeat_id']
        nominal = _closed(observations[repeat_id]) if repeat_id in observations else None
        _same(result['nominal_closure'], nominal, 'same-phase nominal closure')
        tighter_id = verification['returned_tighter_id']
        if tighter_id is not None:
            expected_roles.append('returned-tighter')
            _require(nominal is True and type(tighter_id) is int and tighter_id in observations and
                     rows[tighter_id]['role'] == 'returned-tighter' and rows[tighter_id]['parent'] == repeat_id,
                     'conditional tighter result')
            _same(observations[tighter_id]['parameters_hex'], chosen['parameters_hex'], 'fixed tighter command and phase')
            agreement = [native._replay({'final_state_si': rows[repeat_id]['boundary_states_si'][i],
                                        'final_mass_kg': rows[repeat_id]['boundary_masses_kg'][i]},
                                       {'final_state_si': rows[tighter_id]['boundary_states_si'][i],
                                        'final_mass_kg': rows[tighter_id]['boundary_masses_kg'][i]}) for i in range(4)]
            numerical = all(row['position_m'] <= 10 and row['velocity_m_s'] <= Decimal.from_float(.0001) and
                            row['mass_kg'] <= Decimal.from_float(1e-6) for row in agreement)
            tighter_closed = _closed(observations[tighter_id])
            _same(result['tighter_closure'], tighter_closed, 'same-phase tighter closure')
            _same(result['numerical_agreement'], numerical, 'four-boundary numerical gates')
            _require(type(result['boundary_agreement']) is list and len(result['boundary_agreement']) == 4, 'four recorded boundary comparisons')
            for supplied_agreement, wanted_agreement in zip(result['boundary_agreement'], agreement):
                for field, wanted in wanted_agreement.items():
                    _near(supplied_agreement[field], float(wanted), 'boundary comparison '+field)
            confirmed = bool(nominal and tighter_closed and numerical)
        else:
            _require(not complete or not nominal, 'closed nominal requires tighter confirmation')
        _same([rows[index]['role'] for index in verification_ids], expected_roles[:len(verification_ids)], 'fixed conditional confirmation order')
        _same(result['closure_candidate'], confirmed if complete else False, 'confirmed orbit membership classification')
        if result['progress'] is not None:
            check_progress(result, goal, observations)
        else:
            _require(not complete, 'complete final progress report')
        for name, row_id in [('seed', 0), ('selected', selected_id), ('repeat', verification['returned_repeat_id'])]:
            if result['endpoint_diagnostics'] is not None and row_id in observations:
                check_endpoint(goal, inputs, rows[row_id], result['endpoint_diagnostics'][name])
            elif complete:
                _require(False, 'complete endpoint diagnostics')
    for index, callback in enumerate(result['callbacks']):
        row_id = callback['row_id']
        _require(type(row_id) is int and row_id in observations and rows[row_id]['role'] == 'objective' and
                 callback['index'] == index, 'actual callback objective identity')
        _same(callback['parameters_hex'], observations[row_id]['parameters_hex'], 'callback command identity')
        _same(callback['closed'], _closed(observations[row_id]), 'callback new-goal closure')
        _same(callback['stop_requested'], callback['closed'], 'callback stops only on same-phase closure')
    if optimizer is not None:
        stops = [item for item in result['callbacks'] if item['stop_requested']]
        _require((optimizer['status'] == -2) == bool(stops), 'actual callback stop status')
    _require(not complete or result['final_resources_verified'] is True, 'successful final resource verification')
    return {'schema': 'ariadna-e29-audit-v1', 'status': 'passed-orbit-evidence-only' if complete else 'passed-partial-orbit-evidence-only',
            'passed': True, 'complete': complete, 'qualification_only': result['qualification_only'], 'bundle_sha256': _pin(bundle), 'result_sha256': _pin(result),
            'native_evaluations': len(rows), 'attempted_arcs': result['attempted_arcs'],
            'initializer_attempts': result['initializer']['attempts'], 'jacobian_batches': len(batches),
            'joint_progress_passed': (result.get('progress') or {}).get('joint_progress_passed', False),
            'command_progress_passed': (result.get('progress') or {}).get('command_progress_passed', False),
            'confirmed_closure': confirmed if complete else False, 'timely': timely, 'scientific_acceptance': False,
            'model_adopted': False, 'continuous_safety_verified': False}


def audit(bundle: dict[str, Any], result: dict[str, Any], *, deadline_s: float,
          clock: Callable[[], float] = time.monotonic,
          persist: Callable[[dict[str, Any]], None] | None = None) -> dict[str, Any]:
    """Audit one saved E29 trace under a shared <=60 s monotonic budget."""
    started = _float(clock(), 'audit start')
    deadline = min(_float(deadline_s, 'audit deadline'), started+60.)
    last = started

    def tick() -> None:
        nonlocal last
        now = _float(clock(), 'audit monotonic clock')
        _require(now >= last, 'audit monotonic clock backwards')
        last = now
        if now >= deadline:
            raise TimeoutError('E29 audit deadline')

    tick()
    try:
        with localcontext() as context:
            context.prec = 90
            checked = _audit(bundle, result, tick)
        checked.update(started_monotonic_s=started, finished_monotonic_s=last, elapsed_s=last-started)
        if persist is not None:
            persist(checked)
        tick()
        return checked
    except (KeyError, TypeError, IndexError, ArithmeticError, OverflowError) as exc:
        raise ValueError(f'E29 audit: malformed evidence: {exc}') from exc

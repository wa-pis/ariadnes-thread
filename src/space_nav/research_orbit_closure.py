"""E29 one seven-variable, fixed-physics orbit-membership targeting campaign.

The native evaluator still receives the original six-control rows and fixed F0
inputs. Orbit observations are a separate layer; no retained run is implicit.
"""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
from functools import partial
from decimal import Decimal, localcontext
import math
import itertools
import time
from typing import Any

from . import research_central_response as exact
from . import research_central_trial as chart
from . import research_central_trial_native as ledger
from . import research_native_closure as native
from . import research_orbit_goal as orbit
from . import research_sensitivity as sensitivity

METHOD = orbit.METHOD
SPAN_METHOD = 'native-trf-lsmr-locality-span-v1'
EPOCH_SPAN_METHOD = 'native-trf-lsmr-epoch-span-v1'
PADDED_EXACT_EPOCH_SPAN_METHOD = 'native-trf-padded-exact-epoch-span-v1'
EPOCH_SPAN_METHODS = (EPOCH_SPAN_METHOD, PADDED_EXACT_EPOCH_SPAN_METHOD)
SPAN_METHODS = (SPAN_METHOD, *EPOCH_SPAN_METHODS)
SPAN_FACTORS = (1/64, 1/16, 1/256, 1., 1., 1/256)
SPAN_EMPIRICAL = {
    'capsule_sha256': 'e5f13f772f61c3a426bcc086b7dec3cd421580d112ba14b06301eba5f96b8d66',
    'result_sha256': '31c46068496e61a96fcd761232c47188d43b721bea90456c9523c9b900a1ad95',
    'bundle_sha256': '5865e2da682199028d4ddb0390bfc45b436338baac64490ab2943dd820375ad2'}
SETTINGS = {"method": "trf", "tr_solver": "lsmr", "loss": "linear",
            "tr_options": {"regularize": True, "damp": 0., "atol": 1e-12, "btol": 1e-12,
                           "conlim": 1e8, "maxiter": 7, "show": False},
            "x_scale": [.25, .25, .1, .25, .25, .1, .25], "ftol": 1e-8,
            "xtol": 1e-8, "gtol": 1e-8, "max_nfev": 18, "verbose": 0, "workers": None}
_ERRORS = native._ERRORS
MAX_BYTES = 16 * 1024 * 1024
CONTINUATION_REPORT_KEYS = {
    'schema', 'method', 'bundle_sha256', 'result_sha256', 'baseline_row_id',
    'selected_row_id', 'returned_repeat_id', 'baseline_phase_hex', 'returned_phase_hex',
    'baseline_scaled_residual_hex', 'returned_scaled_residual_hex',
    'baseline_cost_fraction', 'returned_cost_fraction', 'reduction_fraction',
    'changed_six_controls', 'strict_seed_interior', 'nominal_closure', 'optimizer_status',
    'optimizer_success', 'objective_requests', 'eligible', 'reason',
    'baseline_position_miss_m', 'baseline_velocity_miss_m_s', 'returned_position_miss_m',
    'returned_velocity_miss_m_s', 'nominal_mass_margin_kg', 'scientific_acceptance', 'model_adopted'}


def _continuation_source(bundle: dict[str, Any]) -> dict[str, Any]:
    """Check the bounded direct-parent proof separately from the empirical anchor."""
    _require(bundle['method'] in EPOCH_SPAN_METHODS, 'continuation requires epoch-span method')
    source = bundle['provenance']['continuation_source']
    _require(type(source) is dict and set(source) == {
        'schema', 'capsule_sha256', 'request_sha256', 'bundle_sha256', 'result_sha256',
        'audit_sha256', 'seed_row_sha256', 'seed_row_id', 'selected_row_id', 'phase_hex',
        'process_passed', 'anchor_seed', 'research_eligibility'}, 'continuation source fields')
    _require(source['schema'] == 'ariadna-e29-continuation-source-v1'
             and source['process_passed'] is True, 'successful versioned continuation source')
    for key in ('capsule_sha256', 'request_sha256', 'bundle_sha256', 'result_sha256',
                'audit_sha256', 'seed_row_sha256'):
        value = source[key]
        _require(type(value) is str and len(value) == 64
                 and all(char in '0123456789abcdef' for char in value), 'continuation pin '+key)
    seed = bundle['seed']
    _require(type(source['anchor_seed']) is dict, 'continuation immutable anchor row')
    _require(type(source['anchor_seed'].get('id')) is int, 'continuation immutable anchor identity type')
    for key in ('seed_row_id', 'selected_row_id'):
        _require(type(source[key]) is int and source[key] >= 0, 'continuation identity '+key)
    _require(type(seed['id']) is int and source['seed_row_id'] == seed['id'], 'continuation seed identity')
    _require(seed.get('role') == 'returned-repeat' and seed.get('profile') == 'nominal'
             and type(seed.get('parent')) is int and seed['parent'] == source['selected_row_id']
             and source['selected_row_id'] < source['seed_row_id'], 'continuation genuine nominal returned repeat')
    ledger._same(source['seed_row_sha256'], ledger._pin(seed), 'continuation exact working seed')
    phase = _words([source['phase_hex']], 1)[0]
    _require(0 <= phase < math.tau and phase.hex() != '-0x0.0p+0', 'canonical continuation phase')
    report = source['research_eligibility']
    _require(type(report) is dict and set(report) == CONTINUATION_REPORT_KEYS,
             'continuation eligibility report fields')
    for key, wanted in (
            ('schema', 'ariadna-e29-research-continuation-v1'),
            ('bundle_sha256', source['bundle_sha256']), ('result_sha256', source['result_sha256']),
            ('selected_row_id', source['selected_row_id']), ('returned_repeat_id', source['seed_row_id']),
            ('returned_phase_hex', source['phase_hex'])):
        ledger._same(report[key], wanted, 'continuation research join '+key)
    _require((report['method'], bundle['method']) in (
        (EPOCH_SPAN_METHOD, EPOCH_SPAN_METHOD),
        (EPOCH_SPAN_METHOD, PADDED_EXACT_EPOCH_SPAN_METHOD),
        (PADDED_EXACT_EPOCH_SPAN_METHOD, PADDED_EXACT_EPOCH_SPAN_METHOD)),
        'declared directed epoch continuation')
    for key in ('baseline_row_id', 'selected_row_id', 'returned_repeat_id'):
        _require(type(report[key]) is int and report[key] >= 0, 'continuation research identity '+key)
    _require(report['baseline_row_id'] <= report['selected_row_id'] < report['returned_repeat_id'],
             'continuation genuine objective/repeat ordering')
    for key in ('eligible', 'changed_six_controls', 'strict_seed_interior'):
        _require(report[key] is True, 'continuation research prerequisite '+key)
    for key in ('nominal_closure', 'optimizer_success', 'scientific_acceptance', 'model_adopted'):
        _require(report[key] is False, 'continuation preserves '+key)
    _require(report['reason'] is None and type(report['optimizer_status']) is int
             and report['optimizer_status'] == 0 and type(report['objective_requests']) is int
             and report['objective_requests'] == 18, 'continuation genuine fixed solver-limit')
    baseline_phase = _words([report['baseline_phase_hex']], 1)[0]
    _require(0 <= baseline_phase < math.tau and baseline_phase.hex() != '-0x0.0p+0',
             'canonical continuation baseline phase')
    costs = [orbit.exact_cost(_words(report[key], 6))
             for key in ('baseline_scaled_residual_hex', 'returned_scaled_residual_hex')]
    for key, value in zip(('baseline_cost_fraction', 'returned_cost_fraction', 'reduction_fraction'),
                          (costs[0], costs[1], costs[0]-costs[1])):
        ledger._same(report[key], str(value), 'continuation exact '+key)
    _require(costs[0] > costs[1], 'continuation positive weighted cost reduction')
    reconstructed = orbit.residual(orbit.from_record(bundle['goal']), seed['final_state_si'], phase)
    ledger._same(report['returned_scaled_residual_hex'], sensitivity.words(reconstructed['scaled_residual']),
                 'continuation exact delivered residual operands')
    for key in ('baseline_position_miss_m', 'baseline_velocity_miss_m_s',
                'returned_position_miss_m', 'returned_velocity_miss_m_s'):
        _require(sensitivity.number(report[key], key) >= 0, 'continuation nonnegative '+key)
    for key, value in (
            ('returned_position_miss_m', math.hypot(*reconstructed['residual_si'][:3])),
            ('returned_velocity_miss_m_s', math.hypot(*reconstructed['residual_si'][3:])),
            ('nominal_mass_margin_kg', float(Fraction(seed['final_mass_kg'])-Fraction(bundle['inputs']['dry_mass_kg'])))):
        ledger._same(sensitivity.number(report[key], key).hex(), value.hex(), 'continuation '+key)
    _require(report['nominal_mass_margin_kg'] > 0, 'continuation strict dry-mass margin')
    return source['anchor_seed']


def span_policy(method: str = SPAN_METHOD) -> dict[str, Any]:
    """Return the declared fixed numerical policy without changing physical inputs."""
    _require(method in SPAN_METHODS, 'known measured-span method')
    record = {'schema': 'ariadna-e29-anisotropic-policy-v1',
              'factors_hex': [float(value).hex() for value in SPAN_FACTORS],
              'ftol_hex': (1e-12).hex(), 'xtol_hex': (1e-12).hex()}
    if method in EPOCH_SPAN_METHODS:
        record.update(schema='ariadna-e29-epoch-span-policy-v1', epoch_guard_ulps_hex=(1.).hex())
    return record


def span_source(bundle: dict[str, Any]) -> None:
    """Bind the empirical ladder to the genuine restart without adopting a probe."""
    ledger._same(bundle['numerical_policy'], span_policy(bundle['method']), 'fixed anisotropic policy')
    proof = bundle['provenance']
    basis = proof['locality_basis']
    _require(type(basis) is dict and set(basis) == {
        'capsule_sha256', 'result_sha256', 'bundle_sha256', 'source_capsule_sha256',
        'source_row_id', 'source_row_sha256', 'phase_hex', 'complete', 'profile_agreement_passed'},
        'empirical locality basis schema')
    for key in ('capsule_sha256', 'result_sha256', 'bundle_sha256'):
        value = basis[key]
        _require(type(value) is str and len(value) == 64
                 and all(letter in '0123456789abcdef' for letter in value), 'empirical locality '+key)
    _require(basis['complete'] is True and basis['profile_agreement_passed'] is False,
             'complete empirical locality with preserved profile disagreement')
    anchor = _continuation_source(bundle) if 'continuation_source' in proof else bundle['seed']
    locality_source({'provenance': proof, 'seed': anchor, 'phase_hex': basis['phase_hex']})
    for key, source in (('source_capsule_sha256', 'restart_capsule_sha256'),
                        ('source_row_sha256', 'restart_seed_row_sha256'),
                        ('source_row_id', 'restart_seed_row_id')):
        _require(type(basis[key]) is type(proof[source]), 'empirical source join type')
        ledger._same(basis[key], proof[source], 'empirical source '+key)
    phase = _words([basis['phase_hex']], 1)[0]
    _require(0 <= phase < math.tau and phase.hex() != '-0x0.0p+0', 'canonical empirical source phase')
    if proof['data_profile'] == 'retained':
        for key, pin in SPAN_EMPIRICAL.items():
            ledger._same(basis[key], pin, 'fixed ADR0393 empirical '+key)



def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError("E29 " + label)


def _vector(value: Any, length: int, label: str) -> list[float]:
    _require(isinstance(value, (list, tuple)) and len(value) == length, label + " length")
    return [sensitivity.number(item, label) for item in value]


def solver_settings(method: str) -> dict[str, Any]:
    """Return the declared SciPy kwargs; each numerical method keeps its own recipe."""
    _require(method in (METHOD, *SPAN_METHODS), 'known orbit solver method')
    result = deepcopy(SETTINGS)
    if method in SPAN_METHODS:
        result.update(ftol=1e-12, xtol=1e-12)
    if method == PADDED_EXACT_EPOCH_SPAN_METHOD:
        result.update(tr_solver='exact', tr_options={})
    return result


def _solver_residual(method: str, value: Any) -> list[float]:
    """Validate the genuine solver return before exposing its six physical entries."""
    _require(method in (METHOD, *SPAN_METHODS), 'known orbit solver method')
    padded = method == PADDED_EXACT_EPOCH_SPAN_METHOD
    residual = _vector(value, 7 if padded else 6, 'returned solver residual')
    if padded:
        _require(type(value[-1]) is float and residual[-1].hex() == (0.).hex(),
                 'positive-zero solver residual padding')
    return residual[:6]


def _padded_fun(run: _OrbitRun, point: Any) -> list[float]:
    """Add the declared zero equation at the SciPy seam, with one physical call."""
    return [*run.fun(point), 0.]


def _padded_jac(run: _OrbitRun, point: Any) -> list[list[float]]:
    """Keep the physical six-by-seven ledger and append one solver-only zero row."""
    return [*run.jac(point), [0.]*7]


def _words(value: Any, length: int = 7) -> list[float]:
    _require(type(value) is list and len(value) == length, "hex vector length")
    numbers = []
    for word in value:
        _require(type(word) is str, "hex string required")
        number = sensitivity.number(float.fromhex(word), "hex word")
        _require(number.hex() == word, "canonical hex required")
        numbers.append(number)
    return numbers


def _initial_point(seed: list[float], lower: list[float], upper: list[float]) -> list[float]:
    """Reproduce pinned TRF's binary64 initial interior adjustment, not a command clip."""
    incoming = _vector(seed, 7, 'TRF incoming point')
    lo = _vector(lower, 7, 'TRF lower bounds')
    hi = _vector(upper, 7, 'TRF upper bounds')
    _require(all(a < b and a <= value <= b for value, a, b in zip(incoming, lo, hi)),
             'TRF finite feasible initial point')
    adjusted = list(incoming)
    for index, (value, a, b) in enumerate(zip(incoming, lo, hi)):
        lower_distance, upper_distance = value-a, b-value
        lower_threshold = 1e-10*max(1., abs(a))
        upper_threshold = 1e-10*max(1., abs(b))
        if lower_distance <= min(upper_distance, lower_threshold):
            adjusted[index] = a+lower_threshold
        # The pinned active-mask recipe assigns the upper side second, including
        # an exact-distance tie; both comparisons use the original point.
        if upper_distance <= min(lower_distance, upper_threshold):
            adjusted[index] = b-upper_threshold
        if adjusted[index] < a or adjusted[index] > b:
            adjusted[index] = .5*(a+b)
    _require(all(math.isfinite(value) for value in adjusted), 'TRF finite adjusted initial point')
    return adjusted


def _epoch_lower(inputs: dict[str, Any], h: list[float], lower: list[float], upper: list[float]) -> float:
    """Conservative full-ULP numerical floor; actual rounded guards remain decisive."""
    candidate = inputs['context'].get('candidate')
    _require(type(candidate) is dict, 'explicit epoch candidate')
    departure = sensitivity.number(candidate['departure_epoch_tdb_s'], 'departure TDB epoch')
    arrival = sensitivity.number(candidate['arrival_epoch_tdb_s'], 'arrival TDB epoch')
    _require(departure < arrival, 'ordered explicit TDB epochs')
    seconds = Fraction(sensitivity.number(math.nextafter(max(math.ulp(departure), math.ulp(arrival)), math.inf),
                                          'full-ULP epoch margin'))
    split_lower = float(Fraction(lower[5])-Fraction(h[5]))
    split_upper = float(Fraction(upper[5])+Fraction(h[5]))
    probe_fraction = min(Fraction(split_lower), 1-Fraction(split_upper))
    center_fraction = min(Fraction(lower[5]), 1-Fraction(upper[5]))
    _require(probe_fraction > 0 and center_fraction > 0, 'positive epoch split fractions')
    maximum = Fraction(inputs['maximum_burn_s'])
    floor = max(Fraction(lower[2]), seconds/(maximum*probe_fraction),
                seconds/(maximum*center_fraction)+Fraction(h[2]))
    return sensitivity.number(math.nextafter(exact._float(floor), math.inf), 'finite epoch floor')


def _identity(state: dict[str, Any], bundle: dict[str, Any]) -> None:
    """Retain an honest declared profile and canonical identity before domain checks."""
    _require(type(bundle) is dict and type(bundle.get('provenance')) is dict, 'declared provenance')
    profile = bundle['provenance'].get('data_profile')
    _require(profile in ('retained', 'synthetic-qualification'), 'data profile')
    state.update(bundle_sha256=ledger._pin(bundle), qualification_only=profile == 'synthetic-qualification')


def _validate(bundle: dict[str, Any]) -> tuple[orbit.OrbitGoal, list[float], list[float], list[float], list[float]]:
    span = type(bundle) is dict and bundle.get('method') in SPAN_METHODS
    fields = {"schema", "method", "inputs", "seed", "provenance", "goal"}
    _require(type(bundle) is dict and set(bundle) == fields | ({'numerical_policy'} if span else set())
             and bundle["schema"] == ('ariadna-e29-span-input-v1' if span else 'ariadna-e29-input-v1')
             and bundle["method"] in (SPAN_METHODS if span else (METHOD,)), "input schema/method")
    goal = orbit.from_record(bundle["goal"])
    _require(bundle["provenance"].get("data_profile") in ("retained", "synthetic-qualification"), "data profile")
    _require('continuation_source' not in bundle['provenance'] or bundle['method'] in EPOCH_SPAN_METHODS,
             'continuation requires epoch-span method')
    if span:
        # Original inputs stay immutable; the new numerical box is derived once
        # from physical limits, never from the historical already-inset chart.
        ledger._json(bundle)
        span_source(bundle)
        inputs, seed = bundle['inputs'], bundle['seed']
        sensitivity._validate_inputs(inputs)
        x = sensitivity.decode(seed['parameters_hex'], 'seed parameters')
        controls = chart._physical(x, inputs)
        ledger._same(sensitivity.words(controls), seed['controls_hex'], 'seed controls')
        native._validate_row(inputs, seed, {'profile': 'nominal', 'parameters_hex': seed['parameters_hex'],
                                          'controls_hex': seed['controls_hex']})
        base = [abs(v) for v in sensitivity.decode(inputs['model']['h_hex'])]
        base[1] = abs(float.fromhex(inputs['model']['u16_hex']))
        h = [float(Fraction(value)*Fraction(factor)) for value, factor in zip(base, SPAN_FACTORS)]
        _require(all(math.isfinite(value) and value > 0 for value in h), 'positive effective spans')
        lower = [math.nextafter(exact._float(Fraction(lo)+Fraction(step)), math.inf)
                 for lo, step in zip(sensitivity.LOWER, h)]
        upper = [math.nextafter(exact._float(Fraction(hi)-Fraction(step)), -math.inf)
                 for hi, step in zip(sensitivity.UPPER, h)]
        epoch_span = bundle['method'] in EPOCH_SPAN_METHODS
        if epoch_span:
            lower[2] = _epoch_lower(inputs, h, lower, upper)
        _require(all(lo < value < hi for lo, value, hi in zip(lower, x, upper)), 'seed strictly within new inset chart')
        for corner in itertools.product(*zip(lower, upper)):
            chart._physical(list(corner), inputs)
            if epoch_span:
                for axis in range(6):
                    for sign in (1, -1):
                        point = list(corner)
                        point[axis] = float(Fraction(point[axis])+sign*Fraction(h[axis]))
                        _require(sign*(Fraction(point[axis])-Fraction(corner[axis])) > 0,
                                 'noncollapsed epoch-domain probe')
                        chart._physical(point, inputs)
    else:
        old = {"schema": "ariadna-e26-input-v1", "method": native.CONTINUATION_METHOD,
               **{key: bundle[key] for key in ("inputs", "seed", "provenance")}}
        x, h, lower, upper = native._validate(old)
    phase_zero, _ = orbit.target(goal, 0.)
    fixed = sensitivity.vector(bundle["inputs"]["target_state_si"])
    _require(math.dist(phase_zero[:3], fixed[:3]) <= .001
             and math.dist(phase_zero[3:], fixed[3:]) <= 1e-6, "absolute zero-phase F0 parity")
    return goal, x, h, lower, upper


def _research_continuation(bundle: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Reconstruct the bounded report without calling the independent checker."""
    _require(type(bundle) is dict and bundle.get('method') in EPOCH_SPAN_METHODS,
             'research continuation requires epoch-span method')
    goal, incoming, _, lower, upper = _validate(bundle)
    _require(type(result) is dict and result.get('schema') == 'ariadna-e29-span-result-v1'
             and result.get('method') == bundle['method'], 'research result schema/method')
    _require(result.get('status') == 'completed' and result.get('first_error') is None
             and result.get('final_resources_verified') is True, 'complete research continuation block')
    ledger._same(result['bundle_sha256'], ledger._pin(bundle), 'research whole bundle pin')
    for key in ('provenance', 'goal'):
        ledger._same(result[key], bundle[key], 'research fixed '+key)
    ledger._same(result['context'], bundle['inputs']['context'], 'research fixed context')
    ledger._same(result['numerical_policy'], bundle['numerical_policy'], 'research fixed numerical policy')
    ledger._same(result['bounds'], {'lower_hex': sensitivity.words(lower)+[(-math.tau).hex()],
                 'upper_hex': sensitivity.words(upper)+[math.tau.hex()]}, 'research fixed numerical bounds')
    ledger._same(result['solver_settings'], solver_settings(bundle['method']),
                 'research fixed solver settings')
    for key in ('scientific_acceptance', 'model_adopted', 'continuous_safety_verified'):
        _require(result[key] is False, 'research preserves '+key)
    _require(type(result['solver_calls']) is int and result['solver_calls'] == 1, 'research one solver call')
    rows, observations = result['rows'], result['observations']
    _require(type(rows) is list and type(observations) is list and 0 < len(rows) == len(observations) <= 239,
             'research complete bounded rows/observations')
    for index, row in enumerate(rows):
        _require(type(row) is dict and type(row.get('id')) is int and row['id'] == index
                 and row.get('outcome') == 'completed', 'research contiguous complete native rows')
        _require(all(type(row.get(key)) is int and row[key] == count for key, count in
                     (('control_attempts', 1), ('attempted_arcs', 3), ('completed_arcs', 3))),
                 'research complete native work counts')
    for key, count in (('native_evaluations', len(rows)), ('control_attempts', len(rows)),
                       ('attempted_arcs', 3*len(rows)), ('completed_arcs', 3*len(rows))):
        _require(type(result[key]) is int and result[key] == count, 'research actual '+key)
    objective_ids = [index for index, row in enumerate(rows) if row['role'] == 'objective']
    count = result['objective_requests']
    _require(type(count) is int and count == len(objective_ids) and 0 < count <= 18,
             'research actual bounded objective count')
    optimizer, batches = result['optimizer'], result['jacobians']
    _require(type(optimizer) is dict and type(batches) is list and len(batches) <= 18,
             'research actual optimizer/batches')
    status = optimizer['status']
    _require(type(status) is int and status in (-2, 0, 1, 2, 3, 4)
             and type(optimizer['success']) is bool and optimizer['success'] == (status > 0),
             'research genuine optimizer status/success')
    _require(type(optimizer['nfev']) is int and optimizer['nfev'] == count
             and type(optimizer['njev']) is int and optimizer['njev'] == len(batches)
             and all(batch['status'] == 'completed' for batch in batches), 'research actual optimizer counts')
    ledger._same(result['termination'], {-2: 'callback-stop', 0: 'solver-limit', 1: 'stationary',
                 2: 'cost-stagnation', 3: 'step-stagnation', 4: 'cost-step-stagnation'}[status],
                 'research actual termination')
    selected_id, repeat_id = result['selected_row_id'], result['verification']['returned_repeat_id']
    _require(type(selected_id) is int and selected_id in objective_ids
             and type(repeat_id) is int and selected_id < repeat_id < len(rows),
             'research genuine returned objective and repeat')
    returned_q = _vector(optimizer['x'], 7, 'research returned parameters')
    ledger._same(optimizer['x_hex'], sensitivity.words(returned_q), 'research returned parameter words')
    matches = [index for index in objective_ids
               if observations[index]['parameters_hex'] == optimizer['x_hex']]
    _require(bool(matches) and selected_id == matches[-1], 'research actual final nonprobe objective')
    _require(rows[repeat_id]['role'] == 'returned-repeat' and type(rows[repeat_id]['parent']) is int
             and rows[repeat_id]['parent'] == selected_id, 'research exact repeat parent')
    phase0 = sensitivity.number(result['phase0_rad'], 'research initializer phase')
    ledger._same(result['phase0_hex'], phase0.hex(), 'research initializer phase words')

    def observation(index: int, role: str) -> dict[str, Any]:
        row, recorded = rows[index], observations[index]
        _require(type(recorded) is dict and type(recorded.get('id')) is int and recorded['id'] == index
                 and type(recorded.get('source_row_id')) is int and recorded['source_row_id'] == index
                 and recorded.get('role') == role and row['role'] == role, 'research observation identity/role')
        values = _words(recorded['parameters_hex'])
        ledger._same(sensitivity.words(_vector(recorded['parameters'], 7, 'research observation parameters')),
                     recorded['parameters_hex'], 'research observation parameter words')
        ledger._same(recorded['parameters_hex'][:6], row['parameters_hex'], 'research native parameter join')
        ledger._same(row['controls_hex'], sensitivity.words(chart._physical(values[:6], bundle['inputs'])),
                     'research actual physical commands')
        native._validate_row(bundle['inputs'], row, {'profile': 'nominal',
            'parameters_hex': recorded['parameters_hex'][:6], 'controls_hex': row['controls_hex']})
        phase = sensitivity.number(recorded['phase_rad'], 'research canonical phase')
        _require(0 <= phase < math.tau and phase.hex() != '-0x0.0p+0', 'research canonical phase domain')
        ledger._same(recorded['phase_hex'], phase.hex(), 'research canonical phase word')
        ledger._same(recorded['phase0_hex'], phase0.hex(), 'research observation initializer phase')
        ledger._same(recorded['offset_hex'], values[-1].hex(), 'research chart-local offset')
        ledger._same(recorded['sum_hex'], (phase0+values[-1]).hex(), 'research unwrapped phase sum')
        ledger._same(phase.hex(), orbit.canonical_phase(phase0, values[-1]).hex(), 'research common phase')
        reconstructed = orbit.residual(goal, row['final_state_si'], phase)
        for key, value in reconstructed.items():
            ledger._same(sensitivity.words(recorded[key]), sensitivity.words(value), 'research reconstructed '+key)
        return {**reconstructed, 'phase_hex': phase.hex()}

    baseline_id = objective_ids[0]
    baseline = observation(baseline_id, 'objective')
    predicted = _initial_point(incoming+[0.], lower+[-math.tau], upper+[math.tau])
    ledger._same(observations[baseline_id]['parameters_hex'], sensitivity.words(predicted),
                 'research first pinned TRF objective')
    ledger._same(observations[baseline_id]['offset_hex'], 0.0.hex(), 'research first fresh-phase offset')
    ledger._same(observations[baseline_id]['phase_hex'], result['phase0_hex'], 'research baseline fresh phase')
    observation(0, 'seed-first')
    for key in ('parameters_hex', 'controls_hex', 'final_state_si', 'final_mass_kg'):
        ledger._same(rows[0][key], bundle['seed'][key], 'research incoming seed first replay '+key)
    if sensitivity.words(predicted[:6]) == bundle['seed']['parameters_hex']:
        for key in ('controls_hex', 'final_state_si', 'final_mass_kg'):
            ledger._same(rows[baseline_id][key], bundle['seed'][key], 'research incoming seed baseline '+key)
    selected = observation(selected_id, 'objective')
    repeated = observation(repeat_id, 'returned-repeat')
    for key in ('parameters_hex', 'controls_hex', 'final_state_si', 'final_mass_kg',
                'boundary_states_si', 'boundary_masses_kg', 'settings'):
        ledger._same(rows[selected_id][key], rows[repeat_id][key], 'research exact returned replay '+key)
    for key in ('parameters_hex', 'phase_hex', 'phase0_hex', 'offset_hex', 'sum_hex'):
        ledger._same(observations[selected_id][key], observations[repeat_id][key], 'research repeated observation '+key)
    ledger._same(sensitivity.words(_solver_residual(bundle['method'], optimizer['fun'])),
                 sensitivity.words(selected['scaled_residual']), 'research optimizer residual operands')
    nominal = _closed(repeated)
    _require(type(result['nominal_closure']) is bool and result['nominal_closure'] == nominal,
             'research genuine nominal closure')
    baseline_cost, returned_cost = [orbit.exact_cost(item['scaled_residual']) for item in (baseline, repeated)]
    reduction = baseline_cost-returned_cost
    changed = rows[repeat_id]['controls_hex'] != bundle['seed']['controls_hex']
    interior = all(lo < value < hi for lo, value, hi in zip(lower, returned_q[:6], upper))
    reason = ('nominal-closure' if nominal else 'not-solver-limit' if status != 0 or count != 18 else
              'identical-six-controls' if not changed else 'outside-strict-interior' if not interior else
              'nonpositive-weighted-cost-reduction' if reduction <= 0 else None)
    return {'schema': 'ariadna-e29-research-continuation-v1', 'method': bundle['method'],
        'bundle_sha256': ledger._pin(bundle), 'result_sha256': ledger._pin(result),
        'baseline_row_id': baseline_id, 'selected_row_id': selected_id, 'returned_repeat_id': repeat_id,
        'baseline_phase_hex': baseline['phase_hex'], 'returned_phase_hex': repeated['phase_hex'],
        'baseline_scaled_residual_hex': sensitivity.words(baseline['scaled_residual']),
        'returned_scaled_residual_hex': sensitivity.words(repeated['scaled_residual']),
        'baseline_cost_fraction': str(baseline_cost), 'returned_cost_fraction': str(returned_cost),
        'reduction_fraction': str(reduction), 'changed_six_controls': changed,
        'strict_seed_interior': interior, 'nominal_closure': nominal, 'optimizer_status': status,
        'optimizer_success': optimizer['success'], 'objective_requests': count, 'eligible': reason is None,
        'reason': reason, 'baseline_position_miss_m': math.hypot(*baseline['residual_si'][:3]),
        'baseline_velocity_miss_m_s': math.hypot(*baseline['residual_si'][3:]),
        'returned_position_miss_m': math.hypot(*repeated['residual_si'][:3]),
        'returned_velocity_miss_m_s': math.hypot(*repeated['residual_si'][3:]),
        'nominal_mass_margin_kg': float(Fraction(rows[repeat_id]['final_mass_kg'])-Fraction(bundle['inputs']['dry_mass_kg'])),
        'scientific_acceptance': False, 'model_adopted': False}


def research_continuation(bundle: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Reconstruct SI research merit from a complete, separately audited block.

    This pure report grants no process authority or scientific acceptance. The
    caller must authenticate and independently audit the closed parent capsule.
    """
    try:
        return _research_continuation(bundle, result)
    except (KeyError, TypeError, IndexError, ArithmeticError) as exc:
        raise ValueError(f'E29 malformed continuation evidence: {exc}') from exc


def _closed(observation: dict[str, Any]) -> bool:
    values = [Fraction(v) for v in observation["residual_si"]]
    return (sum(v*v for v in values[:3]) <= Fraction(1000)**2
            and sum(v*v for v in values[3:]) <= Fraction(.01)**2)


def _prediction(center: dict[str, Any], matrix: list[list[float]], point: list[float]) -> dict[str, Any]:
    delta = [Fraction(a)-Fraction(b) for a, b in zip(point, center["parameters"])]
    response = [sum((Fraction(a)*b for a, b in zip(row, delta)), Fraction()) for row in matrix]
    baseline = [Fraction(v) for v in center["scaled_residual"]]
    predicted = [a+b for a, b in zip(baseline, response)]
    reduction = (sum(v*v for v in baseline)-sum(v*v for v in predicted))/2
    return {"center_id": center["source_row_id"], "actual_delta_hex": [float(v).hex() for v in delta],
            "response_scaled": [float(v) for v in response], "predicted_scaled": [float(v) for v in predicted],
            "predicted_reduction": float(reduction)}


def svd_report(matrix: list[list[float]], residual: list[float], scales: list[float]) -> dict[str, Any]:
    """Record scaled sensitivity factors; numerical rank is not reachability."""
    import numpy as np
    _require(np.__version__ == "1.26.4", "pinned NumPy1.26.4")
    width = len(scales)
    _require(width in (6, 7) and len(matrix) == 6, "sensitivity shape")
    for row in matrix:
        _vector(row, width, "sensitivity row")
    _vector(residual, 6, "SVD residual")
    _require(all(sensitivity.number(s, "control scale") > 0 for s in scales), "positive control scales")
    a = np.asarray(matrix, dtype=float)*np.asarray(scales, dtype=float)
    try:
        u, singular, vh = np.linalg.svd(a, full_matrices=True)
    except np.linalg.LinAlgError as exc:
        raise ValueError("E29 SVD factorization failed") from exc
    for axis in range(6):
        index = int(np.argmax(np.abs(u[:, axis])))
        if u[index, axis] < 0:
            u[:, axis] *= -1
            vh[axis, :] *= -1
    if width == 7 and vh[-1, int(np.argmax(np.abs(vh[-1])))] < 0:
        vh[-1, :] *= -1
    threshold = float(np.finfo(float).eps*max(a.shape)*singular[0])
    rank = int(np.count_nonzero(singular > threshold))
    condition = float(singular[0]/singular[-1]) if rank == 6 else None
    result = {"matrix_scaled": a.tolist(), "u": u.tolist(), "singular_values": singular.tolist(),
              "vh": vh.tolist(), "projected_residual": (u.T@np.asarray(residual)).tolist(),
              "numerical_rank": rank, "rank_threshold": threshold, "condition_number": condition,
              "condition_reason": None if rank == 6 else "zero matrix" if singular[0] == 0 else "rank deficient",
              "control_scales": list(scales), "row_scales": list(sensitivity.SCALES)}
    ledger._json(result)
    return result


def endpoint_diagnostics(goal: orbit.OrbitGoal, row: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    """Pointwise body-relative geometry and ideal fuel headroom, with units."""
    relative = [a-b for a, b in zip(row["final_state_si"], goal.body_state_si)]
    r, v = relative[:3], relative[3:]
    radius, speed = math.hypot(*r), math.hypot(*v)
    def cross(a: list[float], b: list[float]) -> list[float]:
        return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
    angular = cross(r, v)
    hnorm = math.hypot(*angular)
    normal = [math.sin(goal.raan_rad)*math.sin(goal.inclination_rad),
              -math.cos(goal.raan_rad)*math.sin(goal.inclination_rad), math.cos(goal.inclination_rad)]
    result: dict[str, Any] = {"relative_state_si": relative, "angular_momentum_m2_s": angular,
        "specific_energy_m2_s2": None, "eccentricity_vector": None, "plane_angle_rad": None,
        "radial_velocity_m_s": None, "transverse_velocity_m_s": None,
        "plane_miss_m": abs(math.fsum(a*b for a, b in zip(r, normal))),
        "mass_headroom_kg": row["final_mass_kg"]-inputs["dry_mass_kg"],
        "ideal_delta_v_headroom_m_s": None, "null_reasons": {},
        "original_f0_miss": {"position_m": math.hypot(*row["residual_si"][:3]),
                             "velocity_m_s": math.hypot(*row["residual_si"][3:])}}
    if radius > 0:
        result["specific_energy_m2_s2"] = speed*speed/2-goal.gm_m3_s2/radius
        vxh = cross(v, angular)
        result["eccentricity_vector"] = [a/goal.gm_m3_s2-b/radius for a, b in zip(vxh, r)]
        result["radial_velocity_m_s"] = math.fsum(a*b for a, b in zip(r, v))/radius
        result["transverse_velocity_m_s"] = hnorm/radius
    else:
        for field in ("specific_energy_m2_s2", "eccentricity_vector", "radial_velocity_m_s", "transverse_velocity_m_s"):
            result["null_reasons"][field] = "zero body-relative radius"
    if hnorm > 0:
        sine = math.hypot(*cross([a/hnorm for a in angular], normal))
        cosine = math.fsum(a*b/hnorm for a, b in zip(angular, normal))
        result["plane_angle_rad"] = math.atan2(sine, cosine)
    else:
        result["null_reasons"]["plane_angle_rad"] = "zero angular momentum"
    vehicle = inputs.get("native", {}).get("prior", {}).get("scenario", {}).get("spacecraft", {})
    if "isp_s" in vehicle:
        isp = sensitivity.number(vehicle["isp_s"], "Isp seconds")
        _require(isp > 0, "positive Isp")
        result["ideal_delta_v_headroom_m_s"] = 9.80665*isp*math.log(row["final_mass_kg"]/inputs["dry_mass_kg"])
    else:
        result["null_reasons"]["ideal_delta_v_headroom_m_s"] = "missing spacecraft Isp"
    ledger._json(result)
    return result


class _OrbitRun(native._Run):
    def __init__(self, bundle: dict[str, Any], state: dict[str, Any], clock: Callable[[], float],
                 persist: Callable[[dict[str, Any]], None] | None, goal: orbit.OrbitGoal) -> None:
        super().__init__(bundle, state, clock, persist)
        self.goal = goal
        self.orbit_center: dict[str, Any] | None = None

    def save(self, *, check: bool = True) -> None:
        _require(len(ledger._json(self.state).encode()) <= MAX_BYTES, "diagnostic JSON byte ceiling")
        super().save(check=check)

    def reserve(self, count: int) -> None:
        self.tick()
        _require(len(self.state["rows"])+count+4 <= 239, "native budget reserves four confirmations")

    def totals(self) -> None:
        super().totals()
        _require(len(self.state["rows"]) <= 239 and self.state["attempted_arcs"] <= 717, "239/717 work ceiling")

    def prediction(self, x: list[float]) -> None:
        # Original native rows retain their fixed six-coordinate schema. The new
        # seven-coordinate prediction is frozen separately before dispatch.
        return None

    def row7(self, q: list[float], role: str, *, parent: int | None = None,
             axis: int | None = None, sign: str | None = None, tighter: bool = False) -> dict[str, Any]:
        self.tick()
        q = _vector(q, 7, "orbit chart")
        _require(len(self.state["rows"]) < 239, "native evaluation ceiling")
        _require(-math.tau <= q[-1] <= math.tau, "unwrapped offset bounds")
        phi0 = self.state["phase0_rad"]
        phase = orbit.canonical_phase(phi0, q[-1])
        prediction = None
        batches = [b for b in self.state["jacobians"] if b["status"] == "completed"]
        if role == "objective" and batches:
            batch = batches[-1]
            center = self.state["observations"][batch["center_id"]]
            prediction = {"jacobian_id": batch["id"], **_prediction(center, batch["matrix"], q)}
            parent = center["source_row_id"]
        plan = {"source_row_id": len(self.state["rows"]), "role": role,
                "parameters": list(q), "parameters_hex": [v.hex() for v in q],
                "phase0_hex": phi0.hex(), "offset_hex": q[-1].hex(), "sum_hex": (phi0+q[-1]).hex(),
                "phase_rad": phase, "phase_hex": phase.hex(), "prediction": prediction}
        self.state["observation_plans"].append(deepcopy(plan))
        self.save()
        row = super().row(q[:6], role, parent=parent, axis=axis, sign=sign, tighter=tighter)
        observation = {"id": row["id"], **plan, **orbit.residual(self.goal, row["final_state_si"], phase)}
        _require(len(self.state["observations"]) == row["id"], "one-to-one completed observations")
        self.state["observations"].append(observation)
        for selected_role, key in (("objective", "best_objective_id"), ("probe", "best_probe_id")):
            completed = [o for o in self.state["observations"] if o["role"] == selected_role]
            self.state[key] = min(completed, key=lambda o: orbit.exact_cost(o["scaled_residual"]))["id"] if completed else None
            physical = [r for r in self.state["rows"] if r["role"] == selected_role and r["outcome"] == "completed"]
            self.state["original_f0_"+key] = min(physical, key=native._cost)["id"] if physical else None
        self.save()
        return observation

    def fun(self, x: Any) -> list[float]:
        _require(self.state["objective_requests"] < 18, "eighteen ordinary objectives")
        self.state["objective_requests"] += 1
        self.reserve(1)
        q = _vector(list(x), 7, "solver point")
        lo, hi = [_words(self.state["bounds"][key]) for key in ("lower_hex", "upper_hex")]
        _require(all(a <= v <= b for a, v, b in zip(lo, q, hi)), "solver inset bounds")
        self.orbit_center = self.row7(q, "objective")
        return list(self.orbit_center["scaled_residual"])

    def jac(self, x: Any) -> list[list[float]]:
        q = _vector(list(x), 7, "Jacobian point")
        center = self.orbit_center
        _require(center is not None and center["parameters_hex"] == [v.hex() for v in q], "Jacobian matching objective")
        _require(len(self.state["jacobians"]) < 18, "eighteen central batches")
        self.reserve(12)
        h = exact._words(self.state["h_hex"])
        plans, plus_offsets, minus_offsets = [], [], []
        for axis in range(6):
            for sign, direction in (("+", 1), ("-", -1)):
                point = list(q)
                point[axis] = float(Fraction(q[axis])+direction*h[axis])
                offset = Fraction(point[axis])-Fraction(q[axis])
                _require(offset*direction > 0, "noncollapsed actual probe")
                controls = chart._physical(point[:6], self.inputs)
                plans.append({"axis": axis, "sign": sign, "parameters_hex": [v.hex() for v in point[:6]],
                              "controls_hex": sensitivity.words(controls)})
                (plus_offsets if direction == 1 else minus_offsets).append(float(offset).hex())
        batch = {"id": len(self.state["jacobians"]), "center_id": center["source_row_id"],
                 "center_observation_id": center["id"], "status": "planned", "probe_plan": plans,
                 "probe_ids": [], "plus_offset_hex": plus_offsets, "minus_offset_hex": minus_offsets,
                 "matrix": None, "matrix_hex": None, "diagnostics": None, "first_error": None}
        self.state["jacobians"].append(batch)
        self.save()
        try:
            for plan in plans:
                point = sensitivity.decode(plan["parameters_hex"])+[q[-1]]
                self.row7(point, "probe", parent=center["source_row_id"], axis=plan["axis"], sign=plan["sign"])
            columns = []
            for axis in range(6):
                plus, minus = [self.state["observations"][i] for i in batch["probe_ids"][2*axis:2*axis+2]]
                span = Fraction(plus["parameters"][axis])-Fraction(minus["parameters"][axis])
                if self.state['method'] in SPAN_METHODS:
                    p, m = [self.state['rows'][item['source_row_id']]['final_state_si'] for item in (plus, minus)]
                    columns.append([float((Fraction(a)-Fraction(b))/(span*Fraction(scale)))
                                    for a, b, scale in zip(p, m, sensitivity.SCALES)])
                else:
                    columns.append([float((Fraction(a)-Fraction(b))/span)
                                    for a, b in zip(plus["scaled_residual"], minus["scaled_residual"])])
            columns.append([-v/s for v, s in zip(center["derivative_si_per_rad"], sensitivity.SCALES)])
            matrix = [list(row) for row in zip(*columns)]
            diagnostics = {"six": svd_report([row[:6] for row in matrix], center["scaled_residual"], self.state["solver_settings"]["x_scale"][:6]),
                           "seven": svd_report(matrix, center["scaled_residual"], self.state["solver_settings"]["x_scale"])}
            batch.update(status="completed", matrix=matrix, matrix_hex=[[v.hex() for v in row] for row in matrix],
                         diagnostics=diagnostics)
            self.save()
            return deepcopy(matrix)
        except _ERRORS as exc:
            batch.update(status="failed", first_error=f"{type(exc).__name__}: {exc}")
            self.save(check=False)
            raise

    def callback(self, intermediate_result: Any) -> None:
        q = _vector(list(getattr(intermediate_result, "x", intermediate_result)), 7, "callback point")
        words = [v.hex() for v in q]
        matches = [o for o in self.state["observations"] if o["role"] == "objective" and o["parameters_hex"] == words]
        _require(bool(matches), "callback matching nonprobe")
        chosen = matches[-1]
        closed = _closed(chosen)
        self.state["callbacks"].append({"index": len(self.state["callbacks"]), "parameters_hex": words,
            "row_id": chosen["source_row_id"], "closed": closed, "stop_requested": closed})
        self.save()
        if closed:
            raise StopIteration


def _track(baselines: list[dict[str, Any]], trials: list[dict[str, Any]], matrix: list[list[float]],
           delta: list[Fraction]) -> dict[str, Any]:
    comparisons = []
    for base, trial in zip(baselines, trials):
        r0, r1 = [[Fraction(v) for v in o["scaled_residual"]] for o in (base, trial)]
        response = [sum((Fraction(v)*d for v, d in zip(row, delta)), Fraction()) for row in matrix]
        predicted = [a+b for a, b in zip(r0, response)]
        def cost(r: list[Fraction]) -> Fraction:
            return sum((v*v for v in r), Fraction())/2
        reduction, actual = cost(r0)-cost(predicted), cost(r0)-cost(r1)
        nonregress = all(sum(Fraction(v)**2 for v in trial["residual_si"][start:start+3])
                         <= sum(Fraction(v)**2 for v in base["residual_si"][start:start+3]) for start in (0, 3))
        ratio = actual/reduction if reduction > 0 else None
        passed = bool(nonregress and actual > Fraction(1, 1000) and ratio is not None and ratio >= Fraction(1, 4))
        comparisons.append({"baseline_row_id": base["source_row_id"], "trial_row_id": trial["source_row_id"],
            "predicted_reduction": float(reduction), "actual_reduction": float(actual),
            "quality_ratio": float(ratio) if ratio is not None else None, "nonregression_both": nonregress,
            "progress_passed": passed, "prediction_reason": None if reduction > 0 else "nonpositive predicted reduction"})
    return {"comparisons": comparisons, "progress_passed": len(comparisons) == 2 and all(c["progress_passed"] for c in comparisons),
            "reason": None}


def _progress(state: dict[str, Any], goal: orbit.OrbitGoal) -> dict[str, Any]:
    selected = state["observations"][state["selected_row_id"]]
    prediction = selected["prediction"]
    center_last = state["verification"]["center_last_id"]
    if prediction is None or center_last is None:
        empty = {"comparisons": [], "progress_passed": False, "reason": "no completed prediction baseline"}
        return {"joint": deepcopy(empty), "command": deepcopy(empty), "joint_progress_passed": False, "command_progress_passed": False}
    center = state["observations"][prediction["center_id"]]
    batch = state["jacobians"][prediction["jacobian_id"]]
    bases = [center, state["observations"][center_last]]
    trials = [selected, state["observations"][state["verification"]["returned_repeat_id"]]]
    delta = [Fraction(a)-Fraction(b) for a, b in zip(selected["parameters"], center["parameters"])]
    joint = _track(bases, trials, batch["matrix"], delta)
    delivered = selected["phase_rad"]
    fixed_bases = [{**base, **orbit.residual(goal, state["rows"][base["source_row_id"]]["final_state_si"], delivered)} for base in bases]
    command = _track(fixed_bases, trials, [row[:6] for row in batch["matrix"]], delta[:6])
    return {"joint": joint, "command": command, "joint_progress_passed": joint["progress_passed"],
            "command_progress_passed": joint["progress_passed"] and command["progress_passed"]}


def _optimizer(fit: Any) -> dict[str, Any]:
    result = native._optimizer(fit)
    result["x_hex"] = [v.hex() for v in _vector(result["x"], 7, "returned parameters")]
    return result


def solve(bundle: dict[str, Any], *, factory: Callable[..., Any] | None = None, deadline_s: float,
          persist: Callable[[dict[str, Any]], None] | None = None, solver: Callable[..., Any] | None = None,
          clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Execute one E29 campaign; injected artificial boundaries use identical ledgers."""
    entered = sensitivity.number(clock(), "entry monotonic time")
    started = entered
    if type(bundle) is dict and type(bundle.get("provenance")) is dict:
        started = sensitivity.number(bundle["provenance"].get("campaign_start_s", entered), "original campaign start")
    span_mode = type(bundle) is dict and bundle.get('method') in SPAN_METHODS
    state: dict[str, Any] = {"schema": "ariadna-e29-span-result-v1" if span_mode else "ariadna-e29-native-result-v1",
        "method": bundle["method"] if span_mode else METHOD,
        "status": "preflight-refused", "first_error": None, "bundle_sha256": None, "context": None,
        "provenance": None, "goal": None, "qualification_only": True,
        "seed_parameters_hex": None, "seed_controls_hex": None, "h_hex": None, "bounds": None,
        "solver_settings": deepcopy(SETTINGS), "solver_calls": 0, "objective_requests": 0,
        "native_evaluations": 0, "control_attempts": 0, "attempted_arcs": 0, "completed_arcs": 0,
        "rows": [], "observations": [], "observation_plans": [], "jacobians": [], "callbacks": [],
        "initializer": {}, "phase0_rad": None, "phase0_hex": None, "optimizer": None,
        "selected_row_id": None, "best_objective_id": None, "best_probe_id": None,
        "original_f0_best_objective_id": None, "original_f0_best_probe_id": None,
        "verification": {key: None for key in ("returned_repeat_id", "center_last_id", "seed_last_id", "returned_tighter_id")},
        "baseline_comparisons": {}, "boundary_agreement": None, "nominal_closure": None,
        "tighter_closure": None, "numerical_agreement": None, "closure_candidate": False,
        "progress": None, "endpoint_diagnostics": None, "final_resources_verified": False, "termination": None,
        "source_sha256": {}, "resource_sha256": {}, "conda_record_sha256": {},
        "started_monotonic_s": started, "preparation_started_monotonic_s": started,
        "preparation_finished_monotonic_s": None, "collection_started_monotonic_s": None,
        "collection_finished_monotonic_s": None, "finished_monotonic_s": None,
        "preparation_elapsed_s": None, "collection_elapsed_s": None, "elapsed_s": None,
        "deadline_s": None, "preparation_deadline_s": None, "collection_deadline_s": None,
        "scientific_acceptance": False, "model_adopted": False, "continuous_safety_verified": False}
    if span_mode:
        state.update(numerical_policy=None, original_h_hex=None, base_h_hex=None,
                     coordinate_units=['rad', 'rad', 'dimensionless', 'rad', 'rad', 'dimensionless'])
        state['solver_settings'] = solver_settings(bundle['method'])
    run: _OrbitRun | None = None
    try:
        _identity(state, bundle)
        _require(0 <= started <= entered, "ordered original campaign clock")
        deadline = min(sensitivity.number(deadline_s, "native deadline"), native._deadline(started, 1320.))
        prep_cap = native._deadline(started, 120.)
        requested_prep = bundle.get("provenance", {}).get("preparation_deadline_s", prep_cap)
        state.update(deadline_s=deadline, preparation_deadline_s=min(deadline, prep_cap, sensitivity.number(requested_prep)))
        goal, x, h, lo, hi = _validate(bundle)
        q = x+[0.]
        state.update(bundle_sha256=ledger._pin(bundle), context=deepcopy(bundle["inputs"]["context"]),
            provenance=deepcopy(bundle["provenance"]), goal=goal.to_record(),
            qualification_only=bundle["provenance"]["data_profile"] == "synthetic-qualification",
            seed_parameters_hex=[v.hex() for v in q], seed_controls_hex=list(bundle["seed"]["controls_hex"]),
            h_hex=sensitivity.words(h), bounds={"lower_hex": [v.hex() for v in lo+[-math.tau]],
                                               "upper_hex": [v.hex() for v in hi+[math.tau]]})
        if span_mode:
            raw_h = bundle['inputs']['model']['h_hex']
            base_h = [abs(value) for value in sensitivity.decode(raw_h)]
            base_h[1] = abs(float.fromhex(bundle['inputs']['model']['u16_hex']))
            state.update(numerical_policy=deepcopy(bundle['numerical_policy']),
                         original_h_hex=list(raw_h), base_h_hex=sensitivity.words(base_h))
        originals = bundle["inputs"].get("native", {})
        state.update(source_sha256=deepcopy(originals.get("prior", {}).get("source_sha256", {})),
            resource_sha256=deepcopy(originals.get("preflight", {}).get("resource_sha256", {})),
            conda_record_sha256=deepcopy(originals.get("preflight", {}).get("conda_record_sha256", {})))
        run = _OrbitRun(bundle, state, clock, persist, goal)
        run.save()
        orbit.initialize(goal, bundle["seed"]["final_state_si"], tick=run.tick, trace=state["initializer"],
                         persist=lambda value: run.save())
        state.update(phase0_rad=state["initializer"]["selected_phase_rad"], phase0_hex=state["initializer"]["selected_phase_hex"])
        run.save()
        if factory is None:
            _require(not state["qualification_only"], "synthetic qualification requires explicit evaluator boundary")
            from .research_sensitivity_native import prepare_trial
            factory = prepare_trial
        evaluate, verify = factory(bundle["inputs"], state["preparation_deadline_s"])
        _require(callable(evaluate) and callable(verify), "evaluator and final verifier")
        run.evaluate = evaluate
        collection_started = run.tick()
        state.update(preparation_finished_monotonic_s=collection_started, preparation_elapsed_s=collection_started-started,
            collection_started_monotonic_s=collection_started,
            collection_deadline_s=min(deadline, native._deadline(collection_started, 1200.)), status="partial-failed")
        run.active_deadline = state["collection_deadline_s"]
        run.row7(q, "seed-first")
        first = state["rows"][0]
        for key in ("final_state_si", "residual_si", "scaled_residual"):
            ledger._same(sensitivity.words(first[key]), sensitivity.words(bundle["seed"][key]), "exact saved seed "+key)
        ledger._same(float(first["final_mass_kg"]).hex(), float(bundle["seed"]["final_mass_kg"]).hex(), "exact saved seed mass")
        run.replay("seed_first_vs_saved", first, bundle["seed"])
        if solver is None:
            import scipy
            from scipy.optimize import least_squares
            _require(scipy.__version__ == "1.17.1", "pinned SciPy1.17.1")
            solver = least_squares
        state["solver_calls"] = 1
        run.save()
        padded = state['method'] == PADDED_EXACT_EPOCH_SPAN_METHOD
        fit = solver(partial(_padded_fun, run) if padded else run.fun, q,
                     jac=partial(_padded_jac, run) if padded else run.jac,
                     bounds=(lo+[-math.tau], hi+[math.tau]), callback=run.callback,
                     **deepcopy(state['solver_settings']))
        state["optimizer"] = raw = _optimizer(fit)
        run.save()
        _require(type(raw["status"]) is int and raw["status"] in (-2, 0, 1, 2, 3, 4)
                 and type(raw["success"]) is bool and raw["success"] == (raw["status"] > 0)
                 and type(raw["message"]) is str, "genuine optimizer status")
        _require(type(raw["nfev"]) is int and raw["nfev"] == state["objective_requests"]
                 and type(raw["njev"]) is int and raw["njev"] == len(state["jacobians"]), "actual optimizer counts")
        q_final = _vector(raw["x"], 7, "returned parameters")
        returned_residual = _solver_residual(state["method"], raw["fun"])
        _vector(raw["grad"], 7, "returned gradient")
        _vector(raw["active_mask"], 7, "returned active mask")
        for key in ("cost", "optimality"):
            sensitivity.number(raw[key], "returned "+key)
        _require(all(a <= v <= b for a, v, b in zip(lo+[-math.tau], q_final, hi+[math.tau])), "returned inset bounds")
        stops = [item for item in state["callbacks"] if item["stop_requested"]]
        _require((raw["status"] == -2) == bool(stops), "callback status")
        if stops:
            _require(len(stops) == 1 and raw["x_hex"] == stops[0]["parameters_hex"], "actual callback command")
        matches = [o for o in state["observations"] if o["role"] == "objective" and o["parameters_hex"] == raw["x_hex"]]
        _require(bool(matches), "returned completed nonprobe point")
        selected = matches[-1]
        ledger._same(sensitivity.words(returned_residual), sensitivity.words(selected["scaled_residual"]), "returned orbit residual")
        state.update(selected_row_id=selected["source_row_id"], termination={-2:"callback-stop", 0:"solver-limit", 1:"stationary",
                     2:"cost-stagnation", 3:"step-stagnation", 4:"cost-step-stagnation"}[raw["status"]])
        repeated = run.row7(q_final, "returned-repeat", parent=selected["source_row_id"])
        state["verification"]["returned_repeat_id"] = repeated["source_row_id"]
        run.replay("returned_vs_selected", state["rows"][repeated["source_row_id"]], state["rows"][selected["source_row_id"]])
        if selected["prediction"] is not None:
            center = state["observations"][selected["prediction"]["center_id"]]
            center_last = run.row7(center["parameters"], "center-last", parent=center["source_row_id"])
            state["verification"]["center_last_id"] = center_last["source_row_id"]
            run.replay("center_last_vs_center", state["rows"][center_last["source_row_id"]], state["rows"][center["source_row_id"]])
        last_seed = run.row7(q, "seed-last", parent=0)
        state["verification"]["seed_last_id"] = last_seed["source_row_id"]
        run.replay("seed_last_vs_first", state["rows"][last_seed["source_row_id"]], first)
        state["nominal_closure"] = _closed(repeated)
        if state["nominal_closure"]:
            tighter = run.row7(q_final, "returned-tighter", parent=repeated["source_row_id"], tighter=True)
            state["verification"]["returned_tighter_id"] = tighter["source_row_id"]
            state["tighter_closure"] = _closed(tighter)
            nominal_row, tight_row = [state["rows"][o["source_row_id"]] for o in (repeated, tighter)]
            agreements = [sensitivity._replay({"final_state_si": nominal_row["boundary_states_si"][i], "final_mass_kg": nominal_row["boundary_masses_kg"][i]},
                {"final_state_si": tight_row["boundary_states_si"][i], "final_mass_kg": tight_row["boundary_masses_kg"][i]}) for i in range(4)]
            state["boundary_agreement"] = agreements
            state["numerical_agreement"] = (_locality_boundaries(nominal_row, tight_row)[1] if span_mode else
                all(a["position_m"] <= 10 and a["velocity_m_s"] <= .0001 and a["mass_kg"] <= 1e-6 for a in agreements))
        state["progress"] = _progress(state, goal)
        state["endpoint_diagnostics"] = {key: endpoint_diagnostics(goal, state["rows"][index], bundle["inputs"])
            for key, index in (("seed", 0), ("selected", selected["source_row_id"]), ("repeat", repeated["source_row_id"]))}
        run.save()
        run.tick()
        verify(state["collection_deadline_s"])
        run.tick()
        state["final_resources_verified"] = True
        state["closure_candidate"] = bool(state["nominal_closure"] and state["tighter_closure"] and state["numerical_agreement"])
        state["status"] = "completed"
    except _ERRORS as exc:
        state["first_error"] = state["first_error"] or f"{type(exc).__name__}: {exc}"
        state["status"] = "partial-failed" if state["rows"] else "preflight-refused"
        state["termination"] = "failed"
        state["closure_candidate"] = False
    finally:
        finished = sensitivity.number(clock(), "campaign finish")
        state["finished_monotonic_s"], state["elapsed_s"] = finished, finished-started
        if state["collection_started_monotonic_s"] is None:
            state["preparation_finished_monotonic_s"] = finished
            state["preparation_elapsed_s"] = finished-started
        else:
            state["collection_finished_monotonic_s"] = finished
            state["collection_elapsed_s"] = finished-state["collection_started_monotonic_s"]
        try:
            if run is not None:
                run.save(check=state["first_error"] is None)
            elif persist is not None:
                persist(deepcopy(state))
        except _ERRORS as exc:
            state["first_error"] = state["first_error"] or f"{type(exc).__name__}: {exc}"
            state["status"] = "partial-failed" if state["rows"] else "preflight-refused"
            state["closure_candidate"] = False
    return state


LOCALITY_METHOD = 'native-fixed-center-secant-locality-v1'
LOCALITY_FACTORS = tuple(4.**-level for level in range(7))
LOCALITY_COORDINATE_UNITS = ['rad', 'rad', 'dimensionless', 'rad', 'rad', 'dimensionless']
LOCALITY_SOURCE = {
    'restart_capsule_sha256': 'd11ba62faff1005f270c16c9568873ebc341f03e35407413dd1c65d6cb1df5f4',
    'restart_result_sha256': '0b577fb6edff58d3facd4e3ae94a10961a69845557f45640d270fb242a1b736f',
    'restart_seed_row_sha256': 'e421bb453ddf95088e746331dbe55c22f226f3c89a45a182a5a4d6344771e766',
    'restart_seed_row_id': 125, 'restart_phase_hex': '0x1.25ba519ff85e1p+1'}


def locality_source(bundle: dict[str, Any]) -> None:
    """Bind a completed, audited source; retained measurement is only ADR0391."""
    proof, seed = bundle['provenance'], bundle['seed']
    for key in ('restart_capsule_sha256', 'restart_result_sha256', 'restart_audit_sha256',
                'restart_seed_row_sha256'):
        value = proof.get(key)
        _require(type(value) is str and len(value) == 64
                 and all(letter in '0123456789abcdef' for letter in value), 'locality source pin '+key)
    _require(proof.get('restart_process_passed') is True, 'successful locality source process')
    _require(type(proof.get('restart_seed_row_id')) is int
             and proof['restart_seed_row_id'] == seed['id'], 'locality source row id')
    ledger._same(proof['restart_seed_row_sha256'], ledger._pin(seed), 'locality source row pin')
    ledger._same(proof.get('restart_phase_hex'), bundle['phase_hex'], 'locality source phase')
    if proof['data_profile'] == 'retained':
        for key, value in LOCALITY_SOURCE.items():
            ledger._same(proof[key], value, 'fixed ADR0391 locality source '+key)


def locality_plan(bundle: dict[str, Any]) -> list[dict[str, Any]]:
    """Freeze the172 physical points; original inputs, inset and h remain intact."""
    _require(set(bundle) == {'schema', 'method', 'inputs', 'seed', 'provenance', 'goal', 'phase_hex'}
             and bundle['schema'] == 'ariadna-e29-locality-input-v1'
             and bundle['method'] == LOCALITY_METHOD, 'locality input schema/method')
    old = {key: value for key, value in bundle.items() if key != 'phase_hex'}
    old.update(schema='ariadna-e29-input-v1', method=METHOD)
    _, center, spans, _, _ = _validate(old)
    locality_source(bundle)
    phase = _words([bundle['phase_hex']], 1)[0]
    _require(0 <= phase < math.tau and phase.hex() != '-0x0.0p+0', 'fixed canonical locality phase')
    _require(bundle['provenance'].get('restart_phase_hex') == bundle['phase_hex'], 'audited delivered locality phase')
    plan: list[dict[str, Any]] = []
    for profile in ('nominal', 'tighter'):
        first = len(plan)
        def point(role: str, values: list[float], *, axis: int | None = None,
                  sign: str | None = None, level: int | None = None) -> None:
            controls = chart._physical(values, bundle['inputs'])
            offset = None if axis is None else Fraction(values[axis])-Fraction(center[axis])
            _require(offset is None or offset*(1 if sign == '+' else -1) > 0, 'noncollapsed locality offset')
            plan.append({'id': len(plan), 'profile': profile, 'role': role,
                         'parent': None if role == 'locality-center-first' else first,
                         'axis': axis, 'sign': sign, 'level': level,
                         'factor_hex': None if level is None else LOCALITY_FACTORS[level].hex(),
                         'parameters_hex': [value.hex() for value in values],
                         'controls_hex': sensitivity.words(controls),
                         'actual_offset_hex': None if offset is None else float(offset).hex(),
                         'actual_offset_ratio': None if offset is None else [str(offset.numerator), str(offset.denominator)]})
        point('locality-center-first', list(center))
        for axis in range(6):
            for level in range(7):
                delta = Fraction(spans[axis])/4**level
                for sign, direction in (('+', 1), ('-', -1)):
                    values = list(center)
                    values[axis] = float(Fraction(center[axis])+direction*delta)
                    point('locality-probe', values, axis=axis, sign=sign, level=level)
        point('locality-center-last', list(center))
    _require(len(plan) == 172, 'complete locality plan')
    return plan


def _locality_contrast(a: list[Fraction], b: list[Fraction]) -> dict[str, Any]:
    differences = [left-right for left, right in zip(a, b)]
    try:
        values = [float(value) for value in differences]
    except OverflowError as exc:
        raise ValueError('E29 representable locality difference vector') from exc
    result: dict[str, Any] = {'difference_si': values, 'difference_hex': [value.hex() for value in values]}
    with localcontext() as context:
        context.prec = 90
        def norm(vector: list[Fraction]) -> Decimal:
            total = sum((Decimal(v.numerator)/Decimal(v.denominator))**2 for v in vector)
            return total.sqrt()

        def representable(value: Decimal, label: str) -> float:
            number = float(value)
            _require(math.isfinite(number) and (value == 0 or number > 0), 'representable locality '+label)
            return number

        for name, section in (('position', slice(0, 3)), ('velocity', slice(3, 6))):
            difference = norm(differences[section])
            reference = max(norm(a[section]), norm(b[section]))
            result[name] = {'difference_norm': representable(difference, 'difference norm'),
                            'reference_norm': representable(reference, 'reference norm'),
                            'relative': representable(difference/reference, 'relative ratio') if reference else None,
                            'reason': None if reference else 'zero-reference'}
    return result


def _locality_boundaries(first: dict[str, Any], last: dict[str, Any]) -> tuple[list[dict[str, float]], bool]:
    values = [sensitivity._replay({'final_state_si': a, 'final_mass_kg': mass_a},
                                  {'final_state_si': b, 'final_mass_kg': mass_b})
              for a, b, mass_a, mass_b in zip(first['boundary_states_si'], last['boundary_states_si'],
                                              first['boundary_masses_kg'], last['boundary_masses_kg'])]
    passed = all(
        sum((Fraction(a)-Fraction(b))**2 for a, b in zip(left[:3], right[:3])) <= 100
        and sum((Fraction(a)-Fraction(b))**2 for a, b in zip(left[3:], right[3:])) <= Fraction(.0001)**2
        and abs(Fraction(mass_a)-Fraction(mass_b)) <= Fraction(1e-6)
        for left, right, mass_a, mass_b in zip(first['boundary_states_si'], last['boundary_states_si'],
                                              first['boundary_masses_kg'], last['boundary_masses_kg']))
    return values, passed


def locality_diagnostics(state: dict[str, Any]) -> dict[str, Any]:
    """Reconstruct empirical secants from valid retained observations, including a partial prefix."""
    result: dict[str, Any] = {'columns': [], 'profile_contrasts': [], 'center_replays': [],
                              'profile_boundary_comparisons': []}
    valid = {item['source_row_id'] for item in state['observations']}
    rows = state['rows']
    exact_columns: dict[tuple[str, int, int], list[Fraction]] = {}
    for profile, first in (('nominal', 0), ('tighter', 86)):
        if first not in valid:
            continue
        center = rows[first]
        for axis in range(6):
            for level in range(7):
                plus_id = first+1+axis*14+level*2
                minus_id = plus_id+1
                if plus_id not in valid or minus_id not in valid:
                    continue
                plus, minus = rows[plus_id], rows[minus_id]
                origin = Fraction(float.fromhex(center['parameters_hex'][axis]))
                p = Fraction(float.fromhex(plus['parameters_hex'][axis]))
                m = Fraction(float.fromhex(minus['parameters_hex'][axis]))
                f0, fp, fm = [[Fraction(value) for value in row['final_state_si']]
                              for row in (center, plus, minus)]
                vectors = {'forward': [(a-b)/(p-origin) for a, b in zip(fp, f0)],
                           'backward': [(a-b)/(origin-m) for a, b in zip(f0, fm)],
                           'central': [(a-b)/(p-m) for a, b in zip(fp, fm)]}
                column: dict[str, Any] = {'profile': profile, 'axis': axis, 'level': level,
                    'factor_hex': LOCALITY_FACTORS[level].hex(), 'center_row_id': first,
                    'plus_row_id': plus_id, 'minus_row_id': minus_id}
                for name, vector in vectors.items():
                    values = [float(value) for value in vector]
                    column[name+'_si'], column[name+'_hex'] = values, [value.hex() for value in values]
                column['one_sided_difference'] = _locality_contrast(vectors['forward'], vectors['backward'])
                previous = exact_columns.get((profile, axis, level-1))
                column['successive_level_difference'] = None if previous is None else _locality_contrast(vectors['central'], previous)
                exact_columns[profile, axis, level] = vectors['central']
                result['columns'].append(column)
        last = first+85
        if last in valid:
            boundaries, passed = _locality_boundaries(center, rows[last])
            result['center_replays'].append({'profile': profile, 'first_row_id': first,
                'last_row_id': last, 'boundaries': boundaries, 'agreement_passed': passed})
    for axis in range(6):
        for level in range(7):
            nominal, tighter = [exact_columns.get((profile, axis, level)) for profile in ('nominal', 'tighter')]
            if nominal is not None and tighter is not None:
                result['profile_contrasts'].append({'axis': axis, 'level': level,
                    'factor_hex': LOCALITY_FACTORS[level].hex(), 'nominal_plus_row_id': 1+axis*14+level*2,
                    'tighter_plus_row_id': 87+axis*14+level*2,
                    'central_difference': _locality_contrast(nominal, tighter)})
    for first in range(86):
        if first in valid and first+86 in valid:
            boundaries, passed = _locality_boundaries(rows[first], rows[first+86])
            result['profile_boundary_comparisons'].append({'nominal_row_id': first, 'tighter_row_id': first+86,
                'boundaries': boundaries, 'agreement_passed': passed})
    ledger._json(result)
    return result


class _LocalityRun(native._Run):
    def save(self, *, check: bool = True) -> None:
        _require(len(ledger._json(self.state).encode()) <= MAX_BYTES, 'locality diagnostic byte ceiling')
        if self.state['plan_sha256'] is not None:
            ledger._same(ledger._pin(self.state['plan']), self.state['plan_sha256'], 'immutable locality plan')
        super().save(check=check)

    def totals(self) -> None:
        super().totals()
        _require(len(self.state['rows']) <= 172 and self.state['attempted_arcs'] <= 516, '172/516 locality ceiling')


def collect_locality(bundle: dict[str, Any], *, factory: Callable[..., Any] | None = None,
                     deadline_s: float, persist: Callable[[dict[str, Any]], None] | None = None,
                     clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Collect one fixed-center, fixed-phase quarter ladder; never optimize or initialize phase."""
    entered = sensitivity.number(clock(), 'locality entry')
    started = sensitivity.number(bundle.get('provenance', {}).get('campaign_start_s', entered), 'locality start')
    state: dict[str, Any] = {'schema': 'ariadna-e29-locality-result-v1', 'method': LOCALITY_METHOD,
        'status': 'preflight-refused', 'first_error': None, 'bundle_sha256': None,
        'context': None, 'provenance': None, 'goal': None, 'qualification_only': True,
        'phase_hex': None, 'phase_rad': None, 'target_state_si': None,
        'target_phase_column_si_per_rad': None, 'target_phase_column_hex': None,
        'coordinate_units': list(LOCALITY_COORDINATE_UNITS), 'h_hex': None, 'bounds': None,
        'plan': [], 'plan_sha256': None, 'rows': [], 'observations': [], 'diagnostics': None,
        'seed_replay': None, 'solver_calls': 0, 'initializer_calls': 0, 'optimizer': None,
        'native_evaluations': 0, 'control_attempts': 0, 'attempted_arcs': 0, 'completed_arcs': 0,
        'final_resources_verified': False, 'closure_candidate': False, 'scientific_acceptance': False,
        'model_adopted': False, 'continuous_safety_verified': False,
        'source_sha256': {}, 'resource_sha256': {}, 'conda_record_sha256': {},
        'started_monotonic_s': started, 'preparation_started_monotonic_s': started,
        'preparation_finished_monotonic_s': None, 'collection_started_monotonic_s': None,
        'collection_finished_monotonic_s': None, 'finished_monotonic_s': None,
        'preparation_elapsed_s': None, 'collection_elapsed_s': None, 'elapsed_s': None,
        'deadline_s': None, 'preparation_deadline_s': None, 'collection_deadline_s': None}
    run: _LocalityRun | None = None
    try:
        _identity(state, bundle)
        _require(0 <= started <= entered, 'ordered locality original clock')
        deadline = min(sensitivity.number(deadline_s, 'locality native deadline'), native._deadline(started, 7200.))
        state.update(deadline_s=deadline, preparation_deadline_s=min(deadline, native._deadline(started, 120.),
            sensitivity.number(bundle['provenance'].get('preparation_deadline_s', native._deadline(started, 120.)))))
        plan = locality_plan(bundle)
        goal = orbit.from_record(bundle['goal'])
        phase = float.fromhex(bundle['phase_hex'])
        target, derivative = orbit.target(goal, phase)
        old = {key: value for key, value in bundle.items() if key != 'phase_hex'}
        old.update(schema='ariadna-e29-input-v1', method=METHOD)
        _, _, h, lo, hi = _validate(old)
        state.update(bundle_sha256=ledger._pin(bundle), context=deepcopy(bundle['inputs']['context']),
            provenance=deepcopy(bundle['provenance']), goal=deepcopy(bundle['goal']),
            qualification_only=bundle['provenance']['data_profile'] == 'synthetic-qualification',
            phase_hex=bundle['phase_hex'], phase_rad=phase, target_state_si=target,
            target_phase_column_si_per_rad=[-value for value in derivative],
            target_phase_column_hex=[(-value).hex() for value in derivative],
            h_hex=sensitivity.words(h), bounds={'lower_hex': sensitivity.words(lo), 'upper_hex': sensitivity.words(hi)},
            plan=plan, plan_sha256=ledger._pin(plan))
        originals = bundle['inputs'].get('native', {})
        for key, parent in (('source_sha256', 'prior'), ('resource_sha256', 'preflight'), ('conda_record_sha256', 'preflight')):
            state[key] = deepcopy(originals.get(parent, {}).get(key, {}))
        run = _LocalityRun(bundle, state, clock, persist)
        run.save()  # The maintained entry durably publishes the whole plan before factory admission.
        if factory is None:
            _require(not state['qualification_only'], 'synthetic locality requires explicit evaluator boundary')
            from .research_sensitivity_native import prepare_trial
            factory = prepare_trial
        evaluate, verify = factory(bundle['inputs'], state['preparation_deadline_s'])
        _require(callable(evaluate) and callable(verify), 'locality evaluator and final verifier')
        run.evaluate = evaluate
        collection = run.tick()
        state.update(preparation_finished_monotonic_s=collection, preparation_elapsed_s=collection-started,
            collection_started_monotonic_s=collection,
            collection_deadline_s=min(deadline, native._deadline(collection, 7080.)), status='partial-failed')
        run.active_deadline = state['collection_deadline_s']
        for item in plan:
            run.save()
            row = run.row(sensitivity.decode(item['parameters_hex']), item['role'], parent=item['parent'],
                          axis=item['axis'], sign=item['sign'], tighter=item['profile'] == 'tighter')
            state['observations'].append({'id': row['id'], 'source_row_id': row['id'], 'profile': row['profile'],
                'phase_rad': phase, 'phase_hex': phase.hex(), **orbit.residual(goal, row['final_state_si'], phase)})
            if item['id'] == 0:
                state['seed_replay'] = sensitivity._replay(row, bundle['seed'])
                sensitivity._check_replay(row, bundle['seed'])
            run.save()
        run.tick()
        verify(state['collection_deadline_s'])
        run.tick()
        state.update(final_resources_verified=True, status='completed')
    except _ERRORS as exc:
        state['first_error'] = state['first_error'] or f'{type(exc).__name__}: {exc}'
        state['status'] = 'partial-failed' if state['rows'] else 'preflight-refused'
    finally:
        finished = sensitivity.number(clock(), 'locality finish')
        state['finished_monotonic_s'], state['elapsed_s'] = finished, finished-started
        if state['collection_started_monotonic_s'] is None:
            state['preparation_finished_monotonic_s'] = finished
            state['preparation_elapsed_s'] = finished-started
        else:
            state['collection_finished_monotonic_s'] = finished
            state['collection_elapsed_s'] = finished-state['collection_started_monotonic_s']
        try:
            state['diagnostics'] = locality_diagnostics(state)
            if run is not None:
                run.save(check=state['first_error'] is None)
            elif persist is not None:
                persist(deepcopy(state))
        except _ERRORS as exc:
            state['first_error'] = state['first_error'] or f'{type(exc).__name__}: {exc}'
            state['status'] = 'partial-failed' if state['rows'] else 'preflight-refused'
    return state

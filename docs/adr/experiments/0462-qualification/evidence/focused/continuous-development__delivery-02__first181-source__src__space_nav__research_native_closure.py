"""One fixed full-force central-Jacobian TRF campaign; no physical adoption.

Native imports are lazy. Injection replaces only preparation/evaluation or the
single SciPy call; all admission, trace, work, replay and clock checks remain.
"""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
import itertools
import math
from numbers import Integral, Real
import time
from typing import Any

from . import research_central_response as exact
from . import research_central_trial as chart
from . import research_central_trial_native as ledger
from . import research_sensitivity as sensitivity

METHOD = 'native-trf-central-full-v1'
CONTINUATION_METHOD = 'native-trf-central-continuation-v1'
_SETTINGS = {'method': 'trf', 'tr_solver': 'exact', 'loss': 'linear',
             'x_scale': [.25, .25, .1, .25, .25, .1],
             'ftol': 1e-8, 'xtol': 1e-8, 'gtol': 1e-8, 'max_nfev': 40}
_ERRORS = (*ledger._ERRORS, AttributeError, StopIteration)


def _require(value: bool, label: str) -> None:
    if not value:
        raise ValueError('E26 '+label)


def _deadline(start: float, duration: float) -> float:
    cap = start+duration
    if Fraction(cap)-Fraction(start) > Fraction(duration):
        cap = math.nextafter(cap, -math.inf)
    return cap


def _method(bundle: dict[str, Any]) -> str:
    if type(bundle) is dict and 'method' in bundle:
        _require(bundle['method'] == CONTINUATION_METHOD, 'fixed continuation method')
        return CONTINUATION_METHOD
    return METHOD


def _closed(row: dict[str, Any]) -> bool:
    residual = exact._numbers(row['residual_si'])
    return (sum(v*v for v in residual[:3]) <= Fraction(1000)**2
            and sum(v*v for v in residual[3:]) <= Fraction(.01)**2)


def _cost(row: dict[str, Any]) -> Fraction:
    return sum((v*v for v in exact._numbers(row['scaled_residual'])), Fraction())/2


def _validate(bundle: dict[str, Any]) -> tuple[list[float], list[float], list[float], list[float]]:
    _require(type(bundle) is dict and set(bundle)-{'method'} == {'schema', 'inputs', 'seed', 'provenance'}
             and bundle['schema'] == 'ariadna-e26-input-v1', 'input schema')
    _method(bundle)
    ledger._json(bundle)
    inputs, seed = bundle['inputs'], bundle['seed']
    sensitivity._validate_inputs(inputs)
    _require(type(bundle['provenance']) is dict and bool(bundle['provenance']), 'authenticated provenance')
    x = sensitivity.decode(seed['parameters_hex'], 'seed parameters')
    controls = chart._physical(x, inputs)
    ledger._same(sensitivity.words(controls), seed['controls_hex'], 'seed controls')
    _validate_row(inputs, seed, {'profile': 'nominal', 'parameters_hex': seed['parameters_hex'],
                               'controls_hex': seed['controls_hex']})
    h = [abs(v) for v in sensitivity.decode(inputs['model']['h_hex'])]
    h[1] = abs(float.fromhex(inputs['model']['u16_hex']))
    lower = [math.nextafter(exact._float(Fraction(lo)+Fraction(step)), math.inf)
             for lo, step in zip(sensitivity.LOWER, h)]
    upper = [math.nextafter(exact._float(Fraction(hi)-Fraction(step)), -math.inf)
             for hi, step in zip(sensitivity.UPPER, h)]
    _require(all(lo < value < hi for lo, value, hi in zip(lower, x, upper)), 'seed strictly within inset chart')
    for corner in itertools.product(*zip(lower, upper)):
        chart._physical(list(corner), inputs)
    return x, h, lower, upper


def _validate_row(inputs: dict[str, Any], row: dict[str, Any], point: dict[str, Any]) -> None:
    for key, value in point.items():
        ledger._same(row.get(key), value, 'frozen row '+key)
    _require(all(type(row.get(key)) is int and row[key] == expected for key, expected in
                 (('control_attempts', 1), ('attempted_arcs', 3), ('completed_arcs', 3))), 'complete row counts')
    _require(row.get('outcome') == 'completed' and not row.get('reason') and not row.get('error'), 'complete native row')
    ledger._same(row['settings'], inputs['settings'][point['profile']], 'numerical settings')
    if 'actual_profile' in row:
        ledger._same(row['actual_profile'], point['profile'], 'actual profile')
    final = sensitivity.vector(row['final_state_si'])
    residual = [a-b for a, b in zip(final, inputs['target_state_si'])]
    scaled = [v/unit for v, unit in zip(residual, sensitivity.SCALES)]
    for key, value in (('residual_si', residual), ('scaled_residual', scaled)):
        ledger._same(sensitivity.words(row[key]), sensitivity.words(value), key+' words')
    states = row['boundary_states_si']
    _require(type(states) is list and len(states) == 4, 'four boundary states')
    for state in states:
        sensitivity.vector(state)
    ledger._same(sensitivity.words(states[-1]), sensitivity.words(final), 'last boundary state')
    initial = inputs['context'].get('initial_state')
    if initial is not None:
        ledger._same(sensitivity.words(states[0]), sensitivity.words(
            [*initial['position_m'], *initial['velocity_m_s']]), 'initial boundary state')
    ledger._mass_ledger(inputs, row)
    _require(all(mass > inputs['dry_mass_kg'] for mass in row['boundary_masses_kg']),
             'strict physical dry-mass floor')


def _snapshot(value: Any) -> Any:
    if value is None or type(value) in (str, bool):
        return value
    if isinstance(value, Integral):
        return int(value)
    if isinstance(value, Real):
        number = float(value)
        return number if math.isfinite(number) else {'nonfinite': number.hex()}
    return {'unsupported_type': type(value).__name__}


def _optimizer(fit: Any) -> dict[str, Any]:
    result = {key: _snapshot(getattr(fit, key, None)) for key in
              ('cost', 'optimality', 'status', 'success', 'message', 'nfev', 'njev')}
    for key in ('x', 'fun', 'grad', 'active_mask'):
        value = getattr(fit, key, None)
        try:
            result[key] = [_snapshot(v) for v in value]
        except TypeError:
            result[key] = None
    try:
        result['x_hex'] = sensitivity.words(sensitivity.vector(result['x']))
    except (ValueError, TypeError):
        result['x_hex'] = None
    return result


class _Run:
    def __init__(self, bundle: dict[str, Any], state: dict[str, Any], clock: Callable[[], float],
                 persist: Callable[[dict[str, Any]], None] | None) -> None:
        self.bundle, self.state, self.clock, self.persist = bundle, state, clock, persist
        self.inputs = bundle['inputs']
        self.frozen = ledger._json(bundle)
        self.last = state['started_monotonic_s']
        self.active_deadline = state['preparation_deadline_s']
        self.evaluate: Callable[..., Any] | None = None
        self.center: dict[str, Any] | None = None

    def tick(self) -> float:
        now = sensitivity.number(self.clock(), 'monotonic clock')
        _require(now >= self.last, 'monotonic clock moved backwards')
        self.last = now
        if now >= self.active_deadline:
            raise TimeoutError('E26 shared phase deadline')
        return now

    def save(self, *, check: bool = True) -> None:
        if check:
            self.tick()
        ledger._same(ledger._json(self.bundle), self.frozen, 'frozen input bundle')
        if self.persist is not None:
            self.persist(deepcopy(self.state))
        ledger._same(ledger._json(self.bundle), self.frozen, 'inputs after durable write')
        if check:
            self.tick()

    def reserve(self, count: int) -> None:
        self.tick()
        _require(len(self.state['rows'])+count+4 <= 285, 'native budget must reserve four confirmations')

    def totals(self) -> None:
        state = self.state
        for key, cap in (('control_attempts', 1), ('attempted_arcs', 3), ('completed_arcs', 3)):
            values = [row.get(key) for row in state['rows']]
            _require(all(type(v) is int and 0 <= v <= cap for v in values), 'valid partial '+key)
            state[key] = sum(values)
        _require(all(row['completed_arcs'] <= row['attempted_arcs'] for row in state['rows']), 'partial arc ordering')
        _require(state['attempted_arcs'] <= 855, 'attempted arc ceiling')

    def prediction(self, x: list[float]) -> dict[str, Any] | None:
        batches = [item for item in self.state['jacobians'] if item['status'] == 'completed']
        if not batches:
            return None
        batch = batches[-1]
        center = self.state['rows'][batch['center_id']]
        delta = [Fraction(a)-b for a, b in zip(x, exact._words(center['parameters_hex']))]
        matrix = [exact._words(row) for row in batch['matrix_hex']]
        response = [sum((a*b for a, b in zip(row, delta)), Fraction()) for row in matrix]
        baseline = exact._numbers(center['scaled_residual'])
        predicted = [a+b for a, b in zip(baseline, response)]
        reduction = (sum(v*v for v in baseline)-sum(v*v for v in predicted))/2
        return {'jacobian_id': batch['id'], 'center_id': center['id'],
                'actual_delta_hex': sensitivity.words([exact._float(v) for v in delta]),
                'response_scaled': [exact._float(v) for v in response],
                'predicted_scaled': [exact._float(v) for v in predicted],
                'predicted_reduction': exact._float(reduction)}

    def row(self, x: list[float], role: str, *, parent: int | None = None,
            axis: int | None = None, sign: str | None = None, tighter: bool = False) -> dict[str, Any]:
        self.tick()
        _require(len(self.state['rows']) < 285, 'native evaluation ceiling')
        x = sensitivity.vector(x)
        command = chart._physical(x, self.inputs)
        prediction = self.prediction(x) if role == 'objective' else None
        point = {'id': len(self.state['rows']), 'index': len(self.state['rows']), 'role': role,
                 'profile': 'tighter' if tighter else 'nominal',
                 'parent': prediction['center_id'] if prediction is not None else parent,
                 'axis': axis, 'sign': sign, 'parameters': x, 'parameters_hex': sensitivity.words(x),
                 'controls': command, 'controls_hex': sensitivity.words(command),
                 'prediction': prediction, 'prediction_reason': None if prediction is not None else
                 ('no completed central batch' if role == 'objective' else 'not a solver objective')}
        started = self.tick()
        row = {**deepcopy(point), 'started_monotonic_s': started,
               'control_attempts': 0, 'attempted_arcs': 0, 'completed_arcs': 0, 'outcome': 'attempted'}
        self.state['rows'].append(row)
        self.state['native_evaluations'] = len(self.state['rows'])
        if role == 'probe':
            batch = self.state['jacobians'][-1]
            _require(batch['status'] == 'planned' and batch['center_id'] == parent, 'active probe batch')
            batch['probe_ids'].append(row['id'])
        self.save()
        failure: BaseException | None = None
        try:
            _require(self.evaluate is not None, 'prepared evaluator')
            self.evaluate(row, self.state['collection_deadline_s'])
            self.tick()
            ledger._same(ledger._json(self.bundle), self.frozen, 'evaluated input bundle')
            _validate_row(self.inputs, row, point)
            if role in ('objective', 'probe'):
                key = 'best_objective_id' if role == 'objective' else 'best_probe_id'
                old = self.state[key]
                if old is None or _cost(row) < _cost(self.state['rows'][old]):
                    self.state[key] = row['id']
        except _ERRORS as exc:
            row['error'] = f'{type(exc).__name__}: {exc}'
            self.state['first_error'] = self.state['first_error'] or row['error']
            failure = exc
        finally:
            row['finished_monotonic_s'] = sensitivity.number(self.clock(), 'row finish')
            row['elapsed_s'] = row['finished_monotonic_s']-started
            try:
                self.totals()
                self.save(check=failure is None)
            except _ERRORS as exc:
                self.state['first_error'] = self.state['first_error'] or f'{type(exc).__name__}: {exc}'
                failure = failure or exc
        if failure is not None:
            raise failure
        return row

    def fun(self, x: Any) -> list[float]:
        cap = self.state['solver_settings']['max_nfev']
        _require(self.state['objective_requests'] < cap,
                 'eighteen solver residual requests' if cap == 18 else 'forty solver residual requests')
        self.state['objective_requests'] += 1
        self.reserve(1)
        values = sensitivity.vector(list(x))
        lower, upper = [sensitivity.decode(self.state['bounds'][key]) for key in ('lower_hex', 'upper_hex')]
        _require(all(lo <= v <= hi for v, lo, hi in zip(values, lower, upper)), 'solver inset bounds')
        row = self.row(values, 'objective')
        self.center = row
        return list(row['scaled_residual'])

    def jac(self, x: Any) -> list[list[float]]:
        values = sensitivity.vector(list(x))
        _require(self.center is not None and self.center['parameters_hex'] == sensitivity.words(values),
                 'Jacobian matching completed nonprobe center')
        _require(len(self.state['jacobians']) < 20, 'twenty central batches')
        self.reserve(12)
        center = self.center
        h = exact._words(self.state['h_hex'])
        plans, plus_offsets, minus_offsets = [], [], []
        for axis in range(6):
            for sign, direction in (('+', 1), ('-', -1)):
                point = list(values)
                point[axis] = exact._float(Fraction(values[axis])+direction*h[axis])
                offset = Fraction(point[axis])-Fraction(values[axis])
                _require(offset*direction > 0, 'noncollapsed central probe')
                commands = chart._physical(point, self.inputs)
                plans.append({'axis': axis, 'sign': sign, 'parameters_hex': sensitivity.words(point),
                              'controls_hex': sensitivity.words(commands)})
                (plus_offsets if direction == 1 else minus_offsets).append(exact._float(offset).hex())
        batch = {'id': len(self.state['jacobians']), 'center_id': center['id'], 'status': 'planned',
                 'probe_plan': plans, 'probe_ids': [], 'plus_offset_hex': plus_offsets,
                 'minus_offset_hex': minus_offsets, 'matrix': None, 'matrix_hex': None, 'first_error': None}
        self.state['jacobians'].append(batch)
        self.save()
        try:
            for point in plans:
                self.row(sensitivity.decode(point['parameters_hex']), 'probe', parent=center['id'],
                         axis=point['axis'], sign=point['sign'])
            columns = []
            for axis in range(6):
                plus, minus = [self.state['rows'][i] for i in batch['probe_ids'][2*axis:2*axis+2]]
                span = exact._words(plus['parameters_hex'])[axis]-exact._words(minus['parameters_hex'])[axis]
                columns.append([exact._float((a-b)/span) for a, b in zip(
                    exact._numbers(plus['scaled_residual']), exact._numbers(minus['scaled_residual']))])
            matrix = [list(row) for row in zip(*columns)]
            batch.update(status='completed', matrix=matrix, matrix_hex=[sensitivity.words(row) for row in matrix])
            self.save()
            return deepcopy(matrix)
        except _ERRORS as exc:
            batch.update(status='failed', first_error=f'{type(exc).__name__}: {exc}')
            self.save(check=False)
            raise

    def callback(self, intermediate_result: Any) -> None:
        values = sensitivity.vector(list(getattr(intermediate_result, 'x', intermediate_result)))
        words = sensitivity.words(values)
        matches = [row for row in self.state['rows'] if row['role'] == 'objective'
                   and row['outcome'] == 'completed' and row['parameters_hex'] == words]
        _require(bool(matches), 'callback matching nonprobe objective')
        row = matches[-1]
        closed = _closed(row)
        self.state['callbacks'].append({'index': len(self.state['callbacks']), 'parameters_hex': words,
                                       'row_id': row['id'], 'closed': closed, 'stop_requested': closed})
        self.save()
        if closed:
            raise StopIteration

    def replay(self, name: str, first: dict[str, Any], second: dict[str, Any]) -> None:
        sensitivity._check_replay(first, second)
        self.state['baseline_comparisons'][name] = sensitivity._replay(first, second)


def solve(bundle: dict[str, Any], *, factory: Callable[..., Any] | None = None, deadline_s: float,
          persist: Callable[[dict[str, Any]], None] | None = None, solver: Callable[..., Any] | None = None,
          clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Run exactly one native TRF solve; retain all partial evidence without retry."""
    started = sensitivity.number(clock(), 'campaign start')
    state: dict[str, Any] = {'schema': 'ariadna-e26-native-result-v1', 'method': METHOD,
        'status': 'preflight-refused', 'first_error': None, 'bundle_sha256': None, 'context': None,
        'provenance': None, 'seed_parameters_hex': None, 'seed_controls_hex': None, 'h_hex': None,
        'bounds': None, 'solver_settings': deepcopy(_SETTINGS), 'solver_calls': 0, 'objective_requests': 0,
        'native_evaluations': 0, 'control_attempts': 0, 'attempted_arcs': 0, 'completed_arcs': 0,
        'rows': [], 'jacobians': [], 'callbacks': [], 'optimizer': None, 'selected_row_id': None,
        'best_objective_id': None, 'best_probe_id': None,
        'verification': {key: None for key in ('returned_repeat_id', 'center_last_id', 'seed_last_id', 'returned_tighter_id')},
        'baseline_comparisons': {}, 'boundary_agreement': None, 'nominal_closure': None,
        'tighter_closure': None, 'numerical_agreement': None, 'closure_candidate': False,
        'final_resources_verified': False, 'termination': None,
        'source_sha256': {}, 'resource_sha256': {}, 'conda_record_sha256': {},
        'started_monotonic_s': started, 'preparation_started_monotonic_s': started,
        'preparation_finished_monotonic_s': None, 'collection_started_monotonic_s': None,
        'collection_finished_monotonic_s': None, 'finished_monotonic_s': None,
        'preparation_elapsed_s': None, 'collection_elapsed_s': None, 'elapsed_s': None,
        'deadline_s': None, 'preparation_deadline_s': None, 'collection_deadline_s': None,
        'scientific_acceptance': False, 'model_adopted': False, 'continuous_safety_verified': False}
    run: _Run | None = None
    try:
        deadline = min(sensitivity.number(deadline_s, 'native deadline'), _deadline(started, 1320.))
        state.update(deadline_s=deadline, preparation_deadline_s=min(deadline, _deadline(started, 120.)))
        method = _method(bundle)
        settings = deepcopy(_SETTINGS)
        if method == CONTINUATION_METHOD:
            settings['max_nfev'] = 18
        state.update(method=method, solver_settings=settings)
        x, h, lower, upper = _validate(bundle)
        state.update(bundle_sha256=ledger._pin(bundle), context=deepcopy(bundle['inputs']['context']),
            provenance=deepcopy(bundle['provenance']), seed_parameters_hex=sensitivity.words(x),
            seed_controls_hex=list(bundle['seed']['controls_hex']), h_hex=sensitivity.words(h),
            bounds={'lower_hex': sensitivity.words(lower), 'upper_hex': sensitivity.words(upper)})
        native = bundle['inputs'].get('native', {})
        state.update(source_sha256=deepcopy(native.get('prior', {}).get('source_sha256', {})),
            resource_sha256=deepcopy(native.get('preflight', {}).get('resource_sha256', {})),
            conda_record_sha256=deepcopy(native.get('preflight', {}).get('conda_record_sha256', {})))
        run = _Run(bundle, state, clock, persist)
        run.save()
        if factory is None:
            from .research_sensitivity_native import prepare_trial
            factory = prepare_trial
        evaluate, verify = factory(bundle['inputs'], state['preparation_deadline_s'])
        _require(callable(evaluate) and callable(verify), 'evaluator and final verifier')
        run.evaluate = evaluate
        collection_started = run.tick()
        state.update(preparation_finished_monotonic_s=collection_started,
            preparation_elapsed_s=collection_started-started, collection_started_monotonic_s=collection_started,
            collection_deadline_s=min(deadline, _deadline(collection_started, 1200.)), status='partial-failed')
        run.active_deadline = state['collection_deadline_s']
        seed_first = run.row(x, 'seed-first')
        for key in ('final_state_si', 'residual_si', 'scaled_residual'):
            ledger._same(sensitivity.words(seed_first[key]), sensitivity.words(bundle['seed'][key]), 'exact seed '+key)
        ledger._same(float(seed_first['final_mass_kg']).hex(), float(bundle['seed']['final_mass_kg']).hex(), 'exact seed mass')
        run.replay('seed_first_vs_saved', seed_first, bundle['seed'])
        run.save()
        if solver is None:
            import scipy
            from scipy.optimize import least_squares
            _require(scipy.__version__ == '1.17.1', 'pinned SciPy1.17.1')
            solver = least_squares
        state['solver_calls'] = 1
        run.save()
        fit = solver(run.fun, list(x), jac=run.jac, bounds=(list(lower), list(upper)),
                     callback=run.callback, **deepcopy(state['solver_settings']))
        state['optimizer'] = raw = _optimizer(fit)
        run.save()
        _require(type(raw['status']) is int and raw['status'] in (-2, 0, 1, 2, 3, 4)
                 and type(raw['success']) is bool and raw['success'] == (raw['status'] > 0)
                 and type(raw['message']) is str, 'raw solver status')
        _require(type(raw['nfev']) is int and raw['nfev'] == state['objective_requests']
                 and type(raw['njev']) is int and raw['njev'] == len(state['jacobians']), 'raw solver work counts')
        stops = [item for item in state['callbacks'] if item['stop_requested']]
        _require((raw['status'] == -2) == bool(stops), 'actual callback stop status')
        if stops:
            _require(len(stops) == 1 and raw['x_hex'] == stops[0]['parameters_hex'], 'callback returned command')
        parameters = sensitivity.vector(raw['x'], 'solver returned parameters')
        for key in ('fun', 'grad', 'active_mask'):
            sensitivity.vector(raw[key], 'solver returned '+key)
        for key in ('cost', 'optimality'):
            sensitivity.number(raw[key], 'solver returned '+key)
        _require(all(lo <= v <= hi for v, lo, hi in zip(parameters, lower, upper)), 'returned inset bounds')
        matches = [row for row in state['rows'] if row['role'] == 'objective' and row['outcome'] == 'completed'
                   and row['parameters_hex'] == raw['x_hex']]
        _require(bool(matches), 'returned completed nonprobe command')
        selected = matches[-1]
        ledger._same(sensitivity.words(raw['fun']), sensitivity.words(selected['scaled_residual']), 'returned residual words')
        state.update(selected_row_id=selected['id'], termination={-2: 'callback-stop', 0: 'solver-limit',
                     1: 'stationary', 2: 'cost-stagnation', 3: 'step-stagnation', 4: 'cost-step-stagnation'}[raw['status']])
        run.save()
        repeated = run.row(parameters, 'returned-repeat', parent=selected['id'])
        state['verification']['returned_repeat_id'] = repeated['id']
        run.replay('returned_vs_selected', repeated, selected)
        if selected['prediction'] is not None:
            center = state['rows'][selected['prediction']['center_id']]
            last_center = run.row(sensitivity.decode(center['parameters_hex']), 'center-last', parent=center['id'])
            state['verification']['center_last_id'] = last_center['id']
            run.replay('center_last_vs_center', last_center, center)
        last_seed = run.row(x, 'seed-last', parent=0)
        state['verification']['seed_last_id'] = last_seed['id']
        run.replay('seed_last_vs_first', last_seed, seed_first)
        state['nominal_closure'] = _closed(repeated)
        if state['nominal_closure']:
            tighter = run.row(parameters, 'returned-tighter', parent=repeated['id'], tighter=True)
            state['verification']['returned_tighter_id'] = tighter['id']
            state['tighter_closure'] = _closed(tighter)
            agreements = []
            for index in range(4):
                agreements.append(sensitivity._replay(
                    {'final_state_si': repeated['boundary_states_si'][index], 'final_mass_kg': repeated['boundary_masses_kg'][index]},
                    {'final_state_si': tighter['boundary_states_si'][index], 'final_mass_kg': tighter['boundary_masses_kg'][index]}))
            state['boundary_agreement'] = agreements
            state['numerical_agreement'] = all(a['position_m'] <= 10 and a['velocity_m_s'] <= .0001
                                                and a['mass_kg'] <= 1e-6 for a in agreements)
        run.save()
        run.tick()
        verify(state['collection_deadline_s'])
        run.tick()
        state['final_resources_verified'] = True
        state['closure_candidate'] = bool(state['nominal_closure'] and state['tighter_closure']
                                          and state['numerical_agreement'])
        state['status'] = 'completed'
    except _ERRORS as exc:
        state['first_error'] = state['first_error'] or f'{type(exc).__name__}: {exc}'
        state['status'] = 'partial-failed' if state['rows'] else 'preflight-refused'
        if state['selected_row_id'] is None:
            state['termination'] = 'failed'
    finally:
        finished = sensitivity.number(clock(), 'campaign finish')
        state['finished_monotonic_s'] = finished
        state['elapsed_s'] = finished-started
        if state['collection_started_monotonic_s'] is None:
            state['preparation_finished_monotonic_s'] = finished
            state['preparation_elapsed_s'] = finished-started
        else:
            state['collection_finished_monotonic_s'] = finished
            state['collection_elapsed_s'] = finished-state['collection_started_monotonic_s']
        try:
            if run is not None:
                run.save(check=state['first_error'] is None)
            elif persist is not None:
                persist(deepcopy(state))
        except _ERRORS as exc:
            state['first_error'] = state['first_error'] or f'{type(exc).__name__}: {exc}'
            state['status'] = 'partial-failed' if state['rows'] else 'preflight-refused'
            state['closure_candidate'] = False
    return state


AFFINE_METHOD = 'saved-affine-bvls-v1'
_AFFINE_SETTINGS = {'method': 'bvls', 'lsq_solver': 'exact', 'max_iter': 100,
                    'tol': 1e-10, 'verbose': 0}


def _affine_require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError('E28 '+label)


def _affine_model(model: dict[str, Any]) -> tuple[list[float], list[float], list[float], list[float]]:
    _affine_require(type(model) is dict and set(model) == {
        'schema', 'inputs', 'center', 'jacobian', 'probes', 'bounds', 'h_hex',
        'provenance', 'history'} and model['schema'] == 'ariadna-e28-model-v1', 'model schema')
    ledger._json(model)
    proof = model['provenance']
    _affine_require(type(proof) is dict and bool(proof) and all(
        type(v) is str and len(v) == 64 and all(c in '0123456789abcdef' for c in v)
        for v in proof.values()), 'model identity pins')
    _affine_require(type(model['history']) is list and len(model['history']) <= 18, 'saved history cap')
    center, batch, probes = model['center'], model['jacobian'], model['probes']
    _affine_require(type(center) is dict and type(center.get('id')) is int and center['id'] == 126
                    and center.get('role') == 'objective', 'fixed row126 objective')
    x, h, lower, upper = _validate({'schema': 'ariadna-e26-input-v1', 'inputs': model['inputs'],
        'seed': center, 'provenance': model['provenance']})
    ledger._same(model['h_hex'], sensitivity.words(h), 'E28 original spans')
    _affine_require(type(model['bounds']) is dict and set(model['bounds']) == {'lower_hex', 'upper_hex'},
                    'original bound fields')
    ledger._same(model['bounds'], {'lower_hex': sensitivity.words(lower),
                                  'upper_hex': sensitivity.words(upper)}, 'E28 original bounds')
    _affine_require(type(batch) is dict and type(batch.get('id')) is int and batch['id'] == 9
                    and type(batch.get('center_id')) is int and batch['center_id'] == 126
                    and batch.get('status') == 'completed' and batch.get('first_error') is None,
                    'fixed completed J9/row126')
    ledger._same(batch['probe_ids'], list(range(127, 139)), 'E28 twelve fixed probe IDs')
    _affine_require(type(probes) is list and len(probes) == 12, 'all twelve original probes')
    _affine_require(type(batch['probe_plan']) is list and len(batch['probe_plan']) == 12,
                    'all twelve original plans')
    _affine_require(type(batch['matrix_hex']) is list and len(batch['matrix_hex']) == 6
                    and type(batch['matrix']) is list and len(batch['matrix']) == 6, 'six matrix rows')
    matrix = [sensitivity.decode(row, 'J9 words') for row in batch['matrix_hex']]
    for numbers, words in zip(batch['matrix'], batch['matrix_hex']):
        ledger._same(sensitivity.words(sensitivity.vector(numbers)), words, 'E28 rounded matrix words')
    for row in [center, *probes]:
        _affine_require(type(row) is dict and type(row.get('index')) is int
                        and row['index'] == row['id'], 'saved row index')
        ledger._same(sensitivity.words(sensitivity.vector(row['parameters'])), row['parameters_hex'],
                     'E28 saved parameter words')
        ledger._same(sensitivity.words(sensitivity.vector(row['controls'])), row['controls_hex'],
                     'E28 saved control words')
    for axis in range(6):
        pair = probes[2*axis:2*axis+2]
        for offset, (row, sign, direction) in enumerate(zip(pair, ('+', '-'), (1, -1))):
            index = 2*axis+offset
            parameters = list(x)
            parameters[axis] = exact._float(Fraction(x[axis])+direction*Fraction(h[axis]))
            controls = chart._physical(parameters, model['inputs'])
            expected = {'axis': axis, 'sign': sign, 'parameters_hex': sensitivity.words(parameters),
                        'controls_hex': sensitivity.words(controls)}
            ledger._same(batch['probe_plan'][index], expected, 'E28 original probe plan')
            _affine_require(type(row['id']) is int and row['id'] == 127+index
                            and row.get('role') == 'probe' and type(row.get('parent')) is int
                            and row['parent'] == 126 and type(row.get('axis')) is int
                            and row['axis'] == axis and row.get('sign') == sign, 'fixed probe row join')
            _validate_row(model['inputs'], row, {'profile': 'nominal', **expected})
            actual = Fraction(parameters[axis])-Fraction(x[axis])
            _affine_require(actual*direction > 0, 'noncollapsed actual probe offset')
            key = 'plus_offset_hex' if direction == 1 else 'minus_offset_hex'
            _affine_require(type(batch[key]) is list and len(batch[key]) == 6, 'six actual offsets')
            ledger._same(batch[key][axis], exact._float(actual).hex(), 'E28 actual offset word')
        plus, minus = pair
        span = exact._words(plus['parameters_hex'])[axis]-exact._words(minus['parameters_hex'])[axis]
        secant = [exact._float((a-b)/span).hex() for a, b in zip(
            exact._numbers(plus['scaled_residual']), exact._numbers(minus['scaled_residual']))]
        ledger._same(secant, [row[axis] for row in batch['matrix_hex']], 'E28 single-round actual secant')
    _affine_require(all(math.isfinite(v*step) for row in matrix for v, step in zip(row, h)),
                    'finite preconditioned matrix')
    return x, h, lower, upper


def _affine_snapshot(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _affine_snapshot(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_affine_snapshot(item) for item in value]
    if hasattr(value, 'tolist'):
        return _affine_snapshot(value.tolist())
    return _snapshot(value)


def _affine_optimizer(fit: Any) -> dict[str, Any]:
    raw = _affine_snapshot(dict(fit) if isinstance(fit, dict) else vars(fit))
    try:
        raw['x_hex'] = sensitivity.words(sensitivity.vector(raw.get('x'), 'solver z'))
    except (ValueError, TypeError):
        raw['x_hex'] = None
    return raw


def _affine_certificate(model: dict[str, Any], x: list[float]) -> dict[str, Any]:
    origin = exact._words(model['center']['parameters_hex'])
    matrix = [exact._words(row) for row in model['jacobian']['matrix_hex']]
    delta = [Fraction(value)-base for value, base in zip(x, origin)]
    q = [base+sum((a*b for a, b in zip(row, delta)), Fraction())
         for base, row in zip(exact._numbers(model['center']['scaled_residual']), matrix)]
    blocks = [sum((v*v for v in q[start:start+3]), Fraction()) for start in (0, 3)]
    cost = sum(blocks, Fraction())/2
    gradient = [sum((row[axis]*v for row, v in zip(matrix, q)), Fraction()) for axis in range(6)]
    lower, upper = [exact._words(model['bounds'][key]) for key in ('lower_hex', 'upper_hex')]
    bound = cost+sum((g*((lo if g >= 0 else hi)-Fraction(value))
                     for g, value, lo, hi in zip(gradient, x, lower, upper)), Fraction())
    return {'delta': [str(v) for v in delta], 'q': [str(v) for v in q],
            'block_norm_squared': [str(v) for v in blocks], 'cost': str(cost),
            'gradient': [str(v) for v in gradient], 'lower_bound': str(bound)}


def produce_affine(model: dict[str, Any], *, solver: Callable[..., Any] | None = None,
                   clock: Callable[[], float] = time.monotonic, deadline_s: float) -> dict[str, Any]:
    """Diagnose one saved rounded affine box with exact binary64 certificates.

    Residual blocks use 1000 m / 0.01 m/s scales. No native evaluation or physical
    admission occurs. The numerical BVLS call is attempted once without retry.
    """
    state: dict[str, Any] = {'schema': 'ariadna-e28-result-v1', 'method': AFFINE_METHOD,
        'status': 'preflight-refused', 'classification': 'refusal', 'first_error': None,
        'model': None, 'model_sha256': None, 'result_sha256': None,
        'solver_settings': deepcopy(_AFFINE_SETTINGS), 'solver_calls': 0, 'optimizer': None,
        'delivered_x_hex': None, 'controls_hex': None, 'mapping_valid': False, 'certificate': None,
        'native_evaluations': 0, 'spice_calls': 0, 'integration_calls': 0,
        'scientific_acceptance': False, 'model_adopted': False, 'physical_target_closure': False,
        'started_monotonic_s': None, 'finished_monotonic_s': None, 'elapsed_s': None, 'deadline_s': None}
    previous: float | None = None
    frozen: str | None = None

    def tick() -> float:
        nonlocal previous
        now = sensitivity.number(clock(), 'E28 monotonic clock')
        _affine_require(previous is None or now >= previous, 'monotonic clock moved backwards')
        previous = now
        if state['deadline_s'] is not None and now >= state['deadline_s']:
            raise TimeoutError('E28 producer deadline')
        return now

    try:
        started = tick()
        state.update(started_monotonic_s=started,
                     deadline_s=min(sensitivity.number(deadline_s, 'E28 deadline'), _deadline(started, 120.)))
        tick()
        frozen = ledger._json(model)
        state.update(model=deepcopy(model), model_sha256=ledger._pin(model))
        x0, h, lower, upper = _affine_model(model)
        tick()
        matrix = [sensitivity.decode(row) for row in model['jacobian']['matrix_hex']]
        a = [[value*step for value, step in zip(row, h)] for row in matrix]
        b = [-value for value in sensitivity.vector(model['center']['scaled_residual'])]
        bounds = ([sensitivity.number((lo-base)/step, 'E28 lower z bound')
                   for lo, base, step in zip(lower, x0, h)],
                  [sensitivity.number((hi-base)/step, 'E28 upper z bound')
                   for hi, base, step in zip(upper, x0, h)])
        if solver is None:
            import scipy
            from scipy.optimize import lsq_linear
            _affine_require(scipy.__version__ == '1.17.1', 'pinned SciPy1.17.1')
            solver = lsq_linear
        tick()
        ledger._same(ledger._json(model), frozen, 'E28 frozen input before solve')
        state.update(solver_calls=1, status='partial-failed')
        fit = solver(a, b, bounds=bounds, **deepcopy(_AFFINE_SETTINGS))
        state['optimizer'] = raw = _affine_optimizer(fit)
        tick()
        ledger._same(ledger._json(model), frozen, 'E28 frozen input after solve')
        _affine_require(type(raw.get('status')) is int and raw['status'] in (-1, 0, 1, 2, 3)
                        and type(raw.get('success')) is bool and raw['success'] == (raw['status'] > 0)
                        and type(raw.get('message')) is str, 'actual linear solver status')
        _affine_require(type(raw.get('nit')) is int and 0 <= raw['nit'] <= 100, 'actual linear iteration cap')
        z = sensitivity.vector(raw.get('x'), 'E28 solver z')
        sensitivity.vector(raw.get('fun'), 'E28 solver residual')
        sensitivity.vector(raw.get('active_mask'), 'E28 active mask')
        for key in ('cost', 'optimality'):
            sensitivity.number(raw.get(key), 'E28 solver '+key)
        x = sensitivity.vector([base+step*value for base, step, value in zip(x0, h, z)],
                               'E28 delivered parameters')
        state['delivered_x_hex'] = sensitivity.words(x)
        _affine_require(all(lo <= value <= hi for value, lo, hi in zip(x, lower, upper)),
                        'delivered original chart bounds')
        controls = chart._physical(x, model['inputs'])
        state.update(controls_hex=sensitivity.words(controls), mapping_valid=True)
        state['certificate'] = certificate = _affine_certificate(model, x)
        blocks = [Fraction(value) for value in certificate['block_norm_squared']]
        state['classification'] = ('affine-witness' if all(value <= 1 for value in blocks) else
                                   'affine-box-exclusion' if Fraction(certificate['lower_bound']) > 1 else
                                   'inconclusive')
        tick()
        ledger._same(ledger._json(model), frozen, 'E28 final frozen input')
        state['status'] = 'completed'
    except _ERRORS as exc:
        state.update(first_error=f'{type(exc).__name__}: {exc}', classification='refusal', certificate=None,
                     status='partial-failed' if state['solver_calls'] else 'preflight-refused')
    finally:
        try:
            finished = tick()
            state['finished_monotonic_s'] = finished
        except _ERRORS as exc:
            state['finished_monotonic_s'] = previous
            state.update(first_error=state['first_error'] or f'{type(exc).__name__}: {exc}',
                         classification='refusal', certificate=None,
                         status='partial-failed' if state['solver_calls'] else 'preflight-refused')
        if state['started_monotonic_s'] is not None and state['finished_monotonic_s'] is not None:
            state['elapsed_s'] = state['finished_monotonic_s']-state['started_monotonic_s']
        state['result_sha256'] = ledger._pin({key: value for key, value in state.items() if key != 'result_sha256'})
    return state

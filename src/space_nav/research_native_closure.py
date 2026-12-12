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
        deadline = min(sensitivity.number(deadline_s, 'native deadline'), started+1320.)
        state.update(deadline_s=deadline, preparation_deadline_s=min(deadline, started+120.))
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
            collection_deadline_s=min(deadline, collection_started+1200.), status='partial-failed')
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

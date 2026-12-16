"""One continuous, centered Moon-to-Mars shooting solve with durable SI records.

This research producer reuses the admitted physical boundary; it never implements
its own dynamics. TDB seconds since J2000, SSB/J2000, and all old gates remain.
"""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys
import time
from typing import Any

from . import research_central_trial as chart
from . import research_central_trial_native as ledger
from . import research_native_closure as native
from . import research_orbit_closure as old
from . import research_orbit_goal as orbit
from . import research_sensitivity as sensitivity

METHOD = 'native-continuous-centered-exact-v1'
SCHEMA = 'ariadna-continuous-shooting-result-v1'
DEADLINE = sys.float_info.max


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError('continuous shooting '+label)


def _words(values: list[float]) -> list[str]:
    return [sensitivity.number(value).hex() for value in values]


def _vector(values: Any) -> list[float]:
    _require(isinstance(values, (list, tuple)) and len(values) == 7, 'seven finite coordinates')
    return [sensitivity.number(value) for value in values]


def _bytes(value: dict[str, Any]) -> bytes:
    return ledger._json(value).encode()


def _exclusive(path: Path, value: dict[str, Any]) -> str:
    raw = _bytes(value)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    descriptor = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return sha256(raw).hexdigest()


def _inward(value: Fraction, *, lower: bool) -> float:
    rounded = float(value)
    if (lower and Fraction(rounded) < value) or (not lower and Fraction(rounded) > value):
        rounded = math.nextafter(rounded, math.inf if lower else -math.inf)
    _require(math.isfinite(rounded), 'finite translated endpoint')
    return rounded


def centered_bounds(center: list[float], lower: list[float], upper: list[float]) -> tuple[list[float], list[float]]:
    """Translate authoritative q bounds inward using exact binary rationals."""
    center, lower, upper = map(_vector, (center, lower, upper))
    _require(all(a < c < b for c, a, b in zip(center, lower, upper)), 'strictly interior center')
    lo = [_inward(Fraction(a)-Fraction(c), lower=True) for c, a in zip(center, lower)]
    hi = [_inward(Fraction(b)-Fraction(c), lower=False) for c, b in zip(center, upper)]
    for c, a, b, x, y in zip(center, lower, upper, lo, hi):
        _require(x < 0 < y and a <= float(Fraction(c)+Fraction(x)) <= b
                 and a <= float(Fraction(c)+Fraction(y)) <= b, 'noncollapsed inward mapped bounds')
    return lo, hi


def mapped_point(center: list[float], displacement: Any, lower: list[float], upper: list[float]) -> list[float]:
    """Round exact center+z once; refuse invalid coordinates rather than clip."""
    center, z, lower, upper = map(_vector, (center, list(displacement), lower, upper))
    q = [float(Fraction(c)+Fraction(v)) for c, v in zip(center, z)]
    _require(all(math.isfinite(v) and a <= v <= b for v, a, b in zip(q, lower, upper)), 'mapped q bounds')
    return q


def solver_settings() -> dict[str, Any]:
    """The unchanged padded-exact recipe, with only a platform counter ceiling."""
    settings = old.solver_settings(old.PADDED_EXACT_EPOCH_SPAN_METHOD)
    settings['max_nfev'] = sys.maxsize
    return settings


class _Journal:
    def __init__(self, directory: Path, state: dict[str, Any]) -> None:
        self.directory, self.state = directory, state
        (directory/'records').mkdir()

    def append(self, kind: str, payload: dict[str, Any]) -> dict[str, str]:
        index = self.state['records']
        relative = f'records/{index:012d}.json'
        record = {'schema': 'ariadna-continuous-shooting-record-v1', 'sequence': index,
                  'kind': kind, 'previous_sha256': self.state['last_record_sha256'], 'payload': payload}
        pin = _exclusive(self.directory/relative, record)
        self.state.update(records=index+1, last_record_sha256=pin)
        self.checkpoint()
        return {'path': relative, 'sha256': pin}

    def checkpoint(self) -> None:
        temporary = self.directory/'checkpoint.tmp'
        _exclusive(temporary, self.state)
        os.replace(temporary, self.directory/'checkpoint.json')
        descriptor = os.open(self.directory, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def read(self, reference: dict[str, str]) -> dict[str, Any]:
        raw = (self.directory/reference['path']).read_bytes()
        _require(sha256(raw).hexdigest() == reference['sha256'], 'immutable record hash')
        return json.loads(raw)['payload']

    def objective(self, raw_z: list[float], q: list[float]) -> tuple[dict[str, str], dict[str, Any]]:
        # A disk scan is only a fallback at callback/return; no unbounded in-memory
        # collection of native histories or Jacobians is needed.
        for index in range(self.state['records']-1, -1, -1):
            path = f'records/{index:012d}.json'
            raw = (self.directory/path).read_bytes()
            record = json.loads(raw)
            if record['kind'] == 'native-completed':
                payload = record['payload']
                obs = payload['observation']
                if (payload['row']['role'] == 'objective' and obs['raw_z_hex'] == _words(raw_z)
                        and obs['q_hex'] == _words(q)):
                    return {'path': path, 'sha256': sha256(raw).hexdigest()}, payload
        raise ValueError('continuous shooting returned/callback point lacks genuine raw-z objective')


class _Run:
    def __init__(self, bundle: dict[str, Any], goal: orbit.OrbitGoal, plan: dict[str, Any],
                 state: dict[str, Any], journal: _Journal, clock: Callable[[], float]) -> None:
        self.bundle, self.goal, self.plan, self.state = bundle, goal, plan, state
        self.inputs, self.journal, self.clock = bundle['inputs'], journal, clock
        self.frozen = _bytes(bundle)
        self.center = [float.fromhex(v) for v in plan['center_q_hex']]
        self.lower, self.upper = [[float.fromhex(v) for v in plan['q_bounds'][key]]
                                  for key in ('lower_hex', 'upper_hex')]
        self.zlower, self.zupper = [[float.fromhex(v) for v in plan['z_bounds'][key]]
                                    for key in ('lower_hex', 'upper_hex')]
        self.evaluate: Callable[..., Any] | None = None
        self.last_objective: tuple[dict[str, str], dict[str, Any]] | None = None
        self.last_clock = state['started_monotonic_s']
        self.first_jacobian = True
        self.stop: dict[str, Any] | None = None

    def tick(self) -> float:
        now = sensitivity.number(self.clock(), 'monotonic clock')
        _require(now >= self.last_clock, 'nondecreasing monotonic clock')
        self.last_clock = now
        return now

    def q(self, displacement: Any) -> tuple[list[float], list[float]]:
        z = _vector(list(displacement))
        _require(all(a <= v <= b for v, a, b in zip(z, self.zlower, self.zupper)), 'raw z bounds')
        q = mapped_point(self.center, z, self.lower, self.upper)
        chart._physical(q[:6], self.inputs)
        return z, q

    def row(self, q: list[float], role: str, *, raw_z: list[float] | None = None,
            parent: int | None = None, axis: int | None = None, sign: str | None = None,
            tighter: bool = False) -> tuple[dict[str, str], dict[str, Any]]:
        q = _vector(q)
        command = chart._physical(q[:6], self.inputs)
        phase = orbit.canonical_phase(self.state['phase0_rad'], q[-1])
        index = self.state['counters']['native_evaluations']
        point = {'id': index, 'index': index, 'role': role, 'profile': 'tighter' if tighter else 'nominal',
                 'parent': parent, 'axis': axis, 'sign': sign, 'parameters': q[:6],
                 'parameters_hex': _words(q[:6]), 'controls': command, 'controls_hex': _words(command),
                 'prediction': None, 'prediction_reason': 'continuous trace uses explicit Jacobian references'}
        plan = {'point': point, 'raw_z_hex': _words(raw_z) if raw_z is not None else None,
                'q_hex': _words(q), 'phase0_hex': self.state['phase0_hex'], 'phase_hex': phase.hex(), 'phase_rad': phase}
        started = self.tick()
        self.state['counters']['native_evaluations'] += 1
        attempt = self.journal.append('native-attempt', plan)
        row = {**deepcopy(point), 'started_monotonic_s': started, 'control_attempts': 0,
               'attempted_arcs': 0, 'completed_arcs': 0, 'outcome': 'attempted'}
        error: str | None = None
        observation = None
        try:
            _require(self.evaluate is not None, 'prepared evaluator')
            self.evaluate(row, DEADLINE)
            _require(_bytes(self.bundle) == self.frozen, 'immutable evaluated input bundle')
            native._validate_row(self.inputs, row, point)
            observation = {'raw_z_hex': plan['raw_z_hex'], 'q_hex': plan['q_hex'],
                           'phase0_hex': plan['phase0_hex'], 'phase_hex': phase.hex(), 'phase_rad': phase,
                           'offset_hex': q[-1].hex(), **orbit.residual(self.goal, row['final_state_si'], phase)}
        except BaseException as exc:
            error = f'{type(exc).__name__}: {exc}'
            if self.state['first_error'] is None:
                self.state['first_error'] = error
            raise
        finally:
            finished = self.tick()
            row.update(finished_monotonic_s=finished, elapsed_s=finished-started)
            for key in ('control_attempts', 'attempted_arcs', 'completed_arcs'):
                value = row.get(key)
                _require(type(value) is int and value >= 0, 'native counter '+key)
                self.state['counters'][key] += value
            payload = {'attempt': attempt, 'row': row, 'observation': observation, 'error': error}
            reference = self.journal.append('native-failed' if error else 'native-completed', payload)
        return reference, payload

    def fun(self, displacement: Any) -> list[float]:
        self.state['counters']['objective_requests'] += 1
        self.journal.append('objective-request', {'request': self.state['counters']['objective_requests'],
            'raw_z': [native._snapshot(value) for value in displacement]})
        z, q = self.q(displacement)
        if self.state['counters']['objective_requests'] == 1:
            _require(_words(z) == self.plan['initial_z_hex'], 'actual pinned TRF initial displacement')
        self.last_objective = self.row(q, 'objective', raw_z=z)
        return list(self.last_objective[1]['observation']['scaled_residual'])+[0.]

    def jac(self, displacement: Any) -> list[list[float]]:
        z, q = self.q(displacement)
        _require(self.last_objective is not None, 'Jacobian objective exists')
        center_ref, center = self.last_objective
        _require(center['observation']['raw_z_hex'] == _words(z)
                 and center['observation']['q_hex'] == _words(q), 'Jacobian exact raw-z center')
        h = [Fraction(float.fromhex(word)) for word in self.plan['h_hex']]
        plans = []
        for axis in range(6):
            for sign, direction in (('+', 1), ('-', -1)):
                point = list(q)
                point[axis] = float(Fraction(q[axis])+direction*h[axis])
                offset = Fraction(point[axis])-Fraction(q[axis])
                _require(offset*direction > 0, 'noncollapsed finite-difference probe')
                command = chart._physical(point[:6], self.inputs)
                plans.append({'axis': axis, 'sign': sign, 'q_hex': _words(point),
                              'parameters_hex': _words(point[:6]), 'controls_hex': _words(command),
                              'offset_hex': float(offset).hex()})
        batch = {'id': self.state['counters']['jacobians'], 'center': center_ref,
                 'raw_z_hex': _words(z), 'q_hex': _words(q), 'probe_plan': plans}
        plan_ref = self.journal.append('jacobian-plan', batch)
        probes: list[tuple[dict[str, str], dict[str, Any]]] = []
        try:
            for item in plans:
                point = [float.fromhex(word) for word in item['q_hex']]
                probes.append(self.row(point, 'probe', parent=center['row']['id'],
                                       axis=item['axis'], sign=item['sign']))
            columns = []
            for axis in range(6):
                plus, minus = [item[1] for item in probes[2*axis:2*axis+2]]
                span = Fraction(plus['row']['parameters'][axis])-Fraction(minus['row']['parameters'][axis])
                columns.append([float((Fraction(a)-Fraction(b))/(span*Fraction(scale)))
                                for a, b, scale in zip(plus['row']['final_state_si'], minus['row']['final_state_si'], sensitivity.SCALES)])
            columns.append([-v/s for v, s in zip(center['observation']['derivative_si_per_rad'], sensitivity.SCALES)])
            matrix = [list(row) for row in zip(*columns)]
            _require(all(math.isfinite(v) for row in matrix for v in row), 'finite Jacobian')
            result = {'plan': plan_ref, 'center': center_ref, 'probe_refs': [item[0] for item in probes],
                      'matrix': matrix, 'matrix_hex': [_words(row) for row in matrix]}
            self.journal.append('jacobian-completed', result)
            self.state['counters']['jacobians'] += 1
            if self.first_jacobian:
                import numpy as np
                padded = np.asarray(matrix+[[0.]*7])
                residual = np.asarray(center['observation']['scaled_residual']+[0.])
                gradient = padded.T.dot(residual)
                lower, upper = np.asarray(self.zlower), np.asarray(self.zupper)
                initial = np.asarray(z)
                scale_inv = 1/np.asarray(solver_settings()['x_scale'])
                v = np.ones(7)
                v[gradient < 0] = (upper-initial)[gradient < 0]
                v[gradient > 0] = (initial-lower)[gradient > 0]
                v[gradient != 0] *= scale_inv[gradient != 0]
                delta = float(np.linalg.norm(initial*scale_inv/np.sqrt(v)))
                if delta == 0:
                    delta = 1.
                self.journal.append('startup', {'initial_z_hex': _words(z), 'initial_q_hex': _words(q),
                    'gradient_hex': _words(gradient.tolist()), 'initial_delta': delta})
                self.first_jacobian = False
            return matrix+[[0.]*7]
        except BaseException as exc:
            self.journal.append('jacobian-failed', {'plan': plan_ref, 'probe_refs': [item[0] for item in probes],
                                                   'error': f'{type(exc).__name__}: {exc}'})
            raise

    def callback(self, intermediate_result: Any) -> None:
        supplied = getattr(intermediate_result, 'x', intermediate_result)
        index = self.state['counters']['callbacks']
        self.state['counters']['callbacks'] += 1
        self.journal.append('callback-request', {'index': index,
            'raw_z': [native._snapshot(value) for value in supplied]})
        z, q = self.q(supplied)
        reference, completed = self.journal.objective(z, q)
        closed = old._closed(completed['observation'])
        callback = {'raw_z_hex': _words(z), 'q_hex': _words(q), 'objective': reference,
                    'closed': closed, 'stop_requested': closed}
        self.journal.append('callback', callback)
        if closed:
            self.stop = callback
            raise StopIteration


def solve(bundle: dict[str, Any], directory: Path, *, factory: Callable[..., Any] | None = None,
          solver: Callable[..., Any] | None = None, clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Run once without allocated research quotas; preserve failures and SI evidence."""
    directory = Path(directory)
    _require(not directory.is_symlink(), 'output directory must not be a symlink')
    directory.mkdir(parents=True, exist_ok=True)
    _require(not any(directory.iterdir()), 'fresh empty output directory')
    started = sensitivity.number(clock(), 'start monotonic time')
    state: dict[str, Any] = {'schema': SCHEMA, 'method': METHOD, 'status': 'preflight-refused', 'first_error': None,
        'input_sha256': None, 'plan_sha256': None, 'qualification_only': True,
        'counters': {key: 0 for key in ('objective_requests', 'jacobians', 'native_evaluations', 'control_attempts', 'attempted_arcs', 'completed_arcs', 'callbacks', 'solver_calls')},
        'records': 0, 'last_record_sha256': None, 'initializer': None, 'optimizer': None, 'selected': None,
        'verification': {'seed': None, 'returned_repeat': None, 'returned_tighter': None},
        'phase0_rad': None, 'phase0_hex': None, 'nominal_closure': None, 'tighter_closure': None,
        'numerical_agreement': None, 'boundary_agreement': None, 'confirmed_closure': False,
        'final_resources_verified': False, 'termination': None, 'started_monotonic_s': started,
        'finished_monotonic_s': None, 'elapsed_s': None,
        'scientific_acceptance': False, 'model_adopted': False, 'continuous_safety_verified': False}
    journal = _Journal(directory, state)
    run: _Run | None = None
    try:
        state['input_sha256'] = _exclusive(directory/'input.json', bundle)
        _require(bundle['method'] == old.PADDED_EXACT_EPOCH_SPAN_METHOD, 'original padded admission geometry')
        goal, x, h, lower, upper = old._validate(bundle)
        incoming, qlo, qhi = x+[0.], lower+[-math.tau], upper+[math.tau]
        center = old._initial_point(incoming, qlo, qhi)
        zlo, zhi = centered_bounds(center, qlo, qhi)
        initial = old._initial_point([0.]*7, zlo, zhi)
        plan = {'schema': 'ariadna-continuous-shooting-plan-v1', 'method': METHOD,
            'admission_method': bundle['method'], 'input_sha256': state['input_sha256'],
            'incoming_q_hex': _words(incoming), 'center_q_hex': _words(center), 'q_bounds': {'lower_hex': _words(qlo), 'upper_hex': _words(qhi)},
            'z_bounds': {'lower_hex': _words(zlo), 'upper_hex': _words(zhi)}, 'h_hex': _words(h),
            'solver_settings': solver_settings(), 'deadline_adapter': {'value': DEADLINE, 'meaning': 'finite-platform-adapter-not-research-timeout'},
            'initial_z_hex': _words(initial), 'initial_q_hex': _words(mapped_point(center, initial, qlo, qhi)),
            'source_sha256': {str(Path(module.__file__).resolve()): sha256(Path(module.__file__).read_bytes()).hexdigest()
                              for module in (sys.modules[__name__], old, native, chart, sensitivity, orbit)},
            'units': {'origin': 'SSB', 'orientation': 'J2000', 'time_scale': 'TDB seconds since J2000',
                      'position': 'm', 'velocity': 'm/s', 'mass': 'kg'}}
        state['plan_sha256'] = _exclusive(directory/'plan.json', plan)
        state['qualification_only'] = bundle['provenance']['data_profile'] == 'synthetic-qualification'
        run = _Run(bundle, goal, plan, state, journal, clock)
        trace: dict[str, Any] = {}
        try:
            orbit.initialize(goal, bundle['seed']['final_state_si'], tick=run.tick, trace=trace)
        finally:
            state['initializer'] = journal.append('initializer', trace)
        state.update(phase0_rad=trace['selected_phase_rad'], phase0_hex=trace['selected_phase_hex'])
        if factory is None:
            _require(not state['qualification_only'], 'qualification requires explicit evaluator')
            from .research_sensitivity_native import prepare_trial
            factory = prepare_trial
        evaluate, verify = factory(bundle['inputs'], DEADLINE)
        _require(callable(evaluate) and callable(verify), 'evaluator and final verifier')
        run.evaluate = evaluate
        state['status'] = 'partial-failed'
        seed_ref, seed = run.row(incoming, 'seed-first')
        state['verification']['seed'] = seed_ref
        for key in ('final_state_si', 'residual_si', 'scaled_residual'):
            ledger._same(_words(seed['row'][key]), _words(bundle['seed'][key]), 'exact incoming seed '+key)
        ledger._same(float(seed['row']['final_mass_kg']).hex(), float(bundle['seed']['final_mass_kg']).hex(), 'exact incoming seed mass')
        if solver is None:
            import scipy
            from scipy.optimize import least_squares
            _require(scipy.__version__ == '1.17.1', 'pinned SciPy1.17.1')
            solver = least_squares
        state['counters']['solver_calls'] = 1
        journal.checkpoint()
        fit = solver(run.fun, [0.]*7, jac=run.jac, bounds=(zlo, zhi), callback=run.callback, **solver_settings())
        raw = native._optimizer(fit)
        returned: dict[str, Any] = {'optimizer': raw, 'raw_z_hex': None, 'q_hex': None, 'selected': None}
        try:
            z, q = run.q(raw['x'])
            raw['x_hex'] = _words(z)
            returned.update(raw_z_hex=_words(z), q_hex=_words(q))
            selected_ref, selected = journal.objective(z, q)
            returned['selected'] = selected_ref
        finally:
            state['optimizer'] = journal.append('optimizer-return', returned)
        _require(type(raw['status']) is int and raw['status'] in (-2, 0, 1, 2, 3, 4)
                 and type(raw['success']) is bool and raw['success'] == (raw['status'] > 0), 'genuine solver status')
        _require(type(raw['nfev']) is int and raw['nfev'] == state['counters']['objective_requests']
                 and type(raw['njev']) is int and raw['njev'] == state['counters']['jacobians'], 'actual solver counts')
        _require(raw['status'] != 0 or raw['nfev'] == sys.maxsize, 'literal platform counter ceiling')
        residual = old._solver_residual(old.PADDED_EXACT_EPOCH_SPAN_METHOD, raw['fun'])
        ledger._same(_words(residual), _words(selected['observation']['scaled_residual']), 'genuine returned residual')
        for key in ('grad', 'active_mask'):
            _vector(raw[key])
        for key in ('cost', 'optimality'):
            sensitivity.number(raw[key], key)
        _require((raw['status'] == -2) == (run.stop is not None), 'literal callback stop status')
        if run.stop is not None:
            _require(run.stop['raw_z_hex'] == _words(z) and run.stop['q_hex'] == _words(q), 'returned actual closure callback')
        state['selected'] = selected_ref
        state['termination'] = {-2: 'callback-stop', 0: 'platform-counter-ceiling', 1: 'stationary', 2: 'cost-stagnation', 3: 'step-stagnation', 4: 'cost-step-stagnation'}[raw['status']]
        repeat_ref, repeat = run.row(q, 'returned-repeat', raw_z=z, parent=selected['row']['id'])
        state['verification']['returned_repeat'] = repeat_ref
        replay = sensitivity._replay(selected['row'], repeat['row'])
        _require(replay['position_m'] <= 10 and replay['velocity_m_s'] <= .0001 and replay['mass_kg'] <= 1e-6, 'returned nominal replay')
        state['nominal_closure'] = old._closed(repeat['observation'])
        if state['nominal_closure']:
            tight_ref, tight = run.row(q, 'returned-tighter', raw_z=z, parent=repeat['row']['id'], tighter=True)
            state['verification']['returned_tighter'] = tight_ref
            state['tighter_closure'] = old._closed(tight['observation'])
            state['boundary_agreement'], state['numerical_agreement'] = old._locality_boundaries(repeat['row'], tight['row'])
        journal.append('verification', {'replay': replay, 'verification': deepcopy(state['verification']),
            **{key: state[key] for key in ('nominal_closure', 'tighter_closure', 'boundary_agreement', 'numerical_agreement')}})
        verify(DEADLINE)
        _require(_bytes(bundle) == run.frozen, 'final immutable input')
        state['final_resources_verified'] = True
        state['confirmed_closure'] = bool(state['nominal_closure'] and state['tighter_closure'] and state['numerical_agreement'])
        state['status'] = 'completed'
    except BaseException as exc:
        state['first_error'] = state['first_error'] or f'{type(exc).__name__}: {exc}'
        state['status'] = 'partial-failed' if state['counters']['native_evaluations'] else 'preflight-refused'
        state['termination'] = 'interrupted' if isinstance(exc, KeyboardInterrupt) else 'failed'
        state['confirmed_closure'] = False
        journal.append('failure', {'error': state['first_error'], 'exception_type': type(exc).__name__})
    finally:
        finished = sensitivity.number(clock(), 'finish monotonic time')
        state.update(finished_monotonic_s=finished, elapsed_s=finished-started)
        journal.checkpoint()
        _exclusive(directory/'result.json', state)
    return deepcopy(state)

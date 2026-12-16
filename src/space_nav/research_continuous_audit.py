"""Independent saved-only checks of continuous SI/TDB/J2000 shooting evidence.

No producer, optimizer, native evaluator or ephemeris is imported. Physical and
orbital arithmetic uses the existing independent audit implementations. Evidence
validity, numerical closure and mission acceptance remain separate.
"""
from __future__ import annotations

from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from typing import Any

from . import research_orbit_audit as orbit
from . import research_native_closure_audit as native
from . import research_central_trial_audit as physical

METHOD = 'native-continuous-centered-exact-v1'
_SCHEMA = 'ariadna-continuous-shooting-'
_SCALES = (1000., 1000., 1000., .01, .01, .01)
_XSCALES = (.25, .25, .1, .25, .25, .1, .25)
_GLOBAL = ('scientific_acceptance', 'model_adopted', 'continuous_safety_verified')


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError('continuous audit: '+label)


def _bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def _same(value: Any, expected: Any, label: str) -> None:
    _require(_bytes(value) == _bytes(expected), label)


def _pin(payload: bytes) -> str:
    return sha256(payload).hexdigest()


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        _require(key not in value, 'duplicate JSON key')
        value[key] = item
    return value


def _read(path: Path) -> tuple[dict[str, Any], str]:
    _require(path.is_file() and not path.is_symlink(), 'regular immutable input '+str(path))
    payload = path.read_bytes()
    value = json.loads(payload, object_pairs_hook=_unique)
    _require(type(value) is dict, 'JSON object '+str(path))
    _same(payload.decode(), _bytes(value).decode(), 'canonical JSON '+path.name)
    return value, _pin(payload)


def _number(value: Any) -> float:
    _require(type(value) in (int, float) and math.isfinite(value), 'finite nonboolean number')
    return float(value)


def _words(value: Any, length: int = 7) -> list[float]:
    _require(type(value) is list and len(value) == length, 'word vector length')
    result = []
    for word in value:
        _require(type(word) is str, 'word string')
        number = float.fromhex(word)
        _require(math.isfinite(number) and number.hex() == word, 'canonical finite word')
        result.append(number)
    return result


def _hex(value: list[float]) -> list[str]:
    return [item.hex() for item in value]


def _vector(value: Any, length: int = 7) -> list[float]:
    _require(type(value) is list and len(value) == length, 'numeric vector length')
    return [_number(item) for item in value]


def _map(center: list[float], z: list[float]) -> list[float]:
    return [float(Fraction(origin)+Fraction(offset)) for origin, offset in zip(center, z)]


def _translated(bound: list[float], center: list[float], lower: bool) -> list[float]:
    result = []
    for value, origin in zip(bound, center):
        exact = Fraction(value)-Fraction(origin)
        rounded = float(exact)
        if (lower and Fraction(rounded) < exact) or (not lower and Fraction(rounded) > exact):
            rounded = math.nextafter(rounded, math.inf if lower else -math.inf)
        result.append(rounded)
    return result


def _closed(observation: dict[str, Any]) -> bool:
    values = [Fraction(item) for item in _vector(observation['residual_si'], 6)]
    return (sum(value*value for value in values[:3]) <= Fraction(1000)**2
            and sum(value*value for value in values[3:]) <= Fraction(.01)**2)


def _cost(observation: dict[str, Any]) -> Fraction:
    return sum((Fraction(value)**2 for value in _vector(observation['scaled_residual'], 6)), Fraction())/2


def _gradient(matrix: list[list[float]], residual: list[float]) -> list[float]:
    import numpy as np
    return np.asarray([*matrix, [0.]*7], dtype=float).T.dot(
        np.asarray([*residual, 0.], dtype=float)).tolist()


def _cl(point: list[float], gradient: list[float], lower: list[float], upper: list[float]) -> tuple[list[float], list[int]]:
    values, derivatives = [], []
    for x, g, lo, hi in zip(point, gradient, lower, upper):
        values.append(hi-x if g < 0 else x-lo if g > 0 else 1.)
        derivatives.append(-1 if g < 0 else 1 if g > 0 else 0)
    return values, derivatives


def _delta(point: list[float], gradient: list[float], lower: list[float], upper: list[float]) -> float:
    import numpy as np
    values, derivatives = _cl(point, gradient, lower, upper)
    vector = np.asarray(values, dtype=float)
    inverse = 1/np.asarray(_XSCALES, dtype=float)
    mask = np.asarray(derivatives) != 0
    vector[mask] *= inverse[mask]
    result = float(np.linalg.norm(np.asarray(point)*inverse/vector**.5))
    return 1. if result == 0 else result


def _active(point: list[float], lower: list[float], upper: list[float]) -> list[int]:
    result = []
    for x, lo, hi in zip(point, lower, upper):
        ld, ud = x-lo, hi-x
        value = -1 if ld <= min(ud, 1e-12*max(1., abs(lo))) else 0
        if ud <= min(ld, 1e-12*max(1., abs(hi))):
            value = 1
        result.append(value)
    return result


def _geometry(bundle: dict[str, Any], plan: dict[str, Any]) -> tuple[dict[str, Any], list[float], list[float], list[float], list[float], list[float], list[float]]:
    _require(bundle['method'] == 'native-trf-padded-exact-epoch-span-v1', 'literal original padded admission method')
    _same(plan['admission_method'], bundle['method'], 'admission method unchanged')
    inputs, spans, lower, upper = orbit._span_input(bundle)
    incoming = _words(bundle['seed']['parameters_hex'], 6)+[0.]
    lo, hi = lower+[-math.tau], upper+[math.tau]
    center = orbit._continuation_start(incoming, lo, hi)
    _same(plan['incoming_q_hex'], _hex(incoming), 'original exact incoming seed plus positive-zero phase')
    zl, zu = _translated(lo, center, True), _translated(hi, center, False)
    _require(all(math.isfinite(a) and math.isfinite(b) and a < 0 < b for a, b in zip(zl, zu)),
             'nonempty translated box containing origin')
    _same(plan['center_q_hex'], _hex(center), 'pinned original physical TRF startup center')
    _same(plan['q_bounds'], {'lower_hex': _hex(lo), 'upper_hex': _hex(hi)}, 'original numerical bounds')
    _same(plan['z_bounds'], {'lower_hex': _hex(zl), 'upper_hex': _hex(zu)}, 'inward exact translated bounds')
    _same(plan['h_hex'], _hex(spans), 'original effective central spans')
    for endpoint in (zl, zu):
        _require(all(a <= x <= b for a, x, b in zip(lo, _map(center, endpoint), hi)), 'mapped endpoints inside original box')
    initial = orbit._continuation_start([0.]*7, zl, zu)
    _same(plan['initial_z_hex'], _hex(initial), 'actual pinned TRF initial inward adjustment')
    _same(plan['initial_q_hex'], _hex(_map(center, initial)), 'actual initial mapped q')
    _same(plan['solver_settings'], {'method': 'trf', 'tr_solver': 'exact', 'loss': 'linear',
        'x_scale': list(_XSCALES), 'ftol': 1e-12, 'xtol': 1e-12, 'gtol': 1e-8,
        'max_nfev': sys.maxsize, 'verbose': 0, 'workers': None, 'tr_options': {}}, 'explicit continuous exact recipe')
    _same(plan['deadline_adapter'], {'value': sys.float_info.max,
        'meaning': 'finite-platform-adapter-not-research-timeout'}, 'finite API adapter, no research clock')
    _same(plan['units'], {'origin': 'SSB', 'orientation': 'J2000', 'time_scale': 'TDB seconds since J2000',
                         'position': 'm', 'velocity': 'm/s', 'mass': 'kg'}, 'SI/TDB/J2000/SSB units')
    return inputs, spans, center, lo, hi, zl, zu


class _Audit:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.records: list[dict[str, Any]] = []
        self.refs: list[dict[str, str]] = []
        self.rows: dict[str, dict[str, Any]] = {}
        self.attempts: dict[str, dict[str, Any]] = {}
        self.objectives: list[str] = []
        self.jplans: dict[str, dict[str, Any]] = {}
        self.models: dict[str, dict[str, Any]] = {}
        self.callbacks: list[dict[str, Any]] = []
        self.errors: list[str] = []
        self.objective_requests: list[dict[str, Any]] = []
        self.callback_requests: list[dict[str, Any]] = []
        self.verification_records: list[dict[str, Any]] = []
        self.position = 0
        self.startups = 0
        self.active_jacobian: str | None = None
        self.probe_attempts: dict[str, list[str]] = {}
        self.completions: dict[str, dict[str, str]] = {}

    def ref(self, value: Any, kinds: tuple[str, ...]) -> tuple[str, dict[str, Any]]:
        _require(type(value) is dict and set(value) == {'path', 'sha256'}, 'exact immutable record reference')
        index = next((index for index, record in enumerate(self.refs) if record == value), None)
        _require(index is not None and index < self.position, 'earlier hash-pinned record reference')
        record = self.records[index]
        _require(record['kind'] in kinds, 'reference kind')
        return value['path'], record['payload']

    def load(self) -> None:
        record_dir = self.directory/'records'
        _require(record_dir.is_dir() and not record_dir.is_symlink(), 'regular record directory')
        names = sorted(record_dir.iterdir())
        _require(all(path.suffix == '.json' for path in names), 'only immutable numbered records')
        previous = None
        for index, path in enumerate(names):
            _same(path.name, f'{index:012d}.json', 'contiguous append-only sequence')
            value, pin = _read(path)
            _require(set(value) == {'schema', 'sequence', 'kind', 'previous_sha256', 'payload'}
                     and value['schema'] == _SCHEMA+'record-v1' and type(value['sequence']) is int
                     and value['sequence'] == index and type(value['payload']) is dict, 'record envelope')
            _same(value['previous_sha256'], previous, 'record hash chain')
            self.records.append(value)
            self.refs.append({'path': 'records/'+path.name, 'sha256': pin})
            previous = pin

    def point(self, value: dict[str, Any], *, probe: bool = False) -> list[float]:
        q = _words(value['q_hex'])
        z = value['raw_z_hex']
        if z is not None:
            raw = _words(z)
            _same(_hex(_map(self.center, raw)), value['q_hex'], 'one-round exact centered map')
            _require(all(a <= x <= b for a, x, b in zip(self.zlower, raw, self.zupper)), 'actual z within declared box')
        _require(probe or all(a <= x <= b for a, x, b in zip(self.lower, q, self.upper)), 'mapped q inside original box')
        phase0 = _words([value['phase0_hex']], 1)[0]
        _same(phase0.hex(), self.phase0, 'single frozen phase initializer')
        _, phase = orbit._phase(phase0, q[-1])
        _same(value['phase_hex'], phase.hex(), 'canonical delivered phase')
        _same(_number(value['phase_rad']).hex(), phase.hex(), 'numeric delivered phase')
        return q

    def native_attempt(self, payload: dict[str, Any], key: str) -> None:
        point = payload['point']
        role = point['role']
        _require(role in ('seed-first', 'objective', 'probe', 'returned-repeat', 'returned-tighter'), 'native role')
        q = self.point(payload, probe=role == 'probe')
        _same(point['parameters_hex'], payload['q_hex'][:6], 'physical six parameter words')
        _same(_hex(_vector(point['parameters'], 6)), point['parameters_hex'], 'numeric physical parameters')
        controls = physical._physical([Decimal.from_float(value) for value in q[:6]], self.inputs)
        _same(point['controls_hex'], [float(value).hex() for value in controls], 'independent physical command map')
        _same(_hex(_vector(point['controls'], 6)), point['controls_hex'], 'numeric physical command')
        _require(point['prediction'] is None and point['prediction_reason'] == 'continuous trace uses explicit Jacobian references', 'explicit trace-only model provenance')
        _require(type(point['id']) is int and point['id'] == len(self.attempts) and point['index'] == point['id'], 'native append ids')
        _require(point['profile'] == ('tighter' if role == 'returned-tighter' else 'nominal'), 'native profile follows role')
        _require(not self.attempts or len(self.rows) == len(self.attempts), 'previous native attempt closed before next')
        if role == 'objective':
            _require(payload['raw_z_hex'] is not None, 'actual solver objective z retained')
            _require(len(self.objectives) < len(self.objective_requests), 'actual objective request before native attempt')
            _same(_hex(_vector(self.objective_requests[-1]['raw_z'])), payload['raw_z_hex'], 'actual objective-request raw z')
            if not self.objectives:
                _same(payload['raw_z_hex'], self.plan['initial_z_hex'], 'actual first objective transformed startup')
            _require(point['parent'] is point['axis'] is point['sign'] is None, 'objective is not a probe or replay')
            self.objectives.append(key)
        if role == 'seed-first':
            _require(not self.attempts, 'single initial seed replay')
            _same(payload['q_hex'], self.plan['incoming_q_hex'], 'original exact seed plus zero offset')
            _require(payload['raw_z_hex'] is None and point['parent'] is point['axis'] is point['sign'] is None, 'untransformed original seed replay')
        if role == 'probe':
            _require(self.active_jacobian is not None, 'probe belongs to active Jacobian plan')
            plan = self.jplans[self.active_jacobian]
            pending = self.probe_attempts[self.active_jacobian]
            _require(len(pending) < 12 and payload['raw_z_hex'] is None, 'single planned untransformed probe')
            expected = plan['probe_plan'][len(pending)]
            _same(payload['q_hex'], expected['q_hex'], 'predispatch probe physical point')
            for field in ('axis', 'sign', 'parameters_hex', 'controls_hex'):
                _same(point[field], expected[field], 'predispatch probe '+field)
            _, center_payload = self.ref(plan['center'], ('native-completed',))
            _require(point['parent'] == center_payload['row']['id'], 'probe original objective parent')
            _same(payload['phase_hex'], center_payload['observation']['phase_hex'], 'probe common phase')
            pending.append(key)
        else:
            _require(self.active_jacobian is None, 'native nonprobe outside active Jacobian')
        if role in ('returned-repeat', 'returned-tighter'):
            _require(self.returned is not None, 'verification follows genuine optimizer return')
            _same(payload['raw_z_hex'], self.returned['payload']['raw_z_hex'], 'predispatch verification genuine returned z')
            _same(payload['q_hex'], self.returned['payload']['q_hex'], 'predispatch verification returned q and phase')
            _require(point['axis'] is point['sign'] is None, 'verification is not a finite probe')
            earlier = [value for value in self.attempts.values() if value['point']['role'] == role]
            _require(not earlier, 'one dispatched '+role)
            if role == 'returned-repeat':
                _require(point['parent'] == self.returned['selected']['row']['id'], 'predispatch nominal returned parent')
            else:
                repeats = [value for value in self.rows.values() if value['row']['role'] == 'returned-repeat' and value['error'] is None]
                _require(len(repeats) == 1 and _closed(repeats[0]['observation']), 'tighter only after completed nominal root')
                _require(point['parent'] == repeats[0]['row']['id'], 'predispatch tighter returned parent')
        self.attempts[key] = payload

    def native_result(self, payload: dict[str, Any], reference: dict[str, str], *, failed: bool) -> None:
        key, attempt = self.ref(payload['attempt'], ('native-attempt',))
        _require(key in self.attempts and key not in self.rows and key == next(reversed(self.attempts)), 'one latest pending native result')
        row = payload['row']
        began, ended = _number(row['started_monotonic_s']), _number(row['finished_monotonic_s'])
        _require(began <= ended and row['elapsed_s'] == ended-began, 'literal native elapsed time')
        for field in ('control_attempts', 'attempted_arcs', 'completed_arcs'):
            _require(type(row[field]) is int and row[field] >= 0, 'nonnegative actual row '+field)
        _require(row['control_attempts'] <= 1 and row['completed_arcs'] <= row['attempted_arcs'] <= 3,
                 'one command and three physical arcs per attempt')
        if self.rows:
            prior = next(reversed(self.rows.values()))['row']
            _require(prior['finished_monotonic_s'] <= began, 'serial native rows')
        if not failed:
            for field, value in attempt['point'].items():
                _same(row[field], value, 'immutable physical point '+field)
            _require(native._row(row, self.inputs, Decimal.from_float(began), Decimal.from_float(ended)),
                     'completed physical evidence')
            _require(payload['error'] is None, 'successful row has no error')
            _require(all(Fraction(_number(mass)) > Fraction(self.inputs['dry_mass_kg'])
                         for mass in row['boundary_masses_kg']), 'strict all-boundary dry mass')
            observation = payload['observation']
            _require(type(observation) is dict, 'completed row orbital observation')
            for field in ('q_hex', 'raw_z_hex', 'phase0_hex', 'phase_hex', 'phase_rad'):
                _same(observation[field], attempt[field], 'frozen observation '+field)
            _same(observation['offset_hex'], attempt['q_hex'][-1], 'unwrapped phase offset')
            orbit.check_observation(self.goal, row['final_state_si'], observation)
        else:
            # A failed evaluator may have produced malformed physical data; that
            # is precisely why the durable attempt was refused. Never adopt it.
            _require(type(payload['error']) is str and bool(payload['error']) and payload['observation'] is None,
                     'honest failed native tail')
            self.errors.append(payload['error'])
        self.rows[key] = payload
        self.completions[key] = reference

    def jacobian_plan(self, payload: dict[str, Any], key: str) -> None:
        center_key, center_payload = self.ref(payload['center'], ('native-completed',))
        attempt_key, attempt = self.ref(center_payload['attempt'], ('native-attempt',))
        _require(attempt_key in self.objectives and attempt_key == self.objectives[-1], 'Jacobian latest actual objective center')
        _require(self.active_jacobian is None, 'serial nonoverlapping Jacobian plan')
        _same(payload['raw_z_hex'], attempt['raw_z_hex'], 'Jacobian center genuine z')
        _same(payload['q_hex'], attempt['q_hex'], 'Jacobian center q')
        _require(type(payload['id']) is int and payload['id'] == len(self.jplans), 'Jacobian append id')
        q = _words(payload['q_hex'])
        expected = []
        for axis in range(6):
            for sign, direction in (('+', 1), ('-', -1)):
                point = list(q)
                point[axis] = float(Fraction(q[axis])+direction*Fraction(self.spans[axis]))
                delta = Fraction(point[axis])-Fraction(q[axis])
                _require(delta*direction > 0, 'distinct actual finite-difference probe')
                controls = physical._physical([Decimal.from_float(value) for value in point[:6]], self.inputs)
                expected.append({'axis': axis, 'sign': sign, 'q_hex': _hex(point), 'parameters_hex': _hex(point[:6]),
                                 'controls_hex': [float(value).hex() for value in controls], 'offset_hex': float(delta).hex()})
        _same(payload['probe_plan'], expected, 'twelve original-span probe plans')
        self.jplans[key] = {**payload, '_center_key': center_key}
        self.active_jacobian = key
        self.probe_attempts[key] = []

    def jacobian(self, payload: dict[str, Any], *, failed: bool) -> None:
        key, plan = self.ref(payload['plan'], ('jacobian-plan',))
        _require(key in self.jplans and key not in self.models, 'unique Jacobian result')
        _require(key == next(reversed(self.jplans)), 'latest serial Jacobian result')
        _require(self.active_jacobian == key, 'Jacobian closes active immutable plan')
        dispatched = self.probe_attempts[key]
        expected_refs = [self.completions[item] for item in dispatched if item in self.rows and self.rows[item]['error'] is None]
        refs = payload['probe_refs']
        _same(refs, expected_refs, 'all and only successful dispatched probe references')
        self.active_jacobian = None
        _require(type(refs) is list and len(refs) <= 12, 'twelve probe references')
        probes = []
        for reference, expected in zip(refs, plan['probe_plan']):
            _, completed = self.ref(reference, ('native-completed', 'native-failed'))
            attempt_key, attempt = self.ref(completed['attempt'], ('native-attempt',))
            _require(attempt['point']['role'] == 'probe', 'Jacobian references actual probe')
            for field in ('q_hex',):
                _same(attempt[field], expected[field], 'probe exact q')
            for field in ('axis', 'sign', 'parameters_hex', 'controls_hex'):
                _same(attempt['point'][field], expected[field], 'probe frozen '+field)
            _same(attempt['phase_hex'], self.rows[self.ref(plan['center'], ('native-completed',))[1]['attempt']['path']]['observation']['phase_hex'], 'one common probe phase')
            probes.append((attempt_key, completed))
        if failed:
            _require(type(payload['error']) is str and bool(payload['error']), 'failed Jacobian first error')
            self.errors.append(payload['error'])
            _require(len(refs) < 12, 'failed Jacobian has incomplete probe prefix')
            self.models[key] = {'complete': False}
            return
        _require(len(probes) == 12 and all(value['error'] is None for _, value in probes), 'all twelve completed probes')
        _same(payload['center'], plan['center'], 'completed Jacobian original center')
        center = self.rows[self.ref(plan['center'], ('native-completed',))[1]['attempt']['path']]['observation']
        matrix = [[0.]*7 for _ in range(6)]
        for axis in range(6):
            plus, minus = [value for _, value in probes[2*axis:2*axis+2]]
            a = _words(plus['row']['parameters_hex'], 6)[axis]
            b = _words(minus['row']['parameters_hex'], 6)[axis]
            span = Fraction(a)-Fraction(b)
            for component, (p, m, scale) in enumerate(zip(plus['row']['final_state_si'], minus['row']['final_state_si'], _SCALES)):
                matrix[component][axis] = float((Fraction(p)-Fraction(m))/(span*Fraction(scale)))
        for component, (derivative, scale) in enumerate(zip(center['derivative_si_per_rad'], _SCALES)):
            matrix[component][6] = -float(derivative)/scale
        _same(payload['matrix_hex'], [_hex(row) for row in matrix], 'independent exact-span six-by-seven Jacobian')
        _same([_hex(_vector(row)) for row in payload['matrix']], payload['matrix_hex'], 'numeric Jacobian words')
        self.models[key] = {'complete': True, 'matrix': matrix, 'raw_z_hex': plan['raw_z_hex'], 'center': center}

    def startup(self, payload: dict[str, Any]) -> None:
        _require(self.startups == 0, 'one actual startup radius')
        self.startups += 1
        _same(payload['initial_z_hex'], self.plan['initial_z_hex'], 'startup actual z')
        _same(payload['initial_q_hex'], self.plan['initial_q_hex'], 'startup actual q')
        models = [value for value in self.models.values() if value['complete']]
        _require(len(models) == 1, 'one first completed startup Jacobian')
        first = models[0]
        _same(first['raw_z_hex'], self.plan['initial_z_hex'], 'first model is actual adjusted startup')
        g = _gradient(first['matrix'], first['center']['scaled_residual'])
        _same(payload['gradient_hex'], _hex(g), 'initial genuine padded gradient')
        delta = _delta(_words(self.plan['initial_z_hex']), g, self.zlower, self.zupper)
        _same(_number(payload['initial_delta']).hex(), delta.hex(), 'pinned actual initial trust radius')

    def callback(self, payload: dict[str, Any]) -> None:
        _require(len(self.callbacks) < len(self.callback_requests), 'actual callback request retained')
        _same(_hex(_vector(self.callback_requests[-1]['raw_z'])), payload['raw_z_hex'], 'callback-request raw z identity')
        _, completed = self.ref(payload['objective'], ('native-completed',))
        key, attempt = self.ref(completed['attempt'], ('native-attempt',))
        _require(key in self.objectives, 'callback actual objective')
        matches = [item for item in self.objectives if item in self.rows
                   and self.attempts[item]['raw_z_hex'] == payload['raw_z_hex']]
        _require(matches and key == matches[-1], 'callback latest genuine exact-z objective')
        _same(payload['raw_z_hex'], attempt['raw_z_hex'], 'callback actual accepted z')
        _same(payload['q_hex'], attempt['q_hex'], 'callback mapped accepted q')
        closed = _closed(completed['observation'])
        _same(payload['closed'], closed, 'callback original nominal closure')
        _same(payload['stop_requested'], closed, 'callback stop exactly on closure')
        self.callbacks.append(payload)

    def optimizer(self, payload: dict[str, Any]) -> None:
        import numpy as np
        raw = payload['optimizer']
        z = _words(raw['x_hex'])
        _same(_hex(_vector(raw['x'])), raw['x_hex'], 'genuine raw solver z words')
        _same(payload['raw_z_hex'], raw['x_hex'], 'returned raw z identity')
        _same(payload['q_hex'], _hex(_map(self.center, z)), 'returned actual mapped q')
        selected_key, selected = self.ref(payload['selected'], ('native-completed',))
        key, attempt = self.ref(selected['attempt'], ('native-attempt',))
        matches = [key for key in self.objectives if self.attempts[key]['raw_z_hex'] == raw['x_hex'] and key in self.rows]
        _require(matches and key == matches[-1], 'latest genuine returned objective by z, not q alias')
        _same(attempt['q_hex'], payload['q_hex'], 'selected returned q mapping')
        fun = _vector(raw['fun'])
        _require(type(raw['fun'][-1]) is float and fun[-1].hex() == (0.).hex(), 'genuine float positive-zero solver tail')
        _same(_hex(fun[:6]), _hex(_vector(selected['observation']['scaled_residual'], 6)), 'actual physical six return residuals')
        _require(type(raw['nfev']) is int and raw['nfev'] == len(self.objective_requests), 'all actual objective calls')
        complete_models = [value for value in self.models.values() if value['complete']]
        _require(type(raw['njev']) is int and raw['njev'] == len(complete_models), 'all actual supplied Jacobians')
        matching = [value for value in complete_models if value['raw_z_hex'] == raw['x_hex']]
        _require(bool(matching), 'returned current gradient Jacobian')
        gradient = _gradient(matching[-1]['matrix'], fun[:6])
        _same(_hex(_vector(raw['grad'])), _hex(gradient), 'actual centered solver gradient')
        optimality_z, optimality_gradient = z, gradient
        if raw['status'] == -2:
            # Pinned TRF invokes the callback after updating x/J/g, but before
            # the next loop recomputes g_norm. Preserve its previous-iteration
            # diagnostic rather than relabelling it as the returned gradient.
            _require(self.callbacks and self.callbacks[-1]['stop_requested'], 'actual terminating closure callback')
            previous = self.callbacks[-2]['raw_z_hex'] if len(self.callbacks) > 1 else self.plan['initial_z_hex']
            previous_models = [value for value in complete_models if value['raw_z_hex'] == previous]
            _require(bool(previous_models), 'prior accepted outer-center Jacobian')
            prior = previous_models[-1]
            optimality_z = _words(previous)
            optimality_gradient = _gradient(prior['matrix'], prior['center']['scaled_residual'])
        values, _ = _cl(optimality_z, optimality_gradient, self.zlower, self.zupper)
        optimality = float(np.linalg.norm(np.asarray(optimality_gradient)*np.asarray(values), ord=np.inf))
        _same(_number(raw['optimality']).hex(), optimality.hex(), 'pinned TRF bounded-gradient diagnostic')
        _same(_number(raw['cost']).hex(), float(.5*np.dot(np.asarray(fun), np.asarray(fun))).hex(), 'genuine seven-word solver cost')
        _same(raw['active_mask'], _active(z, self.zlower, self.zupper), 'original active-bound mask')
        _require(type(raw['status']) is int and raw['status'] in (-2, 0, 1, 2, 3, 4)
                 and type(raw['success']) is bool and raw['success'] is (raw['status'] > 0)
                 and type(raw['message']) is str, 'actual solver termination metadata')
        _require(raw['status'] != 0 or raw['nfev'] == sys.maxsize, 'no hidden capped solver stop')
        _require((raw['status'] == -2) == any(value['stop_requested'] for value in self.callbacks), 'genuine nominal callback termination')
        if raw['status'] == -2:
            _same(payload['raw_z_hex'], self.callbacks[-1]['raw_z_hex'], 'returned actual stopping callback z')
            _same(payload['q_hex'], self.callbacks[-1]['q_hex'], 'returned actual stopping callback q and phase')
        self.returned = {'payload': payload, 'selected_key': selected_key, 'selected': selected}

    def run(self) -> dict[str, Any]:
        bundle, input_pin = _read(self.directory/'input.json')
        result_path = self.directory/'result.json'
        self.result, result_pin = _read(result_path) if result_path.exists() else (None, None)
        plan_path = self.directory/'plan.json'
        self.returned: dict[str, Any] | None = None
        self.phase0: str | None = None
        self.load()
        if not plan_path.exists():
            return self.preflight(bundle, input_pin, result_pin)
        self.plan, plan_pin = _read(plan_path)
        _require(self.plan['schema'] == _SCHEMA+'plan-v1' and self.plan['method'] == METHOD, 'continuous plan identity')
        _same(self.plan['input_sha256'], input_pin, 'literal admitted input hash')
        self.inputs, self.spans, self.center, self.lower, self.upper, self.zlower, self.zupper = _geometry(bundle, self.plan)
        self.goal = orbit._goal(bundle['goal'])
        names = {'research_continuous_shooting.py', 'research_orbit_closure.py', 'research_native_closure.py',
                 'research_central_trial.py', 'research_sensitivity.py', 'research_orbit_goal.py'}
        _require(type(self.plan['source_sha256']) is dict and
                 {Path(name).name for name in self.plan['source_sha256']} == names and len(self.plan['source_sha256']) == 6,
                 'complete six-module production source inventory')
        for name, digest in self.plan['source_sha256'].items():
            path = Path(name)
            _require(path.is_absolute() and path.is_file() and not path.is_symlink()
                     and path.resolve() == Path(__file__).resolve().parent/path.name, 'pinned authoritative source file')
            _same(_pin(path.read_bytes()), digest, 'unchanged source bytes '+name)
        initializer_ref = optimizer_ref = None
        for index, (reference, record) in enumerate(zip(self.refs, self.records)):
            self.position = index
            payload, key, kind = record['payload'], reference['path'], record['kind']
            if kind == 'initializer':
                _require(initializer_ref is None and not self.attempts, 'one initializer before physical attempts')
                orbit.check_initializer(self.goal, bundle['seed']['final_state_si'], payload)
                self.phase0 = payload.get('selected_phase_hex') if payload.get('status') == 'completed' else None
                initializer_ref = reference
            elif kind == 'objective-request':
                _require(self.phase0 is not None and optimizer_ref is None, 'objective request inside continuous solve')
                _require(len(self.objectives) == len(self.objective_requests), 'previous objective request dispatched before next')
                _require(type(payload['request']) is int and payload['request'] == len(self.objective_requests)+1,
                         'literal objective request sequence')
                _require(type(payload['raw_z']) is list, 'durable solver coordinate snapshot')
                self.objective_requests.append(payload)
            elif kind == 'callback-request':
                _require(type(payload['index']) is int and payload['index'] == len(self.callback_requests),
                         'literal callback request sequence')
                _require(type(payload['raw_z']) is list, 'durable callback coordinate snapshot')
                self.callback_requests.append(payload)
            elif kind == 'native-attempt':
                _require(self.phase0 is not None, 'phase fixed before native dispatch')
                self.native_attempt(payload, key)
            elif kind in ('native-completed', 'native-failed'):
                self.native_result(payload, reference, failed=kind == 'native-failed')
            elif kind == 'jacobian-plan':
                self.jacobian_plan(payload, key)
            elif kind in ('jacobian-completed', 'jacobian-failed'):
                self.jacobian(payload, failed=kind == 'jacobian-failed')
            elif kind == 'startup':
                self.startup(payload)
            elif kind == 'callback':
                self.callback(payload)
            elif kind == 'optimizer-return':
                _require(optimizer_ref is None, 'one continuous optimizer return')
                # Invalid actual raw returns are durable refusals, never selected
                # observations. A completed result always takes the strict path.
                if self.result is not None and self.result['selected'] is None and self.result['first_error'] is not None:
                    _require(type(payload['optimizer']) is dict, 'retained refused raw optimizer snapshot')
                    for field in ('raw_z_hex', 'q_hex'):
                        if payload[field] is not None:
                            _words(payload[field])
                    if payload['selected'] is not None:
                        self.ref(payload['selected'], ('native-completed',))
                else:
                    self.optimizer(payload)
                optimizer_ref = reference
            elif kind == 'failure':
                _require(type(payload['error']) is str and bool(payload['error'])
                         and type(payload['exception_type']) is str, 'first failure record')
                self.errors.append(payload['error'])
                _require(index == len(self.records)-1, 'failure is final immutable record')
            elif kind == 'verification':
                _require(not self.verification_records and self.returned is not None, 'one returned verification record')
                self.verification_records.append(payload)
            else:
                raise ValueError('continuous audit: unknown record kind '+str(kind))
        self.position = len(self.records)
        result = self.result
        if result is None:
            return self.report(input_pin, plan_pin, None, False, False, None)
        self.summary(result, input_pin, plan_pin)
        _same(result['initializer'], initializer_ref, 'actual initializer reference')
        _same(result['optimizer'], optimizer_ref, 'actual optimizer return reference')
        _same(result['qualification_only'], bundle['provenance']['data_profile'] == 'synthetic-qualification', 'literal input data profile')
        _same(result['phase0_hex'], self.phase0, 'one initializer phase reference')
        _same(result['phase0_rad'], float.fromhex(self.phase0) if self.phase0 is not None else None, 'numeric initializer phase')
        complete = result['status'] == 'completed'
        _require(result['status'] in ('completed', 'partial-failed', 'preflight-refused'), 'honest result status')
        _require((result['first_error'] is None) is complete, 'complete result versus original first error')
        if self.errors:
            _same(result['first_error'], self.errors[0], 'original first failure preserved')
        if complete:
            _require(not self.errors and len(self.rows) == len(self.attempts) and self.returned is not None
                     and result['final_resources_verified'] is True and self.startups == 1
                     and len(self.objectives) == len(self.objective_requests)
                     and len(self.callbacks) == len(self.callback_requests) and self.active_jacobian is None,
                     'complete continuous evidence and final resources')
        _same(result['selected'], self.returned['payload']['selected'] if self.returned else None, 'genuine selected return reference')
        nominal, tighter, numerical, boundaries, confirmed = self.verification(result, bundle, complete)
        for field, value in (('nominal_closure', nominal), ('tighter_closure', tighter),
                             ('numerical_agreement', numerical), ('boundary_agreement', boundaries),
                             ('confirmed_closure', confirmed)):
            _same(result[field], value, 'original scientific gate '+field)
        if self.verification_records:
            recorded = self.verification_records[0]
            _same(recorded['verification'], result['verification'], 'verification immutable row references')
            for field in ('nominal_closure', 'tighter_closure', 'numerical_agreement', 'boundary_agreement'):
                _same(recorded[field], result[field], 'verification recorded gate '+field)
            _, repeat = self.ref(result['verification']['returned_repeat'], ('native-completed',))
            replay = self.replay(self.returned['selected']['row'], repeat['row'])
            _same(recorded['replay'], replay, 'original nominal replay diagnostic arithmetic')
        _require(not complete or len(self.verification_records) == 1, 'completed single verification record')
        if self.returned and complete:
            expected = {-2: 'callback-stop', 0: 'platform-counter-ceiling', 1: 'stationary', 2: 'cost-stagnation',
                        3: 'step-stagnation', 4: 'cost-step-stagnation'}[self.returned['payload']['optimizer']['status']]
            _same(result['termination'], expected, 'actual numerical stop classification')
        return self.report(input_pin, plan_pin, result_pin, complete, confirmed, result)

    def summary(self, result: dict[str, Any], input_pin: str, plan_pin: str | None) -> None:
        _require(result['schema'] == _SCHEMA+'result-v1' and result['method'] == METHOD, 'new result method/schema')
        _same(result['input_sha256'], input_pin, 'result immutable input hash')
        _same(result['plan_sha256'], plan_pin, 'result immutable plan hash')
        _same(result['records'], len(self.records), 'all immutable journal records counted')
        _same(result['last_record_sha256'], self.refs[-1]['sha256'] if self.refs else None, 'final journal hash')
        _require(all(result[field] is False for field in _GLOBAL), 'all global acceptance flags remain false')
        models = [value for value in self.models.values() if value['complete']]
        counts = {'objective_requests': len(self.objective_requests), 'jacobians': len(models),
                  'native_evaluations': len(self.attempts), 'control_attempts': 0, 'attempted_arcs': 0,
                  'completed_arcs': 0, 'callbacks': len(self.callback_requests),
                  'solver_calls': int(bool(self.objective_requests or result['counters']['solver_calls']))}
        _require(type(result['counters']['solver_calls']) is int and result['counters']['solver_calls'] in (0, 1),
                 'one solver call, no restart')
        for row in self.rows.values():
            for field in ('control_attempts', 'attempted_arcs', 'completed_arcs'):
                counts[field] += row['row'][field]
        _same(result['counters'], counts, 'literal unbounded actual work counters')
        began, ended = _number(result['started_monotonic_s']), _number(result['finished_monotonic_s'])
        _require(began <= ended and result['elapsed_s'] == ended-began, 'actual result elapsed time without quota')
        if (self.directory/'checkpoint.json').exists():
            checkpoint, _ = _read(self.directory/'checkpoint.json')
            _same(checkpoint, result, 'final small checkpoint matches immutable result summary')

    def preflight(self, bundle: dict[str, Any], input_pin: str, result_pin: str | None) -> dict[str, Any]:
        result = self.result
        _require(result is not None, 'refused preflight has durable result')
        _require(len(self.records) == 1 and self.records[0]['kind'] == 'failure', 'zero-work preflight failure trace')
        payload = self.records[0]['payload']
        _require(type(payload['error']) is str and bool(payload['error']), 'original preflight failure')
        self.summary(result, input_pin, None)
        _same(result['first_error'], payload['error'], 'original preflight error preserved')
        _require(result['status'] == 'preflight-refused' and result['initializer'] is result['optimizer'] is result['selected'] is None
                 and result['final_resources_verified'] is False, 'unadopted zero-work preflight refusal')
        _require(all(value is None for value in result['verification'].values()), 'no preflight physical verification')
        _require(all(result[key] is None for key in ('nominal_closure', 'tighter_closure', 'numerical_agreement', 'boundary_agreement'))
                 and result['confirmed_closure'] is False, 'no preflight closure claims')
        return self.report(input_pin, None, result_pin, False, False, result)

    @staticmethod
    def replay(first: dict[str, Any], second: dict[str, Any]) -> dict[str, float]:
        # Preserve the producer's historical binary64 replay diagnostic. The
        # acceptance gate is checked separately by the Decimal/Fraction oracle.
        position = math.dist(first['final_state_si'][:3], second['final_state_si'][:3])
        velocity = math.dist(first['final_state_si'][3:], second['final_state_si'][3:])
        return {'position_m': position, 'velocity_m_s': velocity,
                'mass_kg': abs(first['final_mass_kg']-second['final_mass_kg'])}

    def verification(self, result: dict[str, Any], bundle: dict[str, Any], complete: bool) -> tuple[Any, Any, Any, Any, bool]:
        refs = result['verification']
        _require(set(refs) == {'seed', 'returned_repeat', 'returned_tighter'}, 'three explicit physical verification references')
        seed = [key for key, value in self.attempts.items() if value['point']['role'] == 'seed-first']
        _require(len(seed) <= 1, 'one initial seed replay')
        if refs['seed'] is not None:
            _, payload = self.ref(refs['seed'], ('native-completed',))
            _same(payload['attempt']['path'], seed[0], 'initial seed reference')
            if complete:
                native._replay_gate(native._replay(payload['row'], bundle['seed']))
                for field in ('final_state_si', 'residual_si', 'scaled_residual'):
                    _same(_hex(_vector(payload['row'][field], 6)), _hex(_vector(bundle['seed'][field], 6)), 'exact incoming seed '+field)
                _same(_number(payload['row']['final_mass_kg']).hex(), _number(bundle['seed']['final_mass_kg']).hex(), 'exact incoming seed mass')
        else:
            _require(not complete, 'complete seed replay required')
        if self.returned is None:
            _require(refs['returned_repeat'] is refs['returned_tighter'] is None, 'no unreturned verification adoption')
            return None, None, None, None, False
        repeat = None
        if refs['returned_repeat'] is not None:
            _, repeat = self.ref(refs['returned_repeat'], ('native-completed',))
            _, attempt = self.ref(repeat['attempt'], ('native-attempt',))
            _require(attempt['point']['role'] == 'returned-repeat', 'nominal genuine-return replay')
            _same(attempt['q_hex'], self.returned['payload']['q_hex'], 'returned command and phase unchanged')
            _same(attempt['raw_z_hex'], self.returned['payload']['raw_z_hex'], 'returned replay actual z unchanged')
            _require(attempt['point']['parent'] == self.returned['selected']['row']['id'], 'returned nominal replay parent')
            if complete:
                native._replay_gate(native._replay(repeat['row'], self.returned['selected']['row']))
        else:
            _require(not complete, 'completed result has returned nominal replay')
        nominal = _closed(repeat['observation']) if repeat and result['nominal_closure'] is not None else None
        _require(sum(value['point']['role'] == 'returned-repeat' for value in self.attempts.values()) <= 1, 'single returned nominal repeat')
        if refs['returned_tighter'] is None:
            _require(not complete or nominal is not True, 'nominal root requires conditional tighter confirmation')
            return nominal, None, None, None, False
        _require(nominal is True, 'tighter only after nominal root')
        _, tighter = self.ref(refs['returned_tighter'], ('native-completed',))
        _, attempt = self.ref(tighter['attempt'], ('native-attempt',))
        _require(attempt['point']['role'] == 'returned-tighter' and attempt['point']['profile'] == 'tighter', 'single conditional tighter role')
        _require(attempt['point']['parent'] == repeat['row']['id'], 'tighter replay parent is returned nominal')
        _same(attempt['q_hex'], self.returned['payload']['q_hex'], 'same tighter physical command and phase')
        _same(attempt['raw_z_hex'], self.returned['payload']['raw_z_hex'], 'same tighter solver coordinate')
        _require(sum(value['point']['role'] == 'returned-tighter' for value in self.attempts.values()) == 1, 'tighter dispatched exactly once')
        _, numerical = orbit._locality_boundaries(repeat['row'], tighter['row'])
        boundaries = [self.replay({'final_state_si': repeat['row']['boundary_states_si'][i],
                                    'final_mass_kg': repeat['row']['boundary_masses_kg'][i]},
                                   {'final_state_si': tighter['row']['boundary_states_si'][i],
                                    'final_mass_kg': tighter['row']['boundary_masses_kg'][i]}) for i in range(4)]
        closed = _closed(tighter['observation'])
        return nominal, closed, numerical, boundaries, bool(complete and nominal and closed and numerical)

    def report(self, input_pin: str, plan_pin: str | None, result_pin: str | None, complete: bool,
               confirmed: bool, result: dict[str, Any] | None) -> dict[str, Any]:
        return {'schema': _SCHEMA+'audit-v1', 'method': METHOD, 'passed': True, 'complete': complete,
                'confirmed_closure': confirmed, 'input_sha256': input_pin, 'plan_sha256': plan_pin,
                'result_sha256': result_pin, 'records': len(self.records), 'native_evaluations': len(self.attempts),
                'jacobians': sum(value['complete'] for value in self.models.values()), 'objective_requests': len(self.objective_requests),
                'result_present': result is not None, 'first_error': result['first_error'] if result else None,
                'returned_exact_cost_fraction': str(_cost(self.returned['selected']['observation'])) if self.returned else None,
                'scientific_acceptance': False, 'model_adopted': False, 'continuous_safety_verified': False}


def audit(directory: Path) -> dict[str, Any]:
    """Reconstruct immutable continuous evidence without dynamics or research quotas.

    A valid incomplete trace receives ``complete=False``; invalid/tampered bytes
    raise ValueError. Numerical closure does not establish physical mission safety.
    """
    _require(directory.is_dir() and not directory.is_symlink(), 'saved science directory')
    try:
        with localcontext() as context:
            context.prec = 90
            return _Audit(directory).run()
    except (KeyError, TypeError, IndexError, ArithmeticError, OverflowError) as exc:
        raise ValueError(f'continuous audit: malformed evidence: {exc}') from exc

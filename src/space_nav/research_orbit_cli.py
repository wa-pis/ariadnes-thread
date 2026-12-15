"""E29 cold admission and supervision, reusing the maintained research entry.

The synthetic profile replaces only data/evaluator identities. It cannot grant
retained physical admission. No ephemeris import or saved scientific execution
occurs during module import or argument parsing.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import fcntl
from fractions import Fraction
from hashlib import sha256
import importlib.metadata
import importlib.util
import math
import os
from pathlib import Path
import signal
import time
from typing import Any
from collections.abc import Callable, Iterator

from . import research_native_closure_cli as entry
from . import research_sensitivity as sensitivity
from . import research_sensitivity_archive as archive
from . import research_sensitivity_cli as cli

METHOD = 'native-trf-lsmr-free-mars-phase-v1'
PHASES = ('orbit-native', 'orbit-audit')
CAPS = {'orbit-native': 1320., 'orbit-audit': 60., 'total': 1500.}
FILES = {'orbit-native': 'orbit-result.json', 'orbit-audit': 'orbit-audit.json'}
EXTRA_BYTES = 16 * 1024 * 1024
SNAPSHOT_BYTES = 256 * 1024 * 1024
META_BYTES = 256 * 1024
ADMISSION = 'orbit-native-admission-completion.json'
PINS = {
    'original': '14f52942f981c84139cbc5a9c3bb44cec61c37ebcb69767e7f48c2ebb10bc375',
    'e27': 'bcb14626f8f6a93da6bde14682f4bd4c47ee38ed9c7e6d4cbf1837246a73f23e',
    'r1': '3606bb0a2af29a693a4c5192d88dcffd96a20a81b2d84771e916fbcdda7af8c0',
    'boundary': '81d78ecf6e4e80b55e9d909f929a879b2e392667387ec2569632aa99a6b41063',
}


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError('E29 '+label)


def _identity(record: Any, label: str) -> None:
    _require(type(record) is dict and set(record) == {'path', 'sha256'}
             and type(record['path']) is str and Path(record['path']).is_absolute()
             and str(Path(record['path']).resolve()) == record['path']
             and type(record['sha256']) is str and len(record['sha256']) == 64
             and all(c in '0123456789abcdef' for c in record['sha256']), label+' canonical identity')


def _scipy_sources() -> dict[str, str]:
    pins = entry._scipy_sources()
    scipy = importlib.metadata.distribution('scipy')
    for name in ('scipy/optimize/_optimize.py', 'scipy/sparse/linalg/_isolve/lsmr.py',
                 'scipy/sparse/linalg/_interface.py'):
        path = Path(scipy.locate_file(name)).resolve()
        pins[str(path)] = cli._digest(path)
    _require(importlib.metadata.version('numpy') == '1.26.4', 'pinned NumPy1.26.4')
    return pins


def _sources(request: dict[str, Any]) -> None:
    entry._same(request['source_sha256'], archive._sources(), 'E29 current source inventory')
    entry._same(request['scipy_source_sha256'], _scipy_sources(), 'E29 installed solver sources')
    factory = request['native_factory']
    entry._same(cli._digest(Path(factory['path'])), factory['sha256'], 'E29 evaluator source')
    for record in [*request['capsules'].values(), *request['references'].values()]:
        entry._same(cli._digest(Path(record['path'])), record['sha256'], 'E29 saved input unchanged')
    cli._check(request['deadline_s'])


def _request(path: Path, *, verify_sources: bool = True) -> dict[str, Any]:
    value = cli._read(path)
    _require(set(value) == {'schema', 'method', 'data_profile', 'capsules', 'references', 'native_factory',
                           'source_sha256', 'scipy_source_sha256', 'output', 'start_s', 'deadline_s'}
             and value['schema'] == 'ariadna-e29-request-v1' and value['method'] == METHOD,
             'fixed request schema/method')
    _require(value['data_profile'] in ('retained', 'synthetic-qualification'), 'explicit data profile')
    _require(type(value['capsules']) is dict and set(value['capsules']) == {'original', 'e27'}
             and type(value['references']) is dict and set(value['references']) == {'r1', 'boundary'},
             'two closed capsules and two reference roles')
    for role, record in [*value['capsules'].items(), *value['references'].items(),
                         ('native_factory', value['native_factory'])]:
        _identity(record, role)
        if value['data_profile'] == 'retained' and role in PINS:
            entry._same(record['sha256'], PINS[role], 'E29 fixed retained '+role)
    _require(type(value['output']) is str and Path(value['output']).is_absolute()
             and str(Path(value['output']).resolve()) == value['output'], 'canonical output')
    start, deadline = [sensitivity.number(value[key], key) for key in ('start_s', 'deadline_s')]
    _require(0 <= start <= time.monotonic() < deadline
             and 0 < Fraction(deadline)-Fraction(start) <= 1500, 'original1500-second parent clock')
    if value['data_profile'] == 'retained':
        entry._same(value['native_factory']['path'], str(Path(entry.__file__).with_name(
            'research_sensitivity_native.py').resolve()), 'retained authoritative evaluator')
    else:
        _require(Path(value['native_factory']['path']).name != 'research_sensitivity_native.py',
                 'qualification cannot load authoritative native evaluator')
    if verify_sources:
        _sources(value)
    return value


def _reference(record: dict[str, str], deadline_s: float) -> dict[str, Any]:
    path = Path(record['path'])
    cli._check(deadline_s)
    _require(path.stat().st_size <= EXTRA_BYTES, 'bounded reference record')
    entry._same(cli._digest(path), record['sha256'], 'reference content pin')
    value = cli._read(path)
    entry._same(cli._digest(path), record['sha256'], 'reference unchanged after read')
    cli._check(deadline_s)
    return value


def _goal(inputs: dict[str, Any], reference: dict[str, Any], boundary: dict[str, Any]) -> dict[str, Any]:
    from .research_orbit_goal import OrbitGoal, target
    prior = inputs['native']['prior']
    candidate = prior['candidate']
    _require(reference['status'] == boundary['status'] == 'passed', 'successful saved references')
    _require(reference['reference_id'] == 'r1-m2-reserve-reference'
             and type(reference['runs']) is list and bool(reference['runs']), 'R1 body endpoint identity')
    run = reference['runs'][0]
    for value in (reference['normalized_scenario'], reference['provenance']['normalized_scenario'],
                  run['provenance']['normalized_scenario']):
        entry._same(value, prior['scenario'], 'R1 original scenario')
    entry._same(run['selected'], candidate, 'R1 original candidate')
    entry._same(inputs['context']['candidate'], candidate, 'original context candidate')
    fixture_role, template_role = ('examples/r1_m2_reserve_reference.toml',
                                   'examples/m3_feasible_mission.toml')
    identity = reference['identity']['file_sha256']
    _require(type(identity) is dict, 'R1 scenario identity map')
    for role in (fixture_role, template_role):
        pin = identity[role]
        _require(type(pin) is str and len(pin) == 64
                 and all(c in '0123456789abcdef' for c in pin), 'R1 scenario role SHA256')
    entry._same(identity[template_role], prior['scenario_sha256'], 'R1 original template digest')
    for provenance in (reference['provenance'], run['provenance']):
        manifest, files = provenance['manifest'], provenance['identity']['file_sha256']
        _require(type(files) is dict, 'R1 provenance identity map')
        for role in (fixture_role, template_role):
            entry._same(files[role], identity[role], 'R1 scenario role identity')
        # R1 copies the template values, but its comments have a separate byte identity.
        entry._same(manifest['scenario_sha256'], files[fixture_role], 'R1 fixture scenario digest')
        entry._same(manifest['spice'], prior['runtime']['spice'], 'R1 kernel inventory')
    body = run['endpoints']['arrival']['body_state']
    _require(body['body'] == 'Mars' and body['origin'] == 'SSB' and body['orientation'] == 'J2000',
             'coepoch Mars SSB/J2000 body state')
    epoch = sensitivity.number(body['epoch_tdb_s'], 'Mars epoch')
    for value in (candidate['arrival_epoch_tdb_s'], prior['environment']['final_epoch_tdb_s'],
                  inputs['context']['target_state']['epoch_tdb_s']):
        entry._same(epoch.hex(), sensitivity.number(value).hex(), 'fixed cutoff TDB epoch')
    orbit = prior['scenario']['target_orbit']
    _require(orbit['central_body'] == 'Mars' and orbit['true_anomaly_rad'] == 0., 'original zero-phase Mars orbit')
    fields = [field for field in prior['environment']['harmonic_fields'] if field['body'] == 'Mars']
    _require(len(fields) == 1, 'unique Mars harmonic constants')
    field = fields[0]
    rows = boundary['rows']
    _require(type(rows) is list and len(rows) == 2 and rows[1]['body'] == 'Mars', 'independent0136 Mars row')
    row = rows[1]
    entry._same(row['stored_body'], body, 'independent stored Mars state')
    entry._same(row['orbit'], orbit, 'independent original orbit')
    entry._same(row['shape_radius_m'], field['orbit_shape_radius_m'], 'orbital shape radius')
    entry._same(row['gm_m3_s2'], field['gravitational_parameter_m3_s2'], 'Mars harmonic GM')
    endpoint = row['stored_endpoint']
    entry._same(endpoint, inputs['context']['target_state'], 'independent authoritative old target')
    stored_target = [*endpoint['position_m'], *endpoint['velocity_m_s']]
    entry._same(sensitivity.words(stored_target), sensitivity.words(inputs['target_state_si']),
                'original target words')
    radius = sensitivity.number(field['orbit_shape_radius_m'], 'orbit shape radius')
    rp = radius+sensitivity.number(orbit['periapsis_altitude_m'], 'periapsis altitude')
    ra = radius+sensitivity.number(orbit['apoapsis_altitude_m'], 'apoapsis altitude')
    _require(radius > 0 and radius <= rp <= ra, 'ordered nonnegative orbit altitudes')
    goal = OrbitGoal(epoch_tdb_s=epoch,
                     body_state_si=tuple(sensitivity.vector([*body['position_m'], *body['velocity_m_s']])),
                     semi_major_axis_m=(rp+ra)/2., eccentricity=orbit['eccentricity'],
                     inclination_rad=orbit['inclination_rad'], raan_rad=orbit['raan_rad'],
                     argument_of_periapsis_rad=orbit['argument_of_periapsis_rad'],
                     gm_m3_s2=field['gravitational_parameter_m3_s2'])
    zero = target(goal, 0.)[0]
    errors = [a-b for a, b in zip(zero, inputs['target_state_si'])]
    _require(math.hypot(*errors[:3]) <= .001 and math.hypot(*errors[3:]) <= 1e-6,
             'absolute zero-phase target parity')
    return goal.to_record()


def load_bundle(request_path: Path, *, audit_deadline_s: float | None = None) -> dict[str, Any]:
    """Authenticate the actual E27 return and one new orbit boundary without propagation."""
    request = _request(request_path)
    preparation_deadline = min(entry._deadline(request['start_s'], 120.), request['deadline_s'])
    admission_deadline = preparation_deadline if audit_deadline_s is None else min(
        sensitivity.number(audit_deadline_s, 'audit deadline'), request['deadline_s'],
        entry._deadline(time.monotonic(), 60.))
    cli._check(admission_deadline)
    admission = {**request, 'deadline_s': admission_deadline}
    model = entry._saved_e27_model(admission)
    reference, boundary = [_reference(request['references'][role], admission_deadline)
                           for role in ('r1', 'boundary')]
    goal = _goal(model['inputs'], reference, boundary)
    result = {'schema': 'ariadna-e29-input-v1', 'method': METHOD, 'inputs': deepcopy(model['inputs']),
              'seed': deepcopy(model['center']), 'goal': goal,
              'provenance': {**deepcopy(model['provenance']), 'data_profile': request['data_profile'],
                  'qualification_only': request['data_profile'] == 'synthetic-qualification',
                  'campaign_start_s': request['start_s'], 'preparation_deadline_s': preparation_deadline,
                  'r1_sha256': request['references']['r1']['sha256'],
                  'boundary_sha256': request['references']['boundary']['sha256']}}
    _sources(request)
    cli._check(admission_deadline)
    return result


def _factory(request: dict[str, Any]) -> Any:
    if request['data_profile'] == 'retained':
        return entry._factory(request)
    record = request['native_factory']
    path = Path(record['path'])
    entry._same(cli._digest(path), record['sha256'], 'qualification factory before import')
    spec = importlib.util.spec_from_file_location('_e29_qualification_factory', path)
    _require(spec is not None and spec.loader is not None, 'qualification factory specification')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    entry._same(cli._digest(path), record['sha256'], 'qualification factory after import')
    _require(getattr(module, 'qualification_only', None) is True, 'explicit qualification-only evaluator')
    _require(callable(getattr(module, 'prepare_trial', None)), 'qualification prepare callable')
    optional_solver = getattr(module, 'qualification_solver', None)
    _require(optional_solver is None or callable(optional_solver), 'qualification solver callable')
    if optional_solver is not None:
        module.prepare_trial._e29_qualification_solver = optional_solver
    return module.prepare_trial



def _checkpoint(value: dict[str, Any], sequence: int) -> dict[str, Any]:
    """Retain each last changed record without duplicating complete histories."""
    histories = ('rows', 'observations', 'orbit_observations', 'observation_plans', 'jacobians', 'callbacks')
    result = {'schema': 'ariadna-e29-checkpoint-v1', 'sequence': sequence,
              'header': {key: deepcopy(item) for key, item in value.items()
                         if key not in (*histories, 'initializer')}}
    for key in histories:
        history = value.get(key)
        if isinstance(history, list):
            result[key+'_count'] = len(history)
            result[key+'_last'] = deepcopy(history[-1]) if history else None
    initializer = value.get('initializer')
    if isinstance(initializer, dict):
        result['initializer'] = {}
        for key, item in initializer.items():
            if isinstance(item, list):
                result['initializer'][key+'_count'] = len(item)
                result['initializer'][key+'_last'] = deepcopy(item[-1]) if item else None
            else:
                result['initializer'][key] = deepcopy(item)
    else:
        result['initializer'] = deepcopy(initializer)
    return result


def _metadata(path: Path) -> bool:
    return path.name == '.budget.lock' or path.suffix == '.json' and path.name.endswith(
        ('-claim.json', '-parent.json', '-completion.json', '-veto.json'))


def _byte_totals(output: Path) -> tuple[int, int, int]:
    data, metadata, snapshots = 0, 0, 0
    for path in output.rglob('*'):
        _require(not path.is_symlink(), 'evidence symlink refused')
        if path.is_file():
            size = path.stat().st_size
            if 'snapshots' in path.relative_to(output).parts:
                _require(size <= EXTRA_BYTES, 'bounded native snapshot')
                snapshots += size
            elif _metadata(path):
                metadata += size
            else:
                data += size
    return data, metadata, snapshots


@contextmanager
def _locked_output(output: Path) -> Iterator[tuple[int, int, int]]:
    # The parent drains logs while the child publishes checkpoints/reports. One
    # narrow E29 lock makes prospective byte checks atomic between those writers.
    descriptor = os.open(output/'.budget.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'a+b') as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            totals = _byte_totals(output)
            _require(totals[0] <= EXTRA_BYTES-META_BYTES and totals[1] <= META_BYTES
                     and totals[2] <= SNAPSHOT_BYTES, 'diagnostic/log/snapshot byte ceiling')
            yield totals
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def _data_budget(output: Path) -> None:
    with _locked_output(output):
        pass


def _write_evidence(path: Path, value: Any) -> None:
    """Reserve every payload before publication; failure metadata has its own reserve."""
    payload = cli._bytes(value)
    snapshot = path.parent.name == 'snapshots'
    output = path.parent.parent if snapshot else path.parent
    with _locked_output(output) as (data, metadata, snapshots):
        if snapshot:
            _require(len(payload) <= EXTRA_BYTES and snapshots+len(payload) <= SNAPSHOT_BYTES,
                     'snapshot prospective byte ceiling')
            entry._snapshot(path, value)
        else:
            if _metadata(path):
                _require(metadata+len(payload) <= META_BYTES, 'metadata prospective byte ceiling')
            else:
                _require(data+len(payload) <= EXTRA_BYTES-META_BYTES, 'data prospective byte ceiling')
            if path.name == ADMISSION:
                entry._snapshot(path, value)  # Parent sees only the fsynced, complete admission.
            else:
                cli._write(path, value)


def _native_admission_deadline(request: dict[str, Any], pin: str, output: Path,
                               phase_start_s: float, native_deadline_s: float) -> Callable[[], float]:
    """Keep the original preparation alarm until admission, initializer and factory are ready."""
    preparation_deadline = min(entry._deadline(request['start_s'], 120.), native_deadline_s)
    admitted = False

    def deadline() -> float:
        nonlocal admitted
        if admitted:
            return native_deadline_s
        cli._check(preparation_deadline)
        marker = output/ADMISSION
        if not marker.exists():
            return preparation_deadline
        _require(not marker.is_symlink() and marker.stat().st_size <= META_BYTES, 'bounded admission receipt')
        receipt = cli._read(marker)
        _require(set(receipt) == {'schema', 'phase', 'request_sha256', 'source_sha256', 'bundle_sha256',
                 'campaign_start_s', 'start_s', 'finished_s', 'preparation_deadline_s', 'deadline_s',
                 'episode_deadline_s', 'qualification_only'}
                 and receipt['schema'] == 'ariadna-e29-admission-v1' and receipt['phase'] == 'orbit-native',
                 'native admission receipt schema')
        entry._same(receipt['request_sha256'], pin, 'native admission request pin')
        entry._same(receipt['source_sha256'], request['source_sha256'], 'native admission sources')
        entry._same(receipt['qualification_only'], request['data_profile'] == 'synthetic-qualification',
                    'native admission data profile')
        for key, expected in (('campaign_start_s', request['start_s']),
                              ('preparation_deadline_s', min(entry._deadline(request['start_s'], 120.),
                                                            request['deadline_s'])),
                              ('episode_deadline_s', request['deadline_s'])):
            entry._same(receipt[key], expected, 'native admission '+key)
        began, finished, cap = [sensitivity.number(receipt[key], key)
                                for key in ('start_s', 'finished_s', 'deadline_s')]
        digest = receipt['bundle_sha256']
        _require(phase_start_s <= began <= finished < preparation_deadline
                 and finished <= time.monotonic() < preparation_deadline
                 and finished < cap <= min(entry._deadline(request['start_s'], 1320.), request['deadline_s'])
                 and type(digest) is str and len(digest) == 64
                 and all(c in '0123456789abcdef' for c in digest), 'on-time authenticated native admission')
        cli._check(preparation_deadline)
        admitted = True
        signal.setitimer(signal.ITIMER_REAL, max(1e-9, native_deadline_s-time.monotonic()))
        return native_deadline_s

    return deadline


class _Logs(cli._Logs):
    def __init__(self, output: Path) -> None:
        self.output = output

    def write(self, path: Path, data: bytes) -> None:
        with _locked_output(self.output) as (used, _, _):
            _require(used+len(data) <= EXTRA_BYTES-META_BYTES, 'log prospective byte ceiling')
            super().write(path, data)


def _previous(request: dict[str, Any], pin: str, output: Path, now: float) -> None:
    phase = 'orbit-native'
    receipt, claim, parent = [cli._read(output/name) for name in (
        phase+'-completion.json', phase+'-claim.json', phase+'-parent.json')]
    _require(receipt['schema'] == 'ariadna-e29-phase-v1' and receipt['phase'] == phase
             and receipt['passed'] is True and receipt['first_error'] is None
             and receipt['request_sha256'] == pin
             and request['start_s'] <= parent['start_s'] <= receipt['start_s'] <= receipt['finished_s']
             <= parent['finished_s'] < parent['deadline_s'] <= request['deadline_s']
             and parent['finished_s'] <= now and receipt['finished_s'] < receipt['deadline_s']
             <= entry._deadline(request['start_s'], 1320.)
             and type(parent['process']['exit_code']) is int and parent['process']['exit_code'] == 0
             and parent['completion_sha256'] == cli._digest(output/(phase+'-completion.json'))
             and parent['report_sha256'] == receipt['report_sha256'] == cli._digest(output/FILES[phase])
             and not (output/(phase+'-veto.json')).exists() and not (output/'episode-veto.json').exists(),
             'successful on-time native process required before independent audit')
    entry._same(claim, {'schema': 'ariadna-e29-claim-v1', 'phase': phase, 'request_sha256': pin,
                        'start_s': receipt['start_s'], 'deadline_s': receipt['deadline_s']}, 'native claim join')
    entry._same(receipt['source_sha256'], request['source_sha256'], 'native source join')
    entry._same(cli._read(output/(phase+'.stdout.log')), receipt, 'actual native stdout')
    entry._same(receipt['qualification_only'], request['data_profile'] == 'synthetic-qualification',
                'native data profile join')


def run_phase(phase: str, request_path: Path, output: Path) -> dict[str, Any]:
    """Run one E29 child with watchdog installed before any untrusted read."""
    from .research_sensitivity_derived import _episode_watchdog
    _require(phase in PHASES, 'unknown phase')
    start = time.monotonic()
    with _episode_watchdog(entry._deadline(start, 120. if phase == 'orbit-native' else CAPS[phase])):
        request = _request(request_path, verify_sources=False)
        deadline = min(entry._deadline(start, CAPS[phase]), request['deadline_s'])
        if phase == 'orbit-native':
            deadline = min(deadline, entry._deadline(request['start_s'], 1320.))
        admission_deadline = min(deadline, entry._deadline(request['start_s'], 120.)) if phase == 'orbit-native' else deadline
        cli._check(admission_deadline)
        signal.setitimer(signal.ITIMER_REAL, max(1e-9, admission_deadline-time.monotonic()))
        _sources(request)
        entry._same(str(output.resolve()), request['output'], 'phase canonical output')
        pin = cli._digest(request_path)
        qualification = request['data_profile'] == 'synthetic-qualification'
        if phase == 'orbit-native':
            names = {path.name for path in output.iterdir()} if output.is_dir() else set()
            _require(output.is_dir() and names <= {'episode-claim.json', '.budget.lock', phase+'.stdout.log', phase+'.stderr.log'}
                     and 'episode-claim.json' in names, 'current exclusive parent claim')
            claim = cli._read(output/'episode-claim.json')
            _require(claim['schema'] == 'ariadna-e29-episode-claim-v1' and claim['request_sha256'] == pin
                     and claim['output'] == request['output'], 'episode identity')
        _write_evidence(output/(phase+'-claim.json'), {'schema': 'ariadna-e29-claim-v1', 'phase': phase,
                   'request_sha256': pin, 'start_s': start, 'deadline_s': deadline})
        try:
            if phase == 'orbit-audit':
                _previous(request, pin, output, start)
            bundle = load_bundle(request_path, audit_deadline_s=deadline if phase == 'orbit-audit' else None)
            if phase == 'orbit-native':
                from .research_orbit_closure import solve
                snapshots = output/'snapshots'
                snapshots.mkdir(exist_ok=False)
                sequence = 0

                def persist(value: dict[str, Any]) -> None:
                    nonlocal sequence
                    _write_evidence(snapshots/f'{sequence:06d}.json', _checkpoint(value, sequence))
                    sequence += 1

                qualification_solver: Any = None

                def prepare(inputs: dict[str, Any], preparation_deadline_s: float) -> Any:
                    nonlocal qualification_solver
                    cap = min(preparation_deadline_s, deadline)
                    cli._check(cap)
                    signal.setitimer(signal.ITIMER_REAL, max(1e-9, cap-time.monotonic()))
                    prepare_trial = _factory(request)
                    qualification_solver = getattr(prepare_trial, '_e29_qualification_solver', None)
                    evaluate, verify = prepare_trial(inputs, preparation_deadline_s)
                    _require(callable(evaluate) and callable(verify), 'prepared evaluator and final verifier')
                    _sources(request)
                    entry._same(cli._digest(request_path), pin, 'prepared request pin')
                    cli._check(cap)
                    _write_evidence(output/ADMISSION, {'schema': 'ariadna-e29-admission-v1',
                        'phase': phase, 'request_sha256': pin, 'source_sha256': request['source_sha256'],
                        'bundle_sha256': sha256(cli._bytes(bundle)).hexdigest(),
                        'campaign_start_s': request['start_s'], 'start_s': start, 'finished_s': time.monotonic(),
                        'preparation_deadline_s': admission_deadline, 'deadline_s': deadline,
                        'episode_deadline_s': request['deadline_s'], 'qualification_only': qualification})
                    cli._check(cap)
                    signal.setitimer(signal.ITIMER_REAL, max(1e-9, deadline-time.monotonic()))
                    return evaluate, verify

                def solver(*args: Any, **kwargs: Any) -> Any:
                    if qualification_solver is not None:
                        return qualification_solver(*args, **kwargs)
                    from scipy.optimize import least_squares
                    return least_squares(*args, **kwargs)

                # Admission, core import, initializer and factory share the original preparation alarm.
                result = solve(bundle, factory=prepare, deadline_s=deadline, persist=persist,
                               solver=solver if qualification else None)
            else:
                from .research_orbit_audit import audit
                result = audit(bundle, cli._read(output/FILES['orbit-native']), deadline_s=deadline)
            entry._same(result['qualification_only'], qualification, 'result data profile')
            _write_evidence(output/FILES[phase], result)
            _data_budget(output)
            _sources(request)
            entry._same(cli._digest(request_path), pin, 'phase request pin')
            entry._same(cli._read(output/FILES[phase]), result, 'phase result readback')
            cli._check(deadline)
            completion = {'schema': 'ariadna-e29-phase-v1', 'phase': phase, 'passed': True, 'first_error': None,
                          'request_sha256': pin, 'report_sha256': cli._digest(output/FILES[phase]),
                          'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
                          'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256'],
                          'qualification_only': qualification}
        except entry._ERRORS as exc:
            completion = {'schema': 'ariadna-e29-phase-v1', 'phase': phase, 'passed': False,
                          'first_error': f'{type(exc).__name__}: {exc}', 'request_sha256': pin, 'report_sha256': None,
                          'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
                          'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256'],
                          'qualification_only': qualification}
        _write_evidence(output/(phase+'-completion.json'), completion)
        try:
            _sources(request)
            _data_budget(output)
            entry._same(cli._digest(request_path), pin, 'final request pin')
            cli._check(deadline)
        except entry._ERRORS as exc:
            _write_evidence(output/(phase+'-veto.json'), {'first_error': f'{type(exc).__name__}: {exc}',
                                                  'finished_s': time.monotonic()})
            raise
        return completion


def run_episode(request_path: Path, output: Path, *, limits: dict[str, float] | None = None) -> dict[str, Any]:
    """Use the maintained process supervisor and smaller-only injected test caps."""
    from .research_sensitivity_derived import _episode_watchdog
    start = time.monotonic()
    caps = dict(CAPS)
    for key, raw in (limits or {}).items():
        value = sensitivity.number(raw, 'phase cap')
        _require(key in caps and 0 < value <= caps[key], 'only smaller phase caps permitted')
        caps[key] = value
    state: dict[str, Any] = {'deadline_s': entry._deadline(start, caps['total']), 'claimed': False}
    try:
        with _episode_watchdog(min(state['deadline_s'], entry._deadline(start, 120.))):
            return entry._run_episode(request_path, output, start, caps, state, orbit=True)
    finally:
        if state['claimed'] and time.monotonic() >= state['deadline_s']:
            marker = output/'episode-veto.json'
            if not marker.exists():
                _write_evidence(marker, {'first_error': 'parent episode deadline exhausted',
                                   'observed_s': time.monotonic()})

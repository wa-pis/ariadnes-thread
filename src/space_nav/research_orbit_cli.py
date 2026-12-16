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
import json
import os
from pathlib import Path
import signal
import time
import zipfile
from typing import Any
from collections.abc import Callable, Iterator

from . import research_native_closure_cli as entry
from . import research_sensitivity as sensitivity
from . import research_sensitivity_archive as archive
from . import research_sensitivity_cli as cli

METHOD = 'native-trf-lsmr-free-mars-phase-v1'
LOCALITY_METHOD = 'native-fixed-center-secant-locality-v1'
SPAN_METHOD = 'native-trf-lsmr-locality-span-v1'
EPOCH_SPAN_METHOD = 'native-trf-lsmr-epoch-span-v1'
PADDED_EXACT_EPOCH_SPAN_METHOD = 'native-trf-padded-exact-epoch-span-v1'
EPOCH_SPAN_METHODS = (EPOCH_SPAN_METHOD, PADDED_EXACT_EPOCH_SPAN_METHOD)
SPAN_METHODS = (SPAN_METHOD, *EPOCH_SPAN_METHODS)
CONTINUATION_METHOD_PAIRS = ((EPOCH_SPAN_METHOD, EPOCH_SPAN_METHOD),
                             (EPOCH_SPAN_METHOD, PADDED_EXACT_EPOCH_SPAN_METHOD),
                             (PADDED_EXACT_EPOCH_SPAN_METHOD, PADDED_EXACT_EPOCH_SPAN_METHOD))
LOCALITY_PINS = {
    'capsule_sha256': 'e5f13f772f61c3a426bcc086b7dec3cd421580d112ba14b06301eba5f96b8d66',
    'result_sha256': '31c46068496e61a96fcd761232c47188d43b721bea90456c9523c9b900a1ad95',
    'bundle_sha256': '5865e2da682199028d4ddb0390bfc45b436338baac64490ab2943dd820375ad2',
}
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
    records = [*request['capsules'].values(), *request['references'].values()]
    if 'restart' in request:
        records.append(request['restart'])
    if 'locality_evidence' in request:
        records.append(request['locality_evidence'])
    if 'continuation' in request:
        records.append(request['continuation'])
    for record in records:
        entry._same(cli._digest(Path(record['path'])), record['sha256'], 'E29 saved input unchanged')
    cli._check(request['deadline_s'])


def _request(path: Path, *, verify_sources: bool = True) -> dict[str, Any]:
    value = cli._read(path)
    fields = {'schema', 'method', 'data_profile', 'capsules', 'references', 'native_factory',
              'source_sha256', 'scipy_source_sha256', 'output', 'start_s', 'deadline_s'}
    _require(fields <= set(value) <= fields | {'restart', 'locality_evidence', 'continuation'}
             and value['schema'] == 'ariadna-e29-request-v1' and value['method'] in (METHOD, LOCALITY_METHOD, *SPAN_METHODS),
             'fixed request schema/method')
    if value['method'] in (LOCALITY_METHOD, *SPAN_METHODS):
        _require('restart' in value, 'locality/span requires an authenticated fixed source')
    if value['method'] in SPAN_METHODS:
        _require('locality_evidence' in value, 'span requires authenticated empirical evidence')
        _identity(value['locality_evidence'], 'locality evidence')
        if value['data_profile'] == 'retained':
            entry._same(value['locality_evidence']['sha256'], LOCALITY_PINS['capsule_sha256'],
                        'fixed retained locality capsule')
    else:
        _require('locality_evidence' not in value, 'empirical evidence only for span method')
    if value['method'] == PADDED_EXACT_EPOCH_SPAN_METHOD:
        _require('continuation' in value, 'padded exact requires explicit continuation')
    if 'continuation' in value:
        _require(value['method'] in EPOCH_SPAN_METHODS, 'continuation only for epoch-span method')
        _identity(value['continuation'], 'continuation')
    if 'restart' in value:
        _identity(value['restart'], 'restart')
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
             and 0 < Fraction(deadline)-Fraction(start) <= entry._orbit_caps(value['method'])['total'],
             'original1500-second or selected locality parent clock')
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


def _restart_members(record: dict[str, str], deadline_s: float, *,
                     locality: bool = False, continuation: bool = False) -> dict[str, bytes]:
    """Read a hash-closed, bounded data capsule without extracting or executing it."""
    path = Path(record['path'])
    _require(path.stat().st_size <= SNAPSHOT_BYTES+4*EXTRA_BYTES, 'restart capsule byte ceiling')
    entry._same(cli._digest(path), record['sha256'], 'restart capsule pin')
    members: dict[str, bytes] = {}
    try:
        with zipfile.ZipFile(path) as capsule:
            entries = capsule.infolist()
            names = [item.filename for item in entries]
            _require(0 < len(entries) <= 5000 and len(set(names)) == len(names)
                     and 'inventory.json' in names
                     and sum(item.file_size for item in entries) <= SNAPSHOT_BYTES+4*EXTRA_BYTES,
                     'bounded closed restart inventory')
            for item in entries:
                cli._check(deadline_s)
                parts = Path(item.filename).parts
                _require(parts and not Path(item.filename).is_absolute()
                         and all(part not in ('.', '..') for part in parts)
                         and not item.is_dir() and not item.flag_bits & 1
                         and (item.external_attr >> 16) & 0o170000 != 0o120000
                         and 0 <= item.file_size <= EXTRA_BYTES, 'safe bounded restart member')
                members[item.filename] = capsule.read(item)
    except (zipfile.BadZipFile, RuntimeError) as exc:
        raise ValueError('E29 malformed restart capsule') from exc
    inventory = json.loads(members.pop('inventory.json'), object_pairs_hook=cli._unique)
    cli._bytes(inventory)
    _require(not (locality and continuation), 'distinct evidence roles')
    schemas = (('ariadna-e29-epoch-span-fit-closed-evidence-v1',
                'ariadna-e29-campaign-block-closed-evidence-v1') if continuation else
               ('ariadna-e29-locality-closed-evidence-v1',) if locality else
               ('ariadna-e29-renewed-closed-evidence-v1', 'ariadna-e29-restart-closed-evidence-v1'))
    _require(inventory['schema'] in schemas, 'restart/locality inventory schema')
    entry._same(inventory['files'], {name: {'bytes': len(payload), 'sha256': sha256(payload).hexdigest()}
                                     for name, payload in members.items()}, 'closed restart member pins')
    entry._same(cli._digest(path), record['sha256'], 'restart capsule readback pin')
    cli._check(deadline_s)
    return members


def _restart_process(members: dict[str, bytes], read: Callable[[str], dict[str, Any]],
                     old: dict[str, Any], raw: dict[str, Any], result_pin: str,
                     bundle_pin: str, *, locality: bool = False, continuation: bool = False) -> bool:
    """Preserve a successful old process or the specifically diagnosed tail failure."""
    prefix = 'episode/episode/'
    ceiling = 7500 if locality else 1500
    if locality:
        _require(old['method'] == LOCALITY_METHOD, 'historical locality process method')
    pin = sha256(members['episode/request.json']).hexdigest()
    native = read(prefix+'orbit-native-completion.json')
    claim = read(prefix+'orbit-native-claim.json')
    admitted = read(prefix+ADMISSION)
    end = read(prefix+'episode-completion.json')
    owner = read('episode/owner-completion.json')
    campaign_owner = owner.get('schema') == 'ariadna-e29-campaign-block-owner-v1'
    if continuation:
        _require(old['method'] in EPOCH_SPAN_METHODS and owner.get('schema') in (
            'ariadna-e29-epoch-span-owner-v1', 'ariadna-e29-campaign-block-owner-v1'),
            'continuation epoch process and owner identity')
        _require(all(owner.get(key) is None for key in (
            'owner_first_error', 'cleanup_error', 'finalization_error', 'bundle_join_error')),
            'continuation owner has no outer failure')
    _require(not campaign_owner or (continuation and 'entry_exit_code' not in owner
             and owner.get('entry_call_succeeded') is True and 'first_error' in owner
             and owner['first_error'] is None),
             'truthful successful campaign entry call')
    before, after = [read('episode/frozen-'+name+'.json') for name in ('before', 'after')]
    entry._same(before, after, 'unchanged saved restart checkout')
    _require(before['status'] == '' and owner['frozen_checkout_unchanged'] is True
             and owner['base_revision'] == before['head'], 'clean frozen restart owner')
    _require(0 <= old['start_s'] <= raw['started_monotonic_s'] <= raw['finished_monotonic_s']
             <= native['finished_s'] <= end['finished_s'] <= owner['finished_s'] < old['deadline_s']
             and 0 < Fraction(old['deadline_s'])-Fraction(old['start_s']) <= ceiling
             and owner['start_s'] == old['start_s'] and owner['deadline_s'] == old['deadline_s']
             and owner['inclusive_elapsed_s'] == owner['finished_s']-owner['start_s']
             and owner['within7500s' if locality else 'within1500s'] is True, 'on-time saved restart owner')
    for name, digest in old['source_sha256'].items():
        entry._same(before['files']['src/space_nav/'+Path(name).name], digest, 'saved restart runtime source')
    if old['data_profile'] == 'retained':
        for name, digest in raw['source_sha256'].items():
            entry._same(before['files']['src/space_nav/'+Path(name).name], digest, 'saved physical source')
    for name, payload in members.items():
        if name.startswith('measured-source/src/space_nav/'):
            entry._same(sha256(payload).hexdigest(), before['files'][name.removeprefix('measured-source/')],
                        'archived measured restart source')
    _require(native['schema'] == 'ariadna-e29-phase-v1' and native['phase'] == 'orbit-native'
             and native['passed'] is True and native['first_error'] is None
             and native['request_sha256'] == pin and native['report_sha256'] == result_pin
             and old['start_s'] <= native['start_s'] <= raw['preparation_finished_monotonic_s']
             and native['finished_s'] < native['deadline_s'] == raw['deadline_s'] <= old['deadline_s']
             and end['schema'] == 'ariadna-e29-episode-v1' and end['request_sha256'] == pin
             and end['deadline_s'] == old['deadline_s'], 'saved native receipt and owner joins')
    entry._same(native['source_sha256'], old['source_sha256'], 'saved receipt source pins')
    entry._same(end['source_sha256'], old['source_sha256'], 'saved episode source pins')
    entry._same(claim, {'schema': 'ariadna-e29-claim-v1', 'phase': 'orbit-native',
                       'request_sha256': pin, 'start_s': native['start_s'], 'deadline_s': native['deadline_s']},
                'saved native claim')
    _require(admitted['schema'] == 'ariadna-e29-admission-v1' and admitted['request_sha256'] == pin
             and admitted['bundle_sha256'] == bundle_pin
             and admitted['finished_s'] <= raw['preparation_finished_monotonic_s']
             and admitted['finished_s'] < admitted['preparation_deadline_s']
             and admitted['preparation_deadline_s'] == raw['preparation_deadline_s']
             and admitted['campaign_start_s'] == old['start_s']
             and admitted['deadline_s'] == native['deadline_s']
             and admitted['episode_deadline_s'] == old['deadline_s'], 'saved admitted bundle join')
    entry._same(admitted['source_sha256'], old['source_sha256'], 'saved admission sources')
    qualification = old['data_profile'] == 'synthetic-qualification'
    for receipt in (native, admitted, end):
        entry._same(receipt['qualification_only'], qualification, 'saved process data profile')
    _require(not any(name.endswith('-veto.json') for name in members), 'vetoed restart refused')
    if end['passed'] is False:
        _require(not locality and not continuation, 'failed process is not continuation or empirical admission')
        _require(end['status'] == 'failed' and owner['entry_exit_code'] == 2
                 and end['first_error'] == 'ValueError: E26 orbit-native child failure'
                 and len(end['phases']) == 1 and end['phases'][0]['phase'] == 'orbit-native'
                 and end['phases'][0]['process']['exit_code'] == 2
                 and native['finished_s'] > admitted['preparation_deadline_s']
                 and members['episode/entry.stderr.log'] == b'TimeoutError: original phase deadline exhausted\n'
                 and members[prefix+'orbit-native.stderr.log'].endswith(
                     b'TimeoutError: original phase deadline exhausted\n')
                 and members[prefix+'orbit-native.stdout.log'] == b''
                 and prefix+'orbit-native-parent.json' not in members
                 and not any(name.startswith(prefix+'orbit-audit') for name in members),
                 'diagnosed tail-watchdog failure only')
        return False
    _require(end['passed'] is True and end['status'] == 'passed-evidence-only'
             and end['first_error'] is None
             and (owner.get('entry_call_succeeded') is True if campaign_owner
                  else owner.get('entry_exit_code') == 0)
             and [phase['phase'] for phase in end['phases']] == list(PHASES), 'complete restart process')
    for parent, phase in zip(end['phases'], PHASES):
        receipt = read(prefix+phase+'-completion.json')
        entry._same(parent, read(prefix+phase+'-parent.json'), 'saved successful parent')
        _require(parent['process']['exit_code'] == 0 and receipt['passed'] is True
                 and receipt['first_error'] is None and receipt['request_sha256'] == pin
                 and parent['start_s'] <= receipt['start_s'] <= receipt['finished_s']
                 <= parent['finished_s'] < parent['deadline_s'] <= old['deadline_s']
                 and receipt['report_sha256'] == sha256(members[prefix+FILES[phase]]).hexdigest()
                 and parent['report_sha256'] == receipt['report_sha256']
                 and parent['completion_sha256'] == sha256(members[prefix+phase+'-completion.json']).hexdigest(),
                 'successful restart phase joins')
        entry._same(read(prefix+phase+'.stdout.log'), receipt, 'saved successful child stdout')
        entry._same(receipt['source_sha256'], old['source_sha256'], 'saved successful child sources')
    return True


def _restart_seed(request: dict[str, Any], base: dict[str, Any], deadline_s: float,
                  ) -> tuple[dict[str, Any], dict[str, Any]]:
    """Admit an independently audited genuine returned repeat; perform no native work."""
    from .research_orbit_audit import audit
    members = _restart_members(request['restart'], deadline_s)

    def read(name: str) -> dict[str, Any]:
        value = json.loads(members[name], object_pairs_hook=cli._unique)
        _require(type(value) is dict, 'restart object required')
        cli._bytes(value)
        return value

    old, bundle, raw, checked = [read(name) for name in ('episode/request.json', 'saved-audit/bundle.json',
                      'episode/episode/orbit-result.json', 'saved-audit/audit.json')]
    _require(old['schema'] == 'ariadna-e29-request-v1' and old['method'] == METHOD
             and old['data_profile'] == request['data_profile'], 'restart method and data profile')
    entry._same(old['scipy_source_sha256'], request['scipy_source_sha256'], 'restart pinned solver sources')
    if request['data_profile'] == 'retained':
        entry._same(old['native_factory'], request['native_factory'], 'restart authoritative evaluator')
    for key in ('capsules', 'references'):
        entry._same({k: v['sha256'] for k, v in old[key].items()},
                    {k: v['sha256'] for k, v in request[key].items()}, 'restart original '+key)
    for key in ('inputs', 'goal'):
        entry._same(bundle[key], base[key], 'restart fixed '+key)
    for key, value in base['provenance'].items():
        if key not in ('campaign_start_s', 'preparation_deadline_s'):
            entry._same(bundle['provenance'][key], value, 'restart original provenance '+key)
    if 'restart' not in old:
        entry._same(bundle['seed'], base['seed'], 'original E27 restart seed')
    else:
        _identity(old['restart'], 'saved restart')
        entry._same(bundle['provenance']['restart_capsule_sha256'], old['restart']['sha256'], 'saved chain capsule')
        entry._same(bundle['provenance']['restart_seed_row_sha256'],
                    sha256(cli._bytes(bundle['seed'])).hexdigest(), 'saved chain seed')
    _require(raw['status'] == 'completed' and raw['first_error'] is None
             and raw['final_resources_verified'] is True and raw['optimizer'] is not None,
             'complete returned restart evidence')
    rerun = audit(bundle, raw, deadline_s=deadline_s)
    for report in (checked, rerun):
        _require(report['passed'] is True and report['complete'] is True and report['timely'] is True,
                 'complete independent restart audit')
    ignore = {'started_monotonic_s', 'finished_monotonic_s', 'elapsed_s'}
    entry._same({k: v for k, v in checked.items() if k not in ignore},
                {k: v for k, v in rerun.items() if k not in ignore}, 'recomputed independent restart audit')
    _require(0 <= checked['started_monotonic_s'] <= checked['finished_monotonic_s']
             and 0 <= checked['elapsed_s'] < 60
             and checked['elapsed_s'] == checked['finished_monotonic_s']-checked['started_monotonic_s'],
             'saved audit clock')
    result_pin = sha256(members['episode/episode/orbit-result.json']).hexdigest()
    bundle_pin = sha256(members['saved-audit/bundle.json']).hexdigest()
    process_passed = _restart_process(members, read, old, raw, result_pin, bundle_pin)
    repeat_id = raw['verification']['returned_repeat_id']
    seed = deepcopy(raw['rows'][repeat_id])
    _require(seed['role'] == 'returned-repeat' and seed['parent'] == raw['selected_row_id']
             and raw['observations'][raw['selected_row_id']]['role'] == 'objective', 'returned repeat seed only')
    _require(seed['parameters_hex'] != bundle['seed']['parameters_hex'],
             'identical six-control seed replay refused')
    cli._check(deadline_s)
    proof = {'restart_capsule_sha256': request['restart']['sha256'],
                  'restart_result_sha256': result_pin,
                  'restart_audit_sha256': sha256(members['saved-audit/audit.json']).hexdigest(),
                  'restart_seed_row_sha256': sha256(cli._bytes(seed)).hexdigest(),
                  'restart_seed_row_id': repeat_id, 'restart_process_passed': process_passed}
    if request['method'] in (LOCALITY_METHOD, *SPAN_METHODS):
        proof['restart_phase_hex'] = raw['observations'][repeat_id]['phase_hex']
        from .research_orbit_closure import locality_source
        locality_source({'provenance': {**base['provenance'], **proof}, 'seed': seed,
                         'phase_hex': proof['restart_phase_hex']})
    return seed, proof



def _locality_basis(request: dict[str, Any], base: dict[str, Any], deadline_s: float) -> dict[str, Any]:
    """Authenticate historical locality evidence under a fresh saved-only audit clock."""
    from .research_orbit_audit import audit_locality
    members = _restart_members(request['locality_evidence'], deadline_s, locality=True)

    def read(name: str) -> dict[str, Any]:
        value = json.loads(members[name], object_pairs_hook=cli._unique)
        _require(type(value) is dict, 'locality object required')
        cli._bytes(value)
        return value

    old, bundle, raw, checked = [read(name) for name in ('episode/request.json', 'saved-audit/bundle.json',
                      'episode/episode/orbit-result.json', 'saved-audit/audit.json')]
    _require(old['schema'] == 'ariadna-e29-request-v1' and old['method'] == LOCALITY_METHOD
             and old['data_profile'] == request['data_profile'], 'empirical locality method/profile')
    entry._same(old['scipy_source_sha256'], request['scipy_source_sha256'], 'locality installed solver sources')
    if request['data_profile'] == 'retained':
        entry._same(old['native_factory'], request['native_factory'], 'locality authoritative evaluator')
    for key in ('capsules', 'references'):
        entry._same({k: v['sha256'] for k, v in old[key].items()},
                    {k: v['sha256'] for k, v in request[key].items()}, 'locality original '+key)
    for key in ('inputs', 'goal', 'seed'):
        entry._same(bundle[key], base[key], 'locality fixed '+key)
    entry._same(old['restart']['sha256'], request['restart']['sha256'], 'same genuine source capsule')
    for key in ('restart_capsule_sha256', 'restart_result_sha256', 'restart_audit_sha256',
                'restart_seed_row_sha256', 'restart_seed_row_id', 'restart_process_passed', 'restart_phase_hex'):
        entry._same(bundle['provenance'][key], base['provenance'][key], 'locality source '+key)
    _require(raw['status'] == 'completed' and raw['first_error'] is None
             and raw['final_resources_verified'] is True and raw['native_evaluations'] == 172
             and raw['attempted_arcs'] == raw['completed_arcs'] == 516
             and raw['solver_calls'] == raw['initializer_calls'] == 0 and raw['optimizer'] is None,
             'complete fixed-state empirical measurement')
    rerun = audit_locality(bundle, raw, deadline_s=deadline_s)
    ignore = {'started_monotonic_s', 'finished_monotonic_s', 'elapsed_s'}
    for report in (checked, rerun):
        _require(report['passed'] is True and report['complete'] is True and report['timely'] is True,
                 'complete independent empirical audit')
    entry._same({k: v for k, v in checked.items() if k not in ignore},
                {k: v for k, v in rerun.items() if k not in ignore}, 'recomputed empirical audit')
    _require(0 <= checked['started_monotonic_s'] <= checked['finished_monotonic_s']
             and 0 <= checked['elapsed_s'] < 60
             and checked['elapsed_s'] == checked['finished_monotonic_s']-checked['started_monotonic_s'],
             'saved empirical audit clock')
    result_pin = sha256(members['episode/episode/orbit-result.json']).hexdigest()
    bundle_pin = sha256(members['saved-audit/bundle.json']).hexdigest()
    _require(_restart_process(members, read, old, raw, result_pin, bundle_pin, locality=True),
             'successful empirical process')
    pairs = raw['diagnostics']['profile_boundary_comparisons']
    _require(len(pairs) == 86 and all(pair['agreement_passed'] is False for pair in pairs),
             'preserved empirical profile disagreement')
    result = {'capsule_sha256': request['locality_evidence']['sha256'], 'result_sha256': result_pin,
              'bundle_sha256': bundle_pin, 'source_capsule_sha256': request['restart']['sha256'],
              'source_row_id': base['provenance']['restart_seed_row_id'],
              'source_row_sha256': base['provenance']['restart_seed_row_sha256'],
              'phase_hex': raw['phase_hex'], 'complete': True, 'profile_agreement_passed': False}
    entry._same(result['phase_hex'], base['provenance']['restart_phase_hex'], 'empirical delivered phase')
    if request['data_profile'] == 'retained':
        for key, pin in LOCALITY_PINS.items():
            entry._same(result[key], pin, 'fixed retained empirical '+key)
    cli._check(deadline_s)
    return result


def _continuation_seed(request: dict[str, Any], base: dict[str, Any], deadline_s: float,
                       ) -> tuple[dict[str, Any], dict[str, Any]]:
    """Authenticate a latest closed return without replacing its empirical anchor."""
    from .research_orbit_audit import audit, check_continuation
    from .research_orbit_closure import research_continuation
    members = _restart_members(request['continuation'], deadline_s, continuation=True)

    def read(name: str) -> dict[str, Any]:
        value = json.loads(members[name], object_pairs_hook=cli._unique)
        _require(type(value) is dict, 'continuation object required')
        cli._bytes(value)
        return value

    prefix = 'episode/episode/'
    old, bundle, raw, checked = [read(name) for name in (
        'episode/request.json', 'episode/bundle.json', prefix+'orbit-result.json', prefix+'orbit-audit.json')]
    _require(old['schema'] == 'ariadna-e29-request-v1'
             and (old['method'], request['method']) in CONTINUATION_METHOD_PAIRS
             and old['data_profile'] == request['data_profile'], 'continuation method and data profile')
    _require(bundle['method'] == raw['method'] == checked['method'] == old['method']
             and base['method'] == request['method'], 'continuation original source method joins')
    entry._same(old['scipy_source_sha256'], request['scipy_source_sha256'],
                'continuation pinned solver sources')
    if request['data_profile'] == 'retained':
        entry._same(old['native_factory'], request['native_factory'], 'continuation authoritative evaluator')
    for key in ('capsules', 'references'):
        entry._same({k: v['sha256'] for k, v in old[key].items()},
                    {k: v['sha256'] for k, v in request[key].items()}, 'continuation fixed '+key)
    for key in ('restart', 'locality_evidence'):
        _identity(old[key], 'historical '+key)
        entry._same(old[key]['sha256'], request[key]['sha256'], 'continuation immutable '+key)
    for key in ('schema', 'inputs', 'goal', 'numerical_policy'):
        entry._same(bundle[key], base[key], 'continuation unchanged '+key)
    for key, value in base['provenance'].items():
        if key not in ('campaign_start_s', 'preparation_deadline_s'):
            entry._same(bundle['provenance'][key], value, 'continuation anchor provenance '+key)
    if 'continuation' in old:
        _identity(old['continuation'], 'historical continuation')
        previous = bundle['provenance']['continuation_source']
        entry._same(previous['capsule_sha256'], old['continuation']['sha256'],
                    'continuation direct-parent capsule')
        entry._same(previous['anchor_seed'], base['seed'], 'continuation unchanged empirical row')
        entry._same(previous['seed_row_sha256'], sha256(cli._bytes(bundle['seed'])).hexdigest(),
                    'continuation previous working seed')
    else:
        _require('continuation_source' not in bundle['provenance'], 'no undeclared continuation proof')
        entry._same(bundle['seed'], base['seed'], 'continuation original empirical seed')
    _require(raw['status'] == 'completed' and raw['first_error'] is None
             and raw['final_resources_verified'] is True and raw['optimizer'] is not None,
             'complete returned continuation evidence')
    rerun = audit(bundle, raw, deadline_s=deadline_s)
    ignore = {'started_monotonic_s', 'finished_monotonic_s', 'elapsed_s'}
    for report in (checked, rerun):
        _require(report['passed'] is True and report['complete'] is True and report['timely'] is True,
                 'complete independent continuation audit')
    entry._same({k: v for k, v in checked.items() if k not in ignore},
                {k: v for k, v in rerun.items() if k not in ignore}, 'recomputed continuation audit')
    _require(0 <= checked['started_monotonic_s'] <= checked['finished_monotonic_s']
             and 0 <= checked['elapsed_s'] < 60
             and checked['elapsed_s'] == checked['finished_monotonic_s']-checked['started_monotonic_s'],
             'saved continuation audit clock')
    bundle_pin = sha256(members['episode/bundle.json']).hexdigest()
    entry._same(bundle_pin, sha256(cli._bytes(bundle)).hexdigest(), 'canonical continuation bundle')
    result_pin = sha256(members[prefix+'orbit-result.json']).hexdigest()
    _require(_restart_process(members, read, old, raw, result_pin, bundle_pin, continuation=True),
             'successful continuation process')
    produced, independent = research_continuation(bundle, raw), check_continuation(bundle, raw)
    entry._same(produced, independent, 'independent research continuation decision')
    _require(independent['eligible'] is True, 'research continuation ineligible: '+str(independent['reason']))
    selected, repeat = raw['selected_row_id'], raw['verification']['returned_repeat_id']
    seed = deepcopy(raw['rows'][repeat])
    _require(seed['role'] == 'returned-repeat' and seed['parent'] == selected
             and raw['observations'][selected]['role'] == 'objective', 'genuine continuation returned repeat')
    phase = raw['observations'][repeat]['phase_hex']
    cli._check(deadline_s)
    proof = {'schema': 'ariadna-e29-continuation-source-v1',
             'capsule_sha256': request['continuation']['sha256'],
             'request_sha256': sha256(members['episode/request.json']).hexdigest(),
             'bundle_sha256': bundle_pin, 'result_sha256': result_pin,
             'audit_sha256': sha256(members[prefix+'orbit-audit.json']).hexdigest(),
             'seed_row_sha256': sha256(cli._bytes(seed)).hexdigest(), 'seed_row_id': repeat,
             'selected_row_id': selected, 'phase_hex': phase, 'process_passed': True,
             'anchor_seed': deepcopy(base['seed']), 'research_eligibility': independent}
    return seed, proof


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
    if 'restart' in request:
        seed, proof = _restart_seed(request, result, admission_deadline)
        result['seed'] = seed
        result['provenance'].update(proof)
    if request['method'] == LOCALITY_METHOD:
        result.update(schema='ariadna-e29-locality-input-v1', method=LOCALITY_METHOD,
                      phase_hex=result['provenance']['restart_phase_hex'])
    elif request['method'] in SPAN_METHODS:
        from .research_orbit_closure import span_policy, span_source
        result['provenance']['locality_basis'] = _locality_basis(request, result, admission_deadline)
        result.update(schema='ariadna-e29-span-input-v1', method=request['method'],
                      numerical_policy=span_policy(method=request['method']))
        span_source(result)
        if 'continuation' in request:
            seed, proof = _continuation_seed(request, result, admission_deadline)
            result['seed'] = seed
            result['provenance']['continuation_source'] = proof
            span_source(result)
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
    if 'plan' in value:
        histories += ('plan',)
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
                 and finished < cap <= min(entry._deadline(request['start_s'], entry._orbit_caps(request['method'])['orbit-native']), request['deadline_s'])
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
             <= entry._deadline(request['start_s'], entry._orbit_caps(request['method'])['orbit-native'])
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
    # Select only a fixed method under the original admission watchdog.
    with _episode_watchdog(entry._deadline(start, min(120., CAPS[phase]))):
        selected = _request(request_path, verify_sources=False)
        selected_pin = cli._digest(request_path)
        caps = entry._orbit_caps(selected['method'])
    with _episode_watchdog(entry._deadline(start, caps[phase])):
        initial = min(entry._deadline(start, caps[phase]), selected['deadline_s'])
        if phase == 'orbit-native':
            initial = min(initial, entry._deadline(selected['start_s'], 120.))
        signal.setitimer(signal.ITIMER_REAL, max(1e-9, initial-time.monotonic()))
        request = _request(request_path, verify_sources=False)
        entry._same(request, selected, 'method selection request')
        entry._same(cli._digest(request_path), selected_pin, 'method selection request pin')
        deadline = min(entry._deadline(start, caps[phase]), request['deadline_s'])
        if phase == 'orbit-native':
            deadline = min(deadline, entry._deadline(request['start_s'], entry._orbit_caps(request['method'])['orbit-native']))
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
        preflight_error: str | None = None
        published_report: str | None = None
        try:
            if phase == 'orbit-audit':
                _previous(request, pin, output, start)
            bundle = load_bundle(request_path, audit_deadline_s=deadline if phase == 'orbit-audit' else None)
            if phase == 'orbit-native':
                from .research_orbit_closure import solve
                snapshots = output/'snapshots'
                snapshots.mkdir(exist_ok=False)
                sequence = 0
                plan_published = False

                def persist(value: dict[str, Any]) -> None:
                    nonlocal sequence, plan_published
                    if value.get('method') == LOCALITY_METHOD and value.get('plan_sha256') is not None and not plan_published:
                        _write_evidence(output/'locality-plan.json', {'schema': 'ariadna-e29-locality-plan-v1',
                            'method': LOCALITY_METHOD, 'bundle_sha256': value['bundle_sha256'],
                            'phase_hex': value['phase_hex'], 'plan_sha256': value['plan_sha256'], 'plan': value['plan']})
                        plan_published = True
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

                # The locality method measures a frozen phase; no solver/initializer is invoked.
                if request['method'] == LOCALITY_METHOD:
                    from .research_orbit_closure import collect_locality
                    result = collect_locality(bundle, factory=prepare, deadline_s=deadline, persist=persist)
                else:
                    result = solve(bundle, factory=prepare, deadline_s=deadline, persist=persist,
                                   solver=solver if qualification else None)
            else:
                from .research_orbit_audit import audit, audit_locality
                check = audit_locality if request['method'] == LOCALITY_METHOD else audit
                result = check(bundle, cli._read(output/FILES['orbit-native']), deadline_s=deadline)
            if phase == 'orbit-native' and result.get('status') == 'preflight-refused':
                # Refusal evidence precedes administrative checks. It is never
                # promoted to successful/auditable trajectory evidence.
                _write_evidence(output/FILES[phase], result)
                published_report = cli._digest(output/FILES[phase])
                _require(type(result.get('first_error')) is str and bool(result['first_error']),
                         'preflight refusal first error')
                preflight_error = result['first_error']
            entry._same(result['qualification_only'], qualification, 'result data profile')
            if published_report is None:
                _write_evidence(output/FILES[phase], result)
                published_report = cli._digest(output/FILES[phase])
            _data_budget(output)
            _sources(request)
            entry._same(cli._digest(request_path), pin, 'phase request pin')
            entry._same(cli._read(output/FILES[phase]), result, 'phase result readback')
            cli._check(deadline)
            completion = {'schema': 'ariadna-e29-phase-v1', 'phase': phase,
                          'passed': preflight_error is None, 'first_error': preflight_error,
                          'request_sha256': pin, 'report_sha256': published_report,
                          'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
                          'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256'],
                          'qualification_only': qualification}
        except entry._ERRORS as exc:
            completion = {'schema': 'ariadna-e29-phase-v1', 'phase': phase, 'passed': False,
                          'first_error': preflight_error or f'{type(exc).__name__}: {exc}',
                          'request_sha256': pin, 'report_sha256': published_report,
                          'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
                          'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256'],
                          'qualification_only': qualification}
            if preflight_error is not None:
                completion['administrative_error'] = f'{type(exc).__name__}: {exc}'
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



def _preflight_failure(request_path: Path, request: dict[str, Any], pin: str, output: Path,
                       phase_start_s: float, phase_deadline_s: float,
                       process: dict[str, Any]) -> str:
    """Authenticate a failed native refusal; this can never admit trajectory success."""
    _require(type(process.get('exit_code')) is int and process['exit_code'] == 2,
             'handled preflight child exit')
    phase = 'orbit-native'
    receipt_path, report_path = output/(phase+'-completion.json'), output/FILES[phase]
    for path, cap in ((receipt_path, META_BYTES), (report_path, EXTRA_BYTES)):
        _require(path.is_file() and not path.is_symlink() and path.stat().st_size <= cap,
                 'bounded preflight refusal evidence')
    receipt, raw = cli._read(receipt_path), cli._read(report_path)
    fields = {'schema', 'phase', 'passed', 'first_error', 'request_sha256', 'report_sha256',
              'start_s', 'finished_s', 'deadline_s', 'episode_deadline_s', 'source_sha256', 'qualification_only'}
    _require(set(receipt) == fields and receipt['schema'] == 'ariadna-e29-phase-v1'
             and receipt['phase'] == phase and receipt['passed'] is False
             and type(receipt['first_error']) is str and bool(receipt['first_error']),
             'failed preflight receipt schema/classification')
    began, finished, cap = [sensitivity.number(receipt[key], key)
                            for key in ('start_s', 'finished_s', 'deadline_s')]
    preparation = min(entry._deadline(request['start_s'], 120.), request['deadline_s'])
    _require(phase_start_s <= began <= finished < min(preparation, phase_deadline_s)
             and finished < cap <= request['deadline_s']
             and cap-began <= entry._orbit_caps(request['method'])[phase]
             and receipt['episode_deadline_s'] == request['deadline_s']
             and not any((output/name).exists() for name in (ADMISSION, phase+'-veto.json', 'episode-veto.json')),
             'on-time pre-factory failed receipt')
    entry._same(receipt['request_sha256'], pin, 'failed preflight request pin')
    entry._same(receipt['source_sha256'], request['source_sha256'], 'failed preflight source pins')
    qualification = request['data_profile'] == 'synthetic-qualification'
    entry._same(receipt['qualification_only'], qualification, 'failed receipt data profile')
    entry._same(receipt['report_sha256'], cli._digest(report_path), 'failed preflight report hash')
    entry._same(cli._read(output/(phase+'-claim.json')), {'schema': 'ariadna-e29-claim-v1',
                'phase': phase, 'request_sha256': pin, 'start_s': began, 'deadline_s': cap},
                'failed preflight claim join')
    entry._same(cli._read(output/(phase+'.stdout.log')), receipt, 'failed preflight actual stdout')
    _require((output/(phase+'.stderr.log')).read_bytes() == b'', 'handled preflight stderr')
    schema = ('ariadna-e29-locality-result-v1' if request['method'] == LOCALITY_METHOD else
              'ariadna-e29-span-result-v1' if request['method'] in SPAN_METHODS else
              'ariadna-e29-native-result-v1')
    _require(raw['schema'] == schema and raw['method'] == request['method']
             and raw['status'] == 'preflight-refused' and raw['first_error'] == receipt['first_error']
             and raw['qualification_only'] is qualification and raw['rows'] == []
             and raw.get('initializer', {}) == {} and raw.get('optimizer') is None
             and all(type(raw.get(key, 0)) is int and raw.get(key, 0) == 0 for key in
                     ('solver_calls', 'initializer_calls', 'objective_requests', 'native_evaluations',
                      'control_attempts', 'attempted_arcs', 'completed_arcs'))
             and all(raw.get(key) is False for key in
                     ('scientific_acceptance', 'model_adopted', 'continuous_safety_verified')),
             'zero-science preflight refusal report')
    bundle = load_bundle(request_path)
    entry._same(raw['bundle_sha256'], sha256(cli._bytes(bundle)).hexdigest(), 'failed preflight admitted bundle')
    _sources(request)
    entry._same(cli._digest(request_path), pin, 'failed preflight request readback')
    cli._check(preparation)
    return raw['first_error']


def run_episode(request_path: Path, output: Path, *, limits: dict[str, float] | None = None) -> dict[str, Any]:
    """Select a fixed method under admission timing; test injection only reduces caps."""
    from .research_sensitivity_derived import _episode_watchdog
    start = time.monotonic()
    reductions: dict[str, float] = {}
    for key, raw in (limits or {}).items():
        value = sensitivity.number(raw, 'phase cap')
        _require(key in CAPS and 0 < value <= CAPS[key], 'only smaller phase caps permitted')
        reductions[key] = value
    state: dict[str, Any] = {'deadline_s': entry._deadline(start, CAPS['total']), 'claimed': False}
    try:
        first_cap = min(120., reductions.get('total', 120.))
        with _episode_watchdog(entry._deadline(start, first_cap)):
            request = _request(request_path, verify_sources=False)
            pin = cli._digest(request_path)
            caps = entry._orbit_caps(request['method'])
            caps.update(reductions)
        state['deadline_s'] = min(entry._deadline(start, caps['total']), request['deadline_s'])
        with _episode_watchdog(state['deadline_s']):
            preparation = min(state['deadline_s'], entry._deadline(request['start_s'], 120.))
            signal.setitimer(signal.ITIMER_REAL, max(1e-9, preparation-time.monotonic()))
            entry._same(cli._digest(request_path), pin, 'parent method selection request pin')
            return entry._run_episode(request_path, output, start, caps, state, orbit=True)
    finally:
        if state['claimed'] and time.monotonic() >= state['deadline_s']:
            marker = output/'episode-veto.json'
            if not marker.exists():
                _write_evidence(marker, {'first_error': 'parent episode deadline exhausted',
                                   'observed_s': time.monotonic()})

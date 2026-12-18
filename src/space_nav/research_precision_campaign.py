"""One fixed-command integration-precision campaign; SI/SSB/J2000, TDB J2000.

The CLI authenticates saved completed evidence and qualified source transitions
before entering the maintained native factory. It never fits or initializes phase.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
import math
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import time
import traceback
from typing import Any, Callable
import zipfile

from . import research_precision_profiles as profiles
from . import research_sensitivity_native as native

METHOD = 'fixed-command-explicit-integration-precision-v1'
TRANSLATED_METHOD = 'fixed-command-constant-inertial-origin-precision-v1'
STEP_METHOD = 'fixed-command-constant-inertial-step-refinement-v1'
COAST_METHOD = 'fixed-command-common-entry-coast-v1'
CUTOFF_METHOD = 'fixed-profile-cutoff-state-coast-v1'
DEPARTURE_METHOD = 'fixed-command-common-entry-departure-v1'
_DEPARTURE_ROLES = ('departure-t2', 'departure-t3')
_DEPARTURE_SCHEDULE = ('0x1.d2d247f9d7e7ap+29', '0x1.d2d2d78a79c38p+29')
_DEPARTURE_PINS = {
    'cutoff_source': 'e189d97f566a4a8cfbe8cbcb0d70dc931d6479bfcaee06aed2f6b116a6d74707',
    'cutoff_outcome': '14cd6e817a1cac35404e07356265324ab921c8658b367f148dc537411f29716c',
}
_CUTOFF_ROLES = ('replay-control', 'switched-cutoff')
_CUTOFF_POSITION = ['-0x1.a800000000000p-12', '-0x1.6000000000000p-13', '-0x1.c000000000000p-12']
_CUTOFF_SCHEDULE = ('0x1.d2d2d78a79c38p+29', '0x1.ded3028017aa6p+29')
_COMMON_ENTRY_PINS = {
    'common_entry_source': '84241362d4472b6bd9157ac2df1627c2eff582483acedda68fefb4918e69193a',
    'common_entry_outcome': '166c070086ba6739bcfc2786337752170245ee74d0de61f655c54a8173677cef',
}
_COMMON_ENTRY_RECORD_PINS = {
    1: '0fdc8b48257baedd298cec001d641e1c3961f13f6d61f156efd691139bcd3ce2',
    3: '6d0e9bd1d2ec69a7d968cd00fb89d2ec4615bf1347e52fa7f0799036d31b7bd9',
    4: '0aa1b336ef42f48086be5af3d8f07cc653625fa62367b88c56119cf7db906954',
}
_COAST_IDS = (profiles.FIXED_ORIGIN_PROFILE_IDS[2], profiles.STEP_REFINEMENT_PROFILE_ID)
_COAST_CHANGES = {'research_propagation.py', 'research_sensitivity_native.py',
                  'research_precision_campaign.py', 'research_precision_audit.py'}
_T3_SHA = '4c708d711c0d161a4547536a0a3b30fcdc1b996e62011695f31d59e82791c6dc'
_T3_OUTCOME_SHA = '1b538ac02c9bc814d53c6298e1650ca412f7109b90cad5b58aac911e41a33aee'
_BASELINE_SHA = 'b92641831f6c3a41e946eb291786c5cf31f6ea5f2f6cfd0ba25eb9cad5cec28f'
_OUTCOME_SHA = '27ad69f3d8769a7df2fd2f99dc7dba3515ab55b5cad9355bd3cc28ab502fd1da'
_BASELINE_QUALIFICATION_SHA = 'ea15062424bf4548547e8c7c34fda1d40405abd0e504f8628a36fc28f1310c93'
ORIGIN_MODE = 'arc-start-constant-inertial'
SCHEMA = 'ariadna-precision-campaign-'
DEADLINE = sys.float_info.max
_NEW = {'research_precision_profiles.py', 'research_precision_campaign.py', 'research_precision_audit.py'}
_NUMERICAL = {'research.py', 'research_propagation.py'}
_CHANGED = _NUMERICAL | {'research_sensitivity_native.py'}
_ENGINEERING = {'_owner_endpoint_run.py'}
_GLOBAL = ('scientific_acceptance', 'model_adopted', 'continuous_safety_verified')
_RETAINED_SOURCES = {
    'continuous_source': '8f4cb7467eab4c9773c6cd3d2974beacbca9706375437e8300102cf6d0421df3',
    'paired_source': 'fca46087d2af1b003c9e34146b16cc89a2330257fa7d3bdf03ad718f3d46afa2',
}


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError('precision campaign '+label)


def _bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, allow_nan=False)+'\n').encode()


def _json(raw: bytes) -> dict[str, Any]:
    value = native._json(raw)
    _bytes(value)
    return value


def _read(path: Path) -> dict[str, Any]:
    _require(path.is_file() and not path.is_symlink(), 'regular input '+str(path))
    return _json(path.read_bytes())


def _pin(path: Path) -> str:
    _require(path.is_file() and not path.is_symlink(), 'regular hashed input '+str(path))
    before = path.stat()
    digest = sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            digest.update(chunk)
    after = path.stat()
    _require((before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
             (after.st_size, after.st_mtime_ns, after.st_ctime_ns), 'stable hashed input '+str(path))
    return digest.hexdigest()


def _write(path: Path, value: dict[str, Any]) -> dict[str, str]:
    raw = _bytes(value)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return {'path': path.name, 'sha256': sha256(raw).hexdigest()}


def _reference(base: Path, value: dict[str, Any]) -> Path:
    _require(type(value) is dict and set(value) == {'path', 'sha256'}, 'exact file reference')
    path = Path(value['path']) if Path(value['path']).is_absolute() else base/value['path']
    _require(_pin(path) == value['sha256'], 'file reference '+str(path))
    return path


def _capsule(reference: dict[str, Any], pins: dict[str, str]) -> dict[str, bytes]:
    path = _reference(Path('/'), reference)
    pins[str(path)] = reference['sha256']
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        _require(len(set(names)) == len(names) and all(not PurePosixPath(name).is_absolute()
                 and '..' not in PurePosixPath(name).parts for name in names), 'unique safe archive members')
        members = {name: archive.read(name) for name in names}
    document = _json(members['manifest.json'])
    keys = [key for key in ('member_manifest', 'members') if key in document]
    _require(len(keys) == 1 and type(document[keys[0]]) is dict,
             'exactly one archive manifest mapping')
    manifest = document[keys[0]]
    _require(set(manifest) == set(members)-{'manifest.json'}, 'complete archive manifest')
    for name, value in manifest.items():
        _require(type(value) is dict and set(value) == {'bytes', 'sha256'}
                 and type(value['bytes']) is int and value['bytes'] >= 0
                 and type(value['sha256']) is str, 'archive member metadata '+name)
        _require(len(members[name]) == value['bytes'] and sha256(members[name]).hexdigest() == value['sha256'],
                 'archive member '+name)
    return members


def _member(members: dict[str, bytes], name: str) -> dict[str, Any]:
    return _json(members[name])


def _member_ref(members: dict[str, bytes], prefix: str, ref: dict[str, Any]) -> dict[str, Any]:
    raw = members[prefix+ref['path']]
    _require(sha256(raw).hexdigest() == ref['sha256'], 'saved member reference')
    if 'bytes' in ref:
        _require(len(raw) == ref['bytes'], 'saved member size')
    return _json(raw)


def _runtime_sources(repo: Path) -> dict[str, str]:
    return {str(path.resolve()): _pin(path) for path in sorted((repo/'src/space_nav').glob('*.py'))}


def _freeze(repo: Path) -> dict[str, Any]:
    names = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=repo)
    return {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True).strip(),
            'status': subprocess.check_output(['git', 'status', '--porcelain=v1'], cwd=repo, text=True),
            'files': {os.fsdecode(name): _pin(repo/os.fsdecode(name))
                      for name in sorted(set(names.split(b'\0'))) if name}}


def _qualification(value: dict[str, Any], path: Path, pins: dict[str, str]) -> None:
    _require(value['schema'] == SCHEMA+'qualification-v1'
             and value['status'] == 'qualified-for-retained-calculation'
             and value['qualification_only'] is True and value['retained_campaign_executed'] is False,
             'completed qualification identity')
    full = value['required_full']
    _require(type(full['exit_code']) is int and full['exit_code'] == 0 and full['first_error'] is None
             and full['checkout_frozen'] is True
             and full['runtime_source_sha256'] == value['runtime_source_sha256'],
             'frozen full qualification bound to current sources')
    lanes = value['lane_counts']
    _require(type(lanes['portable']) is int and lanes['portable'] >= 10218
             and type(lanes['live']) is int and lanes['live'] >= 434, 'both required qualification lanes')
    _require(all(value['checks'][name] is True for name in
                 ('ruff', 'strict', 'cold', 'native_oracles', 'retained_static')),
             'complete qualification checks')
    proof = value['native_qualification']
    _require(proof['qualified_profile_ids'] == value['qualified_profile_ids']
             and proof['p3_qualified'] is value['p3_qualified'], 'native profile qualification identity')
    evidence = value['evidence']
    source = Path(evidence['path'])
    source = source if source.is_absolute() else path.parent/source
    _require(_pin(source) == evidence['sha256'] and source.stat().st_size == evidence['bytes'],
             'qualification exact evidence capsule')
    with zipfile.ZipFile(source) as archive:
        _require(len(archive.namelist()) == evidence['members'], 'qualification evidence inventory')
    pins[str(source)] = evidence['sha256']


def _source_inventory(request: dict[str, Any], bundle: dict[str, Any], old: dict[str, str],
                      qualification: dict[str, Any], pins: dict[str, str]) -> dict[str, Any]:
    translated = _translated(request)
    numerical_names = _NUMERICAL | ({'trajectory.py'} if translated else set())
    engineering_names = _ENGINEERING if translated else set()
    changed_names = _CHANGED | ({'trajectory.py'} | engineering_names if translated else set())
    repo = Path(request['repository'])
    _require(repo == Path(__file__).resolve().parents[2], 'executing qualified repository identity')
    current = qualification['runtime_source_sha256']
    scipy = qualification['qualified_scipy_source_sha256']
    _require(len(old) == 69 and qualification['ancestral_runtime_source_sha256'] == old,
             'literal old69 runtime ancestry')
    _require(_runtime_sources(repo) == current, 'current qualified runtime inventory')
    _require(set(old) <= set(current) and {Path(name).name for name in set(current)-set(old)} == _NEW
             and set(qualification['new_runtime_modules']) == _NEW, 'explicit new runtime inventory')
    _require(all(current[name] == digest or Path(name).name in changed_names for name, digest in old.items()),
             'only declared numerical/engineering/factory changes to original69')
    prior = bundle['inputs']['native']['prior']
    physical = {str(repo/'src/space_nav'/name): digest for name, digest in prior['source_sha256'].items()}
    _require(len(physical) == 44 and all(old.get(name) == digest for name, digest in physical.items()),
             'literal original44 physical ancestry')
    numerical = qualification['numerical_source_sha256']
    _require(set(numerical) == {str(repo/'src/space_nav'/name) for name in numerical_names}
             and all(current[name] == digest for name, digest in numerical.items()), 'qualified exact numerical extensions')
    if translated:
        engineering = qualification['engineering_source_sha256']
        _require(type(engineering) is dict
                 and set(engineering) == {str(repo/'src/space_nav'/name) for name in engineering_names}
                 and all(current[name] == digest for name, digest in engineering.items()),
                 'qualified exact engineering extension')
    else:
        _require('engineering_source_sha256' not in qualification, 'engineering extension is translated-only')
        engineering = {}
    unchanged = {name: digest for name, digest in physical.items()
                 if Path(name).name not in numerical_names | engineering_names}
    _require(len(unchanged) == (40 if translated else 42) and all(current[name] == digest for name, digest in unchanged.items()),
             'unchanged original physical sources')
    preflight = bundle['inputs']['native']['preflight']
    resources, conda = preflight['resource_sha256'], preflight['conda_record_sha256']
    _require(len(resources) == 15 and len(conda) == 4 and len(scipy) == 7, 'original15/four and pinned seven SciPy')
    for mapping in (current, scipy, resources, conda):
        for name, digest in mapping.items():
            _require(_pin(Path(name)) == digest, 'qualified protected bytes '+name)
            pins[name] = digest
    _require(type(qualification['p3_qualified']) is bool, 'literal P3 qualification decision')
    if translated:
        if request['data_profile'] == 'retained':
            _require(qualification['prior_qualification']['sha256'] ==
                'd4ed8c06bffa1aa11fbe86bac3885b5aeeddb774a9a8839db7218f29476efcc4', 'published prior qualified72')
        prior_path = _reference(Path('/'), qualification['prior_qualification'])
        pins[str(prior_path)] = qualification['prior_qualification']['sha256']
        prior = _read(prior_path)
        prior_map = qualification['prior_qualified_runtime_source_sha256']
        _require(prior['status'] == 'qualified-for-retained-calculation'
                 and prior['runtime_source_sha256'] == prior_map and len(prior_map) == 72
                 and prior['ancestral_runtime_source_sha256'] == old
                 and prior['qualified_scipy_source_sha256'] == scipy
                 and set(prior_map) == set(current), 'literal prior qualified72 identity')
        _require(all(prior_map[name] == digest or Path(name).name in changed_names | _NEW
                     for name, digest in current.items()), 'only eight declared current runtime changes')
    step = request.get('method') == STEP_METHOD
    ids = ([profiles.STEP_REFINEMENT_PROFILE_ID] if step else
           list(profiles.FIXED_ORIGIN_PROFILE_IDS if translated else profiles.EXPLICIT_PROFILE_IDS))
    expected = ids if step or qualification['p3_qualified'] else ids[:3]
    if step:
        _require(qualification.get('step_refinement_qualified') is True
                 and qualification['native_qualification'].get('step_refinement_qualified') is True,
                 'separate native step-refinement qualification')
    if request.get('method') == COAST_METHOD:
        expected = list(_COAST_IDS)
        _require(qualification.get('common_entry_qualified') is True
                 and qualification['native_qualification'].get('common_entry_qualified') is True,
                 'separate common-entry coast qualification')
    if request.get('method') == CUTOFF_METHOD:
        expected = [profiles.STEP_REFINEMENT_PROFILE_ID]
        _require(qualification.get('cutoff_state_qualified') is True
                 and qualification['native_qualification'] == {
                     'qualified_profile_ids': expected, 'p3_qualified': False, 'cutoff_state_qualified': True},
                 'separate fixed-origin cutoff state qualification')
    if request.get('method') == DEPARTURE_METHOD:
        expected = list(_COAST_IDS)
        _require(qualification.get('departure_qualified') is True
                 and qualification['native_qualification'] == {
                     'qualified_profile_ids': expected, 'p3_qualified': False, 'departure_qualified': True},
                 'separate powered departure qualification')
    _require(not translated or qualification['p3_qualified'] is False, 'no translated P3')
    _require(qualification['qualified_profile_ids'] == expected, 'qualified profile inventory')
    inventory = {'current_runtime_source_sha256': current, 'current_scipy_source_sha256': scipy,
            'original_runtime_source_sha256': old, 'original_physical_source_sha256': physical,
            'unchanged_original_source_sha256': unchanged,
            'qualified_numerical_extensions': numerical,
            'resource_sha256': resources, 'conda_record_sha256': conda}
    if translated:
        inventory['qualified_engineering_extensions'] = engineering
    return inventory


def admit(request: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Authenticate saved paired/continuous sources and new qualification, without science."""
    _require(request['schema'] == SCHEMA+'request-v1'
             and request['data_profile'] in ('retained', 'synthetic-qualification'), 'request identity/data profile')
    translated = _translated(request)
    retained = request['data_profile'] == 'retained'
    _require(('synthetic_factory' not in request) if retained else ('synthetic_factory' in request),
             'explicit synthetic evaluator boundary')
    if request.get('method') in (COAST_METHOD, CUTOFF_METHOD, DEPARTURE_METHOD):
        return _admit_coast(request)
    if retained:
        _require(all(request[key]['sha256'] == digest for key, digest in _RETAINED_SOURCES.items()),
                 'fixed published retained0403/0404 source identities')
    pins: dict[str, str] = {}
    continuous = _capsule(request['continuous_source'], pins)
    paired = _capsule(request['paired_source'], pins)
    qualification_path = _reference(Path('/'), request['qualification'])
    pins[str(qualification_path)] = request['qualification']['sha256']
    qualification = _read(qualification_path)
    _qualification(qualification, qualification_path, pins)
    _require(qualification.get('method', METHOD) == request.get('method', METHOD)
             and qualification.get('origin_mode', 'ssb') == request.get('origin_mode', 'ssb'),
             'qualified method/origin identity')
    owner = _member(continuous, 'run/owner-completion.json')
    worker = _member_ref(continuous, 'run/', owner['worker_completion'])
    audit = _member_ref(continuous, 'run/', worker['independent_audit'])
    result = _member_ref(continuous, 'run/science/', worker['producer_result'])
    _require(owner['passed'] is True and owner['child_exit_code'] == 0 and owner['first_error'] is None
             and worker['passed'] is True and worker['first_error'] is None
             and worker['pid'] == owner['child_pid'] and worker['parent_pid'] == owner['pid'], 'complete source owner/worker')
    _require(audit['passed'] is True and audit['complete'] is True and audit['first_error'] is None
             and result['status'] == 'completed' and result['first_error'] is None
             and result['qualification_only'] is (not retained), 'complete continuous saved audit/profile')
    bundle = _member(continuous, 'run/science/input.json')
    cplan = _member(continuous, 'run/science/plan.json')
    for key, name in [('input_sha256', 'input.json'), ('plan_sha256', 'plan.json'), ('result_sha256', 'result.json')]:
        _require(audit[key] == sha256(continuous['run/science/'+name]).hexdigest(), 'saved audit '+key)
    records = sorted(name for name in continuous if name.startswith('run/science/records/'))
    previous: str | None = None
    for index, name in enumerate(records):
        record = _member(continuous, name)
        _require(name.endswith(f'{index:012d}.json') and record['sequence'] == index
                 and record['previous_sha256'] == previous, 'continuous source immutable chain')
        previous = sha256(continuous[name]).hexdigest()
    _require(len(records) == result['records'] == audit['records'] and previous == result['last_record_sha256'],
             'complete continuous source chain')
    selected = _member_ref(continuous, 'run/science/', result['selected'])['payload']
    returned = _member_ref(continuous, 'run/science/', result['optimizer'])['payload']
    _require(selected['row']['role'] == 'objective' and returned['selected'] == result['selected']
             and selected['observation']['raw_z_hex'] == returned['raw_z_hex'] == returned['optimizer']['x_hex']
             and selected['observation']['q_hex'] == returned['q_hex'], 'genuine returned command identity')
    q = [float(Fraction(float.fromhex(c))+Fraction(float.fromhex(z)))
         for c, z in zip(cplan['center_q_hex'], returned['raw_z_hex'])]
    from .research_central_trial import _physical
    from .research_orbit_goal import canonical_phase
    _require([value.hex() for value in q] == returned['q_hex']
             and selected['row']['parameters_hex'] == returned['q_hex'][:6]
             and [value.hex() for value in _physical(q[:6], bundle['inputs'])] == selected['row']['controls_hex']
             and canonical_phase(float.fromhex(selected['observation']['phase0_hex']), q[-1]).hex()
             == selected['observation']['phase_hex'], 'exact q/controls/frozen phase proof')
    pair = _member(paired, 'run/result.json')
    _require(pair['process_passed'] is True and pair['first_error'] is None
             and pair['qualification_only'] is (not retained) and pair['tighter_repeat_exact'] is True
             and pair['checkout_unchanged'] is True and pair['pinned_bytes_verified_after'] is True
             and pair['final_native_resources_verified'] is True, 'complete paired source')
    _require(pair['parent_owner_sha256'] == sha256(continuous['run/owner-completion.json']).hexdigest(),
             'paired source exact continuous parent')
    first, repeat = [_member_ref(paired, 'run/', ref) for ref in pair['rows']]
    _require(_exact(first, repeat) and first['settings'] == native.expected_settings()['tighter'], 'saved tighter exact repeat/settings')
    for key in ('parameters_hex', 'controls_hex'):
        _require(first[key] == selected['row'][key] == repeat[key], 'paired same-command '+key)
    _require(first['phase_hex'] == repeat['phase_hex'] == selected['observation']['phase_hex'], 'paired delivered phase')
    source_admission = _member(continuous, 'run/admission-request.json')
    _require(source_admission['scipy_source_sha256'] == qualification['qualified_scipy_source_sha256'],
             'unchanged installed SciPy sources')
    sources = _source_inventory(request, bundle, source_admission['source_sha256'], qualification, pins)
    _require(Path(bundle['inputs']['native']['repository']) == Path(request['repository']), 'fixed physical repository')
    if not retained:
        factory_path = _reference(Path('/'), request['synthetic_factory'])
        pins[str(factory_path)] = request['synthetic_factory']['sha256']
    data = {'schema': SCHEMA+'input-v1', 'request': request, 'bundle': bundle,
            'saved_p0': first, 'selected': selected, 'qualification': qualification, 'sources': sources}
    if request.get('method') == STEP_METHOD:
        _baseline(data, pins)
    elif translated:
        data['ssb_profiles'] = _saved_ssb(request, selected, first, pins)
    return data, pins



def _translated(request: dict[str, Any]) -> bool:
    method = request.get('method', METHOD)
    _require(method in (METHOD, TRANSLATED_METHOD, STEP_METHOD, COAST_METHOD, CUTOFF_METHOD,
                        DEPARTURE_METHOD), 'supported precision method')
    translated = method != METHOD
    _require(request.get('origin_mode', 'ssb') == (ORIGIN_MODE if translated else 'ssb'),
             'method and origin prescription')
    return translated


def _saved_ssb(request: dict[str, Any], selected: dict[str, Any], archived: dict[str, Any],
               pins: dict[str, str]) -> dict[str, Any]:
    if request['data_profile'] == 'retained':
        _require(request['ssb_source']['sha256'] ==
            '7402727780d0418cca58881a3927a5f394f8b336d32170fce4223a33e25e8a4b', 'published completed SSB comparison source')
    members = _capsule(request['ssb_source'], pins)
    owner = _member(members, 'run/owner-completion.json')
    completion = _member(members, 'run/science/completion.json')
    result = _member(members, 'run/science/result.json')
    audit = _member(members, 'run/science/audit.json')
    plan = _member(members, 'run/science/plan.json')
    _require(owner['passed'] is True and owner['child_exit_code'] == 0 and owner['first_error'] is None
        and owner['completion_sha256'] == sha256(members['run/science/completion.json']).hexdigest()
        and completion['passed'] is True and completion['first_error'] is None
        and completion['result_sha256'] == audit['result_sha256'] == sha256(members['run/science/result.json']).hexdigest()
        and completion['audit_sha256'] == sha256(members['run/science/audit.json']).hexdigest()
        and result['status'] == 'completed' and result['first_error'] is None
        and audit['passed'] is True and audit['complete'] is True, 'completed authenticated SSB source')
    _require(plan['q_hex'] == selected['observation']['q_hex'] and plan['phase_hex'] == selected['observation']['phase_hex']
        and plan['controls_hex'] == selected['row']['controls_hex'], 'SSB same returned physical point')
    rows = [_member_ref(members, 'run/science/', value)['payload']['row'] for value in result['rows']]
    p0 = plan['imported_p0_fields']
    _require(len(rows) == 4 and _exact(p0, archived) and _exact(rows[0], rows[1], epochs=True)
        and _exact(rows[2], rows[3], epochs=True), 'literal saved SSB baseline and repeats')
    values = [p0, rows[0], rows[2]]
    for i, row in enumerate(values):
        _require(row['settings'] == profiles.get_profile(profiles.EXPLICIT_PROFILE_IDS[i]).settings()
            and row['controls_hex'] == selected['row']['controls_hex']
            and row['parameters_hex'] == selected['row']['parameters_hex']
            and row['phase_hex'] == selected['observation']['phase_hex'], 'saved SSB profile/settings/point identity')
    return dict(zip(profiles.FIXED_ORIGIN_PROFILE_IDS, values))


def _baseline(data: dict[str, Any], pins: dict[str, str]) -> None:
    """Authenticate saved translated observations; never prepare a native evaluator."""
    request, qualification = data['request'], data['qualification']
    if request['data_profile'] == 'retained':
        _require(request['baseline_source']['sha256'] == _BASELINE_SHA
                 and request['baseline_outcome']['sha256'] == _OUTCOME_SHA
                 and qualification['baseline_qualification']['sha256'] == _BASELINE_QUALIFICATION_SHA,
                 'published0407 baseline and qualification02')
    members = _capsule(request['baseline_source'], pins)
    _require(_member(members, 'manifest.json')['schema'] ==
             'ariadna-0407-fixed-origin-precision-evidence-v1', 'baseline capsule schema')
    outcome_path = _reference(Path('/'), request['baseline_outcome'])
    pins[str(outcome_path)] = request['baseline_outcome']['sha256']
    outcome = _read(outcome_path)
    evidence = outcome['evidence']
    _require(outcome['schema'] == 'ariadna-0407-fixed-origin-precision-outcome-v1'
             and evidence['sha256'] == request['baseline_source']['sha256']
             and evidence['bytes'] == Path(request['baseline_source']['path']).stat().st_size
             and evidence['members'] == len(members), 'baseline outcome/capsule join')
    owner, completion, result, audit, plan, saved = [_member(members, name) for name in (
        'run/owner-completion.json', 'run/science/completion.json', 'run/science/result.json',
        'run/science/audit.json', 'run/science/plan.json', 'run/science/input.json')]
    _require(owner['passed'] is True and owner['child_exit_code'] == 0 and owner['first_error'] is None
             and owner['completion_sha256'] == sha256(members['run/science/completion.json']).hexdigest()
             and completion['passed'] is True and completion['first_error'] is None
             and completion['result_sha256'] == audit['result_sha256'] == sha256(members['run/science/result.json']).hexdigest()
             and completion['audit_sha256'] == sha256(members['run/science/audit.json']).hexdigest()
             and audit['passed'] is True and audit['complete'] is True and audit['first_error'] is None
             and audit['input_sha256'] == result['input_sha256'] == sha256(members['run/science/input.json']).hexdigest()
             and audit['plan_sha256'] == result['plan_sha256'] == sha256(members['run/science/plan.json']).hexdigest(),
             'baseline complete owner/worker/audit and input hashes')
    expected_counts = dict(evaluations_attempted=6, control_attempts=6, attempted_arcs=18, completed_arcs=18)
    _require(result['status'] == 'completed' and result['first_error'] is None
             and result['counters'] == outcome['counters'] == expected_counts
             and result['checkout_unchanged'] is outcome['checkout_unchanged'] is True
             and result['final_resources_verified'] is outcome['final_resources_verified'] is True
             and result['qualification_only'] is (request['data_profile'] != 'retained')
             and outcome['process_passed'] is outcome['primary_audit_passed'] is True
             and outcome['independent_saved_row_review_passed'] is True
             and all(result[key] is outcome[key] is False for key in _GLOBAL), 'baseline completed six-observation accounting')
    for doc in (result, plan, completion, audit, outcome):
        _require(doc['method'] == TRANSLATED_METHOD and doc['origin_mode'] == ORIGIN_MODE,
                 'baseline original method/origin')
    _require(_bytes(saved['bundle']) == _bytes(data['bundle'])
             and _bytes(saved['selected']) == _bytes(data['selected']), 'baseline literal physical inputs and selected return')
    for key in ('q_hex', 'raw_z_hex', 'phase_hex', 'target_state_si'):
        _require(_bytes(plan[key]) == _bytes(data['selected']['observation'][key]), 'baseline selected '+key)
    _require(plan['controls_hex'] == data['selected']['row']['controls_hex'], 'baseline physical controls')
    previous: str | None = None
    names = sorted(name for name in members if name.startswith('run/science/records/'))
    for i, name in enumerate(names):
        record = _member(members, name)
        _require(name == f'run/science/records/{i:012d}.json' and record['sequence'] == i
                 and record['previous_sha256'] == previous, 'baseline full immutable chain')
        previous = sha256(members[name]).hexdigest()
    _require(len(names) == result['records'] == audit['records'] == 13
             and previous == result['last_record_sha256'], 'baseline complete record inventory')
    refs = result['rows']
    _require([ref['path'] for ref in refs] == [f'records/{i:012d}.json' for i in (1, 3, 5, 7, 9, 11)],
             'baseline original row roles')
    rows = [_member_ref(members, 'run/science/', ref)['payload']['row'] for ref in refs]
    ids = list(profiles.FIXED_ORIGIN_PROFILE_IDS)
    _require(plan['profile_ids'] == ids and plan['p3_qualified'] is result['p3_qualified'] is False,
             'baseline only qualified translated profiles')
    for i, profile_id in enumerate(ids):
        _require(result['repeats_exact'][profile_id] is outcome['repeats_exact'][profile_id] is True
                 and _exact(rows[2*i], rows[2*i+1], epochs=True), 'baseline exact repeats')
        for row in rows[2*i:2*i+2]:
            point = {key: row[key] for key in ('id', 'index', 'role', 'parent', 'axis', 'sign', 'profile')}
            point.update({key: data['selected']['row'][key] for key in ('parameters', 'parameters_hex', 'controls', 'controls_hex')})
            _require(row['profile'] == profile_id and row['phase_hex'] == plan['phase_hex']
                     and row['settings'] == plan['settings'][profile_id] == profiles.get_profile(profile_id).settings(),
                     'baseline original settings/phase/roles')
            _validate_row(data['bundle']['inputs'], row, point)
    _require(len(result['decisions']) == 1, 'baseline one decision')
    decision = _member_ref(members, 'run/science/', result['decisions'][0])['payload']
    d0, d1 = differences(rows[0], rows[2]), differences(rows[2], rows[4])
    _require(decision['pair_index'] == 1 and _bytes(decision['d_k']) == _bytes(d1)
             and _bytes(decision['previous_d_k']) == _bytes(d0) and contracting(d0, d1)
             and decision['contracting'] is outcome['contracting'] is True
             and decision['passed'] is False and not all(item['passed'] for item in d1)
             and result['point_consistency_established'] is outcome['point_consistency_established'] is False
             and result['termination'] == outcome['termination'] == decision['stop_reason'] == 'qualified-floor',
             'baseline contracting unresolved original gates')
    qref = qualification['baseline_qualification']
    qpath = _reference(Path('/'), qref)
    pins[str(qpath)] = qref['sha256']
    prior = _read(qpath)
    _qualification(prior, qpath, pins)
    qmember = 'qualification/'+Path(outcome['qualification']['path']).name
    _require(qref['sha256'] == outcome['qualification']['sha256'] == sha256(members[qmember]).hexdigest()
             and _bytes(prior) == _bytes(saved['qualification'])
             and prior['method'] == TRANSLATED_METHOD and prior['p3_qualified'] is False
             and prior['qualified_profile_ids'] == ids, 'baseline exact qualification02')
    oldmap = qualification['baseline_qualified_runtime_source_sha256']
    _require(len(oldmap) == 72 and oldmap == prior['runtime_source_sha256']
             == saved['sources']['current_runtime_source_sha256'], 'baseline archived72 sources')
    current = qualification['runtime_source_sha256']
    changed = _NEW | _NUMERICAL | {'trajectory.py', 'research_sensitivity_native.py'}
    _require(set(current) == set(oldmap) and all(current[name] == value or Path(name).name in changed
                 for name, value in oldmap.items()), 'only declared changes from qualification02')
    for name, digest in oldmap.items():
        _require(sha256(members['runtime/'+Path(name).name]).hexdigest() == digest, 'archived runtime bytes '+name)
    _require(all(qualification[key] == prior[key] for key in
                 ('prior_qualification', 'ancestral_runtime_source_sha256', 'qualified_scipy_source_sha256',
                  'engineering_source_sha256')), 'historical ancestry/resources and engineering unchanged')
    frozen_before, frozen_after = [_member_ref(members, 'run/science/', result[key]) for key in ('frozen_before', 'frozen_after')]
    _require(_bytes(frozen_before) == _bytes(frozen_after), 'baseline frozen checkout')
    before, after = [_member(members, 'run/science/'+name) for name in ('pinned-before.json', 'pinned-after.json')]
    _require(before == after, 'baseline protected-byte receipts')
    for key in ('current_runtime_source_sha256', 'current_scipy_source_sha256', 'resource_sha256', 'conda_record_sha256'):
        _require(all(before.get(name) == digest for name, digest in saved['sources'][key].items()),
                 'baseline source/resource pins '+key)
    data['baseline_rows'] = {ids[i]: rows[2*i:2*i+2] for i in (1, 2)}
    data['baseline_source_refs'] = {ids[i]: refs[2*i:2*i+2] for i in (1, 2)}



def _coast_parent(request: dict[str, Any], pins: dict[str, str], *, step: bool) -> tuple[
    dict[str, Any], dict[str, Any], dict[str, Any]
]:
    stem, number, name, method, profile, indices, calls, archive_sha, outcome_sha = (
        ('t3', '0409', 'step-refinement', STEP_METHOD, _COAST_IDS[1], (1, 3), 2, _T3_SHA, _T3_OUTCOME_SHA)
        if step else
        ('baseline', '0407', 'fixed-origin-precision', TRANSLATED_METHOD, _COAST_IDS[0], (9, 11),
         6, _BASELINE_SHA, _OUTCOME_SHA)
    )
    source, ref = (request[stem+'_'+suffix] for suffix in ('source', 'outcome'))
    synthetic = request['data_profile'] == 'synthetic-qualification'
    if not synthetic:
        _require(source['sha256'] == archive_sha and ref['sha256'] == outcome_sha,
                 'literal ADR0410 parent '+number)
    members = _capsule(source, pins)
    path = _reference(Path('/'), ref)
    pins[str(path)] = ref['sha256']
    outcome = _read(path)
    evidence = outcome['evidence']
    _require(outcome['schema'] == f'ariadna-{number}-{name}-outcome-v1'
             and _member(members, 'manifest.json')['schema'] == f'ariadna-{number}-{name}-evidence-v1'
             and evidence['sha256'] == source['sha256'] and evidence['members'] == len(members)
             and evidence['bytes'] == Path(source['path']).stat().st_size, 'coast parent capsule/outcome join')
    prefix = 'run/science/'
    owner = _member(members, 'run/owner-completion.json')
    completion, result, audit, plan, data = (
        _member(members, prefix+k+'.json') for k in ('completion', 'result', 'audit', 'plan', 'input'))
    _require(owner['passed'] is True and owner['child_exit_code'] == 0
             and owner['completion_sha256'] == sha256(members[prefix+'completion.json']).hexdigest()
             and completion['passed'] is audit['passed'] is audit['complete'] is True
             and all(v['first_error'] is None for v in (owner, completion, result, audit, outcome))
             and outcome['process_passed'] is outcome['primary_audit_passed'] is True
             and outcome['independent_saved_row_review_passed'] is True
             and completion['audit_sha256'] == sha256(members[prefix+'audit.json']).hexdigest()
             and completion['result_sha256'] == audit['result_sha256']
             == sha256(members[prefix+'result.json']).hexdigest(),
             'coast parent owner/worker/audit receipts')
    for key in ('input', 'plan'):
        _require(audit[key+'_sha256'] == result[key+'_sha256'] == sha256(members[prefix+key+'.json']).hexdigest(),
                 'coast parent '+key+' receipt')
    _require(all(v['method'] == method and v['origin_mode'] == ORIGIN_MODE
                 for v in (result, plan, completion, audit, outcome))
             and result['status'] == 'completed' and result['qualification_only'] is synthetic
             and result['checkout_unchanged'] is outcome['checkout_unchanged'] is True
             and result['final_resources_verified'] is outcome['final_resources_verified'] is True
             and all(result[k] is outcome[k] is False for k in _GLOBAL)
             and result['counters'] == outcome['counters'] == dict(evaluations_attempted=calls,
                 control_attempts=calls, attempted_arcs=3*calls, completed_arcs=3*calls),
             'coast parent complete work/identity')
    records = sorted(n for n in members if n.startswith(prefix+'records/'))
    previous = None
    for i, member in enumerate(records):
        record = _member(members, member)
        _require(member == prefix+f'records/{i:012d}.json'
                 and record['sequence'] == i and record['previous_sha256'] == previous,
                 'coast historical record chain')
        previous = sha256(members[member]).hexdigest()
    _require(len(records) == result['records'] == audit['records'] == 2*calls+1
             and previous == result['last_record_sha256'], 'coast historical record inventory')
    refs = result['rows']
    _require([r['path'] for r in refs] == [f'records/{2*i+1:012d}.json' for i in range(calls)],
             'coast parent original row roles')
    rows = []
    for index in indices:
        ref = refs[index//2]
        payload = _member_ref(members, prefix, ref)['payload']
        row = payload['row']
        _require(payload['error'] is None and row['id'] == row['index'] == index//2
                 and row['role'] == 'precision' and row['profile'] == row['actual_profile'] == profile
                 and row['settings'] == plan['settings'][profile] == profiles.get_profile(profile).settings()
                 and row['phase_hex'] == plan['phase_hex'], 'coast parent row recipe/role')
        point = {k: row[k] for k in ('id', 'index', 'role', 'parent', 'axis', 'sign', 'profile')}
        point.update({k: data['selected']['row'][k] for k in
                      ('parameters', 'parameters_hex', 'controls', 'controls_hex')})
        _validate_row(data['bundle']['inputs'], row, point)
        rows.append(row)
    _require(result['repeats_exact'][profile] is outcome['repeats_exact'][profile] is True
             and _exact(*rows, epochs=True)
             and (not step or rows[0]['accepted_step_trace'] == rows[1]['accepted_step_trace']),
             'coast authentic saved repeats')
    for key in ('q_hex', 'raw_z_hex', 'phase_hex', 'target_state_si'):
        _require(_bytes(plan[key]) == _bytes(data['selected']['observation'][key]), 'coast parent selected '+key)
    _require(plan['controls_hex'] == data['selected']['row']['controls_hex'], 'coast parent controls')
    qref = outcome['qualification']
    q = _member_ref(members, 'qualification/', qref)
    _require(_bytes(q) == _bytes(data['qualification']) and q['method'] == method
             and q['p3_qualified'] is False and profile in q['qualified_profile_ids']
             and (not step or q.get('step_refinement_qualified') is True),
             'coast parent archived qualification')
    runtime_map = data['sources']['current_runtime_source_sha256']
    _require(q['runtime_source_sha256'] == runtime_map and len(runtime_map) == 72
             and all(sha256(members['runtime/'+Path(k).name]).hexdigest() == v
                     for k, v in runtime_map.items()), 'coast parent exact archived runtime')
    frozen = [_member_ref(members, prefix, result[k]) for k in ('frozen_before', 'frozen_after')]
    before, after = [_member(members, prefix+'pinned-'+part+'.json') for part in ('before', 'after')]
    _require(_bytes(frozen[0]) == _bytes(frozen[1]) and before == after
             and all(before.get(k) == v for part in ('current_runtime_source_sha256',
                     'current_scipy_source_sha256', 'resource_sha256', 'conda_record_sha256')
                     for k, v in data['sources'][part].items()), 'coast parent frozen/source receipts')
    return data, rows[0], refs[indices[0]//2]


def admit_common_entry_sources(request: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Check actual saved operands and bytes without qualifying or invoking science."""
    _require(request.get('method') == COAST_METHOD, 'common-entry request identity')
    data, pins, _ = _coast_sources(request)
    return data, pins


def _coast_sources(request: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str], dict[str, Any]]:
    _require(request['schema'] == SCHEMA+'request-v1'
             and request['data_profile'] in ('retained', 'synthetic-qualification')
             and request['method'] in (COAST_METHOD, CUTOFF_METHOD, DEPARTURE_METHOD)
             and _translated(request), 'coast source request identity')
    pins: dict[str, str] = {}
    saved, t2, ref = _coast_parent(request, pins, step=False)
    newer, t3, _ = _coast_parent(request, pins, step=True)
    for k in ('bundle', 'selected'):
        _require(_bytes(saved[k]) == _bytes(newer[k]), 'coast archive common '+k)
    _require(all(newer['request'][k]['sha256'] == request[k]['sha256']
                 for k in ('baseline_source', 'baseline_outcome'))
             and _bytes(newer['baseline_rows'][_COAST_IDS[0]][0]) == _bytes(t2)
             and newer['baseline_source_refs'][_COAST_IDS[0]][0] == ref,
             'ADR0409 exact imported ADR0407 T2 lineage')
    for k in ('boundary_epochs_tdb_s', 'environment_inventory', 'controls_hex', 'phase_hex', 'parameters_hex'):
        _require(_bytes(t2[k]) == _bytes(t3[k]), 'coast archived common '+k)
    sources = deepcopy(newer['sources'])
    repo = Path(request['repository'])
    _require(repo == Path(__file__).resolve().parents[2]
             == Path(saved['bundle']['inputs']['native']['repository']), 'common-entry repository')
    current = _runtime_sources(repo)
    older = sources['current_runtime_source_sha256']
    _require(set(current) == set(older) and all(older[k] == v or Path(k).name in _COAST_CHANGES
                 for k, v in current.items()), 'coast exact runtime transition from 0409')
    for k, value in sources.items():
        if k not in ('current_runtime_source_sha256', 'qualified_numerical_extensions'):
            _require(value == saved['sources'][k], 'coast parents common provenance '+k)
    for k in ('current_scipy_source_sha256', 'resource_sha256', 'conda_record_sha256'):
        for name, digest in sources[k].items():
            _require(_pin(Path(name)) == digest, 'coast current protected bytes '+name)
            pins[name] = digest
    sources['current_runtime_source_sha256'] = current
    sources['qualified_numerical_extensions'] = {
        file: current[file] for file in sources['qualified_numerical_extensions']}
    pins.update(current)
    shared = {'schema': SCHEMA+'input-v1', 'request': request, 'bundle': saved['bundle'],
              'selected': saved['selected'], 'sources': sources}
    if request['method'] == DEPARTURE_METHOD:
        return {**shared, **_departure_operands(t2, t3, request)}, pins, t3
    arc = t2['origin_ledger']['arcs'][1]
    end = t2['boundary_epochs_tdb_s'][2].hex()
    _require(end == t2['origin_ledger']['arcs'][2]['initial_epoch_tdb_s_hex']
             and arc['initial_local_state_si_hex'][-1] == arc['terminal_local_state_si_hex'][-1]
             and t2['boundary_epochs_tdb_s'][1] < t2['boundary_epochs_tdb_s'][2], 'coast fixed schedule/mass')
    entry = {k: arc[k] for k in ('origin_name', 'origin_position_m_hex',
                                'initial_local_state_si_hex', 'initial_epoch_tdb_s_hex')}
    entry['scheduled_end_epoch_tdb_s_hex'] = end
    baseline = {r['profile']: {
        'end_si_hex': [x.hex() for x in (*r['boundary_states_si'][2], r['boundary_masses_kg'][2])],
        'local_end_si_hex': r['origin_ledger']['arcs'][1]['terminal_local_state_si_hex'],
        'terminal_epoch_tdb_s_hex': r['origin_ledger']['arcs'][1]['terminal_epoch_tdb_s_hex']}
        for r in (t2, t3)}
    return {**shared, 'coast_entry': entry, 'coast_baselines': baseline}, pins, t3


def _departure_operands(t2: dict[str, Any], t3: dict[str, Any], request: dict[str, Any]) -> dict[str, Any]:
    arcs = [row['origin_ledger']['arcs'][0] for row in (t2, t3)]
    fields = ('origin_name', 'origin_position_m_hex', 'initial_local_state_si_hex', 'initial_epoch_tdb_s_hex')
    entry = {key: arcs[0][key] for key in fields}
    end = t2['boundary_epochs_tdb_s'][1].hex()
    entry['scheduled_end_epoch_tdb_s_hex'] = end
    _require(all(arcs[1][k] == entry[k] for k in fields)
             and entry['origin_name'] == 'AriadnaResearchOrigin0'
             and entry['initial_local_state_si_hex'][:3] == [0.0.hex()]*3
             and all(arc['arc'] == 'departure-burn' and arc['terminal_epoch_tdb_s_hex'] == end for arc in arcs)
             and (float.fromhex(entry['initial_epoch_tdb_s_hex'])+float.fromhex(t2['controls_hex'][2])).hex() == end,
             'common powered ignition, origin and saved cutoff')
    if request['data_profile'] == 'retained':
        _require((entry['initial_epoch_tdb_s_hex'], end) == _DEPARTURE_SCHEDULE
                 and entry['initial_local_state_si_hex'][6] == 2000.0.hex(), 'literal ADR0414 ignition/cutoff and mass')
    baselines = {row['profile']: {
        'end_si_hex': [x.hex() for x in (*row['boundary_states_si'][1], row['boundary_masses_kg'][1])],
        'local_end_si_hex': arc['terminal_local_state_si_hex'],
        'terminal_epoch_tdb_s_hex': arc['terminal_epoch_tdb_s_hex']}
        for row, arc in zip((t2, t3), arcs, strict=True)}
    return {'departure_entry': entry, 'departure_baselines': baselines}


def admit_departure_sources(request: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Bind retained departure operands and their E29.44 handoff without native work."""
    _require(request.get('method') == DEPARTURE_METHOD, 'powered departure request identity')
    retained = request['data_profile'] == 'retained'
    if retained:
        _require(all(request[k]['sha256'] == h for k, h in _DEPARTURE_PINS.items()), 'literal ADR0413 pins')
    data, pins, _ = _coast_sources(request)
    source, ref = (request[key] for key in ('cutoff_source', 'cutoff_outcome'))
    archive = _capsule(source, pins)
    path = _reference(Path('/'), ref)
    pins[str(path)] = ref['sha256']
    outcome = _read(path)
    evidence = outcome['evidence']
    _require(outcome['schema'] == 'ariadna-0413-cutoff-state-coast-outcome-v1'
             and _member(archive, 'manifest.json')['schema'] == 'ariadna-0413-cutoff-state-coast-evidence-v1'
             and evidence['sha256'] == source['sha256'] and evidence['members'] == len(archive)
             and evidence['bytes'] == Path(source['path']).stat().st_size
             and outcome['process_passed'] is True and outcome['first_error'] is None,
             '0413 complete cutoff capsule/outcome')
    parent, result, audit, completion = (_member(archive, f'run/{k}.json') for k in
                                        ('input', 'result', 'audit', 'completion'))
    _require(all(v['method'] == CUTOFF_METHOD for v in (parent['request'], result, audit, completion))
             and result['status'] == 'completed' and result['termination'] == 'cutoff-compared'
             and result['first_error'] is completion['first_error'] is None
             and all(audit[k] is True for k in ('passed', 'complete', 'coeval', 'archive_epoch_matches', 'restart_words_match'))
             and completion['passed'] is True
             and completion['result_sha256'] == audit['result_sha256'] == sha256(archive['run/result.json']).hexdigest()
             and completion['audit_sha256'] == sha256(archive['run/audit.json']).hexdigest()
             and result['input_sha256'] == audit['input_sha256'] == sha256(archive['run/input.json']).hexdigest(),
             '0413 completed E29.44 evidence')
    if retained:
        independent = _member(archive, 'independent.json')
        owner = _member(archive, 'owner-completion.json')
        _require(independent['review_passed'] is True and independent['verification_error'] is None
                 and owner['child_exit_code'] == 0 and owner['first_error'] is None
                 and all(owner['outputs'][k] == sha256(archive['run/'+k]).hexdigest()
                         for k in ('result.json', 'completion.json', 'audit.json')),
                 '0413 completed owner and independent review')
    _require(all(_bytes(parent[k]) == _bytes(data[k]) for k in ('bundle', 'selected'))
             and all(parent['request'][f'{role}_{kind}']['sha256'] == request[f'{role}_{kind}']['sha256']
                     for role in ('baseline', 't3') for kind in ('source', 'outcome'))
             and outcome['entries'] == parent['cutoff_entries'], '0413 same original commands and cutoff inputs')
    for role, profile in zip(_CUTOFF_ROLES, _COAST_IDS, strict=True):
        entry = parent['cutoff_entries'][role]
        local = _coast_words(entry['initial_local_state_si_hex'], 7)
        origin = _coast_words(entry['origin_position_m_hex'], 3)
        canonical = [(a+b).hex() for a, b in zip(local[:3], origin, strict=True)] + [v.hex() for v in local[3:]]
        _require(canonical == data['departure_baselines'][profile]['end_si_hex']
                 and entry['initial_epoch_tdb_s_hex'] == data['departure_entry']['scheduled_end_epoch_tdb_s_hex'],
                 '0413 cutoff handoff matches powered endpoint '+role)
    old, current = (v['sources']['current_runtime_source_sha256'] for v in (parent, data))
    _require(set(old) == set(current) and len(old) == 72
             and parent['qualification']['runtime_source_sha256'] == old
             and all(old[key] == digest or Path(key).name in _COAST_CHANGES for key, digest in current.items()),
             '0413 exact runtime transition')
    _require(all(parent['sources'][k] == data['sources'][k] for k in
                 set(data['sources'])-{'current_runtime_source_sha256', 'qualified_numerical_extensions'}),
             '0413 unchanged provenance')
    data['cutoff_runtime_source_sha256'] = old
    return data, pins


def _common_entry_history(data: dict[str, Any], pins: dict[str, str]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    request = data['request']
    retained = request['data_profile'] == 'retained'
    if retained:
        _require(all(request[key]['sha256'] == digest for key, digest in _COMMON_ENTRY_PINS.items()),
                 'literal ADR0412 common-entry source and outcome')
    members = _capsule(request['common_entry_source'], pins)
    ref = request['common_entry_outcome']
    path = _reference(Path('/'), ref)
    pins[str(path)] = ref['sha256']
    outcome = _read(path)
    evidence = outcome['evidence']
    expected_count = {'evaluations_attempted': 2, 'attempted_arcs': 2, 'completed_arcs': 2, 'control_attempts': 0}
    zero_time = {'equal': True, 'delta_s_hex': 0.0.hex()}
    _require(outcome['schema'] == 'ariadna-0411-common-entry-coast-outcome-v1'
             and _member(members, 'manifest.json')['schema'] == 'ariadna-0411-common-entry-coast-evidence-v1'
             and evidence['sha256'] == request['common_entry_source']['sha256']
             and evidence['bytes'] == Path(request['common_entry_source']['path']).stat().st_size
             and evidence['members'] == len(members), '0411 capsule/outcome join')
    before, plan, result, audit, completion, parent_request = (
        _member(members, 'run/'+name+'.json') for name in ('input', 'plan', 'result', 'audit', 'completion', 'request'))
    owner, review = (_member(members, name) for name in ('owner-completion.json', 'independent.json'))
    _require(all(v['method'] == COAST_METHOD and v['origin_mode'] == ORIGIN_MODE
                 for v in (outcome, plan, result, audit, completion, parent_request))
             and result['qualification_only'] is (not retained)
             and parent_request['data_profile'] == request['data_profile']
             and before['request'] == parent_request
             and outcome['qualification'] == parent_request['qualification']
             and all(request[k] == parent_request[k] == outcome['parents'][k]
                     for k in ('baseline_source', 'baseline_outcome', 't3_source', 't3_outcome')),
             '0411 common-entry request ancestry')
    _require(all(v['first_error'] is None for v in (outcome, result, audit, completion, owner))
             and outcome['process_passed'] is audit['passed'] is audit['complete'] is completion['passed'] is True
             and outcome['status'] == result['status'] == 'completed' and result['termination'] == 'coast-compared'
             and result['checkout_unchanged'] is result['final_resources_verified'] is True
             and outcome['records'] == result['records'] == audit['records'] == 5
             and outcome['counters'] == result['counters'] == review['counters'] == expected_count
             and owner['child_exit_code'] == 0
             and audit['coeval'] is audit['restart_words_match'] is review['review_passed'] is review['restart_words_match'] is True
             and outcome['native_time_comparison'] == review['native_comparison'] == zero_time
             and outcome['entry'] == review['common_entry'] == before['coast_entry'] == data['coast_entry']
             and _bytes(outcome['independent_review']) == _bytes(review), '0411 completed process and independent review')
    for name in ('run/result.json', 'run/audit.json', 'run/completion.json', 'independent.json'):
        digest = sha256(members[name]).hexdigest()
        _require(outcome['receipt_sha256'][name] == digest, '0411 outcome receipt '+name)
        if name.startswith('run/'):
            _require(owner['outputs'][name[4:]] == digest, '0411 owner receipt '+name)
    _require(completion['result_sha256'] == audit['result_sha256'] == sha256(members['run/result.json']).hexdigest()
             and completion['audit_sha256'] == sha256(members['run/audit.json']).hexdigest(),
             '0411 campaign result/audit receipts')
    for key in ('input', 'plan'):
        _require(audit[key+'_sha256'] == result[key+'_sha256'] == sha256(members['run/'+key+'.json']).hexdigest(),
                 '0411 campaign '+key+' receipt')
    for key in ('bundle', 'selected', 'coast_baselines'):
        _require(_bytes(before[key]) == _bytes(data[key]), '0411 common '+key)
    old, current = (v['sources']['current_runtime_source_sha256'] for v in (before, data))
    _require(set(old) == set(current) and len(old) == 72
             and before['qualification']['runtime_source_sha256'] == old
             and all(old[key] == digest or Path(key).name in _COAST_CHANGES for key, digest in current.items()),
             '0411 exact runtime transition')
    for key in set(data['sources'])-{'current_runtime_source_sha256', 'qualified_numerical_extensions'}:
        _require(before['sources'][key] == data['sources'][key], '0411 unchanged provenance '+key)

    rows, refs, previous = [], [], None
    for i, kind in enumerate(('attempt', 'row', 'attempt', 'row', 'decision')):
        name = f'records/{i:012d}.json'
        raw = members['run/'+name]
        digest = sha256(raw).hexdigest()
        record = _json(raw)
        _require(record['schema'] == SCHEMA+'record-v1' and record['kind'] == kind
                 and record['sequence'] == i and record['previous_sha256'] == previous
                 and (not retained or i not in _COMMON_ENTRY_RECORD_PINS or digest == _COMMON_ENTRY_RECORD_PINS[i]),
                 '0411 literal common-entry journal')
        previous = digest
        refs.append({'path': name, 'sha256': digest})
        payload = record['payload']
        if kind == 'attempt':
            point = dict(id=i//2, index=i//2, role='coast', profile=_COAST_IDS[i//2])
            _require(payload == {'profile_id': point['profile'], 'repeat_index': 0, 'point': point},
                     '0411 designated coast attempt')
        elif kind == 'row':
            row = payload['row']
            _require(payload['error'] is None and payload['attempt'] == refs[i-1]
                     and row['outcome'] == 'completed' and row['thrust_enabled'] is False
                     and all(row[k] == v for k, v in point.items())
                     and row['actual_profile'] == point['profile']
                     and row['settings'] == profiles.get_profile(point['profile']).settings_for('coast')
                     and row['entry'] == data['coast_entry']
                     and row['environment_inventory'] == data['bundle']['inputs']['context']['environment'],
                     '0411 designated completed coast row')
            rows.append(row)
        else:
            _require(payload == {'time': zero_time}, '0411 exact native coepoch receipt')
    _require({name for name in members if name.startswith('run/records/')} == {'run/'+r['path'] for r in refs}
             and result['rows'] == refs[1:4:2] and result['decisions'] == refs[4:]
             and result['last_record_sha256'] == previous, '0411 complete row and decision inventory')
    baseline = data['coast_baselines'][_COAST_IDS[0]]
    _require(all(rows[0][key] == baseline[key] for key in ('end_si_hex', 'local_end_si_hex'))
             and rows[0]['step_trace']['terminal_epoch_tdb_s_hex'] == baseline['terminal_epoch_tdb_s_hex'],
             '0411 recorded exact T2 replay')
    return rows, old


def admit_cutoff_sources(request: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Authenticate the actual cutoff operands without invoking the native factory."""
    _require(request.get('method') == CUTOFF_METHOD, 'fixed-origin cutoff request identity')
    data, pins, t3 = _coast_sources(request)
    rows, old = _common_entry_history(data, pins)
    a = data['coast_entry']
    arc = t3['origin_ledger']['arcs'][1]
    incoming = [v.hex() for v in (*t3['boundary_states_si'][1], t3['boundary_masses_kg'][1])]
    exact = [Fraction(x)-Fraction(o) for x, o in zip(_coast_words(incoming[:3], 3),
                                                      _coast_words(a['origin_position_m_hex'], 3), strict=True)]
    local = [float(v) for v in exact]
    residual = [Fraction(v)-x for v, x in zip(local, exact, strict=True)]
    words = [v.hex() for v in local]
    _require(arc['initial_local_state_si_hex'] == [0.0.hex()]*3+incoming[3:]
             and arc['origin_position_m_hex'] == incoming[:3]
             and arc['initial_epoch_tdb_s_hex'] == a['initial_epoch_tdb_s_hex']
             and not any(residual) and any(exact)
             and [(v+o).hex() for v, o in zip(local, _coast_words(a['origin_position_m_hex'], 3), strict=True)] == incoming[:3],
             'fixed-origin cutoff exact rebasing and canonical round trip')
    if request['data_profile'] == 'retained':
        _require(words == _CUTOFF_POSITION and
                 (a['initial_epoch_tdb_s_hex'], a['scheduled_end_epoch_tdb_s_hex']) == _CUTOFF_SCHEDULE,
                 'literal ADR0412 switched words and schedule')
    data.update(cutoff_entries={_CUTOFF_ROLES[0]: a, _CUTOFF_ROLES[1]: {**a, 'initial_local_state_si_hex': words+incoming[3:]}},
                cutoff_translation={'exact_position_m_fraction': [str(v) for v in exact],
                                    'rounding_residual_m_fraction': [str(v) for v in residual],
                                    'canonical_state_si_hex': incoming},
                common_entry_rows=rows, common_entry_runtime_source_sha256=old)
    return data, pins


def _admit_coast(request: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    cutoff = request['method'] == CUTOFF_METHOD
    departure = request['method'] == DEPARTURE_METHOD
    static = admit_departure_sources if departure else admit_cutoff_sources if cutoff else admit_common_entry_sources
    data, pins = static(request)
    qpath = _reference(Path('/'), request['qualification'])
    pins[str(qpath)] = request['qualification']['sha256']
    qualification = _read(qpath)
    _qualification(qualification, qpath, pins)
    _require(qualification['method'] == request['method'] and qualification['origin_mode'] == ORIGIN_MODE,
             'qualified isolated coast method')
    if cutoff:
        old = data['common_entry_runtime_source_sha256']
        current = data['sources']['current_runtime_source_sha256']
        transition = {Path(p).name: digest for p, digest in current.items() if old[p] != digest}
        _require(qualification['common_entry_qualified_runtime_source_sha256'] == old
                 and qualification['source_transition_from_0411'] == transition,
                 'qualification exact 0411 runtime transition')
    if departure:
        old = data['cutoff_runtime_source_sha256']
        current = data['sources']['current_runtime_source_sha256']
        transition = {Path(p).name: digest for p, digest in current.items() if old[p] != digest}
        _require(qualification['cutoff_qualified_runtime_source_sha256'] == old
                 and qualification['source_transition_from_0413'] == transition,
                 'qualification exact 0413 runtime transition')
    if request['data_profile'] == 'synthetic-qualification':
        path = _reference(Path('/'), request['synthetic_factory'])
        pins[str(path)] = request['synthetic_factory']['sha256']
    sources = _source_inventory(request, data['bundle'],
        data['sources']['original_runtime_source_sha256'], qualification, pins)
    _require(_bytes(sources) == _bytes(data['sources']), 'common-entry qualification against archive/source joins')
    data['qualification'] = qualification
    return data, pins


def _validate_step_trace(row: dict[str, Any]) -> None:
    """Check accepted full-step telemetry independently of sampled-guard counts."""
    trace = row['accepted_step_trace']
    _require(type(trace) is dict and set(trace) == {'schema', 'arcs'}
             and trace['schema'] == 'ariadna-native-accepted-step-trace-v1'
             and type(trace['arcs']) is list and len(trace['arcs']) == 3,
             'complete native accepted-step trace')
    for i, (arc, record) in enumerate(zip(('departure-burn', 'coast', 'arrival-burn'), trace['arcs'])):
        _validate_trace_arc(record, arc, row['settings'][arc]['maximum_step_s'],
                            row['boundary_epochs_tdb_s'][i], row['boundary_epochs_tdb_s'][i+1])


def _validate_trace_arc(record: dict[str, Any], arc: str, maximum_step_s: float,
                        start_epoch: float, end_epoch: float) -> None:
    names = {'arc', 'initial_epoch_tdb_s_hex', 'terminal_epoch_tdb_s_hex', 'save_frequency_in_steps',
             'intervals_s_hex', 'interval_count', 'minimum_interval_s_hex', 'maximum_interval_s_hex',
             'native_start_error_s_hex', 'native_final_error_s_hex', 'native_span_s_hex'}
    _require(type(record) is dict and set(record) == names
             and type(record['intervals_s_hex']) is list, 'exact accepted-step arc schema')
    words = [*record['intervals_s_hex'], *(record[key] for key in names if key.endswith('_hex') and key != 'intervals_s_hex')]
    _require(all(type(value) is str and math.isfinite(float.fromhex(value))
                 and float.fromhex(value).hex() == value for value in words), 'canonical accepted-step words')
    intervals = [float.fromhex(value) for value in record['intervals_s_hex']]
    _require(record['arc'] == arc and record['save_frequency_in_steps'] == 1
             and type(record['save_frequency_in_steps']) is int
             and type(record['interval_count']) is int and record['interval_count'] == len(intervals) > 0
             and all(math.isfinite(v) and 0 < v <= maximum_step_s for v in intervals)
             and record['minimum_interval_s_hex'] == min(intervals).hex()
             and record['maximum_interval_s_hex'] == max(intervals).hex(), 'native accepted-step progression/ceiling')
    _require(record['initial_epoch_tdb_s_hex'] == start_epoch.hex()
             and record['terminal_epoch_tdb_s_hex'] == end_epoch.hex(),
             'native trace endpoint identity')
    errors = [float.fromhex(record[key]) for key in ('native_start_error_s_hex', 'native_final_error_s_hex')]
    span = float.fromhex(record['native_span_s_hex'])
    _require(all(math.isfinite(v) and abs(v) <= 1e-6 for v in errors)
             and math.isfinite(span) and span > 0
             and abs(span-(end_epoch-start_epoch)) <= 1e-6,
             'native trace coverage under unchanged time guard')

def _exact(first: dict[str, Any], second: dict[str, Any], *, epochs: bool = False) -> bool:
    keys = ['boundary_states_si', 'boundary_masses_kg', 'final_state_si', 'final_mass_kg']
    if epochs:
        keys += ['boundary_epochs_tdb_s', 'boundary_labels']
        if 'origin_ledger' in first or 'origin_ledger' in second:
            keys += ['origin_mode', 'origin_ledger']
    return _bytes({key: first[key] for key in keys}) == _bytes({key: second[key] for key in keys})


def differences(first: dict[str, Any], second: dict[str, Any]) -> list[dict[str, Any]]:
    """All-four boundary differences, with exact binary-rational gate comparisons."""
    result = []
    for index in range(4):
        delta = [Fraction(a)-Fraction(b) for a, b in zip(first['boundary_states_si'][index], second['boundary_states_si'][index])]
        squares = [sum((value*value for value in delta[part]), Fraction()) for part in (slice(0, 3), slice(3, 6))]
        mass = abs(Fraction(first['boundary_masses_kg'][index])-Fraction(second['boundary_masses_kg'][index]))
        result.append({'boundary_index': index, 'position_m': math.sqrt(float(squares[0])),
                       'velocity_m_s': math.sqrt(float(squares[1])), 'mass_kg': float(mass),
                       'position_squared_fraction': str(squares[0]),
                       'velocity_squared_fraction': str(squares[1]), 'mass_fraction': str(mass),
                       'passed': squares[0] <= Fraction(10)**2 and squares[1] <= Fraction(.0001)**2 and mass <= Fraction(1e-6)})
    return result


def contracting(previous: list[dict[str, Any]], current: list[dict[str, Any]]) -> bool:
    """Previously unresolved groups decrease; resolved groups stay within their gates."""
    keys = ('position_squared_fraction', 'velocity_squared_fraction', 'mass_fraction')
    gates = (Fraction(10)**2, Fraction(.0001)**2, Fraction(1e-6))
    return all((Fraction(new[key]) < Fraction(old[key]) if Fraction(old[key]) > gate
                else Fraction(new[key]) <= gate)
               for old, new in zip(previous, current) for key, gate in zip(keys, gates))


class _Journal:
    def __init__(self, directory: Path, state: dict[str, Any]) -> None:
        self.directory, self.state = directory, state
        (directory/'records').mkdir()

    def append(self, kind: str, payload: dict[str, Any]) -> dict[str, str]:
        index = self.state['records']
        path = self.directory/'records'/f'{index:012d}.json'
        ref = _write(path, {'schema': SCHEMA+'record-v1', 'sequence': index, 'kind': kind,
                            'previous_sha256': self.state['last_record_sha256'], 'payload': payload})
        ref['path'] = 'records/'+path.name
        self.state.update(records=index+1, last_record_sha256=ref['sha256'])
        return ref


def _validate_row(inputs: dict[str, Any], row: dict[str, Any], point: dict[str, Any]) -> None:
    from .research_native_closure import _validate_row as validate
    # Canonicalize T3 tuples losslessly at the native observation boundary.
    if point['profile'] == profiles.STEP_REFINEMENT_PROFILE_ID:
        row = _json(_bytes(row))
    # A validation view adds the explicit profile without mutating retained inputs.
    settings = profiles.get_profile(point['profile']).settings()
    validate({**inputs, 'settings': {point['profile']: settings}}, row, point)
    candidate = inputs['context']['candidate']
    controls = row['controls']
    expected = [candidate['departure_epoch_tdb_s'], candidate['departure_epoch_tdb_s']+controls[2],
                candidate['arrival_epoch_tdb_s']-controls[5], candidate['arrival_epoch_tdb_s']]
    _require(row['boundary_epochs_tdb_s'] == expected and all(a < b for a, b in zip(expected, expected[1:])),
             'exact boundary epochs and forward progress')
    _require(row['boundary_labels'] == ['departure-ignition', 'departure-cutoff', 'arrival-ignition', 'arrival-cutoff'],
             'unchanged four boundary labels')
    _require(type(row['checked_state_count']) is int and row['checked_state_count'] >= 4
             and type(row['check_coverage']) is str and 'No RK minor-stage or continuous-interval' in row['check_coverage']
             and row['progress'] == {'attempted_arcs': 3, 'completed_arcs': 3, 'continuous_safety_verified': False},
             'actual sampled state checks and budget-origin progress')
    if profiles.get_profile(point['profile']).origin_mode != 'ssb':
        _validate_origin(row)
    if point['profile'] == profiles.STEP_REFINEMENT_PROFILE_ID:
        _validate_step_trace(row)
    _require(row['checked_arc_count'] == 3 and row['environment_inventory'] == inputs['context']['environment']
             and row['event_coverage'] == {'checked_arc_count': 3, 'complete': True,
                 'coverage_interval_tdb_s': [expected[0], expected[-1]], 'source': 'existing-three-arc-composer'},
             'actual completed arc/coverage/environment inventory')



def _validate_origin(row: dict[str, Any]) -> None:
    ledger = row['origin_ledger']
    _require(row['origin_mode'] == ORIGIN_MODE and ledger['mode'] == ORIGIN_MODE
        and ledger['origin_rule'] == 'incoming-canonical-ssb-position-v1'
        and ledger['global_origin'] == 'SSB' and ledger['orientation'] == 'J2000'
        and len(ledger['arcs']) == 3, 'actual translated origin prescription')
    for i, arc in enumerate(ledger['arcs']):
        expected_keys = {'arc', 'origin_name', 'origin_position_m_hex', 'initial_epoch_tdb_s_hex',
            'initial_local_state_si_hex', 'terminal_local_state_si_hex', 'terminal_epoch_tdb_s_hex'}
        _require(set(arc) == expected_keys and arc['arc'] == ('departure-burn', 'coast', 'arrival-burn')[i]
            and arc['origin_name'] == f'AriadnaResearchOrigin{i}', 'deterministic complete origin entry')
        origin = [float.fromhex(v) for v in arc['origin_position_m_hex']]
        local = [float.fromhex(v) for v in arc['initial_local_state_si_hex']]
        terminal = [float.fromhex(v) for v in arc['terminal_local_state_si_hex']]
        incoming = row['boundary_states_si'][i]
        _require(len(origin) == 3 and len(local) == len(terminal) == 7
            and all(math.isfinite(v) for v in origin+local+terminal)
            and [v.hex() for v in origin] == [v.hex() for v in incoming[:3]]
            and [v.hex() for v in local] == [v.hex() for v in [0., 0., 0., *incoming[3:], row['boundary_masses_kg'][i]]]
            and arc['initial_epoch_tdb_s_hex'] == row['boundary_epochs_tdb_s'][i].hex(), 'exact incoming offset/local state/epoch')
        for key in ('origin_position_m_hex', 'initial_local_state_si_hex', 'terminal_local_state_si_hex'):
            _require(all(float.fromhex(word).hex() == word for word in arc[key]), 'canonical origin ledger words')
        _require(float.fromhex(arc['terminal_epoch_tdb_s_hex']).hex() == arc['terminal_epoch_tdb_s_hex'], 'canonical terminal epoch word')
        outgoing = [terminal[j]+origin[j] for j in range(3)]+terminal[3:6]
        _require([v.hex() for v in outgoing] == [v.hex() for v in row['boundary_states_si'][i+1]]
            and terminal[-1].hex() == row['boundary_masses_kg'][i+1].hex()
            and abs(float.fromhex(arc['terminal_epoch_tdb_s_hex'])-row['boundary_epochs_tdb_s'][i+1]) <= 1e-6,
            'actual terminal label and canonical position-only addback')


def _snapshot(value: Any) -> Any:
    if value is None or type(value) in (str, bool, int):
        return value
    if type(value) is float:
        return value if math.isfinite(value) else {'nonfinite': value.hex()}
    if type(value) in (list, tuple):
        return [_snapshot(item) for item in value]
    if type(value) is dict:
        return {str(key): _snapshot(item) for key, item in value.items()}
    return {'unsupported_type': type(value).__name__}


def _coast_words(words: Any, size: int) -> list[float]:
    _require(type(words) is list and len(words) == size and all(type(w) is str for w in words),
             'coast binary64 words')
    values = [float.fromhex(w) for w in words]
    _require(all(math.isfinite(v) and v.hex() == w for v, w in zip(values, words)),
             'coast exact finite binary64 words')
    return values


def _validate_coast_row(row: dict[str, Any], point: dict[str, Any], data: dict[str, Any],
                        endpoint: Any) -> None:
    from .research_propagation import _COVERAGE

    departure = 'departure_entry' in data
    arc = 'departure-burn' if departure else 'coast'
    entry = data['departure_entry'] if departure else (
        data['cutoff_entries'][point['role']] if 'cutoff_entries' in data else data['coast_entry'])
    settings = profiles.get_profile(point['profile']).settings_for(arc)
    _require(all(row[k] == v for k, v in point.items()) and row['actual_profile'] == point['profile']
             and row['outcome'] == 'completed' and _bytes(row['entry']) == _bytes(entry)
             and _bytes(row['settings']) == _bytes(settings) and row['thrust_enabled'] is departure
             and _bytes(row['environment_inventory']) == _bytes(data['bundle']['inputs']['context']['environment'])
             and all(type(row[k]) is int and row[k] == v for k, v in
                     [('attempted_arcs', 1), ('completed_arcs', 1), ('control_attempts', 0)]),
             'completed isolated coast identity/guards/progress')
    trace = row['step_trace']
    start = float.fromhex(entry['initial_epoch_tdb_s_hex'])
    end = float.fromhex(entry['scheduled_end_epoch_tdb_s_hex'])
    projection = _coast_words([trace['terminal_epoch_tdb_s_hex']], 1)[0]
    _validate_trace_arc(trace, arc, settings['maximum_step_s'], start, projection)
    _require(endpoint is not None and float(endpoint.to_float()).hex() == trace['terminal_epoch_tdb_s_hex']
             and float((endpoint-end).to_float()).hex() == trace['native_final_error_s_hex'],
             'coast native terminal Time key agrees with trace label and offset')
    _require(row['check_coverage'] == _COVERAGE and float.fromhex(trace['native_start_error_s_hex']) == 0.0
             and abs(projection-end) <= 1e-6 and abs(float.fromhex(trace['native_span_s_hex'])-(end-start)) <= 1e-6
             and type(row['checked_state_count']) is int
             and row['checked_state_count'] >= trace['interval_count']+2, 'coast exact start and sampled coverage')
    local, global_state = (_coast_words(row[k], 7) for k in ('local_end_si_hex', 'end_si_hex'))
    origin = _coast_words(entry['origin_position_m_hex'], 3)
    _require(row['end_si_hex'] == [v.hex() for v in [*(a+b for a, b in zip(local[:3], origin)), *local[3:]]]
             and (departure or global_state[6].hex() == entry['initial_local_state_si_hex'][6]),
             'isolated canonical add-back and coast constant mass')


def _validate_departure_history(row: dict[str, Any], keys: Any, entry: dict[str, Any]) -> None:
    history, trace = row['history'], row['step_trace']
    _require(type(keys) is tuple and len(keys) == len(history) == trace['interval_count']+1
             and all(a < b for a, b in zip(keys, keys[1:])), 'ordered powered native history coverage')
    _require(history[0]['local_si_hex'] == entry['initial_local_state_si_hex']
             and history[-1]['local_si_hex'] == row['local_end_si_hex']
             and all(float(key.to_float()).hex() == sample['epoch_tdb_s_hex']
                     for key, sample in zip(keys, history, strict=True)), 'powered history words bind to native keys')
    _require([float((b-a).to_float()).hex() for a, b in zip(keys, keys[1:])] == trace['intervals_s_hex'],
             'powered accepted intervals bind to native keys')
    start = type(keys[0])(float.fromhex(entry['initial_epoch_tdb_s_hex']))
    _require(history[0]['epoch_tdb_s_hex'] == entry['initial_epoch_tdb_s_hex']
             and keys[0] == start, 'powered exact native ignition')
    end = type(keys[-1])(float.fromhex(entry['scheduled_end_epoch_tdb_s_hex']))
    scheduled = row['scheduled_cutoff_time']
    _require(scheduled == native.compare_common_entry_times(end, keys[-1])
             and scheduled['delta_s_hex'] == trace['native_final_error_s_hex'], 'powered scheduled cutoff receipt')


def _collect_coasts(data: dict[str, Any], evaluate: Callable[..., Any],
                    state: dict[str, Any], journal: _Journal) -> None:
    frozen = _bytes(data)
    cutoff = 'cutoff_entries' in data
    departure = 'departure_entry' in data
    endpoints = []
    schedule = (list(zip(_DEPARTURE_ROLES, _COAST_IDS, strict=True)) if departure else
                [(role, profiles.STEP_REFINEMENT_PROFILE_ID) for role in _CUTOFF_ROLES] if cutoff else
                [('coast', profile) for profile in _COAST_IDS])
    scheduled_cutoffs = []
    for index, (role, profile) in enumerate(schedule):
        point = dict(id=index, index=index, role=role, profile=profile)
        if departure:
            point['controls_hex'] = list(data['selected']['row']['controls_hex'])
        attempt = journal.append('attempt', {'profile_id': profile, 'repeat_index': 0, 'point': point})
        row = {**point, 'outcome': 'attempted', 'control_attempts': 0, 'attempted_arcs': 0,
               'completed_arcs': 0, 'started_monotonic_s': time.monotonic()}
        state['counters']['evaluations_attempted'] += 1
        error = None
        try:
            endpoint = evaluate(row, DEADLINE)
            _require(_bytes(data) == frozen, 'common-entry immutable evaluated inputs')
            if departure:
                _validate_coast_row(row, point, data, endpoint[-1])
                _validate_departure_history(row, endpoint, data['departure_entry'])
                scheduled_cutoffs.append(row['scheduled_cutoff_time']['equal'])
            elif cutoff:
                native_start, native_end = endpoint
                _validate_coast_row(row, point, data, native_end)
                trace = row['step_trace']
                scheduled = float.fromhex(data['cutoff_entries'][role]['initial_epoch_tdb_s_hex'])
                _require(native_start is not None
                         and float(native_start.to_float()).hex() == trace['initial_epoch_tdb_s_hex']
                         and float((native_start-scheduled).to_float()).hex() == trace['native_start_error_s_hex'],
                         'cutoff native start key agrees exactly with entry and trace')
            else:
                _validate_coast_row(row, point, data, endpoint)
            endpoints.append(endpoint)
        except BaseException as exc:
            error = f'{type(exc).__name__}: {exc}'
            state['first_error'] = error
            raise
        finally:
            row['finished_monotonic_s'] = time.monotonic()
            row['elapsed_s'] = row['finished_monotonic_s']-row['started_monotonic_s']
            state['rows'].append(journal.append('row', {'attempt': attempt, 'row': _snapshot(row), 'error': error}))
            for key in ('control_attempts', 'attempted_arcs', 'completed_arcs'):
                value = row.get(key)
                state['counters'][key] = (state['counters'][key]+value
                                           if type(value) is int and value >= 0 else None)
        if cutoff and index == 0:
            control = data['common_entry_rows'][1]
            _require(all(row[k] == control[k] for k in ('end_si_hex', 'local_end_si_hex'))
                     and all(row['step_trace'][k] == control['step_trace'][k] for k in
                             ('initial_epoch_tdb_s_hex', 'terminal_epoch_tdb_s_hex',
                              'native_start_error_s_hex', 'native_final_error_s_hex')),
                     'fixed-origin cutoff control did not exactly replay C3')
        if departure and index == 0:
            baseline = data['departure_baselines'][profile]
            _require(scheduled_cutoffs[0]
                     and all(row[k] == baseline[k] for k in ('end_si_hex', 'local_end_si_hex'))
                     and row['step_trace']['terminal_epoch_tdb_s_hex'] == baseline['terminal_epoch_tdb_s_hex'],
                     'powered T2 control did not exactly replay archived cutoff at scheduled native time')
    if departure:
        comparison = native.compare_departure_times(*endpoints)
        equal = comparison['start']['equal'] and comparison['end']['equal'] and all(scheduled_cutoffs)
    elif cutoff:
        comparison = native.compare_cutoff_state_times(*endpoints)
        equal = comparison['start']['equal'] and comparison['end']['equal']
    else:
        comparison = native.compare_common_entry_times(*endpoints)
        equal = comparison['equal']
    state['decisions'].append(journal.append('decision', {'time': comparison}))
    complete = 'departure-compared' if departure else 'cutoff-compared' if cutoff else 'coast-compared'
    state['termination'] = complete if equal else 'epoch-mismatch'


def run(request_path: Path, directory: Path) -> int:
    """Cold CLI owner; retain complete/partial evidence and never retry a failed row."""
    _require(not directory.exists() and not directory.is_symlink(), 'fresh output directory')
    directory.mkdir(parents=True)
    stdout, stderr = [(directory/name).open('xb', buffering=0) for name in ('stdout.log', 'stderr.log')]
    os.dup2(stdout.fileno(), 1)
    os.dup2(stderr.fileno(), 2)
    started = time.monotonic()
    state: dict[str, Any] = {'schema': SCHEMA+'result-v1', 'method': METHOD, 'status': 'failed',
        'termination': 'failed', 'first_error': None, 'secondary_errors': [], 'qualification_only': True,
        'input_sha256': None, 'plan_sha256': None, 'records': 0, 'last_record_sha256': None,
        'rows': [], 'decisions': [], 'counters': {key: 0 for key in ('evaluations_attempted', 'control_attempts', 'attempted_arcs', 'completed_arcs')},
        'p0_parity': False, 'repeats_exact': {}, 'p3_qualified': False,
        'point_consistency_established': False, 'final_resources_verified': False,
        'frozen_before': None, 'frozen_after': None, 'checkout_unchanged': False,
        'origin_mode': 'ssb', 'ssb_comparisons': {},
        'started_monotonic_s': started, **{key: False for key in _GLOBAL}}
    journal = _Journal(directory, state)
    pins: dict[str, str] = {str(request_path): _pin(request_path)}
    before: dict[str, Any] | None = None
    verify: Callable[[float], None] | None = None
    frozen_inputs: bytes | None = None
    frozen_coast: bytes | None = None
    inputs: dict[str, Any] | None = None
    try:
        request = _read(request_path)
        _write(directory/'request.json', request)
        state.update(method=request.get('method', METHOD), origin_mode=request.get('origin_mode', 'ssb'))
        translated = _translated(request)
        before = _freeze(Path(request['repository']))
        state['frozen_before'] = _write(directory/'frozen-before.json', before)
        _require(request['data_profile'] == 'synthetic-qualification' or before['status'] == '', 'clean retained checkout')
        data, admitted_pins = admit(request)
        pins.update(admitted_pins)
        state['qualification_only'] = request['data_profile'] == 'synthetic-qualification'
        state['input_sha256'] = _write(directory/'input.json', data)['sha256']
        inputs = data['bundle']['inputs']
        frozen_inputs = _bytes(inputs)
        selected = data['selected']
        qualification = data['qualification']
        state['p3_qualified'] = qualification['p3_qualified']
        step = request.get('method') == STEP_METHOD
        cutoff = request.get('method') == CUTOFF_METHOD
        departure = request.get('method') == DEPARTURE_METHOD
        coast = cutoff or request.get('method') == COAST_METHOD
        isolated = coast or departure
        ids = ([] if isolated else [profiles.STEP_REFINEMENT_PROFILE_ID] if step else
               list(profiles.FIXED_ORIGIN_PROFILE_IDS if translated else profiles.EXPLICIT_PROFILE_IDS))
        plan = {'schema': SCHEMA+'plan-v1', 'method': state['method'], 'origin_mode': state['origin_mode'], 'profile_ids': qualification['qualified_profile_ids'],
            'settings': {profile_id: (profiles.get_profile(profile_id).settings_for('departure-burn' if departure else 'coast')
                if isolated else profiles.get_profile(profile_id).settings()) for profile_id in qualification['qualified_profile_ids']},
            **{key: selected['observation'][key] for key in ('q_hex', 'raw_z_hex', 'phase_hex', 'target_state_si')},
            'controls_hex': selected['row']['controls_hex'], 'p3_qualified': state['p3_qualified'],
            'deadline_adapter': {'value': DEADLINE, 'meaning': 'finite-platform-adapter-not-research-timeout'},
            'units': {'origin': 'SSB', 'orientation': 'J2000', 'time_scale': 'TDB seconds since J2000',
                      'position': 'm', 'velocity': 'm/s', 'mass': 'kg'}}
        if step:
            state.update(step_refinement_qualified=True, imported_work={
                'rows': 4, 'evaluations_attempted': 0, 'attempted_arcs': 0, 'completed_arcs': 0,
                'historical_evaluations': 4, 'historical_arcs': 12, 'source_evaluations': 6, 'source_arcs': 18})
            plan.update(step_refinement_qualified=True, baseline_profile_ids=list(profiles.FIXED_ORIGIN_PROFILE_IDS[1:]))
        if isolated:
            frozen_coast = _bytes(data)
            if departure:
                plan['departure_entry'] = data['departure_entry']
            elif cutoff:
                plan.update(cutoff_entries=data['cutoff_entries'], cutoff_translation=data['cutoff_translation'])
            else:
                plan['coast_entry'] = data['coast_entry']
        state['plan_sha256'] = _write(directory/'plan.json', plan)['sha256']
        _write(directory/'pinned-before.json', pins)
        factory_name = ('prepare_powered_departure' if departure else 'prepare_cutoff_state_coast' if cutoff else
                        'prepare_common_entry_coast' if coast else 'prepare_precision_trial')
        factory = getattr(native, factory_name)
        if state['qualification_only']:
            path = Path(request['synthetic_factory']['path'])
            spec = importlib.util.spec_from_file_location('_precision_qualification_factory', path)
            _require(spec is not None and spec.loader is not None, 'synthetic factory specification')
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            _require(getattr(module, 'qualification_only', None) is True, 'qualification-only injected evaluator')
            factory = getattr(module, factory_name)
        factory_options: dict[str, Any] = (
            {'entry': data['coast_entry'], 'engineering_source_sha256': qualification['engineering_source_sha256']}
            if coast else {'origin_mode': ORIGIN_MODE,
                'engineering_source_sha256': qualification['engineering_source_sha256']} if translated else {})
        if departure:
            del factory_options['origin_mode']
            factory_options.update(entry=data['departure_entry'], controls_hex=selected['row']['controls_hex'])
        if cutoff:
            del factory_options['entry']
            factory_options['entries'] = tuple(data['cutoff_entries'][role] for role in _CUTOFF_ROLES)
        evaluate, verify = factory(inputs, DEADLINE, numerical_source_sha256=qualification['numerical_source_sha256'], **factory_options)
        _require(callable(evaluate) and callable(verify), 'prepared evaluator/final verifier')
        if isolated:
            _require(frozen_coast == _bytes(data), 'common-entry immutable prepared inputs')
            _collect_coasts(data, evaluate, state, journal)
        collected: dict[str, list[dict[str, Any]]] = {}
        previous_d: list[dict[str, Any]] | None = None
        for profile_index, profile_id in enumerate(ids):
            if profile_index == 3 and not state['p3_qualified']:
                state['termination'] = 'qualified-floor'
                break
            collected[profile_id] = []
            for repeat_index in range(2 if translated or profile_index else 1):
                index = state['counters']['evaluations_attempted']
                point = {key: deepcopy(selected['row'][key]) for key in ('parameters', 'parameters_hex', 'controls', 'controls_hex')}
                point.update(id=index, index=index, role='precision', profile=profile_id, parent=selected['row']['id'],
                             axis=None, sign=None, phase_hex=selected['observation']['phase_hex'])
                attempt = journal.append('attempt', {'profile_id': profile_id, 'repeat_index': repeat_index, 'point': point})
                row = {**deepcopy(point), 'outcome': 'attempted', 'control_attempts': 0, 'attempted_arcs': 0,
                       'completed_arcs': 0, 'started_monotonic_s': time.monotonic()}
                state['counters']['evaluations_attempted'] += 1
                error = None
                try:
                    evaluate(row, DEADLINE)
                    _require(_bytes(inputs) == frozen_inputs, 'immutable evaluated inputs')
                    _validate_row(inputs, row, point)
                except BaseException as exc:
                    error = f'{type(exc).__name__}: {exc}'
                    state['first_error'] = state['first_error'] or error
                    raise
                finally:
                    row['finished_monotonic_s'] = time.monotonic()
                    row['elapsed_s'] = row['finished_monotonic_s']-row['started_monotonic_s']
                    ref = journal.append('row', {'attempt': attempt, 'row': _snapshot(row), 'error': error})
                    state['rows'].append(ref)
                    for key in ('control_attempts', 'attempted_arcs', 'completed_arcs'):
                        value = row.get(key)
                        if type(value) is not int or value < 0 or state['counters'][key] is None:
                            state['counters'][key] = None
                        else:
                            state['counters'][key] += value
                collected[profile_id].append(row)
            if step:
                state['repeats_exact'][profile_id] = _exact(*collected[profile_id], epochs=True)
                _require(state['repeats_exact'][profile_id], 'exact step-refinement state/mass/epoch/origin repeat')
                baseline = data['baseline_rows']
                t1, t2 = [baseline[key][0] for key in profiles.FIXED_ORIGIN_PROFILE_IDS[1:]]
                previous_d, current_d = differences(t1, t2), differences(t2, collected[profile_id][0])
                shrinks = contracting(previous_d, current_d)
                passed = shrinks and all(item['passed'] for item in current_d)
                stop = 'point-consistency' if passed else 'noncontraction' if not shrinks else 'qualified-floor'
                state['decisions'].append(journal.append('decision', {'pair_index': 2, 'd_k': current_d,
                    'previous_d_k': previous_d, 'contracting': shrinks, 'repeats_exact': True,
                    'passed': passed, 'stop_reason': stop}))
                state.update(termination=stop, point_consistency_established=passed)
                break
            if translated:
                state['ssb_comparisons'][profile_id] = differences(data['ssb_profiles'][profile_id], collected[profile_id][0])
                state['repeats_exact'][profile_id] = _exact(*collected[profile_id], epochs=True)
                _require(state['repeats_exact'][profile_id], 'exact translated profile state/mass/epoch/origin repeat')
                if profile_index == 0:
                    continue
            if profile_index == 0:
                _require(_exact(collected[profile_id][0], data['saved_p0'])
                         and collected[profile_id][0]['settings'] == data['saved_p0']['settings'], 'P0 literal saved tighter parity')
                state['p0_parity'] = True
                journal.append('parity', {'passed': True, 'row': state['rows'][-1]})
                continue
            state['repeats_exact'][profile_id] = _exact(*collected[profile_id], epochs=True)
            _require(state['repeats_exact'][profile_id], 'exact per-profile state/mass/epoch repeat')
            current_d = differences(collected[ids[profile_index-1]][0], collected[profile_id][0])
            if profile_index == 1:
                previous_d = current_d
                continue
            _require(previous_d is not None, 'previous precision differences')
            shrinks = contracting(previous_d, current_d)
            passed = shrinks and all(item['passed'] for item in current_d)
            stop = 'point-consistency' if passed else 'noncontraction' if not shrinks else 'qualified-floor' if profile_index == 3 or not state['p3_qualified'] else 'continue'
            decision = journal.append('decision', {'pair_index': profile_index-1, 'd_k': current_d,
                'previous_d_k': previous_d, 'contracting': shrinks, 'repeats_exact': True, 'passed': passed, 'stop_reason': stop})
            state['decisions'].append(decision)
            previous_d = current_d
            if stop != 'continue':
                state['termination'] = stop
                state['point_consistency_established'] = passed
                break
        state['status'] = 'completed'
    except BaseException as exc:
        state['first_error'] = state['first_error'] or f'{type(exc).__name__}: {exc}'
        state['termination'] = 'interrupted' if isinstance(exc, KeyboardInterrupt) else 'failed'
        journal.append('failure', {'error': state['first_error'], 'exception_type': type(exc).__name__})
        traceback.print_exc()
    finally:
        if verify is not None:
            try:
                verify(DEADLINE)
                state['final_resources_verified'] = True
            except BaseException as exc:
                error = f'{type(exc).__name__}: {exc}'
                state['first_error'] = state['first_error'] or error
                state['secondary_errors'].append(error)
                state['status'], state['termination'] = 'failed', 'failed'
                journal.append('failure', {'error': error, 'exception_type': type(exc).__name__})
                traceback.print_exc()
        try:
            _require(inputs is None or _bytes(inputs) == frozen_inputs, 'final immutable inputs')
            _require(frozen_coast is None or frozen_coast == _bytes(data), 'final immutable coast inputs')
            after_pins = {name: _pin(Path(name)) for name in pins}
            _write(directory/'pinned-after.json', after_pins)
            _require(after_pins == pins, 'unchanged protected bytes')
            if before is not None:
                after = _freeze(Path(request['repository']))
                state['frozen_after'] = _write(directory/'frozen-after.json', after)
                state['checkout_unchanged'] = after == before
                _require(state['checkout_unchanged'], 'frozen checkout/Git')
        except BaseException as exc:
            error = f'{type(exc).__name__}: {exc}'
            state['first_error'] = state['first_error'] or error
            state['secondary_errors'].append(error)
            state['status'], state['termination'] = 'failed', 'failed'
            journal.append('failure', {'error': error, 'exception_type': type(exc).__name__})
            traceback.print_exc()
        if state['first_error'] is not None:
            state['status'] = 'failed'
            state['point_consistency_established'] = False
        state['finished_monotonic_s'] = time.monotonic()
        state['elapsed_s'] = state['finished_monotonic_s']-started
        _write(directory/'result.json', state)
    checked = None
    error = state['first_error']
    try:
        from .research_precision_audit import audit
        checked = audit(directory)
        _write(directory/'audit.json', checked)
    except (ValueError, KeyError, TypeError, ArithmeticError, ImportError, OSError) as exc:
        error = error or f'{type(exc).__name__}: {exc}'
        traceback.print_exc()
    passed = state['status'] == 'completed' and checked is not None and checked['passed'] is True and checked['complete'] is True
    _write(directory/'completion.json', {'method': state['method'], 'origin_mode': state['origin_mode'], 'pid': os.getpid(), 'passed': passed,
        'first_error': error, 'result_sha256': _pin(directory/'result.json'),
        'audit_sha256': _pin(directory/'audit.json') if checked is not None else None,
        **{key: False for key in _GLOBAL}})
    return 0 if passed else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    return run(args.request.resolve(), args.output.resolve())


if __name__ == '__main__':
    raise SystemExit(main())

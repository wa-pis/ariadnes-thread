"""Cold E26 native targeting and independent audit under one bounded caller.

Only the solve phase loads a pinned evaluator factory. Admission and the offline
phase use saved JSON evidence; SI states are SSB/J2000, TDB seconds since J2000.
"""
from __future__ import annotations

import argparse
from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
from decimal import Decimal, localcontext
from hashlib import sha256
from fractions import Fraction
import importlib.metadata
import importlib.util
import os
import math
import json
from pathlib import Path, PurePosixPath
import signal
import sys
import time
from typing import Any
import zipfile

from . import research_sensitivity as sensitivity
from . import research_sensitivity_archive as archive
from . import research_sensitivity_cli as cli
from .research_sensitivity_lineage import _closed

MODULE = 'space_nav.research_native_closure_cli'
METHOD = 'native-trf-central-full-v1'
CONTINUATION_METHOD = 'native-trf-central-continuation-v1'
_PHASES = ('solve', 'audit')
_CAPS = {'solve': 1320., 'audit': 60., 'total': 1500.}
_FILES = {'solve': 'result.json', 'audit': 'audit.json'}
_ERRORS = (ValueError, TypeError, KeyError, ArithmeticError, OSError, ImportError,
           RuntimeError, zipfile.BadZipFile)


def _orbit_caps(method: str) -> dict[str, float]:
    """Return only a declared fixed orbit-method envelope, never a caller expansion."""
    if method in ('native-trf-lsmr-free-mars-phase-v1', 'native-trf-lsmr-locality-span-v1',
                  'native-trf-lsmr-epoch-span-v1'):
        return {'orbit-native': 1320., 'orbit-audit': 60., 'total': 1500.}
    if method == 'native-fixed-center-secant-locality-v1':
        return {'orbit-native': 7200., 'orbit-audit': 60., 'total': 7500.}
    raise ValueError('unknown fixed orbit supervision method')


def _deadline(start: float, duration: float) -> float:
    cap = start+duration
    if Fraction(cap)-Fraction(start) > Fraction(duration):
        cap = math.nextafter(cap, -math.inf)
    return cap


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError('E26 ' + label)


def _same(left: Any, right: Any, label: str) -> None:
    _require(cli._bytes(left) == cli._bytes(right), label + ' differs')


def _scipy_sources() -> dict[str, str]:
    distribution = importlib.metadata.distribution('scipy')
    _require(distribution.version == '1.17.1', 'pinned SciPy version required')
    names = ['scipy/optimize/_lsq/'+name for name in ('least_squares.py','trf.py','common.py')]
    names.append('scipy/optimize/_differentiable_functions.py')
    return {str(path.resolve()):cli._digest(path) for name in names
            for path in [Path(distribution.locate_file(name))]}


def _sources(request: dict[str, Any]) -> None:
    _same(request['source_sha256'], archive._sources(), 'current source inventory')
    scipy = _scipy_sources()
    if request['method'] == METHOD and len(request['scipy_source_sha256']) == 3:
        scipy = {name:pin for name,pin in scipy.items() if Path(name).name != '_differentiable_functions.py'}
    _same(request['scipy_source_sha256'], scipy, 'installed SciPy source inventory')
    factory = request['native_factory']
    _same(cli._digest(Path(factory['path'])), factory['sha256'], 'native factory pin')


def _request(path: Path, *, verify_sources: bool = True) -> dict[str, Any]:
    value = cli._read(path)
    _require(set(value) == {'schema', 'method', 'capsules', 'native_factory', 'source_sha256',
                           'scipy_source_sha256', 'output', 'start_s', 'deadline_s'}
             and value['schema'] == 'ariadna-e26-request-v1' and value['method'] in (METHOD,CONTINUATION_METHOD),
             'request schema/method')
    _require(type(value['capsules']) is dict and set(value['capsules']) == {'original', 'seed'},
             'two capsule roles required')
    for role, record in [*value['capsules'].items(), ('native factory', value['native_factory'])]:
        _require(type(record) is dict and set(record) == {'path', 'sha256'}
                 and type(record['path']) is str and Path(record['path']).is_absolute()
                 and str(Path(record['path']).resolve()) == record['path']
                 and type(record['sha256']) is str and len(record['sha256']) == 64
                 and all(c in '0123456789abcdef' for c in record['sha256']), role + ' identity')
    _require(type(value['output']) is str and Path(value['output']).is_absolute()
             and str(Path(value['output']).resolve()) == value['output'], 'canonical output required')
    start, deadline = (sensitivity.number(value[key], key) for key in ('start_s', 'deadline_s'))
    _require(0 <= start <= time.monotonic() < deadline and 0 < deadline-start <= 1500,
             'original campaign clock')
    if verify_sources:
        _sources(value)
    return value


def _seed(root: zipfile.Path, request: dict[str, Any], inputs: dict[str, Any], *,
          original_raw_sha256: str | None = None) -> tuple[dict[str, Any], dict[str, str]]:
    if request['method'] == CONTINUATION_METHOD:
        _require(original_raw_sha256 is not None, 'authenticated original raw pin required')
        return _continuation_seed(root,request,inputs,str(original_raw_sha256))
    directory = root/'episode/episode/'
    _require(not (directory/'episode-veto.json').exists()
             and all(not (directory/f'{phase}-veto.json').exists() for phase in (
                 'construct', 'proposal-audit', 'native', 'result-audit')), 'vetoed seed evidence')
    old = cli._read(root/'episode/request.json')
    manifest = cli._read(root/'evidence-manifest.json')
    _require(old['schema'] == 'ariadna-e24-request-v1'
             and old['generation_method'] == 'central-slsqp-interior-two-block-v1', 'seed method identity')
    original_pin = request['capsules']['original']['sha256']
    _same(old['capsules']['original']['sha256'], original_pin, 'seed original capsule')
    _same(manifest['input_capsule_sha256'], {key: record['sha256'] for key, record in old['capsules'].items()},
          'seed manifest input capsules')
    request_pin = cli._digest(root/'episode/request.json')
    proposal, result, checked, proposed = [cli._read(directory/name) for name in (
        'proposal.json', 'result.json', 'result-audit.json', 'proposal-audit.json')]
    _require(proposal['schema'] == 'ariadna-e24-proposal-v1' and proposal['status'] == 'ready'
             and proposal['first_error'] is None
             and proposal['generation_method'] == old['generation_method']
             and result['schema'] == 'ariadna-e24-trial-result-v1' and result['status'] == 'completed'
             and result['first_error'] is None and result['profile'] == 'nominal'
             and result['final_resources_verified'] is True
             and proposed['schema'] == 'ariadna-e24-proposal-audit-v1'
             and proposed['status'] == 'passed-proposal-evidence-only' and proposed['passed'] is True
             and checked['schema'] == 'ariadna-e24-result-audit-v1'
             and checked['status'] == 'passed-prospective-evidence-only' and checked['passed'] is True
             and checked['progress_passed'] is True, 'completed audited E25 seed required')
    _same(result['proposal'], proposal, 'embedded seed proposal')
    _same(result['proposal_sha256'], cli._digest(directory/'proposal.json'), 'seed raw proposal pin')
    _same(checked['proposal_sha256'], cli._digest(directory/'proposal.json'), 'seed audited proposal pin')
    _same(checked['result_sha256'], cli._digest(directory/'result.json'), 'seed audited result pin')
    _same(proposal['context'], inputs['context'], 'seed proposal context')
    _same(result['context'], inputs['context'], 'seed native context')
    _same(result['input_provenance'], inputs['provenance'], 'seed original input provenance')
    _same(result['expected_integrator_settings'], inputs['settings']['nominal'], 'seed nominal settings')
    _same(proposal['model']['x0_hex'], inputs['model']['x0_hex'], 'seed original center')
    _same(proposal['provenance']['response']['original']['sha256'], original_pin, 'seed response original join')
    _same(proposal['provenance']['e23'], result['e23_provenance'], 'seed E23 provenance join')
    native = inputs.get('native', {})
    for key, expected in (
        ('source_sha256', native.get('prior', {}).get('source_sha256', {})),
        ('resource_sha256', native.get('preflight', {}).get('resource_sha256', {})),
        ('conda_record_sha256', native.get('preflight', {}).get('conda_record_sha256', {})),
    ):
        _same(result[key], expected, 'seed original ' + key)
    _require(len(result['rows']) == 3 and len(result['plan']) == 3, 'three seed rows required')
    for key, expected in (('objective_evaluations', 3), ('control_attempts', 3),
                          ('attempted_arcs', 9), ('completed_arcs', 9)):
        _require(type(result[key]) is int and result[key] == expected, 'seed counters')
    for row, point in zip(result['rows'], result['plan']):
        sensitivity._validate_row(inputs, row, point)
    first, seed, last = result['rows']
    _same([row['role'] for row in result['rows']], ['baseline-first', 'candidate', 'baseline-last'], 'seed row order')
    for key in ('parameters_hex', 'controls_hex'):
        _same(seed[key], proposal['candidate'][key], 'delivered seed ' + key)
    sensitivity._check_replay(last, first)
    sensitivity._check_replay(last, inputs['nominal_baseline'])
    end, claim = [cli._read(directory/name) for name in ('episode-completion.json', 'episode-claim.json')]
    _require(end['schema'] == 'ariadna-e24-episode-v1' and end['passed'] is True and end['first_error'] is None
             and end['request_sha256'] == request_pin
             and old['start_s'] <= end['start_s'] <= end['finished_s'] < end['deadline_s'] == old['deadline_s']
             and end['deadline_s']-old['start_s'] <= 420, 'seed episode receipt')
    _same(end['source_sha256'], old['source_sha256'], 'seed final source join')
    _same(claim, {'schema': 'ariadna-e24-episode-claim-v1', 'request_sha256': request_pin,
                  'output': old['output'], 'start_s': end['start_s'], 'deadline_s': end['deadline_s']}, 'seed episode claim')
    parents = []
    for phase, filename, limit in (('construct', 'proposal.json', 60), ('proposal-audit', 'proposal-audit.json', 60),
                                    ('native', 'result.json', 180), ('result-audit', 'result-audit.json', 60)):
        receipt, parent, child = [cli._read(directory/f'{phase}-{name}.json') for name in ('completion', 'parent', 'claim')]
        _require(receipt['schema'] == 'ariadna-e24-phase-v1' and receipt['phase'] == phase
                 and receipt['passed'] is True and receipt['first_error'] is None
                 and receipt['request_sha256'] == request_pin
                 and end['start_s'] <= parent['start_s'] <= receipt['start_s'] <= receipt['finished_s']
                 <= parent['finished_s'] < parent['deadline_s'] <= old['deadline_s']
                 and receipt['finished_s'] < receipt['deadline_s'] <= old['deadline_s']
                 and 0 < receipt['deadline_s']-receipt['start_s'] <= limit
                 and type(parent['process']['exit_code']) is int and parent['process']['exit_code'] == 0
                 and parent['completion_sha256'] == cli._digest(directory/f'{phase}-completion.json')
                 and parent['report_sha256'] == receipt['report_sha256'] == cli._digest(directory/filename),
                 'seed successful phase/parent')
        _same(child, {'schema': 'ariadna-e24-claim-v1', 'phase': phase, 'request_sha256': request_pin,
                      'start_s': receipt['start_s'], 'deadline_s': receipt['deadline_s']}, 'seed phase claim')
        _same(receipt['source_sha256'], old['source_sha256'], 'seed phase sources')
        _same(cli._read(directory/f'{phase}.stdout.log'), receipt, 'seed actual stdout')
        parents.append(parent)
    _same(end['phases'], parents, 'seed terminal parent joins')
    caller, finalized = [cli._read(root/'episode'/name) for name in ('caller-return.json', 'caller-finalized.json')]
    observation = cli._read(root/'launcher/process-observation.json')
    _same(cli._read(root/'launcher/stdout.log'), caller, 'seed caller stdout')
    _require(caller['schema'] == 'ariadna-e25-caller-v1' and caller['passed'] is True
             and caller['first_error'] is None and caller['source_and_inputs_unchanged'] is True
             and caller['within_external_limit'] is True and caller['request_sha256'] == request_pin
             and caller['episode_sha256'] == cli._digest(directory/'episode-completion.json')
             and finalized['schema'] == 'ariadna-e25-finalized-v1' and finalized['passed'] is True
             and finalized['within_external_limit'] is True
             and finalized['start_s'] == caller['start_s'] == old['start_s']
             and end['finished_s'] <= caller['returned_s'] <= finalized['finished_s'] < old['deadline_s']
             and caller['elapsed_s'] == caller['returned_s']-caller['start_s']
             and finalized['elapsed_s'] == finalized['finished_s']-finalized['start_s']
             and finalized['caller_return_sha256'] == cli._digest(root/'episode/caller-return.json')
             and observation['schema'] == 'ariadna-e25-external-process-observation-v1'
             and type(observation['observed_exit_code']) is int and observation['observed_exit_code'] == 0
             and observation['stdout_matches_caller_return'] is True, 'seed caller finalization')
    review = cli._read(root/'review/saved-review.json')
    _require(review['schema'] == 'ariadna-e25-saved-review-v1' and review['status'] == 'consistent-complete-evidence'
             and review['first_error'] is None and review['originals_unchanged'] is True
             and review['episode_passed'] is True and review['generation_method'] == old['generation_method'],
             'independent seed saved review')
    for name, pin in review['original_sha256'].items():
        _same(cli._digest(root/'episode'/name), pin, 'independent seed original pin')
    return deepcopy(seed), {
        'seed_request_sha256': request_pin, 'seed_proposal_sha256': cli._digest(directory/'proposal.json'),
        'seed_result_sha256': cli._digest(directory/'result.json'),
        'seed_audit_sha256': cli._digest(directory/'result-audit.json'),
        'seed_episode_sha256': cli._digest(directory/'episode-completion.json'),
        'seed_caller_return_sha256': cli._digest(root/'episode/caller-return.json'),
        'seed_caller_finalized_sha256': cli._digest(root/'episode/caller-finalized.json'),
    }


def _continuation_seed(root: zipfile.Path, request: dict[str, Any], inputs: dict[str, Any],
                       original_raw_sha256: str) -> tuple[dict[str, Any], dict[str, str]]:
    from .research_native_closure_audit import _row
    directory = root/'episode/episode/'
    _require(not (directory/'episode-veto.json').exists()
             and all(not (directory/f'{phase}-veto.json').exists() for phase in _PHASES),
             'vetoed continuation evidence')
    old = cli._read(root/'episode/request.json')
    manifest = cli._read(root/'evidence-manifest.json')
    _require(old['schema'] == 'ariadna-e26-request-v1' and old['method'] == METHOD,
             'original E26 method required')
    _same(old['capsules']['original']['sha256'], request['capsules']['original']['sha256'],
          'continuation original capsule')
    _same(manifest['input_capsule_sha256'], {key:record['sha256'] for key,record in old['capsules'].items()},
          'continuation manifest inputs')
    raw, checked = [cli._read(directory/name) for name in ('result.json', 'audit.json')]
    _require(raw['schema'] == 'ariadna-e26-native-result-v1' and raw['method'] == METHOD
             and raw['status'] == 'partial-failed' and raw['first_error'] == 'ValueError: E26 twenty central batches'
             and raw['termination'] == 'failed' and raw['optimizer'] is None and raw['selected_row_id'] is None
             and raw['final_resources_verified'] is False and raw['closure_candidate'] is False,
             'exact partial central-cap outcome required')
    for key, expected in (('solver_calls',1), ('objective_requests',24), ('native_evaluations',265),
                          ('control_attempts',265), ('attempted_arcs',795), ('completed_arcs',795)):
        _require(type(raw[key]) is int and raw[key] == expected, 'continuation historical counts')
    _same(raw['verification'], {key:None for key in (
        'returned_repeat_id', 'center_last_id', 'seed_last_id', 'returned_tighter_id')},
        'no historical selection or confirmation')
    _same([raw[key] for key in ('nominal_closure','tighter_closure','numerical_agreement')], [None]*3,
          'no historical endpoint confirmation')
    _same(raw['context'], inputs['context'], 'continuation original context')
    _same(raw['provenance']['original_capsule_sha256'], request['capsules']['original']['sha256'],
          'continuation provenance original')
    _same(raw['provenance']['original_raw_sha256'], original_raw_sha256, 'continuation original raw')
    _same(raw['provenance']['seed_capsule_sha256'], old['capsules']['seed']['sha256'], 'historical E25 capsule')
    _same(raw['solver_settings'], {'method':'trf','tr_solver':'exact','loss':'linear',
          'x_scale':[.25,.25,.1,.25,.25,.1],'ftol':1e-8,'xtol':1e-8,'gtol':1e-8,'max_nfev':40},
          'historical solver settings')
    native = inputs.get('native', {})
    for key, expected in (('source_sha256',native.get('prior', {}).get('source_sha256', {})),
                          ('resource_sha256',native.get('preflight', {}).get('resource_sha256', {})),
                          ('conda_record_sha256',native.get('preflight', {}).get('conda_record_sha256', {}))):
        _same(raw[key], expected, 'continuation original '+key)
    rows = raw['rows']
    _require(len(rows) == 265 and len(raw['jacobians']) == 20 and len(raw['callbacks']) == 19,
             'complete continuation observation volume')
    for index,row in enumerate(rows):
        _require(type(row['id']) is int and row['id'] == row['index'] == index
                 and row['profile'] == 'nominal'
                 and row['role'] in ('seed-first','objective','probe'), 'historical row order/profile')
        _same(sensitivity.words(sensitivity.controls(sensitivity.decode(row['parameters_hex']), inputs['maximum_burn_s'])),
              row['controls_hex'], 'historical mapped control words')
        with localcontext() as precision:
            precision.prec = 90
            _require(_row(row, inputs, Decimal.from_float(raw['collection_started_monotonic_s']),
                          Decimal.from_float(raw['collection_finished_monotonic_s'])),
                     'independently complete historical row')
        _require(all(mass > inputs['dry_mass_kg'] for mass in row['boundary_masses_kg']),
                 'historical strict boundary dry-mass floor')
    for index,batch in enumerate(raw['jacobians']):
        _require(batch['id'] == index and batch['status'] == 'completed' and batch['first_error'] is None
                 and len(batch['probe_ids']) == 12, 'twenty completed central batches')
        center = rows[batch['center_id']]
        _require(center['role'] == 'objective', 'historical nonprobe center')
        for row_id,point in zip(batch['probe_ids'], batch['probe_plan']):
            _require(rows[row_id]['role'] == 'probe' and rows[row_id]['parent'] == center['id'],
                     'historical probe provenance')
            for key in ('parameters_hex','controls_hex','axis','sign'):
                _same(rows[row_id][key], point[key], 'historical probe '+key)
    callback = raw['callbacks'][-1]
    _require(callback['index'] == 18 and callback['row_id'] == 251 and callback['closed'] is False
             and callback['stop_requested'] is False, 'exact final callback251 required')
    seed = rows[251]
    _require(seed['role'] == 'objective' and seed['profile'] == 'nominal', 'callback is completed nonprobe')
    _same(callback['parameters_hex'], seed['parameters_hex'], 'callback251 row words')
    _require(raw['jacobians'][-1]['center_id'] == 251
             and raw['jacobians'][-1]['probe_ids'] == list(range(252,264)), 'completed callback251 central batch')
    _require(checked['schema'] == 'ariadna-e26-native-closure-audit-v1'
             and checked['status'] == 'passed-partial-evidence-only' and checked['passed'] is True
             and checked['completion_status'] == 'partial-failed' and checked['rows_checked'] == 265
             and checked['native_evaluations'] == 265 and checked['jacobians_checked'] == 20
             and checked['timing_passed'] is True and checked['seed_replay_passed'] is True
             and checked['confirmed_closure'] is False, 'passed partial evidence audit required')
    _same(checked['result_sha256'], cli._digest(directory/'result.json'), 'historical audited result pin')
    _same(checked['bundle_sha256'], raw['bundle_sha256'], 'historical audited bundle pin')
    for record in (raw,checked):
        _require(all(record[key] is False for key in (
            'scientific_acceptance','model_adopted','continuous_safety_verified')), 'historical research-only evidence')
    request_pin = cli._digest(root/'episode/request.json')
    preflight = cli._read(root/'episode/preflight.json')
    _require(preflight['schema'] == 'ariadna-e26-preflight-v1' and preflight['status'] == 'passed'
             and preflight['source_and_inputs_unchanged'] is True and preflight['no_new_scientific_work'] is True,
             'historical source/input preflight')
    _same(preflight['request_sha256'], request_pin, 'historical preflight request pin')
    _same(preflight['provenance'], raw['provenance'], 'historical preflight provenance')
    _same(preflight['native_factory_sha256'], old['native_factory']['sha256'], 'historical preflight factory pin')
    end,claim = [cli._read(directory/name) for name in ('episode-completion.json','episode-claim.json')]
    _require(end['schema'] == 'ariadna-e26-episode-v1' and end['status'] == 'failed' and end['passed'] is False
             and raw['first_error'] in end['first_error'] and end['request_sha256'] == request_pin
             and old['start_s'] <= end['start_s'] <= end['finished_s'] < end['deadline_s'] == old['deadline_s']
             and 0 < old['deadline_s']-old['start_s'] <= 1500, 'retained failed E26 episode')
    _same(end['source_sha256'], old['source_sha256'], 'historical episode sources')
    _same(claim, {'schema':'ariadna-e26-episode-claim-v1','request_sha256':request_pin,
          'output':old['output'],'start_s':end['start_s'],'deadline_s':end['deadline_s']}, 'historical episode claim')
    parents = []
    for phase,filename in (('solve','result.json'),('audit','audit.json')):
        receipt,parent,child = [cli._read(directory/f'{phase}-{name}.json') for name in ('completion','parent','claim')]
        _require(receipt['schema'] == 'ariadna-e26-phase-v1' and receipt['phase'] == phase
                 and receipt['passed'] is True and receipt['first_error'] is None
                 and receipt['request_sha256'] == request_pin
                 and end['start_s'] <= parent['start_s'] <= receipt['start_s'] <= receipt['finished_s']
                 <= parent['finished_s'] < parent['deadline_s'] <= old['deadline_s']
                 and receipt['finished_s'] < receipt['deadline_s'] <= old['deadline_s']
                 and 0 < receipt['deadline_s']-receipt['start_s'] <= _CAPS[phase]
                 and type(parent['process']['exit_code']) is int and parent['process']['exit_code'] == 0
                 and parent['completion_sha256'] == cli._digest(directory/f'{phase}-completion.json')
                 and parent['report_sha256'] == receipt['report_sha256'] == cli._digest(directory/filename),
                 'historical successful phase artifact, failed episode')
        if phase == 'solve':
            _require(receipt['start_s'] <= raw['started_monotonic_s'] <= raw['finished_monotonic_s']
                     <= receipt['finished_s'], 'historical raw within solve child clock')
        _same(child, {'schema':'ariadna-e26-claim-v1','phase':phase,'request_sha256':request_pin,
              'start_s':receipt['start_s'],'deadline_s':receipt['deadline_s']}, 'historical phase claim')
        _same(receipt['source_sha256'], old['source_sha256'], 'historical phase sources')
        _same(receipt['episode_deadline_s'], old['deadline_s'], 'historical original deadline')
        _same(cli._read(directory/f'{phase}.stdout.log'), receipt, 'historical actual stdout')
        parents.append(parent)
    _same(end['phases'], parents, 'historical terminal parents')
    _require(parents[0]['finished_s'] <= parents[1]['start_s']
             and parents[1]['finished_s'] <= end['finished_s'], 'historical causal phase and episode order')
    _same(cli._read(root/'episode/launcher.stdout.log'), end, 'historical actual episode stdout')
    caller,final = [cli._read(root/'episode'/name) for name in ('caller-return.json','caller-finalized.json')]
    observation = cli._read(root/'launcher/process-observation.json')
    _require(caller['schema'] == 'ariadna-e26-caller-v1' and caller['passed'] is False
             and type(caller['process']['exit_code']) is int and caller['process']['exit_code'] == 2
             and caller['actual_stdout_matches_episode'] is True and caller['source_and_inputs_unchanged'] is True
             and caller['within_external_limit'] is True and caller['within_user_window'] is True
             and final['schema'] == 'ariadna-e26-finalized-v1' and final['passed'] is False
             and final['within_external_limit'] is True and final['within_user_window'] is True
             and final['start_s'] == caller['start_s'] == old['start_s']
             and end['finished_s'] <= caller['returned_s'] <= final['finished_s'] < old['deadline_s']
             and caller['elapsed_s'] == caller['returned_s']-caller['start_s']
             and final['elapsed_s'] == final['finished_s']-final['start_s'], 'retained negative caller finalization')
    _same(caller['episode'], end, 'historical embedded episode')
    _same(caller['request_sha256'], request_pin, 'historical caller request pin')
    _same(caller['episode_sha256'], cli._digest(directory/'episode-completion.json'), 'historical caller episode pin')
    _same(final['caller_return_sha256'], cli._digest(root/'episode/caller-return.json'), 'historical caller final pin')
    _same(cli._read(root/'launcher/caller.stdout.log'), caller, 'historical actual caller stdout')
    _require(observation['schema'] == 'ariadna-e26-external-process-observation-v1'
             and type(observation['observed_exit_code']) is int and observation['observed_exit_code'] == 2
             and observation['started_s'] <= observation['finished_s']
             and observation['elapsed_s'] == observation['finished_s']-observation['started_s'],
             'historical actual negative outer exit')
    for key,name in (('stdout_sha256','caller.stdout.log'),('stderr_sha256','caller.stderr.log')):
        _same(observation[key], cli._digest(root/'launcher'/name), 'historical outer stream pin')
    review = cli._read(root/'review/saved-review.json')
    _require(review['schema'] == 'ariadna-e26-saved-review-v1' and review['status'] == 'consistent-partial-evidence'
             and review['first_error'] is None and review['originals_unchanged'] is True
             and review['source_and_inputs_unchanged'] is True and review['episode_passed'] is False
             and review['complete_external_success'] is False and review['confirmed_closure'] is False,
             'independent partial saved review')
    _same(review['request_sha256'], request_pin, 'saved review request pin')
    _same(review['result_sha256'], cli._digest(directory/'result.json'), 'saved review raw pin')
    _same(review['audit_sha256'], cli._digest(directory/'audit.json'), 'saved review audit pin')
    _same(review['bundle_sha256'], raw['bundle_sha256'], 'saved review bundle pin')
    _same(review['review_source_sha256'], cli._digest(root/'review/saved-review.py'), 'saved reviewer source pin')
    _same(review['preflight_sha256'], cli._digest(root/'episode/preflight.json'), 'saved review preflight pin')
    for suffix,name in (('-caller.stdout.log','caller.stdout.log'), ('-caller.stderr.log','caller.stderr.log'),
                        ('-process-observation.json','process-observation.json')):
        matches = [pin for path,pin in review['outer_original_sha256'].items() if path.endswith(suffix)]
        _require(len(matches) == 1, 'saved review outer stream identity')
        _same(matches[0], cli._digest(root/'launcher'/name), 'saved review outer stream pin')
    for name,pin in review['original_sha256'].items():
        _same(cli._digest(root/'episode'/name), pin, 'saved review original member')
    return deepcopy(seed), {
        'seed_request_sha256':request_pin,'seed_result_sha256':cli._digest(directory/'result.json'),
        'seed_audit_sha256':cli._digest(directory/'audit.json'),
        'seed_episode_sha256':cli._digest(directory/'episode-completion.json'),
        'seed_caller_return_sha256':cli._digest(root/'episode/caller-return.json'),
        'seed_caller_finalized_sha256':cli._digest(root/'episode/caller-finalized.json'),
        'seed_review_sha256':cli._digest(root/'review/saved-review.json'),
        'continuation_callback_sha256':sha256(cli._bytes(callback)).hexdigest(),
        'continuation_row_sha256':sha256(cli._bytes(seed)).hexdigest(),
    }


def load_bundle(request_path: Path) -> dict[str, Any]:
    """Authenticate original inputs and the method-specific saved seed without old code execution."""
    request = _request(request_path)
    original, seed = request['capsules']['original'], request['capsules']['seed']
    raw, proof = archive._admit_archive(Path(original['path']), original['sha256'])
    inputs = raw['inputs']
    sensitivity._validate_inputs(inputs)
    schema = ('ariadna-e26-closed-native-evidence-v1' if request['method'] == CONTINUATION_METHOD
              else 'ariadna-e25-closed-trial-evidence-v1')
    with _closed(Path(seed['path']), seed['sha256'], schema) as stream:
        command, seed_proof = _seed(zipfile.Path(stream), request, inputs, original_raw_sha256=proof['raw_sha256'])
    result = {'schema': 'ariadna-e26-input-v1', 'inputs': deepcopy(inputs), 'seed': command,
              'provenance': {'original_capsule_sha256': original['sha256'], 'seed_capsule_sha256': seed['sha256'],
                             'original_raw_sha256': proof['raw_sha256'], **seed_proof}}
    if request['method'] == CONTINUATION_METHOD:
        result['method'] = CONTINUATION_METHOD
    _sources(request)
    cli._check(request['deadline_s'])
    return result


def _snapshot(path: Path, value: dict[str, Any]) -> None:
    pending = path.with_suffix('.pending')
    cli._write(pending, value)
    try:
        os.link(pending, path)
    finally:
        pending.unlink()


def _factory(request: dict[str, Any]) -> Any:
    record = request['native_factory']
    path = Path(record['path'])
    _same(cli._digest(path), record['sha256'], 'factory before import')
    if path == Path(__file__).with_name('research_sensitivity_native.py').resolve():
        from .research_sensitivity_native import prepare_trial
        return prepare_trial
    spec = importlib.util.spec_from_file_location('_e26_admitted_factory', path)
    _require(spec is not None and spec.loader is not None, 'factory import specification')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _same(cli._digest(path), record['sha256'], 'factory after import')
    return module.prepare_trial


def _previous(request: dict[str, Any], pin: str, output: Path, now: float, *, affine: bool = False) -> None:
    phase = 'affine-solve' if affine else 'solve'
    schema = 'ariadna-e28' if affine else 'ariadna-e26'
    filename = 'affine-result.json' if affine else 'result.json'
    cap = _AFFINE_CAPS[phase] if affine else _CAPS[phase]
    receipt, claim, parent = [cli._read(output/name) for name in (
        f'{phase}-completion.json', f'{phase}-claim.json', f'{phase}-parent.json')]
    _require(receipt['schema'] == schema+'-phase-v1' and receipt['phase'] == phase
             and receipt['passed'] is True and receipt['first_error'] is None
             and receipt['request_sha256'] == pin
             and request['start_s'] <= parent['start_s'] <= receipt['start_s'] <= receipt['finished_s']
             <= parent['finished_s'] < parent['deadline_s'] <= request['deadline_s']
             and receipt['finished_s'] < receipt['deadline_s'] <= request['deadline_s']
             and receipt['deadline_s']-receipt['start_s'] <= cap
             and parent['finished_s'] <= now
             and type(parent['process']['exit_code']) is int and parent['process']['exit_code'] == 0
             and parent['completion_sha256'] == cli._digest(output/f'{phase}-completion.json')
             and parent['report_sha256'] == receipt['report_sha256'] == cli._digest(output/filename)
             and not (output/f'{phase}-veto.json').exists() and not (output/'episode-veto.json').exists(),
             'successful solve process required before audit')
    _same(claim, {'schema': schema+'-claim-v1', 'phase': phase, 'request_sha256': pin,
                  'start_s': receipt['start_s'], 'deadline_s': receipt['deadline_s']}, 'solve claim join')
    _same(receipt['source_sha256'], request['source_sha256'], 'solve source join')
    _same(cli._read(output/f'{phase}.stdout.log'), receipt, 'solve stdout join')


def run_phase(phase: str, request_path: Path, output: Path) -> dict[str, Any]:
    """Write one exclusive solve or offline audit result, preserving returned partials."""
    _require(phase in _PHASES, 'unknown phase')
    start = time.monotonic()
    request = _request(request_path)
    deadline = min(_deadline(start, _CAPS[phase]), request['deadline_s'])
    _same(str(output.resolve()), request['output'], 'canonical output')
    pin = cli._digest(request_path)
    if phase == 'solve':
        names = {path.name for path in output.iterdir()} if output.is_dir() else set()
        _require(output.is_dir() and names <= {'episode-claim.json', 'solve.stdout.log', 'solve.stderr.log'}
                 and 'episode-claim.json' in names, 'current parent claim required')
        claim = cli._read(output/'episode-claim.json')
        _require(claim['schema'] == 'ariadna-e26-episode-claim-v1' and claim['request_sha256'] == pin
                 and claim['output'] == request['output'], 'current episode identity')
    cli._write(output/f'{phase}-claim.json', {'schema': 'ariadna-e26-claim-v1', 'phase': phase,
               'request_sha256': pin, 'start_s': start, 'deadline_s': deadline})
    try:
        if phase == 'audit':
            _previous(request, pin, output, start)
        bundle = load_bundle(request_path)
        if phase == 'solve':
            from .research_native_closure import solve
            snapshots = output/'snapshots'
            snapshots.mkdir(exist_ok=False)
            sequence = 0

            def persist(value: dict[str, Any]) -> None:
                nonlocal sequence
                _snapshot(snapshots/f'{sequence:06d}.json', value)
                sequence += 1

            def prepare(inputs: dict[str, Any], preparation_deadline_s: float) -> Any:
                return _factory(request)(inputs, preparation_deadline_s)

            result = solve(bundle, factory=prepare, deadline_s=deadline, persist=persist)
        else:
            from .research_native_closure_audit import audit
            result = audit(bundle, cli._read(output/'result.json'))
        cli._write(output/_FILES[phase], result)
        _sources(request)
        _same(cli._digest(request_path), pin, 'phase request pin')
        _same(cli._read(output/_FILES[phase]), result, 'phase output readback')
        cli._check(deadline)
        completion = {'schema': 'ariadna-e26-phase-v1', 'phase': phase, 'passed': True,
                      'first_error': None, 'request_sha256': pin, 'report_sha256': cli._digest(output/_FILES[phase]),
                      'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
                      'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256']}
    except _ERRORS as exc:
        completion = {'schema': 'ariadna-e26-phase-v1', 'phase': phase, 'passed': False,
                      'first_error': f'{type(exc).__name__}: {exc}', 'request_sha256': pin, 'report_sha256': None,
                      'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
                      'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256']}
    cli._write(output/f'{phase}-completion.json', completion)
    try:
        _sources(request)
        _same(cli._digest(request_path), pin, 'phase final request pin')
        cli._check(deadline)
    except _ERRORS as exc:
        cli._write(output/f'{phase}-veto.json', {'first_error': f'{type(exc).__name__}: {exc}',
                                              'finished_s': time.monotonic()})
        raise
    return completion


def run_episode(request_path: Path, output: Path, *, limits: dict[str, float] | None = None) -> dict[str, Any]:
    """Run the cold native solve and offline audit with before-read watchdogs."""
    from .research_sensitivity_derived import _episode_watchdog
    start = time.monotonic()
    caps = dict(_CAPS)
    for key, raw in (limits or {}).items():
        value = sensitivity.number(raw, 'phase cap')
        _require(key in caps and 0 < value <= caps[key], 'only smaller phase caps permitted')
        caps[key] = value
    state: dict[str, Any] = {'deadline_s': _deadline(start, caps['total']), 'claimed': False}
    try:
        with _episode_watchdog(state['deadline_s']):
            return _run_episode(request_path, output, start, caps, state)
    finally:
        if state['claimed'] and time.monotonic() >= state['deadline_s']:
            marker = output/'episode-veto.json'
            if not marker.exists():
                cli._write(marker, {'first_error': 'parent episode deadline exhausted', 'observed_s': time.monotonic()})


def _run_episode(request_path: Path, output: Path, start: float,
                 caps: dict[str, float], state: dict[str, Any], *, affine: bool = False,
                 orbit: bool = False) -> dict[str, Any]:
    read_request = _affine_request if affine else _request
    sources = _affine_sources if affine else _sources
    phases_order = _AFFINE_PHASES if affine else _PHASES
    files = _AFFINE_FILES if affine else _FILES
    ceilings = _AFFINE_CAPS if affine else _CAPS
    schema = 'ariadna-e28' if affine else 'ariadna-e26'
    if orbit:
        from . import research_orbit_cli as orbit_entry
        read_request, sources = orbit_entry._request, orbit_entry._sources
        phases_order, files = orbit_entry.PHASES, orbit_entry.FILES
        schema = 'ariadna-e29'
    write = orbit_entry._write_evidence if orbit else cli._write
    request = read_request(request_path, verify_sources=False)
    if orbit:
        ceilings = _orbit_caps(request['method'])
        _require(set(caps) == set(ceilings)
                 and all(0 < sensitivity.number(caps[key], 'orbit phase cap') <= cap
                         for key, cap in ceilings.items()), 'only smaller fixed-method orbit caps permitted')
    deadline = min(state['deadline_s'], request['deadline_s'])
    if orbit:
        deadline = min(deadline, _deadline(start, caps['total']))
    state['deadline_s'] = deadline
    preparation_deadline = min(_deadline(request['start_s'], 120.), deadline) if orbit else deadline
    if orbit:
        cli._check(preparation_deadline)
    signal.setitimer(signal.ITIMER_REAL, max(1e-9, preparation_deadline-time.monotonic()))
    pin = cli._digest(request_path)
    _same(str(output.resolve()), request['output'], 'canonical output')
    _require(not output.exists() or output.is_dir() and not any(output.iterdir()), 'fresh exclusive episode required')
    output.mkdir(parents=False, exist_ok=True)
    write(output/'episode-claim.json', {'schema': schema+'-episode-claim-v1',
               'request_sha256': pin, 'output': request['output'], 'start_s': start, 'deadline_s': deadline})
    state['claimed'] = True
    phases: list[dict[str, Any]] = []
    first_error = None
    try:
        sources(request)
        for phase in phases_order:
            phase_start = time.monotonic()
            phase_deadline = min(_deadline(phase_start, caps[phase]), deadline)
            if orbit and phase == 'orbit-native':
                phase_deadline = min(phase_deadline, _deadline(request['start_s'], ceilings[phase]))
            observed: dict[str, Any] = {'phase': phase, 'start_s': phase_start, 'deadline_s': phase_deadline, 'process': None}
            phases.append(observed)
            watch_options: dict[str, Any] = {}
            watch_deadline = phase_deadline
            if orbit and phase == 'orbit-native':
                watch_deadline = min(preparation_deadline, phase_deadline)
                watch_options['deadline_provider'] = orbit_entry._native_admission_deadline(
                    request, pin, output, phase_start, phase_deadline)
            signal.setitimer(signal.ITIMER_REAL, max(1e-9, watch_deadline-time.monotonic()))
            try:
                stdout, stderr = (output/f'{phase}.{stream}.log' for stream in ('stdout', 'stderr'))
                stdout.touch(exist_ok=False)
                stderr.touch(exist_ok=False)
                command = [sys.executable, '-I', '-B', '-m', MODULE, phase, str(request_path.resolve()), str(output.resolve())]
                logs = orbit_entry._Logs(output) if orbit else cli._Logs()
                observed['process'] = cli._watch_worker(command, stdout, stderr, phase_deadline, logs, **watch_options)
                cli._check(phase_deadline)
                if orbit and phase == 'orbit-native' and observed['process']['exit_code'] != 0:
                    refusal = orbit_entry._preflight_failure(request_path, request, pin, output, phase_start,
                                                            phase_deadline, observed['process'])
                    observed.update(finished_s=time.monotonic(),
                                    completion_sha256=cli._digest(output/f'{phase}-completion.json'),
                                    report_sha256=cli._digest(output/files[phase]))
                    write(output/f'{phase}-parent.json', observed)
                    first_error = refusal
                    raise ValueError('authenticated native preflight refusal retained')
                _require(type(observed['process']['exit_code']) is int and observed['process']['exit_code'] == 0,
                         phase + ' child failure')
                receipt = cli._read(output/f'{phase}-completion.json')
                began, finished, cap = [sensitivity.number(receipt[key], key) for key in ('start_s', 'finished_s', 'deadline_s')]
                _require(receipt['schema'] == schema+'-phase-v1' and receipt['phase'] == phase
                         and receipt['passed'] is True and receipt['first_error'] is None
                         and receipt['request_sha256'] == pin and phase_start <= began <= finished < cap <= request['deadline_s']
                         and finished < phase_deadline and cap-began <= ceilings[phase]
                         and receipt['episode_deadline_s'] == request['deadline_s']
                         and receipt['report_sha256'] == cli._digest(output/files[phase])
                         and not (output/f'{phase}-veto.json').exists(), 'successful on-time child receipt')
                _same(cli._read(output/f'{phase}-claim.json'), {'schema': schema+'-claim-v1', 'phase': phase,
                      'request_sha256': pin, 'start_s': began, 'deadline_s': cap}, 'phase claim join')
                _same(receipt['source_sha256'], request['source_sha256'], 'child source pins')
                _same(cli._read(stdout), receipt, 'actual child stdout')
                sources(request)
                _same(cli._digest(request_path), pin, 'episode request pin')
                observed.update(finished_s=time.monotonic(), completion_sha256=cli._digest(output/f'{phase}-completion.json'),
                                report_sha256=receipt['report_sha256'])
                write(output/f'{phase}-parent.json', observed)
                _same(cli._read(output/f'{phase}-parent.json'), observed, 'parent receipt readback')
                cli._check(phase_deadline)
            finally:
                signal.setitimer(signal.ITIMER_REAL, max(0., deadline-time.monotonic()))
                if time.monotonic() >= phase_deadline:
                    marker = output/f'{phase}-veto.json'
                    if not marker.exists():
                        write(marker, {'first_error': 'parent phase deadline exhausted', 'observed_s': time.monotonic()})
        raw = cli._read(output/files[phases_order[0]])
        checked = cli._read(output/files[phases_order[1]])
        if orbit:
            locality = request['method'] == 'native-fixed-center-secant-locality-v1'
            result_schema = 'ariadna-e29-locality-result-v1' if locality else 'ariadna-e29-native-result-v1'
            audit_schema = 'ariadna-e29-locality-audit-v1' if locality else 'ariadna-e29-audit-v1'
            if request['method'] in ('native-trf-lsmr-locality-span-v1', 'native-trf-lsmr-epoch-span-v1'):
                result_schema, audit_schema = 'ariadna-e29-span-result-v1', 'ariadna-e29-span-audit-v1'
                _require(raw['method'] == checked['method'] == request['method'],
                         'E29 span method join')
            _require(checked['schema'] == audit_schema and checked['passed'] is True,
                     'E29 independent complete evidence audit required')
            _require(raw['schema'] == result_schema
                     and raw['status'] == 'completed' and raw['first_error'] is None,
                     raw.get('first_error') or 'E29 partial native attempt retained without retry')
            _require(raw['qualification_only'] == checked['qualification_only'] ==
                     (request['data_profile'] == 'synthetic-qualification'), 'E29 data profile join')
        elif affine:
            _require(checked['schema'] == 'ariadna-e28-audit-v1'
                     and checked['status'] == 'passed-saved-affine-evidence-only' and checked['passed'] is True
                     and raw['schema'] == 'ariadna-e28-result-v1'
                     and raw['status'] == 'completed' and raw['first_error'] is None,
                     'E28 independently verified complete saved result required')
        else:
            expected_audit = ('passed-complete-evidence-only' if raw['status'] == 'completed'
                              else 'passed-partial-evidence-only')
            _require(checked['schema'] == 'ariadna-e26-native-closure-audit-v1'
                     and checked['status'] == expected_audit
                     and checked['passed'] is True, 'independent evidence audit required')
            _require(raw['status'] == 'completed' and raw['first_error'] is None,
                     raw.get('first_error') or 'partial native attempt retained without retry')
        cli._check(deadline)
    except _ERRORS as exc:
        first_error = first_error or f'{type(exc).__name__}: {exc}'
    result = {'schema': schema+'-episode-v1', 'status': 'passed-evidence-only' if first_error is None else 'failed',
              'passed': first_error is None, 'first_error': first_error, 'request_sha256': pin,
              'phases': phases, 'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
              'source_sha256': request['source_sha256'], 'scientific_acceptance': False, 'model_adopted': False}
    if orbit:
        result['qualification_only'] = request['data_profile'] == 'synthetic-qualification'
        orbit_entry._data_budget(output)
    write(output/'episode-completion.json', result)
    try:
        _same(cli._read(output/'episode-completion.json'), result, 'episode readback')
        sources(request)
        _same(cli._digest(request_path), pin, 'request after final receipt')
        cli._check(deadline)
    except _ERRORS as exc:
        write(output/'episode-veto.json', {'first_error': f'{type(exc).__name__}: {exc}', 'finished_s': time.monotonic()})
        raise
    return result


_AFFINE_METHOD = 'saved-affine-bvls-v1'
_AFFINE_PHASES = ('affine-solve', 'affine-audit')
_AFFINE_CAPS = {'affine-solve': 120., 'affine-audit': 60., 'total': 240.}
_AFFINE_FILES = {'affine-solve': 'affine-result.json', 'affine-audit': 'affine-audit.json'}
_AFFINE_BYTES = 256 * 1024 * 1024


def _affine_scipy_sources() -> dict[str, str]:
    distribution = importlib.metadata.distribution('scipy')
    _require(distribution.version == '1.17.1', 'E28 pinned SciPy1.17.1')
    names = ('lsq_linear.py', 'bvls.py', 'common.py')
    return {str(path.resolve()): cli._digest(path) for name in names
            for path in [Path(distribution.locate_file('scipy/optimize/_lsq/'+name))]}


def _affine_sources(request: dict[str, Any]) -> None:
    _same(request['source_sha256'], archive._sources(), 'E28 current sources')
    _same(request['scipy_source_sha256'], _affine_scipy_sources(), 'E28 installed linear solver sources')
    cli._check(request['deadline_s'])


def _affine_request(path: Path, *, verify_sources: bool = True) -> dict[str, Any]:
    value = cli._read(path)
    _require(type(value) is dict and set(value) == {'schema', 'method', 'capsules', 'source_sha256',
             'scipy_source_sha256', 'output', 'start_s', 'deadline_s'}
             and value['schema'] == 'ariadna-e28-request-v1' and value['method'] == _AFFINE_METHOD,
             'E28 fixed saved-only request')
    _require(type(value['capsules']) is dict and set(value['capsules']) == {'original', 'e27'},
             'E28 original/e27 capsule roles')
    for record in value['capsules'].values():
        _require(type(record) is dict and set(record) == {'path', 'sha256'}
                 and type(record['path']) is str and Path(record['path']).is_absolute()
                 and str(Path(record['path']).resolve()) == record['path']
                 and type(record['sha256']) is str and len(record['sha256']) == 64
                 and all(c in '0123456789abcdef' for c in record['sha256']), 'E28 canonical capsule pin')
    _require(type(value['output']) is str and Path(value['output']).is_absolute()
             and str(Path(value['output']).resolve()) == value['output'], 'E28 canonical output')
    start, deadline = [sensitivity.number(value[key], key) for key in ('start_s', 'deadline_s')]
    _require(0 <= start <= time.monotonic() < deadline and 0 < Fraction(deadline)-Fraction(start) <= 240,
             'E28 original 240-second clock')
    if verify_sources:
        _affine_sources(value)
    return value


@contextmanager
def _affine_capsule(record: dict[str, Any], schema: str, budget: list[int],
                    deadline: float, *, copies: int = 1) -> Iterator[tuple[zipfile.Path, dict[str, bytes], dict[str, Any]]]:
    path = Path(record['path'])
    cli._check(deadline)
    _require(path.stat().st_size <= _AFFINE_BYTES and cli._digest(path) == record['sha256'],
             'E28 closed capsule identity/size')
    with zipfile.ZipFile(path) as stream:
        names = stream.namelist()
        _require(len(names) <= 10000 and len(set(names)) == len(names) and all(
            name and not name.startswith('/') and '\\' not in name and not name.endswith('/')
            and str(PurePosixPath(name)) == name and '..' not in name.split('/')
            and (stream.getinfo(name).external_attr >> 16) & 0o170000 != 0o120000 for name in names),
            'E28 safe unique capsule inventory')
        selected = [name for name in names if '/snapshots/' not in name]
        # Original receipt admission rereads a member at most six times; reserve eight
        # inventories per phase so two independently admitted phases stay under256MiB.
        charged = copies * sum(stream.getinfo(name).file_size for name in selected)
        _require(charged >= 0 and budget[0]+charged <= _AFFINE_BYTES//2,
                 'E28 phase decompression upper bound')
        budget[0] += charged
        members: dict[str, bytes] = {}
        for name in selected:
            cli._check(deadline)
            members[name] = stream.read(name)
        manifest = json.loads(members['evidence-manifest.json'])
        pins = manifest['member_sha256']
        _require(manifest['schema'] == schema and type(pins) is dict
                 and set(pins) == set(names)-{'evidence-manifest.json'}
                 and all(type(pin) is str and len(pin) == 64 and all(c in '0123456789abcdef' for c in pin)
                         for pin in pins.values()), 'E28 closed manifest')
        _require(all(sha256(data).hexdigest() == pins[name] for name, data in members.items()
                     if name != 'evidence-manifest.json'), 'E28 admitted member digest')
        yield zipfile.Path(stream), members, manifest
        _require(cli._digest(path) == record['sha256'], 'E28 capsule unchanged after read')
        cli._check(deadline)


def load_affine_model(request_path: Path) -> dict[str, Any]:
    """Admit only saved final-point operands, never snapshots or native factories."""
    request = _affine_request(request_path)
    model = _saved_e27_model(request)
    _affine_sources(request)
    return model


def _saved_e27_model(request: dict[str, Any]) -> dict[str, Any]:
    """Authenticate the fixed E27 operands for E28 and E29 without executing history."""
    budget = [0]
    original, episode = (request['capsules'][name] for name in ('original', 'e27'))
    with _affine_capsule(original, 'ariadna-e223-closed-evidence-v1', budget,
                         request['deadline_s'], copies=8) as (root, members, _):
        original_request = cli._read(root/'episode/episode/request.json')
        original_raw, _ = cli._admit_receipts(root/'episode/episode/')
        _same(original_request['inputs'], original_raw['inputs'], 'E28 original input words')
        _same(original_request['input_sha256'], sha256(cli._bytes(original_raw['inputs'])).hexdigest(),
              'E28 original input digest')
        sources = original_request['source_sha256']
        _require(type(sources) is dict and sources and len({Path(p).name for p in sources}) == len(sources),
                 'E28 original source roles')
        for name, pin in sources.items():
            _same(sha256(members['sources/space_nav/'+Path(name).name]).hexdigest(), pin,
                  'E28 original archived source')
        _same(sha256(members['sources/space_nav/'+Path(original_request['evaluator']).name]).hexdigest(),
              original_request['evaluator_sha256'], 'E28 archived evaluator')
        inputs = original_raw['inputs']
        original_raw_pin = sha256(members['episode/episode/raw.json']).hexdigest()
    sensitivity._validate_inputs(inputs)
    with _affine_capsule(episode, 'ariadna-e27-closed-native-evidence-v1', budget,
                         request['deadline_s']) as (_, members, manifest):
        _require(len(manifest['member_sha256']) == 348 and len(members) == 29,
                 'E28 complete348-member E27 capsule without320 snapshots')
        def read(name: str) -> dict[str, Any]:
            result = json.loads(members[name])
            cli._bytes(result)
            return result
        def digest(name: str) -> str:
            return sha256(members[name]).hexdigest()
        old = read('episode/request.json')
        raw, checked = [read('episode/episode/'+name) for name in ('result.json', 'audit.json')]
        _require(old['schema'] == 'ariadna-e26-request-v1' and old['method'] == CONTINUATION_METHOD,
                 'E28 qualified continuation method')
        _same(old['capsules']['original']['sha256'], original['sha256'], 'E28 original capsule join')
        _same(manifest['input_capsule_sha256'], {k: v['sha256'] for k, v in old['capsules'].items()},
              'E28 historical input capsule manifest')
        _require(raw['schema'] == 'ariadna-e26-native-result-v1' and raw['method'] == CONTINUATION_METHOD
                 and raw['status'] == 'completed' and raw['first_error'] is None
                 and raw['final_resources_verified'] is True and raw['selected_row_id'] == 126
                 and raw['optimizer']['status'] == 0 and raw['optimizer']['success'] is False,
                 'E28 actual completed returned E27 endpoint')
        for key, value in (('solver_calls', 1), ('objective_requests', 18), ('native_evaluations', 142),
                           ('control_attempts', 142), ('attempted_arcs', 426), ('completed_arcs', 426)):
            _require(type(raw[key]) is int and raw[key] == value, 'E28 fixed complete counts')
        _require(len(raw['rows']) == 142 and len(raw['jacobians']) == 10
                 and checked['schema'] == 'ariadna-e26-native-closure-audit-v1'
                 and checked['status'] == 'passed-complete-evidence-only' and checked['passed'] is True
                 and checked['confirmed_closure'] is False and checked['rows_checked'] == 142
                 and checked['jacobians_checked'] == 10 and checked['timing_passed'] is True
                 and checked['seed_replay_passed'] is True, 'E28 completed independent historical audit')
        _same(checked['result_sha256'], digest('episode/episode/result.json'), 'E28 audited raw pin')
        _same(checked['bundle_sha256'], raw['bundle_sha256'], 'E28 audited bundle pin')
        _same(raw['context'], inputs['context'], 'E28 fixed context')
        _same(raw['provenance']['original_capsule_sha256'], original['sha256'], 'E28 provenance original')
        _same(raw['provenance']['original_raw_sha256'], original_raw_pin, 'E28 provenance original raw')
        _same(raw['provenance']['seed_capsule_sha256'], old['capsules']['seed']['sha256'], 'E28 historical seed')
        for key, value in (('source_sha256', inputs['native']['prior']['source_sha256']),
                           ('resource_sha256', inputs['native']['preflight']['resource_sha256']),
                           ('conda_record_sha256', inputs['native']['preflight']['conda_record_sha256'])):
            _same(raw[key], value, 'E28 frozen physics '+key)
        _same(raw['verification'], {'returned_repeat_id':139, 'center_last_id':140,
              'seed_last_id':141, 'returned_tighter_id':None}, 'E28 nominal verification identities')
        for record in (raw, checked):
            _require(all(record[key] is False for key in (
                'scientific_acceptance', 'model_adopted', 'continuous_safety_verified')), 'E28 research-only flags')
        request_pin = digest('episode/request.json')
        end = read('episode/episode/episode-completion.json')
        _require(end['schema'] == 'ariadna-e26-episode-v1' and end['status'] == 'passed-evidence-only'
                 and end['passed'] is True and end['first_error'] is None
                 and end['request_sha256'] == request_pin
                 and old['start_s'] <= end['start_s'] <= end['finished_s'] < end['deadline_s'] == old['deadline_s']
                 and 0 < old['deadline_s']-old['start_s'] <= 1500, 'E28 historical successful episode')
        _same(read('episode/episode/episode-claim.json'), {'schema':'ariadna-e26-episode-claim-v1',
              'request_sha256':request_pin, 'output':old['output'], 'start_s':end['start_s'],
              'deadline_s':end['deadline_s']}, 'E28 historical episode claim')
        parents = []
        for phase, filename in (('solve', 'result.json'), ('audit', 'audit.json')):
            prefix = 'episode/episode/'+phase
            receipt, parent, claim = [read(prefix+'-'+name+'.json') for name in ('completion', 'parent', 'claim')]
            _require(receipt['schema'] == 'ariadna-e26-phase-v1' and receipt['phase'] == phase
                     and receipt['passed'] is True and receipt['first_error'] is None
                     and receipt['request_sha256'] == request_pin
                     and end['start_s'] <= parent['start_s'] <= receipt['start_s'] <= receipt['finished_s']
                     <= parent['finished_s'] < parent['deadline_s'] <= old['deadline_s']
                     and receipt['finished_s'] < receipt['deadline_s'] <= old['deadline_s']
                     and 0 < receipt['deadline_s']-receipt['start_s'] <= _CAPS[phase]
                     and type(parent['process']['exit_code']) is int and parent['process']['exit_code'] == 0,
                     'E28 original successful causal phase')
            _same(receipt['episode_deadline_s'], old['deadline_s'], 'E28 phase original deadline')
            _same(receipt['source_sha256'], old['source_sha256'], 'E28 historical phase sources')
            _same(parent['completion_sha256'], digest(prefix+'-completion.json'), 'E28 phase completion pin')
            _same(parent['report_sha256'], receipt['report_sha256'], 'E28 parent report join')
            _same(receipt['report_sha256'], digest('episode/episode/'+filename), 'E28 phase report pin')
            _same(claim, {'schema':'ariadna-e26-claim-v1', 'phase':phase, 'request_sha256':request_pin,
                  'start_s':receipt['start_s'], 'deadline_s':receipt['deadline_s']}, 'E28 original child claim')
            _same(read(prefix+'.stdout.log'), receipt, 'E28 actual child stdout')
            if phase == 'solve':
                _require(receipt['start_s'] <= raw['started_monotonic_s'] <= raw['finished_monotonic_s']
                         <= receipt['finished_s'], 'E28 raw within original solve')
            parents.append(parent)
        _require(parents[0]['finished_s'] <= parents[1]['start_s']
                 and parents[1]['finished_s'] <= end['finished_s'], 'E28 historical phase order')
        _same(end['phases'], parents, 'E28 original parent list')
        _same(end['source_sha256'], old['source_sha256'], 'E28 episode sources')
        _same(read('episode/launcher.stdout.log'), end, 'E28 original episode stdout')
        caller, final, outer = [read(name) for name in ('episode/caller-return.json',
            'episode/caller-finalized.json', 'launcher/process-observation.json')]
        _require(caller['schema'] == 'ariadna-e27-caller-v1' and caller['passed'] is True
                 and type(caller['process']['exit_code']) is int and caller['process']['exit_code'] == 0
                 and all(caller[k] is True for k in ('actual_stdout_matches_episode',
                     'source_and_inputs_unchanged', 'within_external_limit', 'within_user_window'))
                 and final['schema'] == 'ariadna-e27-finalized-v1' and final['passed'] is True
                 and final['within_external_limit'] is True and final['within_user_window'] is True
                 and final['start_s'] == caller['start_s'] == old['start_s']
                 and end['finished_s'] <= caller['returned_s'] <= final['finished_s'] < old['deadline_s']
                 and caller['elapsed_s'] == caller['returned_s']-caller['start_s']
                 and final['elapsed_s'] == final['finished_s']-final['start_s'], 'E28 original actual caller')
        _same(caller['episode'], end, 'E28 caller episode')
        _same(caller['request_sha256'], request_pin, 'E28 caller request')
        _same(caller['episode_sha256'], digest('episode/episode/episode-completion.json'), 'E28 caller episode pin')
        _same(final['caller_return_sha256'], digest('episode/caller-return.json'), 'E28 final caller pin')
        _same(read('launcher/caller.stdout.log'), caller, 'E28 actual outer stdout')
        _require(outer['schema'] == 'ariadna-e27-external-process-observation-v1'
                 and type(outer['observed_exit_code']) is int and outer['observed_exit_code'] == 0
                 and outer['started_s'] <= outer['finished_s']
                 and outer['elapsed_s'] == outer['finished_s']-outer['started_s'], 'E28 observed outer exit')
        _same(outer['stdout_sha256'], digest('launcher/caller.stdout.log'), 'E28 outer stdout pin')
        _same(outer['stderr_sha256'], digest('launcher/caller.stderr.log'), 'E28 outer stderr pin')
        preflight = read('episode/preflight.json')
        _require(preflight['schema'] == 'ariadna-e27-preflight-v1' and preflight['status'] == 'passed'
                 and preflight['source_and_inputs_unchanged'] is True and preflight['no_new_scientific_work'] is True,
                 'E28 original preflight')
        _same(preflight['request_sha256'], request_pin, 'E28 preflight request')
        _same(preflight['provenance'], raw['provenance'], 'E28 preflight provenance')
        _same(preflight['native_factory_sha256'], old['native_factory']['sha256'], 'E28 archived factory pin')
        review = read('review/saved-review.json')
        _require(review['schema'] == 'ariadna-e27-saved-review-v1'
                 and review['status'] == 'consistent-complete-evidence' and review['first_error'] is None
                 and all(review[k] is True for k in ('originals_unchanged', 'source_and_inputs_unchanged',
                     'episode_passed', 'complete_external_success')) and review['confirmed_closure'] is False,
                 'E28 separate completed saved-data review')
        for key, name in (('request_sha256','episode/request.json'), ('result_sha256','episode/episode/result.json'),
                           ('audit_sha256','episode/episode/audit.json'), ('preflight_sha256','episode/preflight.json'),
                           ('review_source_sha256','review/saved-review.py')):
            _same(review[key], digest(name), 'E28 separate review '+key)
        _same(review['bundle_sha256'], raw['bundle_sha256'], 'E28 reviewed bundle')
        for name, pin in review['original_sha256'].items():
            _same(manifest['member_sha256']['episode/'+name], pin, 'E28 reviewed inventory pin')
        for suffix in ('caller.stdout.log', 'caller.stderr.log', 'process-observation.json'):
            matching = [pin for name, pin in review['outer_original_sha256'].items() if name.endswith('-'+suffix)]
            _same(matching, [digest('launcher/'+suffix)], 'E28 reviewed outer original')
        _require(not any('veto' in name for name in manifest['member_sha256']), 'E28 no consumed veto')
        model = {'schema':'ariadna-e28-model-v1', 'inputs':deepcopy(inputs), 'center':deepcopy(raw['rows'][126]),
                 'jacobian':deepcopy(raw['jacobians'][9]), 'probes':deepcopy(raw['rows'][127:139]),
                 'bounds':deepcopy(raw['bounds']), 'h_hex':deepcopy(raw['h_hex']),
                 'provenance':{'original_capsule_sha256':original['sha256'], 'e27_capsule_sha256':episode['sha256'],
                     'original_raw_sha256':original_raw_pin, 'e27_request_sha256':request_pin,
                     'e27_result_sha256':digest('episode/episode/result.json'),
                     'e27_audit_sha256':digest('episode/episode/audit.json'),
                     'e27_review_sha256':digest('review/saved-review.json')},
                 'history':deepcopy(checked['local_trials'])}
    from .research_native_closure_audit import validate_affine_model
    validate_affine_model(model)
    return model


def run_affine_phase(phase: str, request_path: Path, output: Path) -> dict[str, Any]:
    """Run one saved-only phase under an active before-read watchdog."""
    from .research_sensitivity_derived import _episode_watchdog
    _require(phase in _AFFINE_PHASES, 'E28 unknown saved-only phase')
    start = time.monotonic()
    # Install the watchdog before request/source/capsule reads can block.
    with _episode_watchdog(_deadline(start, _AFFINE_CAPS[phase])):
        request = _affine_request(request_path)
        deadline = min(_deadline(start, _AFFINE_CAPS[phase]), request['deadline_s'])
        signal.setitimer(signal.ITIMER_REAL, max(1e-9, deadline-time.monotonic()))
        _same(str(output.resolve()), request['output'], 'E28 phase canonical output')
        pin = cli._digest(request_path)
        if phase == 'affine-solve':
            names = {path.name for path in output.iterdir()} if output.is_dir() else set()
            _require(output.is_dir() and names <= {'episode-claim.json', phase+'.stdout.log', phase+'.stderr.log'}
                     and 'episode-claim.json' in names, 'E28 current exclusive parent claim')
            claim = cli._read(output/'episode-claim.json')
            _require(claim['schema'] == 'ariadna-e28-episode-claim-v1' and claim['request_sha256'] == pin
                     and claim['output'] == request['output'], 'E28 episode identity')
        cli._write(output/f'{phase}-claim.json', {'schema':'ariadna-e28-claim-v1', 'phase':phase,
                   'request_sha256':pin, 'start_s':start, 'deadline_s':deadline})
        try:
            if phase == 'affine-audit':
                _previous(request, pin, output, start, affine=True)
            model = load_affine_model(request_path)
            if phase == 'affine-solve':
                from .research_native_closure import produce_affine
                result = produce_affine(model, deadline_s=deadline)
            else:
                from .research_native_closure_audit import audit_affine
                result = audit_affine(model, cli._read(output/'affine-result.json'), deadline_s=deadline)
            cli._write(output/_AFFINE_FILES[phase], result)
            _affine_sources(request)
            _same(cli._digest(request_path), pin, 'E28 phase request pin')
            _same(cli._read(output/_AFFINE_FILES[phase]), result, 'E28 phase report readback')
            cli._check(deadline)
            completion = {'schema':'ariadna-e28-phase-v1', 'phase':phase, 'passed':True, 'first_error':None,
                          'request_sha256':pin, 'report_sha256':cli._digest(output/_AFFINE_FILES[phase]),
                          'start_s':start, 'finished_s':time.monotonic(), 'deadline_s':deadline,
                          'episode_deadline_s':request['deadline_s'], 'source_sha256':request['source_sha256']}
        except _ERRORS as exc:
            completion = {'schema':'ariadna-e28-phase-v1', 'phase':phase, 'passed':False,
                          'first_error':f'{type(exc).__name__}: {exc}', 'request_sha256':pin, 'report_sha256':None,
                          'start_s':start, 'finished_s':time.monotonic(), 'deadline_s':deadline,
                          'episode_deadline_s':request['deadline_s'], 'source_sha256':request['source_sha256']}
        cli._write(output/f'{phase}-completion.json', completion)
        try:
            _affine_sources(request)
            _same(cli._digest(request_path), pin, 'E28 final request pin')
            cli._check(deadline)
        except _ERRORS as exc:
            cli._write(output/f'{phase}-veto.json', {'first_error':f'{type(exc).__name__}: {exc}',
                       'finished_s':time.monotonic()})
            raise
        return completion


def run_affine_episode(request_path: Path, output: Path, *,
                       limits: dict[str, float] | None = None) -> dict[str, Any]:
    """Reuse the maintained supervisor with saved-only120/60/240-second limits."""
    from .research_sensitivity_derived import _episode_watchdog
    start = time.monotonic()
    caps = dict(_AFFINE_CAPS)
    for key, raw in (limits or {}).items():
        value = sensitivity.number(raw, 'E28 phase cap')
        _require(key in caps and 0 < value <= caps[key], 'E28 only smaller phase caps')
        caps[key] = value
    state: dict[str, Any] = {'deadline_s':_deadline(start, caps['total']), 'claimed':False}
    try:
        with _episode_watchdog(state['deadline_s']):
            return _run_episode(request_path, output, start, caps, state, affine=True)
    finally:
        if state['claimed'] and time.monotonic() >= state['deadline_s']:
            marker = output/'episode-veto.json'
            if not marker.exists():
                cli._write(marker, {'first_error':'E28 parent episode deadline exhausted',
                           'observed_s':time.monotonic()})


def main(argv: list[str] | None = None) -> int:
    """Private cold entry for native or saved-affine work; lazy native imports."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('run', *_PHASES, 'affine-run', *_AFFINE_PHASES, 'orbit-run', 'orbit-native', 'orbit-audit', 'orbit-campaign'))
    parser.add_argument('request', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.mode == 'orbit-campaign':
            from .research_orbit_campaign import run_campaign
            result = run_campaign(args.request, args.output)
        elif args.mode.startswith('orbit-'):
            from . import research_orbit_cli as orbit_entry
            result = (orbit_entry.run_episode(args.request, args.output) if args.mode == 'orbit-run'
                      else orbit_entry.run_phase(args.mode, args.request, args.output))
        elif args.mode == 'affine-run':
            result = run_affine_episode(args.request, args.output)
        elif args.mode in _AFFINE_PHASES:
            result = run_affine_phase(args.mode, args.request, args.output)
        else:
            result = run_episode(args.request, args.output) if args.mode == 'run' else run_phase(args.mode, args.request, args.output)
    except _ERRORS as exc:
        print(f'{type(exc).__name__}: {exc}', file=sys.stderr)
        return 2
    print(cli._bytes(result).decode(), end='')
    return 0 if result['passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())

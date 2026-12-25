"""Private E23 closed-data admission and cold producer/auditor entry.

Archives are read only as bytes. No evaluator, optimizer or native adapter is
constructed; predictions and their independent checker are imported separately.
"""
from __future__ import annotations

import argparse
from collections.abc import Sequence
from contextlib import ExitStack
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import math
from pathlib import Path
import signal
import sys
import time
from typing import Any
import zipfile

from . import research_sensitivity as sensitivity
from . import research_sensitivity_archive as archive
from . import research_sensitivity_cli as cli
from .research_sensitivity_lineage import _closed

MODULE = 'space_nav.research_central_response_cli'
_SCHEMAS = {'original': 'ariadna-e223-closed-evidence-v1',
            'derived': 'ariadna-e228-closed-derived-evidence-v1',
            'challenge': 'ariadna-e219-closed-evidence-manifest-v1'}
_ROLES = {'proposal': 'episode/workbook/proposal.json',
          'result': 'episode/workbook/episode/result.json',
          'audit': 'episode/result-audit.json', 'prior': 'episode/inputs/prior.json',
          'nominal': 'episode/inputs/nominal.json', 'sixteenth': 'episode/inputs/sixteenth.json',
          'preflight': 'episode/physical-preflight.json', 'staging': 'episode/staging.json'}
_FIELDS = ('parameters_hex', 'controls_hex', 'scaled_residual', 'residual_si',
           'final_state_si', 'final_mass_kg')
_CONTEXT = ('candidate', 'environment', 'initial_state', 'orientation', 'origin',
            'target_state', 'time_scale')
_UNITS = {'position': 'm', 'velocity': 'm/s', 'mass': 'kg',
          'angular_parameter': 'rad', 'burn_parameter': 'fraction'}


def _deadline(start: float, limit_s: float) -> float:
    """Round a deadline inward under both exact and float subtraction."""
    if not math.isfinite(start) or not math.isfinite(limit_s) or start < 0 or limit_s <= 0:
        raise ValueError("finite nonnegative start and positive limit required")
    deadline = start + limit_s
    if not math.isfinite(deadline):
        raise ValueError("finite deadline required")
    while (deadline - start > limit_s
           or Fraction(deadline) - Fraction(start) > Fraction(limit_s)):
        deadline = math.nextafter(deadline, -math.inf)
    if deadline <= start:
        raise ValueError("no representable future deadline within limit")
    return deadline


def _same(left: Any, right: Any, label: str) -> None:
    if cli._bytes(left) != cli._bytes(right):
        raise ValueError(f'E23 {label} differs')


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError(f'E23 {label}')


def _sources(request: dict[str, Any]) -> None:
    _same(request['source_sha256'], archive._sources(), 'current source inventory')


def _request(path: Path, *, verify_sources: bool = True) -> dict[str, Any]:
    value = cli._read(path)
    _require(set(value) == {'schema', 'capsules', 'source_sha256', 'output', 'start_s', 'deadline_s'}
             and value['schema'] == 'ariadna-e23-request-v1', 'request schema')
    _require(set(value['capsules']) == set(_SCHEMAS), 'three capsule roles required')
    for role, record in value['capsules'].items():
        _require(isinstance(record, dict) and set(record) == {'path', 'sha256'}
                 and isinstance(record['path'], str) and Path(record['path']).is_absolute()
                 and isinstance(record['sha256'], str) and len(record['sha256']) == 64
                 and all(c in '0123456789abcdef' for c in record['sha256']), f'{role} identity')
    _require(isinstance(value['output'], str) and Path(value['output']).is_absolute()
             and str(Path(value['output']).resolve()) == value['output'], 'canonical output required')
    start, deadline = (sensitivity.number(value[key], key) for key in ('start_s', 'deadline_s'))
    _require(0 <= start < deadline and deadline - start <= 150, 'original total clock')
    cli._check(deadline)
    _require(time.monotonic() >= start, 'request clock is in the future')
    if verify_sources:
        _sources(value)
    return value


def _row(row: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    _require(row.get('outcome') == 'completed' and not row.get('error')
             and not row.get('reason') and row.get('profile') == 'nominal', 'complete nominal row')
    parameters = sensitivity.decode(row['parameters_hex'], 'row parameters')
    command = sensitivity.controls(parameters, inputs['maximum_burn_s'])
    _same(sensitivity.words(command), row['controls_hex'], 'mapped controls')
    if 'parameters' in row:
        _same(sensitivity.words(sensitivity.vector(row['parameters'])), row['parameters_hex'], 'parameter words')
    if 'controls' in row:
        _same(sensitivity.words(sensitivity.vector(row['controls'])), row['controls_hex'], 'control words')
    final = sensitivity.vector(row['final_state_si'], 'final state')
    residual = [a-b for a, b in zip(final, inputs['target_state_si'])]
    scaled = [a/b for a, b in zip(residual, sensitivity.SCALES)]
    _same(sensitivity.words(residual), sensitivity.words(sensitivity.vector(row['residual_si'])), 'residual words')
    _same(sensitivity.words(scaled), sensitivity.words(sensitivity.vector(row['scaled_residual'])), 'scaled words')
    mass = sensitivity.number(row['final_mass_kg'], 'final mass')
    expected = inputs['initial_mass_kg'] - inputs['mass_rate_kg_s'] * (command[2] + command[5])
    _require(inputs['dry_mass_kg'] < mass <= inputs['initial_mass_kg']
             and abs(mass-expected) <= 1e-6 and sum(command[i] for i in (2, 5)) < inputs['flight_time_s'],
             'mass/coast ledger')
    return deepcopy({key: row[key] for key in _FIELDS})


def _phase_receipt(root: zipfile.Path, phase: str, request_pin: str,
                   report_pin: str) -> dict[str, Any]:
    receipt = cli._read(root / f'episode/{phase}-completion.json')
    claim = cli._read(root / f'episode/{phase}-claim.json')
    start, end, deadline = (sensitivity.number(receipt[key], key)
                            for key in ('start_s', 'finished_s', 'deadline_s'))
    _require(receipt['schema'] == 'ariadna-e22-derived-phase-v1'
             and receipt['phase'] == phase and receipt['passed'] is True
             and type(receipt['exit_code']) is int and receipt['exit_code'] == 0
             and receipt['first_error'] is None and 0 <= start <= end < deadline
             and deadline-start <= 60, 'successful derived phase receipt')
    _same(receipt['request_sha256'], request_pin, 'derived phase request pin')
    _same(receipt['report_sha256'], report_pin, 'derived phase report pin')
    _same(claim['request_sha256'], request_pin, 'derived phase claim')
    _same([claim['start_s'], claim['deadline_s']], [start, deadline], 'derived phase clock')
    return receipt


def load_bundle(request_path: Path) -> dict[str, Any]:
    """Authenticate three E23 archives and expose excluded SI/J2000/TDB rows."""
    return _load_bundle(_request(request_path))


def _load_bundle(request: dict[str, Any]) -> dict[str, Any]:
    """Share authenticated retained-data admission without changing its inputs."""
    with ExitStack() as stack:
        roots = {role: zipfile.Path(stack.enter_context(_closed(Path(record['path']), record['sha256'], _SCHEMAS[role])))
                 for role, record in request['capsules'].items()}
        manifests = {role: cli._read(root / 'evidence-manifest.json') for role, root in roots.items()}
        original = roots['original'] / 'episode/episode/'
        raw = cli._read(original / 'raw.json')
        old_request = cli._read(original / 'request.json')
        inputs = raw['inputs']
        _require(old_request['schema'] == 'ariadna-e22-request-v1'
                 and raw['schema'] == 'ariadna-e22-result-v1'
                 and raw['status'] == 'complete-comparison-only' and raw['first_error'] is None
                 and raw['model_adopted'] is False and raw['scientific_acceptance'] is False,
                 'complete original E22 evidence')
        _same(old_request['inputs'], inputs, 'original input request')
        _same(old_request['input_sha256'], sha256(cli._bytes(inputs)).hexdigest(), 'original input pin')
        _require(old_request['source_sha256'], 'original source map required')
        for path, pin in old_request['source_sha256'].items():
            _same(cli._digest(roots['original'] / ('sources/space_nav/' + Path(path).name)), pin, 'original archived source')
        _same(cli._digest(roots['original'] / ('sources/space_nav/' + Path(old_request['evaluator']).name)),
              old_request['evaluator_sha256'], 'original evaluator pin')
        _same(raw['plan'], sensitivity.build_plan(inputs), 'original frozen plan')
        _require(len(raw['rows']) == 52, 'all 52 original rows required')
        for key, expected in (('objective_calls', 52), ('attempted_arcs', 156), ('completed_arcs', 156)):
            _require(type(raw[key]) is int and raw[key] == expected, 'original counters')
        for row, plan in zip(raw['rows'], raw['plan']):
            sensitivity._validate_row(inputs, row, plan)
        for offset in (0, 26):
            sensitivity._check_replay(raw['rows'][offset+25], raw['rows'][offset])
        context = inputs['context']
        _require(all(key in context for key in _CONTEXT), 'complete fixed context required')
        _same([*context['target_state']['position_m'], *context['target_state']['velocity_m_s']],
              inputs['target_state_si'], 'fixed target state')

        derived = roots['derived']
        report = cli._read(derived / 'episode/derived-report.json')
        audit = cli._read(derived / 'episode/audit.json')
        episode_request = cli._read(derived / 'episode/episode-request.json')
        grant = cli._read(derived / 'grant.json')
        _require(report['schema'] == 'ariadna-e22-derived-diagnostics-v1'
                 and report['status'] == 'derived-comparison-only'
                 and audit['schema'] == 'ariadna-e22-audit-v1'
                 and audit['status'] == 'passed-comparison-evidence-only'
                 and audit['first_error'] is None and audit['derived_diagnostics_verified'] is True,
                 'independently verified derived comparison required')
        _same(audit['report_sha256'], cli._digest(derived / 'episode/derived-report.json'), 'derived audit/report')
        _same(audit['raw_sha256'], cli._digest(original / 'raw.json'), 'derived audit/raw')
        _same(report['lineage']['raw_sha256'], audit['raw_sha256'], 'derived lineage/raw')
        _same(report['lineage']['capsule_sha256'], request['capsules']['original']['sha256'], 'derived original capsule')
        _same(report['old_diagnostics_sha256'], sha256(cli._bytes(raw['diagnostics'])).hexdigest(), 'original diagnostics pin')
        _same(report['context'], context, 'derived context')
        _same(report['units'], _UNITS, 'derived units')
        _same(report['row_ids'], list(range(52)), 'derived row order')
        for key, value in (('rows_checked', 52), ('columns_checked', 24), ('attempted_arcs_checked', 156),
                           ('new_native_calls', 0), ('new_spice_queries', 0)):
            _require(type(audit[key]) is int and audit[key] == value, 'derived audit counters')
        _require(all(record[key] is False for record in (audit, report)
                     for key in ('model_adopted', 'scientific_acceptance')), 'comparison-only boundary')
        _same(episode_request['grant'], grant, 'derived grant/request')
        _same(episode_request['grant_sha256'], cli._digest(derived / 'grant.json'), 'derived grant pin')
        _same(grant['capsule_sha256'], request['capsules']['original']['sha256'], 'grant original capsule')
        request_pin = cli._digest(derived / 'episode/episode-request.json')
        first = _phase_receipt(derived, 'derive', request_pin, audit['report_sha256'])
        last = _phase_receipt(derived, 'audit', request_pin, cli._digest(derived / 'episode/audit.json'))
        _require(first['finished_s'] <= last['start_s'], 'derived causal phase order')
        complete = cli._read(derived / 'episode/episode-completion.json')
        _require(complete['schema'] == 'ariadna-e22-derived-episode-v1'
                 and complete['status'] == 'passed-derived-comparison-only'
                 and complete['passed'] is True and complete['first_error'] is None
                 and episode_request['start_s'] == complete['start_s']
                 and complete['start_s'] <= first['start_s']
                 and last['finished_s'] <= complete['finished_s'] < complete['deadline_s']
                 and complete['deadline_s'] == episode_request['deadline_s']
                 and complete['deadline_s'] - complete['start_s'] <= 150, 'derived episode completion')

        challenge = roots['challenge']
        proposal, result, result_audit = (cli._read(challenge / _ROLES[role]) for role in ('proposal', 'result', 'audit'))
        _require(proposal['schema'] == 'ariadna-fixed-step-proposal-v1' and proposal['status'] == 'ready'
                 and proposal['first_error'] is None and result['schema'] == 'ariadna-fixed-step-trial-v1'
                 and result['status'] == 'completed' and result['first_error'] is None
                 and result['profile'] == 'nominal' and result_audit['schema'] == 'ariadna-fixed-step-result-audit-v1'
                 and result_audit['status'] == 'passed-result-evidence-only'
                 and result_audit['first_error'] is None, 'audited completed mixed response required')
        for role, key in (('proposal', 'proposal_sha256'), ('result', 'result_sha256')):
            _same(result_audit[key], cli._digest(challenge / _ROLES[role]), 'mixed result audit binding')
        _same(result['proposal_raw_sha256'], result_audit['proposal_sha256'], 'mixed proposal raw pin')
        _same(result['proposal'], proposal, 'embedded mixed proposal')
        _same(result['model'], proposal['model'], 'mixed model')
        for key in ('x0_hex', 'B_hex', 'h_hex', 'u16_hex'):
            _same(proposal['model'][key], inputs['model'][key], 'fixed model ' + key)
        _same(proposal['context'], proposal['model']['context'], 'mixed model context')
        _same(result['context'], proposal['context'], 'mixed result context')
        _same({key: proposal['context'][key] for key in _CONTEXT}, context, 'mixed/original context')
        _same(proposal['model']['units'], {'chart': ['rad', 'rad', '1', 'rad', 'rad', '1'],
                                         'residual': 'position/1000m; velocity/0.01m/s'}, 'chart units')
        _same(proposal['context']['units'], 'SI', 'mixed SI units')
        _same(inputs['provenance']['retained_capsule_sha256'], request['capsules']['challenge']['sha256'], 'original challenge capsule')
        for role, path in _ROLES.items():
            _same(inputs['provenance']['member_sha256'][role], cli._digest(challenge / path), 'original retained ' + role)
        prior = cli._read(challenge / _ROLES['prior'])
        for key, value in proposal['context'].items():
            _same(prior[key], value, 'original physical context ' + key)
        _same(inputs['initial_mass_kg'], prior['scenario']['spacecraft']['initial_mass_kg'], 'initial mass')
        _same(inputs['dry_mass_kg'], prior['scenario']['spacecraft']['dry_mass_kg'], 'dry mass')
        _same(inputs['mass_rate_kg_s'], prior['mass_rate_kg_s'], 'mass rate')
        _require(len(result['trials']) == 3, 'three mixed rows required')
        mixed_first, mixed, mixed_last = [_row(row, inputs) for row in result['trials']]
        baseline = _row(raw['rows'][0], inputs)
        _same(mixed_first, baseline, 'exact mixed/E22 baseline')
        _same(mixed_first, _row(proposal['baseline_first'], inputs), 'proposal first baseline')
        _same(mixed_last['parameters_hex'], baseline['parameters_hex'], 'last baseline parameters')
        _same(mixed_last['controls_hex'], baseline['controls_hex'], 'last baseline controls')
        sensitivity._check_replay(mixed_last, mixed_first)
        candidate = proposal['candidate']
        _same(candidate['parameters_hex'], mixed['parameters_hex'], 'mixed delivered parameters')
        _same(candidate['controls_hex'], mixed['controls_hex'], 'mixed delivered controls')
        x0 = sensitivity.decode(inputs['model']['x0_hex'])
        delta = [a-b for a, b in zip(sensitivity.decode(candidate['parameters_hex']), x0)]
        _same(candidate['actual_delta_hex'], sensitivity.words(delta), 'mixed actual delta words')
        _same(candidate['actual_delta_hex'], sensitivity.words(sensitivity.vector(candidate['actual_delta'])), 'stored actual delta')
        plus = [_row(raw['rows'][1+4*i], inputs) for i in range(6)]
        minus = [_row(raw['rows'][2+4*i], inputs) for i in range(6)]
        _require(mixed['controls_hex'] not in [row['controls_hex'] for row in plus+minus+[baseline]],
                 'mixed response aliases fitting controls')
        challenges = []
        for axis in range(6):
            for index, sign in ((3+4*axis, '+'), (4+4*axis, '-')):
                challenges.append(dict(_row(raw['rows'][index], inputs), id=f'e22-half-axis{axis}-{sign}'))
        challenges.append(dict(mixed, id='e21-mixed'))
        bundle = {'schema': 'ariadna-e23-input-v1', 'context': deepcopy(context),
                  'x0_hex': inputs['model']['x0_hex'], 'old_B_hex': inputs['model']['B_hex'],
                  'baseline': baseline, 'training': {'plus': plus, 'minus': minus},
                  'challenges': challenges, 'mixed_baselines': {'first': mixed_first, 'last': mixed_last},
                  'provenance': {role: {'sha256': request['capsules'][role]['sha256'],
                                        'member_sha256': manifests[role]['member_sha256']}
                                 for role in _SCHEMAS}}
    _sources(request)
    cli._check(request['deadline_s'])
    return bundle


def run_phase(mode: str, request_path: Path, output: Path) -> dict[str, Any]:
    """Consume one exclusive cold phase; an error preserves its original claim."""
    _require(mode in ('produce', 'audit'), 'phase must be produce or audit')
    start = time.monotonic()
    request = _request(request_path)
    deadline = min(_deadline(start, 60.), request['deadline_s'])
    _same(str(output.resolve()), request['output'], 'canonical output location')
    request_pin = cli._digest(request_path)
    if mode == 'produce' and output.exists():
        names = {path.name for path in output.iterdir()} if output.is_dir() else {'invalid'}
        allowed = {'episode-claim.json', 'produce.stdout.log', 'produce.stderr.log'}
        _require(not names or names <= allowed and 'episode-claim.json' in names,
                 'producer output must be absent or empty except current parent admission')
        if names:
            parent = cli._read(output / 'episode-claim.json')
            _require(parent['schema'] == 'ariadna-e23-episode-claim-v1'
                     and parent['request_sha256'] == request_pin
                     and parent['output'] == request['output'], 'current episode claim')
    output.mkdir(parents=False, exist_ok=True)
    claim_path = output / f'{mode}-claim.json'
    cli._write(claim_path, {'schema': 'ariadna-e23-claim-v1', 'phase': mode,
                           'request_sha256': request_pin, 'start_s': start, 'deadline_s': deadline})
    filename = 'report.json' if mode == 'produce' else 'audit.json'
    try:
        cli._check(deadline)
        bundle = load_bundle(request_path)
        if mode == 'produce':
            from .research_central_response import predict
            result = predict(bundle)
        else:
            from .research_central_response_audit import audit
            previous = cli._read(output / 'produce-completion.json')
            producer_claim = cli._read(output / 'produce-claim.json')
            before, finished, cap = (sensitivity.number(previous[key], key)
                                     for key in ('start_s', 'finished_s', 'deadline_s'))
            _require(previous['schema'] == 'ariadna-e23-phase-v1' and previous['phase'] == 'produce'
                     and previous['passed'] is True and previous['first_error'] is None
                     and previous['request_sha256'] == request_pin
                     and request['start_s'] <= before <= finished < cap <= request['deadline_s']
                     and cap-before <= 60 and finished <= start < request['deadline_s']
                     and previous['episode_deadline_s'] == request['deadline_s']
                     and previous['report_sha256'] == cli._digest(output / 'report.json')
                     and not (output / 'produce-veto.json').exists(),
                     'successful producer evidence required')
            _same(previous['source_sha256'], request['source_sha256'], 'producer source pins')
            _same(producer_claim, {'schema': 'ariadna-e23-claim-v1', 'phase': 'produce',
                                   'request_sha256': request_pin, 'start_s': before, 'deadline_s': cap},
                  'producer claim/completion join')
            if (output / 'episode-claim.json').exists():
                parent = cli._read(output / 'produce-parent.json')
                _require(parent['phase'] == 'produce'
                         and type(parent['process']['exit_code']) is int and parent['process']['exit_code'] == 0
                         and parent['start_s'] <= before <= finished <= parent['finished_s'] < parent['deadline_s']
                         and parent['completion_sha256'] == cli._digest(output / 'produce-completion.json')
                         and parent['report_sha256'] == previous['report_sha256']
                         and not (output / 'episode-veto.json').exists(), 'successful producer parent required')
                if (output / 'episode-completion.json').exists():
                    _require(cli._read(output / 'episode-completion.json')['passed'] is True,
                             'failed episode cannot be promoted')
            result = audit(bundle, cli._read(output / 'report.json'))
        _sources(request)
        _same(cli._digest(request_path), request_pin, 'request changed during phase')
        cli._check(deadline)
        cli._write(output / filename, result)
        _same(cli._read(output / filename), result, 'output readback')
        _sources(request)
        cli._check(deadline)
        completion = {'schema': 'ariadna-e23-phase-v1', 'phase': mode, 'passed': True,
                      'first_error': None, 'request_sha256': request_pin,
                      'report_sha256': cli._digest(output / filename), 'start_s': start,
                      'finished_s': time.monotonic(), 'deadline_s': deadline,
                      'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256']}
    except (ValueError, TypeError, KeyError, ArithmeticError, OSError, ImportError, zipfile.BadZipFile) as exc:
        completion = {'schema': 'ariadna-e23-phase-v1', 'phase': mode, 'passed': False,
                      'first_error': f'{type(exc).__name__}: {exc}', 'request_sha256': request_pin,
                      'report_sha256': None, 'start_s': start, 'finished_s': time.monotonic(),
                      'deadline_s': deadline, 'episode_deadline_s': request['deadline_s'],
                      'source_sha256': request['source_sha256']}
    cli._write(output / f'{mode}-completion.json', completion)
    try:
        _sources(request)
        _same(cli._digest(request_path), request_pin, 'request changed after receipt')
        cli._check(deadline)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError) as exc:
        cli._write(output / f'{mode}-veto.json',
                   {'first_error': f'{type(exc).__name__}: {exc}', 'finished_s': time.monotonic()})
        raise
    return completion



def run_episode(request_path: Path, output: Path, *,
                limits: dict[str, float] | None = None) -> dict[str, Any]:
    """Run one cold pair under active 60/60/150-second timers, including reads.

    The qualified POSIX watchdog requires the main thread and no existing real
    timer. Optional smaller caps support artificial deadline qualification only.
    """
    from .research_sensitivity_derived import _episode_watchdog

    start = time.monotonic()
    caps = {'produce': 60., 'audit': 60., 'total': 150.}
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
            marker = output / 'episode-veto.json'
            if not marker.exists():
                cli._write(marker, {'first_error': 'parent episode deadline exhausted',
                                   'observed_s': time.monotonic()})


def _run_episode(request_path: Path, output: Path, start: float,
                 caps: dict[str, float], state: dict[str, Any]) -> dict[str, Any]:
    request = _request(request_path, verify_sources=False)
    deadline = min(state['deadline_s'], request['deadline_s'])
    state['deadline_s'] = deadline
    signal.setitimer(signal.ITIMER_REAL, max(1e-9, deadline-time.monotonic()))
    request_pin = cli._digest(request_path)
    _same(str(output.resolve()), request['output'], 'canonical episode output')
    _require(not output.exists() or output.is_dir() and not any(output.iterdir()),
             'exclusive fresh episode output required')
    output.mkdir(parents=False, exist_ok=True)
    cli._write(output / 'episode-claim.json',
               {'schema': 'ariadna-e23-episode-claim-v1', 'request_sha256': request_pin,
                'output': request['output'], 'start_s': start, 'deadline_s': deadline})
    state['claimed'] = True
    phases: list[dict[str, Any]] = []
    first_error = None
    try:
        _sources(request)
        cli._check(deadline)
        for phase in ('produce', 'audit'):
            phase_start = time.monotonic()
            phase_deadline = min(_deadline(phase_start, caps[phase]), deadline)
            observed: dict[str, Any] = {'phase': phase, 'start_s': phase_start,
                                        'deadline_s': phase_deadline, 'process': None}
            phases.append(observed)
            signal.setitimer(signal.ITIMER_REAL, max(1e-9, phase_deadline-time.monotonic()))
            try:
                stdout, stderr = (output / f'{phase}.{stream}.log' for stream in ('stdout', 'stderr'))
                stdout.touch(exist_ok=False)
                stderr.touch(exist_ok=False)
                command = [sys.executable, '-I', '-B', '-m', MODULE, phase,
                           str(request_path.resolve()), str(output.resolve())]
                observation = cli._watch_worker(command, stdout, stderr, phase_deadline, cli._Logs())
                observed['process'] = observation
                cli._check(phase_deadline)
                _require(type(observation['exit_code']) is int and observation['exit_code'] == 0,
                         f'{phase} child exited unsuccessfully')
                completion = cli._read(output / f'{phase}-completion.json')
                claim = cli._read(output / f'{phase}-claim.json')
                began, finished, cap = (sensitivity.number(completion[key], key)
                                         for key in ('start_s', 'finished_s', 'deadline_s'))
                filename = 'report.json' if phase == 'produce' else 'audit.json'
                _require(completion['schema'] == 'ariadna-e23-phase-v1' and completion['phase'] == phase
                         and completion['passed'] is True and completion['first_error'] is None
                         and completion['request_sha256'] == request_pin
                         and phase_start <= began <= finished < cap <= request['deadline_s']
                         and finished < phase_deadline and cap-began <= 60
                         and completion['episode_deadline_s'] == request['deadline_s']
                         and completion['report_sha256'] == cli._digest(output / filename)
                         and not (output / f'{phase}-veto.json').exists(), f'{phase} successful on-time receipt')
                _same(claim, {'schema': 'ariadna-e23-claim-v1', 'phase': phase,
                              'request_sha256': request_pin, 'start_s': began, 'deadline_s': cap},
                      f'{phase} claim join')
                _same(completion['source_sha256'], request['source_sha256'], f'{phase} source pins')
                _same(cli._read(stdout), completion, f'{phase} actual stdout/receipt')
                _sources(request)
                _same(cli._digest(request_path), request_pin, 'episode request changed')
                observed.update(finished_s=time.monotonic(), completion_sha256=cli._digest(output / f'{phase}-completion.json'),
                                report_sha256=completion['report_sha256'])
                receipt_path = output / f'{phase}-parent.json'
                cli._write(receipt_path, observed)
                _same(cli._read(receipt_path), observed, f'{phase} final parent receipt readback')
                cli._check(phase_deadline)
            finally:
                signal.setitimer(signal.ITIMER_REAL, max(0., deadline-time.monotonic()))
                if time.monotonic() >= phase_deadline:
                    marker = output / f'{phase}-veto.json'
                    if not marker.exists():
                        cli._write(marker, {'first_error': 'parent phase deadline exhausted',
                                           'observed_s': time.monotonic()})
        cli._check(deadline)
    except (ValueError, TypeError, KeyError, ArithmeticError, OSError, ImportError, zipfile.BadZipFile) as exc:
        first_error = f'{type(exc).__name__}: {exc}'
    result = {'schema': 'ariadna-e23-episode-v1', 'passed': first_error is None,
              'status': 'passed-response-evidence-only' if first_error is None else 'failed',
              'first_error': first_error, 'request_sha256': request_pin, 'phases': phases,
              'start_s': start, 'finished_s': time.monotonic(), 'deadline_s': deadline,
              'source_sha256': request['source_sha256'], 'scientific_acceptance': False,
              'model_adopted': False, 'new_native_calls': 0, 'new_spice_queries': 0, 'optimizer_calls': 0}
    cli._write(output / 'episode-completion.json', result)
    try:
        _same(cli._read(output / 'episode-completion.json'), result, 'final episode readback')
        _sources(request)
        _same(cli._digest(request_path), request_pin, 'episode request changed after receipt')
        cli._check(deadline)
    except (ValueError, TypeError, KeyError, ArithmeticError, OSError) as exc:
        cli._write(output / 'episode-veto.json',
                   {'first_error': f'{type(exc).__name__}: {exc}', 'finished_s': time.monotonic()})
        raise
    return result


def main(argv: Sequence[str] | None = None) -> int:
    """Render the private saved-only E23 command without loading native code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('run', 'produce', 'audit'))
    parser.add_argument('request', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    try:
        result = (run_episode(args.request, args.output) if args.mode == 'run'
                  else run_phase(args.mode, args.request, args.output))
    except (ValueError, TypeError, KeyError, ArithmeticError, OSError, ImportError, zipfile.BadZipFile) as exc:
        print(f'{type(exc).__name__}: {exc}', file=sys.stderr)
        return 2
    print(cli._bytes(result).decode(), end='')
    return 0 if result['passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())

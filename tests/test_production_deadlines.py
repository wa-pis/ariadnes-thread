"""Applied deadline constructors and actual artificial E23/E24 protocol paths."""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
import json
import math
from pathlib import Path
import signal
import sys
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

from artificial_clock import bounded_deadline
from space_nav import research_central_response_cli as response
from space_nav import research_central_trial_cli as trial
from space_nav import research_central_trial_native as native
from space_nav import research_sensitivity_cli as cli
from space_nav import research_sensitivity_derived as derived
from space_nav.research_central_trial_audit import audit_result
from test_research_central_response_cli import _fixtures
from test_research_central_trial_audit import _bundle, _proposal, _result
from test_research_central_trial_cli import _episode_fixture

JsonRecord = dict[str, Any]
Deadline = Callable[[float, float], float]
_STARTS = (0., math.ulp(0.), 500., 500.000000014,
           math.nextafter(500., -math.inf), math.nextafter(500., math.inf),
           math.nextafter(512., -math.inf), 512., math.nextafter(512., math.inf),
           1e6, float(2**52), float(2**56))


def _assert_cap(start: float, end: float, cap: float) -> None:
    assert 0 < end - start <= cap
    assert 0 < Fraction(end) - Fraction(start) <= Fraction(cap)


@pytest.mark.parametrize('constructor', [response._deadline, native._deadline], ids=['parent', 'collector'])
@pytest.mark.parametrize('start', _STARTS)
@pytest.mark.parametrize('cap', [60., 120., 150., 180., 420.])
def test_deadline_is_the_greatest_representable_endpoint_within_both_caps(
    constructor: Deadline, start: float, cap: float,
) -> None:
    end = constructor(start, cap)
    _assert_cap(start, end, cap)
    above = math.nextafter(end, math.inf)
    assert above - start > cap or Fraction(above) - Fraction(start) > Fraction(cap)


@pytest.mark.parametrize('constructor', [response._deadline, native._deadline], ids=['parent', 'collector'])
@pytest.mark.parametrize('start,cap', [
    (-1., 60.), (math.nan, 60.), (math.inf, 60.), (-math.inf, 60.),
    (0., math.nan), (0., math.inf), (0., -math.inf), (0., 0.), (0., -1.),
    (sys.float_info.max, sys.float_info.max), (1e300, 60.), (float(2**56), 1.),
])
def test_invalid_or_unrepresentable_deadline_is_refused(
    constructor: Deadline, start: float, cap: float,
) -> None:
    with pytest.raises(ValueError):
        constructor(start, cap)


def test_e24_parent_uses_the_same_constructor_as_e23() -> None:
    assert trial._deadline is response._deadline
    for constructor in (response._deadline, native._deadline):
        assert constructor(0., math.ulp(0.)) == math.ulp(0.)


def _clock(monkeypatch: pytest.MonkeyPatch, value: list[float]) -> None:
    clock = SimpleNamespace(monotonic=lambda: value[0])
    for module in (response, trial, native, cli, derived):
        monkeypatch.setattr(module, 'time', clock)
    load_factory = trial._factory

    def clocked_artificial_factory(request: JsonRecord) -> native.Factory:
        # The byte-pinned fixture imports its own clock. Give that explicit
        # evaluator boundary the same clock as its actual collector and parent.
        factory = load_factory(request)
        assert callable(factory)
        monkeypatch.setitem(factory.__globals__, 'time', clock)
        return factory

    monkeypatch.setattr(trial, '_factory', clocked_artificial_factory)


def _request(tmp_path: Path, kind: str, start: float, budget: float) -> tuple[Path, JsonRecord]:
    # E24's fixture genuinely creates and closes its E23 evidence in cold children.
    # Only the ensuing monotonic-clock operand is controlled by these regressions.
    path, _ = _fixtures(tmp_path) if kind == 'E23' else _episode_fixture(tmp_path)
    value = cli._read(path)
    value.update(start_s=start, deadline_s=bounded_deadline(start, budget))
    path.write_bytes(cli._bytes(value))
    return path, value


@pytest.mark.parametrize('start', [500., 500.000000014, math.nextafter(512., -math.inf)])
@pytest.mark.parametrize('budget', [150., 10.])
def test_fractional_e23_actual_producer_and_auditor_accept_full_or_earlier_caps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, start: float, budget: float,
) -> None:
    path, request = _request(tmp_path, 'E23', start, budget)
    before = {name: Path(record['path']).read_bytes() for name, record in request['capsules'].items()}
    now = [start]
    _clock(monkeypatch, now)
    output = Path(request['output'])
    produced = response.run_phase('produce', path, output)
    assert produced['passed'], produced
    _assert_cap(start, produced['deadline_s'], 60.)
    assert produced['deadline_s'] <= request['deadline_s']
    if budget < 60:
        assert produced['deadline_s'] == request['deadline_s']
    saved_producer = (output / 'produce-completion.json').read_bytes()
    now[0] += .125
    checked = response.run_phase('audit', path, output)
    assert checked['passed'], checked
    _assert_cap(checked['start_s'], checked['deadline_s'], 60.)
    assert (output / 'produce-completion.json').read_bytes() == saved_producer
    report, audit = cli._read(output / 'report.json'), cli._read(output / 'audit.json')
    assert len(report['rows']) == audit['rows_checked'] == 13
    assert audit['columns_checked'] == 6
    assert report['scientific_acceptance'] is report['model_adopted'] is False
    assert before == {name: Path(record['path']).read_bytes() for name, record in request['capsules'].items()}


def _outward(start: float, cap: float) -> float:
    end = start + cap
    while end - start <= cap or Fraction(end) - Fraction(start) <= Fraction(cap):
        end = math.nextafter(end, math.inf)
    return end


def test_e23_outward_receipt_still_refuses_after_matching_claim_is_reidentified(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = 500.000000014
    path, request = _request(tmp_path, 'E23', start, 150.)
    now = [start]
    _clock(monkeypatch, now)
    output = Path(request['output'])
    produced = response.run_phase('produce', path, output)
    assert produced['passed'], produced
    produced['deadline_s'] = _outward(start, 60.)
    (output / 'produce-completion.json').write_bytes(cli._bytes(produced))
    claim = cli._read(output / 'produce-claim.json')
    claim['deadline_s'] = produced['deadline_s']
    (output / 'produce-claim.json').write_bytes(cli._bytes(claim))
    report = (output / 'report.json').read_bytes()
    now[0] += .125
    checked = response.run_phase('audit', path, output)
    assert checked['passed'] is False
    assert checked['first_error'] == 'ValueError: E23 successful producer evidence required'
    assert (output / 'report.json').read_bytes() == report
    assert not (output / 'audit.json').exists()


@pytest.mark.parametrize('kind,full_budget', [('E23', 150.), ('E24', 420.)])
@pytest.mark.parametrize('start', [500.000000014, math.nextafter(512., -math.inf)])
@pytest.mark.parametrize('earlier_caller', [False, True])
def test_fractional_parent_runs_actual_phases_with_original_auditors_and_real_timers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, full_budget: float,
    start: float, earlier_caller: bool,
) -> None:
    budget = 10. if earlier_caller else full_budget
    path, request = _request(tmp_path, kind, start, budget)
    module: ModuleType = response if kind == 'E23' else trial
    phases = ('produce', 'audit') if kind == 'E23' else trial._PHASES
    caps = {'produce': 60., 'audit': 60.} if kind == 'E23' else trial._CAPS
    before = {name: Path(record['path']).read_bytes() for name, record in request['capsules'].items()}
    now, observed = [start], []
    _clock(monkeypatch, now)
    output = Path(request['output'])

    def actual_phase_in_process(
        command: list[str], stdout: Path, stderr: Path, deadline: float, logs: object,
    ) -> JsonRecord:
        # Replace process creation only. Actual request/source/bundle admission,
        # predictors, collector with artificial factory, auditors and writes execute.
        phase = command[5]
        assert phase == phases[len(observed)]
        assert command == [sys.executable, '-I', '-B', '-m', module.MODULE, phase,
                           str(path.resolve()), str(output.resolve())]
        assert signal.getitimer(signal.ITIMER_REAL)[0] > 0
        _assert_cap(now[0], deadline, caps[phase])
        completed = module.run_phase(phase, path, output)
        assert completed['passed'], completed
        _assert_cap(completed['start_s'], completed['deadline_s'], caps[phase])
        assert completed['deadline_s'] <= request['deadline_s']
        stdout.write_bytes(cli._bytes(completed))
        observed.append(phase)
        now[0] += .125
        return {'exit_code': 0, 'artificial_process_boundary': True}

    monkeypatch.setattr(cli, '_watch_worker', actual_phase_in_process)
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    completed = module.run_episode(path, output)
    assert (signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)) == previous
    assert completed['passed'], completed
    assert observed == list(phases)
    _assert_cap(start, completed['deadline_s'], full_budget)
    if earlier_caller:
        assert completed['deadline_s'] == request['deadline_s']
    for phase in phases:
        parent = cli._read(output / f'{phase}-parent.json')
        _assert_cap(parent['start_s'], parent['deadline_s'], caps[phase])
    if kind == 'E24':
        raw, audit = cli._read(output / 'result.json'), cli._read(output / 'result-audit.json')
        assert raw['objective_evaluations'] == 3
        assert raw['attempted_arcs'] == raw['completed_arcs'] == audit['attempted_arcs_checked'] == 9
        assert audit['passed'] and audit['rows_checked'] == 3
    else:
        assert cli._read(output / 'audit.json')['rows_checked'] == 13
    assert before == {name: Path(record['path']).read_bytes() for name, record in request['capsules'].items()}


@pytest.mark.parametrize('field,start_field,cap', [
    ('deadline_s', 'started_monotonic_s', 180.),
    ('preparation_deadline_s', 'preparation_started_monotonic_s', 60.),
    ('collection_deadline_s', 'collection_started_monotonic_s', 120.),
])
def test_original_independent_trial_auditor_keeps_valid_readback_and_outward_refusal(
    field: str, start_field: str, cap: float,
) -> None:
    bundle = _bundle()
    proposal = _proposal(bundle)
    result = _result(bundle, proposal)
    # Integer-start records retain the pre-patch exact deadline words/schema.
    assert result['deadline_s'] == 680. and result['preparation_deadline_s'] == 560.
    saved = cli._bytes(result)
    checked = audit_result(bundle, proposal, json.loads(saved))
    assert checked['passed'] and checked['rows_checked'] == 3
    assert checked['attempted_arcs_checked'] == 9
    damaged = deepcopy(result)
    damaged[field] = _outward(damaged[start_field], cap)
    with pytest.raises(ValueError, match='native60/120/180 caps'):
        audit_result(bundle, proposal, damaged)
    assert cli._bytes(result) == saved

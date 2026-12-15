"""ADR0394 method dispatch preserves legacy clocks and strict schema joins."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import signal
import time
from typing import Any

import pytest
from space_nav import research_native_closure_cli as supervisor
from space_nav import research_orbit_cli as orbit
from space_nav import research_sensitivity_cli as cli
from space_nav.research_sensitivity_derived import _episode_watchdog
from test_research_orbit_locality_supervision import _protocol as legacy_protocol

_SPAN = 'native-trf-lsmr-locality-span-v1'
_TARGETING = 'native-trf-lsmr-free-mars-phase-v1'
_LOCALITY = 'native-fixed-center-secant-locality-v1'
_CAPS = {'orbit-native': 1320., 'orbit-audit': 60., 'total': 1500.}


def _protocol(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, elapsed_s: float = 121.,
    wrong_schema: str | None = None, reductions: dict[str, float] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]], Path]:
    """Exercise the shared real parent receipt loop with artificial protocol workers."""
    real_clock = time.monotonic
    advanced_s = [0.]
    monkeypatch.setattr(time, 'monotonic', lambda: real_clock() + advanced_s[0])
    entered = time.monotonic()
    started = entered - 100.
    request = {'method': _SPAN, 'data_profile': 'synthetic-qualification',
               'start_s': started, 'deadline_s': supervisor._deadline(started, 1500.),
               'source_sha256': {'manufactured-source': 'a' * 64}, 'output': str(tmp_path / 'episode')}
    path = tmp_path / 'protocol-request.json'
    path.write_bytes(cli._bytes(request))
    output = Path(request['output'])
    pin = cli._digest(path)
    observed: list[dict[str, Any]] = []
    monkeypatch.setattr(orbit, '_request', lambda *args, **kwargs: request)
    monkeypatch.setattr(orbit, '_sources', lambda request: None)

    def admission(request: dict[str, Any], pin: str, output: Path,
                  phase_start_s: float, native_deadline_s: float) -> Any:
        observed.append({'preparation_deadline_s': supervisor._deadline(request['start_s'], 120.),
                         'native_deadline_s': native_deadline_s,
                         'initial_alarm_s': signal.getitimer(signal.ITIMER_REAL)[0]})

        def release() -> float:
            signal.setitimer(signal.ITIMER_REAL, max(1e-9, native_deadline_s - time.monotonic()))
            return native_deadline_s

        return release

    monkeypatch.setattr(orbit, '_native_admission_deadline', admission)

    def worker(command: Any, stdout: Path, stderr: Path, deadline_s: float, logs: Any,
               *, deadline_provider: Any = None) -> dict[str, Any]:
        phase = command[-3]
        began = time.monotonic()
        observed.append({'phase': phase, 'deadline_s': deadline_s})
        if phase == 'orbit-native':
            assert deadline_provider() == deadline_s
            advanced_s[0] = elapsed_s
            schema = 'ariadna-e29-span-result-v1'
            raw = {'schema': 'ariadna-e29-native-result-v1' if wrong_schema == 'result' else schema, 'method': _SPAN,
                   'status': 'completed', 'first_error': None, 'qualification_only': True}
        else:
            assert deadline_provider is None
            schema = 'ariadna-e29-span-audit-v1'
            raw = {'schema': 'ariadna-e29-audit-v1' if wrong_schema == 'audit' else schema, 'method': _SPAN,
                   'passed': True, 'qualification_only': True}
        orbit._write_evidence(output / orbit.FILES[phase], raw)
        orbit._write_evidence(output / (phase + '-claim.json'), {
            'schema': 'ariadna-e29-claim-v1', 'phase': phase,
            'request_sha256': pin, 'start_s': began, 'deadline_s': deadline_s})
        receipt = {'schema': 'ariadna-e29-phase-v1', 'phase': phase, 'passed': True,
                   'first_error': None, 'request_sha256': pin,
                   'report_sha256': cli._digest(output / orbit.FILES[phase]), 'start_s': began,
                   'finished_s': time.monotonic(), 'deadline_s': deadline_s,
                   'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256'],
                   'qualification_only': True}
        orbit._write_evidence(output / (phase + '-completion.json'), receipt)
        stdout.write_bytes(cli._bytes(receipt))
        return {'exit_code': 0, 'elapsed_s': time.monotonic() - began}

    monkeypatch.setattr(cli, '_watch_worker', worker)
    state = {'deadline_s': request['deadline_s'], 'claimed': False}
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    with _episode_watchdog(state['deadline_s']):
        preparation = supervisor._deadline(request['start_s'], 120.)
        signal.setitimer(signal.ITIMER_REAL, max(1e-9, preparation - time.monotonic()))
        result = supervisor._run_episode(path, output, entered, reductions or _CAPS, state, orbit=True)
    assert signal.getsignal(signal.SIGALRM) == previous[0]
    assert signal.getitimer(signal.ITIMER_REAL) == previous[1]
    return result, observed, output


def test_span_envelope_is_legacy_sized_without_changing_other_methods() -> None:
    assert supervisor._orbit_caps(_SPAN) == _CAPS
    assert supervisor._orbit_caps(_TARGETING) == _CAPS
    assert supervisor._orbit_caps(_LOCALITY) == {'orbit-native': 7200., 'orbit-audit': 60., 'total': 7500.}
    selected = supervisor._orbit_caps(_SPAN)
    selected['total'] = 99999.
    assert supervisor._orbit_caps(_SPAN) == orbit.CAPS == _CAPS


def test_span_supervisor_passes_beyond_preparation_without_resetting_original_clocks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, observed, output = _protocol(tmp_path, monkeypatch)
    request = cli._read(tmp_path / 'protocol-request.json')
    assert result['passed'] and result['first_error'] is None
    assert observed[0]['preparation_deadline_s'] == supervisor._deadline(request['start_s'], 120.)
    assert 0 < observed[0]['initial_alarm_s'] <= 20.
    assert observed[0]['native_deadline_s'] == supervisor._deadline(request['start_s'], 1320.)
    assert result['finished_s'] > supervisor._deadline(request['start_s'], 120.)
    assert result['deadline_s'] == request['deadline_s']
    assert result['qualification_only'] and not result['scientific_acceptance']
    assert cli._read(output / 'episode-completion.json') == result


def test_span_supervisor_refuses_native_return_after_original1320_seconds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, observed, output = _protocol(tmp_path, monkeypatch, elapsed_s=1300.)
    request = cli._read(tmp_path / 'protocol-request.json')
    assert not result['passed'] and 'TimeoutError' in result['first_error']
    assert observed[0]['native_deadline_s'] == supervisor._deadline(request['start_s'], 1320.)
    assert len(result['phases']) == 1 and not (output / 'orbit-audit-claim.json').exists()
    assert (output / 'orbit-native-veto.json').exists()


@pytest.mark.parametrize('wrong_schema', ['result', 'audit'])
def test_span_supervision_rejects_legacy_result_or_audit_schema(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wrong_schema: str,
) -> None:
    result, _, _ = _protocol(tmp_path, monkeypatch, elapsed_s=1., wrong_schema=wrong_schema)
    assert not result['passed']
    expected = 'complete evidence audit' if wrong_schema == 'audit' else 'partial native attempt'
    assert expected in result['first_error']


@pytest.mark.parametrize('key', list(_CAPS))
def test_span_shared_supervisor_cannot_expand_fixed_envelope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, key: str,
) -> None:
    caps = deepcopy(_CAPS)
    caps[key] += 1.
    with pytest.raises(ValueError, match='only smaller fixed-method orbit caps permitted'):
        _protocol(tmp_path, monkeypatch, reductions=caps)
    assert not (tmp_path / 'episode').exists()


def test_span_smaller_injected_caps_remain_effective(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    caps = {'orbit-native': 120., 'orbit-audit': 10., 'total': 140.}
    result, observed, _ = _protocol(tmp_path, monkeypatch, elapsed_s=1., reductions=caps)
    assert result['passed']
    assert result['deadline_s'] == supervisor._deadline(result['start_s'], 140.)
    assert observed[0]['native_deadline_s'] == result['phases'][0]['deadline_s']
    for phase in result['phases']:
        assert phase['deadline_s'] == min(supervisor._deadline(phase['start_s'], caps[phase['phase']]),
                                          result['deadline_s'])


@pytest.mark.parametrize('method', [_TARGETING, _LOCALITY])
def test_legacy_protocol_remains_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: str,
) -> None:
    result, _, _ = legacy_protocol(tmp_path, monkeypatch, method=method, elapsed_s=1.)
    assert result['passed'] and result['first_error'] is None

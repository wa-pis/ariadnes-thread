"""Method-aware shared supervision with artificial clocks and protocol workers."""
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

_TARGETING = 'native-trf-lsmr-free-mars-phase-v1'
_LOCALITY = 'native-fixed-center-secant-locality-v1'


@pytest.mark.parametrize(('method', 'expected'), [
    (_TARGETING, {'orbit-native': 1320., 'orbit-audit': 60., 'total': 1500.}),
    (_LOCALITY, {'orbit-native': 7200., 'orbit-audit': 60., 'total': 7500.}),
])
def test_supervisor_selects_only_fixed_method_envelopes(method: str, expected: dict[str, float]) -> None:
    selected = supervisor._orbit_caps(method)
    assert selected == expected
    selected['total'] = 99999.
    assert supervisor._orbit_caps(method) == expected
    assert orbit.CAPS == {'orbit-native': 1320., 'orbit-audit': 60., 'total': 1500.}


@pytest.mark.parametrize('method', ['', 'unlimited', 'native-fixed-center-secant-locality-v2'])
def test_supervisor_refuses_unknown_method_envelopes(method: str) -> None:
    with pytest.raises(ValueError, match='unknown fixed orbit supervision method'):
        supervisor._orbit_caps(method)


def _protocol(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, method: str = _LOCALITY,
    elapsed_s: float = 2000., wrong_schema: str | None = None,
    caps_override: dict[str, float] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]], Path]:
    """Use actual shared parent receipt checks; no scientific rows or factory."""
    real_clock = time.monotonic
    advanced_s = [0.]
    monkeypatch.setattr(time, 'monotonic', lambda: real_clock()+advanced_s[0])
    start = time.monotonic()
    caps = supervisor._orbit_caps(method)
    request = {'method': method, 'data_profile': 'synthetic-qualification',
               'start_s': start-100., 'deadline_s': supervisor._deadline(start-100., caps['total']),
               'source_sha256': {'manufactured-source': 'a'*64}, 'output': str(tmp_path/'episode')}
    path = tmp_path/'protocol-request.json'
    path.write_bytes(cli._bytes(request))
    output = Path(request['output'])
    pin = cli._digest(path)
    observed: list[dict[str, Any]] = []
    monkeypatch.setattr(orbit, '_request', lambda *args, **kwargs: request)
    monkeypatch.setattr(orbit, '_sources', lambda request: None)

    def admission(
        request: dict[str, Any], pin: str, output: Path, phase_start_s: float, native_deadline_s: float,
    ) -> Any:
        # The provider is an injected protocol boundary here; its full receipt
        # authentication is exercised by the maintained cold-entry tests.
        original_preparation = supervisor._deadline(request['start_s'],120.)
        observed.append({'preparation_deadline_s': original_preparation,
                         'native_deadline_s': native_deadline_s,
                         'initial_alarm_s': signal.getitimer(signal.ITIMER_REAL)[0]})

        def release() -> float:
            signal.setitimer(signal.ITIMER_REAL, max(1e-9, native_deadline_s-time.monotonic()))
            return native_deadline_s

        return release

    monkeypatch.setattr(orbit, '_native_admission_deadline', admission)

    def worker(
        command: Any, stdout: Path, stderr: Path, deadline_s: float, logs: Any,
        *, deadline_provider: Any = None,
    ) -> dict[str, Any]:
        phase = command[-3]
        began = time.monotonic()
        observed.append({'phase': phase, 'deadline_s': deadline_s})
        if phase == 'orbit-native':
            assert deadline_provider() == deadline_s
            advanced_s[0] = elapsed_s
            schema = 'ariadna-e29-locality-result-v1' if method == _LOCALITY else 'ariadna-e29-native-result-v1'
            raw = {'schema': 'wrong' if wrong_schema == 'result' else schema,
                   'status': 'completed', 'first_error': None, 'qualification_only': True}
        else:
            assert deadline_provider is None
            schema = 'ariadna-e29-locality-audit-v1' if method == _LOCALITY else 'ariadna-e29-audit-v1'
            raw = {'schema': 'wrong' if wrong_schema == 'audit' else schema,
                   'passed': True, 'qualification_only': True}
        orbit._write_evidence(output/orbit.FILES[phase], raw)
        orbit._write_evidence(output/(phase+'-claim.json'), {'schema': 'ariadna-e29-claim-v1',
            'phase': phase, 'request_sha256': pin, 'start_s': began, 'deadline_s': deadline_s})
        receipt = {'schema': 'ariadna-e29-phase-v1', 'phase': phase, 'passed': True,
                   'first_error': None, 'request_sha256': pin,
                   'report_sha256': cli._digest(output/orbit.FILES[phase]), 'start_s': began,
                   'finished_s': time.monotonic(), 'deadline_s': deadline_s,
                   'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256'],
                   'qualification_only': True}
        orbit._write_evidence(output/(phase+'-completion.json'), receipt)
        stdout.write_bytes(cli._bytes(receipt))
        return {'exit_code': 0, 'elapsed_s': time.monotonic()-began}

    monkeypatch.setattr(cli, '_watch_worker', worker)
    state = {'deadline_s': request['deadline_s'], 'claimed': False}
    previous = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    with _episode_watchdog(state['deadline_s']):
        preparation = supervisor._deadline(request['start_s'],120.)
        signal.setitimer(signal.ITIMER_REAL, max(1e-9, preparation-time.monotonic()))
        result = supervisor._run_episode(path, output, start, caps_override or caps, state, orbit=True)
    assert signal.getsignal(signal.SIGALRM) == previous[0]
    assert signal.getitimer(signal.ITIMER_REAL) == previous[1]
    return result, observed, output


def test_locality_supervisor_retains_original_preparation_and_larger_native_envelope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, observed, output = _protocol(tmp_path, monkeypatch)
    assert result['passed'] is True and result['first_error'] is None
    assert result['qualification_only'] is True and result['scientific_acceptance'] is False
    request = cli._read(tmp_path/'protocol-request.json')
    admission = observed[0]
    assert admission['preparation_deadline_s'] == supervisor._deadline(request['start_s'],120.)
    assert 0 < admission['initial_alarm_s'] <= 20.
    assert admission['native_deadline_s'] == supervisor._deadline(request['start_s'],7200.)
    assert [record['phase'] for record in observed[1:]] == list(orbit.PHASES)
    assert result['finished_s'] > request['start_s']+1500.
    assert result['deadline_s'] == request['deadline_s']
    assert cli._read(output/'episode-completion.json') == result


def test_legacy_supervisor_retains_native1320_and_refuses_a_later_worker_return(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, observed, output = _protocol(tmp_path, monkeypatch, method=_TARGETING, elapsed_s=1300.)
    request = cli._read(tmp_path/'protocol-request.json')
    assert result['passed'] is False and 'TimeoutError' in result['first_error']
    assert observed[0]['native_deadline_s'] == supervisor._deadline(request['start_s'],1320.)
    assert len(result['phases']) == 1 and not (output/'orbit-audit-claim.json').exists()
    assert (output/'orbit-native-veto.json').exists()


@pytest.mark.parametrize('method', [_TARGETING, _LOCALITY])
@pytest.mark.parametrize('wrong_schema', ['result', 'audit'])
def test_supervisor_refuses_crossed_or_unknown_result_schemas(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: str, wrong_schema: str,
) -> None:
    result, _, _ = _protocol(tmp_path, monkeypatch, method=method, elapsed_s=1., wrong_schema=wrong_schema)
    assert result['passed'] is False
    assert ('complete evidence audit' if wrong_schema == 'audit' else 'partial native attempt') in result['first_error']


@pytest.mark.parametrize('method', [_TARGETING, _LOCALITY])
@pytest.mark.parametrize('key', ['orbit-native', 'orbit-audit', 'total'])
def test_shared_supervisor_cannot_expand_a_fixed_method_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: str, key: str,
) -> None:
    caps = deepcopy(supervisor._orbit_caps(method))
    caps[key] += 1.
    with pytest.raises(ValueError, match='only smaller fixed-method orbit caps permitted'):
        _protocol(tmp_path, monkeypatch, method=method, caps_override=caps)
    assert not (tmp_path/'episode').exists()



def test_shared_supervisor_applies_smaller_total_and_phase_caps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    caps = {'orbit-native': 120., 'orbit-audit': 10., 'total': 140.}
    result, observed, _ = _protocol(tmp_path, monkeypatch, elapsed_s=50., caps_override=caps)
    assert result['passed'] is True
    assert result['deadline_s'] == supervisor._deadline(result['start_s'],140.)
    for phase in result['phases']:
        assert phase['deadline_s'] == min(supervisor._deadline(phase['start_s'],caps[phase['phase']]),
                                          result['deadline_s'])
    assert observed[0]['native_deadline_s'] == result['phases'][0]['deadline_s']

"""Epoch method supervision and truthful preflight failure joins, with no physics."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import signal
import time
from typing import Any

import pytest
from space_nav import research_native_closure_cli as supervisor
from space_nav import research_orbit_cli as entry
from space_nav import research_orbit_closure as producer
from space_nav import research_sensitivity_cli as cli
from space_nav.research_sensitivity_derived import _episode_watchdog
from test_research_orbit_closure import bundle as legacy_bundle
from test_research_orbit_locality_audit import bundle as locality_bundle
from test_research_orbit_span import bundle as span_bundle
import test_research_orbit_span_supervision as span_protocol

_METHODS = (entry.METHOD, entry.LOCALITY_METHOD, entry.SPAN_METHOD, entry.EPOCH_SPAN_METHOD)


def _bad_bundle(method: str, profile: str) -> dict[str, Any]:
    if method == entry.LOCALITY_METHOD:
        data = locality_bundle()
    elif method in entry.SPAN_METHODS:
        data = span_bundle()
        data.update(method=method, numerical_policy=producer.span_policy(method=method))
        if method == entry.EPOCH_SPAN_METHOD:
            data['inputs']['context']['candidate'] = {'departure_epoch_tdb_s': 0., 'arrival_epoch_tdb_s': 10000.}
    else:
        data = legacy_bundle()
    data['provenance'].update(data_profile=profile, campaign_start_s=time.monotonic())
    data['provenance']['preparation_deadline_s'] = supervisor._deadline(data['provenance']['campaign_start_s'], 120.)
    data['goal']['eccentricity'] = True
    return data


def _request(tmp_path: Path, method: str, profile: str, data: dict[str, Any]) -> tuple[Path, dict[str, Any]]:
    start = data['provenance']['campaign_start_s']
    request = {'method': method, 'data_profile': profile, 'start_s': start,
               'deadline_s': supervisor._deadline(start, supervisor._orbit_caps(method)['total']),
               'source_sha256': {'manufactured-source': 'a' * 64}, 'output': str(tmp_path / 'episode')}
    path = tmp_path / 'request.json'
    path.write_bytes(cli._bytes(request))
    return path, request


def _forbidden(*args: Any, **kwargs: Any) -> Any:
    raise AssertionError('preflight reached a scientific/factory/solver boundary')


@pytest.mark.parametrize('method', _METHODS)
@pytest.mark.parametrize('profile', ['retained', 'synthetic-qualification'])
def test_failed_phase_publishes_original_profile_and_error_before_any_science(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: str, profile: str,
) -> None:
    data = _bad_bundle(method, profile)
    path, request = _request(tmp_path, method, profile, data)
    output = Path(request['output'])
    output.mkdir()
    pin = cli._digest(path)
    entry._write_evidence(output / 'episode-claim.json', {'schema': 'ariadna-e29-episode-claim-v1',
                          'request_sha256': pin, 'output': str(output)})
    monkeypatch.setattr(entry, '_request', lambda *args, **kwargs: request)
    monkeypatch.setattr(entry, '_sources', lambda *args: None)
    monkeypatch.setattr(entry, 'load_bundle', lambda *args, **kwargs: data)
    monkeypatch.setattr(entry, '_factory', _forbidden)
    monkeypatch.setattr(producer.orbit, 'initialize', _forbidden)
    before = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)
    result = entry.run_phase('orbit-native', path, output)
    assert (signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)) == before
    raw = cli._read(output / entry.FILES['orbit-native'])
    assert raw['qualification_only'] is (profile == 'synthetic-qualification')
    assert raw['status'] == 'preflight-refused' and raw['first_error']
    assert raw['bundle_sha256'] == sha256(cli._bytes(data)).hexdigest()
    assert result['passed'] is False and result['first_error'] == raw['first_error']
    assert result['report_sha256'] == cli._digest(output / entry.FILES['orbit-native'])
    assert raw['rows'] == [] and raw['native_evaluations'] == raw['solver_calls'] == 0
    assert not (output / entry.ADMISSION).exists() and not (output / 'orbit-audit-claim.json').exists()


def test_secondary_profile_error_cannot_hide_or_relabel_the_primary_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    data = _bad_bundle(entry.METHOD, 'synthetic-qualification')
    path, request = _request(tmp_path, entry.METHOD, 'retained', data)
    output = Path(request['output'])
    output.mkdir()
    entry._write_evidence(output / 'episode-claim.json', {'schema': 'ariadna-e29-episode-claim-v1',
                          'request_sha256': cli._digest(path), 'output': str(output)})
    monkeypatch.setattr(entry, '_request', lambda *args, **kwargs: request)
    monkeypatch.setattr(entry, '_sources', lambda *args: None)
    monkeypatch.setattr(entry, 'load_bundle', lambda *args, **kwargs: data)
    monkeypatch.setattr(entry, '_factory', _forbidden)
    result = entry.run_phase('orbit-native', path, output)
    raw = cli._read(output / entry.FILES['orbit-native'])
    assert raw['qualification_only'] is True and result['qualification_only'] is False
    assert not result['passed'] and result['first_error'] == raw['first_error']
    assert 'data profile' in result['administrative_error']
    assert result['report_sha256'] == cli._digest(output / entry.FILES['orbit-native'])


def _refusal_protocol(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: str, profile: str, damage: str = '',
) -> tuple[dict[str, Any], dict[str, Any], Path]:
    data = _bad_bundle(method, profile)
    path, request = _request(tmp_path, method, profile, data)
    output = Path(request['output'])
    pin = cli._digest(path)
    monkeypatch.setattr(entry, '_request', lambda *args, **kwargs: request)
    monkeypatch.setattr(entry, '_sources', lambda *args: None)
    monkeypatch.setattr(entry, 'load_bundle', lambda *args, **kwargs: data)
    monkeypatch.setattr(producer.orbit, 'initialize', _forbidden)
    raw: dict[str, Any] = {}

    def worker(command: Any, stdout: Path, stderr: Path, deadline_s: float, logs: Any,
               *, deadline_provider: Any = None) -> dict[str, Any]:
        assert command[-3] == 'orbit-native', 'refusal dispatched an ordinary audit'
        began = time.monotonic()
        collect = producer.collect_locality if method == entry.LOCALITY_METHOD else producer.solve
        raw.update(collect(data, factory=_forbidden, deadline_s=deadline_s))
        entry._write_evidence(output / entry.FILES['orbit-native'], raw)
        claim = {'schema': 'ariadna-e29-claim-v1', 'phase': 'orbit-native', 'request_sha256': pin,
                 'start_s': began, 'deadline_s': deadline_s}
        receipt = {'schema': 'ariadna-e29-phase-v1', 'phase': 'orbit-native', 'passed': False,
                   'first_error': raw['first_error'], 'request_sha256': pin,
                   'report_sha256': cli._digest(output / entry.FILES['orbit-native']), 'start_s': began,
                   'finished_s': time.monotonic(), 'deadline_s': deadline_s,
                   'episode_deadline_s': request['deadline_s'], 'source_sha256': request['source_sha256'],
                   'qualification_only': profile == 'synthetic-qualification'}
        if damage == 'request':
            receipt['request_sha256'] = '0' * 64
        elif damage == 'source':
            receipt['source_sha256'] = {'changed-source': '0' * 64}
        elif damage == 'profile':
            receipt['qualification_only'] = not receipt['qualification_only']
        elif damage == 'claim':
            claim['request_sha256'] = '0' * 64
        elif damage == 'error':
            receipt['first_error'] = 'forged failure'
        elif damage == 'report':
            receipt['report_sha256'] = '0' * 64
        elif damage == 'administrative':
            receipt['administrative_error'] = 'original error must remain unauditable'
        entry._write_evidence(output / 'orbit-native-claim.json', claim)
        entry._write_evidence(output / 'orbit-native-completion.json', receipt)
        stdout.write_bytes(cli._bytes({**receipt, 'passed': True} if damage == 'stdout' else receipt))
        if damage == 'missing-receipt':
            (output / 'orbit-native-completion.json').unlink()
        return {'exit_code': 2, 'elapsed_s': time.monotonic() - began}

    monkeypatch.setattr(cli, '_watch_worker', worker)
    caps = supervisor._orbit_caps(method)
    start = time.monotonic()
    state = {'deadline_s': request['deadline_s'], 'claimed': False}
    with _episode_watchdog(state['deadline_s']):
        result = supervisor._run_episode(path, output, start, caps, state, orbit=True)
    return result, raw, output


@pytest.mark.parametrize('method', _METHODS)
@pytest.mark.parametrize('profile', ['retained', 'synthetic-qualification'])
def test_authenticated_parent_failure_preserves_child_error_and_skips_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: str, profile: str,
) -> None:
    result, raw, output = _refusal_protocol(tmp_path, monkeypatch, method, profile)
    assert result['passed'] is False and result['first_error'] == raw['first_error']
    assert result['qualification_only'] is (profile == 'synthetic-qualification')
    assert len(result['phases']) == 1 and result['phases'][0]['process']['exit_code'] == 2
    assert (output / 'orbit-native-parent.json').is_file()
    assert not (output / entry.ADMISSION).exists() and not (output / 'orbit-audit-claim.json').exists()
    assert not result['scientific_acceptance'] and not result['model_adopted']


@pytest.mark.parametrize('damage', ['request', 'source', 'profile', 'claim', 'error', 'report',
                                    'stdout', 'missing-receipt', 'administrative'])
def test_tampered_failed_receipts_never_propagate_as_authenticated_or_successful(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, damage: str,
) -> None:
    result, raw, output = _refusal_protocol(tmp_path, monkeypatch, entry.EPOCH_SPAN_METHOD,
                                          'synthetic-qualification', damage)
    assert not result['passed'] and result['first_error'] != raw['first_error']
    assert not result['scientific_acceptance'] and len(result['phases']) == 1
    assert not (output / 'orbit-native-parent.json').exists() and not (output / 'orbit-audit-claim.json').exists()


@pytest.mark.parametrize('elapsed', [121., 1300.])
def test_epoch_supervision_uses_original_preparation_and_native_clocks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, elapsed: float,
) -> None:
    monkeypatch.setattr(span_protocol, '_SPAN', entry.EPOCH_SPAN_METHOD)
    result, observed, _ = span_protocol._protocol(tmp_path, monkeypatch, elapsed_s=elapsed)
    request = cli._read(tmp_path / 'protocol-request.json')
    assert request['method'] == entry.EPOCH_SPAN_METHOD
    assert observed[0]['preparation_deadline_s'] == supervisor._deadline(request['start_s'], 120.)
    assert observed[0]['native_deadline_s'] == supervisor._deadline(request['start_s'], 1320.)
    assert result['passed'] is (elapsed == 121.)


@pytest.mark.parametrize('key', ['orbit-native', 'orbit-audit', 'total'])
def test_epoch_caps_cannot_expand_or_mutate_legacy_caps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, key: str,
) -> None:
    monkeypatch.setattr(span_protocol, '_SPAN', entry.EPOCH_SPAN_METHOD)
    caps = deepcopy(supervisor._orbit_caps(entry.EPOCH_SPAN_METHOD))
    assert caps == supervisor._orbit_caps(entry.SPAN_METHOD) == entry.CAPS
    caps[key] += 1.
    with pytest.raises(ValueError, match='only smaller fixed-method orbit caps permitted'):
        span_protocol._protocol(tmp_path, monkeypatch, reductions=caps)
    assert not (tmp_path / 'episode').exists()


@pytest.mark.parametrize('requested,reported', [
    (entry.EPOCH_SPAN_METHOD, entry.SPAN_METHOD),
    (entry.SPAN_METHOD, entry.EPOCH_SPAN_METHOD),
])
def test_shared_span_schemas_cannot_masquerade_as_the_other_method(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, requested: str, reported: str,
) -> None:
    monkeypatch.setattr(span_protocol, '_SPAN', requested)
    write = entry._write_evidence

    def changed_method(path: Path, value: Any) -> None:
        if type(value) is dict and value.get('schema') in (
            'ariadna-e29-span-result-v1', 'ariadna-e29-span-audit-v1',
        ):
            value = {**value, 'method': reported}
        write(path, value)

    monkeypatch.setattr(entry, '_write_evidence', changed_method)
    result, _, output = span_protocol._protocol(tmp_path, monkeypatch)
    assert cli._read(tmp_path / 'protocol-request.json')['method'] == requested
    for phase in entry.PHASES:
        assert cli._read(output / entry.FILES[phase])['method'] == reported
        assert cli._read(output / (phase + '-completion.json'))['passed'] is True
    assert not result['passed'] and 'E29 span method join' in result['first_error']
    assert not result['scientific_acceptance'] and not result['model_adopted']

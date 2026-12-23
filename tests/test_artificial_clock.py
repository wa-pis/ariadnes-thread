"""Adversarial binary64 clock inputs leave the original admission caps strict."""
from __future__ import annotations

from fractions import Fraction
import math
from pathlib import Path
from types import SimpleNamespace

import pytest

from artificial_clock import bounded_deadline
from space_nav import research_central_response_cli as response
from space_nav import research_central_trial_cli as trial
from space_nav import research_sensitivity_cli as cli


@pytest.mark.parametrize('limit', [60., 120., 150., 180., 420.])
@pytest.mark.parametrize('start', [500., 500.000000014, math.nextafter(512., -math.inf), 1e6])
def test_artificial_deadline_rounds_inward_exactly(start: float, limit: float) -> None:
    deadline = bounded_deadline(start, limit)
    assert start < deadline and deadline - start <= limit
    assert Fraction(deadline) - Fraction(start) <= Fraction(limit)
    assert Fraction(math.nextafter(deadline, math.inf)) - Fraction(start) > Fraction(limit)


def _request(tmp_path: Path, limit: float, deadline: float) -> Path:
    identity = {'path': str(tmp_path / 'artificial-only'), 'sha256': '0' * 64}
    request = {
        'schema': 'ariadna-e23-request-v1' if limit == 150. else 'ariadna-e24-request-v1',
        'capsules': {role: identity for role in response._SCHEMAS},
        'source_sha256': {}, 'output': str(tmp_path / 'output'),
        'start_s': 500., 'deadline_s': deadline,
    }
    if limit == 420.:
        request['capsules']['central'] = identity
        request['native_factory'] = identity
    path = tmp_path / 'artificial-request.json'
    path.write_bytes(cli._bytes(request))
    return path


@pytest.mark.parametrize('limit', [150., 420.])
@pytest.mark.parametrize('direction', [-1, 0, 1])
def test_actual_request_admission_retains_exact_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, limit: float, direction: int,
) -> None:
    module = response if limit == 150. else trial
    deadline = 500. + limit
    if direction:
        deadline = math.nextafter(deadline, math.inf if direction > 0 else -math.inf)
    clock = SimpleNamespace(monotonic=lambda: 501.)
    monkeypatch.setattr(module, 'time', clock)
    monkeypatch.setattr(cli, 'time', clock)
    path = _request(tmp_path, limit, deadline)
    if direction > 0:
        message = 'E23 original total clock' if limit == 150. else 'E23 original E24 clock'
        with pytest.raises(ValueError, match='^' + message + '$'):
            module._request(path, verify_sources=False)
    else:
        assert module._request(path, verify_sources=False)['deadline_s'] == deadline


@pytest.mark.parametrize('limit', [150., 420.])
def test_actual_request_admission_rejects_expired_deadline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, limit: float,
) -> None:
    module = response if limit == 150. else trial
    deadline = bounded_deadline(500., limit)
    clock = SimpleNamespace(monotonic=lambda: deadline)
    monkeypatch.setattr(module, 'time', clock)
    monkeypatch.setattr(cli, 'time', clock)
    path = _request(tmp_path, limit, deadline)
    error = TimeoutError if limit == 150. else ValueError
    message = 'original phase deadline exhausted' if limit == 150. else 'E23 original E24 clock'
    with pytest.raises(error, match='^' + message + '$'):
        module._request(path, verify_sources=False)


def test_unrounded_artificial_request_reproduces_original_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = 500.000000014
    assert (start + 150.) - start == 150.00000000000006
    path = _request(tmp_path, 150., start + 150.)
    value = cli._read(path)
    value['start_s'] = start
    path.write_bytes(cli._bytes(value))
    monkeypatch.setattr(response, 'time', SimpleNamespace(monotonic=lambda: start + 1.))
    with pytest.raises(ValueError, match='^E23 original total clock$'):
        response._request(path, verify_sources=False)
    value['deadline_s'] = bounded_deadline(start, 150.)
    path.write_bytes(cli._bytes(value))
    monkeypatch.setattr(cli, 'time', SimpleNamespace(monotonic=lambda: start + 1.))
    assert response._request(path, verify_sources=False)['deadline_s'] == value['deadline_s']

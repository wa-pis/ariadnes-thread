"""Independent injected native-adapter checks; no SPICE or propagation."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import time
from types import SimpleNamespace
from typing import Any
import json

import pytest

from space_nav import research_sensitivity_native as native
from space_nav.research import ResearchProgress
from space_nav.research_precision_profiles import EXPLICIT_PROFILE_IDS, get_profile
from space_nav.research_propagation import _COVERAGE
from test_research_sensitivity_native import _inputs, _api, _sha


def precision_case(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, fail: str = '') -> tuple[dict[str, Any], dict[str, str], list[object]]:
    inputs = _inputs(tmp_path)
    repo = Path(inputs['native']['repository'])
    sources = inputs['native']['prior']['source_sha256']
    overrides = {}
    for index, name in enumerate(('research.py', 'research_propagation.py')):
        old = sources.pop(f'physical_{index}.py')
        path = repo/'src/space_nav'/name
        path.write_text(f'# artificial {index}\n')
        assert _sha(path.read_bytes()) == old
        sources[name] = old
        path.write_text(f'# qualified numerical extension {index}\n')
        overrides[str(path)] = _sha(path.read_bytes())
    monkeypatch.setattr(native, 'load_retained_inputs', lambda *args: deepcopy(inputs))
    calls = _api(monkeypatch, inputs, fail=fail)
    api = native._dependencies()
    original = api.compose

    def compose(*args: Any, explicit_profile: Any, **kwargs: Any) -> SimpleNamespace:
        assert kwargs['tighter'] is False
        kwargs['tighter'] = True
        result = original(*args, **kwargs)
        controls = args[5]
        start, end = 100., 1100.
        result.profile = explicit_profile.profile_id
        result.integrator_settings_json = json.dumps(explicit_profile.settings())
        result.boundaries = [SimpleNamespace(position_m=(1., 2., 3.), velocity_m_s=(4., 5., 6.), epoch_tdb_s=epoch, label=label)
            for epoch, label in zip((start, start+controls[2], end-controls[5], end),
                ('departure-ignition', 'departure-cutoff', 'arrival-ignition', 'arrival-cutoff'))]
        result.boundary_masses_kg = [100., 95., 95., 90.]
        result.checked_state_count = 29
        result.check_coverage = _COVERAGE
        result.progress = ResearchProgress(3, 3)
        return result
    api.compose = compose
    return inputs, overrides, calls


@pytest.mark.parametrize('profile_id', EXPLICIT_PROFILE_IDS)
def test_precision_reuses_engine_and_preserves_original_ancestry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, profile_id: str) -> None:
    inputs, overrides, calls = precision_case(tmp_path, monkeypatch)
    original = deepcopy(inputs)
    deadline = time.monotonic()+10
    evaluate, verify = native.prepare_precision_trial(inputs, deadline, numerical_source_sha256=overrides)
    row = {'index': 0, 'profile': profile_id, 'controls_hex': [float(v).hex() for v in (0, 0, 50, 0, 0, 50)]}
    evaluate(row, deadline)
    verify(deadline)
    assert inputs == original
    assert row['actual_profile'] == profile_id and row['settings'] == get_profile(profile_id).settings()
    assert row['boundary_epochs_tdb_s'] == [100., 150., 1050., 1100.]
    assert row['boundary_labels'] == ['departure-ignition', 'departure-cutoff', 'arrival-ignition', 'arrival-cutoff']
    assert row['environment_inventory'] == inputs['context']['environment']
    assert row['checked_state_count'] == 29 and row['check_coverage'] == _COVERAGE
    assert row['progress'] == {'attempted_arcs': 3, 'completed_arcs': 3, 'continuous_safety_verified': False}
    assert row['event_coverage']['complete'] and row['checked_arc_count'] == 3
    assert (row['control_attempts'], row['attempted_arcs'], row['completed_arcs']) == (1, 3, 3)
    assert len([item for item in calls if isinstance(item, tuple) and item[0] == 'compose']) == 1


def test_legacy_admission_still_refuses_two_changed_original_sources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs, _, calls = precision_case(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match='pinned file changed'):
        native.prepare_trial(inputs, time.monotonic()+10)
    assert not calls


@pytest.mark.parametrize('change', ['missing', 'extra', 'wrong', 'basename', 'none'])
def test_precision_refuses_invalid_override_before_native(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str) -> None:
    inputs, overrides, calls = precision_case(tmp_path, monkeypatch)
    altered: Any = dict(overrides)
    if change == 'missing':
        altered.pop(next(iter(altered)))
    elif change == 'extra':
        altered['not-allowed.py'] = '0'*64
    elif change == 'wrong':
        altered[next(iter(altered))] = '0'*64
    elif change == 'basename':
        altered = {Path(key).name: value for key, value in altered.items()}
    else:
        altered = None
    with pytest.raises(ValueError):
        native.prepare_precision_trial(inputs, time.monotonic()+10, numerical_source_sha256=altered)
    assert not calls


def test_precision_partial_failure_keeps_budget_origin_counts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs, overrides, _ = precision_case(tmp_path, monkeypatch, fail='native')
    evaluate, verify = native.prepare_precision_trial(inputs, time.monotonic()+10, numerical_source_sha256=overrides)
    row = {'index': 0, 'profile': EXPLICIT_PROFILE_IDS[1], 'controls_hex': [float(v).hex() for v in (0, 0, 50, 0, 0, 50)]}
    with pytest.raises(RuntimeError, match='artificial native failure'):
        evaluate(row, time.monotonic()+10)
    assert (row['control_attempts'], row['attempted_arcs'], row['completed_arcs']) == (1, 2, 1)
    assert row['checked_arc_count'] == 1 and not row['event_coverage']['complete']
    verify(time.monotonic()+10)


def test_precision_finalizer_rechecks_original_resources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs, overrides, _ = precision_case(tmp_path, monkeypatch)
    _, verify = native.prepare_precision_trial(inputs, time.monotonic()+10, numerical_source_sha256=overrides)
    Path(next(iter(inputs['native']['preflight']['resource_sha256']))).write_text('changed')
    with pytest.raises(ValueError, match='pinned file changed'):
        verify(time.monotonic()+10)


def test_precision_unknown_profile_refused_before_budget(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs, overrides, calls = precision_case(tmp_path, monkeypatch)
    evaluate, _ = native.prepare_precision_trial(inputs, time.monotonic()+10, numerical_source_sha256=overrides)
    calls.clear()
    with pytest.raises(ValueError):
        evaluate({'profile': 'tighter'}, time.monotonic()+10)
    assert not calls

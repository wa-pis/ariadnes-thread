from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as propagation
from space_nav import trajectory as physical
from space_nav.research import ResearchProgress, ResearchRun
from space_nav.research_precision_profiles import (
    EXPLICIT_PROFILE_IDS,
    ExplicitIntegrationProfile,
    get_profile,
)
from test_research_propagation import _rig


def _compose(
    rig: SimpleNamespace,
    profile: ExplicitIntegrationProfile | None = None,
    *,
    tighter: bool = False,
) -> ResearchRun:
    return propagation._compose_research_run(
        rig.budget,
        rig.report.scenario,
        rig.environment,
        rig.initial,
        rig.target,
        rig.report.seed_controls,
        tighter=tighter,
        register_control=True,
        explicit_profile=profile,
    )


@pytest.mark.parametrize("profile_id", EXPLICIT_PROFILE_IDS)
def test_explicit_settings_reach_actual_shared_builder_and_saved_result(
    monkeypatch: pytest.MonkeyPatch, profile_id: str,
) -> None:
    """Injected composition oracle; native precision is qualified separately."""
    rig = _rig(monkeypatch)
    profile = get_profile(profile_id)
    constructed: list[tuple[object, str, dict[str, object]]] = []
    integrated: list[object] = []
    original_coupled = physical._build_coupled_arc_settings

    def legacy(*args: object, **kwargs: object) -> None:
        pytest.fail("explicit recipe invoked the legacy builder")

    def build(cid: object, arc: str, values: dict[str, object]) -> object:
        constructed.append((cid, arc, deepcopy(values)))
        marker = object()
        integrated.append(marker)
        # Mutation cannot rewrite saved settings or the following arc's snapshot.
        values["relative_tolerance"] = 1.0
        values["absolute_tolerances_si"][0] = 999.0
        return marker

    def coupled(
        cid: object, bodies: Any, forces: Any, state: object, mass: object,
        epoch: object, integrator: object, terms: object, **kwargs: object,
    ) -> Any:
        assert integrator is integrated[len(rig.calls)]
        return original_coupled(
            cid, bodies, forces, state, mass, epoch, integrator, terms, **kwargs,
        )

    monkeypatch.setattr(physical, "_build_arc_integrator", legacy)
    monkeypatch.setattr(physical, "_build_integrator_from_profile", build)
    monkeypatch.setattr(physical, "_build_coupled_arc_settings", coupled)
    result = _compose(rig, profile)
    assert result.outcome == "completed", result.reason
    assert result.profile == profile_id
    assert result.progress == ResearchProgress(3, 3)
    assert rig.budget.control_attempts == 1
    assert constructed == [
        (rig.budget.candidate_id, arc, values)
        for arc, values in profile.settings().items()
    ]
    assert json.loads(result.integrator_settings_json) == profile.settings()
    assert result.boundary_masses_kg == pytest.approx(
        (2000.0, 1999.9, 1999.9, 1999.8), abs=1e-10,
    )
    for call, boundary, mass in zip(
        rig.calls, result.boundaries, result.boundary_masses_kg,
    ):
        assert call == (
            boundary.position_m + boundary.velocity_m_s, mass, boundary.epoch_tdb_s,
        )
    assert result.continuous_safety_verified is False


@pytest.mark.parametrize("tighter", [False, True])
def test_omitted_profile_preserves_legacy_builders_and_identity(
    monkeypatch: pytest.MonkeyPatch, tighter: bool,
) -> None:
    rig = _rig(monkeypatch)
    built: list[tuple[object, str, bool]] = []

    def build(cid: object, arc: str, *, tighter: bool) -> None:
        built.append((cid, arc, tighter))

    def explicit(*args: object, **kwargs: object) -> None:
        pytest.fail("legacy route invoked the explicit profile builder")

    monkeypatch.setattr(physical, "_build_arc_integrator", build)
    monkeypatch.setattr(physical, "_build_integrator_from_profile", explicit)
    result = _compose(rig, tighter=tighter)
    assert result.outcome == "completed", result.reason
    assert result.profile == ("tighter" if tighter else "nominal")
    assert built == [
        (rig.budget.candidate_id, arc, tighter)
        for arc in ("departure-burn", "coast", "arrival-burn")
    ]
    expected = {
        arc: physical._arc_integrator_profile(rig.budget.candidate_id, arc, tighter=tighter)
        for arc in ("departure-burn", "coast", "arrival-burn")
    }
    assert result.integrator_settings_json == json.dumps(expected, sort_keys=True)


def test_p0_changes_identity_but_preserves_the_existing_three_arc_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    legacy_rig = _rig(monkeypatch)
    legacy = _compose(legacy_rig, tighter=True)
    explicit_rig = _rig(monkeypatch)
    monkeypatch.setattr(
        physical, "_build_integrator_from_profile", lambda *args: None,
    )
    explicit = _compose(explicit_rig, get_profile(EXPLICIT_PROFILE_IDS[0]))
    assert explicit.outcome == "completed", explicit.reason
    assert explicit.profile != legacy.profile
    assert replace(explicit, profile="tighter") == legacy
    assert explicit_rig.calls == legacy_rig.calls


@pytest.mark.parametrize("value", [True, {}, object(), EXPLICIT_PROFILE_IDS[0]])
def test_invalid_explicit_instance_refuses_before_native_or_accounting(
    monkeypatch: pytest.MonkeyPatch, value: Any,
) -> None:
    rig = _rig(monkeypatch)
    with pytest.raises(ValueError, match="registered explicit profile"):
        _compose(rig, value)
    assert not rig.calls
    assert rig.budget.control_attempts == 0
    assert rig.budget.native_arc_propagations == 0


def test_ambiguous_boolean_and_explicit_recipe_refuses_before_native(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rig = _rig(monkeypatch)
    with pytest.raises(ValueError, match="tighter=False"):
        _compose(rig, get_profile(EXPLICIT_PROFILE_IDS[0]), tighter=True)
    assert not rig.calls and rig.budget.control_attempts == 0


@pytest.mark.parametrize("field,value", [("tighter", 1), ("register_control", 0)])
def test_untyped_boolean_input_refuses_before_native(
    monkeypatch: pytest.MonkeyPatch, field: str, value: Any,
) -> None:
    rig = _rig(monkeypatch)
    kwargs = {"tighter": False, "register_control": True, field: value}
    with pytest.raises(ValueError, match="must be boolean"):
        propagation._compose_research_run(
            rig.budget, rig.report.scenario, rig.environment, rig.initial,
            rig.target, rig.report.seed_controls, **kwargs,
        )
    assert not rig.calls and rig.budget.control_attempts == 0


@pytest.mark.parametrize(
    "fault,reason,attempts,completed",
    [
        ("event", "rejected-impact:Sun", 1, 0),
        ("dry", "rejected-dry-mass", 1, 0),
        ("history-impact", "rejected-impact:Sun", 1, 0),
        ("early", "final epoch mismatch", 1, 0),
        ("native", "native failure", 1, 0),
        ("failed", "native integration failed", 1, 0),
        ("reset", "handoff", 1, 0),
        ("coast-mass", "coast mass changed", 2, 1),
        ("coast-intermediate-mass", "coast mass changed", 2, 1),
        ("deadline", "deadline", 1, 0),
    ],
)
def test_explicit_recipe_retains_existing_failure_and_partial_evidence(
    monkeypatch: pytest.MonkeyPatch, fault: str, reason: str,
    attempts: int, completed: int,
) -> None:
    rig = _rig(monkeypatch, fault)
    monkeypatch.setattr(
        physical, "_build_integrator_from_profile", lambda *args: None,
    )
    profile = get_profile(EXPLICIT_PROFILE_IDS[2])
    result = _compose(rig, profile)
    assert result.outcome == "aborted"
    assert reason in result.reason
    assert result.profile == profile.profile_id
    assert json.loads(result.integrator_settings_json) == profile.settings()
    assert result.progress == ResearchProgress(attempts, completed)
    assert not result.boundaries and not result.burns
    assert len(rig.calls) == attempts

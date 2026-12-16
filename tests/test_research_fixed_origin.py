from __future__ import annotations

from dataclasses import replace
import json
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as propagation
from space_nav import trajectory as physical
from space_nav.errors import TrajectoryRefinementError
from space_nav.research import ResearchProgress
from space_nav.research_precision_profiles import (
    EXPLICIT_PROFILE_IDS, FIXED_ORIGIN_PROFILE_IDS, get_profile,
)
from test_research_propagation import _rig
from test_research_report import _report


def _translated(monkeypatch: pytest.MonkeyPatch, fault: str = "") -> tuple[Any, Any, list[Any]]:
    rig = _rig(monkeypatch, fault if fault in ("native", "reset", "coast-mass") else "")
    rig.initial = replace(rig.initial, position_m=(0., -2e11, 3e11), velocity_m_s=(1000., 0., 10.))
    origins: list[Any] = []
    original_native = physical._run_native_arc

    def install(cid: object, bodies: Any, index: int, origin: tuple[float, ...]) -> str:
        if fault == "origin":
            raise TrajectoryRefinementError("synthetic origin constructor failure")
        origins.append(origin)
        return f"AriadnaResearchOrigin{index}"

    def native(budget: Any, bodies: Any, settings: tuple[Any, ...], *, first_in_evaluation: bool) -> Any:
        if fault == "before-attempt":
            raise TrajectoryRefinementError("synthetic constructor before begin_arc")
        state, mass, epoch, (stop, end), thrust = settings
        origin = origins[-1]

        def global_stop(at: float) -> bool:
            body = bodies.get("Spacecraft")
            body.state = (*tuple(a+b for a, b in zip(body.state[:3], origin)), *body.state[3:])
            return stop(at)

        return original_native(budget, bodies, (state, mass, epoch, (global_stop, end), thrust),
                               first_in_evaluation=first_in_evaluation)

    monkeypatch.setattr(propagation, "_install_constant_arc_origin", install)
    monkeypatch.setattr(physical, "_run_native_arc", native)
    monkeypatch.setattr(physical, "_build_integrator_from_profile", lambda *args: None)
    result = propagation._compose_research_run(
        rig.budget, rig.report.scenario, rig.environment, rig.initial, rig.target,
        rig.report.seed_controls, tighter=False, register_control=True,
        explicit_profile=get_profile(FIXED_ORIGIN_PROFILE_IDS[0]), origin_mode="arc-start-constant-inertial",
    )
    return result, rig, origins


@pytest.mark.parametrize("index", range(3))
def test_distinct_complete_origin_identity_inherits_literal_integrator(index: int) -> None:
    profile = get_profile(FIXED_ORIGIN_PROFILE_IDS[index])
    assert profile.origin_mode == "arc-start-constant-inertial"
    assert get_profile(EXPLICIT_PROFILE_IDS[index]).origin_mode == "ssb"
    assert profile.settings() == get_profile(EXPLICIT_PROFILE_IDS[index]).settings()
    assert EXPLICIT_PROFILE_IDS == tuple(f"precision-rkdp87-r{i}-v1" for i in range(4))
    assert len(FIXED_ORIGIN_PROFILE_IDS) == 3


def test_translated_history_and_callbacks_restore_one_exact_ssb_handoff(monkeypatch: pytest.MonkeyPatch) -> None:
    result, rig, origins = _translated(monkeypatch)
    assert result.outcome == "completed", result.reason
    assert result.progress == ResearchProgress(3, 3)
    assert result.boundaries[-1].position_m == tuple(v+3. for v in rig.initial.position_m)
    assert result.boundaries[-1].velocity_m_s == tuple(v+3. for v in rig.initial.velocity_m_s)
    assert result.boundary_masses_kg == pytest.approx((2000.,1999.9,1999.9,1999.8),abs=1e-10)
    ledger = json.loads(result.origin_ledger_json)
    for i, entry in enumerate(ledger["arcs"]):
        assert origins[i] == result.boundaries[i].position_m
        assert entry["origin_position_m_hex"] == [v.hex() for v in origins[i]]
        assert entry["initial_local_state_si_hex"][:3] == ["0x0.0p+0"]*3
        assert entry["terminal_epoch_tdb_s_hex"] == result.boundaries[i+1].epoch_tdb_s.hex()
        assert rig.calls[i][0][:3] == (0.,0.,0.)
    assert result.checked_state_count >= 12


@pytest.mark.parametrize("fault,attempted,completed",[("origin",0,0),("before-attempt",0,0),
    ("native",1,0),("reset",1,0),("coast-mass",2,1)])
def test_origin_partial_metadata_counts_only_actual_attempts(
    monkeypatch: pytest.MonkeyPatch, fault: str, attempted: int, completed: int,
) -> None:
    result, _, _ = _translated(monkeypatch,fault)
    assert result.outcome == "aborted" and result.progress == ResearchProgress(attempted,completed)
    assert not result.boundaries and not result.burns
    arcs = json.loads(result.origin_ledger_json)["arcs"]
    assert len(arcs) == attempted
    if attempted == 1:
        assert arcs[-1]["terminal_local_state_si_hex"] is None
        assert "terminal_epoch_tdb_s_hex" not in arcs[-1]


@pytest.mark.parametrize("profile_id,mode",[(FIXED_ORIGIN_PROFILE_IDS[0],"ssb"),
    (EXPLICIT_PROFILE_IDS[0],"arc-start-constant-inertial"),(FIXED_ORIGIN_PROFILE_IDS[0],"moving")])
def test_mixed_origin_identity_refuses_before_native(monkeypatch: pytest.MonkeyPatch,profile_id: str,mode: Any) -> None:
    rig = _rig(monkeypatch)
    with pytest.raises(ValueError,match="origin mode"):
        propagation._compose_research_run(rig.budget,rig.report.scenario,rig.environment,rig.initial,
            rig.target,rig.report.seed_controls,tighter=False,register_control=True,
            explicit_profile=get_profile(profile_id),origin_mode=mode)
    assert rig.budget.native_arc_propagations == rig.budget.control_attempts == 0


@pytest.mark.parametrize("change",["entry","frame","origin-zero","offset-zero","velocity-zero","nan","add-back"])
def test_result_rejects_malformed_or_changed_origin_words(monkeypatch: pytest.MonkeyPatch,change: str) -> None:
    result,_,_ = _translated(monkeypatch)
    ledger = json.loads(result.origin_ledger_json)
    if change == "entry":
        ledger["arcs"][0] = []
    elif change == "frame":
        ledger["orientation"] = "ECLIPJ2000"
    elif change == "origin-zero":
        ledger["arcs"][0]["initial_local_state_si_hex"][0] = "-0x0.0p+0"
    elif change == "offset-zero":
        ledger["arcs"][0]["origin_position_m_hex"][0] = "-0x0.0p+0"
    elif change == "velocity-zero":
        ledger["arcs"][0]["initial_local_state_si_hex"][4] = "-0x0.0p+0"
    elif change == "nan":
        ledger["arcs"][0]["origin_position_m_hex"][0] = "nan"
    else:
        ledger["arcs"][0]["terminal_local_state_si_hex"][0] = (2.).hex()
    with pytest.raises(ValueError,match="origin|translated"):
        replace(result,origin_ledger_json=json.dumps(ledger))


def test_legacy_serialization_omits_translated_metadata() -> None:
    report = _report()
    data = report.to_dict()["science"]
    for profile in ("nominal","tighter"):
        assert "origin_mode" not in data[profile] and "origin_ledger_json" not in data[profile]
    assert report.nominal.origin_mode == "ssb" and report.nominal.origin_ledger_json is None


@pytest.mark.parametrize("value",[None,False,"","Spacecraft"])
def test_coupled_origin_name_rejects_invalid_values_before_native(value: Any) -> None:
    with pytest.raises(TrajectoryRefinementError,match="integration_origin_name"):
        physical._build_coupled_arc_settings("synthetic",SimpleNamespace(),None,(0.,)*6,2000.,0.,
            None,None,thrust_enabled=False,integration_origin_name=value)

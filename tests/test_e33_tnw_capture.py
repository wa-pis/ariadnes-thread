"""Artificial callback and dispatch coverage for the E33 first-refusal binding."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from space_nav import research_propagation as propagation, trajectory as physical
from space_nav.errors import TrajectoryRefinementError
from space_nav.research import _ResearchBudget
from space_nav.research_e33.tnw_audit import audit_witness
from space_nav.research_e33.tnw_capture import (
    ArcCapture, BindingEvidence, CaptureCampaign, command_digest,
)
from space_nav.research_precision_profiles import FIXED_ORIGIN_PROFILE_IDS, get_profile
from test_research_propagation import _rig

_T2 = FIXED_ORIGIN_PROFILE_IDS[2]
_CANDIDATE = "d0004-t0001"
_INITIAL = (123.0, 3.0, 4.0, 0.0, 2.0, 0.0)
_LOCAL = (0.0, 0.0, 0.0, *_INITIAL[3:])
_ORIGIN = (*_INITIAL[:3], 0.0, 0.0, 0.0)
_CENTRAL = (119.0, 3.0, 4.0, 0.0, 0.0, 0.0)
_CONTROLS = (0.0, 0.0, 10.0, 0.0, 0.0, 10.0)


def _campaign(path: Path, probe: Mock) -> CaptureCampaign:
    return CaptureCampaign(
        path, candidate_id=_CANDIDATE, inputs_sha256="a" * 64,
        command_sha256=command_digest(_CONTROLS), qualification_sha256="c" * 64,
        binding_probe=probe,
    )


def _proof() -> BindingEvidence:
    return BindingEvidence(
        "c" * 64, "AriadnaResearchOrigin0", _ORIGIN, _INITIAL, _CENTRAL, _CENTRAL,
    )


def _body_system() -> SimpleNamespace:
    spacecraft = SimpleNamespace(state=_INITIAL)
    central = SimpleNamespace(state=_CENTRAL)
    return SimpleNamespace(
        global_frame_origin=lambda: "SSB",
        global_frame_orientation=lambda: "J2000",
        get=Mock(side_effect={"Spacecraft": spacecraft, "Moon": central}.__getitem__),
        spacecraft=spacecraft,
        central=central,
    )


def _arm(
    campaign: CaptureCampaign, bodies: SimpleNamespace,
) -> tuple[ArcCapture, Callable[[float], physical.Vector3]]:
    handle = campaign.for_arc(_T2, "departure")
    direction = physical._build_tnw_direction_callback(
        _CANDIDATE, bodies, "departure", 0.0, 0.0, refusal_recorder=handle,
    )
    assert not handle.active
    handle.arm(
        bodies=bodies, coupled="settings", origin_name="AriadnaResearchOrigin0",
        origin_position_m=_ORIGIN[:3], initial_state=_INITIAL, local_state=_LOCAL,
        epoch_tdb_s=100.0,
    )
    return handle, direction


@pytest.mark.parametrize("occupied", [False, True])
def test_callback_parity_consumed_slot_and_cold_audit(tmp_path: Path, occupied: bool) -> None:
    bodies = _body_system()
    probe = Mock(return_value=_proof())
    campaign = _campaign(tmp_path, probe)
    if occupied:
        campaign.sidecar_path.write_bytes(b"already retained")
    handle, direction = _arm(campaign, bodies)
    probe.assert_called_once_with(bodies, "settings", "AriadnaResearchOrigin0", "Moon", 100.0)
    bare = physical._build_tnw_direction_callback(_CANDIDATE, bodies, "departure", 0.0, 0.0)
    # First callback succeeds. Second callback at the same float epoch is distinct.
    assert direction(100.0) == bare(100.0)
    assert campaign.status == "armed" and campaign.admissions
    assert campaign.sidecar_path.exists() is occupied
    bodies.spacecraft.state = (*_INITIAL[:3], 2.0, 0.0, 0.0)
    failures: list[tuple[type, str]] = []
    for callback in (direction, bare):
        with pytest.raises(TrajectoryRefinementError) as error:
            callback(100.0)
        failures.append((type(error.value.__cause__), str(error.value)))
    assert failures[0] == failures[1]
    assert [call.args[0] for call in bodies.get.call_args_list] == ["Spacecraft", "Moon"] * 4
    if occupied:
        assert campaign.status == "capture-error"
        assert campaign.sidecar_path.read_bytes() == b"already retained"
        campaign.sidecar_path.unlink()
        with pytest.raises(TrajectoryRefinementError):
            direction(100.0)
        assert not campaign.sidecar_path.exists()
    else:
        expected = campaign.evidence()["sidecar_sha256"]
        assert isinstance(expected, str)
        audited = audit_witness(
            campaign.sidecar_path.read_bytes(),
            expected_sha256=expected,
            expected_admission=campaign.admissions[0],
        )
        assert audited["status"] == "reproduced"
        assert audited["invocation"]["callback_ordinal"] == 1
        assert audited["invocation"]["native_epoch_key"] is None
    handle.close()
    assert not handle.active
    with pytest.raises(ValueError, match="consumed"):
        campaign.for_arc(_T2, "departure")


@pytest.mark.parametrize(
    ("field", "given", "match"),
    [
        ("qualification_sha256", "d" * 64, "actual coupled origin"),
        ("origin_name", "SSB", "actual coupled origin"),
        ("origin_state_si", _INITIAL, "SSB/J2000 in SI"),
        ("spacecraft_getter_state_si", _LOCAL, "SSB/J2000 in SI"),
        ("central_getter_state_si", (-4.0, 0.0, 0.0, 0.0, 0.0, 0.0), "SSB/J2000 in SI"),
    ],
)
def test_frame_binding_refuses_before_recording(
    tmp_path: Path, field: str, given: object, match: str,
) -> None:
    probe = Mock(return_value=replace(_proof(), **{field: given}))
    campaign = _campaign(tmp_path, probe)
    with pytest.raises(ValueError, match=match):
        _arm(campaign, _body_system())
    assert campaign.status == "not-reached"
    assert not campaign.admissions and not campaign.sidecar_path.exists()


@pytest.mark.parametrize(("bad_proof", "occupied"), [(False, False), (False, True), (True, False)])
def test_real_composition_wires_capture_before_mock_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, bad_proof: bool, occupied: bool,
) -> None:
    installer = physical._install_tnw_engine
    rig = _rig(monkeypatch)
    rig.initial = replace(rig.initial, position_m=_INITIAL[:3], velocity_m_s=_INITIAL[3:])
    bodies = _body_system()
    rig.environment.bodies = bodies
    monkeypatch.setattr(physical, "_classify_environment_trial_state", lambda *args: None)
    bodies.spacecraft.mass = 2000.0
    monkeypatch.setattr(physical, "_install_tnw_engine", installer)
    callbacks: list[Callable[[float], physical.Vector3]] = []
    monkeypatch.setattr(physical, "_import_tudat_environment_setup", lambda: SimpleNamespace(
        rotation_model=SimpleNamespace(
            custom_inertial_direction_based=lambda callback, *args: callback,
        ),
        add_rotation_model=lambda system, name, model: callbacks.append(model),
        add_engine_model=lambda *args: None,
    ))
    settings_ctor = physical._import_tudat_propagation_setup
    monkeypatch.setattr(physical, "_import_tudat_propagation_setup", lambda: SimpleNamespace(
        propagator=settings_ctor().propagator,
        thrust=SimpleNamespace(custom_thrust_magnitude_fixed_isp=lambda *args: None),
    ))
    monkeypatch.setattr(physical, "_build_integrator_from_profile", lambda *args: None)
    origin_install = Mock(return_value="AriadnaResearchOrigin0")
    monkeypatch.setattr(propagation, "_install_constant_arc_origin", origin_install)
    coupled = object()
    settings = Mock(return_value=coupled)
    monkeypatch.setattr(physical, "_build_coupled_arc_settings", settings)

    def verify(system: object, actual: object, name: str, body: str, epoch: float) -> BindingEvidence:
        assert system is bodies and actual is coupled
        assert name == "AriadnaResearchOrigin0" and body == "Moon" and epoch == 100.0
        assert origin_install.call_args.args[3] == _ORIGIN[:3]
        assert settings.call_args.kwargs["integration_origin_name"] == name
        assert len(callbacks) == 1
        return _proof() if not bad_proof else replace(_proof(), spacecraft_getter_state_si=_LOCAL)

    campaign = _campaign(tmp_path, Mock(side_effect=verify))
    if occupied:
        campaign.sidecar_path.write_bytes(b"already retained")

    def native(
        budget: _ResearchBudget, system: object, actual: object, *, first_in_evaluation: bool,
    ) -> object:
        assert not bad_proof
        assert actual is coupled and system is bodies and campaign.status == "armed"
        budget.begin_arc(first_in_evaluation=first_in_evaluation)
        bodies.spacecraft.state = (*_INITIAL[:3], 1.0, 0.0, 0.0)
        if occupied:
            try:
                return callbacks[0](100.0)
            except TrajectoryRefinementError:
                raise RuntimeError("native wrapper omitted callback details") from None
        return callbacks[0](100.0)

    mock_dispatch = Mock(side_effect=native)
    monkeypatch.setattr(physical, "_run_native_arc", mock_dispatch)
    run = propagation._compose_research_run(
        _ResearchBudget(_CANDIDATE, 300.0, lambda: 0.0),
        rig.report.scenario, rig.environment, rig.initial, rig.target, _CONTROLS,
        tighter=False, register_control=True, explicit_profile=get_profile(_T2),
        origin_mode="arc-start-constant-inertial", native_epoch_receipts=[], tnw_capture=campaign,
    )
    assert run.outcome == "aborted"
    assert mock_dispatch.call_count == (0 if bad_proof else 1)
    first = campaign.evidence()["first_error"]
    assert isinstance(first, dict)
    assert (first["profile"], first["arc"]) == (_T2, "departure-burn")
    assert first["native_arc_started"] is not bad_proof
    assert len(first["partial_boundaries"]) == 1
    if bad_proof:
        assert campaign.status == "not-reached"
        assert "SSB/J2000 in SI" in first["causes"][0]["message"]
    else:
        basis = first["basis_refusal"]
        assert basis["type"] == "ValueError" and basis["predicate"] == "separation"
        assert "normalized cross-product norm" in basis["message"]
        if occupied:
            assert campaign.status == "capture-error"
            assert first["causes"] == [
                {"type": "RuntimeError", "message": "native wrapper omitted callback details"}
            ]
            assert campaign.sidecar_path.read_bytes() == b"already retained"
        else:
            assert campaign.status == "captured"
            assert first["causes"][-1]["type"] == "ValueError"
            assert "normalized cross-product norm" in first["causes"][-1]["message"]


def test_trial_identity_is_consumed_even_without_dispatch(tmp_path: Path) -> None:
    campaign = _campaign(tmp_path, Mock(return_value=_proof()))
    campaign.begin_trial()
    with pytest.raises(ValueError, match="consumed"):
        campaign.begin_trial()
    assert campaign.status == "not-reached"
    assert not campaign.admissions

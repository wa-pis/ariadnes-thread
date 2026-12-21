"""E33 startup custody on actual Tudat bodies and the shared powered entry."""

from __future__ import annotations

from collections.abc import Callable
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as propagation, trajectory as physical
from space_nav.errors import TrajectoryRefinementError
from space_nav.models import SpacecraftSpec
from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e33.tnw_capture import (
    ArcCapture,
    CaptureCampaign,
    StartupBindingEvidence,
    command_digest,
    native_binding_probe,
)
from space_nav.research_precision_profiles import (
    FIXED_ORIGIN_PROFILE_IDS,
    STEP_REFINEMENT_PROFILE_ID,
    IntegrationProfileId,
    get_profile,
)

_CANDIDATE = "d0004-t0001"  # Required recorder scope; no retained state is used.
_T2 = FIXED_ORIGIN_PROFILE_IDS[2]
_PIN = "c" * 64
_EPOCH = 1004169273.4122404
_OFFSET = (1.666e11, -1.093e11, -5.464e10)
_ORIGIN = (*_OFFSET, 0.0, 0.0, 0.0)
_INITIAL = (*_OFFSET, 0.0, 1000.0, 5.0)
_LOCAL = (0.0, 0.0, 0.0, *_INITIAL[3:])
_CENTRAL = (_OFFSET[0] - 2e6, *_OFFSET[1:], 0.0, 0.0, 0.0)
_COMMANDS = (0.0, 0.0, 0.125, 0.0, 0.0, 0.125)


def _campaign(path: Path, read: Callable[..., StartupBindingEvidence]) -> CaptureCampaign:
    return CaptureCampaign(
        path, candidate_id=_CANDIDATE, inputs_sha256="b" * 64,
        command_sha256=command_digest(_COMMANDS), qualification_sha256=_PIN, binding_probe=read,
    )


@pytest.mark.parametrize("invalid", ["local", "wrong-epoch", "invalid-getter", "missing"])
def test_failed_retained_startup_cannot_arm_or_recover(tmp_path: Path, invalid: str) -> None:
    def read(*_: object) -> StartupBindingEvidence:
        return StartupBindingEvidence(_PIN, "AriadnaResearchOrigin0", _ORIGIN, _LOCAL, _CENTRAL)

    capture = _campaign(tmp_path, read)
    handle = capture.for_arc(_T2, "departure")
    assert handle.claim(_CANDIDATE, "departure")
    handle.arm(
        bodies=None, coupled=None, origin_name="AriadnaResearchOrigin0",
        origin_position_m=_OFFSET, initial_state=_INITIAL, local_state=_LOCAL, epoch_tdb_s=_EPOCH,
    )
    handle.attest_startup(0, float("nan"), _LOCAL, _CENTRAL)
    assert not handle.active
    if invalid == "local":
        with pytest.raises(ValueError, match="first finite callback"):
            handle.attest_startup(1, _EPOCH, _LOCAL, _CENTRAL)
    elif invalid == "wrong-epoch":
        with pytest.raises(ValueError, match="first finite callback"):
            handle.attest_startup(1, _EPOCH + 1.0, _INITIAL, _CENTRAL)
    elif invalid == "invalid-getter":
        handle.reject_startup(1, _EPOCH, RuntimeError("native getter unavailable"))
    if invalid != "missing":
        with pytest.raises(ValueError):
            handle.attest_startup(2, _EPOCH, _INITIAL, _CENTRAL)
    with pytest.raises(ValueError, match="attestation|first finite|getter unavailable"):
        handle.require_attestation()
    assert not handle.active and not capture.admissions and not capture.sidecar_path.exists()


@pytest.mark.live
@pytest.mark.parametrize("profile_id", [_T2, STEP_REFINEMENT_PROFILE_ID])
@pytest.mark.parametrize(("burn", "center", "index"), [("departure", "Moon", 0), ("arrival", "Mars", 2)])
@pytest.mark.parametrize("radial", [False, True])
def test_actual_native_startup_tnw_and_cold_witness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, profile_id: IntegrationProfileId,
    burn: str, center: str, index: int, radial: bool,
) -> None:
    import numpy as np
    from tudatpy.dynamics import environment_setup, propagation_setup

    initial = (*_OFFSET, 1000.0, 0.0, 0.0) if radial else _INITIAL
    local = (0.0, 0.0, 0.0, *initial[3:])
    profile = get_profile(profile_id)
    arc = burn + "-burn"
    spacecraft = SpacecraftSpec(2000.0, 500.0, 1000.0, 450.0, 20.0, 1.3, 0.0, 0.0)
    capture = _campaign(tmp_path, native_binding_probe(_PIN))
    build = physical._build_tnw_direction_callback
    engine_divergences: list[tuple[str, str]] = []

    def observe(*args: Any, **kwargs: Any) -> Callable[[float], physical.Vector3]:
        callback = build(*args, **kwargs)

        def observed(at: float) -> physical.Vector3:
            try:
                vector = callback(at)
            except TrajectoryRefinementError as exc:
                engine_divergences.append((at.hex(), str(exc)))
                raise
            engine_divergences.append((at.hex(), " ".join(v.hex() for v in vector)))
            return vector

        return observed

    def execute(handle: ArcCapture | None) -> tuple[object, list[tuple[str, str]]]:
        settings = environment_setup.BodyListSettings("SSB", "J2000")
        settings.add_empty_settings("Spacecraft")
        settings.get("Spacecraft").constant_mass = 2000.0
        settings.add_empty_settings(center)
        settings.get(center).ephemeris_settings = environment_setup.ephemeris.constant(
            np.asarray(_CENTRAL), "SSB", "J2000",
        )
        settings.get(center).gravity_field_settings = environment_setup.gravity_field.central(1.0)
        bodies = environment_setup.create_system_of_bodies(settings)
        engine_divergences.clear()
        engine = physical._install_tnw_engine(
            _CANDIDATE, bodies, spacecraft, burn, 0.0, 0.0, refusal_recorder=handle,
        )
        accelerations = propagation_setup.create_acceleration_models(
            bodies, {"Spacecraft": {
                center: [propagation_setup.acceleration.point_mass_gravity()],
                "Spacecraft": [propagation_setup.acceleration.thrust_from_engine(engine)],
            }}, ["Spacecraft"], ["SSB"],
        )
        budget = physical._RefinementBudget(_CANDIDATE, 30.0)
        budget.begin_control()
        origin_rows: list[dict[str, Any]] = []

        def guard(at: float, state: object, mass: object) -> None:
            assert _EPOCH <= at <= _EPOCH + 0.125

        def integrator() -> Any:
            return physical._build_integrator_from_profile(
                _CANDIDATE, arc, profile.settings_for(arc),
            )

        try:
            result = propagation._run_sampled_arc(
                budget, SimpleNamespace(bodies=bodies), propagation_setup, arc,
                index=index, epoch=_EPOCH, end=_EPOCH + 0.125, state=initial,
                local_state=local, mass=2000.0, origin=_OFFSET, burn_id=burn,
                accelerations=accelerations, check_state=guard, build_integrator=integrator,
                first_in_evaluation=True, origin_rows=origin_rows, exact_native_start=True, tnw_capture=handle,
            )
        except TrajectoryRefinementError as exc:
            assert radial
            result = (type(exc).__name__, str(exc))
            if handle is not None:
                capture.remember_error(
                    profile=profile_id, arc=arc, native_arc_started=True, error=exc,
                    partial_boundaries=[{"state_si_hex": [v.hex() for v in initial]}],
                )
        else:
            assert not radial
        assert budget.native_arc_propagations == 1
        assert len(origin_rows) == 1 and origin_rows[0]["origin_name"] == f"AriadnaResearchOrigin{index}"
        return result, list(engine_divergences)

    monkeypatch.setattr(physical, "_build_tnw_direction_callback", observe)
    unarmed = execute(None)
    handle = capture.for_arc(profile_id, burn)
    armed = execute(handle)
    assert armed == unarmed  # Original callbacks, directions, terminal states and errors.
    assert not handle.active and len(capture.admissions) == 1
    admission = capture.admissions[0]
    assert admission["schema"] == "ariadna-e33-tnw-admission-v2"
    assert admission["binding"]["startup_epoch_tdb_s_hex"] == _EPOCH.hex()
    assert admission["binding"]["spacecraft_getter_si_hex"] == [x.hex() for x in initial]
    assert admission["binding"]["central_getter_si_hex"] == [x.hex() for x in _CENTRAL]
    if not radial:
        assert capture.status == "armed" and not capture.sidecar_path.exists()
        return
    assert capture.status == "captured"
    capture_evidence = capture.evidence()
    assert capture_evidence["first_error"]["basis_refusal"]["predicate"] == "separation"
    trusted = tmp_path / "admission.json"
    trusted.write_bytes(encode(admission))
    audited = tmp_path / "audit.json"
    process = subprocess.run(
        [
            sys.executable, "-IB", "-m", "space_nav.research_e33.tnw_audit",
            "--capture", str(capture.sidecar_path),
            "--capture-sha256", capture_evidence["sidecar_sha256"],
            "--admission", str(trusted), "--admission-sha256", hashlib.sha256(trusted.read_bytes()).hexdigest(),
            "--receipt", str(audited),
        ],
        capture_output=True, check=False, text=True, timeout=30,
    )
    assert process.returncode == 0, process.stderr
    report = json.loads(audited.read_bytes())
    assert report["status"] == "reproduced"
    assert report["invocation"]["callback_ordinal"] == admission["binding"]["startup_ordinal"]
    assert report["first_refusal"]["predicate"] == "separation"

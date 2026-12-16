"""Synthetic native qualification only: no SPICE, ephemerides, or retained trajectory."""
from __future__ import annotations

from decimal import Decimal, localcontext
from fractions import Fraction
import math
from typing import Any
from unittest.mock import MagicMock

import pytest

from space_nav import trajectory
from space_nav.errors import TrajectoryRefinementError
from space_nav.research_precision_profiles import (
    EXPLICIT_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID, get_profile,
)

_NATIVE_PROFILES = (*EXPLICIT_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID)


@pytest.mark.live
@pytest.mark.parametrize("profile_id", _NATIVE_PROFILES)
@pytest.mark.parametrize("arc", ["departure-burn", "coast", "arrival-burn"])
def test_native_profile_constructor_receives_exact_requested_matrices(
    profile_id: str, arc: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Observe calls to the actual pinned constructor; do not infer internal clamping."""
    from tudatpy.dynamics.propagation_setup import integrator

    settings = get_profile(profile_id).settings_for(arc)
    control = MagicMock(wraps=integrator.step_size_control_elementwise_matrix_tolerance)
    validation = MagicMock(wraps=integrator.step_size_validation)
    factory = MagicMock(wraps=integrator.runge_kutta_variable_step)
    monkeypatch.setattr(integrator, "step_size_control_elementwise_matrix_tolerance", control)
    monkeypatch.setattr(integrator, "step_size_validation", validation)
    monkeypatch.setattr(integrator, "runge_kutta_variable_step", factory)
    native = trajectory._build_integrator_from_profile("precision-oracle", arc, settings)
    assert native is not None
    assert control.call_args.args == (
        ((settings["relative_tolerance"],),) * 7,
        tuple((v,) for v in settings["absolute_tolerances_si"]),
    )
    assert validation.call_args.args[:2] == (
        settings["minimum_step_s"], settings["maximum_step_s"],
    )
    assert validation.call_args.kwargs == {
        "accept_infinity_step": False, "accept_nan_step": False,
    }
    assert factory.call_args.args[0] == settings["initial_step_s"]
    assert factory.call_args.args[1] == integrator.CoefficientSets.rkdp_87
    assert factory.call_args.kwargs == {"assess_termination_on_minor_steps": False}


def _reference(duration_s: float, initial: tuple[float, ...]) -> tuple[float, ...]:
    """Independent 80-digit constant-force/variable-mass solution using binary inputs."""
    with localcontext() as context:
        context.prec = 80
        t = Decimal.from_float(duration_s)
        mass = Decimal(2000)
        force = Decimal(1000)
        exhaust = Decimal.from_float(9.80665) * Decimal(450)
        rate = force / exhaust
        final_mass = mass - rate * t
        velocity_gain = exhaust * (mass / final_mass).ln()
        thrust_displacement = exhaust * (t + final_mass / rate * (final_mass / mass).ln())
        x, y, z, vx, vy, vz = map(Decimal.from_float, initial)
        return tuple(map(float, (
            x + vx*t, y + vy*t + thrust_displacement, z + vz*t,
            vx, vy + velocity_gain, vz, final_mass,
        )))


@pytest.mark.live
@pytest.mark.parametrize("profile_id", _NATIVE_PROFILES)
@pytest.mark.parametrize("epoch_tdb_s", [0.0, 1004169273.4122404])
def test_native_constant_thrust_mass_at_retained_ssb_and_tdb_scale(
    profile_id: str, epoch_tdb_s: float,
) -> None:
    """Actual seven-state builder/native Time, synthetic force, no ephemeris provider."""
    import numpy as np
    from tudatpy.dynamics import environment_setup, propagation_setup

    initial = (1.666e11, -1.093e11, -5.464e10, 1000.0, 1500.0, -500.0)
    duration_s = 100.25
    end = epoch_tdb_s + duration_s
    assert Fraction(end)-Fraction(epoch_tdb_s) == Fraction(duration_s)
    settings = environment_setup.BodyListSettings("SSB", "J2000")
    settings.add_empty_settings("Spacecraft")
    settings.get("Spacecraft").constant_mass = 2000.0
    settings.get("Spacecraft").rotation_model_settings = (
        environment_setup.rotation_model.custom_inertial_direction_based(
            lambda epoch: (0.0, 1.0, 0.0), "J2000", "VehicleFixed",
        )
    )
    bodies = environment_setup.create_system_of_bodies(settings)
    environment_setup.add_engine_model(
        "Spacecraft", "precision-main",
        propagation_setup.thrust.custom_thrust_magnitude_fixed_isp(
            lambda epoch: 1000.0, 450.0,
        ), bodies, np.asarray([1.0, 0.0, 0.0]),
    )
    accelerations = propagation_setup.create_acceleration_models(
        bodies, {"Spacecraft": {"Spacecraft": [
            propagation_setup.acceleration.thrust_from_engine("precision-main"),
        ]}}, ["Spacecraft"], ["SSB"],
    )
    profile = get_profile(profile_id)
    integrator = trajectory._build_integrator_from_profile(
        "precision-oracle", "departure-burn", profile.settings_for("departure-burn"),
    )
    termination = propagation_setup.propagator.time_termination(
        end, terminate_exactly_on_final_condition=True,
    )
    coupled = trajectory._build_coupled_arc_settings(
        "precision-oracle", bodies, accelerations, initial, 2000.0,
        epoch_tdb_s, integrator, termination, thrust_enabled=True,
    )
    budget = trajectory._RefinementBudget("precision-oracle", 300.0)
    budget.begin_control()
    native = trajectory._run_native_arc(budget, bodies, coupled, first_in_evaluation=True)
    if profile_id == "precision-rkdp87-r3-v1" and not native.integration_completed_successfully:
        with pytest.raises(TrajectoryRefinementError, match="did not complete"):
            trajectory._read_completed_arc_state(
                "precision-oracle", "departure-burn", native, end,
            )
        # A platform may instead complete; then the same analytic/epoch checks
        # below apply. Neither outcome proves absent internal tolerance clamping.
        # This machine's observed refusal is retained negative floor evidence.
        return
    state, mass = trajectory._read_completed_arc_state(
        "precision-oracle", "departure-burn", native, end,
    )
    assert native.integration_completed_successfully
    assert (budget.control_attempts, budget.native_arc_propagations) == (1, 1)
    epochs = sorted(native.state_history)
    assert epochs[0] == epoch_tdb_s and epochs[-1] == end
    assert all(b > a for a, b in zip(epochs, epochs[1:]))
    native_end = max(native.state_history_time_object)
    assert (native_end-end).to_float() == 0.0
    expected = _reference(duration_s, initial)
    # Declared synthetic oracle bounds include binary64 SSB position accumulation.
    assert math.dist(state[:3], expected[:3]) <= 0.01
    assert math.dist(state[3:], expected[3:6]) <= 1e-6
    assert abs(mass-expected[6]) <= 1e-8
    for native_epoch, values in native.state_history_time_object.items():
        sample = np.asarray(values).reshape(7)
        # Subtract in native Time before binary64 conversion: absolute float
        # labels at1e9s lose up to0.5ULP and are not exact sample durations.
        reference = _reference((native_epoch-epoch_tdb_s).to_float(), initial)
        assert math.dist(sample[:3], reference[:3]) <= 0.01
        assert math.dist(sample[3:6], reference[3:6]) <= 1e-6
        assert abs(float(sample[6])-reference[6]) <= 1e-8


@pytest.mark.live
def test_p3_internal_tolerance_clamping_is_not_established_by_python_abi() -> None:
    """A constructor call and successful toy run cannot qualify absent tolerance readback."""
    from tudatpy.dynamics.propagation_setup import integrator

    profile = get_profile("precision-rkdp87-r3-v1").settings_for("departure-burn")
    control: Any = integrator.step_size_control_elementwise_matrix_tolerance(
        ((profile["relative_tolerance"],),) * 7,
        tuple((v,) for v in profile["absolute_tolerances_si"]),
    )
    public = {name for name in dir(control) if not name.startswith("_")}
    assert public == {"maximum_step_decrease", "minimum_step_decrease", "safety_factor"}
    # Keep P3 refused for retained execution. A future backend exposing tolerance
    # readback requires a new qualification, not an automatic true flag here.
    assert not any("tolerance" in name for name in public)

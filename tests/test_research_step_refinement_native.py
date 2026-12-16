"""Artificial accepted-step qualification; no SPICE or retained propagation."""
from __future__ import annotations

import math
from typing import Any

import pytest

from space_nav import research_propagation as composer
from space_nav import trajectory
from space_nav.research_precision_profiles import (
    FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID, get_profile,
)
from test_research_fixed_origin_native import EPOCHS, LARGE, _bodies


@pytest.mark.live
@pytest.mark.parametrize("profile_id", [FIXED_ORIGIN_PROFILE_IDS[2], STEP_REFINEMENT_PROFILE_ID])
@pytest.mark.parametrize("arc", ["departure-burn", "coast", "arrival-burn"])
def test_native_minimum_maximum_handling_readback(
    profile_id: str, arc: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tudatpy.dynamics.propagation_setup import integrator
    original = integrator.step_size_validation
    observed: list[Any] = []

    def capture(*args: Any, **kwargs: Any) -> Any:
        value = original(*args, **kwargs)
        observed.append(value)
        return value

    monkeypatch.setattr(integrator, "step_size_validation", capture)
    settings = get_profile(profile_id).settings_for(arc)
    trajectory._build_integrator_from_profile("artificial-step-readback", arc, settings)
    native = observed[0]
    assert native.minimum_step == settings["minimum_step_s"]
    assert native.maximum_step == settings["maximum_step_s"]
    assert native.minimum_step_handling == integrator.MinimumIntegrationTimeStepHandling.throw_exception_below_minimum



@pytest.mark.live
@pytest.mark.parametrize("epoch", EPOCHS)
@pytest.mark.parametrize("profile_id,ceiling", [
    (FIXED_ORIGIN_PROFILE_IDS[2], 5400.), (STEP_REFINEMENT_PROFILE_ID, 2700.),
])
def test_full_length_constant_state_coast_enforces_and_attains_step_ceiling(
    epoch: float, profile_id: str, ceiling: float,
) -> None:
    import numpy as np
    from tudatpy.dynamics import propagation_setup
    bodies = _bodies()
    name = composer._install_constant_arc_origin("artificial-long-coast", bodies, 0, LARGE[:3])
    accelerations = propagation_setup.create_acceleration_models(
        bodies, {"Spacecraft": {}}, ["Spacecraft"], ["SSB"],
    )
    end = epoch + 21600.25
    settings = get_profile(profile_id).settings_for("coast")
    integrator = trajectory._build_integrator_from_profile("artificial-long-coast", "coast", settings)
    termination = propagation_setup.propagator.time_termination(end, terminate_exactly_on_final_condition=True)
    coupled = trajectory._build_coupled_arc_settings(
        "artificial-long-coast", bodies, accelerations, (0.,)*6, 2000., epoch,
        integrator, termination, thrust_enabled=False, integration_origin_name=name,
    )
    assert coupled.processing_settings.results_save_frequency_in_steps == 1
    budget = trajectory._RefinementBudget("artificial-long-coast", 300.)
    budget.begin_control()
    native = trajectory._run_native_arc(budget, bodies, coupled, first_in_evaluation=True)
    local_state, mass = trajectory._read_completed_arc_state("artificial-long-coast", "coast", native, end)
    assert local_state == (0.,)*6 and abs(mass-2000.) <= 1e-8
    keys = sorted(native.state_history_time_object)
    assert (keys[0]-epoch).to_float() == (keys[-1]-end).to_float() == 0.
    deltas = [(b-a).to_float() for a,b in zip(keys, keys[1:])]
    assert deltas and all(0 < dt <= ceiling for dt in deltas)
    assert max(deltas) == ceiling
    for raw in native.state_history_time_object.values():
        values = np.asarray(raw).reshape(7)
        restored = tuple(float(values[i])+LARGE[i] for i in range(3))
        assert math.dist(restored, LARGE[:3]) <= .01
        assert all(abs(float(v)) <= 1e-6 for v in values[3:6])
        assert abs(float(values[6])-2000.) <= 1e-8
    trace = composer._accepted_step_trace("artificial-long-coast", "coast", native, coupled, epoch, end, ceiling)
    assert trace["intervals_s_hex"] == [dt.hex() for dt in deltas]
    assert trace["interval_count"] == len(deltas)
    assert trace["maximum_interval_s_hex"] == ceiling.hex()
    assert trace["native_span_s_hex"] == (21600.25).hex()
    assert trace["native_start_error_s_hex"] == trace["native_final_error_s_hex"] == (0.).hex()

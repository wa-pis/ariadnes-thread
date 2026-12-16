"""Synthetic native translation qualification; zero SPICE or retained propagation."""
from __future__ import annotations

from dataclasses import replace
from decimal import Decimal, localcontext
import json
import math
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as composer
from space_nav import trajectory
from space_nav.research import ResearchProgress, _ResearchBudget
from space_nav.research_precision_profiles import (
    FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID, get_profile,
)

from test_research_report import _report

_NATIVE_PROFILES = (*FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID)

LARGE = (1.666e11, -1.093e11, -5.464e10, 30000., 20000., -5000.)
EPOCHS = (0., 1004169273.4122404)


def _bodies(*, physical: bool = False) -> Any:
    import numpy as np
    from tudatpy.dynamics import environment_setup
    settings = environment_setup.BodyListSettings("SSB", "J2000")
    settings.add_empty_settings("Spacecraft")
    settings.get("Spacecraft").constant_mass = 2000.
    settings.get("Spacecraft").rotation_model_settings = environment_setup.rotation_model.custom_inertial_direction_based(
        lambda epoch: (0.,1.,0.), "J2000", "VehicleFixed",
    )
    if physical:
        for i,name in enumerate(trajectory.PHYSICAL_BODY_NAMES):
            settings.add_empty_settings(name)
            settings.get(name).ephemeris_settings = environment_setup.ephemeris.constant(
                np.asarray([1e12+i*1e9,1e12,1e12,0.,0.,0.]), "SSB", "J2000",
            )
            settings.get(name).gravity_field_settings = environment_setup.gravity_field.central(1.)
    return environment_setup.create_system_of_bodies(settings)


@pytest.mark.live
def test_actual_constant_origin_is_explicit_ssb_j2000_and_time_independent() -> None:
    bodies = _bodies()
    name = composer._install_constant_arc_origin("synthetic-origin",bodies,0,LARGE[:3])
    model = bodies.get(name).ephemeris
    assert (model.frame_origin,model.frame_orientation) == ("SSB","J2000")
    for epoch in EPOCHS:
        assert tuple(model.cartesian_state(epoch)) == (*LARGE[:3],0.,0.,0.)
    assert bodies.global_frame_origin() == "SSB" and bodies.global_frame_orientation() == "J2000"


@pytest.mark.live
@pytest.mark.parametrize("profile_id",_NATIVE_PROFILES)
@pytest.mark.parametrize("epoch",EPOCHS)
@pytest.mark.parametrize("mode",["translated-large","translated-zero","legacy-large"])
def test_native_state_dependent_global_rhs_and_guidance_frame(
    profile_id: str,epoch: float,mode: str,
) -> None:
    """An affine positional RHS sees reconstructed global states, never local rho."""
    import numpy as np
    from tudatpy.dynamics import propagation_setup
    bodies = _bodies(physical=True)
    initial = LARGE if mode != "translated-zero" else (0.,0.,0.,1000.,1500.,-500.)
    origin = initial[:3]
    name = "SSB"
    if mode != "legacy-large":
        name = composer._install_constant_arc_origin("synthetic-rhs",bodies,0,origin)
    equilibrium = initial[0]+1000.
    omega = .001
    recorded: list[tuple[float,tuple[float,...]]] = []
    guidance = trajectory._build_tnw_direction_callback("synthetic-rhs",bodies,"departure",0.,0.)

    def rhs(at: float) -> Any:
        state = tuple(float(v) for v in bodies.get("Spacecraft").state)
        if math.isfinite(at):
            recorded.append((at,state))
            # Native force dependencies below update the physical Moon state.
            direction = guidance(at)
            moon = bodies.get("Moon").state
            relative_velocity = [state[i]-float(moon[i]) for i in range(3,6)]
            length = math.hypot(*relative_velocity)
            assert math.dist(direction,[v/length for v in relative_velocity]) <= 1e-12
        return np.asarray([-omega**2*(state[0]-equilibrium),0.,0.])

    force_settings = {body:[propagation_setup.acceleration.point_mass_gravity()]
                      for body in trajectory.PHYSICAL_BODY_NAMES}
    force_settings["Spacecraft"] = [propagation_setup.acceleration.custom(rhs)]
    accelerations = propagation_setup.create_acceleration_models(
        bodies,{"Spacecraft":force_settings},["Spacecraft"],["SSB"],
    )
    integrator = trajectory._build_integrator_from_profile("synthetic-rhs","coast",get_profile(profile_id).settings_for("coast"))
    end = epoch+100.25
    termination = propagation_setup.propagator.time_termination(end,terminate_exactly_on_final_condition=True)
    local = initial if mode == "legacy-large" else (0.,0.,0.,*initial[3:])
    kwargs = {} if mode == "legacy-large" else {"integration_origin_name":name}
    settings = trajectory._build_coupled_arc_settings("synthetic-rhs",bodies,accelerations,local,
        2000.,epoch,integrator,termination,thrust_enabled=False,**kwargs)
    budget = trajectory._RefinementBudget("synthetic-rhs",300.)
    budget.begin_control()
    native = trajectory._run_native_arc(budget,bodies,settings,first_in_evaluation=True)
    trajectory._read_completed_arc_state("synthetic-rhs","coast",native,end)
    assert (max(native.state_history_time_object)-end).to_float() == 0.
    assert recorded
    if mode != "translated-zero":
        assert all(abs(state[0]-initial[0]) < 1e7 for _,state in recorded)
    for at,raw in native.state_history_time_object.items():
        t = (at-epoch).to_float()
        expected = (equilibrium+(initial[0]-equilibrium)*math.cos(omega*t)+initial[3]/omega*math.sin(omega*t),
                    initial[1]+initial[4]*t,initial[2]+initial[5]*t,
                    -(initial[0]-equilibrium)*omega*math.sin(omega*t)+initial[3]*math.cos(omega*t),
                    initial[4],initial[5])
        values = [float(v) for v in np.asarray(raw).reshape(7)]
        restored = values[:6] if mode == "legacy-large" else [values[i]+origin[i] if i<3 else values[i] for i in range(6)]
        assert math.dist(restored[:3],expected[:3]) <= .01
        assert math.dist(restored[3:],expected[3:]) <= 1e-6
        assert abs(values[6]-2000.) <= 1e-8


def _analytic(t: float,initial: tuple[float,...],duration: float) -> tuple[float,...]:
    """Independent Decimal80 exact-force solution, including both mass handoffs."""
    with localcontext() as context:
        context.prec = 80
        state = list(map(Decimal.from_float,initial))
        mass = Decimal(2000)
        exhaust = Decimal.from_float(9.80665)*Decimal(450)
        rate = Decimal(1000)/exhaust
        left = Decimal.from_float(t)
        for span,burn in ((10.,True),(duration-20.,False),(10.,True)):
            dt = min(left,Decimal.from_float(span))
            if dt <= 0:
                break
            delta = [v*dt for v in state[3:]]
            if burn:
                final = mass-rate*dt
                delta[1] += exhaust*(dt+final/rate*(final/mass).ln())
                next_vy = state[4]+exhaust*(mass/final).ln()
                mass = final
            else:
                next_vy = state[4]
            state[:3] = [x+dx for x,dx in zip(state[:3],delta)]
            state[4] = next_vy
            left -= dt
        return tuple(float(v) for v in (*state,mass))


@pytest.mark.live
@pytest.mark.parametrize("profile_id",_NATIVE_PROFILES)
@pytest.mark.parametrize("epoch",EPOCHS)
def test_actual_three_arc_translation_history_guards_and_mass(
    monkeypatch: pytest.MonkeyPatch,profile_id: str,epoch: float,
) -> None:
    import numpy as np
    from tudatpy.dynamics import environment_setup, propagation_setup
    report = _report()
    scenario = replace(report.scenario,spacecraft=replace(report.scenario.spacecraft,max_thrust_n=1000.,isp_s=450.))
    duration = 100.25
    end = epoch+duration
    epochs = (epoch,epoch+10.,end-10.,end)
    labels = {at:f"2031-01-01T00:0{i}:00Z" for i,at in enumerate(epochs)}
    monkeypatch.setattr(composer.ephemeris,"tdb_to_utc",lambda at:labels[at])
    initial = replace(report.nominal.boundaries[0],epoch_utc=labels[epoch],epoch_tdb_s=epoch,
                      position_m=LARGE[:3],velocity_m_s=LARGE[3:])
    target = replace(initial,label="target",epoch_utc=labels[end],epoch_tdb_s=end)
    bodies = _bodies(physical=True)
    collision = trajectory._CollisionResource("synthetic","synthetic","synthetic",.001,
        tuple(trajectory._CollisionSurfaceResource(body,(1.,)*3,(1.,)*3,1.) for body in trajectory.PHYSICAL_BODY_NAMES))
    environment = SimpleNamespace(model_id=trajectory.PHYSICAL_MODEL_IDENTIFIER,origin="SSB",orientation="J2000",
        initial_epoch_tdb_s=epoch,final_epoch_tdb_s=end,bodies=bodies,collision_resource=collision)

    def install(cid: object,bodies: Any,spacecraft: Any,burn_id: str,*angles: float) -> None:
        environment_setup.add_engine_model("Spacecraft",burn_id+"-main",
            propagation_setup.thrust.custom_thrust_magnitude_fixed_isp(lambda at:1000.,450.),
            bodies,np.asarray([1.,0.,0.]))

    def forces(cid: object,env: Any,*,burn_id: str|None=None) -> Any:
        force = {} if burn_id is None else {"Spacecraft":[propagation_setup.acceleration.thrust_from_engine(burn_id+"-main")]}
        return propagation_setup.create_acceleration_models(bodies,{"Spacecraft":force},["Spacecraft"],["SSB"])

    guards: list[tuple[float,tuple[float,...],float]] = []
    classify = trajectory._classify_environment_trial_state
    def guard(budget: Any,env: Any,at: float,state: Any,mass: Any,dry: Any) -> Any:
        guards.append((at,tuple(float(v) for v in state),float(mass)))
        return classify(budget,env,at,state,mass,dry)
    histories: list[Any] = []
    native_run = trajectory._run_native_arc
    def run(budget: Any,bodies: Any,settings: Any,*,first_in_evaluation: bool) -> Any:
        native = native_run(budget,bodies,settings,first_in_evaluation=first_in_evaluation)
        histories.append(native)
        return native
    monkeypatch.setattr(trajectory,"_install_tnw_engine",install)
    monkeypatch.setattr(trajectory,"_build_arc_force_models",forces)
    monkeypatch.setattr(trajectory,"_classify_environment_trial_state",guard)
    monkeypatch.setattr(trajectory,"_run_native_arc",run)
    budget = _ResearchBudget("synthetic-three-arcs",300.)
    result = composer._compose_research_run(budget,scenario,environment,initial,target,report.seed_controls,
        tighter=False,register_control=True,explicit_profile=get_profile(profile_id),origin_mode="arc-start-constant-inertial")
    assert result.outcome == "completed",result.reason
    assert result.progress == ResearchProgress(3,3) and budget.control_attempts == 1
    assert result.origin_mode == "arc-start-constant-inertial" and not result.continuous_safety_verified
    ledger = json.loads(result.origin_ledger_json)
    assert len(ledger["arcs"]) == len(histories) == 3
    for i,(entry,native) in enumerate(zip(ledger["arcs"],histories)):
        offset = tuple(float.fromhex(word) for word in entry["origin_position_m_hex"])
        assert offset == result.boundaries[i].position_m
        assert (max(native.state_history_time_object)-epochs[i+1]).to_float() == 0.
        for at,raw in native.state_history_time_object.items():
            values = [float(v) for v in np.asarray(raw).reshape(7)]
            restored = [values[j]+offset[j] if j<3 else values[j] for j in range(7)]
            expected = _analytic((at-epoch).to_float(),LARGE,duration)
            assert math.dist(restored[:3],expected[:3]) <= .01
            assert math.dist(restored[3:6],expected[3:6]) <= 1e-6
            assert abs(restored[6]-expected[6]) <= 1e-8
    assert guards and result.checked_state_count == len(guards)
    for _,state,_ in guards:
        assert all(abs(a-b)<1e7 for a,b in zip(state[:3],LARGE[:3]))



@pytest.mark.live
@pytest.mark.parametrize("profile_id",_NATIVE_PROFILES)
def test_same_prebuilt_force_map_has_exact_global_input_and_force_parity(profile_id: str) -> None:
    """Use identical native force objects at identical SSB state/epoch/mass."""
    import numpy as np
    from tudatpy.dynamics import propagation_setup
    bodies = _bodies()
    epoch = EPOCHS[1]
    name = composer._install_constant_arc_origin("synthetic-force-parity",bodies,0,LARGE[:3])
    mode = ["ssb"]
    initial_calls: dict[str,list[Any]] = {"ssb":[],"translated":[]}
    expected_words = tuple(v.hex() for v in LARGE)

    def rhs(at: float) -> Any:
        state = tuple(float(v) for v in bodies.get("Spacecraft").state)
        mass = float(bodies.get("Spacecraft").mass)
        force = (-1e-6*(state[0]-(LARGE[0]+1000.))*2000./mass,
                 1e-7*state[4],-1e-7*state[5])
        if at == epoch and tuple(v.hex() for v in state) == expected_words:
            initial_calls[mode[0]].append((at.hex(),expected_words,mass.hex(),tuple(v.hex() for v in force)))
        return np.asarray(force)

    accelerations = propagation_setup.create_acceleration_models(bodies,
        {"Spacecraft":{"Spacecraft":[propagation_setup.acceleration.custom(rhs)]}},["Spacecraft"],["SSB"])
    end = epoch+1.25
    for selected in ("ssb","translated"):
        mode[0] = selected
        integrator = trajectory._build_integrator_from_profile("synthetic-force-parity","coast",get_profile(profile_id).settings_for("coast"))
        termination = propagation_setup.propagator.time_termination(end,terminate_exactly_on_final_condition=True)
        initial = LARGE if selected == "ssb" else (0.,0.,0.,*LARGE[3:])
        kwargs = {} if selected == "ssb" else {"integration_origin_name":name}
        settings = trajectory._build_coupled_arc_settings("synthetic-force-parity",bodies,accelerations,
            initial,2000.,epoch,integrator,termination,thrust_enabled=False,**kwargs)
        budget = trajectory._RefinementBudget("synthetic-force-parity",300.)
        budget.begin_control()
        native = trajectory._run_native_arc(budget,bodies,settings,first_in_evaluation=True)
        trajectory._read_completed_arc_state("synthetic-force-parity","coast",native,end)
    assert initial_calls["ssb"] and initial_calls["translated"]
    assert set(initial_calls["ssb"]) == set(initial_calls["translated"])

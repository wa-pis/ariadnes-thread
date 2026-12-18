"""Powered departure qualification with artificial data only; no retained run."""
from __future__ import annotations

from decimal import Decimal, localcontext
import math
from pathlib import Path
import time
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as composer
from space_nav import research_sensitivity_native as native
from space_nav import trajectory
from space_nav.errors import TrajectoryRefinementError
from space_nav.research_precision_profiles import FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID, get_profile
from test_research_common_entry_coast_native import _artificial_environment
from test_research_fixed_origin_native import EPOCHS, LARGE
from test_research_precision_native import translated_case
from test_research_report import _report

_T2 = FIXED_ORIGIN_PROFILE_IDS[2]
_T3 = STEP_REFINEMENT_PROFILE_ID
_ZERO = {"equal": True, "delta_s_hex": "0x0.0p+0"}
_CONTROLS = (0.0, 0.0, 31.25, 0.0, 0.0, 1.0)


def _entry(origin: tuple[float, ...], velocity: tuple[float, ...], start: float,
           mass_kg: float) -> dict[str, Any]:
    return {
        "origin_name": "AriadnaResearchOrigin0", "origin_position_m_hex": [v.hex() for v in origin],
        "initial_local_state_si_hex": [v.hex() for v in (0.0, 0.0, 0.0, *velocity, mass_kg)],
        "initial_epoch_tdb_s_hex": start.hex(), "scheduled_end_epoch_tdb_s_hex": (start + _CONTROLS[2]).hex(),
    }


@pytest.mark.live
def test_departure_native_merge_keeps_same_projected_epoch_keys_separate() -> None:
    from tudatpy.astro.time_representation import Time

    start = Time(EPOCHS[1])
    delay_s = math.ulp(EPOCHS[1]) / 8.0
    left, right = start + delay_s, start + 2.0 * delay_s
    end = start + 1.0
    assert start.to_float() == left.to_float() == right.to_float()
    result = native.compare_departure_times((start, left, end), (start, right, end))
    assert result == {"start": _ZERO, "end": _ZERO, "merge": [
        [0, 0, "0x0.0p+0"], [1, None, None], [None, 1, None], [2, 2, "0x0.0p+0"],
    ]}
    later = end + delay_s
    assert end.to_float() == later.to_float()
    result = native.compare_departure_times((start, left, end), (start, right, later))
    assert result["end"]["equal"] is False
    assert float.fromhex(result["end"]["delta_s_hex"]) > 0.0
    assert result["merge"][-2:] == [[2, None, None], [None, 2, None]]
    with pytest.raises(ValueError, match="ordered native keys"):
        native.compare_departure_times((start, start, end), (start, right, end))


def _analytic(dt_s: float, velocity_m_s: tuple[float, ...], scenario: Any) -> tuple[float, ...]:
    """Constant prograde thrust with constant mass loss, in the local inertial frame."""
    craft = scenario.spacecraft
    with localcontext() as context:
        context.prec = 70
        t = Decimal(dt_s)
        mass = Decimal(craft.initial_mass_kg)
        exhaust = Decimal(9.80665) * Decimal(craft.isp_s)
        mass_rate = Decimal(craft.max_thrust_n) / exhaust
        final_mass = mass - t * mass_rate
        v = tuple(map(Decimal, velocity_m_s))
        speed = sum(c*c for c in v).sqrt()
        gain = exhaust * (mass / final_mass).ln()
        travel = exhaust * (t + final_mass / mass_rate * (final_mass / mass).ln())
        return tuple(map(float, (
            *((dt * t + dt * travel / speed) for dt in v),
            *((dt + dt * gain / speed) for dt in v), final_mass,
        )))


@pytest.mark.live
@pytest.mark.parametrize("start", EPOCHS)
@pytest.mark.parametrize(("role", "profile_id"), [("departure-t2", _T2), ("departure-t3", _T3)])
def test_powered_departure_matches_analytic_state_and_mass_at_each_full_step(
    start: float, role: str, profile_id: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tudatpy.astro.time_representation import Time
    from tudatpy.dynamics import propagation_setup

    scenario = _report().scenario
    velocity = (1.0, 2.0, -3.0)
    entry = _entry(LARGE[:3], velocity, start, scenario.spacecraft.initial_mass_kg)
    end = float.fromhex(entry["scheduled_end_epoch_tdb_s_hex"])
    env = _artificial_environment(start, end)
    budget = trajectory._RefinementBudget("artificial-powered-departure", 60.0, max_arcs_per_evaluation=1)
    calls: list[str] = []
    original_install = trajectory._install_tnw_engine

    def install(cid: object, bodies: Any, craft: Any, burn_id: Any, azimuth: float, elevation: float) -> str:
        assert (burn_id, azimuth, elevation) == ("departure", 0.0, 0.0)
        calls.append("engine")
        return original_install(cid, bodies, craft, burn_id, azimuth, elevation)

    def forces(cid: object, environment: Any, *, burn_id: str | None = None) -> Any:
        assert burn_id == "departure"
        calls.append("force")
        # Tiny artificial lunar gravity keeps Moon state available to the real TNW
        # callback. At the fixture distance it is negligible for the analytic check.
        return propagation_setup.create_acceleration_models(
            environment.bodies, {"Spacecraft": {
                "Moon": [propagation_setup.acceleration.point_mass_gravity()],
                "Spacecraft": [propagation_setup.acceleration.thrust_from_engine("departure-main")],
            }}, ["Spacecraft"], ["SSB"],
        )

    monkeypatch.setattr(trajectory, "_install_tnw_engine", install)
    monkeypatch.setattr(trajectory, "_build_arc_force_models", forces)
    row: dict[str, Any] = {"role": role, "profile": profile_id}
    keys = composer._propagate_powered_departure(budget, scenario, env, entry, _CONTROLS, row)
    assert calls == ["engine", "force"] and row["entry"] == entry and row["thrust_enabled"] is True
    assert keys[0] == Time(start) and keys[-1] == Time(end)
    assert row["scheduled_cutoff_time"] == _ZERO
    assert (row["control_attempts"], row["attempted_arcs"], row["completed_arcs"]) == (0, 1, 1)
    assert row["settings"] == get_profile(profile_id).settings_for("departure-burn")
    trace = row["step_trace"]
    assert trace["arc"] == "departure-burn" and trace["maximum_interval_s_hex"] == row["settings"]["maximum_step_s"].hex()
    assert trace["intervals_s_hex"] == [(right - left).to_float().hex() for left, right in zip(keys, keys[1:])]
    assert row["checked_state_count"] > len(keys)
    assert row["history"][0]["local_si_hex"] == entry["initial_local_state_si_hex"]
    assert row["history"][-1]["local_si_hex"] == row["local_end_si_hex"]
    for key, sample in zip(keys, row["history"], strict=True):
        assert sample["epoch_tdb_s_hex"] == key.to_float().hex()
        values = tuple(map(float.fromhex, sample["local_si_hex"]))
        expected = _analytic((key - Time(start)).to_float(), velocity, scenario)
        assert math.dist(values[:3], expected[:3]) <= 1e-6
        assert math.dist(values[3:6], expected[3:6]) <= 1e-8
        assert abs(values[6]-expected[6]) <= 1e-9
    assert row["end_si_hex"] == [
        v.hex() for v in composer._restore_ssb(tuple(map(float.fromhex, row["local_end_si_hex"][:6])), LARGE[:3])
    ] + [row["local_end_si_hex"][6]]


@pytest.mark.live
@pytest.mark.parametrize("offset", [False, True])
def test_powered_readback_uses_native_terminal_word_even_when_projected_labels_collide(
    offset: bool, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tudatpy.astro.time_representation import Time

    start = EPOCHS[1]
    end = start + _CONTROLS[2]
    tiny_s = math.ulp(end) / 8.0
    before_cutoff, cutoff = Time(end) - tiny_s, Time(end)
    last_time = cutoff + tiny_s if offset else cutoff
    assert before_cutoff.to_float() == last_time.to_float() == end
    assert before_cutoff < last_time
    scenario = _report().scenario
    velocity = (1.0, 2.0, -3.0)
    entry = _entry(LARGE[:3], velocity, start, scenario.spacecraft.initial_mass_kg)
    env = _artificial_environment(start, end)
    row: dict[str, Any] = {"role": "departure-t2", "profile": _T2}
    budget = trajectory._RefinementBudget("artificial-native-collision", 20.0, max_arcs_per_evaluation=1)
    steps = [Time(start) + float(i) for i in range(32)]
    state = {at: (float(i), 0.0, 0.0, *velocity, 2000.0 - i/100.0) for i, at in enumerate(steps)}
    state[before_cutoff] = (32.0, 0.0, 0.0, *velocity, 1999.68)
    state[last_time] = (33.0, 0.0, 0.0, *velocity, 1999.67)

    def fake_native(work: Any, *args: Any, first_in_evaluation: bool) -> Any:
        work.begin_arc(first_in_evaluation=first_in_evaluation)
        return SimpleNamespace(
            integration_completed_successfully=True, state_history_time_object=state,
            state_history={end: state[before_cutoff]},
        )

    monkeypatch.setattr(trajectory, "_install_tnw_engine", lambda *a: None)
    monkeypatch.setattr(trajectory, "_build_arc_force_models", lambda *a, **k: None)
    monkeypatch.setattr(trajectory, "_build_coupled_arc_settings", lambda *a, **k: SimpleNamespace(
        processing_settings=SimpleNamespace(results_save_frequency_in_steps=1),
    ))
    monkeypatch.setattr(trajectory, "_run_native_arc", fake_native)
    keys = composer._propagate_powered_departure(budget, scenario, env, entry, _CONTROLS, row)
    assert keys[-2:] == (before_cutoff, last_time)
    assert row["history"][-2:] == [
        {"epoch_tdb_s_hex": end.hex(), "local_si_hex": [v.hex() for v in state[at]]}
        for at in (before_cutoff, last_time)
    ]
    assert row["local_end_si_hex"] == [v.hex() for v in state[last_time]]
    assert row["scheduled_cutoff_time"] == {"equal": not offset, "delta_s_hex": (last_time - cutoff).to_float().hex()}


@pytest.mark.live
def test_powered_guard_refuses_dry_ignition_before_engine_or_native_arc(monkeypatch: pytest.MonkeyPatch) -> None:
    scenario = _report().scenario
    env = _artificial_environment(0.0, _CONTROLS[2])
    row: dict[str, Any] = {"role": "departure-t2", "profile": _T2}
    budget = trajectory._RefinementBudget("artificial-dry-departure", 20.0, max_arcs_per_evaluation=1)
    entry = _entry(LARGE[:3], (1.0, 2.0, -3.0), 0.0, scenario.spacecraft.dry_mass_kg)
    monkeypatch.setattr(trajectory, "_install_tnw_engine", lambda *a: pytest.fail("engine installed despite refusal"))
    monkeypatch.setattr(trajectory, "_run_native_arc", lambda *a, **k: pytest.fail("refused departure integrated"))
    with pytest.raises(TrajectoryRefinementError, match="rejected-dry-mass"):
        composer._propagate_powered_departure(budget, scenario, env, entry, _CONTROLS, row)
    assert row["history"] == [] and row["attempted_arcs"] == 0 and row["checked_state_count"] == 1


@pytest.mark.parametrize("first_fails", [False, True])
def test_powered_factory_uses_only_admitted_order_and_fresh_environments(
    first_fails: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    inputs, overrides, engineering, _ = translated_case(tmp_path, monkeypatch)
    api = native._dependencies()
    api.coast_budget = trajectory._RefinementBudget
    initial = inputs["native"]["prior"]["initial_state"]
    mass = inputs["initial_mass_kg"]
    api.scenario(None).spacecraft.initial_mass_kg = mass
    entry = _entry(tuple(initial["position_m"]), tuple(initial["velocity_m_s"]), initial["epoch_tdb_s"], mass)
    command = [v.hex() for v in _CONTROLS]
    environments: list[Any] = []

    def fake_departure(budget: Any, scenario: Any, env: Any, point: dict[str, Any],
                       controls: tuple[float, ...], row: dict[str, Any]) -> object:
        assert budget.max_arcs_per_evaluation == 1 and budget.control_attempts == 0
        assert point == entry and point is not entry and controls == _CONTROLS
        assert row["environment_inventory"] == inputs["context"]["environment"]
        environments.append(env)
        if first_fails:
            raise RuntimeError("artificial departure refusal")
        return env

    api.powered_departure = fake_departure
    deadline = time.monotonic() + 20.0
    evaluate, verify = native.prepare_powered_departure(
        inputs, deadline, numerical_source_sha256=overrides,
        engineering_source_sha256=engineering, entry=entry, controls_hex=command,
    )
    t2 = {"role": "departure-t2", "profile": _T2, "controls_hex": command}
    t3 = {"role": "departure-t3", "profile": _T3, "controls_hex": command}
    with pytest.raises(ValueError, match="no retry"):
        evaluate(t3, deadline)
    with pytest.raises(ValueError, match="no retry"):
        evaluate({**t2, "controls_hex": command[:-1]}, deadline)
    assert not environments
    if first_fails:
        with pytest.raises(RuntimeError, match="artificial departure refusal"):
            evaluate(t2, deadline)
        with pytest.raises(ValueError, match="no retry"):
            evaluate(t3, deadline)
        assert len(environments) == 1
    else:
        one = evaluate(t2, deadline)
        two = evaluate(t3, deadline)
        assert one is environments[0] and two is environments[1] and one is not two
    with pytest.raises(ValueError, match="no retry"):
        evaluate(t2, deadline)
    verify(deadline)

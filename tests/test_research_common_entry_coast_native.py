"""Common-entry artificial native oracles; no retained state or SPICE."""

from __future__ import annotations

from copy import deepcopy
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
from space_nav.research_precision_profiles import (
    FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID, get_profile,
)
from test_research_fixed_origin_native import EPOCHS, LARGE, _bodies
from test_research_precision_native import translated_case
from test_research_report import _report


_T2 = FIXED_ORIGIN_PROFILE_IDS[2]
_T3 = STEP_REFINEMENT_PROFILE_ID


def _entry(start: float, end: float, *, mass: float = 2000.0) -> dict[str, Any]:
    return {
        "origin_name": "AriadnaResearchOrigin1",
        "origin_position_m_hex": [v.hex() for v in LARGE[:3]],
        "initial_local_state_si_hex": [v.hex() for v in (0., 0., 0., 1., 2., -3., mass)],
        "initial_epoch_tdb_s_hex": start.hex(),
        "scheduled_end_epoch_tdb_s_hex": end.hex(),
    }


def _artificial_environment(start: float, end: float) -> Any:
    collision = trajectory._CollisionResource(
        "synthetic", "synthetic", "synthetic", .001,
        tuple(trajectory._CollisionSurfaceResource(body, (1.,)*3, (1.,)*3, 1.)
              for body in trajectory.PHYSICAL_BODY_NAMES),
    )
    return SimpleNamespace(
        model_id=trajectory.PHYSICAL_MODEL_IDENTIFIER, origin="SSB", orientation="J2000",
        initial_epoch_tdb_s=start - 10.0, final_epoch_tdb_s=end + 10.0,
        bodies=_bodies(physical=True), collision_resource=collision,
    )


@pytest.mark.live
@pytest.mark.parametrize("start", EPOCHS)
def test_common_entry_native_pair_matches_independent_ballistic_state(
    start: float, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tudatpy.dynamics import propagation_setup

    end = start + 21600.25
    entry = _entry(start, end)
    archived = deepcopy(entry)
    scenario = _report().scenario
    seen: list[object] = []
    histories: list[Any] = []
    samples: list[tuple[float, tuple[float, ...], float]] = []
    original_native = trajectory._run_native_arc
    original_guard = trajectory._classify_environment_trial_state

    def forces(cid: object, env: Any, *, burn_id: str | None = None) -> Any:
        assert burn_id is None
        seen.append(env.bodies)
        return propagation_setup.create_acceleration_models(
            env.bodies, {"Spacecraft": {}}, ["Spacecraft"], ["SSB"],
        )

    def no_engine(*args: object) -> None:
        pytest.fail("an engine cannot be installed for the common-entry coast")

    def capture_native(budget: Any, bodies: Any, settings: Any, *, first_in_evaluation: bool) -> Any:
        assert first_in_evaluation
        result = original_native(budget, bodies, settings, first_in_evaluation=True)
        histories.append(result.state_history_time_object)
        return result

    def capture_guard(budget: Any, env: Any, at: float, state: Any, mass: Any, dry: float) -> Any:
        samples.append((at, tuple(map(float, state)), float(mass)))
        return original_guard(budget, env, at, state, mass, dry)

    monkeypatch.setattr(trajectory, "_build_arc_force_models", forces)
    monkeypatch.setattr(trajectory, "_install_tnw_engine", no_engine)
    monkeypatch.setattr(trajectory, "_run_native_arc", capture_native)
    monkeypatch.setattr(trajectory, "_classify_environment_trial_state", capture_guard)
    keys = []
    for profile_id in (_T2, _T3):
        budget = trajectory._RefinementBudget("artificial-common-entry", 60., max_arcs_per_evaluation=1)
        env = _artificial_environment(start, end)
        row: dict[str, Any] = {}
        sample_count = len(samples)
        keys.append(composer._propagate_common_entry_coast(budget, scenario, env, entry, profile_id, row))
        assert row["entry"] == archived == entry
        assert row["actual_profile"] == profile_id and row["thrust_enabled"] is False
        assert (row["control_attempts"], row["attempted_arcs"], row["completed_arcs"]) == (0, 1, 1)
        assert row["checked_state_count"] == len(samples) - sample_count
        assert "No RK minor-stage or continuous-interval guarantee" in row["check_coverage"]
        assert row["settings"] == get_profile(profile_id).settings_for("coast")
        assert row["step_trace"]["initial_epoch_tdb_s_hex"] == start.hex()
        assert row["step_trace"]["terminal_epoch_tdb_s_hex"] == end.hex()
        assert row["step_trace"]["native_start_error_s_hex"] == row["step_trace"]["native_final_error_s_hex"] == "0x0.0p+0"
        assert row["step_trace"]["maximum_interval_s_hex"] == row["settings"]["maximum_step_s"].hex()
        assert row["step_trace"]["interval_count"] == len(histories[-1])-1
        for at, raw in histories[-1].items():
            dt = (at - start).to_float()
            values = tuple(map(float, raw.reshape(7)))
            assert math.dist(values[:3], (dt, 2*dt, -3*dt)) <= 0.01
            assert math.dist(values[3:6], (1., 2., -3.)) <= 1e-6
            assert values[6] == 2000.0
        target = tuple(a + v*(end-start) for a, v in zip(LARGE[:3], (1., 2., -3.)))
        out = list(map(float.fromhex, row["end_si_hex"]))
        assert math.dist(out[:3], target) <= 0.01 and out[6] == 2000.0
    assert len(seen) == 2 and seen[0] is not seen[1]
    assert all(abs(state[0]-LARGE[0]) < 22000 and mass == 2000 for _, state, mass in samples)
    assert native.compare_common_entry_times(*keys) == {"equal": True, "delta_s_hex": "0x0.0p+0"}


@pytest.mark.live
def test_native_coepoch_comparison_refuses_a_mismatch_hidden_by_float_rounding() -> None:
    from tudatpy.astro.time_representation import Time

    epoch = EPOCHS[1]
    first = Time(epoch)
    second = first + math.ulp(epoch) / 8.
    assert first.to_float() == second.to_float()
    assert abs((second - epoch).to_float()) < 1e-6
    receipt = native.compare_common_entry_times(first, second)
    assert receipt["equal"] is False
    assert 0. < float.fromhex(receipt["delta_s_hex"]) < math.ulp(epoch) / 2.


@pytest.mark.live
def test_dry_mass_guard_refuses_common_entry_before_native_attempt(monkeypatch: pytest.MonkeyPatch) -> None:
    scenario = _report().scenario
    start, end = 0., 100.
    env = _artificial_environment(start, end)
    budget = trajectory._RefinementBudget("dry-common-entry", 30., max_arcs_per_evaluation=1)
    row: dict[str, Any] = {}
    monkeypatch.setattr(trajectory, "_run_native_arc", lambda *a, **k: pytest.fail("dry cutoff integrated"))
    with pytest.raises(TrajectoryRefinementError, match="rejected-dry-mass"):
        composer._propagate_common_entry_coast(
            budget, scenario, env, _entry(start, end, mass=scenario.spacecraft.dry_mass_kg), _T2, row,
        )
    assert row["attempted_arcs"] == 0 and row["checked_state_count"] == 1
    assert "end_si_hex" not in row


@pytest.mark.parametrize("first_fails", [False, True])
def test_prepared_coast_only_calls_each_allowed_role_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, first_fails: bool,
) -> None:
    inputs, overrides, engineering, _ = translated_case(tmp_path, monkeypatch)
    api = native._dependencies()
    api.coast_budget = trajectory._RefinementBudget
    original_environment = api.physical._build_physical_environment
    environments: list[Any] = []
    entry = _entry(110.0, 1050.0)
    calls = []

    def make_environment(*args: Any, **kwargs: Any) -> Any:
        env = original_environment(*args, **kwargs)
        environments.append(env)
        return env

    def fake_coast(
        budget: Any, scenario: Any, env: Any, point: dict[str, Any], profile: str, row: dict[str, Any],
    ) -> object:
        assert point == entry and point is not entry
        assert budget.max_arcs_per_evaluation == 1 and budget.control_attempts == 0
        assert row["environment_inventory"] == inputs["native"]["prior"]["environment"]
        calls.append(profile)
        if first_fails:
            raise RuntimeError("artificial coast refusal")
        return env

    api.coast = fake_coast
    api.physical._build_physical_environment = make_environment
    deadline = time.monotonic() + 20
    evaluate, verify = native.prepare_common_entry_coast(
        inputs, deadline, numerical_source_sha256=overrides,
        engineering_source_sha256=engineering, entry=entry,
    )
    with pytest.raises(ValueError, match="no retry"):
        evaluate({"profile": _T3}, deadline)
    assert not calls
    if first_fails:
        with pytest.raises(RuntimeError, match="artificial coast refusal"):
            evaluate({"profile": _T2}, deadline)
        with pytest.raises(ValueError, match="no retry"):
            evaluate({"profile": _T3}, deadline)
        with pytest.raises(ValueError, match="no retry"):
            evaluate({"profile": _T2}, deadline)
        assert calls == [_T2] and len(environments) == 1
    else:
        first = evaluate({"profile": _T2}, deadline)
        second = evaluate({"profile": _T3}, deadline)
        assert first is environments[0] and second is environments[1] and first is not second
        with pytest.raises(ValueError, match="no retry"):
            evaluate({"profile": _T3}, deadline)
        assert calls == [_T2, _T3]
    verify(deadline)


@pytest.mark.live
@pytest.mark.parametrize("start", EPOCHS)
def test_fixed_origin_cutoff_pair_uses_nonzero_state_mass_and_native_keys(
    start: float, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import numpy as np
    from tudatpy.dynamics import propagation_setup

    end = start + 21600.25
    a, b = _entry(start, end), _entry(start, end)
    switch = (0.25, -0.5, 0.125, 1.125, 1.75, -3.25, 1900.)
    b["initial_local_state_si_hex"] = [v.hex() for v in switch]
    scenario = _report().scenario
    counts: list[int] = []
    histories: list[dict[Any, Any]] = []
    inputs: list[object] = []
    guard_rows: list[tuple[tuple[float, ...], float]] = []
    original_native = trajectory._run_native_arc
    original_guard = trajectory._classify_environment_trial_state

    def forces(cid: object, env: Any, *, burn_id: str | None = None) -> Any:
        assert burn_id is None
        inputs.append(env.bodies)

        def acceleration(at: float) -> Any:
            mass = env.bodies.get("Spacecraft").mass
            return np.asarray([1.0 / mass, 0.0, 0.0])

        return propagation_setup.create_acceleration_models(
            env.bodies, {"Spacecraft": {"Spacecraft": [propagation_setup.acceleration.custom(acceleration)]}},
            ["Spacecraft"], ["SSB"],
        )

    def capture_native(budget: Any, bodies: Any, settings: Any, *, first_in_evaluation: bool) -> Any:
        assert first_in_evaluation
        result = original_native(budget, bodies, settings, first_in_evaluation=True)
        histories.append(result.state_history_time_object)
        return result

    def capture_guard(budget: Any, env: Any, at: float, state: Any, mass: Any, dry: float) -> Any:
        guard_rows.append((tuple(map(float, state)), float(mass)))
        return original_guard(budget, env, at, state, mass, dry)

    def no_engine(*args: object) -> None:
        pytest.fail("the fixed-origin cutoff coast cannot install an engine")

    monkeypatch.setattr(trajectory, "_build_arc_force_models", forces)
    monkeypatch.setattr(trajectory, "_run_native_arc", capture_native)
    monkeypatch.setattr(trajectory, "_classify_environment_trial_state", capture_guard)
    monkeypatch.setattr(trajectory, "_install_tnw_engine", no_engine)
    keys = []
    for role, entry in (("replay-control", a), ("switched-cutoff", b)):
        env = _artificial_environment(start, end)
        budget = trajectory._RefinementBudget("artificial-fixed-origin", 60., max_arcs_per_evaluation=1)
        if role == "switched-cutoff":
            with pytest.raises(ValueError, match="invalid common-entry coast input"):
                composer._propagate_common_entry_coast(budget, scenario, env, entry, _T3, {})
            assert budget.native_arc_propagations == 0
        row: dict[str, Any] = {"role": role, "profile": _T3}
        guard_start = len(guard_rows)
        initial = tuple(map(float.fromhex, entry["initial_local_state_si_hex"]))
        mass = initial[6]
        keys.append(composer._propagate_cutoff_state_coast(budget, scenario, env, entry, row))
        h = histories[-1]
        times = sorted(h)
        counts.append(len(times)-1)
        assert keys[-1] == (times[0], times[-1])
        assert row["entry"] == entry and row["thrust_enabled"] is False
        assert row["settings"] == get_profile(_T3).settings_for("coast")
        assert (row["control_attempts"], row["attempted_arcs"], row["completed_arcs"]) == (0, 1, 1)
        assert row["check_coverage"] == composer._COVERAGE
        assert row["checked_state_count"] == len(guard_rows)-guard_start >= len(times)+1
        assert all(m == mass and abs(state[0]-LARGE[0]) < 200000 for state, m in guard_rows[guard_start:])
        assert tuple(float(v).hex() for v in h[times[0]].reshape(7)) == tuple(entry["initial_local_state_si_hex"])
        trace = row["step_trace"]
        assert trace["save_frequency_in_steps"] == 1 and trace["interval_count"] == counts[-1]
        assert trace["initial_epoch_tdb_s_hex"] == start.hex() and trace["terminal_epoch_tdb_s_hex"] == end.hex()
        assert trace["native_start_error_s_hex"] == trace["native_final_error_s_hex"] == "0x0.0p+0"
        assert trace["maximum_interval_s_hex"] == 2700.0.hex()
        assert trace["intervals_s_hex"] == [(v-u).to_float().hex() for u, v in zip(times, times[1:])]
        for at, raw in h.items():
            dt = (at - start).to_float()
            values = tuple(map(float, raw.reshape(7)))
            expected_position = (initial[0]+initial[3]*dt+dt*dt/(2*mass),
                                 initial[1]+initial[4]*dt, initial[2]+initial[5]*dt)
            expected_velocity = (initial[3]+dt/mass, initial[4], initial[5])
            assert math.dist(values[:3], expected_position) <= 0.01
            assert math.dist(values[3:6], expected_velocity) <= 1e-6 and values[6] == mass
        assert row["end_si_hex"] == [
            v.hex() for v in composer._restore_ssb(h[times[-1]].reshape(7)[:6], LARGE[:3])
        ]+[mass.hex()]
    assert len(inputs) == 2 and inputs[0] is not inputs[1]
    expected = {"equal": True, "delta_s_hex": "0x0.0p+0"}
    assert native.compare_cutoff_state_times(*keys) == {"start": expected, "end": expected}


@pytest.mark.live
def test_cutoff_native_time_receipts_do_not_trust_matching_float_labels() -> None:
    from tudatpy.astro.time_representation import Time

    epoch = EPOCHS[1]
    first = Time(epoch)
    later = first + math.ulp(epoch) / 8.0
    assert first.to_float() == later.to_float()
    for b, expected in (((first, later), (True, False)), ((later, first), (False, True))):
        receipt = native.compare_cutoff_state_times((first, first), b)
        assert (receipt["start"]["equal"], receipt["end"]["equal"]) == expected


def test_prepared_cutoff_uses_admitted_entries_in_order_on_fresh_environments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    inputs, overrides, engineering, _ = translated_case(tmp_path, monkeypatch)
    api = native._dependencies()
    api.coast_budget = trajectory._RefinementBudget
    a, b = _entry(110.0, 1050.0), _entry(110.0, 1050.0)
    b["initial_local_state_si_hex"][:3] = [v.hex() for v in (0.25, 0.5, -0.125)]
    a_saved, b_saved = deepcopy(a), deepcopy(b)
    roles = ("replay-control", "switched-cutoff")
    native_inputs: list[tuple[object, dict[str, Any]]] = []

    def fake(
        budget: Any, scenario: Any, env: Any, entry: dict[str, Any], row: dict[str, Any],
    ) -> tuple[object, object]:
        assert budget.max_arcs_per_evaluation == 1
        assert row["role"] == roles[len(native_inputs)]
        native_inputs.append((env, entry))
        return env, env

    api.cutoff_coast = fake
    deadline = time.monotonic() + 30.0
    kwargs = {"numerical_source_sha256": overrides, "engineering_source_sha256": engineering}
    with pytest.raises(ValueError, match="one origin and schedule"):
        native.prepare_cutoff_state_coast(
            inputs, deadline, entries=(a, {**b, "initial_epoch_tdb_s_hex": 111.0.hex()}), **kwargs,
        )
    evaluate, verify = native.prepare_cutoff_state_coast(inputs, deadline, entries=(a, b), **kwargs)
    a["initial_local_state_si_hex"][3] = 100.0.hex()
    b["initial_local_state_si_hex"][3] = 200.0.hex()
    with pytest.raises(ValueError, match="no retry"):
        evaluate({"profile": _T3, "role": roles[1]}, deadline)
    assert not native_inputs
    a_keys = evaluate({"profile": _T3, "role": roles[0]}, deadline)
    b_keys = evaluate({"profile": _T3, "role": roles[1]}, deadline)
    with pytest.raises(ValueError, match="no retry"):
        evaluate({"profile": _T3, "role": roles[1]}, deadline)
    assert a_keys[0] is native_inputs[0][0] and b_keys[0] is native_inputs[1][0]
    assert native_inputs[0][0] is not native_inputs[1][0]
    assert [entry for _, entry in native_inputs] == [a_saved, b_saved]
    verify(deadline)

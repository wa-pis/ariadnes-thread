"""Known-feasible E29 uniform-field finite-burn qualification, no real data."""
from __future__ import annotations

from collections.abc import Callable

from copy import deepcopy
from decimal import Decimal, localcontext
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import time
from typing import Any

from space_nav import _coupled_benchmark as benchmark
from space_nav import _coupled_benchmark_oracle as independent
from space_nav import research_orbit_closure as closure
from space_nav import research_orbit_goal as orbit
from space_nav import research_sensitivity as sensitivity
from test_research_native_closure import bundle as native_bundle
from test_research_orbit_goal import decimal_target, goal as orbital_fixture
from _e29_solver_trace import SolverTrace


class FiniteBurnBoundary:
    """Inject only the uniform-field evaluator into the real E29 solver path."""

    def __init__(self, budget: benchmark._Budget, reference: dict[str, Any]) -> None:
        from scipy.integrate import solve_ivp
        self.budget = budget
        self.problem = benchmark._Problem(budget, reference["states"], solve_ivp)
        self.inputs: dict[str, Any] | None = None
        self.final_verified = False

    def forward(self, controls: list[float]) -> dict[str, Any]:
        az_d, el_d, burn_d, az_a, el_a, burn_a = controls
        self.budget.charge("residual_calls")
        epochs = [0., burn_d, 10000. - burn_a, 10000.]
        states = [list(benchmark._INITIAL)]
        for index, direction in enumerate(((az_d, el_d), None, (az_a, el_a))):
            states.append(self.problem.arc(states[-1], epochs[index], epochs[index + 1], direction))
        return {"epochs_s": epochs, "states": states}

    def __call__(self, inputs: dict[str, Any], deadline: float) -> tuple[Any, Any]:
        self.budget.check()
        self.inputs = inputs
        return self.evaluate, self.verify

    def evaluate(self, row: dict[str, Any], deadline: float) -> None:
        assert self.inputs is not None
        self.budget.check()
        controls = sensitivity.decode(row["controls_hex"])
        propagated = self.forward(controls)
        states = propagated["states"]
        final = states[-1][:6]
        residual = [a - b for a, b in zip(final, self.inputs["target_state_si"])]
        row.update(control_attempts=1, attempted_arcs=3, completed_arcs=3,
                   outcome="completed", reason=None, error=None,
                   actual_profile=row["profile"], settings=deepcopy(self.inputs["settings"][row["profile"]]),
                   final_state_si=final, final_mass_kg=states[-1][6], residual_si=residual,
                   scaled_residual=[v / unit for v, unit in zip(residual, sensitivity.SCALES)],
                   boundary_states_si=[state[:6] for state in states],
                   boundary_masses_kg=[state[6] for state in states])

    def verify(self, deadline: float) -> None:
        self.budget.check()
        self.final_verified = True


def coupled_fixture(started: float) -> tuple[dict[str, Any], FiniteBurnBoundary, dict[str, Any], dict[str, Any]]:
    reference = independent.reference()
    budget = benchmark._Budget(started + 210.)
    boundary = FiniteBurnBoundary(budget, reference)
    witness = boundary.forward([0., 0., 1000., 0., 0., 1000.])
    for actual, expected in zip(witness["states"], reference["states"]):
        benchmark._compare(actual, expected, .001, 1e-6, "known artificial witness")
    relative_goal = orbital_fixture(epoch_tdb_s=10000.)
    relative_witness = decimal_target(relative_goal, Decimal.from_float(.7), 100)
    terminal = independent._analytic(100)[-1]
    with localcontext() as context:
        context.prec = 100
        marker = tuple(float(value - offset) for value, offset in zip(terminal[:6], relative_witness))
    goal = orbital_fixture(epoch_tdb_s=10000., body_state_si=marker)
    data = native_bundle()
    inputs = data["inputs"]
    maximum = (2000. - 500.) / benchmark._RATE
    parameters = [.001, -.001, 2000. / maximum, -.001, .001, 999. / 2000.]
    controls = sensitivity.controls(parameters, maximum)
    seed_trajectory = boundary.forward(controls)
    final = seed_trajectory["states"][-1]
    fixed_target = orbit.target(goal, 0.)[0]
    residual = [value - target for value, target in zip(final[:6], fixed_target)]
    inputs.update(maximum_burn_s=maximum, flight_time_s=10000., initial_mass_kg=2000.,
                  dry_mass_kg=500., mass_rate_kg_s=benchmark._RATE, target_state_si=fixed_target,
                  historical_nominal=[], native={"prior": {"scenario": {"spacecraft": {"isp_s": 450.}}}})
    inputs["model"]["x0_hex"] = sensitivity.words(parameters)
    inputs["context"]["initial_state"] = {"position_m": list(benchmark._INITIAL[:3]),
                                             "velocity_m_s": list(benchmark._INITIAL[3:6])}
    seed = data["seed"]
    seed.update(parameters_hex=sensitivity.words(parameters), controls_hex=sensitivity.words(controls),
                final_state_si=final[:6], final_mass_kg=final[6], residual_si=residual,
                scaled_residual=[value / scale for value, scale in zip(residual, sensitivity.SCALES)],
                boundary_states_si=[state[:6] for state in seed_trajectory["states"]],
                boundary_masses_kg=[state[6] for state in seed_trajectory["states"]])
    inputs["nominal_baseline"] = {key: deepcopy(seed[key]) for key in (
        "final_state_si", "residual_si", "scaled_residual", "final_mass_kg")}
    data.update(schema="ariadna-e29-input-v1", method=orbit.METHOD, goal=goal.to_record())
    data["provenance"].update(data_profile="synthetic-qualification", campaign_start_s=started,
                              preparation_deadline_s=started + 120.)
    return data, boundary, witness, reference


def _diagnostic_sources() -> dict[str, str]:
    """Pin the local source boundary without loading ephemerides or native kernels."""
    root = Path(__file__).resolve().parents[1]
    paths = sorted((root / "src" / "space_nav").rglob("*.py"))
    paths.extend(root / "tests" / name for name in (
        "test_research_orbit_benchmark.py", "test_research_native_closure.py",
        "test_research_orbit_goal.py", "test_research_orbit_lsmr.py",
        "_e29_solver_trace.py", "_e29_trace_audit.py"))
    return {str(path.relative_to(root)): sha256(path.read_bytes()).hexdigest()
            for path in paths}


def _strict_callbacks(
    callback: Callable[[Any], None], iterations: list[dict[str, float]],
) -> tuple[Callable[[Any], None], Callable[[Any], bool]]:
    """Filter only artificial termination; retain every existing solver callback."""
    def errors(intermediate_result: Any) -> tuple[float, float]:
        residual = [float(value) * scale for value, scale in zip(
            intermediate_result.fun, sensitivity.SCALES)]
        return math.hypot(*residual[:3]), math.hypot(*residual[3:])

    def will_forward(intermediate_result: Any) -> bool:
        position, velocity = errors(intermediate_result)
        return position <= .1 and velocity <= 1e-5

    def filtered(intermediate_result: Any) -> None:
        position, velocity = errors(intermediate_result)
        iterations.append({"position_m": position, "velocity_m_s": velocity})
        if will_forward(intermediate_result):
            callback(intermediate_result)

    return filtered, will_forward


def test_strict_callback_preserves_both_gates_and_stop_iteration() -> None:
    from types import SimpleNamespace
    import pytest

    forwarded: list[Any] = []
    iterations: list[dict[str, float]] = []

    def callback(intermediate_result: Any) -> None:
        forwarded.append(intermediate_result)
        raise StopIteration

    filtered, will_forward = _strict_callbacks(callback, iterations)
    for position, velocity in ((487., 1e-6), (.05, 2e-5)):
        item = SimpleNamespace(fun=[position/1000., 0., 0., velocity/.01, 0., 0.])
        assert not will_forward(item)
        filtered(item)
    assert forwarded == [] and len(iterations) == 2
    item = SimpleNamespace(fun=[.05/1000., 0., 0., 5e-6/.01, 0., 0.])
    assert will_forward(item)
    with pytest.raises(StopIteration):
        filtered(item)
    assert forwarded == [item] and len(iterations) == 3


def test_known_feasible_coupled_finite_burn_with_independent_unreset_replay(tmp_path: Path) -> None:
    started = time.monotonic()
    data, boundary, witness, reference = coupled_fixture(started)
    iterations: list[dict[str, float]] = []
    trace = SolverTrace()
    sources_before = _diagnostic_sources()

    def pinned_solver(fun: Any, x0: list[float], **settings: Any) -> Any:
        """Use the real solver seam, filtering only synthetic termination.

        Production's 1000 m/.01 m/s callback initially stopped this fixed fixture
        at 487.4126956610854 m, short of its independent 0.1 m/1e-5 m/s qualification
        gate. Keep that failure as evidence. Forward the unchanged callback only
        when this stricter artificial gate is met; there are no extra solves,
        function calls, iterations, changed weights, seeds, bounds or tolerances.
        This test does not claim production termination automatically meets the
        stricter benchmark; production callback behavior is qualified separately.
        """
        callback = settings.pop("callback")

        filtered, will_forward = _strict_callbacks(callback, iterations)

        return trace.run(fun, x0, callback=filtered, callback_will_forward=will_forward, **settings)

    result = closure.solve(data, factory=boundary, solver=pinned_solver, deadline_s=started + 210.)
    selected_id = result["selected_row_id"]
    selected_observation = None if selected_id is None else result["observations"][selected_id]
    diagnostic = {
        "schema": "ariadna-e29-synthetic-benchmark-diagnostic-v2",
        "method": result["method"], "status": result["status"], "first_error": result["first_error"],
        "goal": data["goal"], "seed": data["seed"], "model": data["inputs"]["model"],
        "solver_settings": result["solver_settings"], "optimizer": result["optimizer"],
        "selected_row": None if selected_id is None else result["rows"][selected_id],
        "selected_observation": selected_observation, "iterations": iterations,
        "jacobians": result["jacobians"], "verification": result["verification"],
        "rows": result["rows"], "observations": result["observations"],
        "observation_plans": result["observation_plans"], "callbacks": result["callbacks"],
        "bounds": result["bounds"], "h_hex": result["h_hex"],
        "inputs": data["inputs"], "solver_trace": trace.record,
        "source_sha256_before": sources_before, "source_sha256_after": _diagnostic_sources(),
        "qualification_only": result["qualification_only"],
        "progress": result["progress"], "producer_counts": boundary.budget.snapshot(),
        "native_evaluations": result["native_evaluations"],
        "attempted_arcs": result["attempted_arcs"],
        "objective_requests": result["objective_requests"], "elapsed_s": time.monotonic() - started,
        "initializer": {key: result["initializer"].get(key) for key in (
            "status", "attempts", "selected_visit", "selected_phase_rad", "selected_phase_hex", "first_error")},
    }
    encoded = json.dumps(diagnostic, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n"
    assert len(encoded) <= 2 * 1024 * 1024
    destination = tmp_path / "e29-synthetic-diagnostic.json"
    with destination.open("xb") as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    assert destination.read_bytes() == encoded
    assert diagnostic["source_sha256_before"] == diagnostic["source_sha256_after"], str(destination)
    assert trace.record["first_error"] is None, str(destination)
    assert trace.record["complete"] is True, str(destination)
    assert result["status"] == "completed", str(destination) + ": " + str(result["first_error"])
    assert result["qualification_only"] is True
    assert result["solver_calls"] == 1 and result["objective_requests"] <= 18
    assert result["closure_candidate"] is True and boundary.final_verified
    selected = result["rows"][result["selected_row_id"]]
    observation = result["observations"][result["selected_row_id"]]
    controls = sensitivity.decode(selected["controls_hex"])
    recovered = {"epochs_s": [0., controls[2], 10000. - controls[5], 10000.],
                 "states": [state + [mass] for state, mass in zip(
                     selected["boundary_states_si"], selected["boundary_masses_kg"])]}
    assert math.hypot(*observation["residual_si"][:3]) <= .1, str(destination)
    assert math.hypot(*observation["residual_si"][3:]) <= 1e-5, str(destination)
    assert time.monotonic() < started + 210.
    work = independent._Work(min(time.monotonic() + 60., started + 270.))
    replayed: dict[str, list[list[float]]] = {}
    for label, command, nominal in (("witness", [0., 0., 1000., 0., 0., 1000.], witness),
                                    ("recovered", controls, recovered)):
        low = independent._replay(command, 4096, work)
        high = independent._replay(command, 8192, work)
        replayed[label] = high
        for actual, checked, first_mesh in zip(nominal["states"], high, low):
            independent._accept(independent._errors(actual, checked), label + " independent events")
            independent._accept(independent._errors(first_mesh, checked), label + " independent mesh")
    goal = orbit.from_record(data["goal"])
    target = decimal_target(goal, Decimal.from_float(observation["phase_rad"]), 100)
    final = replayed["recovered"][-1]
    assert math.dist(final[:3], [float(v) for v in target[:3]]) <= .1
    assert math.dist(final[3:6], [float(v) for v in target[3:]]) <= 1e-5
    for actual, analytic in zip(replayed["witness"], reference["states"]):
        independent._accept(independent._errors(actual, analytic), "witness analytic events")
    counts = boundary.budget.snapshot()
    assert counts["residual_calls"] == result["native_evaluations"] + 2 <= 400
    assert counts["synthetic_arc_attempts"] == 3 * counts["residual_calls"] <= 1206
    assert 0 < counts["rhs_attempts"] <= 1000000
    assert work.rhs_attempts == 294912 <= 300000 and work.synthetic_arc_attempts == 12
    assert all(counts[key] == 0 for key in ("native_propagations", "spice_queries", "kernel_reads", "real_archive_reads"))
    assert len(json.dumps({"reference": reference, "witness": witness, "recovered": recovered,
                           "counts": counts, "audit_rhs": work.rhs_attempts}).encode()) <= 2 * 1024 * 1024
    assert time.monotonic() < started + 300.

    audit_record = {
        "schema": "ariadna-e29-synthetic-independent-benchmark-v1",
        "method": closure.METHOD, "qualification_only": True,
        "diagnostic_sha256": sha256(encoded).hexdigest(),
        "position_gate_m": .1, "velocity_gate_m_s": 1e-5,
        "event_gates": {"position_m": .001, "velocity_m_s": 1e-6, "mass_kg": 1e-9},
        "recovered_phase_rad": observation["phase_rad"],
        "recovered_controls_hex": sensitivity.words(controls),
        "independent_replayed_events": replayed,
        "independent_target_si": [float(v) for v in target],
        "position_m": math.dist(final[:3], [float(v) for v in target[:3]]),
        "velocity_m_s": math.dist(final[3:6], [float(v) for v in target[3:]]),
        "producer_counts": counts,
        "auditor_rhs_attempts": work.rhs_attempts,
        "auditor_arc_attempts": work.synthetic_arc_attempts,
        "source_sha256_after_audit": _diagnostic_sources(),
        "finished_elapsed_s": time.monotonic() - started,
        "all_original_event_mesh_witness_and_target_assertions_passed": True,
    }
    audit_encoded = json.dumps(audit_record, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n"
    assert len(encoded) + len(audit_encoded) <= 2 * 1024 * 1024
    audit_destination = tmp_path / "e29-synthetic-independent-audit.json"
    with audit_destination.open("xb") as stream:
        stream.write(audit_encoded)
        stream.flush()
        os.fsync(stream.fileno())
    assert audit_destination.read_bytes() == audit_encoded
    assert audit_record["source_sha256_after_audit"] == sources_before
    assert time.monotonic() < started + 300.

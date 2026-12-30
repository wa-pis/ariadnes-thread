"""One ADR0421 probe and, conditionally, one centered finite-burn fit."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
from itertools import product
import math
from pathlib import Path
import sys
import time
from typing import Any

from .. import research_central_trial as chart
from .. import research_continuous_shooting as continuous
from .. import research_native_closure as native
from .. import research_orbit_closure as orbit_fit
from .. import research_orbit_goal as orbit
from .. import research_precision_profiles as profiles
from .. import research_sensitivity as sensitivity
from ..research_departure_refinement.evidence import equal, require
from . import audit

SCENARIO = "e31-dry450-fixed-geometry-v1"
SCHEMA = "ariadna-e31-result-v1"
ROLES = ("seed-t2", "seed-t3", "probe-t2", "probe-t3")
T2 = profiles.FIXED_ORIGIN_PROFILE_IDS[2]
T3 = profiles.STEP_REFINEMENT_PROFILE_ID
DEADLINE = continuous.DEADLINE
_COUNTERS = ("objective_requests", "jacobians", "native_evaluations", "control_attempts",
             "attempted_arcs", "completed_arcs", "callbacks", "solver_calls")
_TERMINATION = {-2: "callback-stop", 0: "platform-counter-ceiling", 1: "stationary",
                2: "cost-stagnation", 3: "step-stagnation", 4: "cost-step-stagnation"}


def _words(values: list[float]) -> list[str]:
    return [sensitivity.number(v).hex() for v in values]


def _geometry(plan: dict[str, Any]) -> tuple[orbit.OrbitGoal, dict[str, Any]]:
    """Apply the inherited inward chart recipe to the new physical domain."""
    bundle = plan["bundle"]
    inputs = bundle["inputs"]
    require(inputs["initial_mass_kg"] == 2000 and inputs["dry_mass_kg"] == 450, "E31 masses")
    _, base = sensitivity._validate_inputs(inputs)
    require(equal(inputs["settings"], {"nominal": profiles.get_profile(T2).settings(),
                                        "tighter": profiles.get_profile(T3).settings()}), "fixed T2/T3 settings")
    goal = orbit.from_record(bundle["goal"])
    origin, _ = orbit.target(goal, 0.)
    target = inputs["target_state_si"]
    require(math.dist(origin[:3], target[:3]) <= .001
            and math.dist(origin[3:], target[3:]) <= 1e-6, "unchanged zero-phase F0 parity")
    require(equal(bundle["numerical_policy"], orbit_fit.span_policy(orbit_fit.PADDED_EXACT_EPOCH_SPAN_METHOD)),
            "inherited epoch margin and span factors")
    h = [float(Fraction(step)*Fraction(factor)) for step, factor in zip(base, orbit_fit.SPAN_FACTORS, strict=True)]
    require(all(math.isfinite(step) and step > 0 for step in h), "finite positive inherited stencil")
    lo = [math.nextafter(float(Fraction(lower)+Fraction(step)), math.inf)
          for lower, step in zip(sensitivity.LOWER, h, strict=True)]
    hi = [math.nextafter(float(Fraction(upper)-Fraction(step)), -math.inf)
          for upper, step in zip(sensitivity.UPPER, h, strict=True)]
    lo[2] = orbit_fit._epoch_lower(inputs, h, lo, hi)
    for name in ("seed", "probe"):
        q = sensitivity.decode(plan[f"{name}_q_hex"], name)
        require(all(a < v < b for a, v, b in zip(lo, q, hi, strict=True)), f"{name} must be interior")
        require(_words(chart._physical(q, inputs)) == plan[f"{name}_controls_hex"], f"{name} chart words")
    for corner in product(*zip(lo, hi, strict=True)):
        chart._physical(list(corner), inputs)
        _stencil(list(corner), h, inputs, check_directions=False)

    incoming = sensitivity.decode(plan["seed_q_hex"], "seed")+[0.]
    lo.append(-math.tau)
    hi.append(math.tau)
    center = orbit_fit._initial_point(incoming, lo, hi)
    zlo, zhi = continuous.centered_bounds(center, lo, hi)
    initial = orbit_fit._initial_point([0.]*7, zlo, zhi)
    return goal, {
        "incoming_q_hex": _words(incoming), "center_q_hex": _words(center), "h_hex": _words(h),
        "q_bounds": {"lower_hex": _words(lo), "upper_hex": _words(hi)},
        "z_bounds": {"lower_hex": _words(zlo), "upper_hex": _words(zhi)},
        "initial_z_hex": _words(initial), "initial_q_hex": _words(continuous.mapped_point(center, initial, lo, hi)),
        "solver_settings": continuous.solver_settings(),
        "units": {"position": "m", "velocity": "m/s", "mass": "kg",
                  "origin": "SSB", "orientation": "J2000", "time_scale": "TDB seconds since J2000"},
    }


def _stencil(q: list[float], h: list[float], inputs: dict[str, Any], *, check_directions: bool = True) -> None:
    center = tuple(_words(chart._physical(q, inputs)))
    seen = {center}
    for axis, step in enumerate(h):
        for sign in (1, -1):
            p = list(q)
            p[axis] = float(Fraction(q[axis])+sign*Fraction(step))
            require(sign*(Fraction(p[axis])-Fraction(q[axis])) > 0, "collapsed chart stencil")
            command = tuple(_words(chart._physical(p, inputs)))
            if check_directions:
                require(command not in seen, "aliased physical stencil")
            seen.add(command)


class _Fit(continuous._Run):
    """Reuse the pinned optimizer/recorder with explicit stencil alias refusal."""

    def jac(self, displacement: Any) -> list[list[float]]:
        _, q = self.q(displacement)
        _stencil(q[:6], sensitivity.decode(self.plan["h_hex"], "stencil"), self.inputs)
        return super().jac(displacement)


def observation(record: dict[str, Any]) -> dict[str, Any]:
    """Bind the physical row and the delivered target at its single phase."""
    obs = record["observation"]
    return {**record["row"], "phase_hex": obs["phase_hex"], "target_si_hex": _words(obs["target_state_si"])}


def row_epochs(row: dict[str, Any], inputs: dict[str, Any]) -> None:
    """Require the native adapter's exact coepoch and sampled-event evidence."""
    epochs = row["e31_native_epochs"]
    require(type(epochs) is list and len(epochs) == 4 and all(
        type(item) is dict and set(item) == {"actual", "scheduled"}
        and type(item["actual"]) is str and item["actual"] and item["actual"] == item["scheduled"]
        for item in epochs), "four exact native epoch receipts")
    require(len({item["actual"] for item in epochs}) == 4, "distinct native events")
    d, a = (inputs["context"]["candidate"][f"{side}_epoch_tdb_s"] for side in ("departure", "arrival"))
    cmd = sensitivity.decode(row["controls_hex"], "actual command")
    expected = [d, d+cmd[2], a-cmd[5], a]
    require(equal(row["boundary_epochs_tdb_s"], expected)
            and [item["actual"] for item in epochs] == _words(expected)
            and all(x < y for x, y in zip(expected, expected[1:])), "scheduled forward boundary epochs")
    require(row["boundary_labels"] == ["departure-ignition", "departure-cutoff", "arrival-ignition", "arrival-cutoff"],
            "boundary identities")
    require(row["event_coverage"]["complete"] is True and row["event_coverage"]["checked_arc_count"] == 3,
            "all three sampled event checks completed")


def _returned(run: _Fit, solver: Callable[..., Any]) -> tuple[dict[str, str], dict[str, Any], list[float], list[float]]:
    state, journal = run.state, run.journal
    state["counters"]["solver_calls"] += 1
    journal.checkpoint()
    fit = solver(run.fun, [0.]*7, jac=run.jac, bounds=(run.zlower, run.zupper),
                 callback=run.callback, **continuous.solver_settings())
    raw = native._optimizer(fit)
    returned = {"optimizer": raw, "raw_z_hex": None, "q_hex": None, "selected": None}
    try:
        z, q = run.q(raw["x"])
        raw["x_hex"] = _words(z)
        returned.update(raw_z_hex=_words(z), q_hex=_words(q))
        ref, payload = journal.objective(z, q)
        returned["selected"] = ref
    finally:
        state["optimizer"] = journal.append("optimizer-return", returned)
    status = raw["status"]
    require(type(status) is int and status in _TERMINATION and raw["success"] is (status > 0), "genuine solver status")
    require(all(type(raw[name]) is int and raw[name] == state["counters"][counter]
                for name, counter in (("nfev", "objective_requests"), ("njev", "jacobians"))), "genuine solver counts")
    require(status != 0 or raw["nfev"] == sys.maxsize, "actual platform-counter ceiling")
    residual = orbit_fit._solver_residual(orbit_fit.PADDED_EXACT_EPOCH_SPAN_METHOD, raw["fun"])
    require(_words(residual) == _words(payload["observation"]["scaled_residual"]), "genuine returned residual")
    for key in ("grad", "active_mask"):
        continuous._vector(raw[key])
    for key in ("cost", "optimality"):
        sensitivity.number(raw[key], key)
    require((status == -2) == (run.stop is not None), "genuine callback stop status")
    if run.stop is not None:
        require(run.stop["raw_z_hex"] == _words(z) and run.stop["q_hex"] == _words(q), "callback returned identity")
    state.update(selected=ref, termination=_TERMINATION[status])
    journal.checkpoint()
    return ref, payload, z, q


def execute(plan: dict[str, Any], directory: Path, *, prepare: Callable[..., Any],
            solver: Callable[..., Any] | None = None, clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Run a single admitted E31 plan; injected factories are for software qualification."""
    directory.mkdir()
    started = sensitivity.number(clock(), "start time")
    state: dict[str, Any] = {
        "schema": SCHEMA, "scenario": SCENARIO, "input_sha256": None, "plan_sha256": None,
        "status": "preflight-refused", "first_error": None, "resource_error": None,
        "records": 0, "last_record_sha256": None, "counters": dict.fromkeys(_COUNTERS, 0),
        "started_monotonic_s": started, "finished_monotonic_s": None, "elapsed_s": None,
        "response": None, "optimizer": None, "selected": None, "verification": {},
        "confirmation": None, "termination": None, "final_resources_verified": False,
        "qualification_only": plan["bundle"]["provenance"]["data_profile"] == "synthetic-qualification",
        "model_adopted": False, "scientific_acceptance": False, "continuous_safety_verified": False,
        "confirmed_closure": False,
    }
    journal = continuous._Journal(directory, state)
    verify = None
    run = None
    try:
        state["input_sha256"] = continuous._exclusive(directory/"input.json", plan)
        require(plan["bundle"]["provenance"]["data_profile"] in ("synthetic-qualification", "retained"),
                "known E31 data profile")
        require(solver is None or state["qualification_only"], "injected solver only for artificial qualification")
        goal, geometry = _geometry(plan)
        phase = sensitivity.number(float.fromhex(plan["phase_hex"]), "seed phase")
        require(phase.hex() == plan["phase_hex"] == orbit.canonical_phase(phase, 0.).hex(), "canonical seed phase")
        state.update(phase0_rad=phase, phase0_hex=phase.hex())
        state["plan_sha256"] = continuous._exclusive(directory/"plan.json", geometry)
        run = _Fit(plan["bundle"], goal, geometry, state, journal, clock)
        evaluate, verify = prepare({**deepcopy(plan), "inputs": deepcopy(run.inputs)})
        require(callable(evaluate) and callable(verify), "prepared evaluator and resource verifier")

        def measured(row: dict[str, Any], deadline: float) -> None:
            e31_profile = T3 if row["profile"] == "tighter" else T2
            row["e31_profile"] = e31_profile
            evaluate(row, deadline)
            require(row["e31_profile"] == e31_profile, "retained registered profile")
            row_epochs(row, run.inputs)

        run.evaluate = measured
        refs, rows = [], []
        for role in ROLES:
            name = role.split("-")[0]
            ref, payload = run.row(sensitivity.decode(plan[f"{name}_q_hex"], name)+[0.],
                                   role, tighter=role.endswith("-t3"))
            refs.append(ref)
            rows.append(observation(payload))
        decision = audit.response(rows)
        state["response"] = journal.append("e31-response", {"references": refs, "decision": decision})
        if decision["resolved"] is not True:
            state["termination"] = "response-unresolved"
        else:
            if solver is None:
                from scipy import __version__, optimize
                require(__version__ == "1.17.1", "pinned SciPy1.17.1")
                solver = optimize.least_squares
            _, selected, z, q = _returned(run, solver)
            center = observation(selected)
            state["confirmation"] = audit.confirmation(center, None, None)
            if state["confirmation"]["nominal_closure"]:
                ref, repeat = run.row(q, "returned-repeat", raw_z=z, parent=center["id"])
                state["verification"]["repeat"] = ref
                repeated = observation(repeat)
                state["confirmation"] = audit.confirmation(center, repeated, None)
                require(state["confirmation"]["repeat_exact"] is True, "exact T2 return replay")
                ref, tight = run.row(q, "returned-tighter", raw_z=z, parent=repeated["id"], tighter=True)
                state["verification"]["tighter"] = ref
                state["confirmation"] = audit.confirmation(center, repeated, observation(tight))
        state["status"] = "completed"
    except BaseException as exc:
        _failure(state, journal, exc)
    finally:
        if callable(verify):
            try:
                verify(DEADLINE)
                require(run is not None and continuous._bytes(plan["bundle"]) == run.frozen, "final immutable E31 input")
                state["final_resources_verified"] = True
            except BaseException as exc:
                state["resource_error"] = f"{type(exc).__name__}: {exc}"
                _failure(state, journal, exc)
        state["confirmed_closure"] = bool(state["status"] == "completed" and state["final_resources_verified"]
                                         and state["confirmation"] and state["confirmation"]["confirmed_closure"])
        finished = sensitivity.number(clock(), "finish time")
        state.update(finished_monotonic_s=finished, elapsed_s=finished-started)
        journal.checkpoint()
        continuous._exclusive(directory/"result.json", state)
    return deepcopy(state)


def _failure(state: dict[str, Any], journal: continuous._Journal, exc: BaseException) -> None:
    error = f"{type(exc).__name__}: {exc}"
    state["first_error"] = state["first_error"] or error
    state["status"] = "partial-failed" if state["counters"]["native_evaluations"] else "preflight-refused"
    state["termination"] = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
    journal.append("e31-failure", {"error": error, "first_error": state["first_error"]})

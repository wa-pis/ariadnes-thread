"""One admitted E24 nominal trial; native imports remain behind the factory.

States use SI, SSB/J2000, and TDB seconds since J2000. Collection preserves a
failed attempt and never retries a row or changes a frozen command.
"""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
import hashlib
import json
import math
import time
from typing import Any

from . import research_sensitivity as sensitivity
from .errors import EphemerisError, TrajectoryRefinementError

Evaluator = Callable[[dict[str, Any], float], None]
Finalizer = Callable[[float], None]
Factory = Callable[[dict[str, Any], float], tuple[Evaluator, Finalizer]]
_ERRORS = (ValueError, RuntimeError, OSError, ArithmeticError, ImportError,
           TypeError, KeyError, EphemerisError, TrajectoryRefinementError)


def _json(value: Any) -> str:
    return json.dumps(value, allow_nan=False, sort_keys=True)


def _pin(value: Any) -> str:
    return hashlib.sha256((_json(value) + "\n").encode()).hexdigest()


def _same(left: Any, right: Any, label: str) -> None:
    if _json(left) != _json(right):
        raise ValueError(f"E24 {label} differs")


def _deadline(start: float, limit_s: float) -> float:
    """Round a deadline inward under exact and binary64 elapsed-time caps."""
    if not math.isfinite(start) or not math.isfinite(limit_s) or start < 0 or limit_s <= 0:
        raise ValueError("finite nonnegative start and positive limit required")
    deadline = start + limit_s
    if not math.isfinite(deadline):
        raise ValueError("finite deadline required")
    while (deadline - start > limit_s
           or Fraction(deadline) - Fraction(start) > Fraction(limit_s)):
        deadline = math.nextafter(deadline, -math.inf)
    if deadline <= start:
        raise ValueError("no representable future deadline within limit")
    return deadline


def _check(deadline_s: float, label: str) -> float:
    now = sensitivity.number(time.monotonic(), "monotonic clock")
    if now >= deadline_s:
        raise TimeoutError(f"E24 {label} deadline exceeded")
    return now


def _plan(bundle: dict[str, Any], proposal: dict[str, Any]) -> list[dict[str, Any]]:
    if (type(bundle) is not dict or set(bundle) - {"generation_method"} != {
        "schema", "response", "inputs", "observed_controls_hex", "e23_provenance"
    } or bundle["schema"] != "ariadna-e24-input-v1"):
        raise ValueError("E24 input schema differs")
    if ("generation_method" in bundle
            and bundle["generation_method"] != "central-slsqp-interior-two-block-v1"):
        raise ValueError("E24 unknown generation_method")
    if ("generation_method" in bundle) != ("generation_method" in proposal):
        raise ValueError("E24 generation_method presence differs")
    if "generation_method" in bundle:
        _same(proposal["generation_method"], bundle["generation_method"], "generation_method")
    inputs, response = bundle["inputs"], bundle["response"]
    x0, _ = sensitivity._validate_inputs(inputs)
    if (proposal.get("schema") != "ariadna-e24-proposal-v1"
            or proposal.get("status") != "ready" or proposal.get("first_error") is not None):
        raise ValueError("E24 ready frozen proposal required")
    _same(proposal["context"], inputs["context"], "proposal context")
    _same(response["context"], inputs["context"], "response context")
    _same(proposal["model"]["x0_hex"], inputs["model"]["x0_hex"], "proposal center")
    _same(response["x0_hex"], inputs["model"]["x0_hex"], "response center")
    _same(proposal["provenance"], {
        "response": response["provenance"], "e23": bundle["e23_provenance"]
    }, "proposal provenance")
    for key in ("final_state_si", "residual_si", "scaled_residual", "final_mass_kg"):
        _same(response["baseline"][key], inputs["nominal_baseline"][key], "saved baseline " + key)
    candidate = proposal["candidate"]
    parameters = sensitivity.decode(candidate["parameters_hex"], "candidate parameters")
    command = sensitivity.controls(parameters, inputs["maximum_burn_s"])
    command_words = sensitivity.words(command)
    _same(command_words, candidate["controls_hex"], "candidate command mapping")
    observed = bundle["observed_controls_hex"]
    if type(observed) is not list or len(observed) != 159:
        raise ValueError("E24 requires all 52 E22 and 107 historical control records")
    for old in observed:
        sensitivity.decode(old, "observed controls")
    if command_words in observed:
        raise ValueError("E24 candidate repeats an observed command")
    baseline_words = sensitivity.words(sensitivity.controls(x0, inputs["maximum_burn_s"]))
    _same(response["baseline"]["parameters_hex"], inputs["model"]["x0_hex"], "baseline parameters")
    _same(response["baseline"]["controls_hex"], baseline_words, "baseline controls")
    if command_words == baseline_words:
        raise ValueError("E24 candidate collapsed to baseline")
    plan = []
    for index, role in enumerate(("baseline-first", "candidate", "baseline-last")):
        point = parameters if index == 1 else x0
        controls = command if index == 1 else sensitivity.decode(baseline_words)
        burn_s = controls[2] + controls[5]
        if (burn_s >= inputs["flight_time_s"] or
                inputs["initial_mass_kg"] - inputs["mass_rate_kg_s"] * burn_s < inputs["dry_mass_kg"]):
            raise ValueError("E24 command violates positive coast or dry mass")
        words = sensitivity.words(controls)
        plan.append({
            "index": index, "role": role, "profile": "nominal",
            "parameters": list(point), "parameters_hex": sensitivity.words(point),
            "controls": controls, "controls_hex": words,
            "historical_matches": [i for i, old in enumerate(inputs["historical_nominal"])
                                   if old["controls_hex"] == words],
        })
    return plan


def _mass_ledger(inputs: dict[str, Any], row: dict[str, Any]) -> None:
    masses = row.get("boundary_masses_kg")
    if type(masses) is not list or len(masses) != 4:
        raise ValueError("E24 four boundary masses required")
    masses = [sensitivity.number(value, "boundary mass") for value in masses]
    controls = sensitivity.decode(row["controls_hex"])
    initial, rate = inputs["initial_mass_kg"], inputs["mass_rate_kg_s"]
    first = initial - rate * controls[2]
    expected = [initial, first, first, initial - rate * (controls[2] + controls[5])]
    if (any(not inputs["dry_mass_kg"] <= value <= initial for value in masses)
            or any(abs(actual - wanted) > 1e-6 for actual, wanted in zip(masses, expected))
            or masses[1].hex() != masses[2].hex()
            or masses[-1].hex() != sensitivity.number(row["final_mass_kg"]).hex()):
        raise ValueError("E24 boundary masses violate the physical ledger")


def _counter_totals(state: dict[str, Any]) -> None:
    invalid = []
    for name, maximum in (("control_attempts", 1), ("attempted_arcs", 3), ("completed_arcs", 3)):
        values = [row.get(name) for row in state["rows"]]
        if any(type(value) is not int or not 0 <= value <= maximum for value in values):
            state[name] = None
            invalid.append(name)
        else:
            state[name] = sum(values)
    if invalid:
        raise ValueError(f"E24 invalid partial {invalid[0]}")
    if any(row["completed_arcs"] > row["attempted_arcs"] for row in state["rows"]):
        raise ValueError("E24 completed arcs exceed attempts")


def collect(
    bundle: dict[str, Any], proposal: dict[str, Any], *, factory: Factory | None = None,
    deadline_s: float, preparation_limit_s: float = 60, collection_limit_s: float = 120,
) -> dict[str, Any]:
    """Collect baseline/candidate/baseline once under shared absolute deadlines.

    ``factory`` injects only preparation/evaluation/resource verification. The
    identical input admission, ordering, ledgers and caps run for every factory.
    """
    started = time.monotonic()
    state: dict[str, Any] = {
        "schema": "ariadna-e24-trial-result-v1", "status": "preflight-refused",
        "first_error": None, "proposal": deepcopy(proposal), "profile": "nominal",
        "plan": [], "rows": [], "objective_evaluations": 0,
        "control_attempts": 0, "attempted_arcs": 0, "completed_arcs": 0,
        "final_resources_verified": False, "baseline_comparisons": {},
        "started_monotonic_s": started, "preparation_started_monotonic_s": started,
        "preparation_finished_monotonic_s": None, "collection_started_monotonic_s": None,
        "collection_finished_monotonic_s": None, "finished_monotonic_s": None,
        "preparation_elapsed_s": None, "collection_elapsed_s": None, "elapsed_s": None,
        "deadline_s": None, "preparation_deadline_s": None, "collection_deadline_s": None,
        "scientific_acceptance": False, "model_adopted": False,
    }
    collection_started: float | None = None
    try:
        deadline = sensitivity.number(deadline_s, "deadline_s")
        prep_limit = sensitivity.number(preparation_limit_s, "preparation_limit_s")
        collection_limit = sensitivity.number(collection_limit_s, "collection_limit_s")
        if not 0 < prep_limit <= 60 or not 0 < collection_limit <= 120:
            raise ValueError("E24 preparation/collection caps are 60/120 seconds")
        deadline = min(deadline, _deadline(started, 180.))
        state["deadline_s"] = deadline
        preparation_deadline = min(deadline, _deadline(started, prep_limit))
        state["preparation_deadline_s"] = preparation_deadline
        _check(preparation_deadline, "preparation")
        plan = _plan(bundle, proposal)
        inputs = bundle["inputs"]
        state.update(
            proposal_sha256=_pin(proposal), inputs_sha256=_pin(bundle),
            context=deepcopy(inputs["context"]), input_provenance=deepcopy(inputs["provenance"]),
            e23_provenance=deepcopy(bundle["e23_provenance"]),
            expected_integrator_settings=deepcopy(inputs["settings"]["nominal"]),
            plan=deepcopy(plan),
        )
        native = inputs.get("native", {})
        state.update(
            source_sha256=deepcopy(native.get("prior", {}).get("source_sha256", {})),
            resource_sha256=deepcopy(native.get("preflight", {}).get("resource_sha256", {})),
            conda_record_sha256=deepcopy(native.get("preflight", {}).get("conda_record_sha256", {})),
        )
        frozen_bundle, frozen_proposal = _json(bundle), _json(proposal)
        _check(preparation_deadline, "preparation")
        if factory is None:
            from .research_sensitivity_native import prepare_trial
            factory = prepare_trial
        evaluate, verify_final = factory(inputs, preparation_deadline)
        if not callable(evaluate) or not callable(verify_final):
            raise ValueError("E24 evaluator and final resource verifier required")
        _same(_json(bundle), frozen_bundle, "prepared frozen inputs")
        _same(_json(proposal), frozen_proposal, "prepared frozen proposal")
        collection_started = _check(preparation_deadline, "preparation")
        state.update(preparation_finished_monotonic_s=collection_started,
                     preparation_elapsed_s=collection_started - started,
                     collection_started_monotonic_s=collection_started,
                     collection_deadline_s=min(deadline, _deadline(collection_started, collection_limit)),
                     status="partial-failed")
        collection_deadline = state["collection_deadline_s"]
        for point in plan:
            row_started = _check(collection_deadline, "collection")
            row = deepcopy(point)
            row.update(started_monotonic_s=row_started, control_attempts=0,
                       attempted_arcs=0, completed_arcs=0)
            state["rows"].append(row)
            state["objective_evaluations"] += 1
            try:
                evaluate(row, collection_deadline)
                _check(collection_deadline, "collection")
                _same(_json(bundle), frozen_bundle, "frozen inputs")
                _same(_json(proposal), frozen_proposal, "frozen proposal")
                sensitivity._validate_row(inputs, row, point)
                _mass_ledger(inputs, row)
                if point["index"] == 0:
                    _same(sensitivity.words(row["final_state_si"]),
                          sensitivity.words(inputs["nominal_baseline"]["final_state_si"]),
                          "first baseline SI state words")
                    state["baseline_comparisons"]["first_vs_saved"] = sensitivity._replay(
                        row, inputs["nominal_baseline"])
                if point["index"] == 2:
                    first = state["rows"][0]
                    sensitivity._check_replay(row, first)
                    sensitivity._check_replay(row, inputs["nominal_baseline"])
                    state["baseline_comparisons"].update(
                        last_vs_first=sensitivity._replay(row, first),
                        last_vs_saved=sensitivity._replay(row, inputs["nominal_baseline"]))
            except _ERRORS as exc:
                row.setdefault("outcome", "failed")
                row["error"] = f"{type(exc).__name__}: {exc}"
                state["first_error"] = row["error"]
            finally:
                row["finished_monotonic_s"] = time.monotonic()
                row["elapsed_s"] = row["finished_monotonic_s"] - row_started
                try:
                    _counter_totals(state)
                except ValueError as exc:
                    state["first_error"] = state["first_error"] or f"ValueError: {exc}"
            if state["first_error"] is not None:
                break
        if state["first_error"] is None:
            _check(collection_deadline, "collection")
            verify_final(collection_deadline)
            _check(collection_deadline, "collection")
            _same(_json(bundle), frozen_bundle, "final frozen inputs")
            _same(_json(proposal), frozen_proposal, "final frozen proposal")
            state["final_resources_verified"] = True
            state["status"] = "completed"
    except _ERRORS as exc:
        state["first_error"] = state["first_error"] or f"{type(exc).__name__}: {exc}"
    finally:
        finished = time.monotonic()
        state["finished_monotonic_s"] = finished
        state["elapsed_s"] = finished - started
        if collection_started is None:
            state["preparation_finished_monotonic_s"] = finished
            state["preparation_elapsed_s"] = finished - started
        else:
            state["collection_finished_monotonic_s"] = finished
            state["collection_elapsed_s"] = finished - collection_started
    return state

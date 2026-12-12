"""Independent Decimal90 E24 proposal and complete-result evidence checks.

Inputs retain SI states, SSB/J2000 and TDB seconds since J2000. No proposal
solver, native adapter or producer arithmetic is imported by either auditor.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, localcontext
from hashlib import sha256
import itertools
import json
from typing import Any

from . import research_central_response_audit as oracle

_SCALES = (1000.0, 1000.0, 1000.0, 0.01, 0.01, 0.01)
_INTERIOR_METHOD = "central-slsqp-interior-two-block-v1"
_LOWER = (-3.141592653589793, -1.5707963267948966, 1e-6,
          -3.141592653589793, -1.5707963267948966, 1e-6)
_UPPER = (3.141592653589793, 1.5707963267948966, 1 - 1e-6,
          3.141592653589793, 1.5707963267948966, 1 - 1e-6)


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError(f"E24 audit: {label}")


def _bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, allow_nan=False) + "\n").encode()


def _same(actual: Any, expected: Any, label: str) -> None:
    _require(_bytes(actual) == _bytes(expected), label)


def _hex(values: list[Decimal]) -> list[str]:
    return [float(value).hex() for value in values]


def _round(value: Decimal) -> Decimal:
    result = Decimal.from_float(float(value))
    _require(result.is_finite(), "finite rounded operand")
    return result


def _controls(parameters: list[Decimal], maximum: Decimal) -> list[Decimal]:
    duration = _round(parameters[2] * maximum)
    first = _round(parameters[5] * duration)
    complement = _round(Decimal(1) - parameters[5])
    second = _round(complement * duration)
    return [parameters[0], parameters[1], first, parameters[3], parameters[4], second]


def _physical(parameters: list[Decimal], inputs: dict[str, Any]) -> list[Decimal]:
    _require(all(Decimal.from_float(lo) <= value <= Decimal.from_float(hi)
                 for value, lo, hi in zip(parameters, _LOWER, _UPPER)), "physical chart bounds")
    _require(all(parameters[index] < Decimal.from_float(_UPPER[index]) for index in (0, 3)),
             "canonical half-open azimuth")
    controls = _controls(parameters, oracle._number(inputs["maximum_burn_s"], "maximum burn"))
    duration = controls[2] + controls[5]
    initial = oracle._number(inputs["initial_mass_kg"], "initial mass")
    dry = oracle._number(inputs["dry_mass_kg"], "dry mass")
    rate = oracle._number(inputs["mass_rate_kg_s"], "mass rate")
    _require(initial > dry > 0 and rate > 0, "mass dimensions")
    _require(controls[2] > 0 and controls[5] > 0 and initial - rate * duration > dry,
             "fuel ledger")
    _require(duration < oracle._number(inputs["flight_time_s"], "flight time"), "positive coast")
    candidate = inputs["context"].get("candidate", {})
    if "departure_epoch_tdb_s" in candidate and "arrival_epoch_tdb_s" in candidate:
        departure = oracle._number(candidate["departure_epoch_tdb_s"], "departure epoch")
        arrival = oracle._number(candidate["arrival_epoch_tdb_s"], "arrival epoch")
        _require(departure < _round(departure + controls[2])
                 < _round(arrival - controls[5]) < arrival, "representable burn/coast epochs")
    return controls


def _interior(value: dict[str, Any]) -> bool:
    if "generation_method" not in value:
        return False
    _require(type(value["generation_method"]) is str
             and value["generation_method"] == _INTERIOR_METHOD, "recognized generation method")
    return True


def _model(bundle: dict[str, Any]) -> tuple[list[Decimal], list[Decimal], list[Decimal],
                                            list[list[Decimal]], dict[str, Any]]:
    required = {"schema", "response", "inputs", "observed_controls_hex", "e23_provenance"}
    _require(type(bundle) is dict and required <= set(bundle) <= required | {"generation_method"}
             and bundle["schema"] == "ariadna-e24-input-v1", "bundle schema")
    _interior(bundle)
    response, inputs = bundle["response"], bundle["inputs"]
    x0, _ = oracle._inputs(response)
    _require(type(inputs) is dict and inputs.get("schema") == "ariadna-e22-input-v1", "original inputs")
    _same(response["context"], inputs["context"], "fixed context")
    _same(response["x0_hex"], inputs["model"]["x0_hex"], "fixed baseline words")
    _same(response["old_B_hex"], inputs["model"]["B_hex"], "fixed old model")
    h = [abs(value) for value in oracle._words(inputs["model"]["h_hex"], "raw h")]
    word = inputs["model"]["u16_hex"]
    h[1] = abs(oracle._words([word] * 6, "axis1 span")[0])
    _require(all(value > 0 for value in h), "positive effective spans")
    steps = [value / 4 for value in h]
    _require(all(_round(step) == step and step > 0 for step in steps), "representable quarter spans")
    for axis in range(6):
        for sign, side in ((1, "plus"), (-1, "minus")):
            full, half = list(x0), list(x0)
            full[axis] = _round(x0[axis] + sign * h[axis])
            half[axis] = _round(x0[axis] + sign * h[axis] / 2)
            _same(response["training"][side][axis]["parameters_hex"], _hex(full), "original full-span grid")
            _same(response["challenges"][2 * axis + (sign < 0)]["parameters_hex"], _hex(half),
                  "original half-span grid")
    r0 = oracle._vector(response["baseline"]["scaled_residual"], "baseline residual")
    for key in ("scaled_residual", "residual_si", "final_state_si", "final_mass_kg"):
        _same(response["baseline"][key], inputs["nominal_baseline"][key], "saved baseline " + key)
    central = [[Decimal(0) for _ in range(6)] for _ in range(6)]
    for axis, (plus, minus) in enumerate(zip(response["training"]["plus"], response["training"]["minus"])):
        span = oracle._words(plus["parameters_hex"], "plus words")[axis] - oracle._words(
            minus["parameters_hex"], "minus words")[axis]
        rp = oracle._vector(plus["scaled_residual"], "plus residual")
        rm = oracle._vector(minus["scaled_residual"], "minus residual")
        for component in range(6):
            central[component][axis] = (rp[component] - rm[component]) / span
    observed = bundle["observed_controls_hex"]
    _require(type(observed) is list and len(observed) == 159, "all159 retained controls")
    for controls in observed:
        oracle._words(controls, "retained controls")
    history = inputs["historical_nominal"]
    _require(type(history) is list and len(history) == 107, "all107 historical rows")
    nominal = [response["baseline"]["controls_hex"]]
    for axis in range(6):
        nominal.extend([response["training"]["plus"][axis]["controls_hex"],
                        response["training"]["minus"][axis]["controls_hex"],
                        response["challenges"][2 * axis]["controls_hex"],
                        response["challenges"][2 * axis + 1]["controls_hex"]])
    nominal.append(response["baseline"]["controls_hex"])
    _same(observed, nominal * 2 + [row["controls_hex"] for row in history],
          "all retained control identities in original order")
    _require(type(bundle["e23_provenance"]) is dict and bool(bundle["e23_provenance"]), "E23 proof")
    return x0, r0, steps, central, inputs


def _prediction(matrix: list[list[Decimal]], delta: list[Decimal], r0: list[Decimal], *,
                interior: bool = False) -> dict[str, Any]:
    response = [sum((a * b for a, b in zip(row, delta)), Decimal(0)) for row in matrix]
    predicted = [a + b for a, b in zip(r0, response)]
    base_p, base_v = oracle._squared(r0[:3]), oracle._squared(r0[3:])
    pred_p, pred_v = oracle._squared(predicted[:3]), oracle._squared(predicted[3:])
    gain_p = (base_p - pred_p) / base_p if base_p else None
    gain_v = (base_v - pred_v) / base_v if base_v else None
    reserve = gain_p >= Decimal("0.00000001") if base_p else pred_p == 0
    nonregress_p, nonregress_v = pred_p <= base_p, pred_v <= base_v
    reduction = (base_p + base_v - pred_p - pred_v) / 2
    result = {"response_scaled": response, "predicted_scaled": predicted,
            "predicted_si": [value * Decimal.from_float(scale) for value, scale in zip(predicted, _SCALES)],
            "predicted_reduction": reduction, "position_gain": gain_p, "velocity_gain": gain_v,
            "position_nonregression": nonregress_p, "velocity_nonregression": nonregress_v,
            "position_reserve_met": reserve,
            "ready": reduction > Decimal("0.001") and nonregress_p and nonregress_v and reserve}
    if interior:
        velocity_reserve = gain_v >= Decimal("0.00001") if base_v else pred_v == 0
        result["velocity_reserve_met"] = velocity_reserve
        result["ready"] = result["ready"] and velocity_reserve
    return result


def _proposal(bundle: dict[str, Any], proposal: dict[str, Any]) -> tuple[list[Decimal], dict[str, Any]]:
    x0, r0, steps, matrix, inputs = _model(bundle)
    _require(type(proposal) is dict and proposal.get("schema") == "ariadna-e24-proposal-v1"
             and proposal.get("status") == "ready" and proposal.get("first_error") is None,
             "ready successful proposal required")
    interior = _interior(bundle)
    _require(_interior(proposal) == interior
             and ("generation_method" in proposal) == ("generation_method" in bundle),
             "bundle/proposal generation method identity")
    lower = [_round(base - step) for base, step in zip(x0, steps)]
    upper = [_round(base + step) for base, step in zip(x0, steps)]
    _require(all(lo < base < hi for lo, base, hi in zip(lower, x0, upper)), "noncollapsed literal box")
    for corner in itertools.product(*zip(lower, upper)):
        _physical(list(corner), inputs)
    solver = proposal["solver"]
    raw = solver["raw"]
    _require(type(raw) is dict and set(raw) == {"z", "z_hex", "success", "status", "message", "nit", "nfev", "njev"},
             "raw solver fields")
    _require(type(raw) is dict and raw.get("success") is True and type(raw.get("status")) is int
             and raw["status"] == 0 and type(raw.get("message")) is str and bool(raw["message"]),
             "successful solver return")
    _require(all(type(raw.get(key)) is int and raw[key] >= 0 for key in ("nit", "nfev", "njev"))
             and raw["nit"] <= 100, "solver work counts")
    z = oracle._vector(raw["z"], "returned z")
    _same(raw["z_hex"], _hex(z), "returned z words")
    _require(all(-1 <= value <= 1 for value in z), "exact returned z bounds")
    delivered = [_round(base + step * value) for base, step, value in zip(x0, steps, z)]
    _require(all(lo <= value <= hi for lo, value, hi in zip(lower, delivered, upper)), "literal delivered bounds")
    controls = _physical(delivered, inputs)
    delta = [value - base for value, base in zip(delivered, x0)]
    _require(any(delta), "collapsed delivered command")
    _require(_hex(controls) not in bundle["observed_controls_hex"], "novel delivered controls")
    candidate = proposal["candidate"]
    _require(type(candidate) is dict and set(candidate) == {
        "parameters", "parameters_hex", "controls", "controls_hex", "actual_delta", "actual_delta_hex"},
        "delivered candidate fields")
    for name, values in (("parameters", delivered), ("controls", controls), ("actual_delta", delta)):
        _same(candidate[name + "_hex"], _hex(values), name + " words")
        _same(_hex(oracle._vector(candidate[name], name)), candidate[name + "_hex"], name + " numeric words")
    prediction = _prediction(matrix, delta, r0, interior=interior)
    _require(prediction["ready"] is True, "actual-word prediction gates")
    h = [step * 4 for step in steps]
    affine = [[value * step for value, step in zip(row, steps)] for row in matrix]
    model = {"x0_hex": _hex(x0), "r0_hex": _hex(r0), "h_hex": _hex(h), "s_hex": _hex(steps),
             "lower_hex": _hex(lower), "upper_hex": _hex(upper), "J_chart": matrix, "A": affine,
             "J_chart_hex": [_hex(row) for row in matrix], "A_hex": [_hex(row) for row in affine]}
    expected_solver = {"method": "SLSQP", "ftol": 1e-10, "maxiter": 100, "disp": False,
                       "z0_hex": [0.0.hex()] * 6, "bounds": [[-1., 1.]] * 6,
                       "C0": oracle._squared(r0), "P0": oracle._squared(r0[:3]),
                       "V0": oracle._squared(r0[3:]), "position_reserve": "0.00000001",
                       "calls": 1, "raw": raw}
    if interior:
        expected_solver.update(position_target="0.00000002", velocity_target="0.00002",
                               velocity_reserve="0.00001")
    expected = {"schema": "ariadna-e24-proposal-v1", "status": "ready", "first_error": None,
                "context": bundle["response"]["context"],
                "provenance": {"response": bundle["response"]["provenance"], "e23": bundle["e23_provenance"]},
                "model": model, "solver": expected_solver, "candidate": candidate, "prediction": prediction,
                "scientific_acceptance": False, "model_adopted": False, "native_authorized": False}
    if interior:
        expected["generation_method"] = _INTERIOR_METHOD
    oracle._compare(proposal, expected, "proposal")
    return r0, prediction


def audit_proposal(bundle: dict[str, Any], proposal: dict[str, Any]) -> dict[str, Any]:
    """Admit only a novel ready E24 proposal; never rerun its solver."""
    try:
        with localcontext() as context:
            context.prec = 90
            _proposal(bundle, proposal)
    except (KeyError, TypeError, InvalidOperation, OverflowError) as exc:
        raise ValueError(f"E24 audit: malformed proposal evidence: {exc}") from exc
    return {"schema": "ariadna-e24-proposal-audit-v1", "status": "passed-proposal-evidence-only",
            "passed": True, "columns_checked": 6, "novelty_controls_checked": 159,
            "scientific_acceptance": False, "model_adopted": False, "native_authorized": False}


def _replay(first: dict[str, Any], second: dict[str, Any]) -> dict[str, Decimal]:
    left = oracle._vector(first["final_state_si"], "replay first state")
    right = oracle._vector(second["final_state_si"], "replay second state")
    delta = [a - b for a, b in zip(left, right)]
    return {"position_m": oracle._norm(delta[:3]), "velocity_m_s": oracle._norm(delta[3:]),
            "mass_kg": abs(oracle._number(first["final_mass_kg"], "first mass")
                           - oracle._number(second["final_mass_kg"], "second mass"))}


def _replay_gate(values: dict[str, Decimal]) -> None:
    _require(values["position_m"] <= Decimal.from_float(10.)
             and values["velocity_m_s"] <= Decimal.from_float(.0001)
             and values["mass_kg"] <= Decimal.from_float(1e-6), "original baseline replay gates")


def _timing(result: dict[str, Any]) -> tuple[Decimal, Decimal]:
    names = ("started_monotonic_s", "preparation_started_monotonic_s", "preparation_finished_monotonic_s",
             "collection_started_monotonic_s", "collection_finished_monotonic_s", "finished_monotonic_s")
    start, prep_start, prep_end, collection_start, collection_end, end = [
        oracle._number(result[name], name) for name in names]
    deadline, prep_deadline, collection_deadline = [oracle._number(result[name], name) for name in (
        "deadline_s", "preparation_deadline_s", "collection_deadline_s")]
    _require(0 <= start == prep_start <= prep_end == collection_start <= collection_end == end < deadline,
             "ordered complete native clocks")
    _require(0 < deadline - start <= 180 and prep_end < prep_deadline <= deadline
             and 0 < prep_deadline - prep_start <= 60
             and collection_end < collection_deadline <= deadline
             and 0 < collection_deadline - collection_start <= 120, "native60/120/180 caps")
    for key, elapsed in (("preparation_elapsed_s", prep_end - prep_start),
                         ("collection_elapsed_s", collection_end - collection_start),
                         ("elapsed_s", end - start)):
        _same(float(elapsed), result[key], key + " exact clock subtraction")
    return collection_start, collection_end


def _trial_row(row: dict[str, Any], point: dict[str, Any], inputs: dict[str, Any],
               collection_start: Decimal, collection_end: Decimal) -> None:
    oracle._row(row, "native row")
    for key, value in point.items():
        _same(row[key], value, "frozen row " + key)
    _require(row.get("outcome") == "completed" and not row.get("error") and not row.get("reason"),
             "complete physical row")
    for name, count in (("control_attempts", 1), ("attempted_arcs", 3), ("completed_arcs", 3)):
        _require(type(row[name]) is int and row[name] == count, "native row " + name)
    _same(row["settings"], inputs["settings"]["nominal"], "nominal row settings")
    parameters = oracle._words(row["parameters_hex"], "row parameters")
    controls = _physical(parameters, inputs)
    _same(row["controls_hex"], _hex(controls), "native mapped controls")
    target = oracle._vector(inputs["target_state_si"], "target state")
    final = oracle._vector(row["final_state_si"], "final state")
    _same(row["residual_si"], [float(a - b) for a, b in zip(final, target)], "actual residual words")
    mass = oracle._number(row["final_mass_kg"], "final mass")
    initial = oracle._number(inputs["initial_mass_kg"], "initial mass")
    dry = oracle._number(inputs["dry_mass_kg"], "dry mass")
    rate = oracle._number(inputs["mass_rate_kg_s"], "mass rate")
    first = _round(initial - _round(rate * controls[2]))
    last = _round(initial - _round(rate * _round(controls[2] + controls[5])))
    masses = row["boundary_masses_kg"]
    _require(type(masses) is list and len(masses) == 4, "four boundary masses")
    actual = [oracle._number(value, "boundary mass") for value in masses]
    expected = [initial, first, first, last]
    _require(all(dry <= value <= initial for value in actual)
             and all(abs(value - wanted) <= Decimal.from_float(1e-6)
                     for value, wanted in zip(actual, expected))
             and dry <= mass <= initial and abs(mass - last) <= Decimal.from_float(1e-6),
             "physical boundary mass ledger")
    _same(float(actual[1]).hex(), float(actual[2]).hex(), "coast mass words")
    _same(float(actual[-1]).hex(), float(mass).hex(), "final mass words")
    began = oracle._number(row["started_monotonic_s"], "row start")
    finished = oracle._number(row["finished_monotonic_s"], "row finish")
    _require(collection_start <= began <= finished <= collection_end, "row clocks within collection")
    _same(float(finished - began), row["elapsed_s"], "row elapsed subtraction")
    for index in point["historical_matches"]:
        _replay_gate(_replay(row, inputs["historical_nominal"][index]))


def _result(bundle: dict[str, Any], proposal: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    r0, prediction = _proposal(bundle, proposal)
    inputs, response = bundle["inputs"], bundle["response"]
    _require(type(result) is dict and result.get("schema") == "ariadna-e24-trial-result-v1"
             and result.get("status") == "completed" and result.get("first_error") is None
             and result.get("profile") == "nominal" and result.get("final_resources_verified") is True,
             "complete timely resource-verified native result required")
    _same(result["proposal"], proposal, "embedded frozen proposal")
    _same(result["proposal_sha256"], sha256(_bytes(proposal)).hexdigest(), "proposal pin")
    _same(result["inputs_sha256"], sha256(_bytes(bundle)).hexdigest(), "whole input bundle pin")
    _same(result["context"], inputs["context"], "native context")
    _same(result["input_provenance"], inputs["provenance"], "native input provenance")
    _same(result["e23_provenance"], bundle["e23_provenance"], "native E23 provenance")
    _same(result["expected_integrator_settings"], inputs["settings"]["nominal"], "expected nominal settings")
    for key in ("scientific_acceptance", "model_adopted"):
        _require(result.get(key) is False, "native comparison-only boundary")
    native = inputs.get("native", {})
    for key, expected in (("source_sha256", native.get("prior", {}).get("source_sha256", {})),
                          ("resource_sha256", native.get("preflight", {}).get("resource_sha256", {})),
                          ("conda_record_sha256", native.get("preflight", {}).get("conda_record_sha256", {}))):
        _same(result[key], expected, "native " + key)
    for key, count in (("objective_evaluations", 3), ("control_attempts", 3),
                       ("attempted_arcs", 9), ("completed_arcs", 9)):
        _require(type(result.get(key)) is int and result[key] == count, "complete native " + key)
    plan, rows = result["plan"], result["rows"]
    _require(type(plan) is list and len(plan) == 3 and type(rows) is list and len(rows) == 3,
             "complete three-row volume")
    collection_start, collection_end = _timing(result)
    expected_plan = []
    baseline = response["baseline"]
    for index, role in enumerate(("baseline-first", "candidate", "baseline-last")):
        source = proposal["candidate"] if index == 1 else baseline
        parameters = oracle._words(source["parameters_hex"], "frozen parameters")
        controls = _physical(parameters, inputs)
        point = {"index": index, "role": role, "profile": "nominal",
                 "parameters": [float(value) for value in parameters], "parameters_hex": _hex(parameters),
                 "controls": [float(value) for value in controls], "controls_hex": _hex(controls),
                 "historical_matches": [i for i, old in enumerate(inputs["historical_nominal"])
                                        if old["controls_hex"] == _hex(controls)]}
        expected_plan.append(point)
        _trial_row(rows[index], point, inputs, collection_start, collection_end)
        if index:
            _require(oracle._number(rows[index - 1]["finished_monotonic_s"], "previous end")
                     <= oracle._number(rows[index]["started_monotonic_s"], "next start"),
                     "ordered physical rows")
    _same(plan, expected_plan, "exact frozen native plan")
    for key in ("final_state_si", "residual_si", "scaled_residual"):
        _same(rows[0][key], inputs["nominal_baseline"][key], "exact first saved baseline " + key)
    comparisons = {"first_vs_saved": _replay(rows[0], inputs["nominal_baseline"]),
                   "last_vs_first": _replay(rows[2], rows[0]),
                   "last_vs_saved": _replay(rows[2], inputs["nominal_baseline"])}
    for replay in comparisons.values():
        _replay_gate(replay)
    oracle._compare(result["baseline_comparisons"], comparisons, "baseline comparisons")
    actual_scaled = oracle._vector(rows[1]["scaled_residual"], "candidate residual")
    actual_si = oracle._vector(rows[1]["residual_si"], "candidate SI")
    baselines = [oracle._vector(rows[index]["scaled_residual"], "trial baseline") for index in (0, 2)]
    baseline_si = [oracle._vector(rows[index]["residual_si"], "trial SI baseline") for index in (0, 2)]
    reductions = [oracle._cost(base) - oracle._cost(actual_scaled) for base in baselines]
    nonregression = all(oracle._squared(actual_si[:3]) <= oracle._squared(base[:3])
                        and oracle._squared(actual_si[3:]) <= oracle._squared(base[3:]) for base in baseline_si)
    closure = oracle._squared(actual_si[:3]) <= Decimal(1000) ** 2 and oracle._squared(
        actual_si[3:]) <= Decimal.from_float(.01) ** 2
    observed = [a - b for a, b in zip(actual_scaled, r0)]
    expected_response = prediction["response_scaled"]
    defect = [a - b for a, b in zip(observed, expected_response)]
    denominator = oracle._norm(observed)
    predicted = prediction["predicted_scaled"]
    predicted_reduction = prediction["predicted_reduction"]
    ratios = [actual / predicted_reduction for actual in reductions]
    progress = nonregression and all(value > Decimal("0.001") for value in reductions)
    progress = progress and all(value >= Decimal("0.25") for value in ratios)
    central = {"response_scaled": expected_response, "predicted_residual_scaled": predicted,
               "defect_scaled": defect, "relative_response_defect": {
                   "value": oracle._norm(defect) / denominator if denominator else None,
                   "denominator": denominator, "reason": None if denominator else "zero observed response"},
               "position_defect_m": oracle._norm([value * Decimal.from_float(1000.) for value in defect[:3]]),
               "velocity_defect_m_s": oracle._norm([value * Decimal.from_float(.01) for value in defect[3:]]),
               "predicted_position_m": oracle._norm(prediction["predicted_si"][:3]),
               "predicted_velocity_m_s": oracle._norm(prediction["predicted_si"][3:]),
               "predicted_reduction": predicted_reduction, "quality_ratios": ratios,
               "prediction_reason": None, "progress_screen": progress}
    return {"schema": "ariadna-e24-result-audit-v1", "status": "passed-prospective-evidence-only",
            "passed": True, "rows_checked": 3, "attempted_arcs_checked": 9,
            "proposal_sha256": sha256(_bytes(proposal)).hexdigest(), "result_sha256": sha256(_bytes(result)).hexdigest(),
            "actual": {"reductions": reductions, "position_m": oracle._norm(actual_si[:3]),
                       "velocity_m_s": oracle._norm(actual_si[3:]), "nonregression_both": nonregression,
                       "closure": closure}, "observed_response_scaled": observed, "central": central,
            "progress_passed": progress, "closure": closure,
            "scientific_acceptance": False, "model_adopted": False}


def _display(value: Any) -> Any:
    if isinstance(value, Decimal):
        result = float(value)
        _require(Decimal.from_float(result).is_finite(), "finite derived display")
        return result
    if type(value) is dict:
        return {key: _display(item) for key, item in value.items()}
    if type(value) is list:
        return [_display(item) for item in value]
    return value


def audit_result(bundle: dict[str, Any], proposal: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Verify complete E24 evidence while retaining false progress or closure."""
    try:
        with localcontext() as context:
            context.prec = 90
            return _display(_result(bundle, proposal, result))
    except (KeyError, TypeError, InvalidOperation, OverflowError) as exc:
        raise ValueError(f"E24 audit: malformed result evidence: {exc}") from exc

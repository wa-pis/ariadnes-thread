"""Independent Decimal90 saved-trace checks for one E26 native campaign.

No targeting, producer arithmetic or native scientific runtime is imported.
Evidence validity, local model usefulness and confirmed closure are separate.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, localcontext
from hashlib import sha256
import itertools
import json
import math
from typing import Any

from . import research_central_response_audit as arithmetic
from . import research_central_trial_audit as physical

_METHOD = "native-trf-central-full-v1"
_CONTINUATION = "native-trf-central-continuation-v1"
_SCALES = (1000., 1000., 1000., .01, .01, .01)
_SETTINGS = {"method": "trf", "tr_solver": "exact", "loss": "linear",
             "x_scale": [.25, .25, .1, .25, .25, .1], "ftol": 1e-8,
             "xtol": 1e-8, "gtol": 1e-8, "max_nfev": 40}


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError("E26 audit: " + label)


def _bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, allow_nan=False) + "\n").encode()


def _same(actual: Any, expected: Any, label: str) -> None:
    _require(_bytes(actual) == _bytes(expected), label)


def _pin(value: Any) -> str:
    return sha256(_bytes(value)).hexdigest()


def _number(value: Any, label: str = "number") -> Decimal:
    return arithmetic._number(value, label)


def _vector(value: Any, label: str = "vector") -> list[Decimal]:
    return arithmetic._vector(value, label)


def _words(value: Any, label: str = "words") -> list[Decimal]:
    return arithmetic._words(value, label)


def _hex(value: list[Decimal]) -> list[str]:
    return [float(item).hex() for item in value]


def _cost(row: dict[str, Any]) -> Decimal:
    return arithmetic._cost(_vector(row["scaled_residual"]))


def _closed(row: dict[str, Any]) -> bool:
    residual = _vector(row["residual_si"])
    return (arithmetic._squared(residual[:3]) <= Decimal(1000) ** 2
            and arithmetic._squared(residual[3:]) <= Decimal.from_float(.01) ** 2)


def _replay(first: dict[str, Any], second: dict[str, Any]) -> dict[str, Decimal]:
    delta = [a-b for a, b in zip(_vector(first["final_state_si"]), _vector(second["final_state_si"]))]
    return {"position_m": arithmetic._norm(delta[:3]), "velocity_m_s": arithmetic._norm(delta[3:]),
            "mass_kg": abs(_number(first["final_mass_kg"]) - _number(second["final_mass_kg"]))}


def _replay_gate(values: dict[str, Decimal]) -> None:
    _require(values["position_m"] <= 10 and values["velocity_m_s"] <= Decimal.from_float(.0001)
             and values["mass_kg"] <= Decimal.from_float(1e-6), "original replay gates")


def _nonregression(row: dict[str, Any], baseline: dict[str, Any]) -> bool:
    actual, base = _vector(row["residual_si"]), _vector(baseline["residual_si"])
    return (arithmetic._squared(actual[:3]) <= arithmetic._squared(base[:3])
            and arithmetic._squared(actual[3:]) <= arithmetic._squared(base[3:]))


def _method(bundle: dict[str, Any]) -> str:
    if "method" not in bundle:
        return _METHOD
    _require(type(bundle["method"]) is str and bundle["method"] == _CONTINUATION,
             "recognized fixed continuation method")
    return _CONTINUATION


def _input(bundle: dict[str, Any]) -> tuple[dict[str, Any], list[Decimal], list[Decimal], list[Decimal]]:
    fields = {"schema", "inputs", "seed", "provenance"}
    _require(type(bundle) is dict and fields <= set(bundle) <= fields | {"method"}
             and bundle["schema"] == "ariadna-e26-input-v1", "bundle schema")
    _method(bundle)
    _bytes(bundle)
    inputs, seed = bundle["inputs"], bundle["seed"]
    _require(type(inputs) is dict and inputs.get("schema") == "ariadna-e22-input-v1", "original input schema")
    context = inputs["context"]
    _require(all(context.get(key) == value for key, value in (("origin", "SSB"), ("orientation", "J2000"),
              ("time_scale", "TDB seconds since J2000"))), "SI/J2000/TDB context")
    proof = bundle["provenance"]
    _require(type(proof) is dict and bool(proof) and all(type(value) is str and len(value) == 64
             and all(char in "0123456789abcdef" for char in value) for value in proof.values()), "input provenance pins")
    _vector(inputs["target_state_si"])
    _require(set(inputs["settings"]) == {"nominal", "tighter"}, "two fixed profiles")
    arithmetic._row(seed, "saved seed")
    _require(seed.get("outcome") == "completed" and not seed.get("error") and not seed.get("reason")
             and seed.get("profile") == "nominal", "complete nominal E25 seed")
    x0 = _words(seed["parameters_hex"])
    _same(seed["controls_hex"], _hex(physical._physical(x0, inputs)), "saved seed mapping")
    spans = [abs(value) for value in _words(inputs["model"]["h_hex"])]
    spans[1] = abs(_words([inputs["model"]["u16_hex"]] * 6)[0])
    _require(all(value > 0 for value in spans), "positive fixed central spans")
    lower = [Decimal.from_float(math.nextafter(float(Decimal.from_float(lo)+step), math.inf))
             for lo, step in zip(physical._LOWER, spans)]
    upper = [Decimal.from_float(math.nextafter(float(Decimal.from_float(hi)-step), -math.inf))
             for hi, step in zip(physical._UPPER, spans)]
    _require(all(lo < value < hi for value, lo, hi in zip(x0, lower, upper)), "seed in inset search domain")
    for corner in itertools.product(*zip(lower, upper)):
        physical._physical(list(corner), inputs)
    return inputs, spans, lower, upper


def _prediction(center: dict[str, Any], matrix: list[list[Decimal]], point: list[Decimal]) -> dict[str, Any]:
    delta = [a-b for a, b in zip(point, _words(center["parameters_hex"]))]
    change = [sum((value*step for value, step in zip(row, delta)), Decimal(0)) for row in matrix]
    base = _vector(center["scaled_residual"])
    predicted = [a+b for a, b in zip(base, change)]
    return {"delta_hex": _hex(delta), "response_scaled": change, "predicted_scaled": predicted,
            "predicted_reduction": arithmetic._cost(base)-arithmetic._cost(predicted)}


def _local(rows: list[dict[str, Any]], baselines: list[dict[str, Any]], reduction: Decimal | None) -> dict[str, Any]:
    actual = [_cost(base)-_cost(row) for base, row in zip(baselines, rows)]
    nonregress = all(_nonregression(row, base) for row, base in zip(rows, baselines))
    positive = reduction is not None and reduction > 0
    ratios = [value/reduction for value in actual] if positive else [None] * len(actual)
    progress = positive and nonregress and all(value > Decimal("0.001") for value in actual)
    progress = progress and all(value >= Decimal("0.25") for value in ratios)
    return {"reductions": actual, "quality_ratios": ratios, "nonregression_both": nonregress,
            "prediction_reason": None if positive else "no model" if reduction is None else "nonpositive predicted reduction",
            "progress_passed": progress}


def _clocks(result: dict[str, Any], complete: bool) -> tuple[Decimal | None, Decimal | None, bool]:
    start, prep_start, finish = [_number(result[name], name) for name in (
        "started_monotonic_s", "preparation_started_monotonic_s", "finished_monotonic_s")]
    deadline, prep_deadline = [_number(result[name], name) for name in ("deadline_s", "preparation_deadline_s")]
    _require(0 <= start == prep_start <= finish and 0 < deadline-start <= 1320
             and 0 < prep_deadline-prep_start <= 120 and prep_deadline <= deadline, "native declared clocks")
    _same(result["elapsed_s"], float(finish-start), "native elapsed subtraction")
    prep_end = _number(result["preparation_finished_monotonic_s"], "preparation finish")
    _require(prep_start <= prep_end <= finish, "ordered preparation")
    _same(result["preparation_elapsed_s"], float(prep_end-prep_start), "preparation elapsed subtraction")
    collection = result["collection_started_monotonic_s"]
    if collection is None:
        _require(not complete and result["collection_finished_monotonic_s"] is None
                 and result["collection_elapsed_s"] is None, "no invented collection")
        return None, None, finish < deadline and prep_end < prep_deadline
    began = _number(collection)
    ended = _number(result["collection_finished_monotonic_s"])
    cap = _number(result["collection_deadline_s"])
    _require(prep_end == began <= ended == finish and 0 < cap-began <= 1200 and cap <= deadline,
             "ordered shared physical collection")
    _same(result["collection_elapsed_s"], float(ended-began), "collection elapsed subtraction")
    timely = prep_end < prep_deadline and ended < cap and finish < deadline
    _require(not complete or timely, "complete timely collection")
    return began, ended, timely


def _row(row: dict[str, Any], inputs: dict[str, Any], began: Decimal, ended: Decimal) -> bool:
    point = _words(row["parameters_hex"])
    controls = physical._physical(point, inputs)
    _same(_hex(controls), row["controls_hex"], "mapped row controls")
    _same(_hex(_vector(row["parameters"])), row["parameters_hex"], "numeric parameter words")
    _same(_hex(_vector(row["controls"])), row["controls_hex"], "numeric control words")
    start, finish = _number(row["started_monotonic_s"]), _number(row["finished_monotonic_s"])
    _require(began <= start <= finish <= ended, "row within collection")
    _same(row["elapsed_s"], float(finish-start), "row elapsed subtraction")
    _require(row["profile"] in ("nominal", "tighter"), "row profile")
    for key, maximum in (("control_attempts", 1), ("attempted_arcs", 3), ("completed_arcs", 3)):
        _require(type(row[key]) is int and 0 <= row[key] <= maximum, "row " + key)
    _require(row["completed_arcs"] <= row["attempted_arcs"], "completed arcs within attempts")
    if row.get("error") or row.get("outcome") != "completed" or row.get("reason"):
        return False
    arithmetic._row(row, "completed native row")
    _same(row["settings"], inputs["settings"][row["profile"]], "fixed numerical settings")
    if "actual_profile" in row:
        _same(row["actual_profile"], row["profile"], "actual numerical profile")
    _require(all(row[key] == count for key, count in (("control_attempts", 1), ("attempted_arcs", 3),
                                                     ("completed_arcs", 3))), "complete three-arc objective")
    target, final = _vector(inputs["target_state_si"]), _vector(row["final_state_si"])
    _same(row["residual_si"], [float(a-b) for a, b in zip(final, target)], "residual from fixed target")
    initial, dry, rate = [_number(inputs[key]) for key in ("initial_mass_kg", "dry_mass_kg", "mass_rate_kg_s")]
    first = physical._round(initial-physical._round(rate*controls[2]))
    last = physical._round(initial-physical._round(rate*physical._round(controls[2]+controls[5])))
    masses = row["boundary_masses_kg"]
    _require(type(masses) is list and len(masses) == 4, "four boundary masses")
    values = [_number(value) for value in masses]
    _require(all(dry <= value <= initial and abs(value-wanted) <= Decimal.from_float(1e-6)
                 for value, wanted in zip(values, (initial, first, first, last))), "mass ledger")
    _same(float(values[1]).hex(), float(values[2]).hex(), "coast mass words")
    _require(_number(row["final_mass_kg"]) > dry, "strict actual dry mass")
    _same(float(values[-1]).hex(), float(_number(row["final_mass_kg"])).hex(), "final mass words")
    boundaries = row["boundary_states_si"]
    _require(type(boundaries) is list and len(boundaries) == 4, "four boundary states")
    for state in boundaries:
        _vector(state)
    _same(boundaries[-1], row["final_state_si"], "final boundary state")
    initial_state = inputs["context"].get("initial_state", {})
    if "position_m" in initial_state and "velocity_m_s" in initial_state:
        _same(boundaries[0], [*initial_state["position_m"], *initial_state["velocity_m_s"]], "fixed initial state")
    return True


def _jacobians(result: dict[str, Any], inputs: dict[str, Any], spans: list[Decimal],
               rows: list[dict[str, Any]], completed: list[bool]) -> dict[int, tuple[int, list[list[Decimal]], int]]:
    batches = result["jacobians"]
    _require(type(batches) is list and len(batches) <= 20, "twenty central batch cap")
    models = {}
    used = []
    previous_end = -1
    for index, batch in enumerate(batches):
        _require(type(batch["id"]) is int and batch["id"] == index, "central batch append order")
        center_id = batch["center_id"]
        _require(type(center_id) is int and 0 <= center_id < len(rows) and completed[center_id]
                 and rows[center_id]["role"] == "objective", "completed nonprobe Jacobian center")
        center = rows[center_id]
        point = _words(center["parameters_hex"])
        candidates = [i for i in range(center_id+1) if completed[i] and rows[i]["role"] == "objective"
                      and rows[i]["parameters_hex"] == center["parameters_hex"]]
        _require(candidates[-1] == center_id, "latest matching center")
        plan, offsets = [], {"+": [], "-": []}
        for axis in range(6):
            for sign, multiplier in (("+", 1), ("-", -1)):
                probe = list(point)
                probe[axis] = physical._round(point[axis]+multiplier*spans[axis])
                delta = probe[axis]-point[axis]
                _require(delta > 0 if sign == "+" else delta < 0, "noncollapsed signed probe")
                offsets[sign].append(float(delta).hex())
                plan.append({"axis": axis, "sign": sign, "parameters_hex": _hex(probe),
                             "controls_hex": _hex(physical._physical(probe, inputs))})
        _same(batch["probe_plan"], plan, "whole twelve-probe preflight")
        _same(batch["plus_offset_hex"], offsets["+"], "actual plus offsets")
        _same(batch["minus_offset_hex"], offsets["-"], "actual minus offsets")
        ids = batch["probe_ids"]
        _require(type(ids) is list and len(ids) <= 12 and all(type(value) is int for value in ids)
                 and (not ids or ids == list(range(ids[0], ids[0]+len(ids))) and ids[0] > center_id
                      and ids[-1] < len(rows)), "ordered central probe IDs")
        for row_id, expected in zip(ids, plan):
            row = rows[row_id]
            _require(row["role"] == "probe" and row["profile"] == "nominal" and row["parent"] == center_id,
                     "central probe row provenance")
            for key, value in expected.items():
                _same(row[key], value, "central probe " + key)
        if ids:
            _require(ids[0] > previous_end, "sequential central batches")
            matches = [i for i in range(ids[0]) if completed[i] and rows[i]["role"] == "objective"
                       and rows[i]["parameters_hex"] == center["parameters_hex"]]
            _require(matches and matches[-1] == center_id, "latest matching objective before probe dispatch")
        used.extend(ids)
        if batch["status"] == "completed":
            _require(len(ids) == 12 and all(completed[value] for value in ids)
                     and batch["first_error"] is None, "complete central batch")
            matrix = [[Decimal(0)]*6 for _ in range(6)]
            for axis in range(6):
                plus, minus = rows[ids[2*axis]], rows[ids[2*axis+1]]
                denominator = _words(plus["parameters_hex"])[axis]-_words(minus["parameters_hex"])[axis]
                for component, (rp, rm) in enumerate(zip(_vector(plus["scaled_residual"]), _vector(minus["scaled_residual"]))):
                    matrix[component][axis] = physical._round((rp-rm)/denominator)
            _same(batch["matrix_hex"], [_hex(row) for row in matrix], "rounded-once central matrix words")
            _same([_hex(_vector(row)) for row in batch["matrix"]], batch["matrix_hex"], "numeric supplied Jacobian words")
            models[index] = (center_id, matrix, ids[-1])
        else:
            _require(batch["status"] in ("planned", "failed") and index == len(batches)-1
                     and result["status"] != "completed" and batch["matrix"] is None
                     and batch["matrix_hex"] is None, "retained incomplete batch without substitute")
            _require(batch["status"] == "planned" or bool(batch["first_error"]), "failed central reason")
        previous_end = ids[-1] if ids else center_id
    _same(sorted(used), [i for i, row in enumerate(rows) if row["role"] == "probe"], "every native probe charged once")
    return models


def _audit(bundle: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    inputs, spans, lower, upper = _input(bundle)
    method = _method(bundle)
    settings = dict(_SETTINGS)
    if method == _CONTINUATION:
        settings["max_nfev"] = 18
    _require(type(result) is dict and result.get("schema") == "ariadna-e26-native-result-v1"
             and result.get("method") == method, "result schema/method")
    _bytes(result)
    complete = result["status"] == "completed"
    _require(result["status"] in ("completed", "partial-failed", "preflight-refused")
             and (result["first_error"] is None if complete else type(result["first_error"]) is str
                  and bool(result["first_error"])), "completion/error consistency")
    _same(result["bundle_sha256"], _pin(bundle), "whole bundle pin")
    _same(result["context"], inputs["context"], "fixed context")
    _same(result["provenance"], bundle["provenance"], "closed input provenance")
    _same(result["seed_parameters_hex"], bundle["seed"]["parameters_hex"], "E25 seed parameter identity")
    _same(result["seed_controls_hex"], bundle["seed"]["controls_hex"], "E25 seed control identity")
    _same(result["h_hex"], _hex(spans), "fixed full central spans")
    _same(result["bounds"], {"lower_hex": _hex(lower), "upper_hex": _hex(upper)}, "literal broad inset bounds")
    _same(result["solver_settings"], settings, "fixed solver recipe")
    for key in ("scientific_acceptance", "model_adopted", "continuous_safety_verified"):
        _require(result[key] is False, "research-only " + key)
    native = inputs.get("native", {})
    for key, expected in (("source_sha256", native.get("prior", {}).get("source_sha256", {})),
                          ("resource_sha256", native.get("preflight", {}).get("resource_sha256", {})),
                          ("conda_record_sha256", native.get("preflight", {}).get("conda_record_sha256", {}))):
        _same(result[key], expected, "native " + key)
    for key, cap in (("solver_calls", 1), ("objective_requests", settings["max_nfev"]), ("native_evaluations", 285),
                     ("control_attempts", 285), ("attempted_arcs", 855), ("completed_arcs", 855)):
        _require(type(result[key]) is int and 0 <= result[key] <= cap, "work cap " + key)
    rows = result["rows"]
    _require(type(rows) is list and len(rows) == result["native_evaluations"], "every native attempt retained")
    began, ended, timely = _clocks(result, complete)
    _require(not rows or began is not None, "rows require native collection")
    completed = []
    for index, row in enumerate(rows):
        _require(type(row) is dict and type(row["id"]) is int and row["id"] == index
                 and type(row["index"]) is int and row["index"] == index, "native append order")
        _require((row["role"] == "seed-first") == (index == 0), "one initial seed replay")
        if row["role"] != "probe":
            _require(row["axis"] is None and row["sign"] is None, "nonprobe coordinate metadata")
        _require(row["profile"] == ("tighter" if row["role"] == "returned-tighter" else "nominal"),
                 "profile follows declared role")
        valid = _row(row, inputs, began, ended)
        completed.append(valid)
        _require(valid or not complete and index == len(rows)-1 and bool(row.get("error") or row.get("reason")),
                 "first native failure stops immediately")
        if index:
            _require(_number(rows[index-1]["finished_monotonic_s"]) <= _number(row["started_monotonic_s"]),
                     "sequential native attempts")
        if row["role"] in ("objective", "probe"):
            point = _words(row["parameters_hex"])
            if row["role"] == "objective":
                _require(all(lo <= value <= hi for value, lo, hi in zip(point, lower, upper)), "solver trial within inset")
            _require(row["profile"] == "nominal", "nominal optimization only")
        else:
            _require(row["role"] in ("seed-first", "returned-repeat", "center-last", "seed-last", "returned-tighter"),
                     "declared row role")
    for key in ("control_attempts", "attempted_arcs", "completed_arcs"):
        _require(result[key] == sum(row[key] for row in rows), "all partial native work charged: " + key)
    objective_ids = [index for index, row in enumerate(rows) if row["role"] == "objective"]
    _require(not complete or len(objective_ids) == result["objective_requests"], "complete solver request volume")
    _require(len(objective_ids) <= result["objective_requests"] <= len(objective_ids)+1, "all solver requests charged")
    seed_replay_passed = None
    if rows:
        seed = rows[0]
        _require(seed["role"] == "seed-first" and seed["parent"] is None and seed["axis"] is None
                 and seed["sign"] is None and seed["profile"] == "nominal", "initial seed replay first")
        _same(seed["parameters_hex"], bundle["seed"]["parameters_hex"], "first seed command")
        if completed[0]:
            seed_replay_passed = all(_bytes(seed[key]) == _bytes(bundle["seed"][key]) for key in
                                     ("final_state_si", "residual_si", "scaled_residual", "final_mass_kg"))
            _require(seed_replay_passed or not complete and len(rows) == 1 and result["solver_calls"] == 0,
                     "exact E25 seed admission before solver")
        _require(len(rows) == 1 or completed[0] and seed_replay_passed, "seed admission before all later work")
    models = _jacobians(result, inputs, spans, rows, completed)
    local_trials = []
    for index, row in enumerate(rows):
        if row["role"] != "objective":
            _require(row["prediction"] is None and row["prediction_reason"] == "not a solver objective",
                     "non-objective prediction reason")
            continue
        available = [key for key, (_, _, last) in models.items() if last < index]
        if not available:
            _require(row["prediction"] is None and row["prediction_reason"] == "no completed central batch"
                     and row["parent"] is None, "initial objective has no invented prediction")
        else:
            model_id = max(available)
            center_id, matrix, _ = models[model_id]
            calculated = _prediction(rows[center_id], matrix, _words(row["parameters_hex"]))
            calculated["actual_delta_hex"] = calculated.pop("delta_hex")
            expected = {"jacobian_id": model_id, "center_id": center_id, **calculated}
            _require(row["prediction_reason"] is None and row["parent"] == center_id, "frozen prediction provenance")
            arithmetic._compare(row["prediction"], expected, "frozen supplied-model prediction")
            if completed[index]:
                local_trials.append({"row_id": index, "center_id": center_id, "jacobian_id": model_id,
                                     **_local([row], [rows[center_id]], calculated["predicted_reduction"])})
    for role, key in (("objective", "best_objective_id"), ("probe", "best_probe_id")):
        choices = [index for index, row in enumerate(rows) if completed[index] and row["role"] == role]
        expected = min(choices, key=lambda index: _cost(rows[index])) if choices else None
        _same(result[key], expected, "separate best measured " + role)
    for index, callback in enumerate(result["callbacks"]):
        row_id = callback["row_id"]
        _require(type(callback["index"]) is int and callback["index"] == index and type(row_id) is int
                 and row_id in objective_ids and completed[row_id], "accepted nonprobe callback reference")
        _same(callback["parameters_hex"], rows[row_id]["parameters_hex"], "callback parameter identity")
        _same(callback["closed"], _closed(rows[row_id]), "callback exact closure")
        _same(callback["stop_requested"], callback["closed"], "callback stops only on accepted closure")
        _require(not callback["stop_requested"] or index == len(result["callbacks"])-1, "no callbacks after closure stop")
    optimizer, selected = result["optimizer"], result["selected_row_id"]
    verification = result["verification"]
    _require(set(verification) == {"returned_repeat_id", "center_last_id", "seed_last_id", "returned_tighter_id"},
             "four reserved verification identities")
    for key, value in verification.items():
        if value is not None:
            _require(type(value) is int and 0 <= value < len(rows)
                     and rows[value]["role"] == key.removesuffix("_id").replace("_", "-"),
                     "verification row identity: " + key)
    final_local = global_seed = None
    nominal_closure = tighter_closure = agreement = None
    if optimizer is None:
        _require(not complete and selected is None and all(value is None for value in verification.values()),
                 "missing optimizer return permits no fallback")
    else:
        _require(result["solver_calls"] == 1, "one returned solve")
        returned = _words(optimizer["x_hex"])
        _same(_hex(_vector(optimizer["x"])), optimizer["x_hex"], "optimizer return words")
        _require(all(lo <= value <= hi for value, lo, hi in zip(returned, lower, upper)), "returned inset bounds")
        matches = [index for index in objective_ids if completed[index] and rows[index]["parameters_hex"] == optimizer["x_hex"]]
        _require(matches and type(selected) is int and selected == matches[-1], "last matching nonprobe return; no best-probe fallback")
        chosen = rows[selected]
        _same(result["termination"], {-2: "callback-stop", 0: "solver-limit", 1: "stationary",
              2: "cost-stagnation", 3: "step-stagnation", 4: "cost-step-stagnation"}.get(optimizer["status"]),
              "reported termination classification")
        _same(_hex(_vector(optimizer["fun"])), _hex(_vector(chosen["scaled_residual"])), "optimizer returned residual words")
        arithmetic._compare(optimizer["cost"], _cost(chosen), "optimizer returned cost")
        _vector(optimizer["grad"])
        _require(_number(optimizer["optimality"]) >= 0 and type(optimizer["active_mask"]) is list
                 and len(optimizer["active_mask"]) == 6 and all(type(value) is int and value in (-1, 0, 1)
                                                             for value in optimizer["active_mask"]), "finite solver diagnostics")
        _require(type(optimizer["status"]) is int and optimizer["status"] in (-2, 0, 1, 2, 3, 4)
                 and type(optimizer["success"]) is bool and optimizer["success"] is (optimizer["status"] > 0)
                 and type(optimizer["message"]) is str, "preserved actual solver termination")
        _require(type(optimizer["nfev"]) is int and optimizer["nfev"] == result["objective_requests"]
                 and type(optimizer["njev"]) is int and optimizer["njev"] == len(models), "solver/native accounting distinction")
        if optimizer["status"] == -2:
            _require(result["callbacks"] and result["callbacks"][-1]["stop_requested"] is True
                     and result["callbacks"][-1]["row_id"] == selected, "actual callback stop return")
        ids = verification
        reference = chosen["prediction"]
        expected_roles = ["returned-repeat"] + (["center-last"] if reference is not None else []) + ["seed-last"]
        verification_rows = [index for index, row in enumerate(rows) if row["role"] not in ("seed-first", "objective", "probe")]
        _require(not verification_rows or verification_rows == list(range(verification_rows[0], len(rows))),
                 "confirmations after optimization only")
        if complete:
            _require(all(type(ids[key]) is int for key in ("returned_repeat_id", "seed_last_id"))
                     and (reference is None) == (ids["center_last_id"] is None), "required returned/center/seed replays")
        repeat_id = ids["returned_repeat_id"]
        if repeat_id is not None:
            _require(type(repeat_id) is int and repeat_id in verification_rows, "returned repeat identity")
            repeat = rows[repeat_id]
            _require(repeat["role"] == "returned-repeat" and repeat["parent"] == selected, "returned repeat parent")
            _same(repeat["parameters_hex"], chosen["parameters_hex"], "returned repeat frozen command")
            if completed[repeat_id]:
                nominal_closure = _closed(repeat)
                if nominal_closure:
                    expected_roles.append("returned-tighter")
        _require([rows[index]["role"] for index in verification_rows] == expected_roles[:len(verification_rows)],
                 "reserved confirmations in fixed conditional order")
        if complete:
            _require(len(verification_rows) == len(expected_roles), "complete reserved confirmation volume")
            repeat = rows[ids["returned_repeat_id"]]
            seed_last = rows[ids["seed_last_id"]]
            _require(seed_last["role"] == "seed-last" and seed_last["parent"] == 0, "last seed replay parent")
            _same(seed_last["parameters_hex"], rows[0]["parameters_hex"], "last seed frozen command")
            comparisons = {"returned_vs_selected": _replay(repeat, chosen),
                           "seed_last_vs_first": _replay(seed_last, rows[0]),
                           "seed_first_vs_saved": _replay(rows[0], bundle["seed"])}
            if reference is not None:
                center = rows[reference["center_id"]]
                center_last = rows[ids["center_last_id"]]
                _require(center_last["role"] == "center-last" and center_last["parent"] == reference["center_id"],
                         "local second baseline provenance")
                _same(center_last["parameters_hex"], center["parameters_hex"], "local center replay command")
                comparisons["center_last_vs_center"] = _replay(center_last, center)
                model_id = reference["jacobian_id"]
                prediction = _prediction(center, models[model_id][1], returned)
                final_local = _local([chosen, repeat], [center, center_last], prediction["predicted_reduction"])
            else:
                final_local = {"reductions": None, "quality_ratios": [None, None], "nonregression_both": None,
                               "prediction_reason": "no model", "progress_passed": False}
            for values in comparisons.values():
                _replay_gate(values)
            arithmetic._compare(result["baseline_comparisons"], comparisons, "nominal replay comparisons")
            global_seed = {"reductions": [_cost(base)-_cost(repeat) for base in (rows[0], seed_last)],
                           "nonregression_both": all(_nonregression(repeat, base) for base in (rows[0], seed_last)),
                           "position_m": arithmetic._norm(_vector(repeat["residual_si"])[:3]),
                           "velocity_m_s": arithmetic._norm(_vector(repeat["residual_si"])[3:])}
            if nominal_closure:
                tighter_id = ids["returned_tighter_id"]
                _require(type(tighter_id) is int and tighter_id in verification_rows, "conditional tighter identity")
                tighter = rows[tighter_id]
                _require(tighter["role"] == "returned-tighter" and tighter["profile"] == "tighter"
                         and tighter["parent"] == ids["returned_repeat_id"], "frozen tighter confirmation")
                _same(tighter["parameters_hex"], chosen["parameters_hex"], "same frozen tighter command")
                tighter_closure = _closed(tighter)
                boundary = []
                for left, right, lm, rm in zip(repeat["boundary_states_si"], tighter["boundary_states_si"],
                                               repeat["boundary_masses_kg"], tighter["boundary_masses_kg"]):
                    delta = [a-b for a, b in zip(_vector(left), _vector(right))]
                    boundary.append({"position_m": arithmetic._norm(delta[:3]),
                                     "velocity_m_s": arithmetic._norm(delta[3:]), "mass_kg": abs(_number(lm)-_number(rm))})
                arithmetic._compare(result["boundary_agreement"], boundary, "all four numerical boundaries")
                agreement = all(value["position_m"] <= 10 and value["velocity_m_s"] <= Decimal.from_float(.0001)
                                and value["mass_kg"] <= Decimal.from_float(1e-6) for value in boundary)
            else:
                _require(ids["returned_tighter_id"] is None and result["boundary_agreement"] is None,
                         "unclosed nominal never dispatches tighter")
    if result["callbacks"] and result["callbacks"][-1]["stop_requested"]:
        _require(not any(index > result["callbacks"][-1]["row_id"] for index in objective_ids),
                 "no objective after accepted closure stop")
    confirmed = complete and nominal_closure is True and tighter_closure is True and agreement is True
    if complete:
        _require(result["final_resources_verified"] is True and timely, "complete resource verification")
        _same(result["nominal_closure"], nominal_closure, "nominal terminal decision")
        _same(result["tighter_closure"], tighter_closure, "tighter terminal decision")
        _same(result["numerical_agreement"], agreement, "numerical comparison decision")
        _same(result["closure_candidate"], confirmed, "confirmed research closure decision")
    else:
        _require(result["closure_candidate"] is False, "partial evidence cannot confirm closure")
    return {"schema": "ariadna-e26-native-closure-audit-v1",
            "status": "passed-complete-evidence-only" if complete else "passed-partial-evidence-only",
            "passed": True, "completion_status": result["status"], "rows_checked": len(rows),
            "native_evaluations": len(rows), "jacobians_checked": len(models), "timing_passed": timely,
            "seed_replay_passed": seed_replay_passed,
            "bundle_sha256": _pin(bundle), "result_sha256": _pin(result), "local_trials": local_trials,
            "final_local": final_local, "global_seed": global_seed,
            "nominal_closure": nominal_closure, "tighter_closure": tighter_closure,
            "numerical_agreement": agreement, "confirmed_closure": confirmed,
            "scientific_acceptance": False, "model_adopted": False, "continuous_safety_verified": False}


def audit(bundle: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Check saved complete/partial evidence without another native/solver call."""
    try:
        with localcontext() as context:
            context.prec = 90
            checked = _audit(bundle, result)
            return physical._display(checked)
    except (KeyError, TypeError, InvalidOperation, OverflowError, IndexError) as exc:
        raise ValueError(f"E26 audit: malformed trace evidence: {exc}") from exc

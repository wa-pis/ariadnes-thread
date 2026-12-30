"""Pure E22 stencil construction and collection, without native imports.

Inputs and rows are validated JSON boundaries. States use SI, SSB/J2000 and
TDB seconds since J2000. Diagnostic secants are not an adopted Jacobian.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
import json
import math
import time
from typing import Any

from .errors import EphemerisError, TrajectoryRefinementError

SCALES = (1000.0, 1000.0, 1000.0, 0.01, 0.01, 0.01)
LOWER = (-math.pi, -math.pi / 2, 1e-6, -math.pi, -math.pi / 2, 1e-6)
UPPER = (math.pi, math.pi / 2, 1 - 1e-6, math.pi, math.pi / 2, 1 - 1e-6)
PROFILES = ("nominal", "tighter")
_INPUT_KEYS = {
    "schema", "model", "maximum_burn_s", "flight_time_s", "initial_mass_kg",
    "dry_mass_kg", "mass_rate_kg_s", "target_state_si", "nominal_baseline",
    "historical_nominal", "context", "settings", "provenance",
}


def number(value: Any, label: str = "number") -> float:
    """Reject nonnumeric, boolean and nonfinite values at a JSON boundary."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label}: finite number required")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError(f"{label}: finite number required") from exc
    if not math.isfinite(result):
        raise ValueError(f"{label}: finite number required")
    return result


def vector(values: Any, label: str = "vector") -> list[float]:
    if not isinstance(values, (list, tuple)) or len(values) != 6:
        raise ValueError(f"{label}: six numbers required")
    return [number(v, label) for v in values]


def words(values: Sequence[float]) -> list[str]:
    return [number(v).hex() for v in values]


def decode(values: Any, label: str = "words") -> list[float]:
    if not isinstance(values, list) or len(values) != 6:
        raise ValueError(f"{label}: six binary64 words required")
    result = []
    for value in values:
        if not isinstance(value, str):
            raise ValueError(f"{label}: canonical binary64 word required")
        parsed = number(float.fromhex(value), label)
        if parsed.hex() != value:
            raise ValueError(f"{label}: canonical binary64 word required")
        result.append(parsed)
    return result


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def controls(parameters: list[float], maximum_burn_s: float) -> list[float]:
    """Map four TNW angles and two coupled fractions to angles and burn seconds."""
    x = vector(parameters, "parameters")
    maximum = number(maximum_burn_s, "maximum_burn_s")
    if maximum <= 0 or any(not lo <= v <= hi for v, lo, hi in zip(x, LOWER, UPPER)):
        raise ValueError("parameters outside physical chart domain")
    total_s = x[2] * maximum
    return vector([x[0], x[1], x[5] * total_s, x[3], x[4], (1 - x[5]) * total_s], "controls")


def _validate_inputs(inputs: dict[str, Any]) -> tuple[list[float], list[float]]:
    if not isinstance(inputs, dict) or set(inputs) - {"native"} != _INPUT_KEYS:
        raise ValueError("input schema fields differ")
    if inputs["schema"] != "ariadna-e22-input-v1":
        raise ValueError("input schema differs")
    _json(inputs)
    model = inputs["model"]
    if not isinstance(model, dict) or set(model) != {"x0_hex", "h_hex", "u16_hex", "B_hex"}:
        raise ValueError("model fields differ")
    x0 = decode(model["x0_hex"], "x0")
    h = [abs(v) for v in decode(model["h_hex"], "h")]
    h[1] = abs(decode([model["u16_hex"]] * 6, "u16")[0])
    if any(v <= 0 for v in h):
        raise ValueError("positive nonzero spans required")
    if not isinstance(model["B_hex"], list) or len(model["B_hex"]) != 6:
        raise ValueError("six matrix rows required")
    for row in model["B_hex"]:
        decode(row, "B")
    maximum, flight, initial, dry, rate = [number(inputs[k], k) for k in (
        "maximum_burn_s", "flight_time_s", "initial_mass_kg", "dry_mass_kg", "mass_rate_kg_s",
    )]
    if min(maximum, flight, dry, rate) <= 0 or initial <= dry:
        raise ValueError("positive physical sizes and initial mass above dry mass required")
    if maximum != (initial - dry) / rate:
        raise ValueError("maximum burn must equal available propellant divided by mass rate")
    target = vector(inputs["target_state_si"], "target_state_si")
    context = inputs["context"]
    if not isinstance(context, dict) or any(context.get(k) != v for k, v in (
        ("origin", "SSB"), ("orientation", "J2000"), ("time_scale", "TDB seconds since J2000"),
    )):
        raise ValueError("state coordinate convention differs")
    if (not isinstance(inputs["settings"], dict) or set(inputs["settings"]) != set(PROFILES)
            or any(not isinstance(inputs["settings"][p], dict) for p in PROFILES)
            or not isinstance(inputs["provenance"], dict)):
        raise ValueError("settings/provenance objects required")
    baseline = inputs["nominal_baseline"]
    if not isinstance(baseline, dict):
        raise ValueError("nominal baseline required")
    final = vector(baseline.get("final_state_si"), "baseline final state")
    residual = [a - b for a, b in zip(final, target)]
    scaled = [v / scale for v, scale in zip(residual, SCALES)]
    if (words(vector(baseline.get("residual_si"))) != words(residual)
            or words(vector(baseline.get("scaled_residual"))) != words(scaled)):
        raise ValueError("nominal baseline residual words differ")
    mass = number(baseline.get("final_mass_kg"), "baseline mass")
    if not dry <= mass <= initial:
        raise ValueError("baseline mass outside physical bounds")
    history = inputs["historical_nominal"]
    if not isinstance(history, list):
        raise ValueError("historical_nominal list required")
    for item in history:
        if not isinstance(item, dict):
            raise ValueError("historical observation object required")
        decode(item.get("controls_hex"), "historical controls")
        vector(item.get("final_state_si"), "historical final state")
        if not dry <= number(item.get("final_mass_kg"), "historical mass") <= initial:
            raise ValueError("historical mass outside physical bounds")
    return x0, h


def build_plan(inputs: dict[str, Any]) -> list[dict[str, Any]]:
    """Freeze all 52 rows before any evaluation, rejecting unrepresentable grids."""
    x0, h = _validate_inputs(inputs)
    points: list[tuple[int | None, str | None, int, list[float]]] = [(None, None, 0, x0)]
    for axis in range(6):
        for factor in ("1", "1/2"):
            for sign in (1, -1):
                point = list(x0)
                point[axis] = float(Fraction(x0[axis]) + sign * Fraction(factor) * Fraction(h[axis]))
                delta = number(point[axis] - x0[axis], "actual offset")
                if delta == 0 or (delta > 0) != (sign > 0):
                    raise ValueError("collapsed or reversed rounded offset")
                points.append((axis, factor, sign, point))
    points.append((None, None, 0, x0))
    rows = []
    for profile in PROFILES:
        seen: set[tuple[str, ...]] = set()
        for local_index, (axis, factor, sign, point) in enumerate(points):
            command = controls(point, inputs["maximum_burn_s"])
            burn_s = command[2] + command[5]
            mass = inputs["initial_mass_kg"] - inputs["mass_rate_kg_s"] * burn_s
            if burn_s >= inputs["flight_time_s"] or mass < inputs["dry_mass_kg"]:
                raise ValueError("grid violates positive coast or dry mass")
            command_words = words(command)
            if local_index != 25 and tuple(command_words) in seen:
                raise ValueError("duplicate or collapsed physical controls")
            seen.add(tuple(command_words))
            rows.append({
                "index": len(rows), "profile": profile,
                "role": "baseline-first" if local_index == 0 else "baseline-last" if local_index == 25 else "probe",
                "axis": axis, "factor": factor, "sign": sign,
                "parameters_hex": words(point), "controls_hex": command_words,
                "historical_matches": [i for i, old in enumerate(inputs["historical_nominal"])
                                       if profile == "nominal" and old["controls_hex"] == command_words],
            })
    for row_index in range(1, 25, 2):
        plus, minus = rows[row_index:row_index + 2]
        axis = plus["axis"]
        u = decode(plus["parameters_hex"])[axis] - x0[axis]
        v = decode(minus["parameters_hex"])[axis] - x0[axis]
        if number(u - v, "actual span") <= 0:
            raise ValueError("collapsed actual two-sided span")
    return rows


def _replay(row: dict[str, Any], reference: dict[str, Any]) -> dict[str, float]:
    values, old = vector(row["final_state_si"]), vector(reference["final_state_si"])
    return {"position_m": math.dist(values[:3], old[:3]),
            "velocity_m_s": math.dist(values[3:], old[3:]),
            "mass_kg": abs(number(row["final_mass_kg"]) - number(reference["final_mass_kg"]))}


def _check_replay(row: dict[str, Any], reference: dict[str, Any]) -> None:
    replay = _replay(row, reference)
    if replay["position_m"] > 10 or replay["velocity_m_s"] > 0.0001 or replay["mass_kg"] > 1e-6:
        raise ValueError("replay tolerance exceeded")


def _validate_row(inputs: dict[str, Any], row: dict[str, Any], plan: dict[str, Any]) -> None:
    if any(row.get(k) != v for k, v in plan.items()):
        raise ValueError("evaluator changed frozen plan")
    for name, value in (("control_attempts", 1), ("attempted_arcs", 3), ("completed_arcs", 3)):
        if type(row.get(name)) is not int or row[name] != value:
            raise ValueError("completed evaluation counters differ")
    if row.get("outcome") != "completed" or row.get("error") or row.get("reason"):
        raise ValueError("completed physical outcome required")
    if _json(row.get("settings")) != _json(inputs["settings"][plan["profile"]]):
        raise ValueError("actual numerical settings differ")
    final = vector(row.get("final_state_si"), "final state")
    mass = number(row.get("final_mass_kg"), "final mass")
    command = decode(plan["controls_hex"])
    expected_mass = inputs["initial_mass_kg"] - inputs["mass_rate_kg_s"] * (command[2] + command[5])
    if not inputs["dry_mass_kg"] <= mass <= inputs["initial_mass_kg"] or abs(mass - expected_mass) > 1e-6:
        raise ValueError("final mass violates physical ledger")
    residual = vector([a - b for a, b in zip(final, inputs["target_state_si"])], "residual")
    scaled = vector([v / scale for v, scale in zip(residual, SCALES)], "scaled residual")
    for key, values in (("residual_si", residual), ("scaled_residual", scaled)):
        if key in row and words(vector(row[key])) != words(values):
            raise ValueError("final state and residual words differ")
        row[key] = values
    if plan["index"] == 0:
        baseline = inputs["nominal_baseline"]
        if (words(residual) != words(baseline["residual_si"])
                or words(scaled) != words(baseline["scaled_residual"])):
            raise ValueError("nominal first baseline is not word-comparable")
        _check_replay(row, baseline)
    for match in plan["historical_matches"]:
        _check_replay(row, inputs["historical_nominal"][match])


def _norm(values: Sequence[Fraction]) -> float:
    squared = sum((v * v for v in values), Fraction())
    with localcontext() as context:
        context.prec = 60
        return number(float((Decimal(squared.numerator) / Decimal(squared.denominator)).sqrt()))


def _relative(delta: Sequence[Fraction], reference: Sequence[Fraction]) -> dict[str, Any]:
    numerator, denominator = _norm(delta), _norm(reference)
    number(numerator)
    number(denominator)
    return {"value": number(numerator / denominator) if denominator else None,
            "denominator": denominator, "reason": None if denominator else "zero-reference-norm"}


def _contrast(delta: Sequence[Fraction], reference: Sequence[Fraction]) -> dict[str, Any]:
    return {"delta_scaled": vector([float(a) for a in delta]),
            "delta_si": vector([float(a * Fraction(b)) for a, b in zip(delta, SCALES)]),
            "relative_position": _relative(delta[:3], reference[:3]),
            "relative_velocity": _relative(delta[3:], reference[3:])}


def diagnostics(inputs: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Derive contrasts from exact binary64 operands; round only output fields."""
    if len(rows) != 52:
        raise ValueError("complete 52-row diagnostic required")
    x0 = decode(inputs["model"]["x0_hex"])
    matrix = [[Fraction(v) for v in decode(row)] for row in inputs["model"]["B_hex"]]
    nominal_centers: dict[tuple[int, str], list[Fraction]] = {}
    columns = []
    spans = []
    profiles = []
    replay = {}
    for profile_index, profile in enumerate(PROFILES):
        offset = 26 * profile_index
        base = rows[offset]
        replay[profile] = _replay(rows[offset + 25], base)
        for axis in range(6):
            central_by_span = []
            for span_index, factor in enumerate(("1", "1/2")):
                start = offset + 1 + axis * 4 + span_index * 2
                plus, minus = rows[start:start + 2]
                u = decode(plus["parameters_hex"])[axis] - x0[axis]
                v = decode(minus["parameters_hex"])[axis] - x0[axis]
                q = number(u - v)
                f0, fp, fm = [[Fraction(v) for v in vector(row["scaled_residual"])]
                              for row in (base, plus, minus)]
                forward = [(a - b) / Fraction(u) for a, b in zip(fp, f0)]
                backward = [(a - b) / Fraction(v) for a, b in zip(fm, f0)]
                central = [(a - b) / Fraction(q) for a, b in zip(fp, fm)]
                old = [row[axis] for row in matrix]
                delta = [a - b for a, b in zip(central, old)]
                column = {"profile": profile, "axis": axis, "factor": factor,
                          "u": u, "v": v, "q": q,
                          "u_hex": u.hex(), "v_hex": v.hex(), "q_hex": q.hex(),
                          "forward_scaled": vector([float(a) for a in forward]),
                          "backward_scaled": vector([float(a) for a in backward]),
                          "central_scaled": vector([float(a) for a in central]),
                          "forward_si": vector([float(a * Fraction(b)) for a, b in zip(forward, SCALES)]),
                          "backward_si": vector([float(a * Fraction(b)) for a, b in zip(backward, SCALES)]),
                          "central_si": vector([float(a * Fraction(b)) for a, b in zip(central, SCALES)]),
                          "central_minus_B_scaled": vector([float(a) for a in delta]),
                          "parameter_unit": "fraction" if axis in (2, 5) else "rad",
                          "relative_to_B_position": _relative(delta[:3], old[:3]),
                          "relative_to_B_velocity": _relative(delta[3:], old[3:])}
                columns.append(column)
                central_by_span.append(central)
                if profile_index:
                    nominal = nominal_centers[axis, factor]
                    profiles.append({"axis": axis, "factor": factor,
                                     **_contrast([a - b for a, b in zip(central, nominal)], nominal)})
                else:
                    nominal_centers[axis, factor] = central
            full, half = central_by_span
            spans.append({"profile": profile, "axis": axis,
                          **_contrast([a - b for a, b in zip(half, full)], full)})
    return {"columns": columns, "span_contrasts": spans, "profile_contrasts": profiles, "replay": replay}


def collect(
    inputs: dict[str, Any], plan: list[dict[str, Any]],
    evaluate: Callable[[dict[str, Any], float], None], persist: Callable[[dict[str, Any]], None],
    *, campaign_start_s: float, collection_start_s: float,
    clock: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    """Evaluate once in fixed order; a refusal or first failure consumes this attempt."""
    state: dict[str, Any] = {
        "schema": "ariadna-e22-result-v1", "inputs": deepcopy(inputs), "plan": deepcopy(plan),
        "rows": [], "status": "preflight-refused", "first_error": None,
        "objective_calls": 0, "attempted_arcs": 0, "completed_arcs": 0,
        "timing": {"campaign_start_s": campaign_start_s, "collection_start_s": collection_start_s,
                   "collection_end_s": collection_start_s},
        "scientific_acceptance": False, "model_adopted": False,
    }
    last_time = collection_start_s

    def now() -> float:
        nonlocal last_time
        observed = number(clock(), "monotonic clock")
        if observed < last_time:
            raise ValueError("monotonic clock moved backwards")
        last_time = observed
        state["timing"]["collection_end_s"] = observed
        if observed - campaign_start_s >= 1800 or observed - collection_start_s >= 1200:
            raise TimeoutError("shared campaign/collection deadline exceeded")
        return observed

    try:
        number(campaign_start_s)
        number(collection_start_s)
        if not 0 <= collection_start_s - campaign_start_s < 120:
            raise ValueError("preparation clock outside original limit")
        if _json(build_plan(inputs)) != _json(plan):
            raise ValueError("frozen plan differs from admitted inputs")
        now()
    except (ValueError, KeyError, TypeError, ArithmeticError, TimeoutError) as exc:
        state["first_error"] = f"{type(exc).__name__}: {exc}"
        persist(state)
        return state
    state["status"] = "partial-failed"
    deadline = min(campaign_start_s + 1800, collection_start_s + 1200)
    for point in plan:
        try:
            started = now()
        except (ValueError, TimeoutError) as exc:
            state["first_error"] = f"{type(exc).__name__}: {exc}"
            break
        row = deepcopy(point)
        row.update(start_s=started, control_attempts=0, attempted_arcs=0, completed_arcs=0)
        state["rows"].append(row)
        state["objective_calls"] += 1
        persist(state)
        try:
            evaluate(row, deadline)
            row["end_s"] = now()
            if _json(inputs) != _json(state["inputs"]):
                raise ValueError("evaluator changed frozen inputs")
            _validate_row(inputs, row, point)
            if point["role"] == "baseline-last":
                _check_replay(row, state["rows"][point["index"] - 25])
        except (ValueError, RuntimeError, OSError, ArithmeticError, ImportError, TypeError, KeyError,
                EphemerisError, TrajectoryRefinementError) as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
            state["first_error"] = row["error"]
            if "end_s" not in row:
                # Preserve the evaluator's first error as well as a late return.
                try:
                    row["end_s"] = now()
                except (ValueError, TimeoutError) as timing_exc:
                    row["end_s"] = last_time
                    row["timing_error"] = f"{type(timing_exc).__name__}: {timing_exc}"
        for key in ("attempted_arcs", "completed_arcs"):
            count = row.get(key)
            if type(count) is not int or not 0 <= count <= 3:
                state["first_error"] = state["first_error"] or "invalid partial arc counter"
                state[key] = None
            elif state[key] is not None:
                state[key] += count
        attempted, completed = row.get("attempted_arcs"), row.get("completed_arcs")
        if (type(attempted) is int and type(completed) is int and completed > attempted):
            state["first_error"] = state["first_error"] or "completed arcs exceed attempts"
        persist(state)
        if state["first_error"] is not None:
            break
    if state["first_error"] is None:
        try:
            state["diagnostics"] = diagnostics(inputs, state["rows"])
            now()
            state["status"] = "complete-comparison-only"
        except (ValueError, ArithmeticError, TimeoutError) as exc:
            state["status"] = "inconsistent-evidence"
            state["first_error"] = f"{type(exc).__name__}: {exc}"
    persist(state)
    return state

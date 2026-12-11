"""Independent E22 saved-data verification; no producer or native imports.

Arithmetic is reconstructed from binary64 inputs with exact rational operations.
Passing authenticates this diagnostic record, not a Jacobian or mission result.
"""
from __future__ import annotations

from decimal import Decimal, localcontext
from fractions import Fraction
import json
import math
from typing import Any

_SCALES = (1000.0, 1000.0, 1000.0, 0.01, 0.01, 0.01)
_LOWER = (-math.pi, -math.pi / 2, 1e-6, -math.pi, -math.pi / 2, 1e-6)
_UPPER = (math.pi, math.pi / 2, 1 - 1e-6, math.pi, math.pi / 2, 1 - 1e-6)


def _require(condition: bool, field: str) -> None:
    if not condition:
        raise ValueError(f"E22 audit: {field}")


def _object(value: Any, field: str) -> dict[str, Any]:
    _require(type(value) is dict, field)
    return value


def _number(value: Any, field: str) -> float:
    _require(type(value) in (float, int), field)
    result = float(value)
    _require(math.isfinite(result), field)
    return result


def _vector(value: Any, field: str) -> list[float]:
    _require(type(value) is list and len(value) == 6, field)
    return [_number(v, f"{field}[{i}]") for i, v in enumerate(value)]


def _hex_vector(value: Any, field: str) -> list[float]:
    _require(type(value) is list and len(value) == 6, field)
    result = []
    for i, word in enumerate(value):
        _require(type(word) is str, f"{field}[{i}]")
        try:
            number = float.fromhex(word)
        except ValueError as exc:
            raise ValueError(f"E22 audit: {field}[{i}]") from exc
        _require(math.isfinite(number) and number.hex() == word, f"{field}[{i}]")
        result.append(number)
    return result


def _words(values: list[float]) -> list[str]:
    return [v.hex() for v in values]


def _exact(left: Any, right: Any, field: str) -> None:
    _require(json.dumps(left, sort_keys=True, allow_nan=False) ==
             json.dumps(right, sort_keys=True, allow_nan=False), field)


def _fraction(value: float) -> Fraction:
    return Fraction.from_float(value)


def _norm(values: list[Fraction]) -> float:
    squared = sum((v*v for v in values), Fraction(0))
    with localcontext() as ctx:
        ctx.prec = 60
        result = float((Decimal(squared.numerator) / Decimal(squared.denominator)).sqrt())
    _require(math.isfinite(result), "finite norm")
    return result


def _distance(first: list[float], second: list[float]) -> float:
    return _norm([_fraction(a)-_fraction(b) for a, b in zip(first, second)])


def _commands(parameters: list[float], maximum: float) -> list[float]:
    _require(all(lo <= p <= hi for p, lo, hi in zip(parameters, _LOWER, _UPPER)),
             "chart domain")
    # Respect the specified binary64 multiplication order of the coupled chart.
    duration = float(_fraction(parameters[2]) * _fraction(maximum))
    first = float(_fraction(parameters[5]) * _fraction(duration))
    complement = float(Fraction(1) - _fraction(parameters[5]))
    second = float(_fraction(complement) * _fraction(duration))
    return [parameters[0], parameters[1], first,
            parameters[3], parameters[4], second]


def _plan(inputs: dict[str, Any]) -> list[dict[str, Any]]:
    _require(inputs.get("schema") == "ariadna-e22-input-v1", "input schema")
    required = {"schema", "model", "maximum_burn_s", "flight_time_s", "initial_mass_kg",
                "dry_mass_kg", "mass_rate_kg_s", "target_state_si", "nominal_baseline",
                "historical_nominal", "context", "settings", "provenance"}
    _require(required <= inputs.keys() and inputs.keys() <= required | {"native"},
             "input fields")
    model = _object(inputs["model"], "model")
    _require(set(model) == {"x0_hex", "h_hex", "u16_hex", "B_hex"}, "model fields")
    x0 = _hex_vector(model.get("x0_hex"), "x0_hex")
    h = _hex_vector(model.get("h_hex"), "h_hex")
    u16 = model.get("u16_hex")
    h[1] = _hex_vector([u16] * 6, "u16_hex")[0]
    h = [abs(v) for v in h]
    _require(all(v > 0 for v in h), "positive finite spans")
    matrix = model.get("B_hex")
    _require(type(matrix) is list and len(matrix) == 6, "B rows")
    for row in matrix:
        _hex_vector(row, "B column words")
    maximum, flight, initial, dry, rate = (
        _number(inputs[name], name) for name in (
            "maximum_burn_s", "flight_time_s", "initial_mass_kg",
            "dry_mass_kg", "mass_rate_kg_s"))
    _require(maximum > 0 and flight > 0 and initial > dry > 0 and rate > 0,
             "physical dimensions")
    _require(maximum.hex() == ((initial - dry) / rate).hex(), "maximum burn identity")
    _vector(inputs["target_state_si"], "target state")
    context = _object(inputs["context"], "context")
    for key, value in (("origin", "SSB"), ("orientation", "J2000"),
                       ("time_scale", "TDB seconds since J2000")):
        _require(context.get(key) == value, f"context.{key}")
    _object(inputs["provenance"], "provenance")
    settings = _object(inputs["settings"], "settings")
    _require(set(settings) == {"nominal", "tighter"}, "two fixed settings")
    for profile in settings:
        _object(settings[profile], f"settings.{profile}")
    history = inputs["historical_nominal"]
    _require(type(history) is list, "historical rows")
    for item in history:
        item = _object(item, "historical row")
        _hex_vector(item.get("controls_hex"), "historical controls")
        _vector(item.get("final_state_si"), "historical state")
        _require(dry <= _number(item.get("final_mass_kg"), "historical mass") <= initial,
                 "historical mass bounds")
    baseline = _object(inputs["nominal_baseline"], "nominal baseline")
    for name in ("final_state_si", "residual_si", "scaled_residual"):
        _vector(baseline.get(name), "nominal baseline." + name)
    _require(dry <= _number(baseline.get("final_mass_kg"), "nominal baseline mass") <= initial,
             "baseline mass bounds")
    target = _vector(inputs["target_state_si"], "target state")
    final = _vector(baseline["final_state_si"], "baseline final")
    residual = [float(_fraction(a)-_fraction(b)) for a, b in zip(final, target)]
    scaled = [float(_fraction(a)/_fraction(b)) for a, b in zip(residual, _SCALES)]
    _require(_words(_vector(baseline["residual_si"], "baseline residual")) == _words(residual)
             and _words(_vector(baseline["scaled_residual"], "baseline scaled")) == _words(scaled),
             "baseline residual identity")
    plan: list[dict[str, Any]] = []
    for profile in ("nominal", "tighter"):
        stencil: list[tuple[str, int | None, str | None, int]] = [
            ("baseline-first", None, None, 0)]
        stencil += [("probe", axis, factor, sign) for axis in range(6)
                    for factor in ("1", "1/2") for sign in (1, -1)]
        stencil.append(("baseline-last", None, None, 0))
        distinct = set()
        for role, axis, factor, sign in stencil:
            parameters = list(x0)
            if axis is not None:
                parameters[axis] = float(_fraction(x0[axis]) +
                                         sign * Fraction(factor) * _fraction(h[axis]))
                delta = parameters[axis] - x0[axis]
                _require(math.isfinite(delta) and sign * delta > 0, "rounded nonzero offset")
            commands = _commands(parameters, maximum)
            duration = commands[2] + commands[5]
            _require(0 < commands[2] and 0 < commands[5] and duration < flight,
                     "positive burns and coast")
            _require(dry <= initial - rate * duration <= initial, "grid mass")
            controls_hex = _words(commands)
            if role != "baseline-last":
                _require(tuple(controls_hex) not in distinct, "distinct grid controls")
                distinct.add(tuple(controls_hex))
            matches = [i for i, old in enumerate(history)
                       if profile == "nominal" and old["controls_hex"] == controls_hex]
            plan.append({"index": len(plan), "profile": profile, "role": role,
                         "axis": axis, "factor": factor, "sign": sign,
                         "parameters_hex": _words(parameters), "controls_hex": controls_hex,
                         "historical_matches": matches})
    return plan


def _replay(row: dict[str, Any], other: dict[str, Any], field: str) -> dict[str, float]:
    a = _vector(row.get("final_state_si"), field + ".state")
    b = _vector(other.get("final_state_si"), field + ".reference")
    mass = abs(_number(row.get("final_mass_kg"), field + ".mass") -
               _number(other.get("final_mass_kg"), field + ".reference_mass"))
    result = {"position_m": _distance(a[:3], b[:3]),
              "velocity_m_s": _distance(a[3:], b[3:]), "mass_kg": mass}
    _require(result["position_m"] <= 10 and result["velocity_m_s"] <= 0.0001
             and mass <= 1e-6, field + ".limits")
    return result


def _relative(delta: list[Fraction], reference: list[Fraction]) -> dict[str, Any]:
    denominator = _norm(reference)
    numerator = _norm(delta)
    _require(math.isfinite(numerator) and math.isfinite(denominator), "finite norm")
    value = numerator / denominator if denominator else None
    _require(value is None or math.isfinite(value), "finite relative norm")
    return {"value": value,
            "denominator": denominator,
            "reason": None if denominator else "zero-reference-norm"}


def _contrast(delta: list[Fraction], reference: list[Fraction]) -> dict[str, Any]:
    return {"delta_scaled": [float(v) for v in delta],
            "delta_si": [float(v * _fraction(s)) for v, s in zip(delta, _SCALES)],
            "relative_position": _relative(delta[:3], reference[:3]),
            "relative_velocity": _relative(delta[3:], reference[3:])}


def _diagnostics(inputs: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    columns = []
    central: dict[tuple[str, int, str], list[Fraction]] = {}
    x0 = _hex_vector(inputs["model"]["x0_hex"], "x0")
    matrix = [_hex_vector(r, "B") for r in inputs["model"]["B_hex"]]
    replays = {}
    for offset, profile in ((0, "nominal"), (26, "tighter")):
        base = rows[offset]
        f0 = [_fraction(v) for v in _vector(base["scaled_residual"], "baseline residual")]
        replays[profile] = _replay(rows[offset+25], base, profile + ".replay")
        for axis in range(6):
            b = [_fraction(matrix[k][axis]) for k in range(6)]
            for k, factor in enumerate(("1", "1/2")):
                plus, minus = rows[offset+1+axis*4+k*2:offset+3+axis*4+k*2]
                xp = _hex_vector(plus["parameters_hex"], "plus")
                xm = _hex_vector(minus["parameters_hex"], "minus")
                u, v = xp[axis] - x0[axis], xm[axis] - x0[axis]
                q = u - v
                _require(u > 0 and v < 0 and math.isfinite(q) and q > 0, "secant span")
                fp = [_fraction(a) for a in _vector(plus["scaled_residual"], "plus residual")]
                fm = [_fraction(a) for a in _vector(minus["scaled_residual"], "minus residual")]
                forward = [(a-c)/_fraction(u) for a, c in zip(fp, f0)]
                backward = [(a-c)/_fraction(v) for a, c in zip(fm, f0)]
                center = [(a-c)/_fraction(q) for a, c in zip(fp, fm)]
                central[profile, axis, factor] = center
                difference = [a-c for a, c in zip(center, b)]
                column = {"profile": profile, "axis": axis, "factor": factor,
                          "u": u, "v": v, "q": q,
                          "u_hex": u.hex(), "v_hex": v.hex(), "q_hex": q.hex(),
                          "parameter_unit": "fraction" if axis in (2, 5) else "rad",
                          "central_minus_B_scaled": [float(a) for a in difference],
                          "relative_to_B_position": _relative(difference[:3], b[:3]),
                          "relative_to_B_velocity": _relative(difference[3:], b[3:])}
                for name, vector in (("forward", forward), ("backward", backward), ("central", center)):
                    column[name+"_scaled"] = [float(a) for a in vector]
                    column[name+"_si"] = [float(a*_fraction(s)) for a, s in zip(vector, _SCALES)]
                columns.append(column)
    spans = []
    for profile in ("nominal", "tighter"):
        for axis in range(6):
            large, small = central[profile, axis, "1"], central[profile, axis, "1/2"]
            spans.append({"profile": profile, "axis": axis,
                          **_contrast([a-b for a, b in zip(small, large)], large)})
    profiles = []
    for axis in range(6):
        for factor in ("1", "1/2"):
            a, b = central["tighter", axis, factor], central["nominal", axis, factor]
            profiles.append({"axis": axis, "factor": factor,
                             **_contrast([v-w for v, w in zip(a, b)], b)})
    return {"columns": columns, "span_contrasts": spans,
            "profile_contrasts": profiles, "replay": replays}


def _compare(actual: Any, expected: Any, field: str) -> None:
    if type(expected) is float:
        value = _number(actual, field)
        _require(abs(value-expected) <= 1e-7 + 1e-12*abs(expected), field)
    elif type(expected) is dict:
        actual = _object(actual, field)
        _require(actual.keys() == expected.keys(), field + ".fields")
        if set(expected) == {"value", "denominator", "reason"}:
            denominator = _number(actual["denominator"], field + ".denominator")
            _require(denominator >= 0, field + ".nonnegative denominator")
            if denominator == 0:
                _require(actual["value"] is None and
                         actual["reason"] == "zero-reference-norm", field + ".zero denominator")
            else:
                _require(actual["reason"] is None and
                         _number(actual["value"], field + ".value") >= 0,
                         field + ".nonzero denominator")
        for key in expected:
            _compare(actual[key], expected[key], field + "." + key)
    elif type(expected) is list:
        _require(type(actual) is list and len(actual) == len(expected), field + ".length")
        for i, value in enumerate(expected):
            _compare(actual[i], value, f"{field}[{i}]")
    else:
        _require(type(actual) is type(expected) and actual == expected, field)


def audit_result(raw: dict[str, Any]) -> dict[str, Any]:
    """Check a complete comparison independently; reject partial or inconsistent evidence."""
    raw = _object(raw, "result")
    try:
        json.dumps(raw, allow_nan=False)
        _require(set(raw) == {"schema", "inputs", "plan", "rows", "status", "first_error",
                             "objective_calls", "attempted_arcs", "completed_arcs", "timing",
                             "diagnostics", "scientific_acceptance", "model_adopted"},
                 "result fields")
        _require(raw.get("schema") == "ariadna-e22-result-v1", "result schema")
        _require(raw.get("status") == "complete-comparison-only" and
                 raw.get("first_error", "missing") is None, "complete result required")
        _require(raw.get("scientific_acceptance") is False and raw.get("model_adopted") is False,
                 "diagnostic-only classification")
        inputs = _object(raw.get("inputs"), "inputs")
        plan = _plan(inputs)
        _exact(raw.get("plan"), plan, "frozen plan")
        rows = raw.get("rows")
        _require(type(rows) is list and len(rows) == 52, "52 rows")
        for name, value in (("objective_calls", 52), ("attempted_arcs", 156), ("completed_arcs", 156)):
            _require(type(raw.get(name)) is int and raw[name] == value, name)
        timing = _object(raw.get("timing"), "timing")
        start, collection, end = [_number(timing.get(k), k) for k in
                                  ("campaign_start_s", "collection_start_s", "collection_end_s")]
        _require(0 <= start <= collection <= end and collection-start < 120 and
                 end-collection < 1200 and end-start < 1800, "shared timing limits")
        previous = collection
        target = _vector(inputs["target_state_si"], "target")
        initial = _number(inputs["initial_mass_kg"], "initial mass")
        dry = _number(inputs["dry_mass_kg"], "dry mass")
        rate = _number(inputs["mass_rate_kg_s"], "mass rate")
        for i, expected in enumerate(plan):
            row = _object(rows[i], f"row[{i}]")
            _exact({k: row.get(k) for k in expected}, expected, f"row[{i}].plan")
            _require(row.get("outcome") == "completed" and not row.get("error") and not row.get("reason"), f"row[{i}].outcome")
            for key, value in (("control_attempts", 1), ("attempted_arcs", 3), ("completed_arcs", 3)):
                _require(type(row.get(key)) is int and row[key] == value, f"row[{i}].{key}")
            row_start, row_end = [_number(row.get(k), f"row[{i}].{k}") for k in ("start_s", "end_s")]
            _require(previous <= row_start <= row_end <= end, f"row[{i}].timing")
            previous = row_end
            _exact(row.get("settings"), inputs["settings"][expected["profile"]], f"row[{i}].settings")
            final = _vector(row.get("final_state_si"), f"row[{i}].final_state")
            residual = [float(_fraction(a)-_fraction(b)) for a, b in zip(final, target)]
            scaled = [float(_fraction(a)/_fraction(b)) for a, b in zip(residual, _SCALES)]
            _require(_words(_vector(row.get("residual_si"), "residual")) == _words(residual), f"row[{i}].residual")
            _require(_words(_vector(row.get("scaled_residual"), "scaled")) == _words(scaled), f"row[{i}].scaled")
            mass = _number(row.get("final_mass_kg"), f"row[{i}].mass")
            commands = _hex_vector(row["controls_hex"], "controls")
            expected_mass = initial - rate*(commands[2]+commands[5])
            _require(dry <= mass <= initial and abs(mass-expected_mass) <= 1e-6, f"row[{i}].mass ledger")
            if expected["profile"] == "nominal":
                for match in expected["historical_matches"]:
                    _replay(row, inputs["historical_nominal"][match], f"row[{i}].historical")
        reference = inputs["nominal_baseline"]
        for key in ("residual_si", "scaled_residual"):
            _require(_words(_vector(rows[0][key], key)) == _words(_vector(reference[key], key)),
                     "exact first baseline " + key)
        _replay(rows[0], reference, "first baseline replay")
        expected_diagnostics = _diagnostics(inputs, rows)
        _compare(raw.get("diagnostics"), expected_diagnostics, "diagnostics")
        return {"schema": "ariadna-e22-audit-v1", "status": "passed-comparison-evidence-only",
                "rows_checked": 52, "attempted_arcs_checked": 156, "columns_checked": 24,
                "scientific_acceptance": False, "model_adopted": False,
                "arithmetic": "exact-rational-from-binary64", "first_error": None}
    except (KeyError, TypeError, OverflowError, ZeroDivisionError) as exc:
        raise ValueError(f"E22 audit: malformed or unrepresentable evidence ({exc})") from exc

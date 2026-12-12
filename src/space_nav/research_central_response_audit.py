"""Independent Decimal90 verification of the retained E23 response comparison.

This module imports neither producer arithmetic nor native scientific libraries.
Passing verifies retrospective arithmetic evidence, not a model or mission.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, localcontext
import json
from typing import Any

_SCALES = (1000.0, 1000.0, 1000.0, 0.01, 0.01, 0.01)
_PARAMETERS = ["rad", "rad", "fraction", "rad", "rad", "fraction"]


def _require(condition: bool, field: str) -> None:
    if not condition:
        raise ValueError(f"E23 audit: {field}")


def _number(value: Any, field: str) -> Decimal:
    _require(type(value) in (float, int), field)
    converted = float(value)
    result = Decimal.from_float(converted)
    _require(result.is_finite(), field)
    return result


def _vector(value: Any, field: str) -> list[Decimal]:
    _require(type(value) is list and len(value) == 6, field)
    return [_number(item, f"{field}[{index}]") for index, item in enumerate(value)]


def _words(value: Any, field: str) -> list[Decimal]:
    _require(type(value) is list and len(value) == 6, field)
    result = []
    for index, word in enumerate(value):
        location = f"{field}[{index}]"
        _require(type(word) is str, location)
        try:
            number = float.fromhex(word)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"E23 audit: {location}") from exc
        result.append(_number(number, location))
        _require(number.hex() == word, location)
    return result


def _squared(values: list[Decimal]) -> Decimal:
    return sum((value * value for value in values), Decimal(0))


def _norm(values: list[Decimal]) -> Decimal:
    return _squared(values).sqrt()


def _cost(values: list[Decimal]) -> Decimal:
    return _squared(values) / 2


def _row(value: Any, field: str) -> dict[str, Any]:
    _require(type(value) is dict, field)
    _words(value.get("parameters_hex"), field + ".parameters_hex")
    _words(value.get("controls_hex"), field + ".controls_hex")
    _vector(value.get("final_state_si"), field + ".final_state_si")
    _require(_number(value.get("final_mass_kg"), field + ".final_mass_kg") > 0,
             field + ".positive mass")
    residual = _vector(value.get("residual_si"), field + ".residual_si")
    scaled = _vector(value.get("scaled_residual"), field + ".scaled_residual")
    _require(all(float(actual).hex() == float(raw / Decimal.from_float(scale)).hex()
                 for raw, actual, scale in zip(residual, scaled, _SCALES)),
             field + ".residual scaling")
    return value


def _inputs(bundle: Any) -> tuple[list[Decimal], list[list[Decimal]]]:
    _require(type(bundle) is dict and bundle.get("schema") == "ariadna-e23-input-v1",
             "input schema")
    _require(set(bundle) == {"schema", "context", "x0_hex", "old_B_hex", "baseline",
                             "training", "challenges", "mixed_baselines", "provenance"},
             "input fields")
    _require(type(bundle.get("context")) is dict and type(bundle.get("provenance")) is dict,
             "context/provenance")
    _require(all(bundle["context"].get(key) == value for key, value in (
        ("origin", "SSB"), ("orientation", "J2000"),
        ("time_scale", "TDB seconds since J2000"),
    )), "state conventions")
    # JSON serialization also rejects nonfinite metadata instead of tolerating it.
    json.dumps([bundle["context"], bundle["provenance"]], allow_nan=False, sort_keys=True)
    x0 = _words(bundle.get("x0_hex"), "x0_hex")
    matrix = bundle.get("old_B_hex")
    _require(type(matrix) is list and len(matrix) == 6, "old_B_hex")
    old = [_words(row, f"old_B_hex[{index}]") for index, row in enumerate(matrix)]
    baseline = _row(bundle.get("baseline"), "baseline")
    _require(baseline["parameters_hex"] == bundle["x0_hex"], "baseline parameters")
    training = bundle.get("training")
    _require(type(training) is dict and set(training) == {"plus", "minus"}, "training")
    controls = []
    for sign, forward in (("plus", True), ("minus", False)):
        rows = training[sign]
        _require(type(rows) is list and len(rows) == 6, "six training " + sign)
        for axis, raw in enumerate(rows):
            row = _row(raw, f"training.{sign}[{axis}]")
            parameters = _words(row["parameters_hex"], "training parameters")
            _require(all(parameters[j] == x0[j] for j in range(6) if j != axis),
                     "training axis identity")
            _require(parameters[axis] > x0[axis] if forward else parameters[axis] < x0[axis],
                     "training signed offset")
            controls.append(tuple(row["controls_hex"]))
    challenges = bundle.get("challenges")
    _require(type(challenges) is list and len(challenges) == 13, "13 excluded responses")
    identifiers = []
    for index, raw in enumerate(challenges):
        row = _row(raw, f"challenges[{index}]")
        _require(type(row.get("id")) is str and bool(row["id"]), "challenge id")
        identifiers.append(row["id"])
        _require(tuple(row["controls_hex"]) not in controls, "challenge aliases fitting control")
        if index < 12:
            axis, sign = divmod(index, 2)
            parameters = _words(row["parameters_hex"], "half-span parameters")
            full = _words(training["plus" if sign == 0 else "minus"][axis]["parameters_hex"],
                          "full-span parameters")
            _require(all(parameters[j] == x0[j] for j in range(6) if j != axis),
                     "half-span axis identity")
            _require(x0[axis] < parameters[axis] < full[axis] if sign == 0
                     else full[axis] < parameters[axis] < x0[axis], "half-span signed interior")
    _require(len(set(identifiers)) == 13 and identifiers[-1] == "e21-mixed",
             "excluded response identities")
    baselines = bundle.get("mixed_baselines")
    _require(type(baselines) is dict and set(baselines) == {"first", "last"}, "mixed baselines")
    for name in ("first", "last"):
        row = _row(baselines[name], "mixed_baselines." + name)
        _require(row["parameters_hex"] == bundle["x0_hex"] and
                 row["controls_hex"] == baseline["controls_hex"], "mixed baseline controls")
    return x0, old


def _model(matrix: list[list[Decimal]], delta: list[Decimal], r0: list[Decimal],
           observed: list[Decimal], reductions: list[Decimal], nonregression: bool) -> dict[str, Any]:
    response = [sum((coefficient * step for coefficient, step in zip(row, delta)), Decimal(0))
                for row in matrix]
    predicted = [base + change for base, change in zip(r0, response)]
    defect = [actual - estimate for actual, estimate in zip(observed, response)]
    denominator = _norm(observed)
    reduction = _cost(r0) - _cost(predicted)
    positive = reduction > 0
    ratios = [actual / reduction for actual in reductions] if positive else [None, None]
    scaled_defect = [value * Decimal.from_float(scale) for value, scale in zip(defect, _SCALES)]
    scaled_prediction = [value * Decimal.from_float(scale) for value, scale in zip(predicted, _SCALES)]
    return {
        "response_scaled": response,
        "predicted_residual_scaled": predicted,
        "defect_scaled": defect,
        "relative_response_defect": {
            "value": _norm(defect) / denominator if denominator else None,
            "denominator": denominator,
            "reason": None if denominator else "zero observed response",
        },
        "position_defect_m": _norm(scaled_defect[:3]),
        "velocity_defect_m_s": _norm(scaled_defect[3:]),
        "predicted_position_m": _norm(scaled_prediction[:3]),
        "predicted_velocity_m_s": _norm(scaled_prediction[3:]),
        "predicted_reduction": reduction,
        "quality_ratios": ratios,
        "prediction_reason": None if positive else "nonpositive predicted reduction",
        "progress_screen": positive and all(actual > Decimal("0.001") for actual in reductions)
        and all(ratio >= Decimal.from_float(0.25) for ratio in ratios) and nonregression,
    }


def _expected(bundle: dict[str, Any]) -> dict[str, Any]:
    x0, old = _inputs(bundle)
    central = [[Decimal(0) for _ in range(6)] for _ in range(6)]
    for axis, (plus, minus) in enumerate(zip(bundle["training"]["plus"], bundle["training"]["minus"])):
        xp = _words(plus["parameters_hex"], "plus parameters")[axis]
        xm = _words(minus["parameters_hex"], "minus parameters")[axis]
        rp = _vector(plus["scaled_residual"], "plus residual")
        rm = _vector(minus["scaled_residual"], "minus residual")
        for component in range(6):
            central[component][axis] = (rp[component] - rm[component]) / (xp - xm)
    r0 = _vector(bundle["baseline"]["scaled_residual"], "baseline residual")
    references = [bundle["mixed_baselines"][name] for name in ("first", "last")]
    reference_costs = [_cost(_vector(row["scaled_residual"], "reference residual")) for row in references]
    reference_si = [_vector(row["residual_si"], "reference SI") for row in references]
    rows = []
    for row in bundle["challenges"]:
        delta = [value - base for value, base in zip(_words(row["parameters_hex"], "parameters"), x0)]
        actual_residual = _vector(row["scaled_residual"], "challenge residual")
        observed = [value - base for value, base in zip(actual_residual, r0)]
        actual_si = _vector(row["residual_si"], "challenge SI")
        reductions = [cost - _cost(actual_residual) for cost in reference_costs]
        nonregression = all(_squared(actual_si[:3]) <= _squared(reference[:3]) and
                            _squared(actual_si[3:]) <= _squared(reference[3:]) for reference in reference_si)
        actual = {
            "reductions": reductions,
            "position_m": _norm(actual_si[:3]),
            "velocity_m_s": _norm(actual_si[3:]),
            "nonregression_both": nonregression,
            "closure": _squared(actual_si[:3]) <= Decimal.from_float(1000.0) ** 2
            and _squared(actual_si[3:]) <= Decimal.from_float(0.01) ** 2,
        }
        rows.append({
            "id": row["id"], "parameters_hex": row["parameters_hex"],
            "delta_hex": [float(value).hex() for value in delta],
            "observed_response_scaled": observed, "actual": actual,
            "models": {name: _model(matrix, delta, r0, observed, reductions, nonregression)
                       for name, matrix in (("old_B", old), ("central", central))},
        })
    return {
        "schema": "ariadna-e23-response-report-v1", "status": "retrospective-comparison-only",
        "context": bundle["context"], "provenance": bundle["provenance"],
        "units": {"state": "SI", "parameters": list(_PARAMETERS), "residual_scales_si": list(_SCALES)},
        "model_choice": {"profile": "nominal", "factor": "1", "columns": 6},
        "central_chart": central, "rows": rows,
        "primary": {"id": "e21-mixed",
                    "central_progress_screen": rows[-1]["models"]["central"]["progress_screen"],
                    "old_B_progress_screen": rows[-1]["models"]["old_B"]["progress_screen"]},
        "scientific_acceptance": False, "model_adopted": False,
    }


def _compare(actual: Any, expected: Any, field: str) -> None:
    if isinstance(expected, Decimal):
        observed = _number(actual, field)
        _require(abs(observed - expected) <= Decimal.from_float(1e-7)
                 + Decimal.from_float(1e-12) * abs(expected), field + " arithmetic")
    elif type(expected) is dict:
        _require(type(actual) is dict and set(actual) == set(expected), field + " fields")
        for key, value in expected.items():
            _compare(actual[key], value, f"{field}.{key}")
    elif type(expected) is list:
        _require(type(actual) is list and len(actual) == len(expected), field + " length")
        for index, (left, right) in enumerate(zip(actual, expected)):
            _compare(left, right, f"{field}[{index}]")
    else:
        _require(type(actual) is type(expected) and actual == expected, field + " identity")


def audit(bundle: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    """Verify E23 evidence in SI, SSB/J2000 and TDB conventions pinned by its context."""
    try:
        with localcontext() as context:
            context.prec = 90
            _compare(report, _expected(bundle), "report")
    except (InvalidOperation, OverflowError, TypeError, KeyError) as exc:
        raise ValueError(f"E23 audit: malformed or nonfinite evidence: {exc}") from exc
    return {"schema": "ariadna-e23-response-audit-v1", "status": "passed-retrospective-evidence-only",
            "rows_checked": 13, "columns_checked": 6,
            "scientific_acceptance": False, "model_adopted": False}

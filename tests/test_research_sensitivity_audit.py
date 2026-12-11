"""Manufactured independent-oracle checks for the E22 saved-data audit."""
from __future__ import annotations

import ast
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
import inspect
import math
from typing import Any

import pytest

from space_nav import research_sensitivity as producer
from space_nav import research_sensitivity_audit as independent

_SCALES = (1000.0, 1000.0, 1000.0, 0.01, 0.01, 0.01)
_X0 = [0.25, 0.3, 0.4, -0.2, 0.1, 0.6]


def _response(x: list[float], kind: str, profile: str) -> list[float]:
    if kind == "zero":
        return [0.0] * 6
    if kind == "cancellation":
        gain = 1e14 if profile == "nominal" else math.nextafter(1e14, math.inf)
        return [gain * (v - center) * scale
                for v, center, scale in zip(x, _X0, _SCALES)]
    if kind == "coupled":
        values = [v + 0.3*v*v + 0.2*v*x[(i+1) % 6] for i, v in enumerate(x)]
    else:
        values = [2*v for v in x]
    if kind == "tiny":
        values = [v * 1e-200 for v in values]
    if kind == "profile" and profile == "tighter":
        values = [1.01*v + 0.5 for v in values]
    return [v*s for v, s in zip(values, _SCALES)]


def _inputs(kind: str) -> dict[str, Any]:
    final = _response(_X0, kind, "nominal")
    slope = 1e14 if kind == "cancellation" else 2e-200 if kind == "tiny" else 2.0
    return {
        "schema": "ariadna-e22-input-v1",
        "model": {"x0_hex": [v.hex() for v in _X0],
                  "h_hex": [float(0.03).hex()] * 6, "u16_hex": float(0.007).hex(),
                  "B_hex": [[float(slope if i == j and kind != "zero" else 0).hex()
                             for j in range(6)] for i in range(6)]},
        "maximum_burn_s": 100.0, "flight_time_s": 1000.0,
        "initial_mass_kg": 2000.0, "dry_mass_kg": 1000.0, "mass_rate_kg_s": 10.0,
        "target_state_si": [0.0]*6,
        "nominal_baseline": {"final_state_si": final, "residual_si": final,
                             "scaled_residual": [a/b for a, b in zip(final, _SCALES)],
                             "final_mass_kg": 1600.0},
        "historical_nominal": [],
        "context": {"origin": "SSB", "orientation": "J2000",
                    "time_scale": "TDB seconds since J2000"},
        "settings": {"nominal": {"manufactured": "nominal"},
                     "tighter": {"manufactured": "tighter"}},
        "provenance": {"kind": "artificial-only"},
    }


def _result(kind: str = "affine", *, historical: bool = False) -> dict[str, Any]:
    inputs = _inputs(kind)
    if historical:
        inputs["historical_nominal"] = [{
            "controls_hex": [v.hex() for v in [0.25, 0.3, 24.0, -0.2, 0.1, 16.0]],
            "final_state_si": _response(_X0, kind, "nominal"),
            "final_mass_kg": 1600.0,
        }]
    plan = producer.build_plan(inputs)
    tick = 1.0

    def clock() -> float:
        nonlocal tick
        tick += 0.01
        return tick

    def evaluate(row: dict[str, Any], deadline: float) -> None:
        assert deadline > tick
        x = [float.fromhex(v) for v in row["parameters_hex"]]
        commands = [float.fromhex(v) for v in row["controls_hex"]]
        row.update(final_state_si=_response(x, kind, row["profile"]),
                   final_mass_kg=2000.0-10.0*(commands[2]+commands[5]),
                   settings=inputs["settings"][row["profile"]],
                   control_attempts=1, attempted_arcs=3, completed_arcs=3,
                   outcome="completed")

    raw = producer.collect(inputs, plan, evaluate, lambda state: None,
                           campaign_start_s=0.0, collection_start_s=1.0, clock=clock)
    assert raw["status"] == "complete-comparison-only", raw["first_error"]
    return raw


@pytest.mark.parametrize("kind", ["affine", "coupled", "profile", "zero"])
def test_independent_audit_complete_manufactured_volume(kind: str) -> None:
    raw = _result(kind)
    report = independent.audit_result(raw)
    assert report["status"] == "passed-comparison-evidence-only"
    assert (report["rows_checked"], report["attempted_arcs_checked"], report["columns_checked"]) == (52, 156, 24)
    assert report["scientific_acceptance"] is report["model_adopted"] is False
    assert len(raw["diagnostics"]["span_contrasts"]) == 12
    assert len(raw["diagnostics"]["profile_contrasts"]) == 12


def test_affine_secants_match_analytic_derivative_at_asymmetric_offsets() -> None:
    raw = _result()
    independent.audit_result(raw)
    for column in raw["diagnostics"]["columns"]:
        expected = [2.0 if i == column["axis"] else 0.0 for i in range(6)]
        for name in ("forward_scaled", "backward_scaled", "central_scaled"):
            assert column[name] == pytest.approx(expected, abs=1e-11)
        assert column["u_hex"] == float(column["u"]).hex()
        assert column["v_hex"] == float(column["v"]).hex()
    assert any(c["u"] != -c["v"] for c in raw["diagnostics"]["columns"])


def test_coupled_quadratic_central_secants_match_analytic_derivative() -> None:
    raw = _result("coupled")
    independent.audit_result(raw)
    for column in raw["diagnostics"]["columns"]:
        axis = column["axis"]
        expected = []
        for i, x in enumerate(_X0):
            value = 1.0 + 0.6*x + 0.2*_X0[(i+1) % 6] if i == axis else 0.0
            if (i+1) % 6 == axis:
                value += 0.2*x
            expected.append(value)
        assert column["central_scaled"] == pytest.approx(expected, abs=1e-10)
        if axis == 0:
            assert column["forward_scaled"][0] != column["backward_scaled"][0]


def test_zero_response_preserves_null_relative_denominators() -> None:
    raw = _result("zero")
    independent.audit_result(raw)
    for column in raw["diagnostics"]["columns"]:
        for name in ("relative_to_B_position", "relative_to_B_velocity"):
            assert column[name] == {"value": None, "denominator": 0.0,
                                    "reason": "zero-reference-norm"}
    for contrast in raw["diagnostics"]["profile_contrasts"]:
        assert contrast["delta_scaled"] == [0.0]*6
        assert contrast["relative_position"]["value"] is None


def test_profile_contrast_matches_declared_analytic_gain() -> None:
    raw = _result("profile")
    independent.audit_result(raw)
    for contrast in raw["diagnostics"]["profile_contrasts"]:
        expected = [0.02 if i == contrast["axis"] else 0.0 for i in range(6)]
        assert contrast["delta_scaled"] == pytest.approx(expected, abs=1e-10)


@pytest.mark.parametrize(("path", "value"), [
    (("objective_calls",), True),
    (("completed_arcs",), 155),
    (("scientific_acceptance",), True),
    (("model_adopted",), True),
    (("status",), "partial-failed"),
    (("first_error",), "failure"),
    (("plan", 1, "axis"), 1),
    (("rows", 1, "sign"), False),
    (("rows", 1, "residual_si", 0), 123.0),
    (("rows", 1, "scaled_residual", 0), 123.0),
    (("rows", 1, "final_state_si", 0), True),
    (("rows", 1, "attempted_arcs"), 2),
    (("rows", 1, "final_mass_kg"), 1599.0),
    (("rows", 1, "settings"), {"manufactured": "tighter"}),
    (("rows", 1, "start_s"), 0.0),
    (("rows", 51, "end_s"), 2000.0),
    (("timing", "collection_start_s"), 121.0),
    (("timing", "collection_end_s"), 1201.0),
    (("inputs", "context", "origin"), "Sun"),
    (("inputs", "model", "h_hex", 0), "0x0.0p+0"),
    (("inputs", "maximum_burn_s"), float("nan")),
    (("diagnostics", "columns", 0, "central_scaled", 0), 2.1),
    (("diagnostics", "columns", 0, "u_hex"), "0x0.0p+0"),
    (("diagnostics", "columns", 0, "parameter_unit"), "m"),
    (("diagnostics", "span_contrasts", 0, "delta_si", 0), 1.0),
    (("diagnostics", "profile_contrasts", 0, "relative_position", "denominator"), 99.0),
    (("diagnostics", "replay", "nominal", "position_m"), 1.0),
])
def test_independent_audit_rejects_tampered_complete_evidence(path: tuple[Any, ...], value: Any) -> None:
    raw = _result()
    cursor = raw
    for key in path[:-1]:
        cursor = cursor[key]
    cursor[path[-1]] = value
    with pytest.raises(ValueError):
        independent.audit_result(raw)


def test_audit_rejects_missing_extra_and_signed_zero_evidence() -> None:
    raw = _result("zero")
    for change in ("missing", "extra", "signed-zero"):
        bad = deepcopy(raw)
        if change == "missing":
            del bad["rows"][20]["completed_arcs"]
        elif change == "extra":
            bad["diagnostics"]["invented_accuracy"] = 0.99
        else:
            bad["rows"][0]["residual_si"][0] = -0.0
        with pytest.raises(ValueError):
            independent.audit_result(bad)


def test_historical_replay_is_checked_independently() -> None:
    raw = _result(historical=True)
    for records in (raw["plan"], raw["rows"]):
        assert records[0]["historical_matches"] == records[25]["historical_matches"] == [0]
        assert all(row["historical_matches"] == [] for row in records[26:])
    independent.audit_result(raw)
    raw["inputs"]["historical_nominal"][0]["final_state_si"] = [1e9]*6
    with pytest.raises(ValueError, match="historical"):
        independent.audit_result(raw)


@pytest.mark.parametrize("index", [26, 51])
def test_nominal_history_cannot_be_attributed_to_tighter_profile(index: int) -> None:
    raw = _result(historical=True)
    raw["plan"][index]["historical_matches"] = [0]
    raw["rows"][index]["historical_matches"] = [0]
    with pytest.raises(ValueError, match="frozen plan"):
        independent.audit_result(raw)


def test_auditor_has_no_producer_native_or_numerical_library_imports() -> None:
    tree = ast.parse(inspect.getsource(independent))
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported += [v.name for v in node.names]
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module)
    assert set(imported) <= {"__future__", "decimal", "fractions", "json", "math", "typing"}
    assert not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                   and n.func.id in {"eval", "exec", "__import__"} for n in ast.walk(tree))
    assert math.isfinite(float(_result()["diagnostics"]["columns"][0]["q"]))


def test_tiny_nonzero_norm_is_not_classified_as_exact_zero() -> None:
    raw = _result("tiny")
    independent.audit_result(raw)
    relative = raw["diagnostics"]["columns"][0]["relative_to_B_position"]
    assert 0 < relative["denominator"] < 1e-199
    assert relative["value"] is not None and relative["reason"] is None
    relative["denominator"] = 0.0
    with pytest.raises(ValueError, match="zero denominator"):
        independent.audit_result(raw)


def _probe_pair(
    raw: dict[str, Any], profile: str, axis: int, factor: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    probes = [row for row in raw["rows"] if row["profile"] == profile
              and row["axis"] == axis and row["factor"] == factor]
    return (next(row for row in probes if row["sign"] == 1),
            next(row for row in probes if row["sign"] == -1))


def _decimal_secant(
    raw: dict[str, Any], profile: str, axis: int, factor: str, component: int,
    direction: str = "central",
) -> Decimal:
    """Independent 90-digit divided difference of the retained binary64 words."""
    plus, minus = _probe_pair(raw, profile, axis, factor)
    base = next(row for row in raw["rows"] if row["profile"] == profile
                and row["role"] == "baseline-first")
    first, second = {"forward": (plus, base), "backward": (minus, base),
                     "central": (plus, minus)}[direction]
    with localcontext() as context:
        context.prec = 90
        response = (Decimal.from_float(first["scaled_residual"][component])
                    - Decimal.from_float(second["scaled_residual"][component]))
        parameter = (Decimal.from_float(float.fromhex(first["parameters_hex"][axis]))
                     - Decimal.from_float(float.fromhex(second["parameters_hex"][axis])))
        center = float.fromhex(raw["inputs"]["model"]["x0_hex"][axis])
        first_offset = float.fromhex(first["parameters_hex"][axis]) - center
        second_offset = float.fromhex(second["parameters_hex"][axis]) - center
        # This fixture has exact local differences, including the displayed span.
        assert parameter == Decimal.from_float(first_offset - second_offset)
        return response / parameter


def _legacy_central(
    raw: dict[str, Any], profile: str, axis: int, factor: str, component: int,
) -> float:
    plus, minus = _probe_pair(raw, profile, axis, factor)
    center = float.fromhex(raw["inputs"]["model"]["x0_hex"][axis])
    u = float.fromhex(plus["parameters_hex"][axis]) - center
    v = float.fromhex(minus["parameters_hex"][axis]) - center
    return (plus["scaled_residual"][component] - minus["scaled_residual"][component]) / (u - v)


def test_large_close_secants_match_decimal_raw_word_oracle_and_units() -> None:
    raw = _result("cancellation", historical=True)
    independent.audit_result(raw)
    assert raw["inputs"]["historical_nominal"]
    for column in raw["diagnostics"]["columns"]:
        axis, profile, factor = column["axis"], column["profile"], column["factor"]
        assert column["parameter_unit"] == ("fraction" if axis in (2, 5) else "rad")
        for direction in ("forward", "backward", "central"):
            with localcontext() as context:
                context.prec = 90
                expected = _decimal_secant(raw, profile, axis, factor, axis, direction)
                assert column[direction + "_scaled"][axis] == float(expected)
                assert column[direction + "_si"][axis] == float(
                    expected * Decimal.from_float(_SCALES[axis]))
            assert all(value == 0.0 for i, value in enumerate(column[direction + "_scaled"])
                       if i != axis)
        zero_group = "velocity" if axis < 3 else "position"
        assert column["relative_to_B_" + zero_group] == {
            "value": None, "denominator": 0.0, "reason": "zero-reference-norm"}
    for name in ("span_contrasts", "profile_contrasts"):
        for contrast in raw["diagnostics"][name]:
            assert all(value == 0.0 for i, value in enumerate(contrast["delta_si"])
                       if i != contrast["axis"])


@pytest.mark.parametrize(("kind", "axis"), [
    ("B", 0), ("B", 2), ("B", 3), ("B", 5),
    ("span", 0), ("span", 3),
    ("profile", 0), ("profile", 2), ("profile", 3), ("profile", 5),
])
def test_rounded_secant_cancellation_exceeds_unchanged_audit_tolerance(
    kind: str, axis: int,
) -> None:
    raw = _result("cancellation")
    independent.audit_result(raw)
    factor = "1"
    with localcontext() as context:
        context.prec = 90
        nominal = _decimal_secant(raw, "nominal", axis, factor, axis)
        old_nominal = _legacy_central(raw, "nominal", axis, factor, axis)
        if kind == "B":
            reference = float.fromhex(raw["inputs"]["model"]["B_hex"][axis][axis])
            expected = nominal - Decimal.from_float(reference)
            legacy = old_nominal - reference
            section, field = "columns", "central_minus_B_scaled"
            record = next(c for c in raw["diagnostics"][section]
                          if c["profile"] == "nominal" and c["axis"] == axis and c["factor"] == factor)
        else:
            other_profile, other_factor = (("nominal", "1/2") if kind == "span"
                                            else ("tighter", factor))
            expected = (_decimal_secant(raw, other_profile, axis, other_factor, axis)
                        - nominal) * Decimal.from_float(_SCALES[axis])
            legacy = (_legacy_central(raw, other_profile, axis, other_factor, axis)
                      - old_nominal) * _SCALES[axis]
            section, field = kind + "_contrasts", "delta_si"
            record = next(c for c in raw["diagnostics"][section] if c["axis"] == axis
                          and (c["profile"] == "nominal" if kind == "span" else c["factor"] == factor))
        rounded = float(expected)
        assert record[field][axis] == rounded
        tolerance = 1e-7 + 1e-12 * abs(rounded)
        assert abs(legacy - rounded) > tolerance
    # Retain every observation and change just the legacy diagnostic display.
    legacy_raw = deepcopy(raw)
    index = raw["diagnostics"][section].index(record)
    legacy_raw["diagnostics"][section][index][field][axis] = legacy
    with pytest.raises(ValueError, match=section):
        independent.audit_result(legacy_raw)


def test_subnormal_relative_norm_preserves_nonzero_denominator() -> None:
    span = float.fromhex("0x1.bb67ae8584caap+1")
    value = Fraction(math.ulp(0.0)) / Fraction(span)
    expected = {"value": 1.0, "denominator": math.ulp(0.0), "reason": None}
    assert producer._relative([value] * 3, [value] * 3) == expected
    assert independent._relative([value] * 3, [value] * 3) == expected

"""Manufactured E22 maps: no native imports, real archives or propagation."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import math
from typing import Any

import pytest

from space_nav import research_sensitivity as core


def inputs() -> dict[str, Any]:
    x0 = [0.25, -0.125, 0.5, 0.5, -0.25, 0.25]
    h = [2.0**-10] * 6
    final = [0.0] * 6
    return {
        "schema": "ariadna-e22-input-v1",
        "model": {"x0_hex": [v.hex() for v in x0], "h_hex": [v.hex() for v in h],
                  "u16_hex": h[1].hex(),
                  "B_hex": [[float(i == j).hex() for j in range(6)] for i in range(6)]},
        "maximum_burn_s": 100.0, "flight_time_s": 1000.0,
        "initial_mass_kg": 200.0, "dry_mass_kg": 100.0, "mass_rate_kg_s": 1.0,
        "target_state_si": final,
        "nominal_baseline": {"final_state_si": final, "residual_si": final,
                             "scaled_residual": final, "final_mass_kg": 150.0},
        "historical_nominal": [],
        "context": {"origin": "SSB", "orientation": "J2000", "time_scale": "TDB seconds since J2000"},
        "settings": {"nominal": {"profile": "nominal"}, "tighter": {"profile": "tighter"}},
        "provenance": {"source": "manufactured"},
    }


def evaluator(data: dict[str, Any], *, zero: bool = False, nonlinear: bool = False) -> Any:
    center = [float.fromhex(v) for v in data["model"]["x0_hex"]]

    def evaluate(row: dict[str, Any], deadline: float) -> None:
        assert deadline == 1200.0
        x = [float.fromhex(v) for v in row["parameters_hex"]]
        d = [v - c for v, c in zip(x, center)]
        residual = [0.0] * 6 if zero else list(d)
        if nonlinear:
            residual[0] += 3*d[0]**2 + 5*d[0]**3 + 7*d[0]*d[1]
        if row["profile"] == "tighter":
            residual = [1.25 * v for v in residual]
        command = [float.fromhex(v) for v in row["controls_hex"]]
        row.update(final_state_si=[a*b for a, b in zip(residual, core.SCALES)],
                   final_mass_kg=data["initial_mass_kg"] - data["mass_rate_kg_s"]*(command[2]+command[5]),
                   settings=data["settings"][row["profile"]], control_attempts=1,
                   attempted_arcs=3, completed_arcs=3, outcome="completed")
    return evaluate


def collected(data: dict[str, Any], evaluate: Any | None = None) -> dict[str, Any]:
    return core.collect(data, core.build_plan(data), evaluate or evaluator(data), lambda _: None,
                        campaign_start_s=0.0, collection_start_s=0.0, clock=lambda: 0.0)


def test_full_grid_and_affine_independent_oracle() -> None:
    data = inputs()
    plan = core.build_plan(data)
    assert len(plan) == 52
    assert [r["controls_hex"] for r in plan[:26]] == [r["controls_hex"] for r in plan[26:]]
    assert plan[0]["role"] == plan[26]["role"] == "baseline-first"
    assert plan[25]["role"] == plan[51]["role"] == "baseline-last"
    assert [(r["factor"], r["sign"]) for r in plan[1:5]] == [("1",1),("1",-1),("1/2",1),("1/2",-1)]
    result = collected(data)
    assert result["status"] == "complete-comparison-only" and result["first_error"] is None
    assert (result["objective_calls"], result["attempted_arcs"], result["completed_arcs"]) == (52,156,156)
    assert result["scientific_acceptance"] is result["model_adopted"] is False
    diagnostics = result["diagnostics"]
    assert len(diagnostics["columns"]) == 24
    assert len(diagnostics["span_contrasts"]) == len(diagnostics["profile_contrasts"]) == 12
    for col in diagnostics["columns"]:
        multiplier = 1.0 if col["profile"] == "nominal" else 1.25
        for k in ("forward_scaled", "backward_scaled", "central_scaled"):
            assert col[k] == [multiplier if i == col["axis"] else 0.0 for i in range(6)]
        assert col["parameter_unit"] == ("fraction" if col["axis"] in (2,5) else "rad")
    assert all(c["delta_scaled"] == [0.0]*6 for c in diagnostics["span_contrasts"])
    for c in diagnostics["profile_contrasts"]:
        assert c["delta_scaled"] == [0.25 if i == c["axis"] else 0.0 for i in range(6)]


def test_exact_zero_columns_are_present_with_null_ratios() -> None:
    data = inputs()
    data["model"]["B_hex"] = [[0.0.hex()]*6 for _ in range(6)]
    result = collected(data, evaluator(data, zero=True))
    assert result["status"] == "complete-comparison-only"
    for col in result["diagnostics"]["columns"]:
        assert col["central_scaled"] == [0.0]*6
        for name in ("relative_to_B_position", "relative_to_B_velocity"):
            assert col[name] == {"value":None,"denominator":0.0,"reason":"zero-reference-norm"}


def test_nonlinear_signed_secants_and_two_spans() -> None:
    data = inputs()
    result = collected(data, evaluator(data, nonlinear=True))
    assert result["status"] == "complete-comparison-only"
    first, half = result["diagnostics"]["columns"][:2]
    h = 2.0**-10
    assert first["forward_scaled"][0] == 1+3*h+5*h*h
    assert first["backward_scaled"][0] == 1-3*h+5*h*h
    assert first["central_scaled"][0] == 1+5*h*h
    assert half["central_scaled"][0] == 1+5*(h/2)**2
    assert result["diagnostics"]["span_contrasts"][0]["delta_scaled"][0] == -15*h*h/4


def test_round_once_asymmetric_actual_offsets() -> None:
    data = inputs()
    data["model"]["x0_hex"][0] = 1.0.hex()
    data["model"]["h_hex"][0] = (5*2.0**-53).hex()
    plan = core.build_plan(data)
    plus, minus = [float.fromhex(r["parameters_hex"][0]) for r in plan[1:3]]
    assert plus == float(Fraction(1) + Fraction(5,2**53))
    assert minus == float(Fraction(1) - Fraction(5,2**53))
    assert plus-1 != 1-minus
    result = collected(data)
    assert result["status"] == "complete-comparison-only"
    col = result["diagnostics"]["columns"][0]
    assert col["u"] == plus-1 and col["v"] == minus-1 and col["q"] == plus-minus
    assert col["central_scaled"][0] == 1.0


@pytest.mark.parametrize("bad", [True, math.nan, math.inf, "100", None])
def test_bad_numeric_sizes_rejected(bad: Any) -> None:
    data = inputs()
    data["maximum_burn_s"] = bad
    with pytest.raises((ValueError, TypeError)):
        core.build_plan(data)


@pytest.mark.parametrize("field,value", [("initial_mass_kg",100.0),("dry_mass_kg",-1.0),
                                        ("mass_rate_kg_s",0.0),("flight_time_s",1.0),
                                        ("maximum_burn_s",99.0)])
def test_invalid_physics_rejects_complete_grid(field: str, value: float) -> None:
    data = inputs()
    data[field] = value
    with pytest.raises(ValueError):
        core.build_plan(data)


@pytest.mark.parametrize("kind", ["collapsed", "boundary", "noncanonical", "zero-span", "nan-matrix"])
def test_bad_chart_words_or_grid_refuse(kind: str) -> None:
    data = inputs()
    if kind == "collapsed":
        data["model"]["h_hex"][0] = (2.0**-1000).hex()
    elif kind == "boundary":
        data["model"]["x0_hex"][0] = math.pi.hex()
    elif kind == "noncanonical":
        data["model"]["x0_hex"][0] = "0.25"
    elif kind == "zero-span":
        data["model"]["u16_hex"] = 0.0.hex()
    else:
        data["model"]["B_hex"][0][0] = "nan"
    with pytest.raises(ValueError):
        core.build_plan(data)


def test_preflight_invalid_plan_performs_zero_calls() -> None:
    data = inputs()
    plan = core.build_plan(data)
    plan[0]["index"] = True
    calls = []
    result = core.collect(data,plan,lambda *_: calls.append(1),lambda _:None,
                          campaign_start_s=0.,collection_start_s=0.,clock=lambda:0.)
    assert result["status"] == "preflight-refused" and result["objective_calls"] == 0
    assert calls == []


def test_baseline_mismatch_stops_before_first_probe() -> None:
    data = inputs()
    normal = evaluator(data)
    def bad(row: dict[str, Any], deadline: float) -> None:
        normal(row,deadline)
        row["final_state_si"][0] = 0.001
    result = collected(data,bad)
    assert result["objective_calls"] == 1 and result["attempted_arcs"] == 3
    assert "word-comparable" in result["first_error"]
    assert "diagnostics" not in result


@pytest.mark.parametrize("field,value", [("attempted_arcs",True),("completed_arcs",2),
                                        ("final_mass_kg",10.0),("settings",{}),
                                        ("outcome","failed"),("parameters_hex",[0.0.hex()]*6)])
def test_evaluator_contract_failure_stops(field: str, value: Any) -> None:
    data = inputs()
    normal = evaluator(data)
    def bad(row: dict[str, Any], deadline: float) -> None:
        normal(row,deadline)
        row[field] = value
    result = collected(data,bad)
    assert result["first_error"] is not None and result["objective_calls"] == 1
    assert result["status"] == "partial-failed"


def test_partial_exception_preserves_exact_attempted_counts_and_first_error() -> None:
    data = inputs()
    normal = evaluator(data)
    def fail(row: dict[str, Any], deadline: float) -> None:
        if row["index"] == 5:
            row.update(control_attempts=1,attempted_arcs=2,completed_arcs=1)
            raise RuntimeError("native seam failed")
        normal(row,deadline)
    result = collected(data,fail)
    assert result["objective_calls"] == 6 and result["attempted_arcs"] == 17 and result["completed_arcs"] == 16
    assert result["first_error"] == "RuntimeError: native seam failed"
    assert "diagnostics" not in result


def test_exception_return_time_and_lateness_are_retained() -> None:
    data = inputs()
    current = [0.0]
    def fail(row: dict[str, Any], deadline: float) -> None:
        current[0] = 1201.0
        row.update(control_attempts=1,attempted_arcs=1,completed_arcs=0)
        raise RuntimeError("first failure")
    result=core.collect(data,core.build_plan(data),fail,lambda _:None,
                        campaign_start_s=0.,collection_start_s=0.,clock=lambda:current[0])
    assert result["first_error"] == "RuntimeError: first failure"
    assert result["rows"][0]["end_s"] == 1201.0
    assert "deadline" in result["rows"][0]["timing_error"]


def test_shared_profile_clock_does_not_reset() -> None:
    data=inputs()
    normal=evaluator(data)
    current=[0.0]
    def slow(row: dict[str, Any], deadline: float) -> None:
        normal(row,deadline)
        current[0]+=30.0
    result=core.collect(data,core.build_plan(data),slow,lambda _:None,
                        campaign_start_s=0.,collection_start_s=0.,clock=lambda:current[0])
    assert result["objective_calls"] == 40 and result["attempted_arcs"] == 120
    assert "deadline" in result["first_error"]
    assert result["status"] == "partial-failed"


def test_profile_replay_and_historical_matches() -> None:
    data=inputs()
    plan=core.build_plan(data)
    reference=collected(data)["rows"][1]
    data["historical_nominal"]=[{k:deepcopy(reference[k]) for k in ("controls_hex","final_state_si","final_mass_kg")}]
    plan=core.build_plan(data)
    assert plan[1]["historical_matches"] == [0] and plan[27]["historical_matches"] == []
    assert collected(data)["status"] == "complete-comparison-only"
    data["historical_nominal"][0]["final_state_si"][0] += 11.0
    result=collected(data)
    assert result["objective_calls"] == 2 and "replay" in result["first_error"]


def test_within_profile_baseline_drift_and_false_success_flags() -> None:
    data=inputs()
    normal=evaluator(data)
    def drift(row: dict[str, Any], deadline: float) -> None:
        normal(row,deadline)
        if row["index"] == 25:
            row["final_state_si"][3] += 0.0002
    result=collected(data,drift)
    assert result["objective_calls"] == 26 and "replay" in result["first_error"]
    assert result["scientific_acceptance"] is result["model_adopted"] is False


def test_coupled_duration_mapping_conserves_burn_and_mass() -> None:
    data = inputs()
    base, total_plus, split_plus = [core.build_plan(data)[i] for i in (0, 9, 21)]
    b, t, s = [[float.fromhex(v) for v in row["controls_hex"]] for row in (base, total_plus, split_plus)]
    assert b[2] == 12.5 and b[5] == 37.5
    assert t[2] > b[2] and t[5] > b[5]
    assert s[2] > b[2] and s[5] < b[5] and s[2] + s[5] == 50.0


def test_known_physical_error_keeps_partial_ledger() -> None:
    from space_nav.errors import EphemerisError
    data = inputs()
    def fail(row: dict[str, Any], deadline: float) -> None:
        row.update(control_attempts=1, attempted_arcs=1, completed_arcs=0)
        raise EphemerisError("manufactured resource failure")
    result = collected(data, fail)
    assert result["status"] == "partial-failed" and result["attempted_arcs"] == 1
    assert result["first_error"] == "EphemerisError: manufactured resource failure"

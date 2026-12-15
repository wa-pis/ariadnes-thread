"""Manufactured saved arrays qualify the analyzer without a scientific run."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from typing import Any

import pytest

from _e29_trace_audit import analyze


def _words(values: list[float]) -> list[str]:
    return [float(v).hex() for v in values]


def manufactured(*, rejected: bool = False, curvature: float = 0.) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []
    plans: list[dict[str, Any]] = []
    scales = [1000.]*3+[.01]*3
    matrix = [[float(i == j) for j in range(6)]+[1. if i == 0 else -0.] for i in range(6)]

    def append(point: list[float], role: str, *, response: list[float] | None = None,
               axis: int | None = None, sign: str | None = None) -> int:
        index = len(rows)
        residual = [float(i == 0)+point[i] for i in range(6)]
        residual[0] += curvature*point[0]**2+point[-1]
        if response is not None:
            residual = response
        prediction = None
        if role == "objective" and index >= 14:
            delta = [Fraction(v) for v in point]
            model = [sum((Fraction(a)*b for a, b in zip(row, delta)), Fraction()) for row in matrix]
            predicted = [Fraction(int(i == 0))+v for i, v in enumerate(model)]
            reduction = (1-sum(v*v for v in predicted))/2
            prediction = {"jacobian_id": 0, "center_id": 1,
                "actual_delta_hex": _words([float(v) for v in delta]),
                "response_scaled": [float(v) for v in model],
                "predicted_scaled": [float(v) for v in predicted], "predicted_reduction": float(reduction)}
        si = [v*s for v, s in zip(residual, scales)]
        scaled = [v/s for v, s in zip(si, scales)]
        plan = {"source_row_id": index, "role": role, "parameters": list(point),
                "parameters_hex": _words(point), "offset_hex": point[-1].hex(), "prediction": prediction}
        rows.append({"id": index, "role": role, "parameters_hex": _words(point[:6]),
            "outcome": "completed", "attempted_arcs": 3, "axis": axis, "sign": sign,
            "parent": 1 if role == "probe" else None,
            "started_monotonic_s": 2.*index, "finished_monotonic_s": 2.*index+1})
        plans.append(plan)
        observations.append({"id": index, **deepcopy(plan), "residual_si": si,
            "scaled_residual": scaled, "derivative_si_per_rad": [-1000.]+[0.]*5})
        return index

    append([0.]*7, "seed-first")
    append([0.]*7, "objective")
    for axis in range(6):
        for sign, value in (("+", .125), ("-", -.125)):
            point = [0.]*7
            point[axis] = value
            append(point, "probe", axis=axis, sign=sign)
    if rejected:
        append([-1.]+[0.]*6, "objective", response=[3.]+[0.]*5)
    selected_id = append([-.5]+[0.]*6, "objective", response=[.5]+[0.]*5)
    selected = observations[selected_id]
    batch = {"id": 0, "status": "completed", "center_id": 1,
        "probe_ids": list(range(2, 14)), "matrix": matrix,
        "matrix_hex": [_words(row) for row in matrix]}
    events: list[dict[str, Any]] = []

    def event(kind: str, obs: dict[str, Any], **fields: Any) -> None:
        events.append({"index": len(events), "kind": kind, "x_hex": obs["parameters_hex"], **fields})

    event("fun-return", observations[1], fun_hex=_words(observations[1]["scaled_residual"]))
    event("jac-return", observations[1], matrix_hex=batch["matrix_hex"])
    for obs in observations[14:]:
        event("fun-return", obs, fun_hex=_words(obs["scaled_residual"]))
    event("callback", selected, fun_hex=_words(selected["scaled_residual"]), forwarded=False)
    # Repeated no-progress callbacks are retained as repeated witnesses, not evaluations.
    event("callback", selected, fun_hex=_words(selected["scaled_residual"]), forwarded=False)
    nfev = 3 if rejected else 2
    event("optimizer-return", selected, fun_hex=_words(selected["scaled_residual"]), status=0, nfev=nfev, njev=1)
    return {"status": "completed", "first_error": None, "rows": rows, "observations": observations,
        "observation_plans": plans, "jacobians": [batch], "callbacks": [],
        "native_evaluations": len(rows), "attempted_arcs": len(rows)*3, "objective_requests": nfev,
        "optimizer": {"x_hex": selected["parameters_hex"], "fun": selected["scaled_residual"],
                      "status": 0, "nfev": nfev, "njev": 1}, "selected_observation": deepcopy(selected),
        "solver_trace": {"schema": "ariadna-e29-artificial-solver-trace-v1",
            "first_error": None, "observer_error": None, "solver_error": None, "complete": True,
            "solver_dispatched": True, "solver_returned": True, "events": events}}


def test_affine_step_exactly_predicts_reduction_without_claiming_more_calls_solve() -> None:
    report = analyze(manufactured())
    trial = report["objective_diagnostics"][-1]
    assert trial["model"]["quality_ratio"] == 1.
    assert trial["model"]["linearization_error_scaled_norm"] == 0.
    assert trial["disposition"] == "witnessed-accepted"
    assert trial["acceptance_witnesses"] == ["callback", "callback", "optimizer-return"]
    assert report["additional_calls_outcome"] == "not inferred"
    assert not report["strict_benchmark_closure"] and not report["budget_exhausted"]
    assert not report["scientific_acceptance"]


def test_rejected_nonlinear_trial_is_visible_beside_later_good_trial() -> None:
    report = analyze(manufactured(rejected=True))
    rejected = report["objective_diagnostics"][1]
    assert rejected["disposition"] == "not-retained-in-complete-solver-trace"
    assert rejected["model"]["predicted_reduction"] > 0
    assert rejected["model"]["actual_reduction"] < 0
    assert rejected["model"]["quality_ratio"] == -8.
    assert report["ratio_below_quarter_rows"] == [14]
    assert report["nonpositive_actual_reduction_rows"] == [14]
    assert report["largest_linearization_error_scaled_norm"] == 3.


def test_existing_one_sided_probes_detect_curvature_without_changing_probe_span() -> None:
    report = analyze(manufactured(curvature=2.))
    axis = report["derivative_diagnostics"][0]["axes"][0]
    assert axis["one_sided_asymmetry_scaled"] == .125
    assert axis["asymmetry_over_central"] == .5
    assert report["true_derivative_accuracy"] == "not established"


@pytest.mark.parametrize("damage", ["matrix", "phase", "span", "reuse", "event", "missing-return",
    "fake-objective", "prediction", "missing-prediction", "callback", "counts", "plan", "time", "extra-event"])
def test_malformed_trace_or_stale_prediction_is_rejected(damage: str) -> None:
    data = manufactured()
    if damage in ("matrix", "phase"):
        axis = 0 if damage == "matrix" else 6
        data["jacobians"][0]["matrix"][0][axis] += .125
        data["jacobians"][0]["matrix_hex"][0][axis] = data["jacobians"][0]["matrix"][0][axis].hex()
    elif damage == "span":
        data["observations"][3]["parameters"][0] = .125
        data["observations"][3]["parameters_hex"][0] = .125.hex()
        data["rows"][3]["parameters_hex"][0] = .125.hex()
        data["observation_plans"][3]["parameters"][0] = .125
        data["observation_plans"][3]["parameters_hex"][0] = .125.hex()
    elif damage == "reuse":
        data["jacobians"][0]["probe_ids"][1] = 2
    elif damage == "event":
        data["solver_trace"]["events"][1]["index"] = 0
    elif damage == "missing-return":
        data["solver_trace"]["events"].pop()
    elif damage == "fake-objective":
        data["solver_trace"]["events"][2]["fun_hex"][0] = 1..hex()
    elif damage == "prediction":
        data["observations"][-1]["prediction"]["predicted_reduction"] += .125
        data["observation_plans"][-1]["prediction"]["predicted_reduction"] += .125
    elif damage == "missing-prediction":
        data["observations"][-1]["prediction"] = None
        data["observation_plans"][-1]["prediction"] = None
    elif damage == "callback":
        data["solver_trace"]["events"][-2]["forwarded"] = True
    elif damage == "counts":
        data["optimizer"]["nfev"] += 1
    elif damage == "plan":
        data["observation_plans"][-1]["offset_hex"] = 1..hex()
    elif damage == "time":
        data["rows"][-1]["started_monotonic_s"] = 0.
    else:
        data["solver_trace"]["events"].append({"index": 6, "kind": "made-up-profile"})
    with pytest.raises(ValueError):
        analyze(data)


def test_paired_call_events_are_checked_without_counting_them_as_more_work() -> None:
    data = manufactured()
    events: list[dict[str, Any]] = []
    for original in data["solver_trace"]["events"]:
        if original["kind"] in ("fun-return", "jac-return"):
            events.append({"index": len(events), "kind": original["kind"].replace("return", "call"),
                           "x_hex": original["x_hex"]})
        events.append(original | {"index": len(events)})
    data["solver_trace"]["events"] = events
    assert analyze(data)["trace_checks_passed"]
    events[2]["kind"] = "fun-call"
    with pytest.raises(ValueError, match="call/return"):
        analyze(data)


def with_trust_profile() -> dict[str, Any]:
    import math
    data = manufactured()
    root_half = math.sqrt(.5)
    singular = [math.sqrt(3.)]+[math.sqrt(2.)]*5+[1.]
    vectors = [[0.]*7 for _ in range(7)]
    vectors[0][0] = vectors[0][6] = vectors[6][0] = root_half
    vectors[6][6] = -root_half
    for axis in range(1, 6):
        vectors[axis][axis] = 1.
    uf = [math.sqrt(2./3.)]+[0.]*6
    suf = [s*u for s, u in zip(singular, uf)]
    alpha, radius = 1e-6, 10.
    raw = [-sum(v*g/(s*s+alpha) for v, g, s in zip(row, suf, singular)) for row in vectors]
    factor = radius/math.hypot(*raw)
    parent = {"nfev": 1, "iteration": 0, "x_hex": _words([0.]*7),
              "d_hex": _words([1.]*7), "diag_h_hex": _words([1.]*7)}
    step = {"kind": "trust-step", "m": 6, "n": 7, "full_rank": False,
        "Delta_hex": radius.hex(), "s_hex": _words(singular), "uf_hex": _words(uf),
        "suf_hex": _words(suf), "V_hex": [_words(row) for row in vectors],
        "parent": parent, "returned": {"alpha_hex": alpha.hex(),
        "p_hex": _words([v*factor for v in raw]), "n_iter": 10}}
    selected = data["selected_observation"]
    update = {"kind": "trust-update", "Delta_source": "parent-trf", "Delta_hex": radius.hex(),
        "local_Delta_hex": radius.hex(), "actual_reduction_hex": .375.hex(),
        "predicted_reduction_hex": .375.hex(), "step_norm_hex": .5.hex(), "bound_hit": False,
        "prediction_identity": "scipy-trf-bound-scaled-quadratic-not-plain-jacobian",
        "parent": parent | {"nfev": 2, "x_new_hex": selected["parameters_hex"]},
        "returned": {"ratio_hex": 1..hex(), "Delta_new_hex": radius.hex()}}
    events = data["solver_trace"]["events"]
    events.insert(2, step)
    events.insert(4, update)
    for index, event in enumerate(events):
        event["index"] = index
    return data


def test_augmented_factors_show_radial_expansion_without_claiming_rejected_physics() -> None:
    report = analyze(with_trust_profile())
    step, update = report["trust_diagnostics"]
    assert not step["full_rank_branch"] and step["augmented_spectrum_full_rank"]
    assert step["augmented_unregularized_inside_radius"]
    assert step["normalization_factor"] > 20.
    assert step["returned_step_norm"] == pytest.approx(step["radius"])
    assert update["scipy_bound_scaled_quality_ratio"] == 1.
    assert update["new_radius"] == update["old_radius"]
    assert report["ratio_below_quarter_rows"] == []
    assert not report["scientific_acceptance"]


@pytest.mark.parametrize("damage", ["rank", "suf", "gram", "step", "radius", "ratio", "center", "trial", "trust-count"])
def test_corrupted_trust_profile_is_rejected(damage: str) -> None:
    data = with_trust_profile()
    step, update = [e for e in data["solver_trace"]["events"] if e["kind"].startswith("trust-")]
    if damage == "rank":
        step["full_rank"] = True
    elif damage == "suf":
        step["suf_hex"][0] = 0..hex()
    elif damage == "gram":
        step["parent"]["diag_h_hex"][0] = 2..hex()
    elif damage == "step":
        step["returned"]["p_hex"][0] = 0..hex()
    elif damage == "radius":
        update["returned"]["Delta_new_hex"] = 1..hex()
    elif damage == "ratio":
        update["returned"]["ratio_hex"] = 0..hex()
    elif damage == "center":
        step["parent"]["x_hex"] = _words([1.]*7)
    elif damage == "trial":
        update["parent"]["x_new_hex"] = _words([0.]*7)
    else:
        step["parent"]["nfev"] = 0
    with pytest.raises(ValueError):
        analyze(data)


@pytest.mark.parametrize("field", ["first_error", "observer_error", "solver_error", "complete", "solver_dispatched", "solver_returned"])
def test_partial_observer_or_solver_never_becomes_a_complete_audit(field: str) -> None:
    data = manufactured()
    data["solver_trace"][field] = "manufactured refusal" if field.endswith("error") else False
    with pytest.raises(ValueError, match="complete synthetic solver trace"):
        analyze(data)


def test_missing_profile_return_is_not_treated_as_complete_instrumentation() -> None:
    data = with_trust_profile()
    events = data["solver_trace"]["events"]
    events[:] = [event for event in events if event["kind"] != "trust-update"]
    for index, event in enumerate(events):
        event["index"] = index
    with pytest.raises(ValueError, match="complete trust profile counts"):
        analyze(data)


@pytest.mark.parametrize("alpha", [-.5, -1.5])
def test_finite_negative_alpha_is_diagnostic_evidence_not_a_control_gate(alpha: float) -> None:
    import math
    data = with_trust_profile()
    event = next(e for e in data["solver_trace"]["events"] if e["kind"] == "trust-step")
    singular = [float.fromhex(word) for word in event["s_hex"]]
    suf = [float.fromhex(word) for word in event["suf_hex"]]
    vectors = [[float.fromhex(word) for word in row] for row in event["V_hex"]]
    raw = [-sum(v*g/(s*s+alpha) for v, g, s in zip(row, suf, singular)) for row in vectors]
    factor = float.fromhex(event["Delta_hex"])/math.hypot(*raw)
    event["returned"]["alpha_hex"] = alpha.hex()
    event["returned"]["p_hex"] = _words([v*factor for v in raw])
    report = analyze(data)
    saved = report["trust_diagnostics"][0]
    assert saved["alpha"] == alpha and not saved["alpha_nonnegative"]
    assert saved["regularized_system_positive_definite"] is (alpha > -1.)
    assert saved["step_reconstruction_unavailable_reason"] is None
    assert not report["scientific_acceptance"]


def test_zero_denominator_preserves_finite_raw_trace_with_explicit_unavailable_reason() -> None:
    data = with_trust_profile()
    event = next(e for e in data["solver_trace"]["events"] if e["kind"] == "trust-step")
    event["returned"]["alpha_hex"] = (-1.).hex()
    report = analyze(data)
    saved = report["trust_diagnostics"][0]
    assert saved["step_reconstruction_unavailable_reason"] == "zero signed regularized denominator"
    assert saved["regularized_step_norm_before_normalization"] is None
    assert saved["normalization_factor"] is None
    assert not saved["regularized_system_positive_definite"]
    assert report["trace_checks_passed"] and not report["scientific_acceptance"]


def test_close_negative_alpha_uses_source_rounded_denominator_before_division() -> None:
    import math
    data = with_trust_profile()
    event = next(e for e in data["solver_trace"]["events"] if e["kind"] == "trust-step")
    singular = [float.fromhex(word) for word in event["s_hex"]]
    suf = [float.fromhex(word) for word in event["suf_hex"]]
    vectors = [[float.fromhex(word) for word in row] for row in event["V_hex"]]
    alpha = math.nextafter(-(singular[0]*singular[0]), math.inf)
    rounded_denominator = singular[0]*singular[0]+alpha
    rational_denominator = Fraction(singular[0])**2+Fraction(alpha)
    assert rounded_denominator > 0 and Fraction(rounded_denominator) != rational_denominator
    coefficients = [g/(s*s+alpha) for g, s in zip(suf, singular)]
    raw = [-sum(v*c for v, c in zip(row, coefficients)) for row in vectors]
    factor = float.fromhex(event["Delta_hex"])/math.hypot(*raw)
    event["returned"]["alpha_hex"] = alpha.hex()
    event["returned"]["p_hex"] = _words([v*factor for v in raw])
    saved = analyze(data)["trust_diagnostics"][0]
    assert saved["regularized_step_norm_before_normalization"] == pytest.approx(math.hypot(*raw), rel=1e-14)
    assert saved["normalization_factor"] == pytest.approx(factor, rel=1e-14)
    assert saved["reconstruction_policy"] == "binary64 square/add/divide; exact Fraction dot; norm/return tolerance 1e-10"


def test_cancellation_to_binary64_zero_is_not_hidden_by_nonzero_exact_denominator() -> None:
    data = with_trust_profile()
    event = next(e for e in data["solver_trace"]["events"] if e["kind"] == "trust-step")
    singular = float.fromhex(event["s_hex"][0])
    alpha = -(singular*singular)
    assert Fraction(singular)**2+Fraction(alpha) != 0
    assert singular*singular+alpha == 0.
    event["returned"]["alpha_hex"] = alpha.hex()
    saved = analyze(data)["trust_diagnostics"][0]
    assert saved["step_reconstruction_unavailable_reason"] == "zero signed regularized denominator"
    assert saved["normalization_factor"] is None

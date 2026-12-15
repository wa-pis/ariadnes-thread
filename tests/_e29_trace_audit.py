"""Independent, offline diagnostic checks for an artificial saved E29 trace.

This inspects existing rounded words only. It cannot certify true derivatives,
physical accuracy, infeasibility, or the outcome of an additional solver call.
"""
from __future__ import annotations

from fractions import Fraction
import math
from typing import Any

_SCALES = (1000., 1000., 1000., .01, .01, .01)
_XSCALES = (.25, .25, .1, .25, .25, .1, .25)
_TRUST_KINDS = {"trust-step", "trust-update"}
_EVENT_KINDS = {"fun-call", "jac-call", "fun-return", "jac-return", "callback", "optimizer-return"}


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError("E29 saved trace: " + label)


def _numbers(value: Any, length: int, label: str) -> list[float]:
    _require(isinstance(value, (list, tuple)) and len(value) == length, label + " shape")
    _require(all(type(v) in (float, int) and math.isfinite(v) for v in value), label + " finite numbers")
    return [float(v) for v in value]


def _words(value: Any, length: int, label: str) -> list[float]:
    _require(type(value) is list and len(value) == length and all(type(v) is str for v in value), label + " words")
    try:
        result = [float.fromhex(v) for v in value]
    except (ValueError, OverflowError) as exc:
        raise ValueError("E29 saved trace: " + label + " invalid word") from exc
    _require(all(math.isfinite(v) and v.hex() == word for v, word in zip(result, value)), label + " canonical words")
    return result


def _hex(values: list[float]) -> list[str]:
    return [v.hex() for v in values]


def _q(values: list[float]) -> list[Fraction]:
    return [Fraction(v) for v in values]


def _cost(values: list[Fraction]) -> Fraction:
    return sum((v*v for v in values), Fraction())/2


def _norm(values: list[Fraction]) -> float:
    return math.hypot(*(float(v) for v in values))


def _joined_observations(diagnostic: dict[str, Any]) -> list[dict[str, Any]]:
    rows, observations = diagnostic["rows"], diagnostic["observations"]
    _require(type(rows) is list and type(observations) is list and len(rows) == len(observations), "complete row/observation join")
    _require(diagnostic["native_evaluations"] == len(rows) <= 239, "native count")
    _require(diagnostic["attempted_arcs"] == sum(row["attempted_arcs"] for row in rows) <= 717, "arc count")
    plans = diagnostic["observation_plans"]
    _require(len(plans) == len(observations), "observation plan count")
    previous_finish: float | None = None
    for index, (row, obs, plan) in enumerate(zip(rows, observations, plans)):
        _require(row["id"] == obs["id"] == obs["source_row_id"] == plan["source_row_id"] == index, "ordered source identities")
        _require(row["outcome"] == "completed" and row["role"] == obs["role"] == plan["role"], "completed matching roles")
        point = _words(obs["parameters_hex"], 7, "observation chart")
        _require(_hex(_numbers(obs["parameters"], 7, "observation chart")) == obs["parameters_hex"], "observation chart words")
        _require(row["parameters_hex"] == obs["parameters_hex"][:6], "native chart join")
        _require(all(obs[key] == value for key, value in plan.items()), "predispatch observation plan")
        for field in ("residual_si", "scaled_residual", "derivative_si_per_rad"):
            _numbers(obs[field], 6, field)
        _require(_hex([v/s for v, s in zip(obs["residual_si"], _SCALES)]) == _hex(obs["scaled_residual"]), "scaled residual words")
        _require(point[-1].hex() == obs["offset_hex"], "phase offset join")
        if "started_monotonic_s" in row:
            began, finished = _numbers([row["started_monotonic_s"], row["finished_monotonic_s"]], 2, "row clock")
            _require(began <= finished and (previous_finish is None or previous_finish <= began), "ordered row clocks")
            previous_finish = finished
    return observations


def _jacobians(diagnostic: dict[str, Any], observations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    reports: list[dict[str, Any]] = []
    used: set[int] = set()
    previous_last = -1
    _require(len(diagnostic["jacobians"]) <= 18, "Jacobian count")
    for index, batch in enumerate(diagnostic["jacobians"]):
        _require(batch["id"] == index and batch["status"] == "completed", "completed Jacobian identity")
        center_id = batch["center_id"]
        _require(type(center_id) is int and previous_last < center_id < len(observations), "ordered Jacobian center")
        center = observations[center_id]
        _require(center["role"] == "objective", "nonprobe Jacobian center")
        probes = batch["probe_ids"]
        _require(probes == list(range(center_id+1, center_id+13)), "fresh twelve-probe chronology")
        _require(not (used & set(probes)), "no probe reuse")
        used.update(probes)
        previous_last = probes[-1]
        matrix = [_numbers(row, 7, "Jacobian row") for row in batch["matrix"]]
        _require(len(matrix) == 6 and [_hex(row) for row in matrix] == batch["matrix_hex"], "Jacobian matrix words")
        cq, cr = _q(center["parameters"]), _q(center["scaled_residual"])
        axes: list[dict[str, Any]] = []
        for axis in range(6):
            plus, minus = [observations[i] for i in probes[2*axis:2*axis+2]]
            for probe, sign in ((plus, "+"), (minus, "-")):
                native = diagnostic["rows"][probe["id"]]
                _require(probe["role"] == "probe" and native["axis"] == axis and native["sign"] == sign
                         and native["parent"] == center_id, "probe axis/sign/parent")
                _require(all(probe["parameters_hex"][k] == center["parameters_hex"][k]
                             for k in range(7) if k != axis), "single-coordinate phase-held probe")
            pq, mq = Fraction(plus["parameters"][axis]), Fraction(minus["parameters"][axis])
            _require(mq < cq[axis] < pq, "actual noncollapsed probe offsets")
            pr, mr = _q(plus["scaled_residual"]), _q(minus["scaled_residual"])
            central = [(p-m)/(pq-mq) for p, m in zip(pr, mr)]
            _require(_hex([float(v) for v in central]) == [row[axis].hex() for row in matrix], "independent central column")
            slope_plus = [(p-c)/(pq-cq[axis]) for p, c in zip(pr, cr)]
            slope_minus = [(c-m)/(cq[axis]-mq) for c, m in zip(cr, mr)]
            asymmetry = [(a-b)*Fraction(_XSCALES[axis]) for a, b in zip(slope_plus, slope_minus)]
            central_scaled = [v*Fraction(_XSCALES[axis]) for v in central]
            magnitude = _norm(central_scaled)
            axes.append({"axis": axis, "plus_offset_hex": float(pq-cq[axis]).hex(),
                         "minus_offset_hex": float(mq-cq[axis]).hex(),
                         "one_sided_asymmetry_scaled": _norm(asymmetry),
                         "central_column_scaled_norm": magnitude,
                         "asymmetry_over_central": None if magnitude == 0 else _norm(asymmetry)/magnitude})
        phase = [-v/s for v, s in zip(center["derivative_si_per_rad"], _SCALES)]
        _require(_hex(phase) == [row[-1].hex() for row in matrix], "analytic phase column assembly")
        reports.append({"id": index, "center_id": center_id, "probe_ids": list(probes), "axes": axes})
    return reports


def _events(diagnostic: dict[str, Any], observations: list[dict[str, Any]]) -> tuple[dict[int, int], dict[int, list[str]]]:
    trace = diagnostic["solver_trace"]
    _require(trace["schema"] == "ariadna-e29-artificial-solver-trace-v1"
             and all(trace.get(key) is None for key in ("first_error", "observer_error", "solver_error"))
             and all(trace.get(key) is True for key in ("complete", "solver_dispatched", "solver_returned")),
             "complete synthetic solver trace")
    events = trace["events"]
    objectives = [o for o in observations if o["role"] == "objective"]
    batches = diagnostic["jacobians"]
    fun_count, jac_count, returned = 0, 0, False
    fun_events: dict[int, int] = {}
    accepted: dict[int, list[str]] = {}
    forwarded: list[tuple[list[str], int]] = []
    optional = trace.get("profile_event_kinds", [])
    _require(type(optional) is list and all(type(kind) is str and kind.startswith("profile-") for kind in optional), "declared profile events")
    pending: tuple[str, list[str]] | None = None
    call_events = any(event["kind"] in ("fun-call", "jac-call") for event in events)
    for index, event in enumerate(events):
        kind = event["kind"]
        _require(event["index"] == index and kind in _EVENT_KINDS | _TRUST_KINDS | set(optional), "event index/kind")
        _require(not returned, "no event after actual optimizer return")
        if kind in optional or kind in _TRUST_KINDS:
            continue
        point = _words(event["x_hex"], 7, "event chart")
        if kind.endswith("-call"):
            _require(pending is None, "nonoverlapping solver calls")
            pending = (kind[:-5], event["x_hex"])
            continue
        if kind == "fun-return":
            _require(not call_events or pending == ("fun", event["x_hex"]), "fun call/return chronology")
            pending = None
            _require(fun_count < len(objectives), "no fabricated objective return")
            obs = objectives[fun_count]
            _require(event["x_hex"] == obs["parameters_hex"] and event["fun_hex"] == _hex(obs["scaled_residual"]), "objective event words")
            _words(event["fun_hex"], 6, "event residual")
            fun_events[obs["id"]] = index
            if fun_count == 0:
                accepted.setdefault(obs["id"], []).append("initial-objective")
            fun_count += 1
        elif kind == "jac-return":
            _require(not call_events or pending == ("jac", event["x_hex"]), "Jacobian call/return chronology")
            pending = None
            _require(jac_count < len(batches), "no fabricated Jacobian return")
            batch = batches[jac_count]
            center = observations[batch["center_id"]]
            _require(center["id"] in fun_events and event["x_hex"] == center["parameters_hex"]
                     and event["matrix_hex"] == batch["matrix_hex"], "Jacobian event words/causality")
            accepted.setdefault(center["id"], []).append("Jacobian-center")
            jac_count += 1
        elif kind in ("callback", "optimizer-return"):
            _require(pending is None, "callback/return outside function calls")
            _words(event["fun_hex"], 6, "callback/return residual")
            matches = [o for o in objectives[:fun_count] if o["parameters_hex"] == _hex(point)
                       and _hex(o["scaled_residual"]) == event["fun_hex"]]
            _require(bool(matches), "callback/return matches preceding objective")
            chosen = matches[-1]
            accepted.setdefault(chosen["id"], []).append(kind)
            if kind == "callback":
                _require(type(event["forwarded"]) is bool, "callback forwarding flag")
                if event["forwarded"]:
                    forwarded.append((event["x_hex"], chosen["id"]))
            else:
                raw = diagnostic["optimizer"]
                _require(event["x_hex"] == raw["x_hex"] and event["fun_hex"] == _hex(raw["fun"]), "actual optimizer return words")
                _require(all(event[key] == raw[key] for key in ("status", "nfev", "njev")), "optimizer return counts/status")
                returned = True
    _require(pending is None and returned and fun_count == len(objectives) == diagnostic["objective_requests"] <= 18
             and jac_count == len(batches), "complete solver-call counts")
    _require(diagnostic["optimizer"]["nfev"] == fun_count and diagnostic["optimizer"]["njev"] == jac_count, "optimizer counts join")
    _require(forwarded == [(c["parameters_hex"], c["row_id"]) for c in diagnostic["callbacks"]], "filtered production callback join")
    return fun_events, accepted


def _scalar(record: dict[str, Any], key: str) -> float:
    return _words([record[key]], 1, key)[0]


def _close(actual: float, expected: float, scale: float, label: str) -> None:
    _require(abs(actual-expected) <= 1e-10*max(1., abs(scale)), label)


def _trust_checks(diagnostic: dict[str, Any], observations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Check stored TRF algebra, never call a trust-region solver or an SVD."""
    reports: list[dict[str, Any]] = []
    seen_fun: list[dict[str, Any]] = []
    jac_index = -1
    objectives = [o for o in observations if o["role"] == "objective"]
    for event in diagnostic["solver_trace"]["events"]:
        kind = event["kind"]
        if kind == "fun-return":
            seen_fun.append(objectives[len(seen_fun)])
        elif kind == "jac-return":
            jac_index += 1
        elif kind in _TRUST_KINDS:
            parent = event["parent"]
            _require(type(parent) is dict and type(parent["nfev"]) is int
                     and parent["nfev"] == len(seen_fun) and jac_index >= 0, "TRF parent call chronology")
            batch = diagnostic["jacobians"][jac_index]
            center = observations[batch["center_id"]]
            _require(parent["x_hex"] == center["parameters_hex"], "TRF accepted center join")
            delta = _scalar(event, "Delta_hex")
            _require(delta > 0, "positive trust radius")
            if kind == "trust-step":
                n, m = event["n"], event["m"]
                _require(type(n) is int and n == 7 and type(m) is int and m == 6, "original trust dimensions")
                singular = _words(event["s_hex"], n, "augmented singular values")
                uf = _words(event["uf_hex"], n, "augmented projected residual")
                suf = _words(event["suf_hex"], n, "augmented projected gradient")
                _require(all(v >= 0 for v in singular) and singular == sorted(singular, reverse=True), "ordered augmented spectrum")
                _require(_hex([a*b for a, b in zip(singular, uf)]) == event["suf_hex"], "projected gradient words")
                vectors = [_words(row, n, "augmented V row") for row in event["V_hex"]]
                _require(len(vectors) == n, "square augmented V")
                for i in range(n):
                    for j in range(n):
                        dot = sum((Fraction(vectors[k][i])*Fraction(vectors[k][j]) for k in range(n)), Fraction())
                        _close(float(dot), float(i == j), 1., "augmented V orthogonality")
                full_rank = m >= n and singular[-1] > math.ulp(1.)*m*singular[0]
                _require(type(event["full_rank"]) is bool and event["full_rank"] is full_rank, "actual dimension-dependent rank branch")
                d = _words(parent["d_hex"], n, "TRF diagonal scaling")
                diag = _words(parent["diag_h_hex"], n, "TRF bound diagonal")
                _require(all(v > 0 for v in d) and all(v >= 0 for v in diag), "TRF diagonal domains")
                matrix = batch["matrix"]
                residual = _q(center["scaled_residual"])
                max_gram = 0.
                gram_pairs: list[tuple[float, float]] = []
                for i in range(n):
                    for j in range(n):
                        actual = sum((Fraction(vectors[i][k])*Fraction(singular[k])**2*Fraction(vectors[j][k])
                                      for k in range(n)), Fraction())
                        expected = Fraction(d[i])*Fraction(d[j])*sum(
                            (Fraction(row[i])*Fraction(row[j]) for row in matrix), Fraction())
                        if i == j:
                            expected += Fraction(diag[i])
                        gram_pairs.append((float(actual), float(expected)))
                        max_gram = max(max_gram, abs(float(expected)))
                for actual, expected in gram_pairs:
                    _close(actual, expected, max_gram, "augmented Gram reconstruction")
                gradient = [Fraction(d[j])*sum((Fraction(row[j])*r for row, r in zip(matrix, residual)), Fraction())
                            for j in range(n)]
                reconstructed = [sum((Fraction(v)*Fraction(g) for v, g in zip(row, suf)), Fraction()) for row in vectors]
                scale = _norm(gradient)
                _require(_norm([a-b for a, b in zip(reconstructed, gradient)]) <= 1e-10*max(1., scale), "augmented gradient reconstruction")
                returned = event["returned"]
                alpha = _scalar(returned, "alpha_hex")
                step = _words(returned["p_hex"], n, "returned trust step")
                iterations = returned["n_iter"]
                _require(type(iterations) is int and 0 <= iterations <= 10, "trust solver iteration count")
                # Preserve the source's three separate binary64 operations:
                # square, add alpha, then divide. A rational s*s+alpha can
                # conceal cancellation to zero in the actual rounded helper.
                denominator_words = [float(float(v*v)+alpha) for v in singular]
                denominators = [Fraction(v) for v in denominator_words]
                raw_norm: float | None = None
                factor: float | None = None
                unavailable: str | None = None
                if any(v == 0 for v in denominators):
                    unavailable = "zero signed regularized denominator"
                else:
                    coefficients = [Fraction(float(v/den)) for v, den in zip(suf, denominator_words)]
                    raw = [-sum((Fraction(v)*c for v, c in zip(row, coefficients)), Fraction()) for row in vectors]
                    raw_norm = _norm(raw)
                    if iterations == 0:
                        _require(full_rank and alpha == 0 and raw_norm <= delta, "genuine interior Gauss-Newton branch")
                        factor = 1.
                    elif raw_norm == 0:
                        unavailable = "zero reconstructed step before radial normalization"
                    else:
                        factor = delta/raw_norm
                    if factor is not None:
                        expected_step = [float(v)*factor for v in raw]
                        _require(math.dist(step, expected_step) <= 1e-10*max(1., math.hypot(*step), delta), "returned radial normalization")
                gn_norm = None
                if all(v > 0 for v in singular):
                    gn_coefficients = [Fraction(float(u/s)) for u, s in zip(uf, singular)]
                    gn = [-sum((Fraction(v)*c for v, c in zip(row, gn_coefficients)), Fraction()) for row in vectors]
                    gn_norm = _norm(gn)
                reports.append({"event_index": event["index"], "kind": kind, "nfev": parent["nfev"],
                    "m": m, "n": n, "full_rank_branch": full_rank,
                    "augmented_spectrum_full_rank": singular[-1] > math.ulp(1.)*(m+n)*singular[0],
                    "augmented_unregularized_step_norm": gn_norm,
                    "augmented_unregularized_inside_radius": None if gn_norm is None else gn_norm <= delta,
                    "regularized_step_norm_before_normalization": raw_norm,
                    "normalization_factor": factor, "returned_step_norm": math.hypot(*step),
                    "radius": delta, "alpha": alpha, "n_iter": iterations,
                    "alpha_nonnegative": alpha >= 0,
                    "regularized_system_positive_definite": all(v > 0 for v in denominators),
                    "step_reconstruction_unavailable_reason": unavailable,
                    "reconstruction_policy": "binary64 square/add/divide; exact Fraction dot; norm/return tolerance 1e-10",
                    "scope": "algebra from saved augmented factors; no alternative trial evaluated"})
            else:
                _require(event["Delta_source"] == "parent-trf"
                         and event["prediction_identity"] == "scipy-trf-bound-scaled-quadratic-not-plain-jacobian",
                         "unmodified trust-radius input identity")
                actual = _scalar(event, "actual_reduction_hex")
                predicted = _scalar(event, "predicted_reduction_hex")
                step_norm = _scalar(event, "step_norm_hex")
                bound_hit = event["bound_hit"]
                _require(type(bound_hit) is bool and step_norm >= 0 and seen_fun, "trust-update operands")
                trial = seen_fun[-1]
                _require(parent["x_new_hex"] == trial["parameters_hex"], "trust-update actual trial join")
                ratio = actual/predicted if predicted > 0 else (1. if predicted == actual == 0 else 0.)
                new_radius = .25*step_norm if ratio < .25 else (2.*delta if ratio > .75 and bound_hit else delta)
                _require(_scalar(event["returned"], "ratio_hex").hex() == float(ratio).hex()
                         and _scalar(event["returned"], "Delta_new_hex").hex() == new_radius.hex()
                         and _scalar(event, "local_Delta_hex").hex() == new_radius.hex(), "independent trust-radius arithmetic")
                base_cost, trial_cost = _cost(_q(center["scaled_residual"])), _cost(_q(trial["scaled_residual"]))
                exact_actual = base_cost-trial_cost
                _close(actual, float(exact_actual), max(float(base_cost), float(trial_cost)), "trust-update cost reduction")
                reports.append({"event_index": event["index"], "kind": kind, "row_id": trial["id"],
                    "nfev": parent["nfev"], "scipy_actual_reduction": actual,
                    "exact_rounded_residual_cost_reduction": float(exact_actual),
                    "scipy_bound_scaled_predicted_reduction": predicted,
                    "scipy_bound_scaled_quality_ratio": ratio, "old_radius": delta,
                    "new_radius": new_radius, "bound_hit": bound_hit})
    if reports:
        expected = len(objectives)-1
        _require(sum(r["kind"] == "trust-step" for r in reports) == expected
                 and sum(r["kind"] == "trust-update" for r in reports) == expected, "complete trust profile counts")
    return reports


def analyze(diagnostic: dict[str, Any]) -> dict[str, Any]:
    """Analyze a complete artificial trace without rerunning any scientific work."""
    _require(diagnostic["status"] == "completed" and diagnostic["first_error"] is None, "complete diagnostic required")
    observations = _joined_observations(diagnostic)
    derivative_checks = _jacobians(diagnostic, observations)
    fun_events, accepted = _events(diagnostic, observations)
    trust_checks = _trust_checks(diagnostic, observations)
    reports: list[dict[str, Any]] = []
    batches = diagnostic["jacobians"]
    for obs in observations:
        if obs["role"] != "objective":
            continue
        point = _q(obs["parameters"])
        report: dict[str, Any] = {"row_id": obs["id"], "event_index": fun_events[obs["id"]],
            "disposition": "witnessed-accepted" if obs["id"] in accepted else "not-retained-in-complete-solver-trace",
            "acceptance_witnesses": accepted.get(obs["id"], []),
            "position_m": math.hypot(*obs["residual_si"][:3]), "velocity_m_s": math.hypot(*obs["residual_si"][3:])}
        prediction = obs["prediction"]
        if prediction is None:
            _require(not any(b["probe_ids"][-1] < obs["id"] for b in batches), "missing available frozen prediction")
            report["model"] = None
        else:
            batch = batches[prediction["jacobian_id"]]
            center = observations[batch["center_id"]]
            _require(prediction["center_id"] == center["id"] and batch["probe_ids"][-1] < obs["id"], "prediction precedes actual objective")
            available = [b for b in batches if b["probe_ids"][-1] < obs["id"]]
            _require(available and available[-1]["id"] == batch["id"], "latest completed frozen Jacobian")
            delta = [a-b for a, b in zip(point, _q(center["parameters"]))]
            response = [sum((Fraction(a)*b for a, b in zip(row, delta)), Fraction()) for row in batch["matrix"]]
            base = _q(center["scaled_residual"])
            predicted = [a+b for a, b in zip(base, response)]
            actual = _q(obs["scaled_residual"])
            reduction = _cost(base)-_cost(predicted)
            actual_reduction = _cost(base)-_cost(actual)
            _require(prediction["actual_delta_hex"] == _hex([float(v) for v in delta])
                     and _hex(prediction["response_scaled"]) == _hex([float(v) for v in response])
                     and _hex(prediction["predicted_scaled"]) == _hex([float(v) for v in predicted])
                     and float(prediction["predicted_reduction"]).hex() == float(reduction).hex(), "independent frozen prediction")
            error = [a-p for a, p in zip(actual, predicted)]
            response_norm = _norm(response)
            report["model"] = {"jacobian_id": batch["id"], "center_id": center["id"],
                "step_scaled_norm": _norm([v/Fraction(s) for v, s in zip(delta, _XSCALES)]),
                "predicted_reduction": float(reduction), "predicted_reduction_fraction": str(reduction),
                "actual_reduction": float(actual_reduction), "actual_reduction_fraction": str(actual_reduction),
                "quality_ratio": None if reduction <= 0 else float(actual_reduction/reduction),
                "linearization_error_scaled_norm": _norm(error),
                "error_over_predicted_response": None if response_norm == 0 else _norm(error)/response_norm}
        reports.append(report)
    raw = diagnostic["optimizer"]
    selected = diagnostic["selected_observation"]
    _require(selected is not None and selected["parameters_hex"] == raw["x_hex"]
             and selected["id"] in accepted, "selected actual returned objective")
    position, velocity = math.hypot(*selected["residual_si"][:3]), math.hypot(*selected["residual_si"][3:])
    models = [r["model"] for r in reports if r["model"] is not None]
    return {"schema": "ariadna-e29-artificial-saved-trace-audit-v1", "trace_checks_passed": True,
            "scope": "saved rounded-word chronology and local model diagnostics only",
            "objective_diagnostics": reports, "derivative_diagnostics": derivative_checks,
            "trust_diagnostics": trust_checks,
            "trust_profile_complete": bool(trust_checks),
            "budget_exhausted": raw["status"] == 0 and raw["nfev"] == 18,
            "strict_benchmark_closure": position <= .1 and velocity <= 1e-5,
            "nonpositive_prediction_rows": [r["row_id"] for r in reports if r["model"] is not None and r["model"]["predicted_reduction"] <= 0],
            "nonpositive_actual_reduction_rows": [r["row_id"] for r in reports if r["model"] is not None and r["model"]["actual_reduction"] <= 0],
            "ratio_below_quarter_rows": [r["row_id"] for r in reports if r["model"] is not None and r["model"]["quality_ratio"] is not None and r["model"]["quality_ratio"] < .25],
            "largest_linearization_error_scaled_norm": max((m["linearization_error_scaled_norm"] for m in models), default=0.),
            "additional_calls_outcome": "not inferred", "true_derivative_accuracy": "not established",
            "scientific_acceptance": False}

"""Artificial E24 collection boundary; no real native or SPICE work."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import subprocess
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_central_trial_native as trial
from space_nav import research_sensitivity as sensitivity
from space_nav.research_sensitivity_native import expected_settings


def _case() -> tuple[dict[str, Any], dict[str, Any]]:
    x0 = [0.25, -0.125, 0.5, 0.5, -0.25, 0.25]
    h = [2.0**-10] * 6
    residual = [100.0, 200.0, 300.0, 0.1, 0.2, 0.3]
    baseline = {
        "parameters_hex": sensitivity.words(x0),
        "controls_hex": sensitivity.words(sensitivity.controls(x0, 100.0)),
        "final_state_si": residual, "residual_si": residual,
        "scaled_residual": [a / b for a, b in zip(residual, sensitivity.SCALES)],
        "final_mass_kg": 150.0,
    }
    inputs = {
        "schema": "ariadna-e22-input-v1",
        "model": {"x0_hex": sensitivity.words(x0), "h_hex": sensitivity.words(h),
                  "u16_hex": h[1].hex(),
                  "B_hex": [sensitivity.words([float(i == j) for j in range(6)]) for i in range(6)]},
        "maximum_burn_s": 100.0, "flight_time_s": 1000.0,
        "initial_mass_kg": 200.0, "dry_mass_kg": 100.0, "mass_rate_kg_s": 1.0,
        "target_state_si": [0.0] * 6,
        "nominal_baseline": {k: v for k, v in baseline.items() if k not in {"parameters_hex", "controls_hex"}},
        "historical_nominal": [],
        "context": {"origin": "SSB", "orientation": "J2000", "time_scale": "TDB seconds since J2000"},
        "settings": expected_settings(), "provenance": {"manufactured": True},
    }
    response = {"schema": "ariadna-e23-input-v1", "context": inputs["context"],
                "x0_hex": sensitivity.words(x0), "baseline": baseline,
                "provenance": {"manufactured-response": True}}
    bundle = {"schema": "ariadna-e24-input-v1", "inputs": inputs, "response": response,
              "observed_controls_hex": [deepcopy(baseline["controls_hex"]) for _ in range(159)],
              "e23_provenance": {"manufactured-e23": True}}
    x = list(x0)
    x[0] += h[0] / 8
    proposal = {"schema": "ariadna-e24-proposal-v1", "status": "ready", "first_error": None,
                "candidate": {"parameters_hex": sensitivity.words(x),
                              "controls_hex": sensitivity.words(sensitivity.controls(x, 100.0))},
                "model": {"x0_hex": sensitivity.words(x0)}, "context": deepcopy(inputs["context"]),
                "provenance": {"response": response["provenance"], "e23": bundle["e23_provenance"]}}
    return bundle, proposal


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def _factory(
    bundle: dict[str, Any], clock: _Clock, calls: list[Any], *, fail: str = "",
) -> trial.Factory:
    def prepare(inputs: dict[str, Any], deadline_s: float) -> tuple[trial.Evaluator, trial.Finalizer]:
        calls.append(("prepare", deadline_s))
        assert inputs is bundle["inputs"]
        if fail == "preparation-timeout":
            clock.now += 60
        if fail == "preparation":
            raise ValueError("manufactured preparation failure")

        def evaluate(row: dict[str, Any], deadline: float) -> None:
            calls.append(("evaluate", row["index"], row["profile"], deadline))
            row.update(control_attempts=1, attempted_arcs=3, completed_arcs=3)
            if fail == "native" and row["index"] == 1:
                row.update(attempted_arcs=2, completed_arcs=1,
                           boundary_masses_kg=[200.0, 187.5], boundary_states_si=[[0.0] * 6])
                raise RuntimeError("manufactured native failure")
            baseline = bundle["response"]["baseline"]
            final = list(baseline["final_state_si"])
            if row["index"] == 1:
                final = [0.9 * value for value in final]
            if fail == "first-baseline" and row["index"] == 0:
                final[0] += 1e-8
            if fail == "replay" and row["index"] == 2:
                final[0] += 11
            controls = sensitivity.decode(row["controls_hex"])
            departure = 200.0 - controls[2]
            mass = 200.0 - controls[2] - controls[5]
            row.update(outcome="completed", reason=None, final_state_si=final,
                       residual_si=final,
                       scaled_residual=[a / b for a, b in zip(final, sensitivity.SCALES)],
                       final_mass_kg=mass, boundary_masses_kg=[200.0, departure, departure, mass],
                       settings=deepcopy(inputs["settings"]["nominal"]))
            if fail == "collection-timeout":
                clock.now += 120
            if fail == "last-late" and row["index"] == 2:
                clock.now += 120
            if fail == "mass":
                row["boundary_masses_kg"][1] -= 0.1
            if fail == "coast-mass":
                row["boundary_masses_kg"][2] -= 1e-9
            if fail == "settings":
                row["settings"] = {"wrong": True}
            if fail == "profile":
                row["profile"] = "tighter"
            if fail == "controls":
                row["controls_hex"][0] = 0.0.hex()
            if fail == "counter":
                row["attempted_arcs"] = 4
            if fail == "inputs":
                inputs["flight_time_s"] += 1

        def finalizer(deadline: float) -> None:
            calls.append(("finalize", deadline))
            if fail == "finalizer":
                raise ValueError("manufactured final resource failure")
            if fail == "finalizer-timeout":
                clock.now += 120

        return evaluate, finalizer
    return prepare


def _collect(monkeypatch: pytest.MonkeyPatch, *, fail: str = "", **kwargs: Any) -> tuple[dict[str, Any], list[Any]]:
    bundle, proposal = _case()
    clock, calls = _Clock(), []
    monkeypatch.setattr(trial, "time", SimpleNamespace(monotonic=clock))
    result = trial.collect(bundle, proposal, factory=_factory(bundle, clock, calls, fail=fail),
                           deadline_s=280, **kwargs)
    return result, calls


def test_full_three_rows_nine_arcs_use_one_nominal_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    result, calls = _collect(monkeypatch)
    assert result["status"] == "completed" and result["first_error"] is None
    assert [row["role"] for row in result["rows"]] == ["baseline-first", "candidate", "baseline-last"]
    assert result["objective_evaluations"] == result["control_attempts"] == 3
    assert result["attempted_arcs"] == result["completed_arcs"] == 9
    assert calls == [("prepare", 160), ("evaluate", 0, "nominal", 220),
                     ("evaluate", 1, "nominal", 220), ("evaluate", 2, "nominal", 220),
                     ("finalize", 220)]
    assert result["final_resources_verified"] is True
    assert all(value == {"position_m": 0.0, "velocity_m_s": 0.0, "mass_kg": 0.0}
               for value in result["baseline_comparisons"].values())
    bundle, proposal = _case()
    def pin(value: Any) -> str:
        return hashlib.sha256((json.dumps(value, sort_keys=True, allow_nan=False) + "\n").encode()).hexdigest()
    assert result["proposal_sha256"] == pin(proposal)
    assert result["inputs_sha256"] == pin(bundle)
    assert result["started_monotonic_s"] == result["finished_monotonic_s"] == 100


def test_first_baseline_mismatch_stops_at_one_objective_three_arcs(monkeypatch: pytest.MonkeyPatch) -> None:
    result, calls = _collect(monkeypatch, fail="first-baseline")
    assert result["status"] == "partial-failed"
    assert "word-comparable" in result["first_error"]
    assert result["objective_evaluations"] == 1 and result["attempted_arcs"] == 3
    assert not any(call[0] == "finalize" for call in calls)


def test_native_failure_preserves_partial_states_masses_and_actual_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    result, calls = _collect(monkeypatch, fail="native")
    assert result["objective_evaluations"] == 2
    assert result["attempted_arcs"] == 5 and result["completed_arcs"] == 4
    assert result["rows"][1]["boundary_masses_kg"] == [200.0, 187.5]
    assert result["rows"][1]["boundary_states_si"] == [[0.0] * 6]
    assert "manufactured native failure" in result["first_error"]
    assert len(calls) == 3


@pytest.mark.parametrize("fail", ["mass", "coast-mass", "settings", "profile", "controls", "counter", "inputs"])
def test_evidence_failure_stops_first_row(monkeypatch: pytest.MonkeyPatch, fail: str) -> None:
    result, calls = _collect(monkeypatch, fail=fail)
    assert result["status"] == "partial-failed" and result["first_error"]
    assert result["objective_evaluations"] == 1
    assert len(calls) == 2
    if fail == "counter":
        assert result["attempted_arcs"] is None and result["completed_arcs"] == 3


@pytest.mark.parametrize("fail,count", [("preparation", 0), ("preparation-timeout", 0),
                                         ("collection-timeout", 1), ("last-late", 3),
                                         ("finalizer-timeout", 3)])
def test_shared_deadlines_retain_late_returns_and_never_retry(
    monkeypatch: pytest.MonkeyPatch, fail: str, count: int,
) -> None:
    result, _ = _collect(monkeypatch, fail=fail)
    assert result["first_error"] and result["objective_evaluations"] == count
    assert result["final_resources_verified"] is False
    assert result["finished_monotonic_s"] >= result["started_monotonic_s"]
    if count:
        assert result["collection_finished_monotonic_s"] == result["finished_monotonic_s"]


def test_final_resource_failure_retains_all_rows_without_success(monkeypatch: pytest.MonkeyPatch) -> None:
    result, calls = _collect(monkeypatch, fail="finalizer")
    assert result["status"] == "partial-failed" and result["final_resources_verified"] is False
    assert result["objective_evaluations"] == 3 and result["attempted_arcs"] == 9
    assert calls[-1][0] == "finalize"
    assert "manufactured final resource failure" in result["first_error"]


def test_last_baseline_replay_failure_retains_all_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    result, calls = _collect(monkeypatch, fail="replay")
    assert "replay tolerance exceeded" in result["first_error"]
    assert result["objective_evaluations"] == 3
    assert not any(call[0] == "finalize" for call in calls)


@pytest.mark.parametrize("limits", [{"preparation_limit_s": 60.1}, {"collection_limit_s": 120.1},
                                    {"preparation_limit_s": 0}, {"collection_limit_s": float("nan")}])
def test_caps_cannot_be_extended(monkeypatch: pytest.MonkeyPatch, limits: dict[str, float]) -> None:
    result, calls = _collect(monkeypatch, **limits)
    assert result["status"] == "preflight-refused" and result["first_error"]
    assert calls == []


@pytest.mark.parametrize("change", ["status", "duplicate", "mapping", "context", "saved", "observed-count"])
def test_invalid_frozen_input_never_prepares_native(monkeypatch: pytest.MonkeyPatch, change: str) -> None:
    bundle, proposal = _case()
    if change == "status":
        proposal["status"] = "refused"
    elif change == "duplicate":
        bundle["observed_controls_hex"][10] = proposal["candidate"]["controls_hex"]
    elif change == "mapping":
        proposal["candidate"]["controls_hex"][0] = 0.0.hex()
    elif change == "context":
        proposal["context"]["origin"] = "Earth"
    elif change == "saved":
        bundle["response"]["baseline"]["final_mass_kg"] += 1
    else:
        bundle["observed_controls_hex"].pop()
    monkeypatch.setattr(trial, "time", SimpleNamespace(monotonic=lambda: 100.0))
    result = trial.collect(bundle, proposal, factory=lambda *_: pytest.fail("must refuse"), deadline_s=280)
    assert result["status"] == "preflight-refused" and result["objective_evaluations"] == 0


def test_expired_deadline_stops_before_admission(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(trial, "time", SimpleNamespace(monotonic=lambda: 100.0))
    result = trial.collect({}, {}, factory=lambda *_: pytest.fail("expired"), deadline_s=99)
    assert result["rows"] == [] and "preparation deadline" in result["first_error"]


def test_cold_import_does_not_load_native_or_spice() -> None:
    code = "import sys; import space_nav.research_central_trial_native; assert 'space_nav.research_sensitivity_native' not in sys.modules; assert not any(n.startswith(('tudatpy','spiceypy')) for n in sys.modules)"
    result = subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True,
                            text=True, timeout=10)
    assert result.returncode == 0, result.stderr


def test_known_generation_method_keeps_full_physical_path_and_pins_identity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    legacy, _ = _collect(monkeypatch)
    bundle, proposal = _case()
    method = "central-slsqp-interior-two-block-v1"
    bundle["generation_method"] = proposal["generation_method"] = method
    clock, calls = _Clock(), []
    monkeypatch.setattr(trial, "time", SimpleNamespace(monotonic=clock))
    result = trial.collect(bundle, proposal, factory=_factory(bundle, clock, calls), deadline_s=280)
    assert result["status"] == "completed" and result["first_error"] is None
    assert result["objective_evaluations"] == 3
    assert result["attempted_arcs"] == result["completed_arcs"] == 9
    assert result["final_resources_verified"] is True
    assert result["proposal"]["generation_method"] == method
    assert result["inputs_sha256"] != legacy["inputs_sha256"]
    assert result["proposal_sha256"] != legacy["proposal_sha256"]
    assert result["plan"] == legacy["plan"] and result["rows"] == legacy["rows"]
    # The new identity alone changes the raw result; legacy output stays intact.
    normalized = deepcopy(result)
    normalized["proposal"].pop("generation_method")
    for key in ("inputs_sha256", "proposal_sha256"):
        normalized[key] = legacy[key]
    assert json.dumps(normalized, sort_keys=True, allow_nan=False) == json.dumps(
        legacy, sort_keys=True, allow_nan=False)
    assert calls == [("prepare", 160), ("evaluate", 0, "nominal", 220),
                     ("evaluate", 1, "nominal", 220), ("evaluate", 2, "nominal", 220),
                     ("finalize", 220)]


@pytest.mark.parametrize("bundle_method,proposal_method", [
    ({}, {"generation_method": "central-slsqp-interior-two-block-v1"}),
    ({"generation_method": "central-slsqp-interior-two-block-v1"}, {}),
    ({"generation_method": None}, {"generation_method": None}),
    ({"generation_method": "unknown"}, {"generation_method": "unknown"}),
    ({"generation_method": "central-slsqp-interior-two-block-v1"}, {"generation_method": None}),
    ({"generation_method": "central-slsqp-interior-two-block-v1"}, {"generation_method": "unknown"}),
    ({"generation_method": None}, {}),
    ({}, {"generation_method": None}),
    ({"generation_method": "central-slsqp-interior-two-block-v1"}, {"generation_method": True}),
])
def test_generation_method_identity_refuses_before_factory(
    monkeypatch: pytest.MonkeyPatch, bundle_method: dict[str, Any], proposal_method: dict[str, Any],
) -> None:
    bundle, proposal = _case()
    bundle.update(bundle_method)
    proposal.update(proposal_method)
    monkeypatch.setattr(trial, "time", SimpleNamespace(monotonic=lambda: 100.0))
    result = trial.collect(bundle, proposal, factory=lambda *_: pytest.fail("must refuse"), deadline_s=280)
    assert result["status"] == "preflight-refused" and result["objective_evaluations"] == 0
    assert "generation_method" in result["first_error"]
    assert result["rows"] == [] and result["attempted_arcs"] == 0


def test_generation_method_does_not_allow_other_extra_bundle_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bundle, proposal = _case()
    bundle["generation_method"] = proposal["generation_method"] = "central-slsqp-interior-two-block-v1"
    bundle["generation_override"] = "unrecognized"
    monkeypatch.setattr(trial, "time", SimpleNamespace(monotonic=lambda: 100.0))
    result = trial.collect(bundle, proposal, factory=lambda *_: pytest.fail("must refuse"), deadline_s=280)
    assert result["status"] == "preflight-refused" and "input schema differs" in result["first_error"]

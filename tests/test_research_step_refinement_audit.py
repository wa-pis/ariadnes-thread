"""Independent step-only recipes, native-Time evidence and actual saved-domain joins."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from typing import Any
import zipfile

import pytest

from space_nav import research_precision_audit as independent

REPO = Path(__file__).resolve().parents[1]
EXP = REPO / "docs/adr/experiments"
T1, T2 = independent._TIDS[1:]


def _reference(path: Path) -> dict[str, str]:
    return {"path": str(path), "sha256": sha256(path.read_bytes()).hexdigest()}


def _trace_case() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    controls = [0., 0., 1., 0., 0., 1.]
    plan = {"controls_hex": [v.hex() for v in controls]}
    inputs = {"context": {"candidate": {"departure_epoch_tdb_s": 0., "arrival_epoch_tdb_s": 10.}}}
    epochs = [0., 1., 9., 10.]
    arcs = []
    for i, name in enumerate(independent._ARCS):
        intervals = [.5, .5] if i != 1 else [8.]
        arcs.append({"arc": name, "initial_epoch_tdb_s_hex": epochs[i].hex(),
            "terminal_epoch_tdb_s_hex": epochs[i+1].hex(), "save_frequency_in_steps": 1,
            "intervals_s_hex": [v.hex() for v in intervals], "interval_count": len(intervals),
            "minimum_interval_s_hex": min(intervals).hex(), "maximum_interval_s_hex": max(intervals).hex(),
            "native_start_error_s_hex": 0.0.hex(), "native_final_error_s_hex": 0.0.hex(),
            "native_span_s_hex": (epochs[i+1]-epochs[i]).hex()})
    return {"accepted_step_trace": {"schema": "ariadna-native-accepted-step-trace-v1", "arcs": arcs}}, inputs, plan


def _baseline_case() -> tuple[dict[str, Any], dict[str, Any]]:
    """Only stdlib saved-data admission, never an evaluator or native query."""
    with zipfile.ZipFile(EXP / "0407-fixed-origin-precision-evidence.zip") as archive:
        data = json.loads(archive.read("run/science/input.json"))
        result = json.loads(archive.read("run/science/result.json"))
        rows = [json.loads(archive.read("run/science/" + ref["path"]))["payload"]["row"]
                for ref in result["rows"]]
    q = deepcopy(data["qualification"])
    q.update(method=independent._STEP_METHOD, qualified_profile_ids=[independent._STEP_ID],
             step_refinement_qualified=True,
             baseline_qualification=_reference(EXP / "0406-fixed-origin-qualification-02.json"),
             baseline_qualified_runtime_source_sha256=deepcopy(q["runtime_source_sha256"]))
    q["native_qualification"] = {"qualified_profile_ids": [independent._STEP_ID],
                                 "p3_qualified": False, "step_refinement_qualified": True}
    data["request"].update(method=independent._STEP_METHOD,
        baseline_source=_reference(EXP / "0407-fixed-origin-precision-evidence.zip"),
        baseline_outcome=_reference(EXP / "0407-fixed-origin-precision-outcome.json"))
    data["qualification"] = q
    data["baseline_rows"] = {T1: rows[2:4], T2: rows[4:6]}
    data["baseline_source_refs"] = {T1: result["rows"][2:4], T2: result["rows"][4:6]}
    return data, q


def test_step_recipe_is_literal_t2_tolerances_with_half_steps() -> None:
    before = independent._settings(2)
    after = independent._step_settings()
    for arc, old in before.items():
        assert after[arc] == {**old, "initial_step_s": old["initial_step_s"] / 2,
                             "maximum_step_s": old["maximum_step_s"] / 2}
        assert after[arc]["relative_tolerance"] == 1e-14
        assert after[arc]["absolute_tolerances_si"] == [1e-6] * 3 + [1e-9] * 3 + [1e-12]
    assert after != independent._settings(3)


def test_independent_trace_accepts_all_three_native_coverage_records() -> None:
    row, inputs, plan = _trace_case()
    independent._step_trace(row, inputs, plan, complete=True)
    row["accepted_step_trace"]["arcs"] = []
    independent._step_trace(row, inputs, plan, complete=False)
    with pytest.raises(independent.PrecisionAuditError, match="arc count"):
        independent._step_trace(row, inputs, plan, complete=True)


@pytest.mark.parametrize("field,value", [
    ("arc", "coast"), ("save_frequency_in_steps", True), ("save_frequency_in_steps", 2),
    ("initial_epoch_tdb_s_hex", 1.0.hex()), ("terminal_epoch_tdb_s_hex", 3.0.hex()),
    ("native_start_error_s_hex", 1e-5.hex()), ("native_final_error_s_hex", 1e-5.hex()),
    ("native_span_s_hex", 2.0.hex()), ("intervals_s_hex", []),
    ("intervals_s_hex", [0.0.hex(), 0.5.hex()]),
    ("intervals_s_hex", [1.0.hex(), 0.5.hex()]), ("interval_count", True),
    ("interval_count", 3), ("minimum_interval_s_hex", 0.25.hex()),
    ("maximum_interval_s_hex", 0.75.hex()),
])
def test_independent_trace_refuses_tampered_provenance_progress_and_ceiling(field: str, value: Any) -> None:
    row, inputs, plan = _trace_case()
    row["accepted_step_trace"]["arcs"][0][field] = value
    with pytest.raises(independent.PrecisionAuditError):
        independent._step_trace(row, inputs, plan, complete=True)


def test_independent_trace_does_not_require_exact_sum_of_rounded_interval_words() -> None:
    row, inputs, plan = _trace_case()
    arc = row["accepted_step_trace"]["arcs"][0]
    intervals = [.1] * 10
    arc.update(intervals_s_hex=[v.hex() for v in intervals], interval_count=10,
               minimum_interval_s_hex=.1.hex(), maximum_interval_s_hex=.1.hex())
    independent._step_trace(row, inputs, plan, complete=True)


def test_actual_authenticated_0407_baseline_is_importable_without_science() -> None:
    data, qualification = _baseline_case()
    independent._step_anchors(data, qualification)


@pytest.mark.parametrize("fault", ["source", "outcome", "profile", "row", "reference", "engineering", "prior"])
def test_actual_saved_domain_refuses_wrong_baseline_binding(fault: str) -> None:
    data, qualification = _baseline_case()
    if fault == "source":
        data["request"]["baseline_source"]["sha256"] = "0" * 64
    elif fault == "outcome":
        data["request"]["baseline_outcome"]["sha256"] = "0" * 64
    elif fault == "profile":
        qualification["step_refinement_qualified"] = False
    elif fault == "row":
        data["baseline_rows"][T1][0]["settings"]["coast"]["relative_tolerance"] = 1e-15
    elif fault == "reference":
        data["baseline_source_refs"][T1].reverse()
    elif fault == "engineering":
        qualification["engineering_source_sha256"] = {}
    else:
        qualification["prior_qualification"]["sha256"] = "0" * 64
    with pytest.raises(independent.PrecisionAuditError):
        independent._step_anchors(data, qualification)


@pytest.mark.parametrize("completed,attempted,count,accepted", [
    (0, 0, 0, True), (0, 1, 1, True), (1, 2, 1, True), (1, 2, 2, True),
    (1, 2, 0, False), (0, 1, 2, False), (2, 1, 2, False),
])
def test_partial_trace_preserves_known_native_progress(
    completed: int, attempted: int, count: int, accepted: bool,
) -> None:
    row, inputs, plan = _trace_case()
    row.update(completed_arcs=completed, attempted_arcs=attempted)
    row["accepted_step_trace"]["arcs"] = row["accepted_step_trace"]["arcs"][:count]
    if accepted:
        independent._step_trace(row, inputs, plan, complete=False)
    else:
        with pytest.raises(independent.PrecisionAuditError, match="prefix"):
            independent._step_trace(row, inputs, plan, complete=False)



def test_saved_diagnostics_use_the_delivered_target_and_known_norms() -> None:
    row, _, _ = _trace_case()
    row.update(final_state_si=[13., 24., 30., 10., 20., 32.],
               residual_si=[999.] * 6)
    result = independent._step_diagnostics({0: row}, [10., 20., 30., 10., 20., 30.])
    assert result["delivered_target_misses"] == [{"profile_id": independent._STEP_ID,
        "repeat_index": 0, "target_source": "plan.target_state_si", "position_m": 5.,
        "velocity_m_s": 2., "position_squared_fraction": "25", "velocity_squared_fraction": "4"}]
    assert all(arc["ceiling_attained"] is False for arc in result["step_cap_activity"][0]["arcs"])


def test_saved_cap_activity_distinguishes_attainment_without_changing_acceptance() -> None:
    row, _, _ = _trace_case()
    row["final_state_si"] = [0.] * 6
    first = row["accepted_step_trace"]["arcs"][0]
    first.update(intervals_s_hex=[.9375.hex(), .0625.hex()], interval_count=2,
                 minimum_interval_s_hex=.0625.hex(), maximum_interval_s_hex=.9375.hex())
    result = independent._step_diagnostics({0: row}, [0.] * 6)
    arcs = result["step_cap_activity"][0]["arcs"]
    assert arcs[0] == {"arc": "departure-burn", "maximum_step_s": .9375,
                       "observed_maximum_interval_s": .9375, "ceiling_attained": True}
    assert arcs[1]["ceiling_attained"] is False and arcs[2]["ceiling_attained"] is False
    assert result["delivered_target_misses"][0]["position_m"] == 0.
    assert not any(key in result for key in ("passed", "point_consistency_established", "model_adopted"))


def test_saved_diagnostics_preserve_partial_observation_absence() -> None:
    assert independent._step_diagnostics({}, [0.] * 6) == {
        "step_cap_activity": [], "delivered_target_misses": []}
    row, _, _ = _trace_case()
    row["final_state_si"] = [0.] * 6
    result = independent._step_diagnostics({0: row}, [0.] * 6)
    assert [value["repeat_index"] for value in result["step_cap_activity"]] == [0]
    assert [value["repeat_index"] for value in result["delivered_target_misses"]] == [0]

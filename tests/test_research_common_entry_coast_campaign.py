"""Cold common-entry comparison with artificial archive ancestry and evaluator."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any
import zipfile

import pytest

from test_research_precision_campaign import _put, _raw, _reference
from test_research_step_refinement_campaign import (
    METHOD as STEP_METHOD,
    T2,
    T3,
    _launch,
    artificial_request as step_request,
)

METHOD = "fixed-command-common-entry-coast-v1"


def _read(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_bytes())
    assert type(value) is dict
    return value


@pytest.fixture(scope="module")
def artificial_parent(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """Collect authentic cold synthetic T0–T3 receipts once, outside the checkout."""
    base = tmp_path_factory.mktemp("common-entry-history")
    request_path = step_request(base / "step", case="noncontraction")
    request = _read(request_path)
    output = base / "step-output"
    step_result = _launch(request_path, output)
    assert step_result.returncode == 0, (output / "stderr.log").read_text()
    result = _read(output / "result.json")
    audit = _read(output / "audit.json")
    assert result["termination"] == "noncontraction"
    assert audit["passed"] and audit["complete"]
    qpath = Path(request["qualification"]["path"])
    common_q = _read(qpath)
    members = {
        "run/science/" + str(path.relative_to(output)): path.read_bytes()
        for path in output.rglob("*")
        if path.is_file()
    }
    completion = _read(output / "completion.json")
    frozen = _read(output / "frozen-before.json")
    owner = {
        "passed": True,
        "child_exit_code": 0,
        "first_error": None,
        "completion_sha256": sha256(members["run/science/completion.json"]).hexdigest(),
        "pid": 1,
        "child_pid": completion["pid"],
        "head": frozen["head"],
        "checkout_unchanged": True,
        "request_unchanged": True,
        "request_sha256": sha256(request_path.read_bytes()).hexdigest(),
        "research_evaluation_limit": None,
        "research_wall_limit_s": None,
    }
    members["run/owner-completion.json"] = _raw(owner)
    members["run/process.json"] = _raw({
        "owner_pid": 1, "child_pid": completion["pid"], "process_group": completion["pid"],
    })
    members["run/checkout-before.json"] = members["run/science/frozen-before.json"]
    members["run/checkout-after.json"] = members["run/science/frozen-after.json"]
    members["qualification/0408-step-refinement-qualification.json"] = qpath.read_bytes()
    for name in common_q["runtime_source_sha256"]:
        members["runtime/" + Path(name).name] = Path(name).read_bytes()
    saved_review = {
        "passed": True,
        "first_error": None,
        "termination": "noncontraction",
        "canonical_repeats_exact": True,
        "accepted_step_traces_repeat_exact": True,
        "native_calls": 0,
        "spice_queries": 0,
        "integrations": 0,
        "scientific_imports": 0,
        "fresh_counters": result["counters"],
    }
    review_name = "verification/independent-saved-review.json"
    members[review_name] = _raw(saved_review)
    source = base / "0409-step-refinement-evidence.zip"
    manifest = {
        name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
        for name, raw in members.items()
    }
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as capsule:
        for name, raw in members.items():
            capsule.writestr(name, raw)
        capsule.writestr("manifest.json", _raw({
            "schema": "ariadna-0409-step-refinement-evidence-v1",
            "members": manifest,
        }))
    outcome = base / "0409-step-refinement-outcome.json"
    t3_summary = {
        "schema": "ariadna-0409-step-refinement-outcome-v1",
        "base_revision": frozen["head"],
        "request_sha256": owner["request_sha256"],
        "method": STEP_METHOD,
        "origin_mode": request["origin_mode"],
        "qualification": {**_reference(qpath), "path": "0408-step-refinement-qualification.json"},
        "evidence": {
            **_reference(source), "path": source.name, "bytes": source.stat().st_size,
            "members": len(members) + 1,
        },
        "process_passed": True,
        "primary_audit_passed": True,
        "independent_saved_row_review_passed": True,
        "independent_saved_review": {"archive_member": review_name, "sha256": manifest[review_name]["sha256"]},
        "contracting": False,
        "target_closure_established": False,
        **{key: result[key] for key in (
            "first_error", "checkout_unchanged", "final_resources_verified", "counters",
            "termination", "point_consistency_established", "repeats_exact", "scientific_acceptance",
            "model_adopted", "continuous_safety_verified", "records", "imported_work",
        )},
    }
    _put(outcome, t3_summary)
    common_q.update(
        method=METHOD,
        qualified_profile_ids=[T2, T3],
        common_entry_qualified=True,
        step_qualification=_reference(qpath),
        step_qualified_runtime_source_sha256=common_q["runtime_source_sha256"],
        native_qualification={
            "qualified_profile_ids": [T2, T3],
            "p3_qualified": False,
            "common_entry_qualified": True,
        },
    )
    common_q.pop("step_refinement_qualified", None)
    data = _read(output / "input.json")
    with zipfile.ZipFile(request["baseline_source"]["path"]) as archive:
        row = json.loads(archive.read("run/science/records/000000000009.json"))["payload"]["row"]
    coast = row["origin_ledger"]["arcs"][1]
    entry = {
        **{key: coast[key] for key in (
            "origin_name", "origin_position_m_hex", "initial_local_state_si_hex", "initial_epoch_tdb_s_hex",
        )},
        "scheduled_end_epoch_tdb_s_hex": row["boundary_epochs_tdb_s"][2].hex(),
    }
    base_row = {
        "local_end_si_hex": coast["terminal_local_state_si_hex"],
        "end_si_hex": [value.hex() for value in [*row["boundary_states_si"][2], row["boundary_masses_kg"][2]]],
        "environment_inventory": row["environment_inventory"],
        "check_coverage": row["check_coverage"],
    }
    common_request = {
        **{key: request[key] for key in (
            "origin_mode", "baseline_source", "baseline_outcome", "repository", "data_profile", "schema",
        )},
        "method": METHOD,
        "t3_source": _reference(source),
        "t3_outcome": _reference(outcome),
    }
    settings = {T2: row["settings"]["coast"], T3: _read(output / "plan.json")["settings"][T3]["coast"]}
    assert data["baseline_rows"][T2][0] == row
    return {
        "request": common_request, "qualification": common_q, "entry": entry, "base_row": base_row,
        "settings": settings, "source": source, "outcome": outcome,
    }


_FACTORY = """
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
import math
import sys
from typing import Any

qualification_only = True
ENTRY, BASE_ROW, SETTINGS, CASE = FIXTURE

class ArtificialTime:
    def __init__(self, value: float | Fraction) -> None:
        self.value = Fraction(value)
    def __eq__(self, right: object) -> bool:
        return isinstance(right, ArtificialTime) and self.value == right.value
    def __sub__(self, right: float | ArtificialTime) -> ArtificialTime:
        right_value = right.value if isinstance(right, ArtificialTime) else Fraction(right)
        return ArtificialTime(self.value - right_value)
    def to_float(self) -> float:
        return float(self.value)

def prepare_common_entry_coast(
    inputs: dict[str, Any], deadline_s: float, *, numerical_source_sha256: dict[str, str],
    engineering_source_sha256: dict[str, str], entry: dict[str, Any],
) -> tuple[Callable[[dict[str, Any], float], ArtificialTime], Callable[[float], None]]:
    assert deadline_s == sys.float_info.max
    assert len(numerical_source_sha256) == 3 and len(engineering_source_sha256) == 1
    assert not any(name.startswith(('tudatpy', 'spiceypy', 'scipy', 'numpy')) for name in sys.modules)
    assert entry == ENTRY
    print('common-entry prepare', file=sys.stderr, flush=True)
    if CASE == 'prepare-fail':
        raise RuntimeError('first artificial preparation failure')
    calls = 0

    def evaluate(row: dict[str, Any], deadline: float) -> ArtificialTime:
        nonlocal calls
        profile = list(SETTINGS)[calls]
        index = calls
        calls += 1
        assert row['profile'] == profile and deadline == deadline_s
        print('common-entry evaluate ' + profile, file=sys.stderr, flush=True)
        row['attempted_arcs'] = 1
        if (CASE, index) in (('first-fail', 0), ('second-fail', 1)):
            raise RuntimeError('first artificial coast failure')
        row.update(deepcopy(BASE_ROW))
        row.update(outcome='completed', actual_profile=profile, completed_arcs=1,
                   entry=deepcopy(entry), settings=deepcopy(SETTINGS[profile]), checked_state_count=5,
                   thrust_enabled=False)

        # A synthetic, independent endpoint: one component reaches either gate exactly.
        local = [float.fromhex(word) for word in row['local_end_si_hex']]
        if CASE in ('restart-drift', 'restart-in-gate'):
            local[0] += 15. if CASE == 'restart-drift' else 1.
        if index:
            local[0] += 11. if CASE == 'position-fails' else 10.
            local[4] = math.nextafter(.0001, math.inf) if CASE == 'velocity-fails' else .0001
        origin = [float.fromhex(word) for word in entry['origin_position_m_hex']]
        row['local_end_si_hex'] = [value.hex() for value in local]
        row['end_si_hex'] = [value.hex() for value in [
            *[coordinate + offset for coordinate, offset in zip(local[:3], origin)], *local[3:],
        ]]
        start = float.fromhex(entry['initial_epoch_tdb_s_hex'])
        scheduled_end = float.fromhex(entry['scheduled_end_epoch_tdb_s_hex'])
        # Equal projected labels still represent different native epochs in the first case.
        offset = 2.0**-54 if CASE == 'noncoeval' and index else 0.
        if CASE == 'archive-epoch-mismatch':
            offset = math.nextafter(scheduled_end, math.inf) - scheduled_end
        native_end = Fraction(scheduled_end) + Fraction(offset)
        span = float(native_end - Fraction(start))
        row['step_trace'] = {
            'arc': 'coast',
            'initial_epoch_tdb_s_hex': start.hex(),
            'terminal_epoch_tdb_s_hex': float(native_end).hex(),
            'intervals_s_hex': [span.hex()],
            'interval_count': 1,
            'minimum_interval_s_hex': span.hex(),
            'maximum_interval_s_hex': span.hex(),
            'native_start_error_s_hex': 0.0.hex(),
            'native_final_error_s_hex': offset.hex(),
            'native_span_s_hex': span.hex(),
            'save_frequency_in_steps': 1,
        }
        if CASE == 'origin-tamper':
            row['entry']['origin_position_m_hex'][0] = 0.0.hex()
        if CASE == 'entry-tamper':
            row['entry']['initial_local_state_si_hex'][-1] = 2000.0.hex()
        if CASE == 'epoch-tamper':
            row['entry']['initial_epoch_tdb_s_hex'] = 0.0.hex()
        if CASE == 'thrust-tamper':
            row['thrust_enabled'] = True
        if CASE == 'mass-tamper':
            row['end_si_hex'][-1] = row['local_end_si_hex'][-1] = 2000.0.hex()
        if CASE == 'trace-tamper':
            row['step_trace']['intervals_s_hex'][0] = (-1.).hex()
        if CASE == 'native-time-tamper':
            native_end += Fraction(2.0**-54)  # Deliberately keep the saved offset and float label unchanged.
        return ArtificialTime(native_end)

    def verify(deadline: float) -> None:
        assert deadline == deadline_s
        print('common-entry verify', file=sys.stderr, flush=True)
        if CASE == 'verify-fail':
            raise RuntimeError('first artificial final resource failure')

    return evaluate, verify
"""


def _request(tmp_path: Path, parent: dict[str, Any], case: str) -> Path:
    request = deepcopy(parent["request"])
    qualification = deepcopy(parent["qualification"])
    factory = tmp_path / "coast-evaluator.py"
    if case == "qualification":
        qualification["native_qualification"]["common_entry_qualified"] = False
    if case == "archive-tamper":
        outcome = _read(parent["outcome"])
        outcome["checkout_unchanged"] = False
        path = tmp_path / "tampered-outcome.json"
        _put(path, outcome)
        request["t3_outcome"] = _reference(path)
    qpath = tmp_path / "common-qualification.json"
    _put(qpath, qualification)
    fixture = (parent["entry"], parent["base_row"], parent["settings"], case)
    factory.write_text(_FACTORY.replace("FIXTURE", repr(fixture), 1))
    path = tmp_path / "request.json"
    _put(path, {**request, "qualification": _reference(qpath), "synthetic_factory": _reference(factory)})
    return path


def _cold(tmp_path: Path, parent: dict[str, Any], case: str) -> tuple[Path, dict[str, Any], str, int]:
    output = tmp_path / "out"
    process = _launch(_request(tmp_path, parent, case), output)
    return output, _read(output / "result.json"), (output / "stderr.log").read_text(), process.returncode


@pytest.mark.parametrize("case", ["gate-equality", "position-fails", "velocity-fails", "restart-drift",
                                  "restart-in-gate", "noncoeval", "archive-epoch-mismatch"])
def test_cold_common_entry_audits_two_coasts(
    tmp_path: Path, artificial_parent: dict[str, Any], case: str,
) -> None:
    output, result, log, exit_code = _cold(tmp_path, artificial_parent, case)
    assert exit_code == 0, (result, log)
    audit = _read(output / "audit.json")
    assert audit["passed"] and audit["complete"], audit
    assert result["status"] == "completed"
    assert result["termination"] == ("epoch-mismatch" if case == "noncoeval" else "coast-compared")
    assert result["counters"] == {
        "evaluations_attempted": 2, "control_attempts": 0, "attempted_arcs": 2, "completed_arcs": 2,
    }
    assert result["point_consistency_established"] is False
    assert all(result[key] is False for key in ("scientific_acceptance", "model_adopted", "continuous_safety_verified"))
    assert [line for line in log.splitlines() if line.startswith("common-entry evaluate")] == [
        "common-entry evaluate " + T2, "common-entry evaluate " + T3,
    ]
    rows = [_read(output / ref["path"])["payload"]["row"] for ref in result["rows"]]
    data = _read(output / "input.json")
    assert data["coast_entry"] == artificial_parent["entry"]
    assert rows[0]["entry"] == rows[1]["entry"] == data["coast_entry"]
    assert len(result["decisions"]) == 1
    time = _read(output / result["decisions"][0]["path"])["payload"]["time"]
    assert time == {"equal": case != "noncoeval",
                    "delta_s_hex": (2.0**-54 if case == "noncoeval" else 0.).hex()}
    assert rows[0]["step_trace"]["terminal_epoch_tdb_s_hex"] == rows[1]["step_trace"]["terminal_epoch_tdb_s_hex"]
    assert audit["coeval"] is (case != "noncoeval")
    comparisons = audit["comparisons"]
    if case == "noncoeval":
        assert comparisons["common_entry"]["passed"] is None
        return
    common = comparisons["common_entry"]
    assert common["passed"] is (case not in ("position-fails", "velocity-fails"))
    assert common["position_delta_m"] == [11. if case == "position-fails" else 10., 0., 0.]
    expect_velocity = math.nextafter(.0001, math.inf) if case == "velocity-fails" else .0001
    assert common["velocity_delta_m_s"] == [0., expect_velocity, 0.]
    assert common["mass_delta_kg"] == 0.
    assert comparisons["archival_remainder"]["passed"] is None
    if case == "archive-epoch-mismatch":
        assert not audit["archive_epoch_matches"] and audit["restart_words_match"] is None
        assert comparisons["restart"]["passed"] is None
    else:
        assert audit["archive_epoch_matches"]
        assert audit["restart_words_match"] is (case not in ("restart-drift", "restart-in-gate"))
        assert comparisons["restart"]["passed"] is (case != "restart-drift")
        restart_drift = {"restart-drift": 15., "restart-in-gate": 1.}.get(case, 0.)
        assert comparisons["restart"]["position_delta_m"] == [restart_drift, 0., 0.]


@pytest.mark.parametrize("case,count", [
    ("prepare-fail", 0), ("first-fail", 1), ("second-fail", 2), ("origin-tamper", 1),
    ("entry-tamper", 1), ("epoch-tamper", 1), ("mass-tamper", 1), ("trace-tamper", 1),
    ("thrust-tamper", 1), ("native-time-tamper", 1), ("verify-fail", 2),
])
def test_cold_common_entry_retains_failures_without_retry(
    tmp_path: Path, artificial_parent: dict[str, Any], case: str, count: int,
) -> None:
    output, result, log, exit_code = _cold(tmp_path, artificial_parent, case)
    assert exit_code == 2, (result, log)
    assert result["status"] == "failed" and result["first_error"]
    assert result["counters"]["evaluations_attempted"] == count == len(result["rows"])
    assert log.count("common-entry evaluate") == count
    assert result["point_consistency_established"] is False
    audit = _read(output / "audit.json")
    assert audit["passed"] and not audit["complete"], audit
    if case in ("first-fail", "second-fail"):
        assert "first artificial coast failure" in result["first_error"]
        assert result["counters"]["attempted_arcs"] == count
        assert result["counters"]["completed_arcs"] == count - 1
        rows = [_read(output / ref["path"])["payload"]["row"] for ref in result["rows"]]
        assert "end_si_hex" not in rows[-1]
        assert all(row["outcome"] == "completed" for row in rows[:-1])


@pytest.mark.parametrize("case", ["archive-tamper", "qualification"])
def test_cold_common_entry_refuses_bad_admission_before_evaluator(
    tmp_path: Path, artificial_parent: dict[str, Any], case: str,
) -> None:
    output, result, log, exit_code = _cold(tmp_path, artificial_parent, case)
    assert exit_code == 2 and result["status"] == "failed", (result, log)
    assert result["counters"]["evaluations_attempted"] == 0
    assert "common-entry prepare" not in log
    audit = _read(output / "audit.json")
    assert audit["passed"] and not audit["complete"], audit

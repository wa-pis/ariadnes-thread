"""Cold fixed-origin cutoff campaign and its saved-only audit with no dynamics."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

import test_research_common_entry_coast_campaign as common
from test_research_precision_audit import _zip
from test_research_precision_campaign import _put, _reference
from test_research_step_refinement_campaign import T3, _launch

METHOD = "fixed-profile-cutoff-state-coast-v1"
ROLES = ("replay-control", "switched-cutoff")
artificial_parent = common.artificial_parent


@pytest.fixture(scope="module")
def cutoff_parent(tmp_path_factory: pytest.TempPathFactory, artificial_parent: dict[str, Any]) -> dict[str, Any]:
    """Package one genuine cold manufactured 0411 result and its ancestry."""
    root = tmp_path_factory.mktemp("cutoff-archive")
    directory, result, log, exit_code = common._cold(root / "common", artificial_parent, "gate-equality")
    assert exit_code == 0, (result, log)
    members = {"run/" + str(path.relative_to(directory)): common._read(path)
               for path in directory.rglob("*.json")}
    old_audit = members["run/audit.json"]
    assert old_audit["passed"] and old_audit["complete"] and old_audit["restart_words_match"]
    decision = members["run/" + result["decisions"][0]["path"]]["payload"]["time"]
    review = {
        "review_passed": True,
        "native_comparison": decision,
        "counters": result["counters"],
        "common_entry": artificial_parent["entry"],
        "restart_words_match": True,
    }
    receipt_names = ["run/result.json", "run/audit.json", "run/completion.json", "independent.json"]
    receipts = {name: _reference(directory / name.removeprefix("run/"))["sha256"]
                for name in receipt_names[:-1]}
    # The independent receipt is serialized by the same JSON helper as the capsule.
    receipts["independent.json"] = _put(root / "independent.json", review)["sha256"]
    members["independent.json"] = review
    members["owner-completion.json"] = {
        "child_exit_code": 0, "first_error": None,
        "outputs": {name.removeprefix("run/"): receipts[name] for name in receipt_names[:-1]},
    }
    source_path = root / "0411-common-entry-coast-evidence.zip"
    source = _zip(source_path, members, manifest_key="members",
                  manifest_schema="ariadna-0411-common-entry-coast-evidence-v1")
    previous = members["run/request.json"]
    parent_keys = ("baseline_source", "baseline_outcome", "t3_source", "t3_outcome")
    outcome = {
        "schema": "ariadna-0411-common-entry-coast-outcome-v1",
        "evidence": {**source, "bytes": source_path.stat().st_size, "members": len(members)+1,
                     "path": source_path.name},
        "process_passed": True,
        "independent_review": review,
        "receipt_sha256": receipts,
        "native_time_comparison": decision,
        "entry": artificial_parent["entry"],
        "t2_restart_words_match": True,
        "parents": {key: previous[key] for key in parent_keys},
        "qualification": previous["qualification"],
        **{key: result[key] for key in ("first_error", "status", "method", "origin_mode", "counters", "records")},
    }
    outcome_path = root / "0411-common-entry-coast-outcome.json"
    _put(outcome_path, outcome)
    request = deepcopy(artificial_parent["request"])
    request.update(method=METHOD, common_entry_source=source, common_entry_outcome=_reference(outcome_path))
    current = members["run/input.json"]["sources"]["current_runtime_source_sha256"]
    qualification = deepcopy(artificial_parent["qualification"])
    qualification.pop("common_entry_qualified")
    qualification.update(
        method=METHOD,
        cutoff_state_qualified=True,
        qualified_profile_ids=[T3],
        native_qualification={"qualified_profile_ids": [T3], "p3_qualified": False, "cutoff_state_qualified": True},
        common_entry_qualified_runtime_source_sha256=current,
        source_transition_from_0411={},
    )
    a = artificial_parent["entry"]
    # The old synthetic T3 moves the cutoff +25 m on x, leaving v and m alone.
    b = {**a, "initial_local_state_si_hex": [25.0.hex(), *a["initial_local_state_si_hex"][1:]]}
    c3 = members["run/" + result["rows"][1]["path"]]["payload"]["row"]
    return {"request": request, "qualification": qualification, "entries": (a, b), "c3": c3, "outcome": outcome}


_FACTORY = """
from copy import deepcopy
from fractions import Fraction
import math
import sys

qualification_only = True
ENTRIES, C3, CASE = FIXTURE

class ArtificialTime:
    def __init__(self, value):
        self.value = Fraction(value)
    def __eq__(self, right):
        return isinstance(right, ArtificialTime) and self.value == right.value
    def __sub__(self, right):
        return ArtificialTime(self.value - (right.value if isinstance(right, ArtificialTime) else Fraction(right)))
    def to_float(self):
        return float(self.value)

def prepare_cutoff_state_coast(inputs, deadline_s, *, numerical_source_sha256, engineering_source_sha256, entries):
    assert deadline_s == sys.float_info.max
    assert len(numerical_source_sha256) == 3 and len(engineering_source_sha256) == 1
    assert not any(name.startswith(('tudatpy','spiceypy','scipy','numpy')) for name in sys.modules)
    assert tuple(entries) == ENTRIES and entries[0]['origin_position_m_hex'] == entries[1]['origin_position_m_hex']
    calls = 0

    def evaluate(row, deadline):
        nonlocal calls
        index = calls
        calls += 1
        role = ('replay-control', 'switched-cutoff')[index]
        assert row['role'] == role and row['profile'] == C3['profile'] and deadline == deadline_s
        print('cutoff evaluate ' + role, file=sys.stderr, flush=True)
        if CASE == 'partial' and index == 1:
            row['attempted_arcs'] = 1
            raise RuntimeError('first artificial switched-coast failure')
        entry = deepcopy(entries[index])
        for key in ('local_end_si_hex', 'end_si_hex', 'check_coverage', 'checked_state_count',
                    'environment_inventory', 'step_trace', 'settings'):
            row[key] = deepcopy(C3[key])
        row.update(attempted_arcs=1, completed_arcs=1, thrust_enabled=False,
                   outcome='completed', actual_profile=C3['profile'], entry=entry)
        if index or CASE == 'replay-drift':
            dx = {'outside-gate': 15., 'residual-fails': 0., 'replay-drift': 1.}.get(CASE, 10.)
            local = [float.fromhex(word) for word in C3['local_end_si_hex']]
            local[0] += dx
            if index:
                local[4] = -math.ulp(0.) if CASE == 'velocity-beyond-gate' else 0.
            origin = [float.fromhex(word) for word in entry['origin_position_m_hex']]
            row['local_end_si_hex'] = [v.hex() for v in local]
            row['end_si_hex'] = [v.hex() for v in [*[x+y for x,y in zip(local[:3], origin)], *local[3:]]]
        if CASE == 'entry-tamper' and index:
            entry['initial_local_state_si_hex'][0] = 0.0.hex()
        trace = row['step_trace']
        start = Fraction(float.fromhex(trace['initial_epoch_tdb_s_hex']))
        end = Fraction(float.fromhex(trace['terminal_epoch_tdb_s_hex']))
        if CASE == 'noncoeval' and index:
            offset = 2.0**-54
            end += Fraction(offset)
            assert float(end).hex() == trace['terminal_epoch_tdb_s_hex']
            trace['native_final_error_s_hex'] = offset.hex()
        return ArtificialTime(start), ArtificialTime(end)

    def verify(deadline):
        assert deadline == deadline_s

    return evaluate, verify
"""


def _cold(tmp_path: Path, parent: dict[str, Any], case: str) -> tuple[Path, dict[str, Any], str, int]:
    request = deepcopy(parent["request"])
    if case == "qualification":
        parent = deepcopy(parent)
        parent["qualification"]["native_qualification"]["cutoff_state_qualified"] = False
    if case == "0411-tamper":
        outcome = {**parent["outcome"], "entry": parent["entries"][1]}
        path = tmp_path / "altered-0411-outcome.json"
        _put(path, outcome)
        request["common_entry_outcome"] = _reference(path)
    qpath = tmp_path / "cutoff-qualification.json"
    _put(qpath, parent["qualification"])
    factory = tmp_path / "cutoff-evaluator.py"
    factory.write_text(_FACTORY.replace("FIXTURE", repr((parent["entries"], parent["c3"], case)), 1))
    path = tmp_path / "request.json"
    _put(path, {**request, "qualification": _reference(qpath), "synthetic_factory": _reference(factory)})
    directory = tmp_path / "out"
    process = _launch(path, directory)
    return directory, common._read(directory / "result.json"), (directory / "stderr.log").read_text(), process.returncode


_COLD_AUDIT = """
import importlib.abc
import json
from pathlib import Path
import sys
class NoProducerOrScience(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if (fullname == 'space_nav.research_precision_campaign'
                or fullname.startswith(('tudatpy','spiceypy','scipy','numpy'))):
            raise AssertionError('saved-only audit imported ' + fullname)
sys.meta_path.insert(0, NoProducerOrScience())
from space_nav.research_precision_audit import audit
print(json.dumps(audit(Path(sys.argv[1]))))
"""


def _independent(directory: Path) -> dict[str, Any]:
    process = subprocess.run([sys.executable, "-I", "-B", "-c", _COLD_AUDIT, str(directory)],
                             capture_output=True, check=True, timeout=60)
    checked = json.loads(process.stdout)
    assert type(checked) is dict
    return checked


@pytest.mark.parametrize("case,p,j", [
    ("gate-edge", True, True), ("outside-gate", False, True), ("residual-fails", True, False),
    ("velocity-beyond-gate", False, True), ("noncoeval", None, None),
])
def test_cold_cutoff_audits_response_and_residual(
    tmp_path: Path, cutoff_parent: dict[str, Any], case: str, p: bool | None, j: bool | None,
) -> None:
    directory, result, log, exit_code = _cold(tmp_path, cutoff_parent, case)
    assert exit_code == 0, (result, log)
    checked = _independent(directory)
    assert checked == common._read(directory / "audit.json")
    assert checked["passed"] and checked["complete"] and checked["restart_words_match"]
    assert result["status"] == "completed"
    assert result["termination"] == ("epoch-mismatch" if case == "noncoeval" else "cutoff-compared")
    assert result["counters"] == {
        "evaluations_attempted": 2, "control_attempts": 0, "attempted_arcs": 2, "completed_arcs": 2,
    }
    assert [line for line in log.splitlines() if line.startswith("cutoff evaluate ")] == [
        "cutoff evaluate " + role for role in ROLES
    ]
    rows = [common._read(directory / ref["path"])["payload"]["row"] for ref in result["rows"]]
    data = common._read(directory / "input.json")
    assert data["cutoff_entries"] == dict(zip(ROLES, cutoff_parent["entries"], strict=True))
    assert data["cutoff_translation"]["exact_position_m_fraction"] == ["25", "0", "0"]
    assert data["cutoff_translation"]["rounding_residual_m_fraction"] == ["0", "0", "0"]
    assert [row["entry"] for row in rows] == list(cutoff_parent["entries"])
    assert [row["actual_profile"] for row in rows] == [T3, T3]
    assert rows[0]["step_trace"]["terminal_epoch_tdb_s_hex"] == rows[1]["step_trace"]["terminal_epoch_tdb_s_hex"]
    assert checked["coeval"] is (case != "noncoeval")
    comparisons = checked["comparisons"]
    assert comparisons["replay_drift"]["signed_delta_fraction"] == ["0"]*7
    response = comparisons["cutoff_response"]
    assert response["passed"] is p and comparisons["archival_residual"]["passed"] is j
    assert response["position_delta_m"][0] == {"outside-gate": 15., "residual-fails": 0.}.get(case, 10.)
    assert response["signed_delta_fraction"] == comparisons["cutoff_response_local"]["signed_delta_fraction"]
    assert all(result[key] is False for key in ("scientific_acceptance", "model_adopted", "continuous_safety_verified"))
    if case == "velocity-beyond-gate":
        # The rounded report is on the gate, but the original words sum to a strictly larger magnitude.
        assert response["velocity_norm_m_s"] == 0.0001


@pytest.mark.parametrize("case,roles", [
    ("replay-drift", ROLES[:1]), ("partial", ROLES), ("entry-tamper", ROLES),
    ("0411-tamper", ()), ("qualification", ()),
])
def test_cold_cutoff_preserves_first_failure_without_retry(
    tmp_path: Path, cutoff_parent: dict[str, Any], case: str, roles: tuple[str, ...],
) -> None:
    directory, result, log, exit_code = _cold(tmp_path, cutoff_parent, case)
    assert exit_code == 2 and result["status"] == "failed" and result["first_error"], (result, log)
    assert result["counters"]["evaluations_attempted"] == len(roles)
    assert [line for line in log.splitlines() if line.startswith("cutoff evaluate ")] == [
        "cutoff evaluate " + role for role in roles
    ]
    checked = _independent(directory)
    assert checked["passed"] and not checked["complete"], checked
    if case == "replay-drift":
        assert checked["restart_words_match"] is False
        assert result["counters"]["completed_arcs"] == 1 and not result["decisions"]
    elif case == "partial":
        assert "first artificial switched-coast failure" in result["first_error"]
        assert result["counters"]["attempted_arcs"] == 2 and result["counters"]["completed_arcs"] == 1


def test_cutoff_independent_audit_refuses_rehashed_false_coepoch(
    tmp_path: Path, cutoff_parent: dict[str, Any],
) -> None:
    directory, result, log, exit_code = _cold(tmp_path, cutoff_parent, "noncoeval")
    assert exit_code == 0, (result, log)
    link = result["decisions"][0]
    path = directory / link["path"]
    decision = common._read(path)
    decision["payload"]["time"]["end"] = {"equal": True, "delta_s_hex": 0.0.hex()}
    link["sha256"] = result["last_record_sha256"] = _put(path, decision)["sha256"]
    result["termination"] = "cutoff-compared"
    _put(directory / "result.json", result)
    checked = _independent(directory)
    assert not checked["passed"] and not checked["complete"], checked
    assert "native pair comparison disagrees" in checked["first_error"]

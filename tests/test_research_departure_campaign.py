"""Cold powered-departure campaign and saved-only audit with artificial operands."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pytest
import test_research_common_entry_coast_campaign as common
import test_research_cutoff_state_coast as cutoff
from test_research_precision_audit import _zip
from test_research_precision_campaign import _put, _reference
from test_research_step_refinement_campaign import T2, T3, _launch

METHOD = "fixed-command-common-entry-departure-v1"
ROLES = ("departure-t2", "departure-t3")
ZERO = 0.0.hex()
artificial_parent = common.artificial_parent
cutoff_parent = cutoff.cutoff_parent


def _archive_row(ref: dict[str, str], sequence: int) -> dict[str, Any]:
    with ZipFile(ref["path"]) as archive:
        record = json.loads(archive.read(f"run/science/records/{sequence:012}.json"))
    return record["payload"]["row"]


@pytest.fixture(scope="module")
def departure_parent(tmp_path_factory: pytest.TempPathFactory, cutoff_parent: dict[str, Any]) -> dict[str, Any]:
    """Build artificial 0413 ancestry through the old cold campaign and its independent audit."""
    root = tmp_path_factory.mktemp("departure-archive")
    directory, result, log, exit_code = cutoff._cold(root / "cutoff", cutoff_parent, "gate-edge")
    assert exit_code == 0, (result, log)
    audit = cutoff._independent(directory)
    assert audit["passed"] and audit["complete"] and audit["restart_words_match"]
    members = {"run/" + str(path.relative_to(directory)): common._read(path)
               for path in directory.rglob("*.json")}
    data = members["run/input.json"]
    entries = data["cutoff_entries"]
    source_path = root / "0413-cutoff-state-coast-evidence.zip"
    source = _zip(source_path, members, manifest_key="members",
                  manifest_schema="ariadna-0413-cutoff-state-coast-evidence-v1")
    inherited = members["run/request.json"]
    parent_keys = ("baseline_source", "baseline_outcome", "t3_source", "t3_outcome")
    outcome = {
        "schema": "ariadna-0413-cutoff-state-coast-outcome-v1",
        "experiment": "E29.44",
        "evidence": {**source, "bytes": source_path.stat().st_size, "members": len(members)+1,
                     "path": source_path.name},
        "revision": members["run/frozen-before.json"]["head"],
        "process_passed": True,
        "entries": entries,
        "qualification": inherited["qualification"],
        "parents": {key: inherited[key] for key in parent_keys},
        "receipt_sha256": {name: _reference(directory / name.removeprefix("run/"))["sha256"]
                           for name in ("run/result.json", "run/audit.json", "run/completion.json")},
        "replay_words_match": True,
        "archived_epoch_labels_match": True,
        "independent_review": {"checks": 1, "passed": True},
        "native_time_comparison": members["run/" + result["decisions"][0]["path"]]["payload"]["time"],
        **{key: result[key] for key in ("first_error", "status", "method", "origin_mode", "counters",
                                        "records", "termination", "model_adopted", "scientific_acceptance",
                                        "point_consistency_established", "continuous_safety_verified")},
    }
    outcome_path = root / "0413-cutoff-state-coast-outcome.json"
    _put(outcome_path, outcome)
    request = {
        **{key: inherited[key] for key in (*parent_keys, "schema", "data_profile", "origin_mode", "repository")},
        "method": METHOD,
        "cutoff_source": source,
        "cutoff_outcome": _reference(outcome_path),
    }
    qualification = deepcopy(data["qualification"])
    for key in ("cutoff_state_qualified", "common_entry_qualified_runtime_source_sha256", "source_transition_from_0411"):
        qualification.pop(key, None)
    qualification.update(
        method=METHOD, departure_qualified=True, qualified_profile_ids=[T2, T3],
        native_qualification={"qualified_profile_ids": [T2, T3], "p3_qualified": False, "departure_qualified": True},
        cutoff_qualified_runtime_source_sha256=data["qualification"]["runtime_source_sha256"],
        source_transition_from_0413={},
    )
    t2, t3 = _archive_row(request["baseline_source"], 9), _archive_row(request["t3_source"], 1)
    arc = t2["origin_ledger"]["arcs"][0]
    entry = {key: arc[key] for key in (
        "origin_name", "origin_position_m_hex", "initial_local_state_si_hex", "initial_epoch_tdb_s_hex",
    )}
    entry["scheduled_end_epoch_tdb_s_hex"] = t2["boundary_epochs_tdb_s"][1].hex()
    return {"request": request, "qualification": qualification, "entry": entry, "rows": (t2, t3), "outcome": outcome}


_FACTORY = """
from copy import deepcopy
from fractions import Fraction
from functools import total_ordering
import math
import sys

qualification_only = True
ENTRY, ARCHIVE, CASE = FIXTURE

@total_ordering
class ArtificialTime:
    def __init__(self, value):
        self.value = Fraction(value)
    def __eq__(self, right):
        other = right.value if isinstance(right, ArtificialTime) else Fraction(right)
        return self.value == other
    def __lt__(self, right):
        other = right.value if isinstance(right, ArtificialTime) else Fraction(right)
        return self.value < other
    def __sub__(self, right):
        other = right.value if isinstance(right, ArtificialTime) else Fraction(right)
        return ArtificialTime(self.value - other)
    def to_float(self):
        return float(self.value)

def prepare_powered_departure(inputs, deadline_s, *, numerical_source_sha256, engineering_source_sha256, entry, controls_hex):
    assert deadline_s == sys.float_info.max and entry == ENTRY
    assert list(controls_hex) == ARCHIVE[0]['controls_hex']
    assert len(numerical_source_sha256) == 3 and len(engineering_source_sha256) == 1
    assert not any(name.startswith(('tudatpy','spiceypy','scipy','numpy')) for name in sys.modules)
    print('powered departure prepare', file=sys.stderr, flush=True)
    calls = 0

    def evaluate(row, deadline):
        nonlocal calls
        index = calls
        role = ('departure-t2', 'departure-t3')[index]
        archived = ARCHIVE[index]
        calls += 1
        assert row['role'] == role and row['profile'] == archived['profile'] and deadline == deadline_s
        print('powered departure evaluate ' + role, file=sys.stderr, flush=True)
        row['attempted_arcs'] = 1
        if CASE == 'partial' and index == 1:
            raise RuntimeError('first artificial powered departure failure')
        origin = [float.fromhex(word) for word in entry['origin_position_m_hex']]
        t2_local = [float.fromhex(word) for word in ARCHIVE[0]['origin_ledger']['arcs'][0]['terminal_local_state_si_hex']]
        local = [float.fromhex(word) for word in archived['origin_ledger']['arcs'][0]['terminal_local_state_si_hex']]
        if CASE == 'replay-drift' and index == 0 or CASE == 't3-drift' and index == 1:
            local[0] += 1.0
        if index == 1 and CASE in ('gate-edge', 'beyond-gate', 'canonical-rounding'):
            local = t2_local.copy()
            if CASE == 'canonical-rounding':
                local[0] += 2.0**-20
            else:
                local[0] += 10.0
                local[4] = math.nextafter(0.0001, math.inf) if CASE == 'beyond-gate' else 0.0001
        start = Fraction(float.fromhex(entry['initial_epoch_tdb_s_hex']))
        scheduled = Fraction(float.fromhex(entry['scheduled_end_epoch_tdb_s_hex']))
        midpoint = (start + scheduled) / 2
        if CASE == 'no-informative-interior' and index:
            midpoint += Fraction(2.0**-70)
        end_error = 2.0**-70 if (CASE, index) in (('noncoeval', 1), ('t2-late', 0)) else 0.0
        end = scheduled + Fraction(end_error)
        nodes = (start, midpoint, end)
        intervals = [float(b - a) for a, b in zip(nodes[:-1], nodes[1:])]
        mid = [float.fromhex(word) for word in entry['initial_local_state_si_hex']]
        mid[6] = (mid[6] + local[6]) / 2
        if CASE == 'shared-interior-drift' and index:
            mid[0] += .125
        row.update(
            outcome='completed', actual_profile=archived['profile'], thrust_enabled=True,
            entry=deepcopy(entry), settings=deepcopy(archived['settings']['departure-burn']),
            environment_inventory=deepcopy(archived['environment_inventory']),
            check_coverage=archived['check_coverage'], checked_state_count=6, completed_arcs=1,
            local_end_si_hex=[value.hex() for value in local],
            end_si_hex=[value.hex() for value in [*[x+y for x,y in zip(local[:3], origin)], *local[3:]]],
            history=[{'epoch_tdb_s_hex': float(at).hex(), 'local_si_hex': words}
                     for at, words in zip(nodes, (entry['initial_local_state_si_hex'],
                                                 [value.hex() for value in mid], [value.hex() for value in local]))],
            scheduled_cutoff_time={'equal': end == scheduled, 'delta_s_hex': end_error.hex()},
            step_trace={
                'arc': 'departure-burn', 'initial_epoch_tdb_s_hex': float(start).hex(),
                'terminal_epoch_tdb_s_hex': float(end).hex(), 'save_frequency_in_steps': 1,
                'intervals_s_hex': [interval.hex() for interval in intervals], 'interval_count': len(intervals),
                'minimum_interval_s_hex': min(intervals).hex(), 'maximum_interval_s_hex': max(intervals).hex(),
                'native_start_error_s_hex': 0.0.hex(), 'native_final_error_s_hex': end_error.hex(),
                'native_span_s_hex': float(end - start).hex(),
            },
        )
        return tuple(ArtificialTime(at) for at in nodes)

    def verify(deadline):
        assert deadline == deadline_s

    return evaluate, verify
"""


def _cold(tmp_path: Path, parent: dict[str, Any], case: str) -> tuple[Path, dict[str, Any], str, int]:
    request = deepcopy(parent["request"])
    qualification = deepcopy(parent["qualification"])
    if case == "qualification-tamper":
        qualification["native_qualification"]["departure_qualified"] = False
    if case == "0413-tamper":
        outcome = deepcopy(parent["outcome"])
        outcome["entries"]["switched-cutoff"]["initial_local_state_si_hex"][0] = ZERO
        path = tmp_path / "changed-0413.json"
        _put(path, outcome)
        request["cutoff_outcome"] = _reference(path)
    qpath = tmp_path / "departure-qualification.json"
    _put(qpath, qualification)
    factory = tmp_path / "powered-departure-evaluator.py"
    factory.write_text(_FACTORY.replace("FIXTURE", repr((parent["entry"], parent["rows"], case)), 1))
    path = tmp_path / "request.json"
    _put(path, {**request, "qualification": _reference(qpath), "synthetic_factory": _reference(factory)})
    output = tmp_path / "out"
    process = _launch(path, output)
    return output, common._read(output / "result.json"), (output / "stderr.log").read_text(), process.returncode


@pytest.mark.parametrize("case,eligible,gate,replay,bracket", [
    ("shared-interior-drift", True, False, True,
     {"preceding_equal": [0, 0], "first_nonzero": [1, 1], "paired_interior_count": 1}),
    ("no-informative-interior", True, False, True,
     {"preceding_equal": [0, 0], "first_nonzero": [2, 2], "paired_interior_count": 0}),
    ("noncoeval", False, None, False, None),
    ("t3-drift", True, False, False,
     {"preceding_equal": [1, 1], "first_nonzero": [2, 2], "paired_interior_count": 1}),
    ("gate-edge", True, True, False,
     {"preceding_equal": [1, 1], "first_nonzero": [2, 2], "paired_interior_count": 1}),
    ("beyond-gate", True, False, False,
     {"preceding_equal": [1, 1], "first_nonzero": [2, 2], "paired_interior_count": 1}),
    ("canonical-rounding", True, True, False,
     {"preceding_equal": [1, 1], "first_nonzero": [2, 2], "paired_interior_count": 1}),
])
def test_powered_departure_cold_pair_and_independent_audit(
    tmp_path: Path, departure_parent: dict[str, Any], case: str, eligible: bool, gate: bool | None,
    replay: bool, bracket: dict[str, Any] | None,
) -> None:
    output, result, log, exit_code = _cold(tmp_path, departure_parent, case)
    assert exit_code == 0, (result, log)
    audit = cutoff._independent(output)
    assert audit == common._read(output / "audit.json")
    assert audit["passed"] and audit["complete"], audit
    assert result["termination"] == ("departure-compared" if eligible else "epoch-mismatch")
    assert result["counters"] == {"evaluations_attempted": 2, "control_attempts": 0,
                                  "attempted_arcs": 2, "completed_arcs": 2}
    assert [line for line in log.splitlines() if line.startswith("powered departure evaluate")] == [
        "powered departure evaluate " + role for role in ROLES
    ]
    assert not any(result[k] for k in ("scientific_acceptance", "model_adopted", "continuous_safety_verified"))
    rows = [common._read(output / ref["path"])["payload"]["row"] for ref in result["rows"]]
    assert all(row["thrust_enabled"] and row["entry"] == departure_parent["entry"] for row in rows)
    assert all(len(row["history"]) == row["step_trace"]["interval_count"] + 1 for row in rows)
    decision = common._read(output / result["decisions"][0]["path"])["payload"]["time"]
    assert decision["start"] == {"equal": True, "delta_s_hex": ZERO}
    if case == "no-informative-interior":
        assert rows[0]["history"][1]["epoch_tdb_s_hex"] == rows[1]["history"][1]["epoch_tdb_s_hex"]
        assert decision["merge"] == [[0, 0, ZERO], [1, None, None], [None, 1, None], [2, 2, ZERO]]
    if case == "noncoeval":
        assert rows[0]["history"][-1]["epoch_tdb_s_hex"] == rows[1]["history"][-1]["epoch_tdb_s_hex"]
        assert decision["end"] == {"equal": False, "delta_s_hex": (2.0**-70).hex()}
    assert audit["coeval"] is eligible and audit["historical_cutoff_reproduced"] is replay
    assert audit["archive_replay"] == {ROLES[0]: True, ROLES[1]: replay or case == "noncoeval"}
    assert audit["comparisons"]["cutoff"]["passed"] is gate
    if bracket is not None:
        assert all(audit["observation_bracket"][k] == v for k, v in bracket.items())
    if case == "canonical-rounding":
        assert audit["comparisons"]["cutoff"]["signed_delta_fraction"] == ["0"]*7
        assert audit["comparisons"]["cutoff_local"]["signed_delta_fraction"] == ["1/1048576", *["0"]*6]
        assert audit["comparisons"]["add_back_rounding"]["signed_delta_fraction"] == ["-1/1048576", *["0"]*6]


@pytest.mark.parametrize("case,attempts,completed", [
    ("replay-drift", 1, 1), ("t2-late", 1, 1), ("partial", 2, 1),
    ("0413-tamper", 0, 0), ("qualification-tamper", 0, 0),
])
def test_powered_departure_preserves_first_failure_without_retry(
    tmp_path: Path, departure_parent: dict[str, Any], case: str, attempts: int, completed: int,
) -> None:
    output, result, log, exit_code = _cold(tmp_path, departure_parent, case)
    assert exit_code == 2 and result["status"] == "failed" and result["first_error"], (result, log)
    assert result["counters"]["evaluations_attempted"] == attempts
    assert result["counters"]["completed_arcs"] == completed
    assert not result["decisions"]
    assert [line for line in log.splitlines() if line.startswith("powered departure evaluate")] == [
        "powered departure evaluate " + role for role in ROLES[:attempts]
    ]
    audit = cutoff._independent(output)
    assert audit["passed"] and not audit["complete"], audit
    if case == "partial":
        assert "first artificial powered departure failure" in result["first_error"]
    if not attempts:
        assert "powered departure prepare" not in log


def test_departure_independent_audit_refuses_rehashed_false_terminal_merge(
    tmp_path: Path, departure_parent: dict[str, Any],
) -> None:
    output, result, log, exit_code = _cold(tmp_path, departure_parent, "noncoeval")
    assert exit_code == 0, (result, log)
    link = result["decisions"][0]
    path = output / link["path"]
    decision = common._read(path)
    merge = decision["payload"]["time"]["merge"]
    assert merge[-2:] == [[2, None, None], [None, 2, None]]
    # The fake merge covers every row and has valid hashes, but contradicts the native end receipt.
    merge[-2:] = [[2, 2, ZERO]]
    link["sha256"] = result["last_record_sha256"] = _put(path, decision)["sha256"]
    _put(output / "result.json", result)
    audit = cutoff._independent(output)
    assert not audit["passed"] and not audit["complete"], audit

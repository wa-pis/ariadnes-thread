"""Artificial cold step continuation: saved imports, two fresh rows, no dynamics."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from typing import Any
import zipfile

import pytest

from space_nav import research_precision_campaign as campaign
from test_research_precision_campaign import (
    REPO, _put, _raw, _reference, artificial_request as translated_request,
)
from precision_test_checkout import cold_command, create_checkout

T1 = "precision-fixed-origin-rkdp87-t1-v1"
T2 = "precision-fixed-origin-rkdp87-t2-v1"
T3 = "precision-fixed-origin-rkdp87-t3-v1"
METHOD = "fixed-command-constant-inertial-step-refinement-v1"


def _archive(path: Path, members: dict[str, bytes], *, manifest_key: str = "members") -> dict[str, Any]:
    manifest = {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                for name, raw in members.items()}
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, raw in members.items():
            archive.writestr(name, raw)
        archive.writestr("manifest.json", _raw({"schema": "ariadna-0407-fixed-origin-precision-evidence-v1",
                                              manifest_key: manifest}))
    return _reference(path)


def _launch(request: Path, output: Path) -> subprocess.CompletedProcess[bytes]:
    repo = Path(json.loads(request.read_bytes())["repository"])
    return subprocess.run(cold_command(repo, request, output), capture_output=True, timeout=60)


def _origin(row: dict[str, Any]) -> None:
    arcs = []
    for i, arc in enumerate(("departure-burn", "coast", "arrival-burn")):
        incoming, outgoing = row["boundary_states_si"][i:i+2]
        arcs.append({"arc": arc, "origin_name": f"AriadnaResearchOrigin{i}",
            "origin_position_m_hex": [v.hex() for v in incoming[:3]],
            "initial_epoch_tdb_s_hex": row["boundary_epochs_tdb_s"][i].hex(),
            "initial_local_state_si_hex": [v.hex() for v in [0., 0., 0., *incoming[3:], row["boundary_masses_kg"][i]]],
            "terminal_local_state_si_hex": [v.hex() for v in [*[outgoing[k]-incoming[k] for k in range(3)],
                *outgoing[3:], row["boundary_masses_kg"][i+1]]],
            "terminal_epoch_tdb_s_hex": row["boundary_epochs_tdb_s"][i+1].hex()})
    row["origin_ledger"]["arcs"] = arcs


def _step_row(baseline: dict[str, Any], inputs: dict[str, Any], *, gap: float) -> dict[str, Any]:
    row = deepcopy(baseline)
    for key in ("id", "index", "role", "parent", "axis", "sign", "started_monotonic_s", "finished_monotonic_s", "elapsed_s"):
        row.pop(key, None)
    row["profile"] = row["actual_profile"] = T3
    for setting in row["settings"].values():
        setting["initial_step_s"] /= 2
        setting["maximum_step_s"] /= 2
    for state in row["boundary_states_si"][1:]:
        state[0] += gap
    row["final_state_si"] = deepcopy(row["boundary_states_si"][-1])
    row["residual_si"] = [a-b for a, b in zip(row["final_state_si"], inputs["target_state_si"])]
    row["scaled_residual"] = [v/s for v, s in zip(row["residual_si"], [1000.]*3+[.01]*3)]
    _origin(row)
    traces = []
    for i, arc in enumerate(("departure-burn", "coast", "arrival-burn")):
        start, end = row["boundary_epochs_tdb_s"][i:i+2]
        span = end-start
        traces.append({"arc": arc, "initial_epoch_tdb_s_hex": start.hex(),
            "terminal_epoch_tdb_s_hex": end.hex(), "save_frequency_in_steps": 1,
            "intervals_s_hex": [span.hex()], "interval_count": 1,
            "minimum_interval_s_hex": span.hex(), "maximum_interval_s_hex": span.hex(),
            "native_start_error_s_hex": 0.0.hex(), "native_final_error_s_hex": 0.0.hex(),
            "native_span_s_hex": span.hex()})
    row["accepted_step_trace"] = {"schema": "ariadna-native-accepted-step-trace-v1", "arcs": traces}
    return row


def artificial_request(tmp_path: Path, *, case: str = "success", manifest_key: str = "members",
                       repository: Path | None = None) -> Path:
    """Produce a genuine artificial old cold result; no scientific evaluator is loaded."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    repo = create_checkout(tmp_path/"checkout", REPO) if repository is None else repository
    old_request_path = translated_request(tmp_path/"baseline", case="floor", repository=repo)
    old_request = json.loads(old_request_path.read_bytes())
    old_output = tmp_path/"baseline-output"
    process = _launch(old_request_path, old_output)
    old_result = json.loads((old_output/"result.json").read_bytes())
    assert process.returncode == 0, (old_result, (old_output/"stderr.log").read_text())
    old_audit = json.loads((old_output/"audit.json").read_bytes())
    assert old_audit["passed"] and old_audit["complete"]
    assert old_result["termination"] == "qualified-floor" and len(old_result["rows"]) == 6
    qpath = Path(old_request["qualification"]["path"])
    old_qualification = json.loads(qpath.read_bytes())
    members = {"run/science/"+str(path.relative_to(old_output)): path.read_bytes()
               for path in old_output.rglob("*") if path.is_file()}
    completion = json.loads((old_output/"completion.json").read_bytes())
    members["run/owner-completion.json"] = _raw({"passed": True, "child_exit_code": 0,
        "first_error": None, "completion_sha256": sha256((old_output/"completion.json").read_bytes()).hexdigest(),
        "pid": 1, "child_pid": completion["pid"]})
    members["qualification/0406-fixed-origin-qualification-02.json"] = qpath.read_bytes()
    for name in old_qualification["runtime_source_sha256"]:
        members["runtime/"+Path(name).name] = Path(name).read_bytes()
    baseline_ref = _archive(tmp_path/"baseline-evidence.zip", members, manifest_key=manifest_key)
    baseline_file = Path(baseline_ref["path"])
    outcome = {"schema": "ariadna-0407-fixed-origin-precision-outcome-v1",
        "evidence": {**baseline_ref, "path": baseline_file.name, "bytes": baseline_file.stat().st_size,
                     "members": len(members)+1}, "qualification": {**_reference(qpath), "path": "0406-fixed-origin-qualification-02.json"},
        "method": campaign.TRANSLATED_METHOD, "origin_mode": campaign.ORIGIN_MODE,
        "process_passed": True, "primary_audit_passed": True, "independent_saved_row_review_passed": True,
        "first_error": None, "checkout_unchanged": True, "final_resources_verified": True,
        "counters": old_result["counters"], "repeats_exact": old_result["repeats_exact"],
        "contracting": True, "point_consistency_established": False, "termination": "qualified-floor",
        "scientific_acceptance": False, "model_adopted": False, "continuous_safety_verified": False}
    outcome_path = tmp_path/"baseline-outcome.json"
    _put(outcome_path, outcome)
    qualification = deepcopy(old_qualification)
    qualification.update(method=METHOD, qualified_profile_ids=[T3], step_refinement_qualified=True,
        baseline_qualification=_reference(qpath),
        baseline_qualified_runtime_source_sha256=old_qualification["runtime_source_sha256"])
    qualification["native_qualification"] = {"qualified_profile_ids": [T3], "p3_qualified": False,
                                             "step_refinement_qualified": True}
    new_qpath = tmp_path/"step-qualification.json"
    _put(new_qpath, qualification)
    base_row = json.loads((old_output/old_result["rows"][-2]["path"]).read_bytes())["payload"]["row"]
    inputs = json.loads((old_output/"input.json").read_bytes())["bundle"]["inputs"]
    row = _step_row(base_row, inputs, gap=25. if case == "noncontraction" else 15. if case == "floor" else 1.)
    fixture = tmp_path/"step-evaluator.py"
    fixture.write_text('''from copy import deepcopy
import sys
qualification_only = True
PAYLOAD = '''+repr(row)+'''
CASE = '''+repr(case)+'''
def prepare_precision_trial(inputs, deadline_s, *, numerical_source_sha256, engineering_source_sha256, origin_mode):
    assert origin_mode == 'arc-start-constant-inertial' and deadline_s == sys.float_info.max
    assert len(numerical_source_sha256) == 3 and len(engineering_source_sha256) == 1
    assert not any(name.startswith(('tudatpy','spiceypy','scipy','numpy')) for name in sys.modules)
    print('step prepare', file=sys.stderr, flush=True)
    if CASE == 'prepare-fail':
        raise RuntimeError('original artificial preparation failure')
    calls = 0
    def evaluate(row, deadline):
        nonlocal calls
        index = calls
        calls += 1
        assert row['profile'] == 'precision-fixed-origin-rkdp87-t3-v1'
        assert calls <= 2, 'baseline or third observation replayed'
        print('step evaluate '+str(index), file=sys.stderr, flush=True)
        if CASE in ('eval-fail','interrupt','bad-counter') and index == 1:
            row.update(control_attempts=1, attempted_arcs='malformed' if CASE == 'bad-counter' else 2, completed_arcs=1)
            if CASE == 'interrupt':
                raise KeyboardInterrupt('original artificial interruption')
            raise RuntimeError('original artificial evaluator failure')
        row.update(deepcopy(PAYLOAD))
        if CASE == 'tuples':
            row['boundary_states_si'] = tuple(tuple(values) for values in row['boundary_states_si'])
            row['boundary_masses_kg'] = tuple(row['boundary_masses_kg'])
            row['boundary_epochs_tdb_s'] = tuple(row['boundary_epochs_tdb_s'])
            for entry in row['origin_ledger']['arcs']:
                entry['initial_local_state_si_hex'] = tuple(entry['initial_local_state_si_hex'])
            row['native_tuple_evidence'] = (1.0, {'nested': ('Moon', 'Mars')})
        if CASE == 'repeat-mismatch' and index == 1:
            row['boundary_states_si'][1][0] += 1.
            row['origin_ledger']['arcs'][0]['terminal_local_state_si_hex'][0] = (float.fromhex(row['origin_ledger']['arcs'][0]['terminal_local_state_si_hex'][0])+1.).hex()
            row['origin_ledger']['arcs'][1]['origin_position_m_hex'][0] = row['boundary_states_si'][1][0].hex()
            row['origin_ledger']['arcs'][1]['terminal_local_state_si_hex'][0] = (float.fromhex(row['origin_ledger']['arcs'][1]['terminal_local_state_si_hex'][0])-1.).hex()
        if CASE == 'phase':
            row['phase_hex'] = 1.0.hex()
        if CASE == 'settings':
            row['settings']['coast']['relative_tolerance'] = 1e-15
        if CASE == 'origin':
            row['origin_ledger']['arcs'][0]['origin_position_m_hex'][0] = 0.0.hex()
        if CASE == 'missing-trace':
            row.pop('accepted_step_trace')
        if CASE == 'bad-trace':
            row['accepted_step_trace']['arcs'][0]['intervals_s_hex'][0] = (-1.).hex()
        if CASE == 'trace-extra':
            row['accepted_step_trace']['arcs'][0]['unqualified'] = True
        if CASE == 'trace-noncanonical':
            row['accepted_step_trace']['arcs'][0]['intervals_s_hex'][0] = '0x1.999999999999ap-04'
        if CASE.startswith('partial-') and index == 0:
            attempted = 1 if CASE == 'partial-first' else 2
            completed = attempted-1
            row.update(outcome='aborted', reason='artificial native failure', attempted_arcs=attempted,
                completed_arcs=completed, checked_arc_count=completed, boundary_states_si=[], boundary_masses_kg=[])
            row['progress'] = {'attempted_arcs': attempted, 'completed_arcs': completed, 'continuous_safety_verified': False}
            row['event_coverage']['checked_arc_count'] = completed
            row['event_coverage']['complete'] = False
            row['origin_ledger']['arcs'] = row['origin_ledger']['arcs'][:attempted]
            row['origin_ledger']['arcs'][-1]['terminal_local_state_si_hex'] = None
            row['origin_ledger']['arcs'][-1].pop('terminal_epoch_tdb_s_hex')
            row['accepted_step_trace']['arcs'] = row['accepted_step_trace']['arcs'][:completed]
            for field in ('final_state_si', 'final_mass_kg', 'residual_si', 'scaled_residual'):
                row.pop(field, None)
            row['partial_tuple_evidence'] = (1.0, {'nested': ('Moon', 'Mars')})
            raise RuntimeError('original artificial partial failure')
    def verify(deadline):
        print('step verify', file=sys.stderr, flush=True)
        if CASE == 'verify-fail':
            raise RuntimeError('original artificial verification failure')
    return evaluate, verify
''')
    request = deepcopy(old_request)
    request.pop("ssb_source")
    request.update(method=METHOD, qualification=_reference(new_qpath), baseline_source=baseline_ref,
                   baseline_outcome=_reference(outcome_path), synthetic_factory=_reference(fixture))
    path = tmp_path/"request.json"
    _put(path, request)
    return path


def cold(tmp_path: Path, *, case: str = "success", manifest_key: str = "members") -> tuple[subprocess.CompletedProcess[bytes], Path]:
    path = artificial_request(tmp_path, case=case, manifest_key=manifest_key)
    output = tmp_path/"step-output"
    return _launch(path, output), output


@pytest.mark.parametrize("case,termination", [("success", "point-consistency"), ("tuples", "point-consistency"),
    ("floor", "qualified-floor"), ("noncontraction", "noncontraction")])
def test_step_cold_only_two_fresh_rows(tmp_path: Path, case: str, termination: str) -> None:
    process, output = cold(tmp_path, case=case)
    result = json.loads((output/"result.json").read_bytes())
    assert process.returncode == 0, (result, (output/"stderr.log").read_text())
    audit = json.loads((output/"audit.json").read_bytes())
    assert audit["passed"] and audit["complete"], audit
    assert [item["repeat_index"] for item in audit["delivered_target_misses"]] == [0, 1]
    assert all(item["target_source"] == "plan.target_state_si" for item in audit["delivered_target_misses"])
    assert [item["repeat_index"] for item in audit["step_cap_activity"]] == [0, 1]
    assert all(len(item["arcs"]) == 3 for item in audit["step_cap_activity"])
    assert result["termination"] == termination
    assert result["point_consistency_established"] is (case in ("success", "tuples"))
    assert result["method"] == METHOD and result["p3_qualified"] is False
    assert result["counters"] == {"evaluations_attempted": 2, "control_attempts": 2, "attempted_arcs": 6, "completed_arcs": 6}
    assert result["imported_work"] == {"rows": 4, "evaluations_attempted": 0, "attempted_arcs": 0,
        "completed_arcs": 0, "historical_evaluations": 4, "historical_arcs": 12,
        "source_evaluations": 6, "source_arcs": 18}
    assert len(result["rows"]) == 2 and result["repeats_exact"] == {T3: True}
    assert result["ssb_comparisons"] == {} and result["p0_parity"] is False
    assert all(result[key] is False for key in ("scientific_acceptance", "model_adopted", "continuous_safety_verified"))
    data = json.loads((output/"input.json").read_bytes())
    assert set(data["baseline_rows"]) == {T1, T2}
    assert all(len(value) == 2 for value in data["baseline_rows"].values())
    assert [ref["path"] for ref in data["baseline_source_refs"][T1]] == ["records/000000000005.json", "records/000000000007.json"]
    assert [ref["path"] for ref in data["baseline_source_refs"][T2]] == ["records/000000000009.json", "records/000000000011.json"]
    log = (output/"stderr.log").read_text()
    assert log.count("step evaluate ") == 2
    assert "tudatpy" not in log and "spiceypy" not in log
    if case == "tuples":
        row = json.loads((output/result["rows"][0]["path"]).read_bytes())["payload"]["row"]
        assert row["native_tuple_evidence"] == [1., {"nested": ["Moon", "Mars"]}]
        assert type(row["boundary_states_si"]) is type(row["boundary_states_si"][0]) is list
        assert type(row["boundary_masses_kg"]) is type(row["boundary_epochs_tdb_s"]) is list
        assert type(row["origin_ledger"]["arcs"][0]["initial_local_state_si_hex"]) is list


def test_step_cold_accepts_legacy_manifest_shape(tmp_path: Path) -> None:
    process, output = cold(tmp_path, manifest_key="member_manifest")
    result = json.loads((output/"result.json").read_bytes())
    assert process.returncode == 0, (result, (output/"stderr.log").read_text())
    assert result["counters"]["evaluations_attempted"] == 2
    checked = json.loads((output/"audit.json").read_bytes())
    assert checked["passed"] and checked["complete"], checked


@pytest.mark.parametrize("case,count", [("prepare-fail", 0), ("eval-fail", 2), ("interrupt", 2),
    ("bad-counter", 2), ("verify-fail", 2), ("repeat-mismatch", 2), ("phase", 1),
    ("settings", 1), ("origin", 1), ("missing-trace", 1), ("bad-trace", 1),
    ("trace-extra", 1), ("trace-noncanonical", 1),
    ("partial-first", 1), ("partial-second", 1)])
def test_step_cold_preserves_failure_tail(tmp_path: Path, case: str, count: int) -> None:
    process, output = cold(tmp_path, case=case)
    result = json.loads((output/"result.json").read_bytes())
    assert process.returncode == 2 and result["status"] == "failed" and result["first_error"]
    assert result["counters"]["evaluations_attempted"] == count and len(result["rows"]) == count
    assert result["point_consistency_established"] is False
    audit = json.loads((output/"audit.json").read_bytes())
    assert audit["passed"] and not audit["complete"], audit
    if case.startswith("partial-"):
        partial = json.loads((output/result["rows"][-1]["path"]).read_bytes())["payload"]["row"]
        assert partial["partial_tuple_evidence"] == [1., {"nested": ["Moon", "Mars"]}]
        assert partial["boundary_states_si"] == partial["boundary_masses_kg"] == []
    if case == "bad-counter":
        assert result["counters"]["attempted_arcs"] is None
        assert "original artificial evaluator failure" in result["first_error"]
    assert "Traceback" in (output/"stderr.log").read_text()


@pytest.mark.parametrize("change", ["eligibility", "native", "p3", "baseline-map", "baseline-ref", "outcome", "profile"])
def test_step_qualification_refused_before_evaluator(tmp_path: Path, change: str) -> None:
    path = artificial_request(tmp_path)
    request = json.loads(path.read_bytes())
    qpath = Path(request["qualification"]["path"])
    qualification = json.loads(qpath.read_bytes())
    if change == "eligibility":
        qualification["step_refinement_qualified"] = False
    elif change == "native":
        qualification["native_qualification"]["step_refinement_qualified"] = False
    elif change == "p3":
        qualification["p3_qualified"] = True
    elif change == "baseline-map":
        key = next(iter(qualification["baseline_qualified_runtime_source_sha256"]))
        qualification["baseline_qualified_runtime_source_sha256"][key] = "0"*64
    elif change == "baseline-ref":
        qualification["baseline_qualification"]["sha256"] = "0"*64
    elif change == "outcome":
        opath = Path(request["baseline_outcome"]["path"])
        value = json.loads(opath.read_bytes())
        value["contracting"] = False
        _put(opath, value)
        request["baseline_outcome"] = _reference(opath)
    else:
        qualification["qualified_profile_ids"] = [T2]
    _put(qpath, qualification)
    request["qualification"] = _reference(qpath)
    _put(path, request)
    output = tmp_path/"refusal-output"
    process = _launch(path, output)
    result = json.loads((output/"result.json").read_bytes())
    assert process.returncode == 2 and result["counters"]["evaluations_attempted"] == 0
    assert "step prepare" not in (output/"stderr.log").read_text()
    audit = json.loads((output/"audit.json").read_bytes())
    assert audit["passed"] and not audit["complete"], audit

"""Independent artificial saved packets; no producer or native helper imports."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import builtins
import json
from pathlib import Path
from typing import Any
import zipfile

import pytest

from space_nav.research_precision_audit import audit

IDS = [f"precision-rkdp87-r{i}-v1" for i in range(3)]


def _raw(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, allow_nan=False)+"\n").encode()


def _put(path: Path, value: Any) -> dict[str, str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_raw(value))
    return {"path": path.name, "sha256": sha256(path.read_bytes()).hexdigest()}


def _zip(path: Path, members: dict[str, Any], *, manifest_key: str = "member_manifest",
         manifest_schema: str | None = None) -> dict[str, str]:
    data = {name: _raw(value) for name, value in members.items()}
    manifest = {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()} for name, raw in data.items()}
    with zipfile.ZipFile(path, "w") as archive:
        for name, raw in data.items():
            archive.writestr(name, raw)
        packet = {manifest_key: manifest}
        if manifest_schema is not None:
            packet["schema"] = manifest_schema
        archive.writestr("manifest.json", _raw(packet))
    return {"path": str(path), "sha256": sha256(path.read_bytes()).hexdigest()}


def _recipe(index: int) -> dict[str, Any]:
    rtol, pos, vel, mass = ((1e-13, 1e-5, 1e-8, 1e-11),
                            (3e-14, 3e-6, 3e-9, 3e-12),
                            (1e-14, 1e-6, 1e-9, 1e-12))[index]
    return {arc: {"coefficient_set": "rkdp_87", "relative_tolerance": rtol,
                  "absolute_tolerances_si": [pos]*3+[vel]*3+[mass],
                  "initial_step_s": (75. if arc == "coast" else .25)/2**index,
                  "maximum_step_s": (21600. if arc == "coast" else 7.5)/2**index,
                  "minimum_step_s": 1e-5 if arc == "coast" else 1e-8,
                  "minimum_step_handling": "throw_exception_below_minimum",
                  "accept_infinity_step": False, "accept_nan_step": False,
                  "assess_termination_on_minor_steps": False}
            for arc in ("departure-burn", "coast", "arrival-burn")}


def _metrics(first: dict[str, Any], second: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for i in range(4):
        d = [Fraction(a)-Fraction(b) for a, b in zip(first["boundary_states_si"][i], second["boundary_states_si"][i])]
        p = sum((x*x for x in d[:3]), Fraction())
        v = sum((x*x for x in d[3:]), Fraction())
        m = abs(Fraction(first["boundary_masses_kg"][i])-Fraction(second["boundary_masses_kg"][i]))
        result.append({"boundary_index": i, "position_m": float(p)**.5, "velocity_m_s": float(v)**.5,
                       "mass_kg": float(m), "position_squared_fraction": str(p),
                       "velocity_squared_fraction": str(v), "mass_fraction": str(m),
                       "passed": p <= 100 and v <= Fraction(.0001)**2 and m <= Fraction(1e-6)})
    return result


def _seal(directory: Path, records: list[dict[str, Any]], result: dict[str, Any]) -> None:
    for path in (directory/"records").glob("*.json"):
        path.unlink()
    previous = None
    refs: list[dict[str, str]] = []
    rows = []
    decisions = []
    pending = None
    for i, record in enumerate(records):
        value = deepcopy(record)
        value.update(schema="ariadna-precision-campaign-record-v1", sequence=i, previous_sha256=previous)
        if value["kind"] == "row":
            value["payload"]["attempt"] = refs[pending]
        elif value["kind"] == "parity":
            value["payload"]["row"] = rows[0]
        ref = _put(directory/"records"/f"{i:012d}.json", value)
        ref["path"] = "records/"+ref["path"]
        refs.append(ref)
        previous = ref["sha256"]
        if value["kind"] == "attempt":
            pending = i
        elif value["kind"] == "row":
            rows.append(ref)
        elif value["kind"] == "decision":
            decisions.append(ref)
    result.update(rows=rows, decisions=decisions, records=len(records), last_record_sha256=previous)
    _put(directory/"result.json", result)


def _campaign(tmp_path: Path, *, gap: float = 1., initial_difference: float = 100.) -> tuple[Path, list[dict[str, Any]], dict[str, Any]]:
    directory = tmp_path/"output"
    (directory/"records").mkdir(parents=True)
    repo = tmp_path/"repo"
    physical_names = ["research.py", "research_propagation.py"]+[f"physical_{i}.py" for i in range(42)]
    old_names = physical_names+["research_sensitivity_native.py"]+[f"runtime_{i}.py" for i in range(24)]
    names = old_names+["research_precision_profiles.py", "research_precision_campaign.py", "research_precision_audit.py"]
    current = {}
    for name in names:
        path = repo/"src/space_nav"/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# artificial "+name)
        current[str(path)] = sha256(path.read_bytes()).hexdigest()
    old = {path: digest for path, digest in current.items() if Path(path).name in old_names}
    for path in old:
        if Path(path).name in ("research.py", "research_propagation.py", "research_sensitivity_native.py"):
            old[path] = sha256(("old "+Path(path).name).encode()).hexdigest()
    physical = {str(repo/"src/space_nav"/name): old[str(repo/"src/space_nav"/name)] for name in physical_names}
    auxiliary = {}
    for group, count in (("scipy", 7), ("resource", 15), ("conda", 4)):
        auxiliary[group] = {}
        for i in range(count):
            path = tmp_path/f"{group}-{i}"
            path.write_text(group+str(i))
            auxiliary[group][str(path)] = sha256(path.read_bytes()).hexdigest()
    numerical = {path: digest for path, digest in current.items() if Path(path).name in ("research.py", "research_propagation.py")}
    sources = {"current_runtime_source_sha256": current, "original_runtime_source_sha256": old,
               "original_physical_source_sha256": physical,
               "unchanged_original_source_sha256": {p: d for p, d in physical.items() if p not in numerical},
               "qualified_numerical_extensions": numerical, "current_scipy_source_sha256": auxiliary["scipy"],
               "resource_sha256": auxiliary["resource"], "conda_record_sha256": auxiliary["conda"]}
    q = [0., 0., .1, 0., 0., .5, 0.]
    controls = [0., 0., .1, 0., 0., .1]
    qhex, chex = [[v.hex() for v in x] for x in (q, controls)]
    initial = [1e11, 0., 0., 1000., 0., 0.]
    target = [1e11+1000, 0., 0., 0., 0., 0.]
    native_target = [1e11+2000, 0., 0., 0., 0., 0.]
    inputs = {"maximum_burn_s": 2., "initial_mass_kg": 2000., "dry_mass_kg": 500.,
              "mass_rate_kg_s": 1., "target_state_si": native_target,
              "context": {"initial_state": {"position_m": initial[:3], "velocity_m_s": initial[3:]},
                          "candidate": {"departure_epoch_tdb_s": 0., "arrival_epoch_tdb_s": 10.},
                          "environment": {"model_id": "artificial-only", "origin": "SSB", "orientation": "J2000"}},
              "native": {"repository": str(repo), "prior": {"source_sha256": {Path(p).name: d for p, d in physical.items()}},
                         "preflight": {"physical_source_sha256": physical, "resource_sha256": auxiliary["resource"], "conda_record_sha256": auxiliary["conda"]}}}
    bundle = {"inputs": inputs}
    basepoint = {"parameters": q[:6], "parameters_hex": qhex[:6], "controls": controls, "controls_hex": chex,
                 "phase_hex": 0.0.hex(), "profile": "tighter"}
    def row(index: int) -> dict[str, Any]:
        offset = (0., initial_difference, initial_difference+gap)[index]
        states = [initial]+[[1e11+float(i)+offset, 0., 0., 1000., 0., 0.] for i in range(1, 4)]
        residual = [a-b for a, b in zip(states[-1], native_target)]
        return {**basepoint, "profile": IDS[index], "actual_profile": IDS[index], "outcome": "completed",
                "reason": None, "boundary_states_si": states, "boundary_masses_kg": [2000., 1999.9, 1999.9, 1999.8],
                "final_state_si": states[-1], "final_mass_kg": 1999.8,
                "settings": _recipe(index), "control_attempts": 1, "attempted_arcs": 3, "completed_arcs": 3,
                "boundary_epochs_tdb_s": [0., .1, 9.9, 10.],
                "boundary_labels": ["departure-ignition", "departure-cutoff", "arrival-ignition", "arrival-cutoff"],
                "checked_state_count": 12, "check_coverage": ("Checks count repeated evaluations, not unique epochs: pre-arc states, "
                                   "custom full-step termination evaluations within the arc, and saved native "
                                   "history including endpoints. No RK minor-stage or continuous-interval "
                                   "guarantee; between-check impacts, small bodies and debris are not excluded."),
                "progress": {"attempted_arcs": 3, "completed_arcs": 3, "continuous_safety_verified": False},
                "checked_arc_count": 3, "environment_inventory": inputs["context"]["environment"],
                "event_coverage": {"checked_arc_count": 3, "complete": True, "coverage_interval_tdb_s": [0., 10.], "source": "existing-three-arc-composer"},
                "residual_si": residual, "scaled_residual": [v/s for v, s in zip(residual, [1000.]*3+[.01]*3)]}
    profiles = [row(i) for i in range(3)]
    archived = deepcopy(profiles[0])
    archived["profile"] = archived["actual_profile"] = "tighter"
    selected = {"row": {**archived, "role": "objective"}, "observation": {"q_hex": qhex, "raw_z_hex": [0.0.hex()]*7,
                "phase0_hex": 0.0.hex(), "phase_hex": 0.0.hex(), "target_state_si": target}}
    selected_raw = _raw({"payload": selected})
    selected_ref = {"path": "selected.json", "sha256": sha256(selected_raw).hexdigest()}
    returned = {"selected": selected_ref, "q_hex": qhex, "raw_z_hex": [0.0.hex()]*7, "optimizer": {"x_hex": [0.0.hex()]*7}}
    returned_ref = {"path": "returned.json", "sha256": sha256(_raw({"payload": returned})).hexdigest()}
    continuous = _zip(tmp_path/"continuous.zip", {
        "run/science/input.json": bundle, "run/science/plan.json": {"center_q_hex": qhex},
        "run/science/result.json": {"selected": selected_ref, "optimizer": returned_ref},
        "run/science/selected.json": {"payload": selected}, "run/science/returned.json": {"payload": returned},
        "run/admission-request.json": {"source_sha256": old, "scipy_source_sha256": auxiliary["scipy"]}})
    archived_ref = {"path": "row.json", "sha256": sha256(_raw(archived)).hexdigest()}
    paired = _zip(tmp_path/"paired.zip", {"run/row.json": archived, "run/result.json": {
        "process_passed": True, "tighter_repeat_exact": True, "first_error": None, "qualification_only": True,
        "rows": [archived_ref, archived_ref]}})
    evidence = _zip(tmp_path/"qualification.zip", {"artificial.json": {"qualification_only": True}})
    qualification = {"schema": "ariadna-precision-campaign-qualification-v1", "status": "qualified-for-retained-calculation",
        "qualification_only": True, "retained_campaign_executed": False,
        "required_full": {"exit_code": 0, "first_error": None, "checkout_frozen": True, "runtime_source_sha256": current},
        "lane_counts": {"portable": 10218, "live": 434},
        "checks": {name: True for name in ("ruff", "strict", "cold", "native_oracles", "retained_static")},
        "evidence": {**evidence, "bytes": Path(evidence["path"]).stat().st_size, "members": 2},
        "runtime_source_sha256": current, "qualified_scipy_source_sha256": auxiliary["scipy"],
        "ancestral_runtime_source_sha256": old, "numerical_source_sha256": numerical,
        "new_runtime_modules": ["research_precision_profiles.py", "research_precision_campaign.py", "research_precision_audit.py"],
        "p3_qualified": False, "qualified_profile_ids": IDS,
        "native_qualification": {"qualified_profile_ids": IDS, "p3_qualified": False}}
    qpath = tmp_path/"qualification.json"
    qref = _put(qpath, qualification)
    qref["path"] = str(qpath)
    request = {"schema": "ariadna-precision-campaign-request-v1", "data_profile": "synthetic-qualification", "repository": str(repo),
               "continuous_source": continuous, "paired_source": paired, "qualification": qref}
    data = {"schema": "ariadna-precision-campaign-input-v1", "request": request, "bundle": bundle,
            "saved_p0": archived, "selected": selected, "qualification": qualification, "sources": sources}
    plan = {"schema": "ariadna-precision-campaign-plan-v1", "profile_ids": IDS, "settings": {name: _recipe(i) for i, name in enumerate(IDS)},
            **selected["observation"], "controls_hex": chex, "p3_qualified": False,
            "units": {"origin": "SSB", "orientation": "J2000", "time_scale": "TDB seconds since J2000",
                      "position": "m", "velocity": "m/s", "mass": "kg"}}
    _put(directory/"request.json", request)
    iref, pref = _put(directory/"input.json", data), _put(directory/"plan.json", plan)
    frozen = {"head": "artificial", "status": "", "files": {}}
    before, after = [_put(directory/name, frozen) for name in ("frozen-before.json", "frozen-after.json")]
    pins = {**current, **auxiliary["scipy"], **auxiliary["resource"], **auxiliary["conda"]}
    for name in ("pinned-before.json", "pinned-after.json"):
        _put(directory/name, pins)
    records = []
    for index, repeat in ((0, 0), (1, 0), (1, 1), (2, 0), (2, 1)):
        point = {**basepoint, "profile": IDS[index]}
        records += [{"kind": "attempt", "payload": {"profile_id": IDS[index], "repeat_index": repeat, "point": point}},
                    {"kind": "row", "payload": {"row": deepcopy(profiles[index]), "error": None}}]
        if index == 0:
            records.append({"kind": "parity", "payload": {"passed": True}})
    d0, d1 = _metrics(profiles[0], profiles[1]), _metrics(profiles[1], profiles[2])
    contracts = gap < initial_difference if initial_difference > 10 else gap <= 10
    passed = contracts and gap <= 10
    stop_reason = "point-consistency" if passed else "noncontraction" if not contracts else "qualified-floor"
    records.append({"kind": "decision", "payload": {"pair_index": 1, "d_k": d1, "previous_d_k": d0,
                    "contracting": contracts, "repeats_exact": True, "passed": passed,
                    "stop_reason": stop_reason}})
    result = {"schema": "ariadna-precision-campaign-result-v1", "status": "completed",
              "termination": stop_reason, "first_error": None, "qualification_only": True,
              "input_sha256": iref["sha256"], "plan_sha256": pref["sha256"],
              "counters": {"evaluations_attempted": 5, "control_attempts": 5, "attempted_arcs": 15, "completed_arcs": 15},
              "p0_parity": True, "repeats_exact": {IDS[1]: True, IDS[2]: True}, "p3_qualified": False,
              "point_consistency_established": passed, "final_resources_verified": True,
              "frozen_before": before, "frozen_after": after, "checkout_unchanged": True,
              "scientific_acceptance": False, "model_adopted": False, "continuous_safety_verified": False}
    _seal(directory, records, result)
    return directory, records, result


@pytest.mark.parametrize("gap, consistent", [(0., True), (1., True), (10., True), (20., False)])
def test_independent_affine_same_point_positive_and_negative_packets(tmp_path: Path, gap: float, consistent: bool) -> None:
    directory, _, _ = _campaign(tmp_path, gap=gap)
    checked = audit(directory)
    assert checked["passed"], checked
    assert checked["complete"] and checked["point_consistency_established"] is consistent
    assert checked["scientific_acceptance"] is False


@pytest.mark.parametrize("field,value", [
    ("settings", {}), ("controls_hex", [0.0.hex()]*6), ("boundary_epochs_tdb_s", [0., .1, 9., 10.]),
    ("event_coverage", {}), ("environment_inventory", {}), ("checked_state_count", True),
    ("progress", {}), ("control_attempts", True), ("final_mass_kg", 1998.),
    ("residual_si", [0.]*6), ("phase_hex", 1.0.hex()),
])
def test_rehashed_native_semantic_tamper_is_refused(tmp_path: Path, field: str, value: Any) -> None:
    directory, records, result = _campaign(tmp_path)
    records[4]["payload"]["row"][field] = value
    _seal(directory, records, result)
    assert audit(directory)["passed"] is False


@pytest.mark.parametrize("fault", ["early", "decision", "duplicate", "after-stop", "repeat"])
def test_rehashed_lifecycle_and_stop_tamper_is_refused(tmp_path: Path, fault: str) -> None:
    directory, records, result = _campaign(tmp_path)
    if fault == "early":
        records = records[:3]
        result["counters"] = {"evaluations_attempted": 1, "control_attempts": 1, "attempted_arcs": 3, "completed_arcs": 3}
        result["repeats_exact"] = {}
        result["point_consistency_established"] = False
    elif fault == "decision":
        records.insert(3, records[-1])
    elif fault == "duplicate":
        records.append(records[-1])
    elif fault == "after-stop":
        records.extend(deepcopy(records[3:5]))
    else:
        records[6]["payload"]["row"]["boundary_states_si"][1][0] += 1.
    _seal(directory, records, result)
    assert audit(directory)["passed"] is False


def test_self_supplied_old_ancestry_cannot_replace_pinned_capsule(tmp_path: Path) -> None:
    directory, _, result = _campaign(tmp_path)
    data = json.loads((directory/"input.json").read_text())
    path = next(p for p in data["sources"]["original_runtime_source_sha256"] if p.endswith("research.py"))
    data["sources"]["original_runtime_source_sha256"][path] = "0"*64
    data["sources"]["original_physical_source_sha256"][path] = "0"*64
    result["input_sha256"] = _put(directory/"input.json", data)["sha256"]
    _put(directory/"result.json", result)
    assert audit(directory)["passed"] is False


def test_auditor_calls_no_scientific_or_producer_import(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    directory, _, _ = _campaign(tmp_path)
    original = builtins.__import__
    def guarded(name: str, *args: Any, **kwargs: Any) -> Any:
        assert not any(part in name for part in ("tudat", "numpy", "scipy", "research_precision_profiles", "research_precision_campaign"))
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", guarded)
    assert audit(directory)["passed"]


def test_hash_chain_tamper_and_missing_record_are_refused(tmp_path: Path) -> None:
    directory, _, _ = _campaign(tmp_path)
    path = directory/"records/000000000003.json"
    value = json.loads(path.read_text())
    value["previous_sha256"] = "0"*64
    _put(path, value)
    assert audit(directory)["passed"] is False
    path.unlink()
    assert audit(directory)["passed"] is False


def test_zero_work_preflight_refusal_is_valid_partial_evidence(tmp_path: Path) -> None:
    directory, records, result = _campaign(tmp_path)
    (directory/"input.json").unlink()
    (directory/"plan.json").unlink()
    result.update(status="failed", termination="failed", first_error="source refused", input_sha256=None,
                  plan_sha256=None, point_consistency_established=False, p0_parity=False, repeats_exact={})
    result["counters"] = {name: 0 for name in result["counters"]}
    _seal(directory, [{"kind": "failure", "payload": {"error": "source refused", "exception_type": "ValueError"}}], result)
    checked = audit(directory)
    assert checked["passed"] and not checked["complete"]
    result["first_error"] = "later invented preflight error"
    _put(directory/"result.json", result)
    assert audit(directory)["passed"] is False


@pytest.mark.parametrize("before,after,contracts", [(1., 1., True), (1., 2., True), (1., 20., False), (100., 100., False), (100., 101., False)])
def test_contraction_preserves_resolved_groups_and_strictly_decreases_unresolved(
    tmp_path: Path, before: float, after: float, contracts: bool,
) -> None:
    directory, _, _ = _campaign(tmp_path, initial_difference=before, gap=after)
    checked = audit(directory)
    assert checked["passed"], checked
    assert checked["decisions"][0]["contracting"] is contracts


@pytest.mark.parametrize("counter", [True, -1, "untyped"])
def test_malformed_native_counter_is_preserved_as_unknown_failed_work(tmp_path: Path, counter: Any) -> None:
    directory, records, result = _campaign(tmp_path)
    records = records[:2]
    records[1]["payload"].update(error="native counter refused")
    records[1]["payload"]["row"]["control_attempts"] = counter
    records.append({"kind": "failure", "payload": {"error": "native counter refused", "exception_type": "ValueError"}})
    result.update(status="failed", termination="failed", first_error="native counter refused", p0_parity=False,
                  repeats_exact={}, point_consistency_established=False)
    result["counters"] = {"evaluations_attempted": 1, "control_attempts": None, "attempted_arcs": 3, "completed_arcs": 3}
    _seal(directory, records, result)
    checked = audit(directory)
    assert checked["passed"] and not checked["complete"], checked
    result["counters"]["control_attempts"] = 0
    _put(directory/"result.json", result)
    assert audit(directory)["passed"] is False


def test_failed_partial_native_arc_and_original_first_error_are_retained(tmp_path: Path) -> None:
    directory, records, result = _campaign(tmp_path)
    records = records[:2]
    records[1]["payload"].update(error="original native failure")
    records[1]["payload"]["row"].update(outcome="aborted", attempted_arcs=1, completed_arcs=0)
    records.append({"kind": "failure", "payload": {"error": "original native failure", "exception_type": "RuntimeError"}})
    result.update(status="failed", termination="failed", first_error="original native failure", p0_parity=False,
                  repeats_exact={}, point_consistency_established=False)
    result["counters"] = {"evaluations_attempted": 1, "control_attempts": 1, "attempted_arcs": 1, "completed_arcs": 0}
    _seal(directory, records, result)
    assert audit(directory)["passed"]
    result["first_error"] = "later invented error"
    _put(directory/"result.json", result)
    assert audit(directory)["passed"] is False


def test_plan_cannot_promote_unqualified_p3_even_with_rehashed_input(tmp_path: Path) -> None:
    directory, _, result = _campaign(tmp_path)
    plan = json.loads((directory/"plan.json").read_text())
    plan["p3_qualified"] = True
    result["p3_qualified"] = True
    result["plan_sha256"] = _put(directory/"plan.json", plan)["sha256"]
    _put(directory/"result.json", result)
    assert audit(directory)["passed"] is False


def test_checked_state_count_remains_diagnostic_with_exact_boundary_repeat(tmp_path: Path) -> None:
    directory, records, result = _campaign(tmp_path)
    records[6]["payload"]["row"]["checked_state_count"] += 1
    _seal(directory, records, result)
    checked = audit(directory)
    assert checked["passed"] and checked["point_consistency_established"], checked


def test_initial_mass_operand_is_exact_even_inside_mass_ledger_gate(tmp_path: Path) -> None:
    directory, records, result = _campaign(tmp_path)
    records[4]["payload"]["row"]["boundary_masses_kg"][0] -= 5e-7
    _seal(directory, records, result)
    checked = audit(directory)
    assert checked["passed"] is False
    assert "exact initial mass operand" in checked["first_error"]


@pytest.mark.parametrize('manifest_key', ['member_manifest', 'members'])
def test_capsule_manifest_versions_preserve_member_integrity(tmp_path: Path, manifest_key: str) -> None:
    from space_nav import research_precision_audit as independent
    from space_nav import research_precision_campaign as producer
    reference = _zip(tmp_path/'version.zip', {'data.json': {'saved': True}}, manifest_key=manifest_key,
        manifest_schema='ariadna-0405-remaining-precision-evidence-v1' if manifest_key == 'members' else None)
    expected = _raw({'saved': True})
    assert producer._capsule(reference, {})['data.json'] == expected
    assert independent._capsule(reference)['data.json'] == expected


@pytest.mark.parametrize('manifest_key', ['member_manifest', 'members'])
@pytest.mark.parametrize('fault', ['missing', 'both', 'nondict', 'entry-nondict', 'entry-fields',
    'boolean-size', 'wrong-size', 'wrong-hash', 'missing-entry', 'extra-entry'])
def test_capsule_manifest_versions_refuse_ambiguous_or_malformed_maps(tmp_path: Path, manifest_key: str, fault: str) -> None:
    from space_nav import research_precision_audit as independent
    from space_nav import research_precision_campaign as producer
    path = tmp_path/'invalid.zip'
    reference = _zip(path, {'data.json': {'saved': True}}, manifest_key=manifest_key)
    with zipfile.ZipFile(path) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    document = json.loads(members['manifest.json'])
    manifest = document[manifest_key]
    if fault == 'missing':
        document.pop(manifest_key)
    elif fault == 'both':
        document['members' if manifest_key == 'member_manifest' else 'member_manifest'] = deepcopy(manifest)
    elif fault == 'nondict':
        document[manifest_key] = []
    elif fault == 'entry-nondict':
        manifest['data.json'] = []
    elif fault == 'entry-fields':
        manifest['data.json'].pop('sha256')
    elif fault == 'boolean-size':
        manifest['data.json']['bytes'] = True
    elif fault == 'wrong-size':
        manifest['data.json']['bytes'] += 1
    elif fault == 'wrong-hash':
        manifest['data.json']['sha256'] = '0'*64
    elif fault == 'missing-entry':
        manifest.clear()
    else:
        manifest['absent.json'] = deepcopy(manifest['data.json'])
    members['manifest.json'] = _raw(document)
    with zipfile.ZipFile(path, 'w') as archive:
        for name, raw in members.items():
            archive.writestr(name, raw)
    reference['sha256'] = sha256(path.read_bytes()).hexdigest()
    with pytest.raises(ValueError):
        producer._capsule(reference, {})
    with pytest.raises(ValueError):
        independent._capsule(reference)

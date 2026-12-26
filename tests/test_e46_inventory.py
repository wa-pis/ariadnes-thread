"""Descriptive current-source pins never confer frozen E45 mission authority."""

from __future__ import annotations

from copy import deepcopy
import gzip
import json
from pathlib import Path
import platform
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_native_epoch.continuation_inventory import (
    COLLECTORS, DYNAMIC_COLLECTOR, current_inventory,
)
from space_nav.research_native_epoch.ignition_entry import compatibility


def artificial_inputs(tmp_path: Path) -> tuple[Any, dict[str, Any]]:
    for name in (*COLLECTORS, DYNAMIC_COLLECTOR):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# Artificial collector {name}\n")
    inputs = {"sources": {"src/space_nav/artificial.py": "a" * 64},
              "runtime": {"id": "artificial-no-science"}}
    boundary = SimpleNamespace(inputs=lambda repo: deepcopy(inputs),
                               archive=lambda repo: SimpleNamespace(sha256="b" * 64))
    bundle = {"design_sha256": "c" * 64, "plan": {"manufactured": True},
              "source_receipts": {"saved": "d" * 64},
              "installed_source_binary_sha256": {"native": "e" * 64},
              "native_control_inputs_sha256": "f" * 64}
    return boundary, bundle


def test_current_inventory_records_exact_bytes_without_historical_admission(tmp_path: Path) -> None:
    boundary, bundle = artificial_inputs(tmp_path)
    expected = current_inventory(tmp_path, boundary, bundle)
    assert expected == {
        "inputs": boundary.inputs(tmp_path), "archive_sha256": "b" * 64,
        "design_sha256": "c" * 64, "plan_sha256": digest(bundle["plan"]),
        "retained_inputs_sha256": {"saved": "d" * 64},
        "installed_source_binary_sha256": {"native": "e" * 64},
        "native_control_inputs_sha256": "f" * 64,
        "collector_source_sha256": {name: file_sha256(tmp_path / name) for name in COLLECTORS},
        "dynamic_collector_source_sha256": {DYNAMIC_COLLECTOR: file_sha256(tmp_path / DYNAMIC_COLLECTOR)}}
    assert not any(key in expected for key in (
        "source_compatibility", "qualified", "reviewed", "execution_authority"))


def test_current_inventory_updates_collector_identity_without_relabeling(tmp_path: Path) -> None:
    boundary, bundle = artificial_inputs(tmp_path)
    before = current_inventory(tmp_path, boundary, bundle)
    path = tmp_path / COLLECTORS[0]
    path.write_text("# Different artificial collector\n")
    after = current_inventory(tmp_path, boundary, bundle)
    assert after["collector_source_sha256"][COLLECTORS[0]] != before["collector_source_sha256"][COLLECTORS[0]]
    assert after["collector_source_sha256"][COLLECTORS[1]] == before["collector_source_sha256"][COLLECTORS[1]]
    assert after["inputs"] == before["inputs"]


def test_frozen_e45_compatibility_rejects_later_continuation_sources() -> None:
    previous = {"src/space_nav/artificial.py": "a" * 64}
    current = previous | {"src/space_nav/research_native_epoch/continuation_inventory.py": "b" * 64}
    bundle = {"prior_E44_qualification": {"inputs": {"sources": previous}},
              "original_base": {"manifest": {"sources": previous}}}
    with pytest.raises(ValueError, match="E45 unrelated executable source change"):
        compatibility(current, bundle)


@pytest.mark.parametrize("damage", ["missing", "linked"])
def test_collector_identity_requires_regular_unlinked_bytes(tmp_path: Path, damage: str) -> None:
    boundary, bundle = artificial_inputs(tmp_path)
    path = tmp_path / COLLECTORS[0]
    path.unlink()
    if damage == "linked":
        target = tmp_path / "elsewhere"
        target.write_text("# Synthetic symlink target\n")
        path.symlink_to(target)
    with pytest.raises(ValueError, match="(linked|missing) diagnostic input"):
        current_inventory(tmp_path, boundary, bundle)


@pytest.mark.parametrize("sources", [{}, {"elsewhere.py": "a" * 64},
                                     {"src/space_nav/artificial.py": "bad"}])
def test_current_inventory_rejects_malformed_sources(tmp_path: Path, sources: dict[str, str]) -> None:
    boundary, bundle = artificial_inputs(tmp_path)
    boundary.inputs = lambda repo: {"sources": sources, "runtime": {}}
    with pytest.raises(ValueError, match="E46 malformed current"):
        current_inventory(tmp_path, boundary, bundle)


def dynamic_manufactured_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    """Change manufactured commands across an hour, preserving mission dates.

    This is qualification data only. It never grants a changed scientific
    candidate, source review or a retained campaign dispatch.
    """
    import math

    from space_nav.research_native_epoch.ignition_contract import trial_plan

    updated = deepcopy(bundle)
    trial = updated["trial"]
    controls = list(map(float.fromhex, trial["controls_hex"]))
    controls[2], controls[5] = 5000.0, 1000.0
    epochs = list(map(float.fromhex, trial["epochs"]))
    epochs[1], epochs[3] = epochs[0]+controls[2], epochs[-1]-controls[5]
    trial["controls_hex"] = [x.hex() for x in controls]
    trial["epochs"] = [x.hex() for x in epochs]
    trial["time_margins_s"] = [b-a for a, b in zip(epochs, epochs[1:], strict=False)]
    trial["elevation_margins_rad"] = [math.pi/2-abs(controls[k]) for k in (1, 4)]
    vehicle = updated["native_control_inputs"]["fixture"]["spacecraft"]
    rate = float.fromhex(vehicle["max_thrust_n"]["binary64"])/(9.80665*float.fromhex(vehicle["isp_s"]["binary64"]))
    trial["analytic_reserve_kg"] = (float.fromhex(vehicle["initial_mass_kg"]["binary64"])
        - float.fromhex(vehicle["dry_mass_kg"]["binary64"])-rate*(controls[2]+controls[5]))
    updated["plan"] = trial_plan(trial)
    return updated


def test_dynamic_manufactured_plan_crosses_hour_and_keeps_fixed_scope() -> None:
    from ignition_ci_admission import static_ignition_operands
    from space_nav.research_native_epoch.ignition_contract import CONTROL_INPUTS_PATH, validate_segment

    repo = Path(__file__).resolve().parents[1]
    fixed, _ = static_ignition_operands(repo)
    bundle = {"trial": fixed["trial"], "plan": fixed,
              "native_control_inputs": json.loads((repo / CONTROL_INPUTS_PATH).read_bytes())}
    updated = dynamic_manufactured_bundle(bundle)
    plan, trial = updated["plan"], updated["trial"]
    assert [trial["epochs"][i] for i in (0, 2, 4)] == [fixed["trial"]["epochs"][i] for i in (0, 2, 4)]
    first_transit = next(s["index"] for s in plan["segments"] if s["origin_slot"] == 3)
    assert first_transit != 25 and first_transit > 1
    assert plan["segments"][-1]["end_epoch_tdb_s_hex"] != fixed["segments"][-1]["end_epoch_tdb_s_hex"]
    assert plan["segments"][-1]["endpoint_kind"] == "final-same-hour-even"
    with pytest.raises(ValueError):
        validate_segment(plan["segments"][first_transit])


@pytest.mark.live
@pytest.mark.skipif(platform.system() != "Darwin" or platform.machine() != "arm64", reason="pinned native Time ABI")
def test_dynamic_native_prefix_origin_transition_and_final_partial(tmp_path: Path) -> None:
    """Reused manufactured controller prefix plus native final-partial controls.

    This case complements the one complete fixed-plan package. It does not
    repeat its 8796 arcs and cannot qualify a complete changed mission by itself.
    """
    import resource
    import time

    import test_research_ignition_native as collector
    from space_nav.research_native_epoch import capture, ignition_workflow
    from space_nav.research_native_epoch.ignition_contract import CONTINUATION_METHOD_ID
    from space_nav.research_native_epoch.ignition_controls_audit import audit_primitive
    from space_nav.research_native_epoch.continuation_qualification import audit_dynamic_qualification, manufactured_plan
    from space_nav.research_native_epoch.ladder_entry import bridge

    repo = Path(__file__).resolve().parents[1]
    bundle = ignition_workflow.NativeBoundary.saved(repo)
    data = collector.controls(bundle)
    changed = dynamic_manufactured_bundle(bundle)
    expected = current_inventory(repo, ignition_workflow.NativeBoundary(), bundle)
    authority = bridge(bundle["prior_E43_qualification"]["terminal_bridge"], bundle)
    plan = changed["plan"]
    assert plan == manufactured_plan(bundle)
    first_transit = next(s["index"] for s in plan["segments"] if s["origin_slot"] == 3)
    assert first_transit != 25
    root = tmp_path / "dynamic-native-controls"
    root.mkdir()
    collector._write(root / "plan.json", plan)
    process = {"attempted_native_arcs": 0, "returned_native_arcs": 0,
               "first_error": None, "unexpected_error": None,
               "dependency_capture_errors": [], "primitive_controls": 0}
    profiles: list[dict[str, Any]] = []
    started, cpu = time.monotonic(), time.process_time()
    try:
        collector._controller_profiles(root, data, changed, expected["inputs"]["sources"],
            authority, process, profiles, dynamic=True, stop_after=first_transit+1)
    except BaseException as fault:
        process["unexpected_error"] = collector._error(fault)
        raise
    finally:
        process.update(elapsed_s=time.monotonic()-started, cpu_s=time.process_time()-cpu,
            maximum_process_rss_to_date_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        collector._write(root / "process.json", process)
        collector._write(root / "profiles.json", {"profiles": profiles})
    primitives: list[dict[str, Any]] = []
    segment = plan["segments"][-1]
    assert segment["endpoint_kind"] == "final-same-hour-even"
    for profile in plan["profiles"]:
        for kind in ("time", "zero-ode"):
            folder = root / f"{profile}-final-{kind}"
            folder.mkdir()
            (folder / "epoch-capture").mkdir()
            identity = {"stage": "E45.2", "kind": collector.CLOCK_METHOD,
                "frozen_inputs_sha256": collector.CONTROL_SHA,
                "source_sha256": expected["inputs"]["sources"],
                "terminal_bridge_sha256": authority["canonical_record_sha256"]}
            with capture.CaptureSession(folder / "epoch-capture", identity,
                    qualifier=lambda: bundle["clock"], terminal=True) as session:
                # This isolated capture has ordinal zero and exact plan-bound
                # segment_index; it claims no fictional prior captures.
                item = collector._clock_control(folder, data, kind, segment, None,
                    session, 0, expected["inputs"]["sources"], authority, profile)
                publication = collector._write_gzip(folder / "control.json.gz", item)
                primitives.append({"kind": kind, "profile": profile,
                    "path": str(Path(publication["path"]).relative_to(root)),
                    "sha256": publication["sha256"]})
                # audit_primitive is plan-bound and accepts the separately
                # recorded ordinal, not a fictional sequence of prior captures.
                proof = audit_primitive(item, kind=kind, ordinal=0, segment=segment,
                    outside=None, profile=profile, frozen=data,
                    frozen_sha256=collector.CONTROL_SHA,
                    sources=expected["inputs"]["sources"], bridge=authority,
                    admitted_plan=plan)
                assert proof["qualified"] is True, (CONTINUATION_METHOD_ID, proof)
                collector._write(folder / "proof.json", proof)
                process["primitive_controls"] += 1
            collector._write(folder / "capture.json", session.evidence())
    process.update(elapsed_s=time.monotonic()-started, cpu_s=time.process_time()-cpu,
        maximum_process_rss_to_date_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    collector._write(root / "process.json", process)
    files = {path.relative_to(root).as_posix(): {"bytes": path.stat().st_size,
             "sha256": file_sha256(path)} for path in sorted(root.rglob("*")) if path.is_file()}
    manifest = {"schema": "ariadna-e46-dynamic-native-pack-v1", "files": files,
        "source_sha256": expected["inputs"]["sources"],
        "collector_source_sha256": expected["collector_source_sha256"] | expected["dynamic_collector_source_sha256"],
        "installed_sha256": bundle["native_control_installed_sha256"],
        "frozen_inputs_sha256": bundle["native_control_inputs_sha256"],
        "plan_sha256": digest(plan), "qualification_only": True,
        "full_mission_claim": False, "profiles": profiles, "primitive_controls": primitives}
    collector._write(root / "manifest.json", manifest)
    archive = tmp_path / "dynamic-native-controls.tar.gz"
    descriptor = collector.pack(root, archive, manifest)
    collector._write(tmp_path / "dynamic-native-controls-pack.json", descriptor)
    verdict = audit_dynamic_qualification(tmp_path, descriptor, bundle, expected, authority)
    collector._write(tmp_path / "dynamic-native-controls-audit.json", verdict)
    assert verdict["qualified"] is True, verdict


def artificial_dynamic_pack(tmp_path: Path, *, supplied: tuple[Path, dict[str, Any], dict[str, Any], dict[str, Any]] | None = None
                            ) -> tuple[Path, dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Detached manufactured operands for both prefix and isolated partials."""
    from fractions import Fraction

    from ignition_entry_data import at, capsule, fixture_arc, gate, primitive, put, synthetic_bundle, total, _native
    from space_nav.research_native_epoch import ignition_audit
    from space_nav.research_native_epoch.continuation_qualification import STOP, manufactured_plan
    from space_nav.research_native_epoch.ignition_contract import CONTINUATION_METHOD_ID
    from space_nav.research_native_epoch.ignition_controls_audit import _base
    from space_nav.research_native_epoch.ladder_entry import bridge
    from test_native_epoch_entry import tnw_admission
    import test_research_ignition_native as collector

    if supplied is None:
        bundle, raw_bridge = synthetic_bundle(tmp_path)
        authority = bridge(raw_bridge, bundle)
        repo = tmp_path / "repo"
        boundary, _ = artificial_inputs(repo)
        sources = {"src/space_nav/trajectory.py": "485a03da76665c9e511b3bc345fc5a640b08e3862ace878af32dcfa1e93cb61a",
                   "src/space_nav/research_e33/tnw_capture.py": "b"*64}
        boundary.inputs = lambda path: {"sources": sources, "runtime": {}}
        expected = current_inventory(repo, boundary, bundle)
    else:
        repo, bundle, expected, authority = supplied
        sources = expected["inputs"]["sources"]
    plan, frozen = manufactured_plan(bundle), bundle["native_control_inputs"]
    count = next(x["index"] for x in plan["segments"] if x["origin_slot"] == 3)+1
    assert count < 26
    changed = deepcopy(bundle)
    changed.update(plan=plan, trial=plan["trial"])
    base = _base(frozen)
    base["seed"]["resources"] = {"qualification_sha256": bundle["native_control_inputs_sha256"]}
    root = tmp_path / "raw"
    root.mkdir()
    profiles, primitives = [], []

    def retain(name: str, data: Any) -> dict[str, Any]:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if name.endswith(".gz"):
            from space_nav.research_e31.tnw_refusal_contract import encode
            path.write_bytes(gzip.compress(encode(data), mtime=0))
        else:
            put(path, data)
        return {"path": name, "sha256": file_sha256(path)}

    for profile in plan["profiles"]:
        invocation = {"stage": "E45.2", "kind": frozen["fixture"]["model_id"], "profile": profile,
            "frozen_inputs_sha256": bundle["native_control_inputs_sha256"], "source_sha256": sources,
            "clock": bundle["clock"], "plan_sha256": digest(plan),
            "terminal_bridge_sha256": authority["canonical_record_sha256"], "method_id": CONTINUATION_METHOD_ID}
        observations, origins, boundaries, previous = [], {}, [], None
        for segment in plan["segments"][:count]:
            index, slot = segment["index"], segment["origin_slot"]
            install = slot not in origins
            # Reuse the old detached analytic generator, explicitly providing
            # the changed logical origin's zero local position at installation.
            supplied = previous
            if install and index not in (0, 1, 25):
                assert previous is not None
                origins[slot] = previous["end"][:3]
                supplied = deepcopy(previous)
                supplied["local_end_si_hex"] = [0.0.hex()]*3+previous["end"][3:]
            arc = fixture_arc(base, changed, profile, segment, supplied, origins)
            if index:
                arc["origin_action"] = "install" if install else "reuse"
            scope = ignition_audit.scope(segment, profile, arc, origins[slot], "end", method_id=CONTINUATION_METHOD_ID)
            first, last = at(float.fromhex(segment["start_epoch_tdb_s_hex"])), at(float.fromhex(segment["end_epoch_tdb_s_hex"]))
            h, remainder = last["full_periods"], float.fromhex(last["seconds_into_period_hex"])
            predecessor = _native(h-1, 3599.5) if remainder == 0 else _native(h, remainder-.5)
            gates = [gate(scope | {"boundary": "start"}, invocation, 3*index, first, float(total(first)), native_start=True),
                     gate(scope | {"boundary": "start"}, invocation, 3*index+1, first, float(total(first))),
                     gate(scope, invocation, 3*index+2, last, float(total(last)))]
            middle = list(arc["local_entry_si_hex"])
            dt = total(predecessor)-total(first)
            if index:
                middle[:3] = [float(Fraction(float.fromhex(middle[i]))+Fraction(float.fromhex(middle[i+3]))*dt).hex()
                              for i in range(3)]
            else:
                seed = base["seed"]
                rate = float.fromhex(seed["thrust_n_hex"])/(9.80665*float.fromhex(seed["isp_s_hex"]))
                middle[-1] = (float.fromhex(arc["entry"][-1])-rate*float(dt)).hex()
                boundaries.append({"label": "departure-ignition", "epoch_tdb_s_hex": segment["start_epoch_tdb_s_hex"],
                    "state_si_hex": arc["entry"][:6], "mass_kg_hex": arc["entry"][-1]})
            boundaries.append({"label": "departure-cutoff" if index == 0 else segment["name"],
                "epoch_tdb_s_hex": segment["end_epoch_tdb_s_hex"],
                "state_si_hex": arc["end"][:6], "mass_kg_hex": arc["end"][-1]})
            cap = capsule(scope, invocation, index, profile, arc["history"],
                [arc["local_entry_si_hex"], middle, arc["local_end_si_hex"]],
                predecessor, last, gates[-1], coast=index != 0)
            keys = [first, predecessor, last]
            dependency = {"profile": profile, "index": index,
                "constructor_outputs": frozen["fixture"]["environment_dependencies"]["outputs"],
                "history": [{"native": key, "state_si_hex": frozen["fixture"]["body_states_si_hex"]["Moon"]} for key in keys],
                "state_history_count": len(keys), "state_native_keys": keys}
            item = {"profile": profile, "segment": segment, "arc": arc, "identity": invocation,
                    "capsule": cap, "epoch_witnesses": gates, "native_dependency": dependency}
            observations.append({"index": index, **retain(f"{profile}/{index:08d}.json.gz", item)})
            previous = ignition_audit.compact(arc)
        admission = tnw_admission(base, plan["trial"])
        admission.update(profile=profile, evaluation_ordinal=plan["profiles"].index(profile),
            inputs_sha256=digest({"fixture": frozen["fixture"],
            "inputs_sha256": bundle["native_control_inputs_sha256"]}),
            guidance_sha256=sources["src/space_nav/trajectory.py"],
            recorder_sha256=sources["src/space_nav/research_e33/tnw_capture.py"])
        error = {"type": "ValueError", "message": STOP, "stage": plan["segments"][count-1]["name"]}
        first_error = {"profile": profile, "arc": error["stage"], "native_arc_started": True,
                       "causes": [{"type": "ValueError", "message": STOP}], "partial_boundaries": boundaries}
        row = {"profile": profile, "status": "blocked", "error": error,
            "attempted_arcs": count, "arc_records": count, "publication_errors": [],
            "capture": {"admissions": [admission], "first_error": first_error, "status": "armed", "sidecar_sha256": None},
            "budget": {"schema": "ariadna-e45-plan-budget-v1", "candidate_id": "d0004-t0001",
                "profile": profile, "plan_sha256": digest(plan), "control_attempts": 1,
                "propagation_evaluations": 1, "native_arc_propagations": count, "accepted_segments": count-1,
                "pending_index": count-1, "pending_dispatched": True, "stopped": True, "complete": False}}
        profiles.append({"profile": profile, "identity": invocation, "controller_row": row, "observations": observations})
        for kind in ("time", "zero-ode"):
            item = primitive(frozen, kind, 0, profile, sources, authority, segment=plan["segments"][-1])
            primitives.append({"kind": kind, "profile": profile, **retain(f"{profile}-{kind}/control.json.gz", item)})
            if kind == "zero-ode":
                retain(f"{profile}-{kind}/process-00.json", {"attempted_simulator_calls": 1,
                    "returned_simulator_calls": 1, "first_error": None})
    retain("process.json", {"attempted_native_arcs": 2*count, "returned_native_arcs": 2*count,
        "dependency_capture_errors": [], "first_error": profiles[0]["controller_row"]["error"],
        "unexpected_error": None, "primitive_controls": 4,
        "elapsed_s": 0.0, "cpu_s": 0.0, "maximum_process_rss_to_date_bytes": 0})
    files = {path.relative_to(root).as_posix(): {"bytes": path.stat().st_size, "sha256": file_sha256(path)}
             for path in sorted(root.rglob("*")) if path.is_file()}
    manifest = {"schema": "ariadna-e46-dynamic-native-pack-v1", "files": files,
        "source_sha256": sources, "collector_source_sha256": expected["collector_source_sha256"] | expected["dynamic_collector_source_sha256"],
        "installed_sha256": bundle["native_control_installed_sha256"],
        "frozen_inputs_sha256": bundle["native_control_inputs_sha256"], "plan_sha256": digest(plan),
        "qualification_only": True, "full_mission_claim": False, "profiles": profiles, "primitive_controls": primitives}
    put(root / "manifest.json", manifest)
    descriptor = collector.pack(root, repo / "dynamic-controls.tar.gz", manifest)
    return repo, descriptor, bundle, expected, authority


def test_independent_dynamic_audit_replays_artificial_prefix_and_isolated_final_partials(tmp_path: Path) -> None:
    from space_nav.research_native_epoch.continuation_qualification import audit_dynamic_qualification

    repo, descriptor, bundle, expected, authority = artificial_dynamic_pack(tmp_path)
    result = audit_dynamic_qualification(repo, descriptor, bundle, expected, authority)
    assert result["artifact_valid"] is result["qualified"] is result["capture_complete"] is True, result["first_error"]
    assert result["controller_arcs"] == 50 and result["primitive_controls"] == 4
    assert result["zero_ode_native_calls"] == 2
    assert result["full_mission_claim"] is result["physical_validation"] is result["target_closure"] is False


@pytest.mark.parametrize("damage", ["current-source", "collector", "bridge", "plan", "archive-byte"])
def test_dynamic_audit_refuses_changed_authority_and_raw_operands(tmp_path: Path, damage: str) -> None:
    from space_nav.research_native_epoch.continuation_qualification import audit_dynamic_qualification

    repo, descriptor, bundle, expected, authority = artificial_dynamic_pack(tmp_path)
    if damage == "current-source":
        expected["inputs"]["sources"]["src/space_nav/trajectory.py"] = "c"*64
    elif damage == "collector":
        expected["dynamic_collector_source_sha256"][DYNAMIC_COLLECTOR] = "d"*64
    elif damage == "bridge":
        authority["qualified"] = False
    elif damage == "plan":
        bundle["trial"]["epochs"][0] = float.fromhex(bundle["trial"]["epochs"][0]).__add__(1.0).hex()
    else:
        path = repo / descriptor["parts"][0]["path"]
        raw = path.read_bytes()
        path.write_bytes(raw[:-1]+bytes([raw[-1] ^ 1]))
    result = audit_dynamic_qualification(repo, descriptor, bundle, expected, authority)
    assert result["qualified"] is False and result["first_error"] is not None, result


@pytest.mark.parametrize("damage", ["mass", "local-carry", "native-key", "TNW-command", "extra-dispatch", "false-completion", "known-stop"])
def test_dynamic_audit_refuses_resealed_scientific_operands(tmp_path: Path, damage: str) -> None:
    import math

    from ignition_entry_data import put
    import test_research_ignition_native as collector
    from space_nav.research_e31.tnw_refusal_contract import encode
    from space_nav.research_native_epoch.continuation_qualification import audit_dynamic_qualification

    repo, _, bundle, expected, authority = artificial_dynamic_pack(tmp_path)
    root = tmp_path / "raw"
    manifest = json.loads((root / "manifest.json").read_bytes())
    profile = manifest["profiles"][0]
    if damage in ("mass", "local-carry", "native-key"):
        descriptor = profile["observations"][1]
        path = root / descriptor["path"]
        item = json.loads(gzip.decompress(path.read_bytes()))
        if damage == "mass":
            value = float.fromhex(item["arc"]["end"][-1])
            item["arc"]["end"][-1] = math.nextafter(value, math.inf).hex()
        elif damage == "local-carry":
            item["arc"]["local_entry_si_hex"][0] = (-0.0).hex()
        else:
            item["epoch_witnesses"][-1]["ordinal"] += 1
        path.write_bytes(gzip.compress(encode(item), mtime=0))
        descriptor["sha256"] = file_sha256(path)
        manifest["files"][descriptor["path"]] = {"bytes": path.stat().st_size, "sha256": file_sha256(path)}
    elif damage == "TNW-command":
        profile["controller_row"]["capture"]["admissions"][0]["command_sha256"] = "d"*64
    elif damage == "extra-dispatch":
        profile["controller_row"]["budget"]["native_arc_propagations"] += 1
    elif damage == "false-completion":
        profile["controller_row"]["status"] = "complete"
    else:
        profile["controller_row"]["capture"]["first_error"]["causes"][0]["message"] += " changed"
    put(root / "manifest.json", manifest)
    descriptor = collector.pack(root, repo / f"changed-{damage}.tar.gz", manifest)
    result = audit_dynamic_qualification(repo, descriptor, bundle, expected, authority)
    assert result["artifact_valid"] is result["qualified"] is False, result
    assert result["first_error"] is not None, result


def test_dynamic_qualification_cold_replay_imports_no_science(tmp_path: Path) -> None:
    import subprocess
    import sys

    from ignition_entry_data import put

    repo, descriptor, bundle, expected, authority = artificial_dynamic_pack(tmp_path)
    request = tmp_path / "cold-request.json"
    put(request, {"descriptor": descriptor, "bundle": bundle, "expected": expected, "authority": authority})
    program = """import json,sys
from pathlib import Path
from importlib.abc import MetaPathFinder
class Guard(MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in ('numpy','scipy','tudatpy','spiceypy'):
   raise AssertionError('forbidden scientific import: '+fullname)
sys.meta_path.insert(0,Guard())
try:
 from space_nav.research_native_epoch.continuation_qualification import audit_dynamic_qualification
 data=json.loads(Path(sys.argv[2]).read_bytes())
 result=audit_dynamic_qualification(Path(sys.argv[1]),data['descriptor'],data['bundle'],data['expected'],data['authority'])
 assert result['qualified'] is True,result
 assert result['controller_arcs']==50 and result['zero_ode_native_calls']==2
 print('dynamic-cold-replay:50/4/2;science-imports:0')
finally:
 assert not any(name.split('.')[0] in ('numpy','scipy','tudatpy','spiceypy') for name in sys.modules)
"""
    process = subprocess.run([sys.executable, "-IB", "-c", program, str(repo), str(request)],
        stdin=subprocess.DEVNULL, capture_output=True, check=False)
    assert process.returncode == 0, process.stderr.decode()
    assert process.stdout == b"dynamic-cold-replay:50/4/2;science-imports:0\n"

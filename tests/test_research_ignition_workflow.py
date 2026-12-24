"""Bounded E45 collection with artificial clock/data; no scientific dispatch."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from copy import deepcopy
import gzip
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import CaseData, digest, words
from space_nav.research_e37.inputs import read
from space_nav.research_native_epoch import capture, ignition_workflow as workflow
from space_nav.research_native_epoch.audit import _CLOCK
from space_nav.research_native_epoch.ignition_audit import audit_profile, compact, identity
from space_nav.research_native_epoch.ignition_budget import IgnitionBudget
from space_nav.research_native_epoch.ignition_contract import PLAN_PATH, PROFILE_IDS, TRIAL_PATH, profile_settings
from space_nav.research_orbit_audit import _binary_target
from test_native_checkpoint_entry import emit
from test_native_epoch_entry import tnw_admission
from test_native_terminal_entry import Time

REPO = Path(__file__).resolve().parents[1]


def artificial_arc(base: CaseData, bundle: CaseData, profile: str, segment: CaseData,
                   previous: CaseData | None) -> CaseData:
    """Stationary manufactured SI rows with original mass law and origin words."""
    seed, index = base["seed"], segment["index"]
    initial = [*seed["initial_state_si_hex"], seed["initial_mass_kg_hex"]]
    entry = initial if previous is None else previous["end"]
    at, end = [float.fromhex(segment[k]) for k in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex")]
    final = list(entry)
    if index == 0:
        rate = float.fromhex(seed["thrust_n_hex"])/(9.80665*float.fromhex(seed["isp_s_hex"]))
        final[-1] = (float.fromhex(entry[-1])-rate*(end-at)).hex()
    zero = 0.0.hex()
    center = entry[:3]
    local, local_end = [zero]*3+entry[3:], [zero]*3+final[3:]
    surfaces = base["manifest"]["forces"]["collision"]["surfaces"]

    def sample(word: str, vehicle: list[str]) -> CaseData:
        return {"epoch": word, "vehicle": vehicle, "kind": "history", "moon": [zero]*6,
                "mars": [zero]*6, "positions": {s["body"]: [zero]*3 for s in surfaces}}

    history = [sample(at.hex(), entry), sample(end.hex(), final)]
    origin = {"arc": "departure-burn" if index == 0 else "coast", "origin_position_m_hex": center,
              "origin_name": f"AriadnaResearchOrigin{segment['origin_slot']}",
              "initial_local_state_si_hex": local, "terminal_local_state_si_hex": local_end,
              "initial_epoch_tdb_s_hex": at.hex(), "terminal_epoch_tdb_s_hex": end.hex()}
    first, last = capture._snapshot(Time(at)), capture._snapshot(Time(end))
    slot = segment["origin_slot"]
    binding = None if index == 0 else {"name": f"AriadnaResearchOrigin{slot}", "index": slot,
        "origin_position_m_hex": center, "frame_origin": "SSB", "frame_orientation": "J2000",
        "constant_state_si_hex": center+[zero]*3, "lineage": "captured-at-installation-before-native-dispatch",
        "body_identity_checked": True, "ephemeris_identity_checked": True}
    return {"name": segment["name"], "segment": segment, "settings": profile_settings(profile, coast=index != 0),
        "entry": entry, "attempted": True, "complete": True,
        "native_epochs": [{"actual": t, "scheduled": t} for t in (at.hex(), end.hex())],
        "end": final, "origin": [origin], "checks": 2, "history": history, "last_admissible": history[-1],
        "first_rejected": None, "termination_samples": [], "local_entry_si_hex": local,
        "local_end_si_hex": local_end, "origin_action": "burn" if index == 0 else "install" if index in (1, 25) else "reuse",
        "origin_binding": binding, "native_handoff": {"previous_end": None if previous is None else previous["native_handoff"]["current_end"],
            "current_first": first, "current_end": last, "equal": None if previous is None else {
                "type": "builtins.bool", "status": "value", "value": True},
            "components_equal": None if previous is None else True}}


def fixture_data() -> tuple[CaseData, CaseData, CaseData, CaseData]:
    """Synthetic context/oracle, deliberately distinct from retained physics."""
    import json

    plan = json.loads(gzip.decompress((REPO/PLAN_PATH).read_bytes()))
    trial = read(REPO/TRIAL_PATH)
    zero = 0.0.hex()
    sources = {"src/space_nav/trajectory.py": "485a03da76665c9e511b3bc345fc5a640b08e3862ace878af32dcfa1e93cb61a"}
    goal = {"schema": "ariadna-e29-orbit-goal-v1", "boundary": "f0-free-mars-phase-v1",
        "epoch_tdb_s": float.fromhex(trial["epochs"][4]), "origin": "SSB", "orientation": "J2000",
        "time_scale": "TDB", "position_unit": "m", "velocity_unit": "m/s", "body_state_si": [0.0]*6,
        "semi_major_axis_m": 1e6, "eccentricity": 0.0, "inclination_rad": 0.0, "raan_rad": 0.0,
        "argument_of_periapsis_rad": 0.0, "gm_m3_s2": 1e6}
    seed = {"candidate_id": "d0004-t0001", "initial_state_si_hex": words((1e8, 2e8, 3e8, -100.0, -100.0, 0.0)),
        "initial_mass_kg_hex": 2000.0.hex(), "dry_mass_kg_hex": 500.0.hex(), "thrust_n_hex": 1.0.hex(),
        "isp_s_hex": 300.0.hex(), "goal": goal, "resources_sha256": "a"*64,
        "resources": {"qualification_sha256": "2"*64, "source_sha256": "b"*64, "force_resources_sha256": "c"*64}}
    rate = 1.0/(9.80665*300.0)
    base = {"seed": seed, "saved": {}, "cutoff": [], "mass_rate": rate.hex(), "runtime_tangent": (-1.0).hex(),
        "manifest": {"sources": sources, "head": "1"*40, "qualification_sha256": "2"*64,
            "runtime": {}, "forces": {"collision": {"surfaces": [
                {"body": name, "guard_radius_m": 1.0} for name in ("Moon", "Mars")]}}}}
    bundle: CaseData = {"plan": plan, "trial": trial, "design_sha256": "d"*64, "clock": deepcopy(_CLOCK),
        "original_base": deepcopy(base), "prior_E44_qualification": {"inputs": {"sources": sources}},
        "archived_burns": {}, "references": {}, "archived_rights": {}, "archived_observations": {}}
    burn = artificial_arc(base, bundle, PROFILE_IDS[0], plan["segments"][0], None)
    mass = float.fromhex(burn["end"][-1])-rate*(float.fromhex(trial["epochs"][4])-float.fromhex(trial["epochs"][3]))
    target, _ = _binary_target(goal, float.fromhex(trial["phase_hex"]))
    common = words(tuple(target)+(mass,))
    for role, profile in zip(("T2", "T3"), PROFILE_IDS, strict=True):
        bundle["archived_burns"][role] = artificial_arc(base, bundle, profile, plan["segments"][0], None)
        state = burn["end"]
        bundle["references"][role] = {"profile": profile, "burn_end7_hex": state,
            "day_end7_hex": state, "ignition_end7_hex": state,
            "reverse_entry7_hex": common, "reverse_ignition7_hex": state}
        sample = {"epoch": trial["epochs"][3], "vehicle": state, "moon": [zero]*6,
            "mars": [zero]*6, "positions": {name: [zero]*3 for name in ("Moon", "Mars")}}
        bundle["archived_rights"][role] = {"status": "complete", "error": None, "profile": profile,
            "role": role, "leg": "reverse", "entry": common, "end": state, "history": [sample]}
        bundle["archived_observations"][role] = {"eligible": True}
    compatibility = {"reviewed": True, "review_required": True, "review_sha256": "e"*64,
        "old_sources_sha256": digest(sources), "new_sources_sha256": digest(sources),
        "historical_case_sources_sha256": digest(sources), "changed": {}, "new": {}}
    request = {"qualified_head": "1"*40, "qualification_sha256": "2"*64,
        "terminal_bridge_sha256": "3"*64, "source_compatibility": compatibility}
    bridge = {"schema": "ariadna-native-terminal-bridge-audit-v1", "artifact_valid": True, "qualified": True,
        "direct_internal_observation": False, "inputs_schema": "ariadna-e43-frozen-native-control-inputs-v2",
        "qualification_backend": "seven-auxiliary-mass-coordinates-zero-rate-v1", "canonical_record_sha256": "3"*64}
    return bundle, base, request, bridge


class ArtificialBoundary:
    """Only evaluator/data are synthetic; original capture and proof APIs execute."""

    def __init__(self, base: CaseData, bundle: CaseData, *, stop_after: int | None = None,
                 prefix_mismatch: bool = False, cancel: bool = False, start_refusal: bool = False) -> None:
        self.base, self.bundle = base, bundle
        self.stop_after, self.prefix_mismatch, self.cancel = stop_after, prefix_mismatch, cancel
        self.start_refusal = start_refusal
        self.reached: list[int] = []

    def evaluate(self, setup: Any, saved: CaseData, profile: str, directory: Path,
                 retain: Callable[[int, CaseData], None], *, prefix_check: Any,
                 endpoint_check: Callable[[int, CaseData], None], cancelled: Callable[[], None]) -> CaseData:
        assert saved == self.bundle["trial"] and prefix_check is None
        budget = IgnitionBudget(self.base["seed"]["candidate_id"], plan=self.bundle["plan"], profile=profile)
        budget.begin_control()
        previous, error = None, None
        for segment in self.bundle["plan"]["segments"]:
            index = segment["index"]
            record = artificial_arc(self.base, self.bundle, profile, segment, previous)
            try:
                cancelled()
                budget.prepare_segment(segment)
                budget.begin_arc(first_in_evaluation=index == 0)
                self.reached.append(index)
                if self.start_refusal and index == 0:
                    from space_nav import research_propagation as propagation
                    from test_native_terminal_entry import stage

                    first = Time(float.fromhex(segment["start_epoch_tdb_s_hex"])+1.0)
                    last = Time(float.fromhex(segment["end_epoch_tdb_s_hex"]))
                    stage([first, last], [[float.fromhex(v) for v in record[key]]
                          for key in ("local_entry_si_hex", "local_end_si_hex")], record["settings"])
                    try:
                        propagation._exact_native_start_receipt([first, last],
                            float.fromhex(segment["start_epoch_tdb_s_hex"]), Time, record["name"])
                    except ValueError:
                        record.update(complete=False, native_epochs=None, end=None, local_end_si_hex=None,
                                      history=[], last_admissible=None, checks=0)
                        retain(index, record)
                        raise
                try:
                    emit(record)
                except Exception:
                    record.update(complete=False, native_epochs=None, end=None, local_end_si_hex=None)
                    retain(index, record)
                    raise
                if self.prefix_mismatch and index == 0:
                    record["checks"] += 1
                retain(index, record)
                if self.cancel:
                    (directory.parent.parent/"cancel.request").write_bytes(b"")
                endpoint_check(index, record)
                budget.accept_segment(segment)
                previous = compact(record)
                if self.stop_after is not None and index+1 == self.stop_after:
                    raise ValueError("manufactured evaluator refusal after accepted prefix")
            except BaseException as fault:
                budget.stop()
                if not isinstance(fault, Exception):
                    raise
                error = {"type": type(fault).__name__, "message": str(fault), "stage": segment["name"]}
                break
        admission = tnw_admission(self.base, saved)
        admission["profile"] = profile
        first = None if error is None else {"causes": [{k: error[k] for k in ("type", "message")}],
            "arc": error["stage"], "profile": profile, "native_arc_started": True}
        return {"profile": profile, "status": "complete" if error is None else "blocked",
            "attempted_arcs": budget.native_arc_propagations, "arc_records": len(self.reached),
            "capture": {"admissions": [admission], "first_error": first, "status": "armed", "sidecar_sha256": None},
            "error": error, "budget": budget.as_record()}


def collected(tmp_path: Path, *, count: int | None = 3, **options: Any) -> tuple[CaseData, ...]:
    bundle, base, request, bridge = fixture_data()
    root = tmp_path/"T2"
    root.mkdir()
    workflow._publish(root/"base.json", base)
    invocation = identity(request, base, bundle, PROFILE_IDS[0])
    boundary = ArtificialBoundary(base, bundle, stop_after=count, **options)
    result = workflow.collect_profile(root, tmp_path, bundle, base, None, boundary, invocation, bridge, None)
    return bundle, base, invocation, bridge, result


def test_one_active_scope_bounded_views_and_single_final_evidence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    active = maximum = evidence_calls = 0
    original_bind, original_evidence = capture.CaptureSession.bind_arc, capture.CaptureSession.evidence

    @contextmanager
    def bind(self: capture.CaptureSession, *args: Any, **kwargs: Any) -> Iterator[None]:
        nonlocal active, maximum
        active += 1
        maximum = max(maximum, active)
        try:
            with original_bind(self, *args, **kwargs):
                yield
        finally:
            active -= 1

    def evidence(self: capture.CaptureSession) -> CaseData:
        nonlocal evidence_calls
        evidence_calls += 1
        return original_evidence(self)

    monkeypatch.setattr(capture.CaptureSession, "bind_arc", bind)
    monkeypatch.setattr(capture.CaptureSession, "evidence", evidence)
    bundle, base, invocation, bridge, result = collected(tmp_path)
    assert maximum == 1 and active == 0 and evidence_calls == 1
    assert result["accepted_endpoints"] == 3 and not result["complete"]
    report = audit_profile(tmp_path/"T2", bundle, base, invocation, bridge, None)
    assert report["artifact_valid"] and report["capture_complete"] and report["attempted_arcs"] == 3


def test_prefix_refusal_seals_first_raw_and_never_dispatches_second(tmp_path: Path) -> None:
    bundle, base, invocation, bridge, result = collected(tmp_path, prefix_mismatch=True)
    assert result["arc_records"] == 1 and result["accepted_endpoints"] == 0
    index = read(tmp_path/"T2/index.json")["entries"]
    entry = read(tmp_path/"T2"/index[0]["path"])
    assert entry["decision"]["prefix_match"] is False and not entry["decision"]["accepted"]
    assert audit_profile(tmp_path/"T2", bundle, base, invocation, bridge, None)["complete"] is False


def test_real_cancellation_preserves_exact_primary_and_sealed_prefix(tmp_path: Path) -> None:
    bundle, base, request, bridge = fixture_data()
    root = tmp_path/"T2"
    root.mkdir()
    workflow._publish(root/"base.json", base)
    invocation = identity(request, base, bundle, PROFILE_IDS[0])
    boundary = ArtificialBoundary(base, bundle, cancel=True)
    with pytest.raises(KeyboardInterrupt, match="E45 cancellation"):
        workflow.collect_profile(root, tmp_path, bundle, base, None, boundary, invocation, bridge, None)
    assert boundary.reached == [0]
    result = read(root/"result.json")
    assert result["row"] is None and result["first_error"]["type"] == "KeyboardInterrupt"
    assert read(root/"indices/segment-00000000.json")["decision"] is None
    assert audit_profile(root, bundle, base, invocation, bridge, None)["artifact_valid"]


@pytest.fixture(scope="module")
def full_volume(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, tuple[CaseData, ...]]:
    path = tmp_path_factory.mktemp("ignition-full4398")
    return path, collected(path, count=None)


def test_full_4398_collection_and_independent_single_pass_audit(full_volume: tuple[Path, tuple[CaseData, ...]]) -> None:
    path, (bundle, base, invocation, bridge, result) = full_volume
    assert result["complete"] and result["attempted_arcs"] == result["accepted_endpoints"] == 4398
    entries = read(path/"T2/index.json")["entries"]
    assert entries[99]["path"] == "indices/segment-00000099.json"
    assert entries[100]["path"] == "indices/segment-00000100.json"
    report = audit_profile(path/"T2", bundle, base, invocation, bridge, None)
    assert report["artifact_valid"] and report["capture_complete"] and report["complete"], report
    assert report["original_epoch_checks"] == 3*4398 and report["terminal_capsules"] == 4398
    assert not report["physical_validation"] and not report["target_closure"]


def test_repinned_compact_endpoint_tamper_cannot_override_lossless_raw(full_volume: tuple[Path, tuple[CaseData, ...]]) -> None:
    path, (bundle, base, invocation, bridge, _) = full_volume
    root = path/"T2"
    manifest_path = root/"index.json"
    original_manifest = manifest_path.read_bytes()
    manifest = read(manifest_path)
    item = manifest["entries"][100]
    index_path = root/item["path"]
    original_index = index_path.read_bytes()
    entry = read(index_path)
    entry["endpoint"]["end"][0] = 123.0.hex()
    item["endpoint"] = entry["endpoint"]
    try:
        index_path.write_bytes(encode(entry))
        item["sha256"] = file_sha256(index_path)
        manifest_path.write_bytes(encode(manifest))
        with pytest.raises(ValueError, match="compact endpoint differs"):
            audit_profile(root, bundle, base, invocation, bridge, None)
    finally:
        index_path.write_bytes(original_index)
        manifest_path.write_bytes(original_manifest)


def test_honest_start_refusal_keeps_terminal_pending_without_false_artifact_rejection(tmp_path: Path) -> None:
    bundle, base, invocation, bridge, result = collected(tmp_path, start_refusal=True)
    root = tmp_path/"T2"
    summary = read(root/"capture.json")
    assert summary["status"] == "captured" and summary["terminal"]["status"] == "capture-incomplete"
    assert summary["terminal"]["pending"] == [0] and result["arc_records"] == 1
    report = audit_profile(root, bundle, base, invocation, bridge, None)
    assert report["artifact_valid"] and not report["capture_complete"] and not report["complete"]
    assert report["first_error"]["message"] == "native departure-burn start differs from the common constructor epoch"


def test_failed_end_publication_retains_known_partial_file_and_untrusted_capsule(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    original = capture._publish

    def writer(path: Path, raw: bytes) -> None:
        if path.name == "epoch-check-00000002.json":
            path.write_bytes(b"partial-original-end-witness")
            raise OSError("manufactured end witness publication failure")
        original(path, raw)

    monkeypatch.setattr(capture, "_publish", writer)
    bundle, base, invocation, bridge, result = collected(tmp_path)
    root = tmp_path/"T2"
    assert result["arc_records"] == 1 and result["accepted_endpoints"] == 0
    assert (root/"epoch-capture/epoch-check-00000002.json").read_bytes() == b"partial-original-end-witness"
    report = audit_profile(root, bundle, base, invocation, bridge, None)
    assert not report["artifact_valid"] and not report["capture_complete"] and not report["complete"]
    assert report["first_error"]["type"] == "EpochCaptureError"


def test_returned_native_error_is_primary_before_profile_publication_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bundle, base, request, bridge = fixture_data()
    root = tmp_path/"T2"
    root.mkdir()
    workflow._publish(root/"base.json", base)
    invocation = identity(request, base, bundle, PROFILE_IDS[0])
    original = workflow._publish
    secondary = OSError("manufactured later profile publication failure")

    def writer(path: Path, value: CaseData) -> None:
        if path.name == "profile.json":
            raise secondary
        original(path, value)

    monkeypatch.setattr(workflow, "_publish", writer)
    boundary = ArtificialBoundary(base, bundle, prefix_mismatch=True)
    with pytest.raises(OSError) as caught:
        workflow.collect_profile(root, tmp_path, bundle, base, None, boundary, invocation, bridge, None)
    assert caught.value is secondary and boundary.reached == [0]
    result = read(root/"result.json")
    assert result["first_error"] == {k: result["row"]["error"][k] for k in ("type", "message")}
    assert result["first_error"]["type"] == "ValueError"
    assert result["secondary_errors"] == [{"stage": "profile-publication", "type": "OSError", "message": str(secondary)}]
    report = audit_profile(root, bundle, base, invocation, bridge, None)
    assert report["first_error"] == result["first_error"]
    assert not report["capture_complete"] and not report["complete"]


@pytest.mark.parametrize("kind", ["cancellation", "native-refusal"])
@pytest.mark.parametrize("recovery", ["partial-result", "stat-error"])
def test_outer_recovery_preserves_exact_primary_on_unreadable_profile_result(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, recovery: str) -> None:
    bundle, base, request, bridge = fixture_data()
    primary = KeyboardInterrupt("manufactured cancellation") if kind == "cancellation" else ValueError("manufactured native refusal")
    secondary = OSError("manufactured result stat failure")
    result_path = tmp_path/"T2/result.json"
    original_exists = Path.exists

    def exists(path: Path) -> bool:
        if recovery == "stat-error" and path == result_path:
            raise secondary
        return original_exists(path)

    def fail_profile(root: Path, *args: Any, **kwargs: Any) -> CaseData:
        assert root == tmp_path/"T2"
        if recovery == "partial-result":
            result_path.write_bytes(b"partial-result-publication")
        raise primary

    monkeypatch.setattr(workflow, "collect_profile", fail_profile)
    monkeypatch.setattr(Path, "exists", exists)
    with pytest.raises(type(primary)) as caught:
        workflow.collect(tmp_path, bundle, base, None, ArtificialBoundary(base, bundle),
                         request, {}, bridge, None)
    assert caught.value is primary
    summary = read(tmp_path/"result.json")
    assert summary["first_error"] == {"type": type(primary).__name__, "message": str(primary)}
    assert summary["profiles"] == [] and not summary["complete"]
    assert not (tmp_path/"T3").exists()
    cleanup_type = "OSError" if recovery == "stat-error" else "JSONDecodeError"
    assert any(f"E45 secondary publication/cleanup: {cleanup_type}:" in note for note in primary.__notes__)

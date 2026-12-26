"""E46 observation/confirmation behavior with injected manufactured data boundaries.

The full native physics/audit is qualified separately. These tests execute the
maintained store and actual trial/target/mass/seam math while replacing only
preparation, evaluator and raw-native proof at their documented boundaries.
"""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e36.trial import CaseData, decode, words
from space_nav.research_e37.inputs import PROFILES, read
from space_nav.research_e38.__main__ import write
from space_nav.research_e41 import continuation_store as store_module
from space_nav.research_native_epoch.ignition_contract import CONTINUATION_METHOD_ID
import test_research_ignition_workflow as manufactured


class StoreBoundary:
    """Independent scripted straight-state observations, with actual mass coupling."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, root: Path, *, native_style: bool = False) -> None:
        self.bundle, self.base, invocation, bridge = manufactured.fixture_data()
        if native_style:
            # Same 18 tuple containers produced by native dataclass manifests,
            # with explicit artificial radii and stationary body states.
            forces = self.base["manifest"]["forces"]
            forces["srp"] = {"occulting_bodies": ("Moon", "Mars")}
            forces["collision"]["surfaces"] = tuple(
                {"body": body, "guard_radius_m": 1.0,
                 "actual_radius_vector_m": (1.0, 1.0, 1.0),
                 "expected_radius_vector_m": (1.0, 1.0, 1.0)}
                for body in ("Sun", "Mercury", "Venus", "Earth", "Moon", "Mars", "Jupiter", "Saturn"))
        self.bundle["anchor"] = {
            "controls_and_phase_hex": self.bundle["trial"]["controls_hex"]+[self.bundle["trial"]["phase_hex"]],
            "epochs_tdb_s_hex": self.bundle["trial"]["epochs"],
        }
        self.bundle["center_hex"] = self.bundle["anchor"]["controls_and_phase_hex"]
        self.events: list[tuple[str, str, object]] = []
        self.fail_prepare: BaseException | None = None
        self.forward_blocked = False
        self.blocked_role: str | None = None
        self.residual_for_trial: Callable[[CaseData], tuple[float, ...]] | None = None
        self.reverse_blocked = False
        self.forge_arrival_entry = False
        self.boundary_count = 12
        self.shift_last_position_m = 0.0
        self._native_setup = object()
        self._monkeypatch = monkeypatch
        monkeypatch.setattr(store_module.native, "prepare", self.prepare)
        monkeypatch.setattr(store_module, "require_setup", lambda actual, base: self.require_setup(actual, base))
        monkeypatch.setattr(store_module.ignition_workflow, "collect_trial_profile", self.collect)
        monkeypatch.setattr(store_module.ignition_audit, "audit_trial_profile", self.audit)
        monkeypatch.setattr(store_module.arrival, "evaluate", self.evaluate_arrival)
        monkeypatch.setattr(store_module.evidence, "check_leg", self.check_leg)
        monkeypatch.setattr(store_module, "conic", lambda *_: {"eccentricity": 2.0, "incoming_vinf_m_s": [1.0, 0.0, 0.0]})
        archive = SimpleNamespace(candidate=SimpleNamespace(arrival_v_infinity_m_s=(1.0, 0.0, 0.0)))
        self.store = store_module.FullObservations(root, self.bundle, self.base, archive, {},
            repo=root, invocation=invocation, bridge=bridge, baseline_rows={}, baseline_report={})

    @property
    def raw(self) -> list[str]:
        return list(self.bundle["center_hex"])

    def prepare(self, archive: Any, manifest: CaseData) -> object:
        self.events.append(("prepare", "", None))
        if self.fail_prepare is not None:
            raise self.fail_prepare
        return self._native_setup

    def require_setup(self, setup: object, base: CaseData) -> None:
        assert setup is self._native_setup and base == self.base

    def sample(self, epoch: str, vehicle: list[str]) -> CaseData:
        zero = 0.0.hex()
        return {"epoch": epoch, "vehicle": vehicle, "moon": [zero]*6, "mars": [zero]*6,
                "positions": {surface["body"]: [zero]*3
                    for surface in self.base["manifest"]["forces"]["collision"]["surfaces"]},
                "kind": "history"}

    def collect(self, root: Path, campaign: Path, bundle: CaseData, base: CaseData,
                setup: object, boundary: Any, invocation: CaseData, bridge: CaseData,
                reference: list[CaseData] | None, *, decision_policy: Callable[..., CaseData]) -> CaseData:
        role = "T2" if invocation["profile"] == PROFILES[0] else "T3"
        self.events.append(("forward", role, reference))
        assert invocation["method_id"] == CONTINUATION_METHOD_ID
        assert decision_policy is store_module.endpoint_decision and setup is self._native_setup
        assert (reference is None) is (role == "T2")
        trial = bundle["trial"]
        epochs = decode(trial["epochs"], 5)
        rate = float.fromhex(base["mass_rate"])
        mass = float.fromhex(base["seed"]["initial_mass_kg_hex"])-rate*(epochs[1]-epochs[0])
        state = decode(base["seed"]["initial_state_si_hex"], 6)
        entries = []
        for i in range(1, self.boundary_count+1):
            at = epochs[0]+(epochs[3]-epochs[0])*i/self.boundary_count
            vehicle = words((*state, mass))
            if role == "T3" and i == self.boundary_count:
                vehicle[0] = (float.fromhex(vehicle[0])+self.shift_last_position_m).hex()
            sample = self.sample(at.hex(), vehicle)
            endpoint = {"sample": sample, "native_epochs": [{"actual": at.hex(), "scheduled": at.hex()}],
                        "end": vehicle, "complete": True}
            entries.append({"index": i-1, "endpoint": endpoint})
        complete = not self.forward_blocked and role != self.blocked_role
        write(root/"index.json", {"entries": entries, "manufactured_complete": complete})
        return {"complete": complete}

    def audit(self, root: Path, bundle: CaseData, base: CaseData, invocation: CaseData,
              bridge: CaseData, reference: list[CaseData] | None, *,
              decision_policy: Callable[..., CaseData]) -> CaseData:
        self.events.append(("audit-forward", "", None))
        assert decision_policy is store_module.endpoint_decision
        # Preserve the shared auditor's exact persisted-context check even
        # though the scripted native-proof boundary below is manufactured.
        store_module.require(read(root/"base.json") == base, "E45 profile context differs")
        complete = read(root/"index.json")["manufactured_complete"]
        return {"artifact_valid": True, "capture_complete": True,
                "complete": complete, "attempted_arcs": self.boundary_count,
                "first_error": {"type": "ValueError", "message": "manufactured original native refusal"}
                    if not complete else None}

    def evaluate_arrival(self, setup: object, context: CaseData, role: str, leg: str,
                         incoming: list[str], directory: Path) -> CaseData:
        self.events.append((leg, role, list(incoming)))
        assert setup is self._native_setup
        epochs = context["saved"]["saved"]["epochs"]
        left = context["saved"]["left"][role]
        if leg == "reverse":
            first = self.sample(epochs[4], list(incoming))
            last = deepcopy(left)
            if self.residual_for_trial is not None:
                signed = self.residual_for_trial(context["saved"]["saved"])
                last["vehicle"][:6] = [
                    (value-offset).hex() for value, offset in zip(
                        decode(last["vehicle"][:6], 6), signed, strict=True)]
            status = "blocked" if self.reverse_blocked else "complete"
        else:
            first = deepcopy(left)
            if self.forge_arrival_entry:
                first["vehicle"][0] = (float.fromhex(first["vehicle"][0])+1.0).hex()
            last = self.sample(epochs[4], list(context["cutoff"]))
            status = "complete"
        return {"status": status, "error": None if status == "complete" else {
                    "type": "ValueError", "message": "manufactured reverse refusal"},
                "attempted": True, "history": [first, last]}

    def check_leg(self, arc: CaseData, context: CaseData, role: str, leg: str,
                  incoming: list[str], refusal_file: Path) -> CaseData:
        self.events.append(("audit-"+leg, role, list(incoming)))
        return {"status": arc["status"], "error": arc["error"], "attempted": True,
                "geometry": {"local_approach": "incoming-positive-energy"}}

    def pair(self) -> tuple[str, str]:
        t2 = self.store.observe(self.raw, "T2")
        cutoff = self.store.row(t2)["cutoff"]
        return t2, self.store.observe(self.raw, "T3", cutoff)


@pytest.fixture
def manufactured_store(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> StoreBoundary:
    return StoreBoundary(monkeypatch, tmp_path)


def test_exact_same_trial_cache_reuses_no_native_work_and_actual_mass_target(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    t2, t3 = f.pair()
    count = len(f.events)
    row = f.store.row(t2)
    assert f.store.observe(f.raw, "T2") == t2
    assert f.store.observe(f.raw, "T3", row["cutoff"]) == t3
    assert len(f.events) == count
    assert [kind for kind, _, _ in f.events].count("prepare") == 4
    assert f.store.row(t3)["cutoff"] == row["cutoff"]
    rate = float.fromhex(f.base["mass_rate"])
    trial = f.store._trial(f.raw)
    actual = float.fromhex(row["left_state_hex"][-1])-rate*(trial.epochs[4]-trial.epochs[3])
    assert row["cutoff"][-1] == actual.hex()
    assert f.store.new_pair_native_arcs((t2, t2, t3)) == 2*(f.boundary_count+1)


def test_t3_one_ulp_changed_common_mass_refused_before_any_new_preparation(
    manufactured_store: StoreBoundary,
) -> None:
    import math

    f = manufactured_store
    t2 = f.store.observe(f.raw, "T2")
    cutoff = list(f.store.row(t2)["cutoff"])
    cutoff[-1] = math.nextafter(float.fromhex(cutoff[-1]), math.inf).hex()
    before = len(f.events)
    with pytest.raises(ValueError, match="common cutoff"):
        f.store.observe(f.raw, "T3", cutoff)
    assert len(f.events) == before
    assert len(f.store.cache) == 1


def test_changed_continuous_chart_is_distinct_even_if_wrapped_physics_matches(
    manufactured_store: StoreBoundary,
) -> None:
    import math

    f = manufactured_store
    raw = f.raw
    raw[0] = 0.0.hex()
    t2 = f.store.observe(raw, "T2")
    alias = list(raw)
    alias[0] = math.tau.hex()
    assert f.store._trial(alias).record() == f.store._trial(raw).record()
    with pytest.raises(ValueError, match="continuous chart"):
        f.store.checked(t2, alias, "T2")


def test_native_forward_refusal_prevents_reverse_and_preserves_partial_record(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    f.forward_blocked = True
    ref = f.store.observe(f.raw, "T2")
    row = f.store.row(ref)
    assert row["status"] == "blocked"
    assert row["error"]["message"] == "manufactured original native refusal"
    assert not any(kind == "reverse" for kind, _, _ in f.events)
    assert (f.store.path(ref)/"resources.json").exists()


def test_reverse_refusal_is_not_reclassified_as_complete(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    f.reverse_blocked = True
    ref = f.store.observe(f.raw, "T2")
    row = f.store.row(ref)
    assert row["status"] == "blocked" and row["error"]["message"] == "manufactured reverse refusal"
    assert row["attempted_arcs"] == f.boundary_count+1


def test_cold_store_replays_saved_rows_and_never_dispatches(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    t2 = f.store.observe(f.raw, "T2")
    cold = store_module.FullObservations(f.store.root, f.bundle, f.base, f.store.archive,
        repo=f.store.repo, invocation=f.store.invocation, bridge=f.store.bridge,
        baseline_rows={}, baseline_report={})
    before = [e for e in f.events if e[0] in ("prepare", "forward", "reverse")]
    assert cold.checked(t2, f.raw, "T2") == f.store.row(t2)
    with pytest.raises(ValueError, match="cold auditor"):
        cold.observe(f.raw, "T2")
    assert [e for e in f.events if e[0] in ("prepare", "forward", "reverse")] == before
    path = cold.path(t2)/"case.json"
    changed = read(path)
    changed["method"] = "foreign"
    path.write_bytes(encode(changed))
    cold.rows.clear()
    with pytest.raises(ValueError, match="identity changed"):
        cold.row(t2)


def test_all_ladder_boundaries_are_compared_and_late_drift_cannot_be_truncated(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    t2, t3 = f.pair()
    paired = f.store.profiles(t2, t3)
    assert paired["admitted"] is True
    assert len(paired["boundaries"]) == f.boundary_count+1
    last = f.store.rows[t3]["left_boundaries"][-1]["state"]
    last[0] = (float.fromhex(last[0])+11.0).hex()
    paired = f.store.profiles(t2, t3)
    assert paired["admitted"] is False
    assert paired["boundaries"][-1]["pass"] is False


def test_arrival_confirmation_continues_actual_forward_entry_without_reset(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    t2, t3 = f.pair()
    f.store.confirm(t2, t3)
    checked = f.store.confirmation(t2, t3)
    assert checked["confirmed"] is True
    assert checked["attempted_arcs"] == 2
    assert checked["reused_native_arcs"] == 2*f.boundary_count
    # The explicitly recorded arrival leg entries are the final two evaluations;
    # forward-prefix collector events instead carry None or reference dictionaries.
    arrivals = [(role, incoming) for leg, role, incoming in f.events
                if leg == "forward" and isinstance(incoming, list) and incoming and isinstance(incoming[0], str)]
    assert arrivals == [("T2", f.store.row(t2)["left_state_hex"]), ("T3", f.store.row(t3)["left_state_hex"])]
    assert len(checked["boundaries"]) == f.boundary_count+2


def test_fabricated_arrival_entry_is_refused_even_when_terminal_target_would_close(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    t2, t3 = f.pair()
    f.forge_arrival_entry = True
    with pytest.raises(ValueError, match="actual full forward state"):
        f.store.confirm(t2, t3)
    assert not (f.store.root/"confirmation/T3").exists()


def test_original_preparation_error_survives_resource_publication_failure(
    manufactured_store: StoreBoundary, monkeypatch: pytest.MonkeyPatch,
) -> None:
    f = manufactured_store
    primary = RuntimeError("original preparation failure")
    f.fail_prepare = primary
    original_write = store_module.write

    def refuse(path: Path, value: CaseData) -> None:
        if path.name == "resources.json":
            raise OSError("secondary resource publication failure")
        original_write(path, value)

    monkeypatch.setattr(store_module, "write", refuse)
    with pytest.raises(RuntimeError, match="original preparation failure") as caught:
        f.store.observe(f.raw, "T2")
    assert caught.value is primary
    assert any("secondary resource" in note for note in getattr(primary, "__notes__", []))


@pytest.mark.parametrize("ref", ["../escape", "case-0", "baseline-T2", "case-00000000/other"])
def test_reference_paths_reject_aliases(manufactured_store: StoreBoundary, ref: str) -> None:
    with pytest.raises(ValueError, match="invalid observation reference"):
        manufactured_store.store.path(ref)


def test_endpoint_policy_cannot_claim_old_oracle_or_accept_failed_native_proof(tmp_path: Path) -> None:
    arc = {"end": words((0.0,)*6+(1000.0,))}
    common = [tmp_path, {}, arc, {"index": 0}, {}, {}, {}, {}, None, 1000.0.hex()]
    failed = store_module.endpoint_decision(*common, proof={"qualified_for_next_dispatch": False})
    assert failed["accepted"] is False
    assert failed["reverse_oracle"] is failed["prefix_match"] is failed["archived_reference_comparison"] is None
    common[-2] = {"end": words((11.0,)+(0.0,)*5+(1000.0,))}
    drift = store_module.endpoint_decision(*common, proof={"qualified_for_next_dispatch": True})
    assert drift["accepted"] is False and drift["comparison"]["passed"] is False


def synthetic_baseline(
    fixture: StoreBoundary, monkeypatch: pytest.MonkeyPatch, *, mutation: str = "none",
) -> Path:
    """Independently manufacture a small pinned certificate, never real evidence."""
    repo = fixture.store.root/"synthetic-repo"
    destination = repo/store_module.BASELINE_PATH
    root = destination.parent
    root.mkdir(parents=True)
    files: dict[str, CaseData] = {}
    for role in ("T2", "T3"):
        previous = fixture.bundle["archived_rights"][role]["history"][-1]
        left = deepcopy(previous)
        left["vehicle"][0] = (float.fromhex(left["vehicle"][0])+2.0).hex()
        cutoff = fixture.bundle["references"][role]["reverse_entry7_hex"]
        fixture.bundle["archived_observations"][role]["cutoff"] = list(cutoff)
        oracle = {"eligible": True, "mass_pass": True,
            "residual": store_module.ignition_audit.seam(left["vehicle"], previous["vehicle"]),
            "common_cutoff7_hex": list(cutoff), "cutoff_reserve_kg": float.fromhex(cutoff[-1])-500.0}
        endpoint = {"complete": True, "sample": left, "end": list(left["vehicle"])}
        if role == "T3":
            if mutation == "incomplete":
                endpoint["complete"] = False
            elif mutation == "ephemeris":
                left["mars"][0] = 1.0.hex()
            elif mutation == "mass-lineage":
                oracle["common_cutoff7_hex"][-1] = (float.fromhex(cutoff[-1])+1.0).hex()
            elif mutation == "seam":
                oracle["residual"]["position_m"] += 1.0
        name = f"run/{role}/indices/segment-00004397.json"
        path = root/name
        path.parent.mkdir(parents=True)
        path.write_bytes(encode({"endpoint": endpoint, "decision": {"reverse_oracle": oracle}}))
        files[name] = {"bytes": path.stat().st_size, "sha256": sha256(path.read_bytes()).hexdigest()}
    base_path = root/"run/base.json"
    base_path.write_bytes(encode(fixture.base))
    files["run/base.json"] = {"bytes": base_path.stat().st_size,
                              "sha256": sha256(base_path.read_bytes()).hexdigest()}
    report = {"files": files, "episode": "E45.4", "accepted_control_changes": 0,
        "cold_audit_exit_code": 0, "cold_scientific_imports": 0,
        "independent_cold_audit": {"artifact_valid": True, "complete": True,
                                    "outcome": "ignition-baseline-confirmed"},
        "T2_T3_difference": {"passed": mutation != "profile-failed"}}
    destination.write_bytes(encode(report))
    monkeypatch.setattr(store_module, "BASELINE_SHA256", sha256(destination.read_bytes()).hexdigest())
    return repo


def test_baseline_certificate_reuses_original_cutoff_and_distinguishes_history(
    manufactured_store: StoreBoundary, monkeypatch: pytest.MonkeyPatch,
) -> None:
    f = manufactured_store
    repo = synthetic_baseline(f, monkeypatch)
    report, rows = store_module.baseline(repo, f.bundle)
    assert report["accepted_control_changes"] == 0
    assert set(rows) == {"baseline-T2", "baseline-T3"}
    for role in ("T2", "T3"):
        row = rows["baseline-"+role]
        assert row["attempted_arcs"] == row["historical_baseline"]["fresh_native_arcs"] == 0
        assert row["historical_baseline"]["all_checkpoint_profile_agreement"] == "previously-cold-audited"
        assert row["cutoff"] == f.bundle["archived_observations"][role]["cutoff"]
        assert row["residual"]["position_m"] == 2.0
        assert "exact_context_sha256" not in row
        assert row["historical_baseline"]["forward_context_sha256"] == store_module.digest(f.base)
        assert row["historical_baseline"]["saved_reverse_context_sha256"] == store_module.digest(f.bundle["original_base"])
    assert not f.events


@pytest.mark.parametrize("mutation", ["incomplete", "ephemeris", "mass-lineage", "seam", "profile-failed"])
def test_baseline_rejects_resealed_false_scientific_claims(
    manufactured_store: StoreBoundary, monkeypatch: pytest.MonkeyPatch, mutation: str,
) -> None:
    f = manufactured_store
    repo = synthetic_baseline(f, monkeypatch, mutation=mutation)
    with pytest.raises(ValueError, match="ignition operands|baseline is not confirmed"):
        store_module.baseline(repo, f.bundle)
    assert not f.events


def test_returned_row_cannot_mutate_an_accepted_cached_observation(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    ref = f.store.observe(f.raw, "T2")
    row = f.store.row(ref)
    original = deepcopy(row)
    row["left_state_hex"][0] = 0.0.hex()
    row["left_boundaries"].clear()
    assert f.store.row(ref) == original


def test_unclosed_actual_seams_refuse_arrival_before_native_dispatch(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    t2, t3 = f.pair()
    for ref in (t2, t3):
        x = f.store.rows[ref]["right_state_hex"]
        x[0] = (float.fromhex(x[0])+11.0).hex()
    assert f.store.profiles(t2, t3)["admitted"] is True
    before = len(f.events)
    with pytest.raises(ValueError, match="closed actual"):
        f.store.confirm(t2, t3)
    assert len(f.events) == before
    assert not (f.store.root/"confirmation").exists()


def test_ineligible_closed_pair_refuses_arrival_before_native_dispatch(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    t2, t3 = f.pair()
    f.store.rows[t2]["eligible"] = False
    before = len(f.events)
    with pytest.raises(ValueError, match="eligible closed"):
        f.store.confirm(t2, t3)
    assert len(f.events) == before


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "unaligned", "noncanonical"])
def test_full_boundary_comparison_refuses_missing_or_aliased_epochs(mutation: str) -> None:
    first = [{"epoch": {"actual": t.hex(), "scheduled": t.hex()},
              "state": words((0.0,)*6+(1000.0,))} for t in (1.0, 2.0, 3.0)]
    second = deepcopy(first)
    if mutation == "missing":
        second.pop()
    elif mutation == "duplicate":
        first[-1]["epoch"] = deepcopy(first[-2]["epoch"])
        second[-1]["epoch"] = deepcopy(second[-2]["epoch"])
    elif mutation == "unaligned":
        second[-1]["epoch"]["actual"] = second[-1]["epoch"]["scheduled"] = 4.0.hex()
    else:
        first[-1]["epoch"]["actual"] = first[-1]["epoch"]["scheduled"] = "0x3p+0"
        second[-1]["epoch"] = deepcopy(first[-1]["epoch"])
    with pytest.raises(ValueError):
        store_module.paired_boundaries(first, second)


def test_blocked_t3_keeps_declared_frozen_target_without_fabricated_seam(
    manufactured_store: StoreBoundary,
) -> None:
    f = manufactured_store
    t2 = f.store.observe(f.raw, "T2")
    cutoff = f.store.row(t2)["cutoff"]
    f.forward_blocked = True
    t3 = f.store.observe(f.raw, "T3", cutoff)
    row = f.store.checked(t3, f.raw, "T3", cutoff)
    assert row["status"] == "blocked" and row["frozen_cutoff_hex"] == cutoff
    assert not {"cutoff", "left_state_hex", "right_state_hex", "residual"} & row.keys()
    profile = f.store.profiles(t2, t3)
    assert profile["admitted"] is False and profile["profile_anchor"] is None
    assert profile["boundaries"] == [] and profile["reason"] == "incomplete-profile-pair"
    assert profile["profiles"]["T3"]["error"] == row["error"]
    cold = store_module.FullObservations(f.store.root, f.bundle, f.base, f.store.archive,
        repo=f.store.repo, invocation=f.store.invocation, bridge=f.store.bridge,
        baseline_rows={}, baseline_report={})
    before = len([e for e in f.events if e[0] in ("prepare", "forward", "reverse")])
    assert cold.checked(t3, f.raw, "T3", cutoff) == row
    assert cold.profiles(t2, t3) == profile
    assert len([e for e in f.events if e[0] in ("prepare", "forward", "reverse")]) == before
    assert [role for kind, role, _ in f.events if kind == "reverse"] == ["T2"]


def test_actual_full_store_conditional_t3_refusal_stops_controller_and_cold_replays(
    manufactured_store: StoreBoundary, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from space_nav.research_e41 import continuation, continuation_model, numerics as n
    from test_e46_continuation_controller import analytic_solver
    from test_e46_continuation_model import row as affine_row

    f = manufactured_store
    original = n.decode(f.raw, 7)

    def response(saved: CaseData) -> tuple[float, ...]:
        controls = n.decode(saved["controls_hex"], 6)
        offsets = [(v-a)/d for v, a, d in zip(controls, original, n.D, strict=False)]
        return tuple(((20.0 if i in (0, 3) else 0.0)+10.0*offsets[i])*n.PROFILE_GATES[i//3]
                     for i in range(6))

    f.residual_for_trial = response
    t2, t3 = f.pair()
    current = f.store.row(t2)
    profile = f.store.profiles(t2, t3)
    matrix = [[10.0 if i == j else 0.0 for j in range(7)] for i in range(6)]
    prior = {"fine": matrix, "coarse": deepcopy(matrix), "noise": [0.01, 0.02],
             "widths": [0.25, 0.125]}
    before = list(original)
    before[0] -= n.D[0]
    low = n.scaled(current)
    previous = list(low)
    previous[0] -= 10.0
    model = continuation_model.initialize(prior, affine_row(tuple(previous)),
        affine_row(low), current, n.words(tuple(before)), f.raw, profile["profile_anchor"],
        provenance={"fixture": "scripted-full-store"})
    initial = {"center_hex": f.raw, "t2": t2, "t3": t3, "model": model,
               "radius_hex": (2.0).hex()}
    f.blocked_role = "T3"
    result = continuation.drive(f.store.root, f.bundle, f.base, f.store, initial, solver=analytic_solver)
    assert result["outcome"] == "native-refused" and result["accepted_steps"] == 0
    event = read(f.store.root/"events/event-00000000.json")
    assert event["candidate"] is not None and event["t3"] is not None
    assert event["profile"]["admitted"] is False and event["profile"]["profile_anchor"] is None
    assert f.store.row(event["t3"])["error"]["message"] == "manufactured original native refusal"
    assert [role for kind, role, _ in f.events if kind == "forward"] == ["T2", "T3", "T2", "T3"]
    assert [role for kind, role, _ in f.events if kind == "reverse"] == ["T2", "T3", "T2"]
    cold = store_module.FullObservations(f.store.root, f.bundle, f.base, f.store.archive,
        repo=f.store.repo, invocation=f.store.invocation, bridge=f.store.bridge,
        baseline_rows={}, baseline_report={})
    monkeypatch.setattr(cold, "observe", lambda *a, **k: pytest.fail("cold physical dispatch"))
    monkeypatch.setattr(cold, "confirm", lambda *a, **k: pytest.fail("cold arrival dispatch"))
    assert continuation.audit(f.store.root, f.bundle, f.base, cold, expected_initial=initial) == result


@pytest.mark.parametrize("refused_role", ["T2", "T3"])
def test_partial_arrival_refusal_preserves_actual_profiles_and_cold_replays(
    manufactured_store: StoreBoundary, monkeypatch: pytest.MonkeyPatch, refused_role: str,
) -> None:
    f = manufactured_store
    t2, t3 = f.pair()
    evaluate = f.evaluate_arrival

    def fail_arrival(setup: object, context: CaseData, role: str, leg: str,
                     incoming: list[str], directory: Path) -> CaseData:
        arc = evaluate(setup, context, role, leg, incoming, directory)
        if leg == "forward" and role == refused_role:
            arc.update(status="blocked", error={"type": "ValueError",
                "message": "manufactured original arrival refusal"})
        return arc

    monkeypatch.setattr(store_module.arrival, "evaluate", fail_arrival)
    f.store.confirm(t2, t3)
    result = f.store.confirmation(t2, t3)
    assert result["confirmed"] is False and result["pass"] is False
    assert result["boundaries"] == []
    roles = ["T2"] if refused_role == "T2" else ["T2", "T3"]
    assert list(result["profiles"]) == roles
    assert [role for kind, role, _ in f.events if kind == "forward"] == ["T2", "T3"]+roles
    refused = result["profiles"][refused_role]
    assert refused["status"] == "blocked" and refused["endpoint"] is None and refused["closure"] is None
    assert refused["error"]["message"] == "manufactured original arrival refusal"
    assert result["attempted_arcs"] == len(roles)
    cold = store_module.FullObservations(f.store.root, f.bundle, f.base, f.store.archive,
        repo=f.store.repo, invocation=f.store.invocation, bridge=f.store.bridge,
        baseline_rows={}, baseline_report={})
    monkeypatch.setattr(store_module.arrival, "evaluate", lambda *a, **k: pytest.fail("cold arrival dispatch"))
    assert cold.confirmation(t2, t3) == result


def test_native_tuple_context_keeps_live_preparation_and_cold_json_replay(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    f = StoreBoundary(monkeypatch, tmp_path, native_style=True)
    live = f.base
    before = encode(live)
    persisted = json.loads(before)
    forces = live["manifest"]["forces"]
    surfaces = forces["collision"]["surfaces"]
    assert type(forces["srp"]["occulting_bodies"]) is type(surfaces) is tuple
    assert len(surfaces) == 8 and all(
        type(surface[key]) is tuple for surface in surfaces
        for key in ("actual_radius_vector_m", "expected_radius_vector_m"))
    assert live != persisted
    t2, t3 = f.pair()
    expected_rows = {ref: f.store.row(ref) for ref in (t2, t3)}
    expected_profiles = f.store.profiles(t2, t3)
    assert all(row["status"] == "complete" for row in expected_rows.values())
    assert f.store.base is live and encode(live) == before
    assert type(live["manifest"]["forces"]["collision"]["surfaces"]) is tuple
    assert all(read(f.store.path(ref)/"left/base.json") == persisted for ref in (t2, t3))
    dispatch = [event for event in f.events if event[0] in ("prepare", "forward", "reverse")]
    assert [kind for kind, _, _ in dispatch].count("prepare") == 4

    def no_dispatch(*args: Any, **kwargs: Any) -> Any:
        pytest.fail("cold tuple-context replay attempted preparation or propagation")

    monkeypatch.setattr(store_module.native, "prepare", no_dispatch)
    monkeypatch.setattr(store_module.ignition_workflow, "collect_trial_profile", no_dispatch)
    monkeypatch.setattr(store_module.arrival, "evaluate", no_dispatch)
    cold = store_module.FullObservations(f.store.root, f.bundle, persisted, f.store.archive,
        repo=f.store.repo, invocation=f.store.invocation, bridge=f.store.bridge,
        baseline_rows={}, baseline_report={})
    assert cold.checked(t2, f.raw, "T2") == expected_rows[t2]
    assert cold.checked(t3, f.raw, "T3", expected_rows[t2]["cutoff"]) == expected_rows[t3]
    assert cold.profiles(t2, t3) == expected_profiles
    assert [event for event in f.events if event[0] in ("prepare", "forward", "reverse")] == dispatch
    assert encode(live) == before


@pytest.mark.parametrize("damage", ["scalar", "hex-type"])
def test_native_tuple_context_does_not_hide_saved_context_tamper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, damage: str,
) -> None:
    f = StoreBoundary(monkeypatch, tmp_path, native_style=True)
    before = encode(f.base)
    ref = f.store.observe(f.raw, "T2")
    path = f.store.path(ref)/"left/base.json"
    changed = read(path)
    if damage == "scalar":
        surface = changed["manifest"]["forces"]["collision"]["surfaces"][0]
        surface["guard_radius_m"] = math.nextafter(surface["guard_radius_m"], math.inf)
    else:
        # Same numerical value, forbidden replacement of an exact hex word.
        changed["mass_rate"] = float.fromhex(changed["mass_rate"])
    path.write_bytes(encode(changed))
    dispatch = [event for event in f.events if event[0] in ("prepare", "forward", "reverse")]
    cold = store_module.FullObservations(f.store.root, f.bundle, json.loads(before), f.store.archive,
        repo=f.store.repo, invocation=f.store.invocation, bridge=f.store.bridge,
        baseline_rows={}, baseline_report={})
    with pytest.raises(ValueError, match="E45 profile context differs"):
        cold.checked(ref, f.raw, "T2")
    assert [event for event in f.events if event[0] in ("prepare", "forward", "reverse")] == dispatch
    assert encode(f.base) == before
    with pytest.raises(ValueError, match="original forward bytes or identity changed"):
        f.store._left(ref)


@pytest.mark.parametrize("damage", [None, "scalar", "hex-type"])
def test_shared_profile_auditor_keeps_original_context_gate(
    tmp_path: Path, damage: str | None,
) -> None:
    # Reuse actual shared capture/endpoint/domain/profile replay on a three-arc
    # artificial prefix, replacing neither its receipt nor its admission path.
    bundle, base, invocation, bridge, _ = manufactured.collected(tmp_path, count=3)
    root = tmp_path/"T2"
    live = deepcopy(base)
    live["manifest"]["forces"]["collision"]["surfaces"] = tuple(
        live["manifest"]["forces"]["collision"]["surfaces"])
    before = encode(live)
    assert live != read(root/"base.json") and before == encode(read(root/"base.json"))
    with pytest.raises(ValueError, match="E45 profile context differs"):
        store_module.ignition_audit.audit_profile(root, bundle, live, invocation, bridge, None)
    serialized = json.loads(before)
    report = store_module.ignition_audit.audit_profile(root, bundle, serialized, invocation, bridge, None)
    assert report["artifact_valid"] is report["capture_complete"] is True
    assert report["attempted_arcs"] == report["terminal_capsules"] == 3
    assert report["original_epoch_checks"] == 9
    assert report["physical_validation"] is report["target_closure"] is False
    if damage is not None:
        changed = read(root/"base.json")
        if damage == "scalar":
            surface = changed["manifest"]["forces"]["collision"]["surfaces"][0]
            surface["guard_radius_m"] = math.nextafter(surface["guard_radius_m"], math.inf)
        else:
            changed["mass_rate"] = float.fromhex(changed["mass_rate"])
        (root/"base.json").write_bytes(encode(changed))
        with pytest.raises(ValueError, match="E45 profile context differs"):
            store_module.ignition_audit.audit_profile(root, bundle, serialized, invocation, bridge, None)
    assert encode(live) == before

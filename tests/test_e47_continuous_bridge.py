"""Prospective bridge: real stores/controller, artificial evaluation and data."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e41 import continuation, numerics as n
from space_nav.research_e47 import model, native_entry as entry, optimization, parent_check as pc, seed
from test_e47_model import _fixture
from test_e47_policy import EndpointStore
from test_e47_seed import SeedFixture, _resource_metadata
from test_e47_parent_check import process_fixture, source_fixture

Record = dict[str, Any]
REPO = Path(__file__).resolve().parents[1]
assert Path(entry.__file__).resolve().is_relative_to(REPO / "src")


def put(path: Path, value: Record) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encode(value))


class E47Parent:
    """A FullObservations episode with its original E46 baseline."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, root: Path, *, rejected: bool = False,
                 rejected_t2_confirmed: bool = False, closed: bool = False,
                 deferred_model: bool = False) -> None:
        # Manufactured old-process facts pin the actual interpreter, including under Conda's alias.
        monkeypatch.setattr(sys, "executable", str(Path(sys.executable).resolve(strict=True)))
        repo, old_sources, new_sources, runtime = source_fixture(root)
        f = self.original = SeedFixture(monkeypatch, root, sources=old_sources,
            next_sources=new_sources, runtime=runtime,
            initial_residual=(1000.0, 0.0, 0.0, 0.001, 0.0, 0.0) if deferred_model else None)
        q = {"schema": pc.CONTINUOUS, "inputs": {
            key: f.base["manifest"][key] for key in ("sources", "runtime")}}
        put(repo / "q.json", q)
        f.invocation.update(qualification_sha256=file_sha256(repo / "q.json"),
                            qualification_path="q.json", qualified_head="e" * 40)
        f.invocation["ownership"] = {"plan": {"cwd": str(repo), "argv": [sys.executable, "-IB", "-m",
            "space_nav.research_e47.native_entry", "run", str(f.root), str(repo), str(repo / "q.json"),
            f.invocation["qualification_sha256"], "--confirmation", str(root / "binding.json")]}}
        _resource_metadata(f.base, f.invocation["qualification_sha256"])
        f.review = seed.review_inputs(f.parent, f.prefix, f.value, f.base, f.invocation, f.bridge)
        put(f.paths["review"], f.review)
        f.kwargs["review_sha256"] = file_sha256(f.paths["review"])
        live = f.open({})
        previous_response = seed.initial(f.value, live)["model"]
        f.physical.residual_for_trial = lambda trial: (
            (0.0, 0.0, 0.0, 0.0, 0.0, 0.0) if closed else
            (1000.0, 0.0, 0.0, 0.001, 0.0, 0.0))
        candidate = list(f.center)
        candidate[0] = (float.fromhex(candidate[0]) + 0.001).hex()
        ref2 = live.observe(candidate, "T2")
        actual = live.row(ref2)
        if not rejected:
            ref3 = live.observe(candidate, "T3", actual["cutoff"])
        self.parent = f.open()
        self.center = f.center if rejected else candidate
        t2, t3 = seed.ALIASES if rejected else (ref2, ref3)
        a = self.parent.checked(t2, self.center, "T2")
        b = self.parent.checked(t3, self.center, "T3", a["cutoff"])
        profile = self.parent.profiles(t2, t3)
        old = continuation.models.observed(profile["profile_anchor"],
            [deepcopy(a) for _ in range(29)], (0.25, 0.125), provenance={"artificial": True})
        response = previous_response if deferred_model else model.from_legacy(old)
        assert not deferred_model or closed
        self.prefix = {"schema": "ariadna-e47-progress-v1", "prefix_valid": True,
            "complete": False, "resume_authorized": False, "committed_events": 1,
            "last_state": {"center_hex": self.center, "t2": t2, "t3": t3,
                           "model": response, "radius_hex": (0.75).hex()}}
        self.prefix["last_state_sha256"] = digest(self.prefix["last_state"])
        put(self.parent.root / "events/event-00000000.json", {"kind": "attempt",
            "candidate": ref2, "t3": None if rejected else ref3,
            "result": {"confirmed": not rejected or rejected_t2_confirmed}})
        put(self.parent.root / "request.json", self.parent.invocation)
        put(self.parent.root / "base.json", self.parent.base)
        put(self.parent.root / "qualification.json", q)
        put(self.parent.root / "process.json", {"status": "manufactured-stopped-fixture"})
        self.old_repo = repo
        self.receipt_root = root / "manufactured-process-facts"
        process_fixture(self.parent, self.prefix, repo, self.receipt_root)
        self.check_path = self.receipt_root / "receipt.json"
        self.value = {"schema": seed.E47_INPUT, "center_hex": self.center,
            "domain": {"center_hex": self.center}, "radius_hex": (0.75).hex(),
            "model": response, "baseline": seed._project(a), "t3": seed._project(b),
            "provenance": {"parent_check": {"path": str(self.check_path),
                "sha256": file_sha256(self.check_path)}, "observation_inputs": {
                    role: {"path": str(seed.physical_path(self.parent, ref) / "observation.json"),
                           "sha256": file_sha256(seed.physical_path(self.parent, ref) / "observation.json")}
                    for role, ref in (("T2", t2), ("T3", t3))}}}
        self.base = deepcopy(f.base)
        self.base["manifest"]["sources"]["src/space_nav/research_e47/native_entry.py"] = "5" * 64
        self.base["manifest"]["sources"]["src/space_nav/research_e47/seed.py"] = "6" * 64
        _resource_metadata(self.base, "c" * 64)
        self.request = f.invocation | {"qualification_sha256": "c" * 64, "stage": "E47-continuation"}
        self.bridge = f.bridge | {"canonical_record_sha256": "7" * 64}
        self.paths = {name: root / ("campaign-" + name + ".json") for name in ("prefix", "seed", "review")}
        self.root = root / "campaign"
        self.root.mkdir()
        self.persist()

    def persist(self) -> None:
        review = seed.review_inputs(self.parent, self.prefix, self.value, self.base, self.request, self.bridge)
        for key, value in (("prefix", self.prefix), ("seed", self.value), ("review", review)):
            put(self.paths[key], value)

    def open(self, manifest: Record | None = None) -> seed.SeededObservations:
        return seed.open_seed(self.root, self.original.physical.bundle, self.base, self.parent.archive,
            manifest, repo=self.original.repo, invocation=self.request, bridge=self.bridge, parent=self.parent,
            prefix_path=self.paths["prefix"], prefix_sha256=file_sha256(self.paths["prefix"]),
            seed_path=self.paths["seed"], seed_sha256=file_sha256(self.paths["seed"]),
            review_path=self.paths["review"], review_sha256=file_sha256(self.paths["review"]))


@pytest.mark.parametrize("rejected", [False, True])
def test_e47_parent_preserves_accepted_state_radius_and_original_raw_aliases(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, rejected: bool) -> None:
    f = E47Parent(monkeypatch, tmp_path, rejected=rejected)
    calls = len(f.original.physical.events)
    store = f.open()
    initial = seed.initial(f.value, store)
    assert initial["center_hex"] == f.prefix["last_state"]["center_hex"]
    assert initial["radius_hex"] == (0.75).hex()
    assert initial["model"]["kind"] == "observed"
    assert initial["model"]["admitted"] is False  # Unresolved artificial zero derivative.
    assert "maintained-targeted-model-validation-required" in entry.continuation_needs(store, initial)
    assert not store.cache and not (f.root / "observations").exists()
    assert len(f.original.physical.events) == calls
    assert store.profiles(*seed.ALIASES)["pass"]
    for role, alias in zip(("T2", "T3"), seed.ALIASES, strict=True):
        ref = f.prefix["last_state"][role.lower()]
        assert store.row(alias) == f.parent.row(ref)
        assert seed.physical_path(store, alias) == seed.physical_path(f.parent, ref)
    if rejected:
        assert seed.physical_path(store, "baseline-T2").is_relative_to(f.original.parent.root)
    assert store.seed_review["cross_context_forward_reuse"] is False
    assert len(store.pinned_inputs) == 4  # Receipt reauthenticates all process/tree bytes.


@pytest.mark.parametrize("field", ["radius", "candidate-center", "physics-source", "checker"])
def test_e47_parent_bridge_refuses_changed_custody(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, field: str) -> None:
    f = E47Parent(monkeypatch, tmp_path, rejected=True)
    if field == "radius":
        f.value["radius_hex"] = (1.0).hex()
    elif field == "candidate-center":
        f.value["center_hex"] = list(f.value["center_hex"])
        f.value["center_hex"][0] = (float.fromhex(f.value["center_hex"][0]) + 0.001).hex()
    elif field == "physics-source":
        f.base["manifest"]["sources"]["src/space_nav/trajectory.py"] = "9" * 64
        _resource_metadata(f.base, "c" * 64)
    else:
        check = entry.read(f.check_path)
        (Path(check["source_root"]) / "src/space_nav/research_e47/native_entry.py").write_text("changed checker")
    with pytest.raises(ValueError):
        f.persist()


@pytest.mark.parametrize("t2_confirmed", [False, True])
def test_new_context_does_not_retry_rejected_parent_candidate(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, t2_confirmed: bool) -> None:
    f = E47Parent(monkeypatch, tmp_path, rejected=True, rejected_t2_confirmed=t2_confirmed)
    store = f.open()
    initial = seed.initial(f.value, store)
    last = entry.read(f.parent.root / "events/event-00000000.json")
    raw = entry.read(seed.physical_path(f.parent, last["candidate"]) / "case.json")["raw_hex"]
    z = tuple((float.fromhex(v) - float.fromhex(a)) / d
              for v, a, d in zip(raw, initial["center_hex"], n.D, strict=True))
    with pytest.raises(ValueError, match="before repeating the rejected parent candidate"):
        entry._reject_duplicate_parent_candidate(store, initial, {"offset_hex": n.words(z)}, f.base)
    z = (2.0 * z[0], *z[1:])
    entry._reject_duplicate_parent_candidate(store, initial, {"offset_hex": n.words(z)}, f.base)


def test_unvalidated_surrogate_survives_handoff_without_becoming_observed(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    f = E47Parent(monkeypatch, tmp_path)
    observed = f.value["model"]
    previous = list(f.center)
    previous[0] = (float.fromhex(previous[0]) - n.D[0]).hex()
    value = model._build_update({"kind": "surrogate", "reference": observed["reference"],
        "prior_endpoints": observed["endpoint_response"], "noise": observed["noise"],
        "resolution_floor": observed["surrogate_resolution_floor"],
        "previous": continuation.models._row(f.value["baseline"]),
        "actual": continuation.models._row(f.value["baseline"]),
        "previous_hex": previous, "current_hex": f.center, "parent_sha256": digest(observed)})
    assert model.audit(value)["validation_required"] and not value["admitted"]
    f.value["model"] = f.prefix["last_state"]["model"] = value
    f.prefix["last_state_sha256"] = digest(f.prefix["last_state"])
    fresh = tmp_path / "manufactured-surrogate-process-facts"
    process_fixture(f.parent, f.prefix, f.old_repo, fresh)
    f.check_path = fresh / "receipt.json"
    f.value["provenance"]["parent_check"]["path"] = str(f.check_path)
    f.value["provenance"]["parent_check"]["sha256"] = file_sha256(f.check_path)
    f.persist()
    store = f.open()
    initial = seed.initial(f.value, store)
    assert initial["model"]["kind"] == "surrogate" and initial["model"]["validation_required"]
    assert "maintained-targeted-model-validation-required" in entry.continuation_needs(store, initial)


@pytest.mark.parametrize("campaign", [False, True])
def test_scope_uses_same_controller_and_later_dynamic_solver(
        tmp_path: Path, campaign: bool) -> None:
    response, _, _ = _fixture()
    center = n.words((0.0, 0.0, 200.0, 0.0, 0.0, 200.0, 0.0))
    base = {"seed": {"initial_mass_kg_hex": (2000.0).hex(), "dry_mass_kg_hex": (500.0).hex()},
            "mass_rate": (1.0).hex()}
    bundle = {"anchor": {"epochs_tdb_s_hex": n.words((0.0, 200.0, 1000.0, 9800.0, 10000.0))}}
    store = EndpointStore(center, bundle, base)
    store.records["baseline-T3"]["frozen"] = store.records["baseline-T2"]["row"]["cutoff"]
    store.records["baseline-T3"]["row"]["cutoff"] = store.records["baseline-T2"]["row"]["cutoff"]
    initial = {"center_hex": center, "t2": "baseline-T2", "t3": "baseline-T3",
               "model": response, "radius_hex": (2.0).hex()}
    q = {"schema": entry.CONTINUOUS_SCHEMA if campaign else entry.SCHEMA}
    domain = continuation._domain(center, bundle, base)
    proposal = optimization.solve(response, store.row("baseline-T2"), domain, 2.0)
    chosen = entry.execution_policy(q)
    result = continuation.drive(tmp_path, bundle, base, store, initial,
        solver=entry._solver(proposal, follow=campaign), policy=chosen)
    if campaign:
        assert result["accepted_steps"] > 1
        assert result["outcome"] == "numerical-orbit-closed"
        assert store.confirmations == 1
        retained = initial["model"]
        for path in sorted((tmp_path / "events").glob("*.json")):
            event = entry.read(path)
            if event["kind"] == "refresh":
                retained = event["model"]
            if event["kind"] == "attempt":
                if event["deferred_update_reason"] == "closed-actual-pair":
                    assert event["next_model"] is None
                    prefix = continuation.audit(tmp_path, bundle, base, store,
                        expected_initial=initial, policy=chosen, prefix=True)
                    assert prefix["last_state"]["model"] == retained
                    assert retained["baseline_scaled"] != list(n.scaled(store.row(result["last_t2"])))
                    break
                if event["next_model"] is not None:
                    retained = event["next_model"]
        else:
            pytest.fail("real controller did not retain a deferred closed-pair predictor")
    else:
        assert result["accepted_steps"] == 1 and result["outcome"] == "first-experiment-complete"
        assert store.confirmations == 0
    store.observe = lambda *args: pytest.fail("cold audit dispatched")
    assert continuation.audit(tmp_path, bundle, base, store, expected_initial=initial, policy=chosen) == result


def test_standing_grant_record_is_binding_not_new_user_interaction(tmp_path: Path) -> None:
    grant = {"path": "/retained/user-request.txt", "sha256": entry.CAMPAIGN_GRANT_SHA256}
    record = {"schema": "ariadna-e47-retained-confirmation-v1",
        "qualification_sha256": "1" * 64, "proposal_sha256": "2" * 64,
        "launch_plan": {"path": "/retained/plan.json", "sha256": "3" * 64},
        "first_retained_experiment_authorized": True, "full_campaign_authorized": True,
        "standing_user_authorization": grant, "delegated_selection": True}
    path = tmp_path / "execution-binding.json"
    put(path, record)
    assert entry.confirmation(tmp_path, {"path": str(path), "sha256": file_sha256(path)},
                              "1" * 64, "2" * 64, standing_grant=grant) == record
    record["full_campaign_authorized"] = False
    put(path, record)
    with pytest.raises(ValueError, match="standing campaign authorization"):
        entry.confirmation(tmp_path, {"path": str(path), "sha256": file_sha256(path)},
                           "1" * 64, "2" * 64, standing_grant=grant)


def test_scope_is_explicit_and_first_solver_still_one_use(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValueError, match="execution scope"):
        entry.execution_policy({"schema": "unknown"})
    monkeypatch.setattr(optimization, "audit_prediction", lambda *args: args[2])
    proposal = {"radius": 1.0, "solver_returns": []}
    first = entry._solver(proposal)
    assert first({}, {}, None, 1.0) == proposal
    with pytest.raises(ValueError, match="second candidate"):
        first({}, {}, None, 1.0)


def test_actual_cold_entry_uses_isolated_sources_and_requires_binding_before_run(tmp_path: Path) -> None:
    wrapper = tmp_path / "cold-entry.py"
    wrapper.write_text("from importlib.abc import MetaPathFinder\nimport sys\nfrom pathlib import Path\n"
        "class Guard(MetaPathFinder):\n def find_spec(self,fullname,path=None,target=None):\n"
        "  if fullname.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'}: raise AssertionError(fullname)\n"
        "sys.meta_path.insert(0,Guard())\n"
        f"sys.path[:0]=[{str(REPO / 'src')!r},{str(REPO / 'tests')!r}]\n"
        "from types import SimpleNamespace\n"
        "from test_research_ignition_workflow import fixture_data\n"
        "from space_nav.research_e47 import native_entry as entry\n"
        f"assert Path(entry.__file__).resolve().is_relative_to(Path({str(REPO / 'src')!r}))\n"
        "class Data(entry.NativeBoundary):\n"
        " @staticmethod\n def saved(repo):\n"
        "  value=fixture_data()[0]\n"
        "  return value|{'source_receipts':{},'installed_source_binary_sha256':{},'native_control_inputs_sha256':{}}\n"
        " @staticmethod\n def archive(repo): return SimpleNamespace(sha256='a'*64)\n"
        "entry.main(sys.argv[1:],boundary=Data())\n"
        "assert not any(n.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'} for n in sys.modules)\n")
    outside = tmp_path / "continuous-cold"
    inventory = outside.with_suffix(".json")
    result = subprocess.run([sys.executable, "-IB", str(wrapper), "inventory", str(inventory), str(REPO)],
                            capture_output=True, check=False)
    assert result.returncode == 0, result.stderr.decode()
    value = entry.read(inventory)
    assert len(value["inputs"]["sources"]) == len(list((REPO / "src/space_nav").rglob("*.py")))
    assert value["inputs"]["sources"]["src/space_nav/research_e47/native_entry.py"] == file_sha256(Path(entry.__file__))
    failed = subprocess.run([sys.executable, "-IB", str(wrapper), "run", str(outside), str(REPO),
                             str(REPO / entry.PRIOR_Q), "a" * 64], capture_output=True, check=False)
    assert failed.returncode == 2 and b"pinned first retained experiment confirmation required" in failed.stderr
    assert not outside.exists()

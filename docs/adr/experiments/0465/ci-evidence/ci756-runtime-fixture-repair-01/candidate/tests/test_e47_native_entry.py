"""Actual cold E47 entry; only data and evaluator are manufactured."""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
import math
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e33.native import qualification_inputs
from space_nav.research_e37.inputs import read
from space_nav.research_e41 import continuation, continuation_store, numerics as n
from space_nav.research_e47 import native_entry as entry, optimization, owner, seed
from space_nav.research_native_epoch.continuation_qualification import audit_dynamic_qualification
from space_nav.research_native_epoch.ladder_entry import bridge
from ignition_entry_data import put
from immutable_test_template import copy_template, immutable_template
from test_e46_inventory import artificial_dynamic_pack
from test_e46_store import StoreBoundary
from test_e47_model import _fixture
from test_e47_owner import facts, make_proof
from test_e47_policy import EndpointStore
from test_native_ignition_entry import IgnitionBoundary, build_ignition_template

REPO = Path(__file__).resolve().parents[1]
Record = dict[str, Any]


def _export_store(store: continuation_store.FullObservations) -> Record:
    """Save constructor operands, never dynamic caches or regenerated receipts."""
    value = {"kind": "full", "root": str(store.root), "repo": str(store.repo),
        "bundle": store.bundle, "base": store.base, "invocation": store.invocation,
        "bridge": store.bridge, "configuration": store._configuration(),
        "baseline_rows": store.baseline_rows, "baseline_report": store.baseline_report}
    if isinstance(store, seed.SeededObservations):
        value.update(kind="seeded", parent=_export_store(store.parent),
            pins=[[str(path), pin] for path, pin in store.pinned_inputs[:3]])
    return value


def _load_store(value: Record, archive: Any) -> continuation_store.FullObservations:
    """Reopen original raw trees with maintained store/seed admission unchanged."""
    assert value["kind"] in ("full", "seeded")
    common = {"repo": Path(value["repo"]), "invocation": value["invocation"],
              "bridge": value["bridge"], "allow_incomplete_tail": True}
    if value["kind"] == "seeded":
        parent = _load_store(value["parent"], archive)
        bundle = deepcopy(value["bundle"])
        bundle["anchor"] = deepcopy(parent.bundle["anchor"])
        prefix, selected, review = value["pins"]
        store = seed.open_seed(Path(value["root"]), bundle, value["base"], archive, None,
            parent=parent, prefix_path=Path(prefix[0]), prefix_sha256=prefix[1],
            seed_path=Path(selected[0]), seed_sha256=selected[1],
            review_path=Path(review[0]), review_sha256=review[1], **common)
    else:
        store = continuation_store.FullObservations(Path(value["root"]), value["bundle"],
            value["base"], archive, None, baseline_rows=value["baseline_rows"],
            baseline_report=value["baseline_report"], **common)
    assert store._configuration() == value["configuration"]
    assert entry.encode(store.bundle) == entry.encode(value["bundle"])
    return store


class PersistedEvaluator(StoreBoundary):
    """Restore only the explicit artificial evaluator law, without making data."""

    def __init__(self, bundle: Record, base: Record, law: Record) -> None:
        self.bundle, self.base = bundle, base
        self.events: list[tuple[str, str, object]] = []
        self.fail_prepare: BaseException | None = None
        self.forward_blocked = False
        self.blocked_role: str | None = None
        signed = tuple(law["residual_si"])
        assert len(signed) == 6 and all(math.isfinite(value) for value in signed)
        self.residual_for_trial: Callable[[Record], tuple[float, ...]] = lambda trial: signed
        self.reverse_blocked = False
        self.forge_arrival_entry = False
        self.boundary_count = law["boundary_count"]
        assert type(self.boundary_count) is int and self.boundary_count > 0
        self.shift_last_position_m = 0.0
        self._native_setup = object()
        self._monkeypatch = pytest.MonkeyPatch()
        patch = self._monkeypatch
        patch.setattr(continuation_store.native, "prepare", self.prepare)
        patch.setattr(continuation_store, "require_setup", self.require_setup)
        patch.setattr(continuation_store.ignition_workflow, "collect_trial_profile", self.collect)
        patch.setattr(continuation_store.ignition_audit, "audit_trial_profile", self.audit)
        patch.setattr(continuation_store.arrival, "evaluate", self.evaluate_arrival)
        patch.setattr(continuation_store.evidence, "check_leg", self.check_leg)
        patch.setattr(continuation_store, "conic", lambda *_: {
            "eccentricity": 2.0, "incoming_vinf_m_s": [1.0, 0.0, 0.0]})

    def audit(self, root: Path, bundle: Record, base: Record, invocation: Record,
              bridge: Record, reference: list[Record] | None, *,
              decision_policy: Callable[..., Record]) -> Record:
        self.events.append(("audit-forward", "", None))
        assert decision_policy is continuation_store.endpoint_decision
        continuation_store.require(entry.encode(read(root / "base.json")) == entry.encode(base),
                                   "E45 profile context differs")
        complete = read(root / "index.json")["manufactured_complete"]
        return {"artifact_valid": True, "capture_complete": True, "complete": complete,
            "attempted_arcs": self.boundary_count,
            "first_error": None if complete else {"type": "ValueError",
                "message": "manufactured original native refusal"}}


class PersistentEndpoints(EndpointStore):
    """Artificial endpoint observations survive a real cold audit process."""

    cancel_after_observations: int | None = None

    def __init__(self, root: Path, center: list[str], bundle: Record, base: Record) -> None:
        super().__init__(center, bundle, base)
        self.root = root
        self.records["baseline-T3"]["frozen"] = self.records["baseline-T2"]["row"]["cutoff"]
        self.records["baseline-T3"]["row"]["cutoff"] = self.records["baseline-T2"]["row"]["cutoff"]
        for path in sorted(root.glob("manufactured-case-*.json")):
            self.records[path.stem.removeprefix("manufactured-")] = read(path)

    def observe(self, raw: list[str], role: str, frozen: list[str] | None = None) -> str:
        ref = super().observe(raw, role, frozen)
        path = self.root / ("manufactured-" + ref + ".json")
        assert not path.exists()
        put(path, self.records[ref])
        put(self.path(ref) / "case.json", {"raw_hex": raw, "manufactured": True})
        if len(self.calls) == self.cancel_after_observations:
            put(self.root / "cancel.request", {"manufactured": True, "observation_count": len(self.calls)})
        return ref


    def path(self, ref: str) -> Path:
        assert ref in self.records
        return self.root / "manufactured-physical" / ref


class EntryBoundary(IgnitionBoundary):
    """Real qualification auditors and shared physical/context admission."""

    native_evidence = staticmethod(entry.NativeBoundary.native_evidence)

    @staticmethod
    def ownership(plan: Record, proof: Record) -> Record:
        path = Path(plan["output"]) / "plan.json"
        observed = facts(plan, path, file_sha256(path), proof["helper_descriptor"],
                         owner.native_argv(plan, path, file_sha256(path)))
        if read(Path(plan["cwd"]) / "fixture.json").get("manufactured_foreground_owner"):
            observed["parent"]["ppid"] = 42
        return observed

    @staticmethod
    def recovery_registry(repo: Path) -> Path:
        return repo.parent / "manufactured-e47-state"

    @staticmethod
    def proposal_identity(repo: Path) -> Record:
        return {"sources": EntryBoundary.inputs(repo)["sources"], "runtime": {"manufactured": True}}

    @staticmethod
    def store(root: Path, repo: Path, bundle: Record, base: Record, archive: Any,
              manifest: Record | None, request: Record, authority: Record,
              lineage: Record) -> tuple[PersistentEndpoints | seed.SeededObservations, Record]:
        fixture = read(repo / "fixture.json")
        if "persisted_parent" in fixture:
            retained = read(entry.descriptor(repo, fixture["persisted_parent"]))
            PersistedEvaluator(bundle, base, retained["evaluator"])
            physical_archive = SimpleNamespace(sha256=archive.sha256,
                candidate=SimpleNamespace(arrival_v_infinity_m_s=tuple(retained["arrival_vinf_m_s"])))
            parent = _load_store(retained["parent"], physical_archive)
            pins = {name + "_path": entry.descriptor(repo, lineage[name])
                    for name in ("prefix", "seed", "seed_review")}
            store = seed.open_seed(root, bundle, base, physical_archive, manifest, repo=repo,
                invocation=request, bridge=authority, parent=parent,
                prefix_path=pins["prefix_path"], prefix_sha256=lineage["prefix"]["sha256"],
                seed_path=pins["seed_path"], seed_sha256=lineage["seed"]["sha256"],
                review_path=pins["seed_review_path"], review_sha256=lineage["seed_review"]["sha256"],
                allow_incomplete_tail=manifest is None)
            return store, seed.initial(read(pins["seed_path"]), store)
        center = bundle["center_hex"]
        store = PersistentEndpoints(root, center, bundle, base)
        store.cancel_after_observations = fixture.get("manufactured_cancel_after_observations")
        store.fail_native = fixture.get("manufactured_native_refusal", False)
        return store, {"center_hex": center, "t2": "baseline-T2", "t3": "baseline-T3",
                       "model": fixture["e47_model"],
                       "radius_hex": fixture.get("e47_radius_hex", (2.0).hex())}


def _pin(repo: Path, name: str) -> Record:
    return {"path": name, "sha256": file_sha256(repo / name)}


def _cold_wrapper(path: Path) -> None:
    """Bind isolated execution to this source tree and inject only data/eval."""
    path.write_text("import sys,json\nfrom pathlib import Path\nfrom importlib.abc import MetaPathFinder\n"
        "allow_solver=sys.argv[1]=='run' and json.loads((Path(sys.argv[3])/'qualification.json').read_text()).get('initial_action')!='terminal-confirmation'\n"
        "class Guard(MetaPathFinder):\n"
        " def find_spec(self, fullname, path=None, target=None):\n"
        "  if fullname.split('.')[0] in ({'tudatpy','spiceypy'} | (set() if allow_solver else {'numpy','scipy'})):\n"
        "   raise AssertionError('cold scientific import '+fullname)\n"
        "sys.meta_path.insert(0,Guard())\n"
        f"sys.path.insert(0,{str(REPO / 'tests')!r})\n"
        "sys.path.insert(0,str(Path(sys.argv[3])/'src'))\n"
        "from test_e47_native_entry import EntryBoundary\n"
        "from space_nav.research_e47 import native_entry\n"
        "assert Path(native_entry.__file__).resolve()==(Path(sys.argv[3])/'src/space_nav/research_e47/native_entry.py').resolve()\n"
        "native_entry.main(boundary=EntryBoundary(Path(sys.argv[3]),Path(sys.argv[2]),sys.argv[1]))\n"
        "assert not any(name.split('.')[0] in {'tudatpy','spiceypy'} for name in sys.modules)\n"
        "assert allow_solver or not any(name.split('.')[0] in {'numpy','scipy'} for name in sys.modules)\n"
        "print('native-imports:0' if sys.argv[1]=='run' else 'science-imports:0',flush=True)\n")


@pytest.fixture(scope="module")
def native_fixture(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    temporary = tmp_path_factory.mktemp("e47-native-entry")
    repo = temporary / "repo"
    runtime = qualification_inputs(REPO)["runtime"]
    before = deepcopy(runtime)
    # A new artificial lineage must bind one platform before any Q/receipt hashes.
    with immutable_template(build_ignition_template(tmp_path_factory, runtime=runtime)) as template:
        copy_template(template, repo)
    assert runtime == before
    prior = repo / entry.PRIOR_Q
    prior.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPO / entry.PRIOR_Q, prior)
    shutil.copyfile(REPO / "tests/test_e46_inventory.py", repo / "tests/test_e46_inventory.py")
    data = read(repo / "fixture.json")
    bundle = data["bundle"]
    center = [*bundle["trial"]["controls_hex"], bundle["trial"].get("phase_hex", math.pi.hex())]
    bundle.update(center_hex=center, anchor={"controls_and_phase_hex": center,
                                           "epochs_tdb_s_hex": bundle["trial"]["epochs"]})
    response, _, _ = _fixture()
    data["e47_model"] = response
    put(repo / "fixture.json", data)
    boundary = EntryBoundary(repo, temporary / "unused", "inventory")
    expected = entry.inventory(repo, boundary, bundle)
    old = read(repo / "qualification.json")
    authority = bridge(old["terminal_bridge"], bundle)
    dynamic_root = temporary / "dynamic"
    dynamic_root.mkdir()
    _, dynamic, _, _, _ = artificial_dynamic_pack(dynamic_root, supplied=(repo, bundle, expected, authority))
    dynamic_audit = audit_dynamic_qualification(repo, dynamic, bundle, expected, authority)
    assert dynamic_audit["artifact_valid"] and dynamic_audit["qualified"]
    put(repo / "source-review.json", {"schema": "ariadna-e47-source-api-review-v1",
        "compatibility": expected["source_compatibility"], "reviewed": True, "passed": True,
        "physical_helpers_settings_and_gates_unchanged": True, "numerical_policy_change_explicit": True})
    put(repo / "prefix.json", {"prefix_valid": True, "resume_authorized": False})
    put(repo / "seed.json", {"manufactured": True})
    put(repo / "seed-review.json", {"manufactured": True})
    base = deepcopy(bundle["original_base"])
    store = PersistentEndpoints(temporary / "unused", center, bundle, base)
    domain = continuation._domain(center, bundle, base)
    before = store.row("baseline-T2")
    proposal = optimization.solve(response, before, domain, 0.25)
    assert proposal["admitted"], proposal["reason"]
    put(repo / "proposal-input.json", {"model": response, "baseline": before, "domain": {
        "center_hex": center, "epochs_tdb_s_hex": n.words(domain.epochs_tdb_s),
        "initial_mass_kg": 2000.0, "dry_mass_kg": 500.0, "mass_rate_kg_s": domain.mass_rate_kg_s}})
    put(repo / "proposal.json", {"schema": entry.saved_entry.SCHEMA,
        "input_sha256": file_sha256(repo / "proposal-input.json"),
        "sources": expected["proposal_sources"], "runtime": expected["proposal_runtime"],
        "retained_execution_authorized": False, "physical_validation": False, "proposal": proposal})
    lifecycle, proof = make_proof(repo.parent / "lifecycle", repo)
    q = expected | {"schema": entry.SCHEMA, **dict.fromkeys(entry.FLAGS, True),
        "lifecycle_proof": lifecycle,
        "source_review": _pin(repo, "source-review.json"), "terminal_bridge": old["terminal_bridge"],
        "controlled_evidence": old["controlled_evidence"], "controlled_audit": old["controlled_audit"],
        "dynamic_controlled_evidence": dynamic, "dynamic_controlled_audit": dynamic_audit,
        "retained_executed": False, "proposal": _pin(repo, "proposal.json"),
        "proposal_input": _pin(repo, "proposal-input.json"), "lineage": {"parent_run": str(temporary / "parent"),
        "prefix": _pin(repo, "prefix.json"), "seed": _pin(repo, "seed.json"),
        "seed_review": _pin(repo, "seed-review.json")}}
    put(repo / "qualification.json", q)
    put(repo / "committed-qualification.json", q)
    pin = file_sha256(repo / "qualification.json")
    observer = repo.parent / "observer"
    launch_plan = {"schema": owner.PLAN, "label": "org.ariadna.manufactured.first",
        "uid": owner.runtime()["uid"], "cwd": str(repo), "output": str(observer),
        "qualification_sha256": pin, "proposal_sha256": q["proposal"]["sha256"],
        "interactive_app_identity": proof["scope"]["interactive_app_identity"],
        "argv": [sys.executable, "-IB", "-m", "space_nav.research_e47.native_entry", "run",
            str(repo.parent / "first-experiment"), str(repo), str(repo / "qualification.json"), pin,
            "--confirmation", str(repo / "confirmation.json")]}
    put(observer / "plan.json", launch_plan)
    put(repo / "confirmation.json", {"schema": "ariadna-e47-retained-confirmation-v1",
        "launch_plan": {"path": str(observer / "plan.json"), "sha256": file_sha256(observer / "plan.json")},
        "qualification_sha256": pin, "proposal_sha256": q["proposal"]["sha256"],
        "first_retained_experiment_authorized": True, "manufactured_not_user_authority": True})
    wrapper = temporary / "cold.py"
    _cold_wrapper(wrapper)
    return repo, wrapper


def _invoke(repo: Path, wrapper: Path, mode: str, output: Path, *extra: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run([sys.executable, "-IB", str(wrapper), mode, str(output), str(repo), *extra],
                           capture_output=True, stdin=subprocess.DEVNULL, check=False)


def test_actual_cold_qualified_preflight_run_and_nonclaiming_check(
        native_fixture: tuple[Path, Path]) -> None:
    repo, wrapper = native_fixture
    root = repo.parent / "first-experiment"
    qualification = repo / "qualification.json"
    pin = file_sha256(qualification)
    assert "src/space_nav/research_e47/native_entry.py" in read(qualification)["inputs"]["sources"]
    approval = repo / "confirmation.json"
    plan = read(approval)["launch_plan"]
    for mode, output, extra in (
        ("inventory", repo.parent / "inventory.json", ()),
        ("qualify", repo.parent / "qualified.json", (str(qualification), pin)),
        ("preflight", repo.parent / "preflight.json", (str(qualification), pin)),
        ("run", root, (str(qualification), pin, "--confirmation", str(approval),
                       "--confirmation-sha256", file_sha256(approval),
                       "--launch-plan", plan["path"], "--launch-plan-sha256", plan["sha256"])),
        ("check", root, ()),
    ):
        process = _invoke(repo, wrapper, mode, output, *extra)
        (repo.parent / (mode + ".stdout")).write_bytes(process.stdout)
        (repo.parent / (mode + ".stderr")).write_bytes(process.stderr)
        assert process.returncode == 0, process.stderr.decode()
        assert (b"native-imports:0" if mode == "run" else b"science-imports:0") in process.stdout
    result = read(root / "result.json")
    assert result["outcome"] == "first-experiment-complete" and result["accepted_steps"] == 1
    assert not result["physical_validation"] and not result["orbit_closure"]
    assert read(root / "process.json")["status"] == "returned"
    registry = EntryBoundary.recovery_registry(repo)
    assert sorted(path.name for path in (registry / "claims").iterdir()) == [pin + "-run.claim"]
    before = {path.name: path.read_bytes() for path in (registry / "claims").iterdir()}
    checked = _invoke(repo, wrapper, "check", root)
    assert checked.returncode == 0, checked.stderr.decode()
    assert before == {path.name: path.read_bytes() for path in (registry / "claims").iterdir()}
    assert len(list((root / "events").glob("event-*.json"))) == 2


def test_first_retained_run_requires_separate_confirmation_before_claim(
        native_fixture: tuple[Path, Path]) -> None:
    repo, wrapper = native_fixture
    output = repo.parent / "unconfirmed"
    process = _invoke(repo, wrapper, "run", output, str(repo / "qualification.json"),
                      file_sha256(repo / "qualification.json"))
    assert process.returncode == 2
    assert b"separate pinned first retained experiment confirmation required" in process.stderr
    assert not output.exists()


def test_actual_cold_entry_refuses_foreground_owner_before_any_claim_mutation(
        native_fixture: tuple[Path, Path]) -> None:
    repo, wrapper = native_fixture
    fixture = repo / "fixture.json"
    previous = fixture.read_bytes()
    data = read(fixture)
    data["manufactured_foreground_owner"] = True
    registry = EntryBoundary.recovery_registry(repo) / "claims"
    before = {path.name: path.read_bytes() for path in registry.glob("*")}
    put(fixture, data)
    try:
        confirmation = repo / "confirmation.json"
        plan = read(confirmation)["launch_plan"]
        result = _invoke(repo, wrapper, "run", repo.parent / "first-experiment",
            str(repo / "qualification.json"), file_sha256(repo / "qualification.json"),
            "--confirmation", str(confirmation), "--confirmation-sha256", file_sha256(confirmation),
            "--launch-plan", plan["path"], "--launch-plan-sha256", plan["sha256"])
        assert result.returncode != 0
        assert b"worker is not owned by qualified observer" in result.stderr
        assert before == {path.name: path.read_bytes() for path in registry.glob("*")}
    finally:
        fixture.write_bytes(previous)


@pytest.mark.parametrize("field", list(entry.FLAGS) + ["retained_executed"])
def test_incomplete_qualification_cannot_authorize(
        native_fixture: tuple[Path, Path], field: str) -> None:
    repo, _ = native_fixture
    q = read(repo / "qualification.json")
    q[field] = field == "retained_executed"
    raw = entry.encode(q)
    import hashlib

    with pytest.raises(ValueError, match="incomplete or inputs changed"):
        entry.receipt(repo, raw, hashlib.sha256(raw).hexdigest(),
                      EntryBoundary(repo, repo.parent / "unused", "qualify"), read(repo / "fixture.json")["bundle"])


def test_historical_guard_rejects_new_e47_sources_without_widening(
        native_fixture: tuple[Path, Path]) -> None:
    from space_nav.research_e41 import continuation_entry as historical

    repo, _ = native_fixture
    destination = repo / historical.PRIOR_Q
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPO / historical.PRIOR_Q, destination)
    source = read(destination)["inputs"]["sources"]
    source["src/space_nav/research_e47/native_entry.py"] = "a" * 64
    with pytest.raises(ValueError, match="undeclared executable"):
        historical.compatibility(repo, source, read(repo / "fixture.json")["bundle"])


@pytest.mark.parametrize("damage", ["pin", "parent-symlink", "traversal"])
def test_descriptor_refuses_changed_or_unsafe_bytes(tmp_path: Path, damage: str) -> None:
    path = tmp_path / "record.json"
    put(path, {"valid": True})
    item = _pin(tmp_path, path.name)
    if damage == "pin":
        item["sha256"] = "0" * 64
    elif damage == "traversal":
        item["path"] = "../record.json"
    else:
        linked = tmp_path / "linked"
        linked.symlink_to(tmp_path, target_is_directory=True)
        item["path"] = "linked/record.json"
    with pytest.raises(ValueError, match="descriptor"):
        entry.descriptor(tmp_path, item)


def test_frozen_baseline_uses_exact_serialized_operands_across_tuple_list_parity(tmp_path: Path) -> None:
    response, center, before = _fixture()
    before["residual"]["residual_si"] = list(n.decode(
        before["residual"]["signed_rL_minus_rR_vL_minus_vR_mass_kg_hex"], 7))
    base = {"seed": {"initial_mass_kg_hex": (2000.0).hex(), "dry_mass_kg_hex": (500.0).hex()},
            "mass_rate": (1.0).hex()}
    bundle = {"anchor": {"epochs_tdb_s_hex": n.words((0.0, 20.0, 100.0, 980.0, 1000.0))}}
    domain = continuation._domain(center, bundle, base)
    proposed = optimization.solve(response, before, domain, 0.25)
    assert proposed["admitted"]
    put(tmp_path / "input.json", {"model": response, "baseline": before, "domain": {
        "center_hex": center, "epochs_tdb_s_hex": n.words(domain.epochs_tdb_s),
        "initial_mass_kg": 2000.0, "dry_mass_kg": 500.0, "mass_rate_kg_s": 1.0}})
    put(tmp_path / "proposal.json", {"schema": entry.saved_entry.SCHEMA,
        "input_sha256": file_sha256(tmp_path / "input.json"), "sources": {}, "runtime": {},
        "retained_execution_authorized": False, "physical_validation": False, "proposal": proposed})
    q = {"proposal": _pin(tmp_path, "proposal.json"), "proposal_input": _pin(tmp_path, "input.json"),
         "proposal_sources": {}, "proposal_runtime": {}}
    actual = deepcopy(before)
    actual["residual"]["residual_si"] = tuple(actual["residual"]["residual_si"])
    actual["left_state_hex"] = tuple(actual["left_state_hex"])
    store = SimpleNamespace(bundle=bundle, checked=lambda *args: deepcopy(actual))
    initial = {"center_hex": center, "t2": "baseline-T2", "model": response, "radius_hex": (2.0).hex()}
    assert entry.frozen_proposal(tmp_path, q, initial, store, base) == proposed
    assert initial["radius_hex"] == (0.25).hex()
    damaged = list(actual["residual"]["residual_si"])
    damaged[0] = math.nextafter(damaged[0], math.inf)
    actual["residual"]["residual_si"] = tuple(damaged)
    with pytest.raises(ValueError, match="frozen proposal baseline differs"):
        entry.frozen_proposal(tmp_path, q, initial, store, base)

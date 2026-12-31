"""Cold continuous validation entry; all stores, OS and Git facts are manufactured."""
from __future__ import annotations

from copy import deepcopy
import math
from pathlib import Path
import shutil
from typing import Any

import pytest

from ignition_entry_data import put
from immutable_test_template import copy_template
from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e33.native import qualification_inputs
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import read
from space_nav.research_e41 import numerics as n
from space_nav.research_e41.storage import files
from space_nav.research_e47 import model, native_entry as entry, owner, parent_check, seed, validation
from space_nav.research_native_epoch.ladder_entry import bridge
import test_e46_store as store_fixture
import test_e47_continuous_bridge as parent_fixture
from test_e47_seed import _resource_metadata
from test_e47_model import _fixture
from test_e47_continuous_bridge import E47Parent
from test_e47_coverage_expansion import _parent as coverage_parent, _plan as coverage_plan
from test_e47_validation import _setup
from test_e47_native_entry import (
    REPO, EntryBoundary, PersistedEvaluator, PersistentEndpoints, _cold_wrapper, _export_store,
    _invoke, _load_store, _pin,
)
from test_e47_native_entry import native_fixture as native_fixture

Record = dict[str, Any]
GRANT = "docs/adr/experiments/0460/authorization-update/user-request.txt"


def _invalid_state(repo: Path, *, boundary_center: bool = False) -> tuple[Record, PersistentEndpoints]:
    fixture = read(repo / "fixture.json")
    bundle = fixture["bundle"]
    base = deepcopy(bundle["original_base"])
    center = list(bundle["center_hex"])
    if boundary_center:
        center[4] = (math.pi / 2.0).hex()
        bundle["center_hex"] = center
        bundle["anchor"]["controls_and_phase_hex"] = center
    store = PersistentEndpoints(repo.parent / "pure-readonly", center, bundle, base)
    before = store.row("baseline-T2")
    good, _, _ = _fixture()
    previous = n.words(tuple(value - 0.1 * scale for value, scale in zip(
        n.decode(center, 7), n.D, strict=True)))
    bad = model.accepted_update(good, before, before, previous, center,
        store.profiles("baseline-T2", "baseline-T3")["profile_anchor"])
    assert not bad["admitted"] and bad["validation_plan"]["axes"] == list(range(7))
    assert model.audit(bad) == bad
    fixture.update(e47_model=bad, e47_radius_hex=(1.5).hex(), manufactured_cancel_after_observations=13)
    put(repo / "fixture.json", fixture)
    initial = {"center_hex": center, "t2": "baseline-T2", "t3": "baseline-T3",
               "model": bad, "radius_hex": (1.5).hex()}
    return initial, store


def _bind_launch(repo: Path) -> None:
    """Rebind manufactured process facts after changing a qualified action."""
    q = read(repo / "qualification.json")
    pin = file_sha256(repo / "qualification.json")
    proof = read(entry.descriptor(repo, q["lifecycle_proof"]))
    observer = repo.parent / "validation-observer"
    plan = {"schema": owner.PLAN, "label": "org.ariadna.manufactured.validation",
        "uid": owner.runtime()["uid"], "cwd": str(repo), "output": str(observer),
        "qualification_sha256": pin, "proposal_sha256": q["proposal"]["sha256"],
        "interactive_app_identity": proof["scope"]["interactive_app_identity"],
        "argv": [owner.runtime()["executable"], "-IB", "-m", "space_nav.research_e47.native_entry",
            "run", str(repo.parent / "validation-episode"), str(repo), str(repo / "qualification.json"),
            pin, "--confirmation", str(repo / "confirmation.json")]}
    put(observer / "plan.json", plan)
    put(repo / "confirmation.json", {"schema": "ariadna-e47-retained-confirmation-v1",
        "qualification_sha256": pin, "proposal_sha256": q["proposal"]["sha256"],
        "launch_plan": {"path": str(observer / "plan.json"), "sha256": file_sha256(observer / "plan.json")},
        "first_retained_experiment_authorized": True, "full_campaign_authorized": True,
        "standing_user_authorization": q["standing_user_authorization"],
        "manufactured_not_user_authority": True})


def _replace_action(repo: Path, record: Record) -> None:
    put(repo / "starting-plan.json", record)
    q = read(repo / "qualification.json")
    q["proposal"] = _pin(repo, "starting-plan.json")
    put(repo / "qualification.json", q)
    put(repo / "committed-qualification.json", q)
    _bind_launch(repo)


def _run_args(repo: Path) -> tuple[str, ...]:
    confirmation = repo / "confirmation.json"
    plan = read(confirmation)["launch_plan"]
    return (str(repo / "qualification.json"), file_sha256(repo / "qualification.json"),
        "--confirmation", str(confirmation), "--confirmation-sha256", file_sha256(confirmation),
        "--launch-plan", plan["path"], "--launch-plan-sha256", plan["sha256"])


def _claims(repo: Path) -> Record:
    return {str(path.relative_to(repo.parent)): path.read_bytes()
            for path in EntryBoundary.recovery_registry(repo).rglob("*.claim")}


def _persisted_case(repo: Path, root: Path, action: str) -> Record:
    """Make artificial old facts once, retaining real recursive stores and audits."""
    assert action in ("coverage-expansion", "terminal-confirmation")
    data = read(repo / "fixture.json")
    bundle = data["bundle"]
    actual = EntryBoundary.inputs(repo)
    original_factory = store_fixture.manufactured.fixture_data
    original_sources = parent_fixture.source_fixture

    def factory() -> tuple[Record, Record, Record, Record]:
        _, _, invocation, authority = original_factory()
        base = deepcopy(bundle["original_base"])
        base["manifest"] = {"schema": "ariadna-e33-native-manifest-v1", "head": "1" * 40,
            "qualification_sha256": "a" * 64, **deepcopy(actual),
            "forces": deepcopy(base["manifest"]["forces"])}
        _resource_metadata(base, "a" * 64)
        return deepcopy(bundle), base, invocation, authority

    def sources(path: Path) -> tuple[Path, Record, Record, Record]:
        old_repo, _, _, runtime = original_sources(path)
        shutil.copytree(repo / "src", old_repo / "src", dirs_exist_ok=True)
        current = parent_check.sources(old_repo)
        assert current == actual["sources"] and runtime == actual["runtime"]
        old = {name: pin for name, pin in current.items() if "/research_e47/" not in name}
        return old_repo, old, current, runtime

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(store_fixture.manufactured, "fixture_data", factory)
        patch.setattr(parent_fixture, "source_fixture", sources)
        if action == "coverage-expansion":
            parent, _, _ = coverage_parent(patch, root)
        else:
            parent = E47Parent(patch, root, closed=True, deferred_model=True)
        parent.base["manifest"]["sources"] = deepcopy(actual["sources"])
        _resource_metadata(parent.base, "c" * 64)
        parent.bridge = bridge(read(repo / "qualification.json")["terminal_bridge"], bundle)
        parent.persist()
        current = parent.open()
        initial = seed.initial(parent.value, current)
        selected = (coverage_plan(parent, current, initial) if action == "coverage-expansion"
                    else entry.terminal_plan(initial, current))
        metadata = {"parent": _export_store(parent.parent),
            "evaluator": {"boundary_count": 12,
                "residual_si": [1000.0, 0.0, 0.0, 0.001, 0.0, 0.0]
                    if action == "coverage-expansion" else [0.0] * 6},
            "arrival_vinf_m_s": [1.0, 0.0, 0.0]}
        put(repo / "persisted-parent.json", metadata)
        data["persisted_parent"] = _pin(repo, "persisted-parent.json")
        put(repo / "fixture.json", data)
        q = read(repo / "qualification.json")
        q.update(schema=entry.CONTINUOUS_SCHEMA, initial_action=action,
            standing_user_authorization=_pin(repo, GRANT))
        q["lineage"] = {"parent_run": str(parent.parent.root), **{
            key: {"path": str(parent.paths[field]), "sha256": file_sha256(parent.paths[field])}
            for key, field in (("prefix", "prefix"), ("seed", "seed"), ("seed_review", "review"))}}
        q["proposal_input"] = deepcopy(q["lineage"]["seed"])
        put(repo / "qualification.json", q)
        _replace_action(repo, selected)
        return {"initial": initial, "selected": selected,
                "actual_scaled": list(n.scaled(current.row(initial["t2"]))), "parent_root": str(root),
                "parent_files": files(root)}


@pytest.fixture(params=["coverage-expansion", "terminal-confirmation"])
def persisted_fixture(request: pytest.FixtureRequest, tmp_path: Path) -> tuple[Path, Path, Record]:
    original, _ = request.getfixturevalue("native_fixture")
    repo = tmp_path / "repo"
    copy_template(original, repo)
    grant = repo / GRANT
    grant.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPO / GRANT, grant)
    root = tmp_path / "original-parents"
    root.mkdir()
    retained = _persisted_case(repo, root, request.param)
    wrapper = tmp_path / "cold-persisted.py"
    _cold_wrapper(wrapper)
    return repo, wrapper, retained


def test_persisted_recursive_store_reopens_without_regenerating_any_parent_receipt(
        persisted_fixture: tuple[Path, Path, Record]) -> None:
    repo, _, retained = persisted_fixture
    metadata = read(repo / "persisted-parent.json")
    bundle = read(repo / "fixture.json")["bundle"]
    from types import SimpleNamespace

    archive = SimpleNamespace(candidate=SimpleNamespace(arrival_v_infinity_m_s=(1.0, 0.0, 0.0)))
    evaluator = PersistedEvaluator(bundle, bundle["original_base"], metadata["evaluator"])
    try:
        parent = _load_store(metadata["parent"], archive)
        assert isinstance(parent, seed.SeededObservations)
        assert parent.profiles(*seed.ALIASES)["pass"]
        assert files(Path(retained["parent_root"])) == retained["parent_files"]
        assert not any(kind in ("prepare", "forward", "reverse") for kind, _, _ in evaluator.events)
    finally:
        evaluator._monkeypatch.undo()


def test_actual_cold_persisted_coverage_and_deferred_terminal_all_entry_modes(
        persisted_fixture: tuple[Path, Path, Record]) -> None:
    """Actual isolated entry/auditors with manufactured immutable parent facts."""
    repo, wrapper, retained = persisted_fixture
    qualification = repo / "qualification.json"
    q, pin = read(qualification), file_sha256(qualification)
    action = q["initial_action"]
    assert q["proposal_input"] == q["lineage"]["seed"]
    assert q["standing_user_authorization"]["sha256"] == entry.CAMPAIGN_GRANT_SHA256
    assert _claims(repo) == {}
    for mode in ("inventory", "qualify", "preflight"):
        output = repo.parent / (mode + ".json")
        args = () if mode == "inventory" else (str(qualification), pin)
        process = _invoke(repo, wrapper, mode, output, *args)
        (repo.parent / (mode + ".stdout")).write_bytes(process.stdout)
        (repo.parent / (mode + ".stderr")).write_bytes(process.stderr)
        assert process.returncode == 0, process.stderr.decode()
        assert b"science-imports:0" in process.stdout and _claims(repo) == {}
    preflight = read(repo.parent / "preflight.json")
    assert preflight["initial_action"] == action and preflight["initial_action_admitted"]
    assert preflight["attempted_arcs"] == 0 and preflight["proposal_admitted"] is None
    root = repo.parent / "validation-episode"
    run = _invoke(repo, wrapper, "run", root, *_run_args(repo))
    (repo.parent / "run.stdout").write_bytes(run.stdout)
    (repo.parent / "run.stderr").write_bytes(run.stderr)
    assert run.returncode == 0, run.stderr.decode()
    assert b"native-imports:0" in run.stdout
    result = read(root / "result.json")
    events = [read(path) for path in sorted((root / "events").glob("event-*.json"))]
    assert result["accepted_steps"] == 0 and not result["physical_validation"]
    assert result["last_center_hex"] == retained["initial"]["center_hex"]
    if action == "coverage-expansion":
        assert result["outcome"] == "unresolved-current-response"
        assert len(events) == 1 and events[0]["kind"] == "refresh"
        assert len(events[0]["refs"]) == 29
        assert len(list((root / "observations").iterdir())) == 28
        assert events[0]["model"]["kind"] == "observed" and not events[0]["model"]["admitted"]
        assert events[0]["model"].get("scope") is None
        assert read(root / "initial.json")["model"]["admitted"]
        selected = read(root / events[0]["validation_plan"]["path"])
        assert selected["purpose"] == action and selected["prior_scope"]["axes"] == [3, 4, 6]
        assert selected["axes"] == list(range(7))
    else:
        assert action == "terminal-confirmation" and result["outcome"] == "numerical-orbit-closed"
        assert len(events) == 1 and events[0]["kind"] == "confirmation"
        assert list((root / "observations").iterdir()) == []
        assert not (root / "validation-plans").exists()
        selected = retained["selected"]
        assert selected["predictor_used"] is False and selected["new_full_forward_baseline"] is False
        assert retained["initial"]["model"]["baseline_scaled"] != retained["actual_scaled"]
        assert set(path.name for path in (root / "confirmation").iterdir()) == {"T2", "T3"}
        assert events[0]["confirmation"]["attempted_arcs"] == 2
    before = _claims(repo)
    assert len(before) == 1 and read(root / "process.json")["status"] == "returned"
    checked = _invoke(repo, wrapper, "check", root)
    (repo.parent / "check.stdout").write_bytes(checked.stdout)
    (repo.parent / "check.stderr").write_bytes(checked.stderr)
    assert checked.returncode == 0, checked.stderr.decode()
    assert b"science-imports:0" in checked.stdout and _claims(repo) == before
    assert files(Path(retained["parent_root"])) == retained["parent_files"]


def test_refused_stencil_fixture_is_an_actual_reconstructed_boundary_plan(tmp_path: Path) -> None:
    bundle, base, state, _ = _setup()
    bundle.update(center_hex=state["center_hex"], original_base=base)
    bundle["anchor"]["controls_and_phase_hex"] = state["center_hex"]
    put(tmp_path / "fixture.json", {"bundle": bundle})
    initial, store = _invalid_state(tmp_path, boundary_center=True)
    assert float.fromhex(initial["center_hex"][4]) == math.pi / 2.0
    plan = validation.starting_plan(initial, store.bundle, store.base, store,
        rationale="A center at the exact elevation boundary cannot admit both signs")
    assert not plan["admitted"] and plan["reason"] == "represented-stencil-collapse"
    assert validation.audit_starting_plan(plan, initial, store.bundle, store.base, store) == plan
    assert store.calls == []


@pytest.fixture
def validation_fixture(request: pytest.FixtureRequest, tmp_path: Path) -> tuple[Path, Path]:
    """Use real saved-input/native auditors with a manufactured invalid model."""
    original, _ = request.getfixturevalue("native_fixture")
    repo = tmp_path / "repo"
    copy_template(original, repo)
    grant = repo / GRANT
    grant.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPO / GRANT, grant)
    assert file_sha256(grant) == entry.CAMPAIGN_GRANT_SHA256
    initial, store = _invalid_state(repo)
    selected = validation.starting_plan(initial, store.bundle, store.base, store,
        rationale="Manufactured right-only measurements exercise the qualified cold entry")
    assert selected["admitted"] and selected["new_observations"] == 12 and store.calls == []
    put(repo / "prefix.json", {"schema": "ariadna-e47-progress-v1", "prefix_valid": True,
        "resume_authorized": False, "manufactured": True})
    put(repo / "seed.json", {"schema": seed.E47_INPUT, "manufactured": True,
        "initial": initial})
    q = read(repo / "qualification.json")
    q.update(schema=entry.CONTINUOUS_SCHEMA, initial_action="model-validation",
        standing_user_authorization=_pin(repo, GRANT))
    q["lineage"]["prefix"] = _pin(repo, "prefix.json")
    q["lineage"]["seed"] = _pin(repo, "seed.json")
    q["proposal_input"] = deepcopy(q["lineage"]["seed"])
    put(repo / "qualification.json", q)
    _replace_action(repo, selected)
    wrapper = tmp_path / "cold-validation.py"
    _cold_wrapper(wrapper)
    return repo, wrapper


def test_actual_cold_inventory_qualify_preflight_validation_run_and_nonclaiming_check(
        validation_fixture: tuple[Path, Path]) -> None:
    repo, wrapper = validation_fixture
    q = read(repo / "qualification.json")
    pin = file_sha256(repo / "qualification.json")
    assert q["proposal_input"] == q["lineage"]["seed"]
    assert q["standing_user_authorization"]["sha256"] == entry.CAMPAIGN_GRANT_SHA256
    assert read(entry.descriptor(repo, q["proposal"]))["schema"] == validation.SCHEMA
    assert _claims(repo) == {}
    for mode in ("inventory", "qualify", "preflight"):
        output = repo.parent / (mode + ".json")
        before = _claims(repo)
        args = () if mode == "inventory" else (str(repo / "qualification.json"), pin)
        process = _invoke(repo, wrapper, mode, output, *args)
        (repo.parent / (mode + ".stdout")).write_bytes(process.stdout)
        (repo.parent / (mode + ".stderr")).write_bytes(process.stderr)
        assert process.returncode == 0, process.stderr.decode()
        assert b"science-imports:0" in process.stdout
        assert _claims(repo) == before
    preflight = read(repo.parent / "preflight.json")
    assert preflight["initial_action"] == "model-validation" and preflight["initial_action_admitted"]
    assert preflight["proposal_admitted"] is None and preflight["attempted_arcs"] == 0
    assert not preflight["retained_execution_authorized"]
    root = repo.parent / "validation-episode"
    process = _invoke(repo, wrapper, "run", root, *_run_args(repo))
    (repo.parent / "run.stdout").write_bytes(process.stdout)
    (repo.parent / "run.stderr").write_bytes(process.stderr)
    assert process.returncode == 0, process.stderr.decode()
    assert b"native-imports:0" in process.stdout
    result = read(root / "result.json")
    assert result["outcome"] == "cancelled" and result["accepted_steps"] == 0
    assert result["last_center_hex"] == read(repo / "fixture.json")["bundle"]["center_hex"]
    assert not result["physical_validation"] and not result["orbit_closure"]
    events = [read(path) for path in sorted((root / "events").glob("event-*.json"))]
    assert [event["kind"] for event in events] == ["refresh", "attempt"]
    refreshed, attempt = events
    assert refreshed["model"]["kind"] == "coordinate-observed" and len(refreshed["refs"]) == 13
    assert refreshed["model"]["scope"]["axes"] == [3, 4, 6]
    assert refreshed["model"]["scope"]["radius_cap_normalized"] == 0.125
    assert attempt["proposal"]["admitted"] and attempt["proposal"]["solver_returns"]
    assert attempt["cancelled_before_t3"] and attempt["t3"] is None
    offset = n.decode(attempt["proposal"]["offset_hex"], 7)
    assert all(offset[axis] == 0.0 for axis in (0, 1, 2, 5))
    assert all(abs(value) <= 0.125 for value in offset)
    assert read(root / "process.json")["status"] == "returned"
    before = _claims(repo)
    assert len(before) == 1
    checked = _invoke(repo, wrapper, "check", root)
    (repo.parent / "check.stdout").write_bytes(checked.stdout)
    (repo.parent / "check.stderr").write_bytes(checked.stderr)
    assert checked.returncode == 0, checked.stderr.decode()
    assert b"science-imports:0" in checked.stdout and _claims(repo) == before


@pytest.mark.parametrize("damage", ["accepted-profile", "refused-stencil"])
def test_semantic_starting_plan_refusal_precedes_output_and_claim(
        validation_fixture: tuple[Path, Path], damage: str) -> None:
    repo, wrapper = validation_fixture
    q = read(repo / "qualification.json")
    selected = read(entry.descriptor(repo, q["proposal"]))
    if damage == "accepted-profile":
        selected["accepted_profile_sha256"] = "0" * 64
    else:
        initial, store = _invalid_state(repo, boundary_center=True)
        selected = validation.starting_plan(initial, store.bundle, store.base, store,
            rationale="Manufactured boundary center makes the selected signed stencil unrepresentable")
        assert not selected["admitted"] and selected["reason"] == "represented-stencil-collapse"
        assert validation.audit_starting_plan(selected, initial, store.bundle, store.base, store) == selected
        put(repo / "seed.json", {"schema": seed.E47_INPUT, "manufactured": True, "initial": initial})
        q["lineage"]["seed"] = _pin(repo, "seed.json")
        q["proposal_input"] = deepcopy(q["lineage"]["seed"])
        put(repo / "qualification.json", q)
    _replace_action(repo, selected)
    root = repo.parent / "validation-episode"
    before = _claims(repo)
    for mode, target, extra in (
        ("preflight", repo.parent / "refused-preflight.json",
         (str(repo / "qualification.json"), file_sha256(repo / "qualification.json"))),
        ("run", root, _run_args(repo)),
    ):
        process = _invoke(repo, wrapper, mode, target, *extra)
        (repo.parent / (mode + ".refused.stderr")).write_bytes(process.stderr)
        assert process.returncode != 0
        assert b"starting validation" in process.stderr
        assert not target.exists() and _claims(repo) == before


def test_validation_input_must_be_exact_lineage_seed_before_claim(
        validation_fixture: tuple[Path, Path]) -> None:
    repo, wrapper = validation_fixture
    q = read(repo / "qualification.json")
    put(repo / "different-seed.json", read(repo / "seed.json") | {"different": True})
    q["proposal_input"] = _pin(repo, "different-seed.json")
    put(repo / "qualification.json", q)
    put(repo / "committed-qualification.json", q)
    _bind_launch(repo)
    root = repo.parent / "validation-episode"
    process = _invoke(repo, wrapper, "run", root, *_run_args(repo))
    assert process.returncode != 0 and b"exact admitted seed" in process.stderr
    assert not root.exists() and _claims(repo) == {}


@pytest.mark.parametrize("t2_confirmed", [False, True])
def test_postvalidation_episode_solver_refuses_latest_rejected_parent_controls_before_observe(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, t2_confirmed: bool) -> None:
    parent = E47Parent(monkeypatch, tmp_path, rejected=True, rejected_t2_confirmed=t2_confirmed)
    store = parent.open()
    initial = seed.initial(parent.value, store)
    last = read(parent.parent.root / "events/event-00000000.json")
    raw = read(seed.physical_path(parent.parent, last["candidate"]) / "case.json")["raw_hex"]
    offset = tuple((float.fromhex(value) - float.fromhex(center)) / scale
        for value, center, scale in zip(raw, initial["center_hex"], n.D, strict=True))
    selected: Record = {"admitted": True, "offset_hex": n.words(offset)}
    calls: list[list[str]] = []

    def manufactured_solver(*args: Any, **kwargs: Any) -> Record:
        return deepcopy(selected)

    def manufactured_observe(controls: list[str], role: str, frozen: list[str] | None = None) -> str:
        calls.append(controls)
        return "manufactured-dispatch"

    monkeypatch.setattr(entry.optimization, "solve", manufactured_solver)
    monkeypatch.setattr(store, "observe", manufactured_observe)
    solver = entry.episode_solver({"proposal": None}, store)
    domain = entry.continuation._domain(initial["center_hex"], store.bundle, parent.base)

    def dispatch() -> str:
        proposal = solver(initial["model"], store.row(initial["t2"]), domain, 0.75)
        return store.observe(n.words(domain.controls(n.decode(proposal["offset_hex"], 7))), "T2")

    with pytest.raises(ValueError, match="before repeating the rejected parent candidate"):
        dispatch()
    assert calls == []
    selected["offset_hex"] = n.words((2.0 * offset[0], *offset[1:]))
    assert dispatch() == "manufactured-dispatch" and len(calls) == 1


def test_coverage_entry_prepares_real_checked_store_without_faking_invalidation(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    parent, store, initial = coverage_parent(monkeypatch, tmp_path)
    plan = coverage_plan(parent, store, initial)
    repo = tmp_path / "entry-action-data"
    repo.mkdir()
    put(repo / "seed.json", parent.value)
    put(repo / "starting-plan.json", plan)
    source = _pin(repo, "seed.json")
    q = {"schema": entry.CONTINUOUS_SCHEMA, "initial_action": "coverage-expansion",
        "proposal": _pin(repo, "starting-plan.json"), "proposal_input": source,
        "lineage": {"seed": deepcopy(source)}}
    before = entry.encode(initial)
    prepared = entry.prepare_initial_action(repo, q, initial, store, parent.base)
    assert prepared == {"kind": "coverage-expansion", "proposal": None, "validation_plan": plan}
    assert entry.encode(initial) == before and initial["model"]["admitted"]
    assert entry.execution_policy(q, plan).initial_refresh(initial)
    changed = deepcopy(plan)
    changed["purpose"] = "model-validation"
    put(repo / "wrong-purpose.json", changed)
    q["proposal"] = _pin(repo, "wrong-purpose.json")
    with pytest.raises(ValueError, match="purpose differs"):
        entry.prepare_initial_action(repo, q, initial, store, parent.base)


def test_supplied_manufactured_runtime_is_copied_before_resource_hashes(tmp_path: Path) -> None:
    from ignition_entry_data import synthetic_bundle

    supplied = qualification_inputs(REPO)["runtime"]
    original = deepcopy(supplied)
    bundle, _ = synthetic_bundle(tmp_path, runtime=supplied)
    base = bundle["original_base"]
    assert supplied == original
    assert base["manifest"]["runtime"] == base["saved"]["reference_manifest"] == original
    assert base["seed"]["resources"]["runtime_sha256"] == digest(original)
    assert base["seed"]["resources_sha256"] == digest(base["seed"]["resources"])
    base["manifest"]["runtime"]["id"] = "deliberately changed manufactured copy"
    base["manifest"]["runtime"]["packages"]["numpy"]["build"] = "changed manufactured build"
    assert supplied == original
    assert base["saved"]["reference_manifest"] == original


def test_manufactured_native_stack_binds_current_runtime_before_qualification(
        request: pytest.FixtureRequest) -> None:
    repo, _ = request.getfixturevalue("native_fixture")
    data = read(repo / "fixture.json")
    runtime = qualification_inputs(REPO)["runtime"]
    base = data["bundle"]["original_base"]
    assert data["runtime"] == base["manifest"]["runtime"] == runtime
    assert base["saved"]["reference_manifest"] == runtime
    assert base["seed"]["resources"]["runtime_sha256"] == digest(runtime)
    assert base["seed"]["resources_sha256"] == digest(base["seed"]["resources"])
    q = read(repo / "qualification.json")
    assert q["inputs"]["runtime"] == runtime
    assert read(repo / "committed-qualification.json") == q


def test_fully_rehashed_wrong_runtime_is_refused_by_actual_entry(
        request: pytest.FixtureRequest, tmp_path: Path) -> None:
    original, wrapper = request.getfixturevalue("native_fixture")
    repo = tmp_path / "wrong-runtime-repo"
    copy_template(original, repo)
    actual = deepcopy(EntryBoundary.inputs(repo)["runtime"])
    q = read(repo / "qualification.json")
    q["inputs"]["runtime"]["id"] = "deliberately wrong manufactured runtime"
    put(repo / "qualification.json", q)
    put(repo / "committed-qualification.json", q)
    pin = file_sha256(repo / "qualification.json")
    assert read(repo / "qualification.json")["inputs"]["runtime"] != actual
    assert EntryBoundary.inputs(repo)["runtime"] == actual
    output = tmp_path / "wrong-runtime-preflight"
    before = _claims(repo)
    process = _invoke(repo, wrapper, "preflight", output, str(repo / "qualification.json"), pin)
    assert process.returncode != 0
    assert b"E47 qualification incomplete or inputs changed" in process.stderr
    assert b"qualification digest differs" not in process.stderr
    assert not output.exists() and _claims(repo) == before

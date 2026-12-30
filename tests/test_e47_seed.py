"""Original-identity seed reuse through the actual FullObservations boundary."""
from __future__ import annotations

from copy import deepcopy
import math
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import read
from space_nav.research_e41 import continuation_model, continuation_store
from space_nav.research_e41.storage import files
from space_nav.research_e47 import seed
from test_e46_store import StoreBoundary

Record = dict[str, Any]


def _resource_metadata(base: Record, qualification: str) -> None:
    manifest = base["manifest"]
    manifest["qualification_sha256"] = qualification
    resources = base["seed"]["resources"]
    resources.update(source_sha256=digest(manifest["sources"]),
                     runtime_sha256=digest(manifest["runtime"]),
                     force_resources_sha256=digest(manifest["forces"]),
                     qualification_sha256=qualification)
    base["seed"]["resources_sha256"] = digest(resources)


class SeedFixture:
    """Real store, small artificial evaluator, and independently pinned old inputs."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, root: Path, *,
                 sources: Record | None = None, next_sources: Record | None = None,
                 runtime: Record | None = None,
                 initial_residual: tuple[float, ...] | None = None) -> None:
        parent_root = root / "parent"
        parent_root.mkdir()
        f = self.physical = StoreBoundary(monkeypatch, parent_root)
        if initial_residual is not None:
            f.residual_for_trial = lambda trial: initial_residual
        f.base["manifest"]["sources"] = {
            "src/space_nav/trajectory.py": "1" * 64,
            "src/space_nav/research_e41/continuation.py": "2" * 64}
        f.base["manifest"]["runtime"] = {"id": "artificial-same-runtime"}
        if sources is not None:
            f.base["manifest"]["sources"] = sources
        if runtime is not None:
            f.base["manifest"]["runtime"] = runtime
        f.store.invocation["qualification_sha256"] = "a" * 64
        _resource_metadata(f.base, "a" * 64)
        f.store._configuration_sha256 = f.store._configuration()
        self.center = f.raw
        self.center[0] = (float.fromhex(self.center[0]) + 0.001).hex()
        t2 = f.store.observe(self.center, "T2")
        a = f.store.row(t2)
        t3 = f.store.observe(self.center, "T3", a["cutoff"])
        b = f.store.row(t3)
        profile = f.store.profiles(t2, t3)
        observed = continuation_model.observed(profile["profile_anchor"], [deepcopy(a) for _ in range(29)],
                                               (0.25, 0.125), provenance={"artificial": True})
        self.parent = continuation_store.FullObservations(parent_root, f.bundle, f.base, f.store.archive,
            repo=root, invocation=f.store.invocation, bridge=f.store.bridge,
            baseline_rows={}, baseline_report={})
        self.value = {
            "schema": "ariadna-e47-authenticated-observed-e46-input-v1",
            "center_hex": self.center, "domain": {"center_hex": self.center},
            "model": observed, "baseline": seed._project(a), "t3": seed._project(b),
            "provenance": {"observation_inputs": {
                role: {"path": str(self.parent.path(ref) / "observation.json"),
                       "sha256": file_sha256(self.parent.path(ref) / "observation.json")}
                for role, ref in (("T2", t2), ("T3", t3))}}}
        self.prefix = {"schema": "ariadna-e46-progress-v1", "prefix_valid": True,
                       "complete": False, "resume_authorized": False,
                       "last_state": {"center_hex": self.center, "model": observed, "t2": t2, "t3": t3}}
        self.prefix["last_state_sha256"] = digest(self.prefix["last_state"])
        self.base = deepcopy(f.base)
        self.base["manifest"]["sources"]["src/space_nav/research_e41/continuation.py"] = "3" * 64
        self.base["manifest"]["sources"]["src/space_nav/research_e47/seed.py"] = "4" * 64
        if next_sources is not None:
            self.base["manifest"]["sources"] = next_sources
        self.invocation = f.store.invocation | {"qualification_sha256": "b" * 64}
        _resource_metadata(self.base, "b" * 64)
        self.bridge = f.store.bridge | {"canonical_record_sha256": "c" * 64}
        self.review = seed.review_inputs(self.parent, self.prefix, self.value, self.base,
                                         self.invocation, self.bridge)
        self.paths = {name: root / f"{name}.json" for name in ("prefix", "seed", "review")}
        for name, record in (("prefix", self.prefix), ("seed", self.value), ("review", self.review)):
            self.paths[name].write_bytes(encode(record))
        self.root = root / "new"
        self.root.mkdir()
        self.repo = root
        self.kwargs: Record = {
            "repo": root, "invocation": self.invocation, "bridge": self.bridge, "parent": self.parent,
            "prefix_path": self.paths["prefix"], "prefix_sha256": file_sha256(self.paths["prefix"]),
            "seed_path": self.paths["seed"], "seed_sha256": file_sha256(self.paths["seed"]),
            "review_path": self.paths["review"], "review_sha256": file_sha256(self.paths["review"])}
        # The injected native boundary now expects the new physical manifest;
        # the historical parent store still holds its original base object.
        f.base = self.base

    def open(self, manifest: Record | None = None) -> seed.SeededObservations:
        return seed.open_seed(self.root, self.physical.bundle, self.base, self.parent.archive,
                              manifest, **self.kwargs)


@pytest.fixture
def example(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SeedFixture:
    return SeedFixture(monkeypatch, tmp_path)


def test_seed_reads_original_pair_without_dispatch_copy_or_e45_certificate(example: SeedFixture) -> None:
    f = example
    before = files(f.parent.root)
    calls = len(f.physical.events)
    store = f.open()
    assert isinstance(store, continuation_store.FullObservations)
    assert store.checked("baseline-T2", f.center, "T2") == f.parent.row(f.prefix["last_state"]["t2"])
    assert store.checked("baseline-T3", f.center, "T3", f.value["baseline"]["cutoff"]) == f.parent.row(
        f.prefix["last_state"]["t3"])
    pair = store.profiles(*seed.ALIASES)
    assert pair["pass"] and "baseline_certificate" not in pair
    assert len(pair["boundaries"]) == f.physical.boundary_count + 1
    assert store.bundle["center_hex"] == f.center
    assert store.bundle["anchor"]["controls_and_phase_hex"] == f.center
    assert store.bundle["anchor"]["epochs_tdb_s_hex"] == f.value["baseline"]["trial"]["epochs"]
    assert not store.cache and not (f.root / "observations").exists()
    evidence = store.evidence(seed.ALIASES)
    assert str(f.paths["prefix"]) in evidence
    assert any(str(f.parent.root / "observations") in name for name in evidence)
    assert continuation_store.BASELINE_PATH not in evidence
    assert files(f.parent.root) == before
    assert not any(kind in ("prepare", "forward", "reverse") for kind, _, _ in f.physical.events[calls:])
    initial = seed.initial(f.value, store)
    assert initial["center_hex"] == f.center and (initial["t2"], initial["t3"]) == seed.ALIASES


def test_persisted_seed_matches_reconstructed_nested_tuple_words(example: SeedFixture) -> None:
    f = example
    persisted = read(f.paths["seed"])
    key = "signed_rL_minus_rR_vL_minus_vR_mass_kg_hex"
    for role, field in (("T2", "baseline"), ("T3", "t3")):
        ref = f.prefix["last_state"][role.lower()]
        reconstructed = f.parent.row(ref)
        reconstructed["residual"][key] = tuple(reconstructed["residual"][key])
        # Native reconstruction may return tuples; persisted JSON has arrays.
        # Their exact canonical words still match the already verified raw row.
        f.parent.rows[ref] = reconstructed
        assert isinstance(persisted[field]["residual"][key], list)
        assert seed._project(reconstructed) != persisted[field]
        assert encode(seed._project(reconstructed)) == encode(persisted[field])
    store = f.open()
    assert encode(seed._project(store.row("baseline-T2"))) == encode(persisted["baseline"])


@pytest.mark.parametrize("role,field", [("T2", "baseline"), ("T3", "t3")])
def test_canonical_projection_still_refuses_one_changed_scientific_word(
    example: SeedFixture, role: str, field: str,
) -> None:
    f = example
    persisted = read(f.paths["seed"])
    key = "signed_rL_minus_rR_vL_minus_vR_mass_kg_hex"
    ref = f.prefix["last_state"][role.lower()]
    reconstructed = f.parent.row(ref)
    reconstructed["residual"][key] = tuple(reconstructed["residual"][key])
    f.parent.rows[ref] = reconstructed
    words = persisted[field]["residual"][key]
    words[0] = math.nextafter(float.fromhex(words[0]), math.inf).hex()
    with pytest.raises(ValueError, match="endpoint projection differs"):
        seed.review_inputs(f.parent, read(f.paths["prefix"]), persisted,
                           f.base, f.invocation, f.bridge)


def test_new_trial_uses_shared_store_and_never_cross_context_forward_reuse(example: SeedFixture) -> None:
    f = example
    before = files(f.parent.root)
    store = f.open({})
    raw = list(f.center)
    raw[3] = (float.fromhex(raw[3]) + 0.001).hex()
    calls = len(f.physical.events)
    t2 = store.observe(raw, "T2")
    row = store.row(t2)
    t3 = store.observe(raw, "T3", row["cutoff"])
    assert store.row(t3)["cutoff"] == row["cutoff"]
    assert store.profiles(t2, t3)["admitted"]
    assert t2 == "case-00000000" and t3 == "case-00000001"
    assert row["forward_source"] is None and store.row(t3)["forward_source"] is None
    assert [role for kind, role, _ in f.physical.events[calls:] if kind == "forward"] == ["T2", "T3"]
    assert store.new_pair_native_arcs((t2, t3, *seed.ALIASES)) == 2 * (f.physical.boundary_count + 1)
    assert files(f.parent.root) == before
    assert store.confirm.__func__ is seed.SeededObservations.confirm
    store.confirm(t2, t3)
    assert store.confirmation(t2, t3)["confirmed"]


@pytest.mark.parametrize("which", ["seed", "prefix", "review"])
def test_input_tamper_refused_before_creating_observation_directory(example: SeedFixture, which: str) -> None:
    f = example
    f.paths[which].write_bytes(f.paths[which].read_bytes() + b" ")
    with pytest.raises(ValueError, match="digest|custody"):
        f.open({})
    assert not (f.root / "observations").exists()


@pytest.mark.parametrize("which", ["force", "runtime", "mass", "physics-source", "old-qualification"])
def test_incompatible_physics_or_consumed_authority_is_refused(example: SeedFixture, which: str) -> None:
    f = example
    if which == "force":
        f.base["manifest"]["forces"] = {"changed": True}
    elif which == "runtime":
        f.base["manifest"]["runtime"] = {"id": "different"}
    elif which == "mass":
        f.base["seed"]["initial_mass_kg_hex"] = (1999.0).hex()
    elif which == "physics-source":
        f.base["manifest"]["sources"]["src/space_nav/trajectory.py"] = "5" * 64
    else:
        f.invocation["qualification_sha256"] = f.parent.invocation["qualification_sha256"]
    with pytest.raises(ValueError, match="physics|runtime|physical source|consumed|fingerprint"):
        f.open({})
    assert not (f.root / "observations").exists()


@pytest.mark.parametrize("which", ["context", "raw", "review"])
def test_original_mutation_after_construction_refused_before_native_dispatch(
    example: SeedFixture, which: str,
) -> None:
    f = example
    store = f.open({})
    if which == "context":
        f.parent.base = f.parent.base | {"changed": True}
    elif which == "raw":
        path = f.parent.path(f.prefix["last_state"]["t2"]) / "resources.json"
        path.write_bytes(path.read_bytes() + b" ")
    else:
        f.paths["review"].write_bytes(f.paths["review"].read_bytes() + b" ")
    calls = len(f.physical.events)
    with pytest.raises(ValueError, match="binding changed|raw evidence changed"):
        store.observe(f.center, "T2")
    assert not any(kind in ("prepare", "forward", "reverse") for kind, _, _ in f.physical.events[calls:])


def test_baseline_cannot_mix_profiles_or_receive_unreviewed_forward_confirmation(example: SeedFixture) -> None:
    store = example.open({})
    with pytest.raises(ValueError, match="cannot pair"):
        store.profiles("baseline-T2", "case-00000000")
    with pytest.raises(ValueError, match="terminal reuse requires one checked original E47 pair"):
        store.confirm(*seed.ALIASES)


def test_native_receipt_updates_only_source_and_qualification_metadata(example: SeedFixture) -> None:
    f = example
    original = f.parent.base["seed"]["resources"]
    changed = f.base["seed"]["resources"]
    assert original["source_sha256"] != changed["source_sha256"]
    assert original["qualification_sha256"] != changed["qualification_sha256"]
    assert f.parent.base["seed"]["resources_sha256"] != f.base["seed"]["resources_sha256"]
    assert seed._physical_context(f.parent.base, "a" * 64) == seed._physical_context(f.base, "b" * 64)
    assert f.open().checked("baseline-T2", f.center, "T2")["trial"] == f.value["baseline"]["trial"]


@pytest.mark.parametrize("which", ["source", "qualification", "digest", "force-resource"])
def test_bad_native_resource_metadata_never_admits_seed(example: SeedFixture, which: str) -> None:
    f = example
    resources = f.base["seed"]["resources"]
    if which == "source":
        resources["source_sha256"] = "9" * 64
        f.base["seed"]["resources_sha256"] = digest(resources)
    elif which == "qualification":
        resources["qualification_sha256"] = "9" * 64
        f.base["seed"]["resources_sha256"] = digest(resources)
    elif which == "digest":
        f.base["seed"]["resources_sha256"] = "9" * 64
    else:
        resources["force_model"] = "changed-physics"
        f.base["seed"]["resources_sha256"] = digest(resources)
    with pytest.raises(ValueError, match="fingerprint|physics"):
        f.open({})
    assert not (f.root / "observations").exists()


def test_static_review_has_no_new_receipt_or_qualified_head_hash_cycle(example: SeedFixture) -> None:
    f = example
    replacement = deepcopy(f.base)
    replacement["manifest"]["head"] = "8" * 40
    _resource_metadata(replacement, "d" * 64)
    invocation = f.invocation | {"qualification_sha256": "d" * 64,
                                 "qualified_head": "8" * 40, "seed_review_sha256": digest(f.review)}
    rebuilt = seed.review_inputs(f.parent, f.prefix, f.value, replacement, invocation, f.bridge)
    assert rebuilt == f.review
    assert "new_context_sha256" not in rebuilt and "new_invocation_sha256" not in rebuilt


@pytest.mark.parametrize("which", ["force", "runtime", "physical-source"])
def test_recomputed_fingerprints_do_not_authorize_physics_or_source_changes(
    example: SeedFixture, which: str,
) -> None:
    f = example
    if which == "force":
        f.base["manifest"]["forces"] = {"changed": True}
    elif which == "runtime":
        f.base["manifest"]["runtime"] = {"id": "different"}
    else:
        f.base["manifest"]["sources"]["src/space_nav/trajectory.py"] = "9" * 64
    _resource_metadata(f.base, "b" * 64)
    with pytest.raises(ValueError, match="physics|physical source"):
        f.open({})

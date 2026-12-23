"""Manufactured observation custody; the physical adapter has separate analytic tests."""

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

from space_nav.research_e36.trial import CaseData, words
from space_nav.research_e38.__main__ import write
from space_nav.research_e41 import branch, storage


@pytest.fixture
def provider(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[storage.NativeObservations, CaseData]:
    root = tmp_path / "run"
    root.mkdir()
    raw = words((0., 0., 10., 0., 0., 10., 0.))
    base = {"seed": {"initial_mass_kg_hex": (2000.).hex(), "dry_mass_kg_hex": (500.).hex()},
            "mass_rate": (1.).hex()}
    anchor = {"controls_and_phase_hex": raw, "epochs_tdb_s_hex": words((0., 10., 20., 90., 100.))}
    trial = storage.trial_at(raw, anchor, base)
    assert trial is not None
    retained = tmp_path / "original"
    retained.mkdir()
    write(retained / "trial.json", trial.record())
    write(retained / "raw.json", {"manufactured": True})
    row = {"status": "complete", "attempted_arcs": 4, "cutoff": words((1., 2., 3., 4., 5., 6., 1900.))}
    bundle = {"anchor": anchor, "center_hex": raw, "trial": trial.record(),
              "retained_t2_path": str(retained), "source_receipts": {"old": "pinned"},
              "original_base": deepcopy(base)}
    monkeypatch.setattr(branch, "audit_pair", lambda *a, **k: deepcopy(row))

    def fly(*args: object, **kwargs: object) -> None:
        folder = args[4]
        assert isinstance(folder, Path)
        write(folder / "raw.json", {"manufactured": True})

    monkeypatch.setattr(branch, "fly", fly)
    archive = SimpleNamespace(candidate=SimpleNamespace(arrival_v_infinity_m_s=(1., 2., 3.)))
    return storage.NativeObservations(root, bundle, base, archive, {"qualified": True}), row


def cold(provider: storage.NativeObservations) -> storage.NativeObservations:
    return storage.NativeObservations(provider.root, provider.bundle, provider.base, provider.archive)


def test_exact_reuse_cold_replay_and_new_attempt_accounting(
    provider: tuple[storage.NativeObservations, CaseData],
) -> None:
    store, row = provider
    raw = store.bundle["center_hex"]
    t2 = store.observe(raw, "T2")
    assert store.observe(raw, "T2") == t2
    t3 = store.observe(raw, "T3", row["cutoff"])
    assert store.references() == {t2, t3}
    assert store.new_pair_native_arcs((t2, t3, t3)) == 4
    independent = cold(store)
    assert independent.checked(t2, raw, "T2") == row
    assert independent.checked(t3, raw, "T3", row["cutoff"]) == row
    assert independent.evidence((t2, t3)) == store.evidence((t2, t3))
    with pytest.raises(ValueError, match="read-only"):
        independent.observe(raw, "T2")


@pytest.mark.parametrize("mutation", ("summary", "raw", "context", "extra", "reuse"))
def test_cold_audit_rejects_modified_evidence(
    provider: tuple[storage.NativeObservations, CaseData], mutation: str,
) -> None:
    store, _ = provider
    ref = store.observe(store.bundle["center_hex"], "T2")
    folder = store.path(ref)
    if mutation == "summary":
        (folder / "observation.json").write_text('{}\n')
    elif mutation == "raw":
        (folder / "pair/raw.json").write_text('{}\n')
    elif mutation == "context":
        (folder / "context.json").write_text('{}\n')
    elif mutation == "extra":
        (folder / "extra.txt").write_text("unaccounted")
    else:
        from space_nav.research_e37.inputs import read
        record = read(folder / "case.json")
        record["reuse"] = {"wrong": "source"}
        (folder / "case.json").write_bytes(storage.encode(record))
    with pytest.raises(ValueError):
        cold(store).row(ref)


def test_profile_target_reference_and_link_rejection(
    provider: tuple[storage.NativeObservations, CaseData], tmp_path: Path,
) -> None:
    store, row = provider
    raw = store.bundle["center_hex"]
    t2 = store.observe(raw, "T2")
    with pytest.raises(ValueError, match="selected controls"):
        cold(store).checked(t2, raw, "T3", row["cutoff"])
    with pytest.raises(ValueError, match="reference"):
        store.path("../escape")
    with pytest.raises(ValueError, match="target policy"):
        store.observe(raw, "T2", row["cutoff"])
    (store.path(t2) / "pair/link").symlink_to(tmp_path / "absent")
    with pytest.raises(ValueError, match="symbolic"):
        cold(store).row(t2)


def test_cancellation_prevents_next_observation_or_confirmation_profile(
    provider: tuple[storage.NativeObservations, CaseData], monkeypatch: pytest.MonkeyPatch,
) -> None:
    store, row = provider
    raw = store.bundle["center_hex"]
    t2 = store.observe(raw, "T2")
    t3 = store.observe(raw, "T3", row["cutoff"])
    dispatched: list[str] = []

    def confirm(*args: object, **kwargs: object) -> None:
        dispatched.append(str(kwargs["role"]))
        (store.root / "cancel.request").touch()

    monkeypatch.setattr(branch, "confirm_forward", confirm)
    monkeypatch.setattr(branch, "audit_confirmation", lambda *a, **k: {"status": "complete"})
    with pytest.raises(KeyboardInterrupt, match="confirmation"):
        store.confirm(t2, t3)
    assert dispatched == ["T2"]
    with pytest.raises(KeyboardInterrupt, match="observation"):
        store.observe(raw, "T2")
    assert not (store.root / "confirmation/T3").exists()

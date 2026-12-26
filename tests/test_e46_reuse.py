"""Exact dependency reuse over manufactured original raw forward receipts."""

from __future__ import annotations

from copy import deepcopy
import math
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e37.inputs import read
from space_nav.research_e41 import continuation_store as implementation
from space_nav.research_e41.storage import files
from test_e46_store import StoreBoundary


@pytest.fixture
def physical(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> StoreBoundary:
    return StoreBoundary(monkeypatch, tmp_path)


def changed(f: StoreBoundary, axis: int, step: float = 0.001) -> list[str]:
    raw = f.raw
    raw[axis] = (float.fromhex(raw[axis])+step).hex()
    return raw


def cold(f: StoreBoundary) -> implementation.FullObservations:
    return implementation.FullObservations(f.store.root, f.bundle, f.base, f.store.archive,
        repo=f.store.repo, invocation=f.store.invocation, bridge=f.store.bridge,
        baseline_rows={}, baseline_report={})


def pair(f: StoreBoundary, raw: list[str]) -> tuple[str, str]:
    t2 = f.store.observe(raw, "T2")
    return t2, f.store.observe(raw, "T3", f.store.row(t2)["cutoff"])


@pytest.mark.parametrize("axis", [3, 4, 6])
def test_arrival_direction_or_phase_reuses_exact_forward_and_keeps_original_identity(
    physical: StoreBoundary, axis: int,
) -> None:
    f = physical
    source = f.store.observe(f.raw, "T2")
    original = files(f.store.path(source))
    raw = changed(f, axis)
    alias = f.store.observe(raw, "T2")
    row = f.store.checked(alias, raw, "T2")
    assert row["forward_source"] == source and row["status"] == "complete"
    assert row["attempted_arcs"] == 1 and row["reused_native_arcs"] == f.boundary_count
    assert [role for kind, role, _ in f.events if kind == "forward"] == ["T2"]
    assert [role for kind, role, _ in f.events if kind == "reverse"] == ["T2", "T2"]
    assert row["left_sample"] == f.store.row(source)["left_sample"]
    assert files(f.store.path(source)) == original
    assert read(f.store.path(source)/"case.json")["raw_hex"] == f.raw
    assert read(f.store.path(alias)/"case.json")["raw_hex"] == raw
    assert not (f.store.path(alias)/"left").exists()
    pointer = read(f.store.path(alias)/"left-reuse.json")
    assert pointer["source"] == source and pointer["files"] == files(f.store.path(source)/"left")
    if axis == 6:
        assert row["cutoff"][:6] != f.store.row(source)["cutoff"][:6]
    assert row["cutoff"][-1] == f.store.row(source)["cutoff"][-1]
    before = len(f.events)
    assert cold(f).checked(alias, raw, "T2") == row
    assert not any(kind in ("prepare", "forward", "reverse") for kind, _, _ in f.events[before:])


def test_each_profile_reuses_only_its_original_prefix_and_preserves_actual_common_mass(
    physical: StoreBoundary,
) -> None:
    f = physical
    original2, original3 = pair(f, f.raw)
    raw = changed(f, 6)
    t2, t3 = pair(f, raw)
    a, b = f.store.row(t2), f.store.row(t3)
    assert (a["forward_source"], b["forward_source"]) == (original2, original3)
    assert a["cutoff"] == b["cutoff"] == b["frozen_cutoff_hex"]
    assert a["left_state_hex"][-1] == b["left_state_hex"][-1]
    assert [role for kind, role, _ in f.events if kind == "forward"] == ["T2", "T3"]
    assert [role for kind, role, _ in f.events if kind == "reverse"] == ["T2", "T3", "T2", "T3"]
    assert f.store.new_pair_native_arcs((t2, t3, t2)) == 2
    assert sum(f.store.row(ref)["reused_native_arcs"] for ref in (t2, t3)) == 2*f.boundary_count
    admitted = f.store.profiles(t2, t3)
    assert admitted["admitted"] and len(admitted["boundaries"]) == f.boundary_count+1
    audit = cold(f)
    assert audit.checked(t3, raw, "T3", a["cutoff"]) == b
    assert audit.profiles(t2, t3) == admitted


@pytest.mark.parametrize("axis", [0, 1, 2, 5])
def test_changed_departure_or_ignition_dependency_dispatches_new_forward(
    physical: StoreBoundary, axis: int,
) -> None:
    f = physical
    f.store.observe(f.raw, "T2")
    ref = f.store.observe(changed(f, axis), "T2")
    assert f.store.row(ref)["forward_source"] is None
    assert f.store.row(ref)["reused_native_arcs"] == 0
    assert [role for kind, role, _ in f.events if kind == "forward"] == ["T2", "T2"]
    assert not (f.store.path(ref)/"left-reuse.json").exists()


def test_single_ulp_departure_chart_change_is_not_an_exact_dependency_alias(
    physical: StoreBoundary,
) -> None:
    f = physical
    f.store.observe(f.raw, "T2")
    raw = f.raw
    raw[0] = math.nextafter(float.fromhex(raw[0]), math.inf).hex()
    ref = f.store.observe(raw, "T2")
    assert f.store.row(ref)["forward_source"] is None
    assert [kind for kind, _, _ in f.events].count("forward") == 2


def test_t2_original_does_not_authorize_reuse_as_t3(physical: StoreBoundary) -> None:
    f = physical
    source = f.store.observe(f.raw, "T2")
    raw = changed(f, 6)
    t2, t3 = pair(f, raw)
    assert f.store.row(t2)["forward_source"] == source
    assert f.store.row(t3)["forward_source"] is None
    assert [role for kind, role, _ in f.events if kind == "forward"] == ["T2", "T3"]


@pytest.mark.parametrize("which", ["context", "invocation", "bridge"])
def test_changed_context_or_authority_is_refused_before_any_new_dispatch(
    physical: StoreBoundary, which: str,
) -> None:
    f = physical
    ref = f.store.observe(f.raw, "T2")
    assert f.store.row(ref)["status"] == "complete"
    if which == "context":
        replacement: dict[str, Any] = deepcopy(f.base)
        replacement["seed"]["initial_state_si_hex"][0] = math.nextafter(
            float.fromhex(replacement["seed"]["initial_state_si_hex"][0]), math.inf).hex()
        f.store.base = replacement
    elif which == "invocation":
        f.store.invocation = f.store.invocation | {"qualification_sha256": "9"*64}
    else:
        f.store.bridge = f.store.bridge | {"canonical_record_sha256": "8"*64}
    before = len(f.events)
    with pytest.raises(ValueError, match="(configuration|context|authority|changed)"):
        f.store.observe(changed(f, 6), "T2")
    assert not any(kind in ("prepare", "forward", "reverse") for kind, _, _ in f.events[before:])


@pytest.mark.parametrize("failure", ["native", "reverse"])
def test_refused_original_is_not_selected_for_new_reuse(
    physical: StoreBoundary, failure: str,
) -> None:
    f = physical
    f.forward_blocked = failure == "native"
    f.reverse_blocked = failure == "reverse"
    source = f.store.observe(f.raw, "T2")
    assert f.store.row(source)["status"] == "blocked"
    f.forward_blocked = f.reverse_blocked = False
    alias = f.store.observe(changed(f, 6), "T2")
    assert f.store.row(alias)["forward_source"] is None
    assert [role for kind, role, _ in f.events if kind == "forward"] == ["T2", "T2"]


@pytest.mark.parametrize("damage", ["dependency", "files", "future-source", "extra-field"])
def test_cold_auditor_refuses_changed_reuse_pointer(
    physical: StoreBoundary, damage: str,
) -> None:
    f = physical
    f.store.observe(f.raw, "T2")
    alias = f.store.observe(changed(f, 6), "T2")
    path = f.store.path(alias)/"left-reuse.json"
    value = read(path)
    if damage == "dependency":
        value["dependency_sha256"] = "0"*64
    elif damage == "files":
        value["files"]["index.json"] = "0"*64
    elif damage == "future-source":
        value["source"] = alias
    else:
        value["accepted_without_audit"] = True
    path.write_bytes(encode(value))
    with pytest.raises(ValueError, match="(reuse|forward)"):
        cold(f).row(alias)


@pytest.mark.parametrize("member", ["left/index.json", "case.json"])
def test_cold_auditor_refuses_changed_original_receipt_or_identity(
    physical: StoreBoundary, member: str,
) -> None:
    f = physical
    source = f.store.observe(f.raw, "T2")
    alias = f.store.observe(changed(f, 6), "T2")
    path = f.store.path(source)/member
    if member.endswith("index.json"):
        path.write_bytes(path.read_bytes()+b" ")
    else:
        value = read(path)
        value["raw_hex"][6] = (float.fromhex(value["raw_hex"][6])+0.0001).hex()
        path.write_bytes(encode(value))
    with pytest.raises(ValueError, match="(reuse|identity|forward)"):
        cold(f).row(alias)


def test_changed_raw_left_before_first_reuse_is_refused_before_any_new_dispatch(
    physical: StoreBoundary,
) -> None:
    f = physical
    source = f.store.observe(f.raw, "T2")
    path = f.store.path(source)/"left/index.json"
    path.write_bytes(path.read_bytes()+b" ")
    before = len(f.events)
    with pytest.raises(ValueError, match="(changed|reuse|forward)"):
        f.store.observe(changed(f, 6), "T2")
    assert not any(kind in ("prepare", "forward", "reverse") for kind, _, _ in f.events[before:])


def test_confirmation_continues_actual_reused_prefix_with_no_forward_rerun(
    physical: StoreBoundary, monkeypatch: pytest.MonkeyPatch,
) -> None:
    f = physical
    pair(f, f.raw)
    raw = changed(f, 6)
    t2, t3 = pair(f, raw)
    assert f.store.new_pair_native_arcs((t2, t3)) == 2
    f.store.confirm(t2, t3)
    result = f.store.confirmation(t2, t3)
    assert result["confirmed"] is True
    assert result["attempted_arcs"] == 2 and result["reused_native_arcs"] == 2*f.boundary_count
    assert len(result["boundaries"]) == f.boundary_count+2
    for role, ref in (("T2", t2), ("T3", t3)):
        reuse = read(f.store.root/"confirmation"/role/"reuse.json")
        assert reuse["entry"] == f.store.row(ref)["left_state_hex"]
        assert reuse["prefix"] == files(f.store._left(ref))
        assert reuse["cutoff"] == f.store.row(t2)["cutoff"]
    audit = cold(f)
    monkeypatch.setattr(implementation.arrival, "evaluate", lambda *a, **k: pytest.fail("cold forward"))
    assert audit.confirmation(t2, t3) == result


def test_changed_original_case_identity_before_first_reuse_is_refused_before_dispatch(
    physical: StoreBoundary,
) -> None:
    f = physical
    source = f.store.observe(f.raw, "T2")
    path = f.store.path(source)/"case.json"
    value = read(path)
    # This leaves forward dependencies identical; the original observation
    # identity itself must still stay byte-for-byte unchanged after its audit.
    value["raw_hex"][6] = (float.fromhex(value["raw_hex"][6])+0.0001).hex()
    path.write_bytes(encode(value))
    before = len(f.events)
    with pytest.raises(ValueError, match="(identity|changed|forward)"):
        f.store.observe(changed(f, 6), "T2")
    assert not any(kind in ("prepare", "forward", "reverse") for kind, _, _ in f.events[before:])

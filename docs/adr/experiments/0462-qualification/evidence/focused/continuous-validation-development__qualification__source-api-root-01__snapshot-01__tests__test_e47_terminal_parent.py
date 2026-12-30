"""Checked E47 parent prefixes enter the original unreset arrival engine.

Parent process facts and the physical evaluator are explicitly artificial here;
the actual first181 cold-process proof is separate retained campaign evidence.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from space_nav.research_e41.storage import files
from space_nav.research_e47 import native_entry as entry, seed
from test_e47_continuous_bridge import E47Parent


def test_closed_e47_parent_uses_actual_original_prefix_without_recollecting(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    f = E47Parent(monkeypatch, tmp_path, closed=True)
    before = files(f.parent.root)
    f.original.physical.base = f.base
    store = f.open({})
    initial = seed.initial(f.value, store)
    plan = entry.terminal_plan(initial, store)
    assert plan["new_full_forward_baseline"] is False
    assert plan["physical_validation"] is False
    count = len(f.original.physical.events)
    expected = [(role, store.row(ref)["left_state_hex"])
                for role, ref in zip(("T2", "T3"), seed.ALIASES, strict=True)]
    assert not store.cache
    store.confirm(*seed.ALIASES)
    result = store.confirmation(*seed.ALIASES)
    assert result["confirmed"] and result["attempted_arcs"] == 2
    arrivals = [(role, incoming) for leg, role, incoming in f.original.physical.events[count:]
                if leg == "forward" and isinstance(incoming, list)]
    assert arrivals == expected
    assert not (store.root / "observations/case-00000000").exists()
    assert files(f.parent.root) == before
    cold = f.open()
    monkeypatch.setattr(cold, "confirm", lambda *args: pytest.fail("cold arrival dispatch"))
    assert cold.confirmation(*seed.ALIASES) == result
    assert files(f.parent.root) == before


@pytest.mark.parametrize("closed", [False, True])
def test_terminal_reuse_retains_open_seam_and_actual_entry_guards(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, closed: bool) -> None:
    f = E47Parent(monkeypatch, tmp_path, closed=closed)
    f.original.physical.base = f.base
    store = f.open({})
    before = len(f.original.physical.events)
    if closed:
        f.original.physical.forge_arrival_entry = True
        with pytest.raises(ValueError, match="actual full forward state"):
            store.confirm(*seed.ALIASES)
        assert not (store.root / "confirmation/T3").exists()
    else:
        with pytest.raises(ValueError, match="closed checked E47 parent pair"):
            entry.terminal_plan(seed.initial(f.value, store), store)
        with pytest.raises(ValueError, match="eligible closed actual full-forward seams"):
            store.confirm(*seed.ALIASES)
        assert len(f.original.physical.events) == before
        assert not (store.root / "confirmation").exists()


def test_terminal_reuse_refuses_parent_byte_tamper_before_arrival(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    f = E47Parent(monkeypatch, tmp_path, closed=True)
    f.original.physical.base = f.base
    store = f.open({})
    original = seed.physical_path(f.parent, f.prefix["last_state"]["t2"]) / "resources.json"
    original.write_bytes(original.read_bytes() + b" ")
    count = len(f.original.physical.events)
    with pytest.raises(ValueError, match="custody changed"):
        store.confirm(*seed.ALIASES)
    assert len(f.original.physical.events) == count
    assert not (store.root / "confirmation").exists()

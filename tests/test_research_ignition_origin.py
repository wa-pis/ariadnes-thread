"""Explicit original slot3 binding composition with artificial native boundaries."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from test_research_checkpoint_origin import Constant, _rig
from space_nav import research_propagation as propagation
from space_nav.errors import TrajectoryRefinementError


def _arc(rig: SimpleNamespace, *, index: int = 3, allow: Any = True,
         local: tuple[float, ...] | None = None, epoch: float = 100.0, **kwargs: Any) -> tuple[Any, ...]:
    initial = local if local is not None else (0.0, -0.0, 0.0, 1.0, 2.0, 3.0)
    return propagation._run_sampled_arc(
        rig.budget, rig.environment, rig.setup, "coast", index=index, epoch=epoch, end=epoch + 10.0,
        state=propagation._restore_ssb(initial, rig.origin), local_state=initial, mass=2000.0,
        origin=rig.origin, burn_id=None, accelerations=None, check_state=lambda *args: None,
        build_integrator=lambda: rig.events.append("integrator"), first_in_evaluation=epoch == 100.0,
        origin_rows=rig.records, allow_transit_origin=allow, **kwargs,
    )


def test_slot3_requires_explicit_opt_in_and_slot1_default_is_preserved(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _rig(monkeypatch)
    with pytest.raises(ValueError, match="logical coast index 1"):
        _arc(rig, allow=False, origin_binding_sink=rig.bindings.append)
    assert not rig.bindings and rig.budget.native_arc_propagations == 0
    first = _arc(rig, index=1, allow=False, origin_binding_sink=rig.bindings.append)
    slot1 = rig.bindings[-1]
    rig.origin = (110.0, 220.0, 330.0)
    second = _arc(rig, origin_binding_sink=rig.bindings.append, local=(0.0, 0.0, 0.0, *first[2][3:]), epoch=110.0)
    slot3 = rig.bindings[-1]
    assert slot1 is not slot3 and slot1.as_record()["index"] == 1 and slot3.as_record()["index"] == 3
    assert slot1.as_record()["origin_position_m_hex"] != slot3.as_record()["origin_position_m_hex"]
    third = _arc(rig, origin_binding=slot3, local=second[2], epoch=120.0)
    assert rig.events.count("install") == 2 and rig.budget.native_arc_propagations == 3
    assert third[1] == second[1] == first[1] == 2000.0
    assert rig.bodies.get("AriadnaResearchOrigin1") is slot1._body
    assert rig.bodies.get("AriadnaResearchOrigin3") is slot3._body


@pytest.mark.parametrize("kind", ["body", "ephemeris", "constant", "signed-zero", "global-frame"])
def test_slot3_reuse_rejects_replacement_or_mutation_before_dispatch(
    monkeypatch: pytest.MonkeyPatch, kind: str,
) -> None:
    rig = _rig(monkeypatch)
    _arc(rig, origin_binding_sink=rig.bindings.append)
    binding = rig.bindings[0]
    body = rig.bodies.get("AriadnaResearchOrigin3")
    if kind == "body":
        rig.bodies.items["AriadnaResearchOrigin3"] = SimpleNamespace(ephemeris=body.ephemeris)
    elif kind == "ephemeris":
        body.ephemeris = Constant(body.ephemeris.values, rig.events)
    elif kind == "constant":
        body.ephemeris.values = (1.0, *body.ephemeris.values[1:])
    elif kind == "signed-zero":
        body.ephemeris.values = (0.0, *body.ephemeris.values[1:])
    else:
        rig.bodies.orientation = "ECLIPJ2000"
    with pytest.raises(TrajectoryRefinementError, match="research-origin"):
        _arc(rig, epoch=110.0, origin_binding=binding)
    assert rig.budget.native_arc_propagations == 1 and rig.events.count("install") == 1


def test_slot3_reuse_must_repeat_explicit_admission(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _rig(monkeypatch)
    _arc(rig, origin_binding_sink=rig.bindings.append)
    with pytest.raises(TrajectoryRefinementError, match="logical coast index 1"):
        _arc(rig, allow=False, epoch=110.0, origin_binding=rig.bindings[0])
    assert rig.budget.native_arc_propagations == 1


@pytest.mark.parametrize("index,allow", [(1, True), (2, True), (3, 1), (3, "yes")])
def test_transit_option_cannot_broaden_other_slots_or_accept_typed_aliases(
    monkeypatch: pytest.MonkeyPatch, index: int, allow: Any,
) -> None:
    rig = _rig(monkeypatch)
    with pytest.raises(ValueError):
        _arc(rig, index=index, allow=allow, origin_binding_sink=rig.bindings.append)
    assert rig.budget.native_arc_propagations == 0 and not rig.bindings


def test_transit_option_without_immutable_binding_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _rig(monkeypatch)
    with pytest.raises(ValueError, match="explicit immutable forward coast binding"):
        _arc(rig)
    assert rig.events == [] and rig.budget.native_arc_propagations == 0

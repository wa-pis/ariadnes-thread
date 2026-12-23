"""Artificial origin reuse composition; no native imports or propagation."""
from __future__ import annotations

from dataclasses import FrozenInstanceError, dataclass, replace
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as propagation
from space_nav.errors import TrajectoryRefinementError


@dataclass(frozen=True, order=True)
class Clock:
    value: float

    def to_float(self) -> float:
        return self.value

    def __sub__(self, other: float | Clock) -> Clock:
        return Clock(self.value - (other.value if isinstance(other, Clock) else other))


class Constant:
    def __init__(self, values: tuple[float, ...], events: list[str]) -> None:
        self.values = values
        self.frame_origin = "SSB"
        self.frame_orientation = "J2000"
        self.events = events
        self.mutations = 0

    def cartesian_state(self, epoch: float) -> tuple[float, ...]:
        assert epoch == 0.0
        self.events.append("readback")
        return self.values

    def update_constant_state(self, state: object) -> None:
        self.mutations += 1
        raise AssertionError("origin mutation is forbidden")


class Bodies:
    def __init__(self) -> None:
        self.items: dict[str, Any] = {}
        self.origin = "SSB"
        self.orientation = "J2000"

    def get(self, name: str) -> Any:
        return self.items[name]

    def does_body_exist(self, name: str) -> bool:
        return name in self.items

    def global_frame_origin(self) -> str:
        return self.origin

    def global_frame_orientation(self) -> str:
        return self.orientation


def _rig(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    events: list[str] = []
    bodies = Bodies()
    environment = SimpleNamespace(bodies=bodies)
    rig = SimpleNamespace(
        events=events, bodies=bodies, environment=environment,
        origin=(-0.0, 200.0, 300.0), records=[], bindings=[], calls=[],
        budget=SimpleNamespace(candidate_id="artificial", native_arc_propagations=0, check=lambda: None),
    )

    def install(candidate: object, target: Bodies, index: int, origin: tuple[float, ...]) -> str:
        assert candidate == "artificial" and target is bodies
        name = f"AriadnaResearchOrigin{index}"
        assert name not in target.items, "the existing origin was reinstalled"
        events.append("install")
        target.items[name] = SimpleNamespace(ephemeris=Constant((*origin, 0.0, 0.0, 0.0), events))
        return name

    def coupled(candidate: object, target: Bodies, forces: object, local: tuple[float, ...],
                mass: float, epoch: float, integrator: object, termination: list[Any],
                **kwargs: Any) -> SimpleNamespace:
        events.append("coupled")
        rig.calls.append((local, mass, epoch, kwargs))
        return SimpleNamespace(local=local, mass=mass, epoch=epoch, end=termination[1])

    def native(budget: SimpleNamespace, target: Bodies, settings: SimpleNamespace,
               **kwargs: Any) -> SimpleNamespace:
        events.append("native")
        budget.native_arc_propagations += 1
        local = settings.local
        end = (local[0] + 10.0, -0.0, local[2] + 20.0, *local[3:])
        rows = {settings.epoch: (*local, settings.mass), settings.end: (*end, settings.mass)}
        return SimpleNamespace(
            integration_completed_successfully=True, state_history=rows,
            state_history_time_object={Clock(k): v for k, v in rows.items()},
        )

    monkeypatch.setattr(propagation, "_install_constant_arc_origin", install)
    monkeypatch.setattr(propagation, "_constant_origin_ephemeris_type", lambda: Constant)
    monkeypatch.setattr(propagation.physical, "_build_coupled_arc_settings", coupled)
    monkeypatch.setattr(propagation.physical, "_run_native_arc", native)
    rig.setup = SimpleNamespace(propagator=SimpleNamespace(
        custom_termination=lambda stop: stop,
        time_termination=lambda end, **kwargs: end,
        hybrid_termination=lambda terms, **kwargs: terms,
    ))
    return rig


def _arc(rig: SimpleNamespace, *, local: tuple[float, ...] | None = None,
         epoch: float = 100.0, **kwargs: Any) -> tuple[Any, ...]:
    initial = local if local is not None else (0.0, -0.0, 0.0, 1.0, 2.0, 3.0)
    return propagation._run_sampled_arc(
        rig.budget, rig.environment, rig.setup, "coast", index=1, epoch=epoch, end=epoch + 10.0,
        state=propagation._restore_ssb(initial, rig.origin), local_state=initial, mass=2000.0,
        origin=rig.origin, burn_id=None, accelerations=None, check_state=lambda *args: None,
        build_integrator=lambda: rig.events.append("integrator"), first_in_evaluation=epoch == 100.0,
        origin_rows=rig.records, **kwargs,
    )


def _installed(rig: SimpleNamespace) -> propagation._FixedOriginBinding:
    _arc(rig, origin_binding_sink=rig.bindings.append)
    assert len(rig.bindings) == 1
    return rig.bindings[0]


def test_default_origin_path_never_reads_or_mints_a_binding(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _rig(monkeypatch)
    monkeypatch.setattr(propagation, "_constant_origin_ephemeris_type",
                        lambda: pytest.fail("unarmed binding imported a native type"))
    result = _arc(rig)
    assert result[2] == (10.0, -0.0, 20.0, 1.0, 2.0, 3.0)
    assert rig.events == ["integrator", "install", "coupled", "native"]
    assert rig.bindings == [] and "binding" not in rig.records[0]


def test_install_before_native_then_reuse_with_exact_local7(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _rig(monkeypatch)

    def publish(binding: propagation._FixedOriginBinding) -> None:
        rig.events.append("binding-published")
        rig.bindings.append(binding)

    first = _arc(rig, origin_binding_sink=publish)
    binding = rig.bindings[0]
    assert rig.events == ["integrator", "install", "readback", "binding-published", "coupled", "readback", "native"]
    original = rig.bodies.get("AriadnaResearchOrigin1")
    second = _arc(rig, local=first[2], epoch=110.0, origin_binding=binding)
    assert rig.events.count("install") == 1 and rig.events.count("readback") == 4
    assert rig.bodies.get("AriadnaResearchOrigin1") is original
    assert original.ephemeris.mutations == 0
    assert [v.hex() for v in rig.calls[1][0]] == [v.hex() for v in first[2]]
    assert rig.calls[1][1] == first[1] == second[1] == 2000.0
    assert all("binding" not in entry for entry in rig.records)
    assert rig.records[0]["origin_position_m_hex"] == rig.records[1]["origin_position_m_hex"]
    assert rig.calls[0][3]["integration_origin_name"] == rig.calls[1][3]["integration_origin_name"]


def test_binding_is_frozen_and_record_is_pure_detached(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _rig(monkeypatch)
    binding = _installed(rig)
    events = list(rig.events)
    receipt = binding.as_record()
    assert receipt["origin_position_m_hex"][0] == "-0x0.0p+0"
    assert receipt["frame_origin"] == "SSB" and receipt["frame_orientation"] == "J2000"
    assert receipt["body_identity_checked"] is receipt["ephemeris_identity_checked"] is True
    receipt["origin_position_m_hex"][0] = "changed"
    receipt["body_identity_checked"] = False
    assert binding.as_record()["origin_position_m_hex"][0] == "-0x0.0p+0"
    assert binding.as_record()["body_identity_checked"] is True
    assert rig.events == events
    with pytest.raises(FrozenInstanceError):
        binding._index = 2  # type: ignore[misc]


def _tamper(rig: SimpleNamespace, binding: propagation._FixedOriginBinding, kind: str) -> dict[str, Any]:
    body = rig.bodies.get("AriadnaResearchOrigin1")
    if kind == "environment":
        rig.environment = SimpleNamespace(bodies=rig.bodies)
    elif kind == "bodies":
        rig.environment.bodies = Bodies()
    elif kind == "missing":
        del rig.bodies.items["AriadnaResearchOrigin1"]
    elif kind == "body":
        rig.bodies.items["AriadnaResearchOrigin1"] = SimpleNamespace(ephemeris=body.ephemeris)
    elif kind == "ephemeris":
        body.ephemeris = Constant(body.ephemeris.values, rig.events)
    elif kind == "global-origin":
        rig.bodies.origin = "Earth"
    elif kind == "global-orientation":
        rig.bodies.orientation = "ECLIPJ2000"
    elif kind == "ephemeris-origin":
        body.ephemeris.frame_origin = "Earth"
    elif kind == "ephemeris-orientation":
        body.ephemeris.frame_orientation = "ECLIPJ2000"
    elif kind == "position":
        body.ephemeris.values = (1.0, *body.ephemeris.values[1:])
    elif kind == "signed-position":
        body.ephemeris.values = (0.0, *body.ephemeris.values[1:])
    elif kind == "signed-velocity":
        body.ephemeris.values = (*body.ephemeris.values[:3], -0.0, 0.0, 0.0)
    elif kind == "nan":
        body.ephemeris.values = (float("nan"), *body.ephemeris.values[1:])
    elif kind == "boolean":
        body.ephemeris.values = (False, *body.ephemeris.values[1:])
    elif kind == "shape":
        body.ephemeris.values = body.ephemeris.values[:3]
    elif kind == "seal":
        return {"origin_binding": replace(binding, _seal=object())}
    elif kind == "unminted":
        return {"origin_binding": object()}
    else:
        raise AssertionError(kind)
    return {"origin_binding": binding}


@pytest.mark.parametrize("kind", [
    "environment", "bodies", "missing", "body", "ephemeris", "global-origin",
    "global-orientation", "ephemeris-origin", "ephemeris-orientation", "position",
    "signed-position", "signed-velocity", "nan", "boolean", "shape", "seal", "unminted",
])
def test_reuse_rejects_changed_custody_before_native(
    monkeypatch: pytest.MonkeyPatch, kind: str,
) -> None:
    rig = _rig(monkeypatch)
    binding = _installed(rig)
    options = _tamper(rig, binding, kind)
    with pytest.raises(TrajectoryRefinementError, match="research-origin"):
        _arc(rig, epoch=110.0, **options)
    assert rig.budget.native_arc_propagations == 1
    assert rig.events.count("install") == 1 and rig.events.count("coupled") == 1


@pytest.mark.parametrize("index,origin", [
    (True, (-0.0, 200.0, 300.0)), (0, (-0.0, 200.0, 300.0)),
    (1, (0.0, 200.0, 300.0)), (1, (-0.0, 201.0, 300.0)),
    (1, (-0.0, 200.0, float("inf"))), (1, [-0.0, 200.0, 300.0]),
])
def test_reuse_binds_exact_index_and_original_triple(
    monkeypatch: pytest.MonkeyPatch, index: Any, origin: Any,
) -> None:
    rig = _rig(monkeypatch)
    binding = _installed(rig)
    with pytest.raises(TrajectoryRefinementError):
        propagation._validate_constant_arc_origin_binding(
            "artificial", rig.environment, binding, index=index, origin=origin,
        )
    assert rig.budget.native_arc_propagations == 1 and rig.events.count("install") == 1


def test_first_binding_requires_actual_constant_type(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _rig(monkeypatch)
    monkeypatch.setattr(propagation, "_constant_origin_ephemeris_type", lambda: object)
    with pytest.raises(TrajectoryRefinementError, match="installed ConstantEphemeris"):
        _arc(rig, origin_binding_sink=rig.bindings.append)
    assert rig.bindings == [] and rig.budget.native_arc_propagations == 0
    assert "coupled" not in rig.events


def test_binding_sink_failure_stops_before_coupled_or_native(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _rig(monkeypatch)
    fault = OSError("binding publication failed")

    def fail(binding: propagation._FixedOriginBinding) -> None:
        raise fault

    with pytest.raises(OSError) as caught:
        _arc(rig, origin_binding_sink=fail)
    assert caught.value is fault and rig.budget.native_arc_propagations == 0
    assert "coupled" not in rig.events and rig.records == []


def test_replacement_during_first_native_arc_cannot_be_reminted_as_original(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rig = _rig(monkeypatch)
    original_native = propagation.physical._run_native_arc

    def replace_in_native(*args: Any, **kwargs: Any) -> SimpleNamespace:
        assert len(rig.bindings) == 1
        old = rig.bodies.get("AriadnaResearchOrigin1").ephemeris
        rig.bodies.items["AriadnaResearchOrigin1"] = SimpleNamespace(
            ephemeris=Constant(old.values, rig.events),
        )
        return original_native(*args, **kwargs)

    monkeypatch.setattr(propagation.physical, "_run_native_arc", replace_in_native)
    result = _arc(rig, origin_binding_sink=rig.bindings.append)
    with pytest.raises(TrajectoryRefinementError, match="body was replaced"):
        _arc(rig, epoch=110.0, local=result[2], origin_binding=rig.bindings[0])
    assert rig.budget.native_arc_propagations == 1 and rig.events.count("install") == 1


def test_combined_install_and_reuse_request_never_dispatches(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _rig(monkeypatch)
    binding = _installed(rig)
    with pytest.raises(ValueError, match="one explicit forward coast"):
        _arc(rig, origin_binding=binding, origin_binding_sink=rig.bindings.append)
    assert rig.budget.native_arc_propagations == 1 and rig.events.count("install") == 1


def test_install_request_rejects_an_existing_name_without_reinstall(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _rig(monkeypatch)
    _installed(rig)
    with pytest.raises(TrajectoryRefinementError, match="fresh origin name"):
        _arc(rig, epoch=110.0, origin_binding_sink=rig.bindings.append)
    assert rig.events.count("install") == 1 and len(rig.bindings) == 1
    assert rig.budget.native_arc_propagations == 1


@pytest.mark.parametrize("stage", ["publication", "construction"])
def test_first_binding_is_revalidated_after_publication_and_construction(
    monkeypatch: pytest.MonkeyPatch, stage: str,
) -> None:
    rig = _rig(monkeypatch)

    def replace_body() -> None:
        old = rig.bodies.get("AriadnaResearchOrigin1").ephemeris
        rig.bodies.items["AriadnaResearchOrigin1"] = SimpleNamespace(
            ephemeris=Constant(old.values, rig.events),
        )

    def sink(binding: propagation._FixedOriginBinding) -> None:
        rig.bindings.append(binding)
        if stage == "publication":
            replace_body()

    coupled = propagation.physical._build_coupled_arc_settings

    def construct(*args: Any, **kwargs: Any) -> Any:
        result = coupled(*args, **kwargs)
        if stage == "construction":
            replace_body()
        return result

    monkeypatch.setattr(propagation.physical, "_build_coupled_arc_settings", construct)
    with pytest.raises(TrajectoryRefinementError, match="body was replaced"):
        _arc(rig, origin_binding_sink=sink)
    assert len(rig.bindings) == 1 and rig.budget.native_arc_propagations == 0
    assert "native" not in rig.events and rig.records == []

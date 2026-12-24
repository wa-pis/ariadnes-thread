"""Artificial full-volume E45 controller qualification; no native imports."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

import test_research_checkpoint_flight as checkpoint
from space_nav.research_e36.trial import words
from space_nav.research_e37.inputs import PROFILES
from space_nav.research_native_epoch import ignition_flight as flight
from space_nav.research_native_epoch.ignition_contract import plan

TRIAL = deepcopy(checkpoint.TRIAL)
TRIAL["controls_hex"][1] = "0x1.d0ad2c80276eap-3"
TRIAL.update({
    "analytic_reserve_kg": 189.25153836297994,
    "elevation_margins_rad": [1.3439035239261006, 1.3439031238597483],
    "time_margins_s": [2634.516237974167, 83765.48376202583,
                       15737359.28401649, 3149.806892633438],
})


class Binding(checkpoint.ArtificialBinding):
    def __init__(self, origin: tuple[float, ...], slot: int) -> None:
        super().__init__(origin)
        self.slot = slot

    def as_record(self) -> dict[str, Any]:
        return super().as_record() | {"name": f"AriadnaResearchOrigin{self.slot}", "index": self.slot}


class ArtificialFlight(checkpoint.ArtificialFlight):
    def __init__(self, monkeypatch: pytest.MonkeyPatch, **kwargs: Any) -> None:
        super().__init__(monkeypatch, **kwargs)
        self.bindings: dict[int, Binding] = {}
        self.current_slot = 0
        monkeypatch.setattr(flight, "CaptureCampaign", checkpoint.ArtificialCapture)
        monkeypatch.setattr(checkpoint, "ArtificialBinding", lambda origin: Binding(origin, self.current_slot))

    def run_arc(self, budget: Any, env: Any, setup: Any, kind: str, **kwargs: Any) -> tuple[Any, ...]:
        self.current_slot = kwargs["index"]
        self.binding = self.bindings.get(self.current_slot)
        result = super().run_arc(budget, env, setup, kind, **kwargs)
        if self.binding is not None:
            self.bindings[self.current_slot] = self.binding
        assert kwargs.get("allow_transit_origin", False) is (self.current_slot == 3)
        return result

    def evaluate(self, tmp_path: Path, profile: str = PROFILES[0], **kwargs: Any) -> dict[str, Any]:
        return flight.evaluate(self.setup, deepcopy(TRIAL), profile, tmp_path, self.save,
                               **{"endpoint_check": self.endpoint, **kwargs})


@pytest.mark.parametrize("profile", PROFILES)
def test_full4398_original_day_transition_and_exact_raw_carry(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, profile: str,
) -> None:
    artificial = ArtificialFlight(monkeypatch)
    row = artificial.evaluate(tmp_path, profile)
    assert row["status"] == "complete" and row["error"] is None
    assert row["attempted_arcs"] == row["arc_records"] == 4398
    assert row["budget"]["control_attempts"] == row["budget"]["propagation_evaluations"] == 1
    assert row["budget"]["accepted_segments"] == 4398 and row["budget"]["complete"] is True
    assert len({id(v) for v in artificial.budgets}) == 1
    assert set(artificial.bindings) == {1, 3} and artificial.engines == ["departure"]
    assert artificial.raw[0]["segment"]["endpoint_kind"] == "original-burn"
    assert [i for i, record in enumerate(artificial.raw) if record["origin_action"] == "install"] == [1, 25]
    assert artificial.calls[25]["origin"] == tuple(map(float.fromhex, artificial.raw[24]["end"][:3]))
    assert artificial.calls[25]["local_state"][:3] == (0.0, 0.0, 0.0)
    assert words(artificial.calls[25]["local_state"][:3]) == [0.0.hex()] * 3
    assert artificial.raw[25]["local_entry_si_hex"][3:] == artificial.raw[24]["end"][3:]
    assert artificial.raw[25]["entry"] == artificial.raw[24]["end"]
    assert artificial.raw[25]["origin_binding"] != artificial.raw[1]["origin_binding"]
    frozen = plan(TRIAL)["segments"]
    event_positions = {event: ordinal for ordinal, event in enumerate(artificial.events)}
    for i, record in enumerate(artificial.raw):
        assert record["segment"] == frozen[i]
        assert record["complete"] and record["local_end_si_hex"][5] == (-0.0).hex()
        if i:
            assert record["native_handoff"]["equal"]["value"] is True
            assert record["native_handoff"]["components_equal"] is True
            assert event_positions[("save", i)] < event_positions[("endpoint", i)]
        if i not in (0, 1, 25):
            assert record["local_entry_si_hex"] == artificial.raw[i - 1]["local_end_si_hex"]
            bound = 1 if i < 25 else 25
            assert record["origin_binding"] == artificial.raw[bound]["origin_binding"]
            assert artificial.calls[i]["origin"] == artificial.calls[bound]["origin"]
        assert artificial.calls[i]["index"] == record["segment"]["origin_slot"]
    assert artificial.raw[-1]["native_epochs"][-1]["actual"] == TRIAL["epochs"][3]


@pytest.mark.parametrize(("fault", "message"), [
    ("native", "original native failure"),
    ("alias-end", "actual native boundary differs from the scheduled constructor"),
    ("cross-equality", "actual native first key differs"),
    ("snapshot", "scalar witness unavailable"),
    ("middle-mass", "coast changed mass words"),
    ("signed-zero", "raw local history did not carry exact boundary words"),
    ("row-count", "row count or epoch words differ"),
    ("missing-binding", "installation lineage is missing"),
])
def test_original_failure_at_transit_transition_is_partial_and_stops(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fault: str, message: str,
) -> None:
    artificial = ArtificialFlight(monkeypatch, fault=fault, fault_at=25)
    # The fixture's missing-binding challenge applies to every installation;
    # all other challenges specifically exercise the day/transit boundary.
    row = artificial.evaluate(tmp_path)
    at = 1 if fault == "missing-binding" else 25
    assert row["attempted_arcs"] == len(artificial.calls) == at + 1
    assert row["status"] == "blocked" and message in row["error"]["message"]
    assert row["budget"]["stopped"] is True and row["budget"]["accepted_segments"] == at
    assert artificial.raw[-1]["complete"] is False and artificial.raw[-1]["local_end_si_hex"] is None
    assert ("endpoint", at) not in artificial.events
    if fault == "alias-end":
        assert artificial.keys[-1][-1].state_reads == 0


@pytest.mark.parametrize("failed_index", [0, 24, 25, 100, 4397])
def test_endpoint_refusal_preserves_published_complete_arc_and_prefix(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, failed_index: int,
) -> None:
    artificial = ArtificialFlight(monkeypatch)

    def refuse(index: int, record: dict[str, Any]) -> None:
        artificial.endpoint(index, record)
        if index == failed_index:
            raise ValueError("independent domain or historical oracle refused")

    row = artificial.evaluate(tmp_path, endpoint_check=refuse)
    assert row["attempted_arcs"] == failed_index + 1
    assert row["budget"]["accepted_segments"] == failed_index and row["budget"]["stopped"] is True
    assert artificial.raw[-1]["complete"] is True
    assert "historical oracle refused" in row["error"]["message"]


def test_prefix_refusal_stops_before_day_installation(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    artificial = ArtificialFlight(monkeypatch)

    def refuse(record: dict[str, Any]) -> None:
        assert len(artificial.raw) == 1
        raise ValueError("same-profile scientific burn prefix differs")

    row = artificial.evaluate(tmp_path, prefix_check=refuse)
    assert row["attempted_arcs"] == 1 and artificial.bindings == {}
    assert ("endpoint", 0) not in artificial.events


def test_original_error_survives_later_raw_publication_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    artificial = ArtificialFlight(monkeypatch, fault="native", fault_at=25)

    def save(index: int, record: dict[str, Any]) -> None:
        artificial.save(index, record)
        if index == 25:
            raise OSError("secondary raw publication failure")

    row = flight.evaluate(artificial.setup, deepcopy(TRIAL), PROFILES[0], tmp_path, save,
                          endpoint_check=artificial.endpoint)
    assert row["error"]["message"] == "original native failure"
    assert row["publication_errors"][0]["message"] == "secondary raw publication failure"
    assert len(artificial.calls) == 26 and row["budget"]["stopped"] is True


def test_early_native_end_refusal_preserves_no_accepted_local_end(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    artificial = ArtificialFlight(monkeypatch, fault="alias-end", fault_at=25)
    row = artificial.evaluate(tmp_path)
    assert "scheduled constructor" in row["error"]["message"]
    assert artificial.raw[-1]["history"] and artificial.raw[-1]["origin"]
    assert artificial.raw[-1]["end"] is artificial.raw[-1]["local_end_si_hex"] is None


def test_cancellation_after_publication_keeps_original_interrupt(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    artificial = ArtificialFlight(monkeypatch)
    fault = KeyboardInterrupt("E45 notification")

    def cancel() -> None:
        if len(artificial.raw) == 26:
            raise fault

    with pytest.raises(KeyboardInterrupt) as caught:
        artificial.evaluate(tmp_path, cancelled=cancel)
    assert caught.value is fault and len(artificial.calls) == 26
    assert artificial.raw[-1]["complete"] is True


def test_changed_accepted_trial_or_missing_endpoint_is_refused_before_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    artificial = ArtificialFlight(monkeypatch)
    with pytest.raises(ValueError, match="endpoint checks are required"):
        artificial.evaluate(tmp_path, endpoint_check=None)
    changed = deepcopy(TRIAL)
    changed["controls_hex"][1] = checkpoint.TRIAL["controls_hex"][1]
    with pytest.raises(ValueError, match="accepted case30/31 trial differs"):
        flight.evaluate(artificial.setup, changed, PROFILES[0], tmp_path, artificial.save,
                        endpoint_check=artificial.endpoint)
    assert artificial.calls == []

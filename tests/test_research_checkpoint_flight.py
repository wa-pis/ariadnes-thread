"""Artificial qualification of the optional E44 flight controller; no native imports."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as propagation
from space_nav.research_e37 import flight
from space_nav.research_e37.inputs import PROFILES
from space_nav.research_e36.trial import words
from space_nav.research_native_epoch.ladder_contract import plan
from space_nav.research_precision_profiles import get_profile


TRIAL = {
    "controls_hex": ["0x1.41b2f769cf0e0p-2", "0x1.cc355ad792c75p-3", "0x1.4950850577bb1p+11",
                     "0x1.8da8124947cdfp+1", "-0x1.d0ad62325447ep-3", "0x1.89b9d2107f326p+11"],
    "epochs": ["0x1.d3de1f6af5aacp+29", "0x1.d3de71bf16ec2p+29", "0x1.d3e8ab6af5aacp+29",
               "0x1.db69bbe53b553p+29", "0x1.db6a1e53afd95p+29"],
    "phase_hex": "0x1.8da7ff24b2942p+1",
}


class ArtificialTime:
    """Independent exact-rational fixture; a shared float label is insufficient."""

    def __init__(self, value: float | int, seconds: float | None = None) -> None:
        self.value = Fraction(value) if seconds is None else Fraction(int(value) * 3600) + Fraction(seconds)
        self.actual = False
        self.deny_actual_pair = False
        self.fail_snapshot = False
        self.state_reads = 0

    @classmethod
    def key(cls, value: float | Fraction) -> ArtificialTime:
        result = cls(0.0)
        result.value, result.actual = Fraction(value), True
        return result

    def __eq__(self, other: object) -> bool:
        return (isinstance(other, ArtificialTime) and self.value == other.value
                and not (self.deny_actual_pair and self.actual and other.actual))

    def __sub__(self, other: ArtificialTime) -> ArtificialTime:
        result = type(self)(0.0)
        result.value = self.value - other.value
        return result

    def to_float(self) -> float:
        return float(self.value)

    def __getstate__(self) -> tuple[int, float]:
        self.state_reads += 1
        if self.fail_snapshot:
            raise ValueError("manufactured scalar snapshot unavailable")
        hours = self.value // 3600
        return hours, float(self.value - hours * 3600)


class ArtificialCapture:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.status = "armed"
        self.error: dict[str, Any] | None = None

    def begin_trial(self) -> None:
        pass

    def for_arc(self, profile: str, arc: str) -> object:
        return object()

    def remember_error(self, **kwargs: Any) -> None:
        if self.error is None:
            self.error = kwargs

    def evidence(self) -> dict[str, Any]:
        return {"status": self.status, "first_error": None if self.error is None else {
            "arc": self.error["arc"], "message": str(self.error["error"]),
        }}


class ArtificialBinding:
    def __init__(self, origin: tuple[float, ...]) -> None:
        self.origin = origin

    def as_record(self) -> dict[str, Any]:
        return {"name": "AriadnaResearchOrigin1", "index": 1,
                "origin_position_m_hex": words(self.origin), "frame_origin": "SSB",
                "frame_orientation": "J2000", "constant_state_si_hex": words((*self.origin, 0.0, 0.0, 0.0)),
                "lineage": "captured-at-installation-before-native-dispatch",
                "body_identity_checked": True, "ephemeris_identity_checked": True}


class ArtificialFlight:
    def __init__(self, monkeypatch: pytest.MonkeyPatch, *, fault: str = "", fault_at: int = 2) -> None:
        self.fault, self.fault_at = fault, fault_at
        self.calls: list[dict[str, Any]] = []
        self.raw: list[dict[str, Any]] = []
        self.events: list[tuple[str, int]] = []
        self.keys: list[tuple[ArtificialTime, ArtificialTime]] = []
        self.budgets: list[Any] = []
        self.binding: ArtificialBinding | None = None
        self.engines: list[str] = []
        self.settings: list[tuple[str, dict[str, Any]]] = []
        start, *_, finish = map(float.fromhex, TRIAL["epochs"])
        vehicle = SimpleNamespace(dry_mass_kg=500.0, max_thrust_n=9.80665, isp_s=1000.0)
        self.setup = SimpleNamespace(seed=SimpleNamespace(
            candidate=SimpleNamespace(candidate_id="d0004-t0001"), scenario=SimpleNamespace(spacecraft=vehicle),
            resources=SimpleNamespace(qualification_sha256="a" * 64), sha256="b" * 64,
            initial_state_si=(100.0, 200.0, 300.0, 1.0, 2.0, -0.0), initial_mass_kg=2000.0,
        ), environment=SimpleNamespace(initial_epoch_tdb_s=start, final_epoch_tdb_s=finish, bodies=object()))
        monkeypatch.setattr(flight, "CaptureCampaign", ArtificialCapture)
        monkeypatch.setattr(flight.physical, "_prepare_burn_controls", lambda *args: args[-1])
        monkeypatch.setattr(flight.physical, "_import_tudat_propagation_setup", lambda: object())
        monkeypatch.setattr(flight.physical, "_install_tnw_engine", self.install_engine)
        monkeypatch.setattr(flight.physical, "_build_arc_force_models", lambda *args, **kwargs: object())
        monkeypatch.setattr(flight.physical, "_build_integrator_from_profile", self.integrator)
        monkeypatch.setattr(flight.physical, "_classify_environment_trial_state", self.classify)
        monkeypatch.setattr(propagation, "_run_sampled_arc", self.run_arc)

    def install_engine(self, *args: Any, **kwargs: Any) -> None:
        self.engines.append(args[3])

    def integrator(self, candidate: str, kind: str, settings: dict[str, Any]) -> object:
        self.settings.append((kind, deepcopy(settings)))
        return object()

    def classify(self, budget: Any, env: Any, epoch: float, state: tuple[float, ...], mass: float,
                 dry_mass: float, *, body_observer: Any) -> None:
        bodies = {"Moon": (0.0,) * 6, "Mars": (1.0,) * 6}
        body_observer(epoch, state, mass, bodies, None)

    @staticmethod
    def ssb(local: tuple[float, ...], origin: tuple[float, ...]) -> tuple[float, ...]:
        return (*(local[i] + origin[i] for i in range(3)), *local[3:])

    def run_arc(self, budget: Any, env: Any, setup: Any, kind: str, **kwargs: Any) -> tuple[Any, ...]:
        index = len(self.calls)
        self.calls.append(kwargs)
        self.budgets.append(budget)
        kwargs["build_integrator"]()
        if "origin_binding_sink" in kwargs and self.fault != "missing-binding":
            assert self.binding is None
            self.binding = ArtificialBinding(kwargs["origin"])
            self.events.append(("bind-before-dispatch", budget.native_arc_propagations))
            kwargs["origin_binding_sink"](self.binding)
        if "origin_binding" in kwargs:
            assert kwargs["origin_binding"] is self.binding
            assert kwargs["origin"] == self.binding.origin
        budget.begin_arc(first_in_evaluation=kwargs["first_in_evaluation"])
        self.events.append(("dispatch", index))
        if self.fault == "native" and index == self.fault_at:
            raise ValueError("original native failure")
        local, mass = kwargs["local_state"], kwargs["mass"]
        # Independent manufactured map: integer local increments and one
        # analytically prescribed burn mass rate of exactly 0.001 kg/s.
        new_local = (local[0] + 1.0, local[1] + 2.0, local[2] + 3.0, *local[3:])
        new_mass = mass - 0.001 * (kwargs["end"] - kwargs["epoch"]) if index == 0 else mass
        new_state = self.ssb(new_local, kwargs["origin"])
        first, last = ArtificialTime.key(kwargs["epoch"]), ArtificialTime.key(kwargs["end"])
        if index == self.fault_at:
            if self.fault == "alias-end":
                last = ArtificialTime.key(Fraction(kwargs["end"]) + Fraction(1, 2**41))
            elif self.fault == "cross-equality":
                first.deny_actual_pair = True
            elif self.fault == "snapshot":
                last.fail_snapshot = True
        self.keys.append((first, last))
        history = kwargs["history_check_state"]
        history(kwargs["epoch"], kwargs["state"], mass)
        middle = (kwargs["epoch"] + kwargs["end"]) / 2.0
        if self.fault == "middle-mass" and index == self.fault_at:
            history(middle, kwargs["state"], mass + 1.0)
        history(kwargs["end"], new_state, new_mass)
        if "retained_history" in kwargs:
            local_rows = [{"epoch_tdb_s_hex": kwargs["epoch"].hex(), "local_si_hex": words((*local, mass))},
                          {"epoch_tdb_s_hex": kwargs["end"].hex(), "local_si_hex": words((*new_local, new_mass))}]
            if self.fault == "middle-mass" and index == self.fault_at:
                local_rows.insert(1, {"epoch_tdb_s_hex": middle.hex(),
                                      "local_si_hex": words((*local, mass + 1.0))})
            if self.fault == "row-count" and index == self.fault_at:
                local_rows.append(deepcopy(local_rows[-1]))
            if self.fault == "signed-zero" and index == self.fault_at:
                local_rows[0]["local_si_hex"][5] = 0.0.hex()
            kwargs["retained_history"].extend(local_rows)
        kwargs["origin_rows"].append({"origin_position_m_hex": words(kwargs["origin"])})
        keys = ((first, ArtificialTime.key(middle), last)
                if self.fault == "middle-mass" and index == self.fault_at else (first, last))
        return new_state, new_mass, new_local, None, keys

    def save(self, index: int, record: dict[str, Any]) -> None:
        self.events.append(("save", index))
        self.raw.append(deepcopy(record))

    def endpoint(self, index: int, record: dict[str, Any]) -> None:
        assert len(self.raw) == index + 1 and self.raw[-1] == record
        self.events.append(("endpoint", index))

    def evaluate(self, tmp_path: Path, profile: str = PROFILES[0], **kwargs: Any) -> dict[str, Any]:
        options = {"endpoint_check": self.endpoint, **kwargs}
        return flight.evaluate_checkpoint_ladder(self.setup, deepcopy(TRIAL), profile, tmp_path, self.save, **options)


@pytest.mark.parametrize("profile", PROFILES)
def test_full_frozen_profile_uses_exact_local_carry_one_origin_and_ordered_admission(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, profile: str,
) -> None:
    artificial = ArtificialFlight(monkeypatch)
    prefix: list[int] = []
    result = artificial.evaluate(tmp_path, profile, prefix_check=lambda record: prefix.append(len(artificial.raw)))
    assert result["status"] == "complete" and result["error"] is None
    assert result["attempted_arcs"] == result["arc_records"] == 25 and prefix == [1]
    assert [row["segment"] for row in artificial.raw] == plan(TRIAL)["segments"]
    assert artificial.engines == ["departure"]
    assert len({id(budget) for budget in artificial.budgets}) == 1
    assert artificial.budgets[0].max_arcs_per_evaluation == 25
    assert artificial.budgets[0].propagation_evaluations == 1
    assert [row["origin_action"] for row in artificial.raw] == ["burn", "install"] + ["reuse"] * 23
    assert artificial.events.count(("bind-before-dispatch", 1)) == 1
    assert all(call["first_in_evaluation"] is (index == 0) for index, call in enumerate(artificial.calls))
    assert [call["index"] for call in artificial.calls] == [0] + [1] * 24
    for index, record in enumerate(artificial.raw):
        kind = "departure-burn" if index == 0 else "coast"
        assert record["settings"] == get_profile(profile).settings_for(kind)
        assert record["complete"] and record["local_end_si_hex"][5] == (-0.0).hex()
        if index:
            assert record["native_handoff"]["equal"]["value"] is True
            assert record["native_handoff"]["components_equal"] is True
            assert artificial.events.index(("save", index)) < artificial.events.index(("endpoint", index))
        if index >= 2:
            assert record["local_entry_si_hex"] == artificial.raw[index - 1]["local_end_si_hex"]
            assert record["origin_binding"] == artificial.raw[1]["origin_binding"]
            assert artificial.calls[index]["origin"] == artificial.calls[1]["origin"]
            assert artificial.events.index(("endpoint", index - 1)) < artificial.events.index(("dispatch", index))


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
def test_first_failure_publishes_partial_and_prevents_next_native_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fault: str, message: str,
) -> None:
    at = 1 if fault == "missing-binding" else 2
    artificial = ArtificialFlight(monkeypatch, fault=fault, fault_at=at)
    result = artificial.evaluate(tmp_path)
    assert result["status"] == "blocked" and message in result["error"]["message"]
    assert result["attempted_arcs"] == len(artificial.calls) == len(artificial.raw) == at + 1
    assert ("endpoint", at) not in artificial.events
    assert artificial.raw[-1]["complete"] is False
    if fault == "alias-end":
        assert artificial.keys[-1][-1].state_reads == 0
        assert artificial.raw[-1]["native_handoff"] == {}


def test_required_postcheck_and_exact_trial_are_admitted_before_native_work(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    artificial = ArtificialFlight(monkeypatch)
    with pytest.raises(ValueError, match="endpoint checks are required"):
        artificial.evaluate(tmp_path, endpoint_check=None)
    trial = deepcopy(TRIAL)
    trial["controls_hex"][0] = 0.5.hex()
    with pytest.raises(ValueError, match="actual case39"):
        flight.evaluate_checkpoint_ladder(artificial.setup, trial, PROFILES[0], tmp_path, artificial.save,
                                          endpoint_check=artificial.endpoint)
    assert not artificial.calls and not artificial.raw


@pytest.mark.parametrize("failed_index", [0, 5, 24])
def test_postpublication_prefix_domain_or_comparison_refusal_stops_before_next_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, failed_index: int,
) -> None:
    artificial = ArtificialFlight(monkeypatch)

    def admit(index: int, record: dict[str, Any]) -> None:
        artificial.endpoint(index, record)
        if index == failed_index:
            raise ValueError("independent proof or profile comparison refused")

    result = artificial.evaluate(tmp_path, endpoint_check=admit)
    assert result["attempted_arcs"] == failed_index + 1
    assert "independent proof" in result["error"]["message"]
    assert artificial.raw[-1]["complete"] is True  # Published raw native result remains immutable.
    assert len(artificial.calls) == len(artificial.raw) == failed_index + 1


def test_prefix_refusal_prevents_first_coast_and_endpoint_callback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    artificial = ArtificialFlight(monkeypatch)

    def prefix(record: dict[str, Any]) -> None:
        assert len(artificial.raw) == 1
        raise ValueError("archived scientific prefix differs")

    result = artificial.evaluate(tmp_path, prefix_check=prefix)
    assert result["attempted_arcs"] == 1 and artificial.binding is None
    assert "scientific prefix" in result["error"]["message"]
    assert ("endpoint", 0) not in artificial.events


@pytest.mark.parametrize("publication_fault", [OSError("publication lost"), KeyboardInterrupt("publication cancelled")])
def test_later_publication_failure_never_hides_original_native_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, publication_fault: BaseException,
) -> None:
    artificial = ArtificialFlight(monkeypatch, fault="native", fault_at=2)

    def save(index: int, record: dict[str, Any]) -> None:
        artificial.save(index, record)
        if index == 2:
            raise publication_fault

    result = flight.evaluate_checkpoint_ladder(artificial.setup, deepcopy(TRIAL), PROFILES[0], tmp_path,
                                               save, endpoint_check=artificial.endpoint)
    assert result["error"]["message"] == "original native failure"
    assert result["capture"]["first_error"]["message"] == "original native failure"
    assert result["publication_errors"][0]["message"] == str(publication_fault)
    assert len(artificial.calls) == 3


def test_publication_failure_on_passing_gate_stops_without_endpoint_admission(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    artificial = ArtificialFlight(monkeypatch)

    def save(index: int, record: dict[str, Any]) -> None:
        artificial.save(index, record)
        raise OSError("cannot publish raw arc")

    result = flight.evaluate_checkpoint_ladder(artificial.setup, deepcopy(TRIAL), PROFILES[0], tmp_path,
                                               save, endpoint_check=artificial.endpoint)
    assert result["attempted_arcs"] == 1 and "cannot publish" in result["error"]["message"]
    assert ("endpoint", 0) not in artificial.events


@pytest.mark.parametrize("when", ["entry", "after-publication"])
def test_cancellation_keeps_raw_partial_and_never_starts_another_arc(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, when: str,
) -> None:
    artificial = ArtificialFlight(monkeypatch)

    def cancel() -> None:
        if when == "entry" or len(artificial.calls) == 3:
            raise KeyboardInterrupt("notification received")

    with pytest.raises(KeyboardInterrupt, match="notification received"):
        artificial.evaluate(tmp_path, cancelled=cancel)
    expected = 0 if when == "entry" else 3
    assert len(artificial.calls) == expected and len(artificial.raw) == expected + 1
    assert artificial.raw[-1]["attempted"] is False
    assert artificial.raw[-1]["complete"] is False


def test_legacy_evaluate_does_not_enter_checkpoint_controller_or_receipts(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    artificial = ArtificialFlight(monkeypatch)

    def forbidden(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("legacy entered optional native handoff")

    monkeypatch.setattr(flight, "_checkpoint_native_handoff", forbidden)
    result = flight.evaluate(artificial.setup, deepcopy(TRIAL), PROFILES[0], tmp_path, artificial.save,
                             approach_only=True, stop_after_day=True)
    assert result["status"] == "complete" and result["attempted_arcs"] == 2
    assert artificial.budgets[0].max_arcs_per_evaluation == 4
    assert all("segment" not in record and "native_handoff" not in record for record in artificial.raw)
    assert all("origin_binding" not in call and "origin_binding_sink" not in call for call in artificial.calls)


@pytest.mark.parametrize("where", ["publication", "endpoint"])
def test_callback_cannot_mutate_published_segment_before_continuation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, where: str,
) -> None:
    artificial = ArtificialFlight(monkeypatch)

    def save(index: int, record: dict[str, Any]) -> None:
        artificial.save(index, record)
        if where == "publication":
            record["local_end_si_hex"][0] = 0.0.hex()

    def admit(index: int, record: dict[str, Any]) -> None:
        artificial.endpoint(index, record)
        if where == "endpoint":
            record["segment"]["target_native"]["full_hours"] += 1

    result = flight.evaluate_checkpoint_ladder(artificial.setup, deepcopy(TRIAL), PROFILES[0], tmp_path,
                                               save, endpoint_check=admit)
    assert result["attempted_arcs"] == 1 and len(artificial.calls) == 1
    assert "record mutated" in result["error"]["message"]


def test_original_end_refusal_preserves_raw_candidate_without_accepted_local_endpoint(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """The real original gate can refuse a key sharing the scheduled float label."""
    artificial = ArtificialFlight(monkeypatch, fault="alias-end", fault_at=2)
    result = artificial.evaluate(tmp_path)
    refused = artificial.raw[-1]
    actual = artificial.keys[-1][-1]
    scheduled = artificial.calls[-1]["end"]
    assert actual.to_float() == scheduled
    assert actual != ArtificialTime(scheduled)
    assert result["attempted_arcs"] == len(artificial.calls) == 3
    assert refused["complete"] is False
    assert refused["end"] is refused["local_end_si_hex"] is refused["native_epochs"] is None
    assert len(refused["history"]) == 2 and len(refused["origin"]) == 1
    assert refused["history"][-1]["epoch"] == scheduled.hex()
    assert result["error"]["type"] == "ValueError"
    assert "actual native boundary differs from the scheduled constructor" in result["error"]["message"]
    assert result["capture"]["first_error"]["message"] == result["error"]["message"]
    assert ("endpoint", 2) not in artificial.events

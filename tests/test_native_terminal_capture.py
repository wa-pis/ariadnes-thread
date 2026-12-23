"""Artificial qualification of post-gate terminal-tail capture; no native imports."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as propagation
from space_nav.errors import TrajectoryRefinementError
from space_nav.research_native_epoch.capture import CaptureSession, EpochCaptureError
from space_nav.research_native_epoch.terminal import (
    replay_native, stage_terminal_constructor_argument, stage_terminal_history, stage_terminal_settings,
)


class Time:
    """Independent exact-rational fixture, with an explicit void in-place return."""

    events: list[str] = []
    return_clone = False
    state_interrupt = False

    def __init__(self, value: float | int, seconds: float | None = None) -> None:
        self.events.append("constructor")
        self.value = Fraction(value) if seconds is None else Fraction(int(value) * 3600) + Fraction(seconds)
        self.negative_zero = (seconds if seconds is not None else value) == 0 and str(
            seconds if seconds is not None else value).startswith("-")

    @classmethod
    def exact(cls, value: Fraction) -> Time:
        result = object.__new__(cls)
        result.value, result.negative_zero = value, False
        return result

    def __eq__(self, other: object) -> bool:
        self.events.append("equality")
        return isinstance(other, Time) and self.value == other.value

    def __ne__(self, other: object) -> bool:
        self.events.append("inequality")
        return not (isinstance(other, Time) and self.value == other.value)

    def __lt__(self, other: Time) -> bool:
        self.events.append("ordering")
        return self.value < other.value

    def __hash__(self) -> int:
        return hash(self.value)

    def __sub__(self, other: Time) -> Time:
        self.events.append("subtraction")
        return type(self).exact(self.value - other.value)

    def __iadd__(self, step: float) -> Time | None:
        self.events.append("iadd")
        self.value += Fraction(step)
        return self if self.return_clone else None

    def to_float(self) -> float:
        self.events.append("projection")
        return float(self.value)

    def __getstate__(self) -> tuple[int, float]:
        self.events.append("state")
        if self.state_interrupt:
            self.state_interrupt = False
            raise KeyboardInterrupt("terminal scalar capture interrupted")
        periods = self.value // 3600
        seconds = float(self.value - periods * 3600)
        return periods, -0.0 if seconds == 0 and self.negative_zero else seconds


@pytest.fixture(autouse=True)
def reset_time() -> Iterator[None]:
    Time.events = []
    Time.return_clone = False
    yield
    Time.return_clone = False


def clock() -> dict[str, object]:
    return {"period_s": 3600, "long_double_mantissa_bits": 53, "long_double_max_exponent": 1024,
            "fixture": "artificial exact-rational Time, not native evidence"}


def settings() -> dict[str, object]:
    return {"assess_termination_on_minor_steps": False, "initial_step_s": 1.0,
            "absolute_tolerances_si": [1.0] * 7}


def coupled() -> SimpleNamespace:
    return SimpleNamespace(processing_settings=SimpleNamespace(
        results_save_frequency_in_steps=1, results_save_frequency_in_seconds=float("nan"),
    ))


@contextmanager
def scoped(directory: Path, *, terminal: bool = True, start: float = 1_000_000_000.0,
           end: float = 1_000_000_001.0, **kwargs: Any) -> Iterator[CaptureSession]:
    with CaptureSession(directory, {"invocation": "artificial-terminal"}, qualifier=clock,
                        terminal=terminal, **kwargs) as session:
        with session.bind_arc("day-coast", incoming=[0.0.hex()] * 6 + [2000.0.hex()],
                              origin=[100.0.hex(), 200.0.hex(), 300.0.hex()], metadata={
                                  "start_epoch_tdb_s_hex": start.hex(), "end_epoch_tdb_s_hex": end.hex(),
                              }):
            yield session


def stage(keys: list[Time], rows: list[list[float]] | None = None, *, backward: bool = False) -> SimpleNamespace:
    integrator = object()
    native_settings = coupled()
    stage_terminal_constructor_argument(settings(), integrator)
    stage_terminal_settings(native_settings, integrator)
    if rows is None:
        rows = [[0.0, 0.0, 0.0, 1.0, 2.0, 3.0, 2000.0] for _ in keys]
    stage_terminal_history(keys, dict(zip(keys, rows, strict=True)), backward=backward)
    stage_terminal_settings(native_settings, integrator, phase="after")
    return native_settings


def raw(directory: Path) -> dict[str, Any]:
    return json.loads((directory / "terminal-capsule-00000000.json").read_bytes())


def test_unarmed_and_default_epoch_capture_do_not_read_terminal_objects(tmp_path: Path) -> None:
    class Poison:
        def __getattribute__(self, name: str) -> Any:
            raise AssertionError(f"unarmed terminal read {name}")

    poison = Poison()
    stage_terminal_constructor_argument(poison, poison)
    stage_terminal_settings(poison, poison)
    stage_terminal_history(poison, poison)
    with scoped(tmp_path, terminal=False) as session:
        stage_terminal_constructor_argument(poison, poison)
        stage_terminal_settings(poison, poison)
        stage_terminal_history(poison, poison)
        propagation._exact_native_epoch_receipt(Time(1_000_000_001.0), 1_000_000_001.0)
    assert "terminal" not in session.evidence()
    assert [path.name for path in tmp_path.iterdir()] == ["epoch-check-00000000.json"]


def test_tail_replay_starts_after_exact_epoch_publication_and_keeps_void_return(tmp_path: Path) -> None:
    keys = [Time(1_000_000_000.0), Time(1_000_000_000.5), Time(1_000_000_001.0)]
    original_values = [key.value for key in keys]

    def writer(path: Path, data: bytes) -> None:
        Time.events.append("published:" + path.name)
        path.write_bytes(data)

    with scoped(tmp_path, writer=writer) as session:
        Time.events.clear()
        stage(keys)
        assert Time.events == []
        propagation._exact_native_start_receipt(keys, 1_000_000_000.0, Time, "coast")
        propagation._exact_native_epoch_receipt(keys[0], 1_000_000_000.0)
        assert "iadd" not in Time.events
        propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
        report = session.evidence()
    assert Time.events.index("iadd") > Time.events.index("published:epoch-check-00000002.json")
    assert Time.events.index("published:terminal-capsule-00000000.json") > Time.events.index("iadd")
    assert original_values == [key.value for key in keys]
    capsule = raw(tmp_path)
    assert capsule["capture"] == {"status": "complete", "errors": []}
    assert capsule["scope"]["boundary"] == "end"
    assert capsule["saved"]["count"] == 3 and capsule["saved"]["ordinals"] == [1, 2]
    assert capsule["saved"]["predecessor"]["ssb_si_hex"][:3] == [100.0.hex(), 200.0.hex(), 300.0.hex()]
    assert capsule["replay"]["returned"] == {"type": "builtins.NoneType", "status": "value", "value": None}
    assert capsule["replay"]["returned_native"] is None
    assert capsule["replay"]["return_is_clone"]["value"] is False
    witness = capsule["epoch_witness"]
    assert witness["sha256"] == sha256((tmp_path / witness["path"]).read_bytes()).hexdigest()
    assert report["terminal"]["status"] == "complete" and report["terminal"]["pending"] == []
    assert report["terminal"]["capsules"][0]["epoch_ordinal"] == 2
    for phase in ("before", "after"):
        receipt = capsule["settings"][phase]
        assert receipt["constructor"]["origin"] == "source-pinned-builder-argument"
        assert receipt["constructor"]["native_readback"] == "unavailable"
        assert receipt["results_save_frequency_in_seconds"]["status"] == "nonfinite"
        assert receipt["results_save_frequency_in_seconds"]["value"] == "nan"


def test_replay_preserves_native_self_return_separately() -> None:
    predecessor = Time(10.0)
    Time.return_clone = True
    replay, clone = replay_native(11.0, predecessor)
    assert clone is not predecessor and predecessor.value == 10
    assert replay["return_is_clone"]["value"] is True
    assert replay["returned"]["status"] == "unsupported"
    assert replay["returned_native"] == replay["clone_after"]
    assert replay["clone_after"]["seconds_into_period_hex"] == 11.0.hex()


@pytest.mark.parametrize("backward", [False, True])
def test_actual_native_adjacent_keys_survive_colliding_projected_labels(tmp_path: Path, backward: bool) -> None:
    target = Fraction(1_000_000_001)
    delta = Fraction(1, 2**41)
    values = [target - 1, target - delta, target] if not backward else [target + 1, target + delta, target]
    keys = [Time.exact(value) for value in values]
    assert keys[-2].to_float() == keys[-1].to_float()
    with scoped(tmp_path, start=float(values[0])):
        stage(keys, backward=backward)
        propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
    saved = raw(tmp_path)["saved"]
    assert saved["direction"] == (-1 if backward else 1)
    assert saved["predecessor"]["projected"] == saved["terminal"]["projected"]
    assert saved["predecessor"]["native"] != saved["terminal"]["native"]
    assert len(saved["ordered_local_rows"]) == 3


def test_original_end_refusal_remains_authoritative_when_terminal_writer_fails(tmp_path: Path) -> None:
    keys = [Time(1_000_000_000.0), Time.exact(Fraction(1_000_000_001) + Fraction(1, 2**41))]

    def writer(path: Path, data: bytes) -> None:
        if path.name.startswith("terminal-"):
            raise OSError("artificial terminal publication failure")
        path.write_bytes(data)

    with scoped(tmp_path, writer=writer) as session:
        stage(keys)
        with pytest.raises(ValueError, match="actual native boundary differs"):
            propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
        with pytest.raises(EpochCaptureError, match="already stopped"):
            propagation._exact_native_epoch_receipt(keys[0], 1_000_000_000.0)
    assert session.evidence()["first_failure"]["original_error"]["type"] == "builtins.ValueError"
    assert "actual native boundary differs" in session.evidence()["first_failure"]["original_error"]["message"]
    assert any("publication" in error["stage"] for error in session.evidence()["terminal"]["capture_errors"])
    assert (tmp_path / "epoch-check-00000000.json").is_file()


@pytest.mark.parametrize("steps,seconds", [(True, float("nan")), (2, float("nan")), (1, 0.0), (1, None)])
def test_invalid_actual_save_settings_stop_before_native_work(tmp_path: Path, steps: object, seconds: object) -> None:
    actual = coupled()
    actual.processing_settings.results_save_frequency_in_steps = steps
    actual.processing_settings.results_save_frequency_in_seconds = seconds
    with scoped(tmp_path) as session:
        integrator = object()
        stage_terminal_constructor_argument(settings(), integrator)
        with pytest.raises(EpochCaptureError, match="literal integer|typed NaN"):
            stage_terminal_settings(actual, integrator)
        with pytest.raises(EpochCaptureError, match="already stopped"):
            propagation._exact_native_epoch_receipt(Time(1_000_000_001.0), 1_000_000_001.0)
    assert not list(tmp_path.iterdir()) and session.evidence()["capture_errors"]


def test_after_settings_fault_is_deferred_and_original_refusal_wins(tmp_path: Path) -> None:
    keys = [Time(1_000_000_000.0), Time(1_000_000_002.0)]
    with scoped(tmp_path) as session:
        integrator, actual = object(), coupled()
        stage_terminal_constructor_argument(settings(), integrator)
        stage_terminal_settings(actual, integrator)
        stage_terminal_history(keys, dict.fromkeys(keys, [0.0] * 6 + [2000.0]))
        actual.processing_settings.results_save_frequency_in_steps = 2
        stage_terminal_settings(actual, integrator, phase="after")
        assert session.evidence()["first_failure"] is None
        with pytest.raises(ValueError, match="actual native boundary differs"):
            propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
    assert raw(tmp_path)["capture"]["status"] == "incomplete"
    assert "iadd" not in Time.events
    assert session.evidence()["first_failure"]["verdict"] == "refused"


def test_passing_epoch_with_missing_history_fails_capture_after_publishing_witness(tmp_path: Path) -> None:
    with scoped(tmp_path) as session:
        integrator, actual = object(), coupled()
        stage_terminal_constructor_argument(settings(), integrator)
        stage_terminal_settings(actual, integrator)
        stage_terminal_settings(actual, integrator, phase="after")
        with pytest.raises(EpochCaptureError, match="terminal capture incomplete"):
            propagation._exact_native_epoch_receipt(Time(1_000_000_001.0), 1_000_000_001.0)
    assert (tmp_path / "epoch-check-00000000.json").is_file()
    assert raw(tmp_path)["capture"]["status"] == "incomplete"
    assert session.evidence()["first_failure"] is None
    assert session.evidence()["terminal"]["status"] == "capture-incomplete"


def test_start_refusal_keeps_pending_without_terminal_native_replay(tmp_path: Path) -> None:
    keys = [Time(1_000_000_000.5), Time(1_000_000_001.0)]
    with scoped(tmp_path) as session:
        stage(keys)
        with pytest.raises(ValueError):
            propagation._exact_native_start_receipt(keys, 1_000_000_000.0, Time, "coast")
    assert "iadd" not in Time.events and not list(tmp_path.glob("terminal-*"))
    assert session.evidence()["terminal"]["pending"] == [0]
    assert session.evidence()["terminal"]["status"] == "capture-incomplete"


def test_terminal_interrupt_after_sealed_witness_stops_future_checks(tmp_path: Path) -> None:
    keys = [Time(1_000_000_000.0), Time(1_000_000_001.0)]

    def writer(path: Path, data: bytes) -> None:
        path.write_bytes(data)
        if path.name.startswith("epoch-"):
            keys[0].state_interrupt = True

    with scoped(tmp_path, writer=writer) as session:
        stage(keys)
        with pytest.raises(KeyboardInterrupt, match="terminal scalar capture interrupted"):
            propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
        with pytest.raises(EpochCaptureError, match="already stopped"):
            propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
    assert session.evidence()["terminal"]["status"] == "capture-incomplete"
    assert (tmp_path / "epoch-check-00000000.json").is_file()


def test_duplicate_capsule_is_not_overwritten(tmp_path: Path) -> None:
    keys = [Time(1_000_000_000.0), Time(1_000_000_001.0)]
    with scoped(tmp_path):
        stage(keys)
        propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
        before = (tmp_path / "terminal-capsule-00000000.json").read_bytes()
        with pytest.raises(EpochCaptureError, match="already consumed"):
            propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
        assert (tmp_path / "terminal-capsule-00000000.json").read_bytes() == before


def test_failed_epoch_publication_never_runs_terminal_replay(tmp_path: Path) -> None:
    keys = [Time(1_000_000_000.0), Time(1_000_000_001.0)]

    def writer(path: Path, data: bytes) -> None:
        if path.name.startswith("epoch-"):
            raise KeyboardInterrupt("first witness interrupted")
        path.write_bytes(data)

    with scoped(tmp_path, writer=writer) as session:
        stage(keys)
        with pytest.raises(KeyboardInterrupt, match="first witness interrupted"):
            propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
    assert "iadd" not in Time.events
    assert session.evidence()["checks"][0]["sha256"] is None
    assert raw(tmp_path)["capture"]["status"] == "incomplete"


@pytest.mark.parametrize("count", [0, 1])
def test_missing_adjacent_predecessor_is_incomplete_not_reconstructed(tmp_path: Path, count: int) -> None:
    end = Time(1_000_000_001.0)
    with scoped(tmp_path) as session:
        stage([end] if count else [])
        with pytest.raises(EpochCaptureError, match="terminal capture incomplete"):
            propagation._exact_native_epoch_receipt(end, 1_000_000_001.0)
    assert raw(tmp_path)["saved"] is None and "iadd" not in Time.events
    assert session.evidence()["checks"][0]["capture_status"] == "complete"


def test_history_reference_replacement_refuses_after_original_witness(tmp_path: Path) -> None:
    keys = [Time(1_000_000_000.0), Time(1_000_000_001.0)]
    rows = dict.fromkeys(keys, [0.0] * 6 + [2000.0])
    with scoped(tmp_path):
        integrator, actual = object(), coupled()
        stage_terminal_constructor_argument(settings(), integrator)
        stage_terminal_settings(actual, integrator)
        stage_terminal_history(keys, rows)
        stage_terminal_settings(actual, integrator, phase="after")
        rows[keys[-1]] = [0.0] * 6 + [1999.0]
        with pytest.raises(EpochCaptureError, match="terminal capture incomplete"):
            propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
    assert "mapping references changed" in raw(tmp_path)["capture"]["errors"][0]["message"]
    assert "iadd" not in Time.events


def test_same_value_replacement_does_not_pass_native_operand_identity(tmp_path: Path) -> None:
    keys = [Time(1_000_000_000.0), Time(1_000_000_001.0)]
    with scoped(tmp_path):
        stage(keys)
        with pytest.raises(EpochCaptureError, match="terminal capture incomplete"):
            propagation._exact_native_epoch_receipt(Time(1_000_000_001.0), 1_000_000_001.0)
    assert "not the original end gate operand" in raw(tmp_path)["capture"]["errors"][0]["message"]
    assert "iadd" not in Time.events


@pytest.mark.parametrize("minor_flag", [True, 0, None])
def test_constructor_receipt_requires_literal_false(tmp_path: Path, minor_flag: object) -> None:
    original = settings() | {"assess_termination_on_minor_steps": minor_flag}
    with scoped(tmp_path):
        with pytest.raises(EpochCaptureError, match="literal false"):
            stage_terminal_constructor_argument(original, object())
    assert not list(tmp_path.iterdir())


def test_constructor_receipt_binds_returned_integrator_identity(tmp_path: Path) -> None:
    with scoped(tmp_path):
        stage_terminal_constructor_argument(settings(), object())
        with pytest.raises(EpochCaptureError, match="returned builder object"):
            stage_terminal_settings(coupled(), object())
    assert not list(tmp_path.iterdir())


def test_terminal_flag_preserves_all_original_epoch_sidecar_bytes(tmp_path: Path) -> None:
    folders = [tmp_path / "legacy", tmp_path / "terminal"]
    for enabled, folder in zip((False, True), folders, strict=True):
        folder.mkdir()
        keys = [Time(1_000_000_000.0), Time(1_000_000_001.0)]
        with scoped(folder, terminal=enabled):
            stage(keys)
            propagation._exact_native_start_receipt(keys, 1_000_000_000.0, Time, "coast")
            propagation._exact_native_epoch_receipt(keys[0], 1_000_000_000.0)
            propagation._exact_native_epoch_receipt(keys[-1], 1_000_000_001.0)
    for ordinal in range(3):
        name = f"epoch-check-{ordinal:08d}.json"
        assert (folders[0] / name).read_bytes() == (folders[1] / name).read_bytes()


def test_unsealed_prior_arc_cannot_dispatch_another_arc(tmp_path: Path) -> None:
    with scoped(tmp_path) as session:
        stage([Time(1_000_000_000.0), Time(1_000_000_001.0)])
        # A guard/native error outside the epoch helper may leave a pending tail.
        with pytest.raises(EpochCaptureError, match="prior end witness"):
            with session.bind_arc("later", incoming=[0.0.hex()] * 6 + [2000.0.hex()], origin=None,
                                  metadata={"start_epoch_tdb_s_hex": 1_000_000_001.0.hex(),
                                            "end_epoch_tdb_s_hex": 1_000_000_002.0.hex()}):
                pytest.fail("another arc was admitted")
    assert session.evidence()["terminal"]["status"] == "capture-incomplete"


def test_clone_alias_to_another_retained_key_is_refused_before_mutation() -> None:
    class CachedTime(Time):
        cached: CachedTime | None = None

        def __new__(cls, value: float | int, seconds: float | None = None) -> CachedTime:
            if cls.cached is not None and value == 0 and seconds == 10.0:
                return cls.cached
            return object.__new__(cls)

    predecessor, protected = CachedTime(10.0), CachedTime(10.0)
    CachedTime.cached = protected
    Time.events.clear()
    with pytest.raises(EpochCaptureError, match="fresh clone"):
        replay_native(11.0, predecessor, protected=[protected])
    assert "iadd" not in Time.events and protected.value == 10


@pytest.mark.parametrize("failure", ["guard", "native", "tnw"])
@pytest.mark.parametrize("interrupt", [KeyboardInterrupt, SystemExit])
def test_after_settings_interrupt_cannot_preempt_original_native_guard_or_tnw_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str, interrupt: type[BaseException],
) -> None:
    original = TrajectoryRefinementError(f"original {failure} refusal")
    dispatched = False
    getter_reads: list[str] = []

    class NativeSettings:
        @property
        def processing_settings(self) -> SimpleNamespace:
            getter_reads.append("after" if dispatched else "before")
            if dispatched:
                raise interrupt("after-settings getter interrupted")
            return SimpleNamespace(results_save_frequency_in_steps=1,
                                   results_save_frequency_in_seconds=float("nan"))

    actual = NativeSettings()
    entry = (100.0, 200.0, 300.0, 1.0, 2.0, 3.0)
    bodies = SimpleNamespace(get=lambda name: SimpleNamespace(state=entry, mass=2000.0),
                             global_frame_origin=lambda: "SSB", global_frame_orientation=lambda: "J2000")
    budget = SimpleNamespace(candidate_id="artificial", native_arc_propagations=0, check=lambda: None)
    captured_stop: list[Any] = []
    propagator = SimpleNamespace(
        custom_termination=lambda stop: captured_stop.append(stop),
        time_termination=lambda *a, **k: None, hybrid_termination=lambda *a, **k: None,
    )

    class Tnw:
        def arm(self, **kwargs: Any) -> None:
            pass

        def close(self) -> None:
            pass

        def require_attestation(self) -> None:
            raise original

    def native(*args: Any, **kwargs: Any) -> SimpleNamespace:
        nonlocal dispatched
        budget.native_arc_propagations += 1
        if failure == "guard":
            assert captured_stop[0](1_000_000_000.0) is True
        dispatched = True
        return SimpleNamespace(integration_completed_successfully=failure != "native")

    def check(*args: Any) -> None:
        if failure == "guard":
            raise original

    def integrator() -> object:
        result = object()
        stage_terminal_constructor_argument(settings(), result)
        return result

    monkeypatch.setattr(propagation.physical, "_build_coupled_arc_settings", lambda *a, **k: actual)
    monkeypatch.setattr(propagation.physical, "_run_native_arc", native)
    monkeypatch.setattr(propagation, "_install_constant_arc_origin", lambda *a: "artificial-origin")
    with scoped(tmp_path) as session:
        with pytest.raises(TrajectoryRefinementError) as caught:
            propagation._run_sampled_arc(
                budget, SimpleNamespace(bodies=bodies), SimpleNamespace(propagator=propagator), "coast",
                index=0, epoch=1_000_000_000.0, end=1_000_000_001.0, state=entry,
                local_state=(0.0, 0.0, 0.0, *entry[3:]), mass=2000.0, origin=entry[:3],
                burn_id="departure" if failure == "tnw" else None, accelerations=None,
                check_state=check, build_integrator=integrator, first_in_evaluation=True,
                exact_native_start=True, tnw_capture=Tnw() if failure == "tnw" else None,
            )
        if failure == "native":
            assert str(caught.value) == "native integration failed; detected event: None"
        else:
            assert caught.value is original
        assert getter_reads == ["before"]
        assert budget.native_arc_propagations == 1
        assert session.evidence()["terminal"]["pending"] == [0]
        assert session.evidence()["terminal"]["status"] == "capture-incomplete"
    assert not list(tmp_path.iterdir())

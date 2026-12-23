"""Artificial and constructed-Time qualification of the opt-in original epoch gates."""

from __future__ import annotations

import builtins
from collections.abc import Iterator
from contextlib import contextmanager
from fractions import Fraction
from math import inf, nextafter
import json
from pathlib import Path
import platform
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as propagation
from space_nav.errors import TrajectoryRefinementError
from space_nav.research_native_epoch.capture import CaptureSession, EpochCaptureError, qualified_clock


class Time:
    """Independent rational time oracle; state extraction can expose narrowing."""

    events: list[str] = []
    fault_stage: str | None = None
    fault: BaseException | None = None

    def __init__(self, value: float | int, remainder: float | None = None) -> None:
        self.events.append("constructor")
        self._fail("constructor")
        self.value = Fraction(value) if remainder is None else Fraction(int(value) * 3600) + Fraction(remainder)
        self.negative_zero = (remainder if remainder is not None else value) == 0 and str(
            remainder if remainder is not None else value).startswith("-")
        self.role = "actual"

    @classmethod
    def from_fraction(cls, value: Fraction, *, role: str = "actual") -> Time:
        instance = object.__new__(cls)
        instance.value, instance.negative_zero, instance.role = value, False, role
        return instance

    @classmethod
    def _fail(cls, stage: str) -> None:
        if cls.fault_stage == stage:
            cls.fault_stage = None
            assert cls.fault is not None
            raise cls.fault

    def __eq__(self, other: object) -> bool:
        self.events.append("equality")
        self._fail("equality")
        return isinstance(other, Time) and self.value == other.value

    def __ne__(self, other: object) -> bool:
        self.events.append("inequality")
        self._fail("inequality")
        return not (isinstance(other, Time) and self.value == other.value)

    def __lt__(self, other: Time) -> bool:
        return self.value < other.value

    def __hash__(self) -> int:
        return hash(self.value)

    def __sub__(self, other: Time | float) -> Time:
        self.events.append("subtraction")
        self._fail("subtraction")
        value = other.value if isinstance(other, Time) else Fraction(other)
        return type(self).from_fraction(self.value - value, role="difference")

    def to_float(self) -> float:
        self.events.append("float:" + self.role)
        self._fail("offset" if self.role == "difference" else "projection")
        return float(self.value)

    def __getstate__(self) -> tuple[int, float]:
        self.events.append("state")
        hours = self.value // 3600
        remainder = float(self.value - hours * 3600)
        return hours, -0.0 if remainder == 0 and self.negative_zero else remainder


@pytest.fixture(autouse=True)
def reset_time() -> Iterator[None]:
    Time.events = []
    Time.fault_stage = None
    Time.fault = None
    yield
    Time.fault_stage = None
    Time.fault = None


def clock() -> dict[str, object]:
    return {"period_s": 3600, "long_double_mantissa_bits": 53, "long_double_max_exponent": 1024,
            "fixture": "independent rational Time; not native scientific evidence"}


@contextmanager
def session_at(
    directory: Path, start: float = 1_000_000_000.0, end: float = 1_000_000_001.0,
    **kwargs: Any,
) -> Iterator[CaptureSession]:
    with CaptureSession(directory, {"invocation": "artificial", "command_sha256": "a" * 64},
                        qualifier=clock, **kwargs) as session:
        with session.bind_arc("day-coast", incoming=[0.0.hex()] * 6 + [2000.0.hex()],
                              origin=[0.0.hex()] * 3, metadata={
                                  "start_epoch_tdb_s_hex": start.hex(),
                                  "end_epoch_tdb_s_hex": end.hex(), "index": 1,
                              }):
            yield session


def record(directory: Path, ordinal: int = 0) -> dict[str, Any]:
    return json.loads((directory / f"epoch-check-{ordinal:08d}.json").read_bytes())


def test_unarmed_legacy_receipt_has_no_component_access_or_output(tmp_path: Path) -> None:
    actual = Time(1_000_000_000.0)
    Time.events.clear()
    assert propagation._exact_native_epoch_receipt(actual, 1_000_000_000.0) == {
        "actual": 1_000_000_000.0.hex(), "scheduled": 1_000_000_000.0.hex(),
    }
    assert Time.events == ["constructor", "equality", "subtraction", "float:difference", "float:actual"]
    assert not list(tmp_path.iterdir())


def test_exact_success_retains_original_order_receipt_and_scope(tmp_path: Path) -> None:
    actual = Time(1_000_000_000.0)
    Time.events.clear()
    with session_at(tmp_path) as session:
        result = propagation._exact_native_epoch_receipt(actual, 1_000_000_000.0)
        assert session.finish() == session.evidence()
        report = session.evidence()
    assert Time.events[:6] == ["constructor", "equality", "subtraction", "float:difference", "float:actual", "state"]
    assert result == {"actual": 1_000_000_000.0.hex(), "scheduled": 1_000_000_000.0.hex()}
    observed = record(tmp_path)
    assert observed["capture"] == {"status": "complete", "errors": []}
    assert observed["stages"] == ["constructor", "equality", "subtraction", "offset", "projection", "predicates"]
    assert observed["scope"]["boundary"] == "start" and observed["scope"]["metadata"]["index"] == 1
    assert list(observed["predicates"]) == [
        "equal_is_not_true", "offset_is_not_zero", "projected_not_float", "projected_word_differs",
    ]
    for snapshot in observed["operands"].values():
        assert snapshot["status"] == "exact"
        represented = Fraction(snapshot["full_periods"] * 3600) + Fraction.from_float(
            float.fromhex(snapshot["seconds_into_period_hex"]))
        assert represented == (actual.value if snapshot is observed["operands"]["actual"] else
                               Fraction(0) if snapshot is observed["operands"]["difference"] else actual.value)
    assert report["status"] == "armed" and report["first_failure"] is None
    assert report["checks"][0]["sha256"] and not report["capture_errors"]
    report["checks"].clear()
    assert session.evidence()["checks"]


def test_equal_projected_label_is_still_refused_with_exact_components_and_first_witness(tmp_path: Path) -> None:
    epoch = 1_000_000_000.0
    actual = Time.from_fraction(Fraction(epoch) + Fraction(1, 2**30))
    assert actual.to_float() == epoch
    with session_at(tmp_path) as session:
        with pytest.raises(ValueError, match="actual native boundary differs"):
            propagation._exact_native_epoch_receipt(actual, epoch)
        with pytest.raises(EpochCaptureError, match="already stopped"):
            propagation._exact_native_epoch_receipt(Time(epoch), epoch)
    observed = record(tmp_path)
    assert observed["verdict"] == "refused" and observed["capture"]["status"] == "complete"
    assert observed["results"]["equal"]["value"] is False
    assert observed["results"]["projected"]["hex"] == observed["scheduled"]["hex"]
    assert set(observed["predicates"]) == {"equal_is_not_true"}
    assert observed["predicates"]["equal_is_not_true"]["value"] is True
    assert observed["operands"]["actual"] != observed["operands"]["expected"]
    assert len(session.evidence()["checks"]) == 1
    assert session.evidence()["first_failure"]["original_error"] == {
        "type": "builtins.ValueError", "message": "actual native boundary differs from the scheduled constructor",
    }


@pytest.mark.parametrize("stage", ["constructor", "equality", "subtraction", "offset", "projection"])
def test_original_operation_exception_and_reached_stages_are_preserved(tmp_path: Path, stage: str) -> None:
    actual = Time(1_000_000_000.0)
    fault = ArithmeticError("original " + stage)
    fault.__cause__ = LookupError("original cause")
    Time.fault, Time.fault_stage = fault, stage
    with session_at(tmp_path) as session:
        with pytest.raises(ArithmeticError) as caught:
            propagation._exact_native_epoch_receipt(actual, 1_000_000_000.0)
    assert caught.value is fault and caught.value.__cause__ is fault.__cause__
    observed = record(tmp_path)
    assert observed["verdict"] == "operation-error" and observed["operation_stage"] == stage
    assert observed["capture"]["status"] == "complete"
    order = ["constructor", "equality", "subtraction", "offset", "projection"]
    assert observed["stages"] == order[:order.index(stage)]
    assert not observed["predicates"]
    assert session.evidence()["first_failure"]["original_error"]["message"] == "original " + stage


def test_signed_zero_words_are_retained_without_relaxing_the_original_projected_gate(tmp_path: Path) -> None:
    with session_at(tmp_path, -0.0, 1.0):
        with pytest.raises(ValueError, match="native boundary differs"):
            propagation._exact_native_epoch_receipt(Time(-0.0), -0.0)
    observed = record(tmp_path)
    assert observed["scheduled"]["hex"] == "-0x0.0p+0"
    assert observed["operands"]["actual"]["seconds_into_period_hex"] == "-0x0.0p+0"
    assert observed["predicates"]["projected_word_differs"]["value"] is True


@pytest.mark.parametrize("bad", ["lossy", "nonfinite", "missing", "bool-period"])
def test_invalid_or_lossy_components_never_certify_a_native_operand(tmp_path: Path, bad: str) -> None:
    class Broken(Time):
        def __getstate__(self) -> Any:
            if bad == "nonfinite":
                return 0, float("nan")
            if bad == "missing":
                raise AttributeError("components unavailable")
            if bad == "bool-period":
                return True, 0.0
            return super().__getstate__()

    actual = Broken.from_fraction(Fraction(1_000_000_000) + Fraction(1, 2**70)) if bad == "lossy" else Broken(
        1_000_000_000.0)
    with session_at(tmp_path) as session:
        if bad == "lossy":
            with pytest.raises(ValueError, match="native boundary differs"):
                propagation._exact_native_epoch_receipt(actual, 1_000_000_000.0)
        else:
            with pytest.raises(EpochCaptureError, match="capture incomplete"):
                propagation._exact_native_epoch_receipt(actual, 1_000_000_000.0)
    observed = record(tmp_path)
    assert observed["operands"]["actual"]["status"] == "unavailable"
    assert observed["capture"]["status"] == "incomplete"
    assert session.evidence()["status"] == "capture-incomplete"
    if bad == "nonfinite":
        assert observed["operands"]["actual"]["state"][1]["status"] == "nonfinite"


@pytest.mark.parametrize("refused", [False, True])
def test_publication_failure_never_hides_the_original_refusal_or_allows_another_gate(
    tmp_path: Path, refused: bool,
) -> None:
    def writer(path: Path, raw: bytes) -> None:
        raise OSError("injected first write failure")

    actual = Time.from_fraction(Fraction(1_000_000_000) + Fraction(1, 2**30)) if refused else Time(1_000_000_000.0)
    with session_at(tmp_path, writer=writer) as session:
        with pytest.raises(ValueError if refused else EpochCaptureError,
                           match="native boundary differs" if refused else "capture incomplete"):
            propagation._exact_native_epoch_receipt(actual, 1_000_000_000.0)
        with pytest.raises(EpochCaptureError, match="already stopped"):
            propagation._exact_native_epoch_receipt(actual, 1_000_000_000.0)
    report = session.evidence()
    assert report["status"] == "capture-incomplete"
    assert report["checks"][0]["sha256"] is None
    assert report["capture_errors"][-1]["message"] == "injected first write failure"
    assert (report["first_failure"] is not None) is refused


def test_existing_sidecar_cannot_be_overwritten(tmp_path: Path) -> None:
    path = tmp_path / "epoch-check-00000000.json"
    path.write_bytes(b"earlier immutable witness")
    with session_at(tmp_path) as session:
        with pytest.raises(EpochCaptureError, match="capture incomplete"):
            propagation._exact_native_epoch_receipt(Time(1_000_000_000.0), 1_000_000_000.0)
    assert path.read_bytes() == b"earlier immutable witness"
    assert session.evidence()["checks"][0]["sha256"] is None


def test_cancellation_preserves_original_interrupt_and_stops_capture(tmp_path: Path) -> None:
    actual = Time(1_000_000_000.0)
    fault = KeyboardInterrupt("cancelled during original projection")
    Time.fault, Time.fault_stage = fault, "projection"
    with session_at(tmp_path) as session:
        with pytest.raises(KeyboardInterrupt) as caught:
            propagation._exact_native_epoch_receipt(actual, 1_000_000_000.0)
    assert caught.value is fault
    assert record(tmp_path)["original_error"]["type"] == "builtins.KeyboardInterrupt"
    assert session.evidence()["first_failure"]["verdict"] == "operation-error"


def test_session_qualification_scope_and_context_are_fail_closed(tmp_path: Path) -> None:
    bad = CaptureSession(tmp_path, {"test": True}, qualifier=lambda: {**clock(), "long_double_mantissa_bits": 64})
    with pytest.raises(EpochCaptureError, match="qualification failed"):
        with bad:
            pytest.fail("unqualified session entered")
    assert bad.evidence()["status"] == "capture-incomplete"
    with CaptureSession(tmp_path, {"test": True}, qualifier=clock) as session:
        with pytest.raises(EpochCaptureError, match="cannot be reused or nested"):
            with CaptureSession(tmp_path, {"test": True}, qualifier=clock):
                pytest.fail("nested session entered")
        with pytest.raises(EpochCaptureError, match="no authenticated arc"):
            propagation._exact_native_epoch_receipt(Time(0.0), 0.0)
    assert not list(tmp_path.glob("epoch-check-*.json"))
    assert session.evidence()["status"] == "capture-incomplete"


def _sampled_arc(monkeypatch: pytest.MonkeyPatch, *, shifted: bool = False, empty: bool = False) -> Any:
    actual_import = builtins.__import__

    def native_import(name: str, *args: Any, **kwargs: Any) -> Any:
        if name == "tudatpy.astro.time_representation":
            return SimpleNamespace(Time=Time)
        return actual_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", native_import)
    start, end = 1_000_000_000.0, 1_000_000_001.0
    entry = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
    initial = Time.from_fraction(Fraction(start) + Fraction(1, 2**30)) if shifted else Time(start)
    history = {} if empty else {initial: (*entry, 2000.0), Time(end): (*entry, 2000.0)}
    simulator = SimpleNamespace(integration_completed_successfully=True, state_history_time_object=history)
    budget = SimpleNamespace(candidate_id="manufactured", native_arc_propagations=0, check=lambda: None)

    def native(*args: Any, **kwargs: Any) -> Any:
        budget.native_arc_propagations += 1
        return simulator

    monkeypatch.setattr(propagation.physical, "_run_native_arc", native)
    monkeypatch.setattr(propagation.physical, "_build_coupled_arc_settings", lambda *a, **k: object())
    propagator = SimpleNamespace(hybrid_termination=lambda *a, **k: None,
                                custom_termination=lambda *a, **k: None,
                                time_termination=lambda *a, **k: None)
    return propagation._run_sampled_arc(
        budget, SimpleNamespace(bodies=None), SimpleNamespace(propagator=propagator), "day-coast",
        index=1, epoch=start, end=end, state=entry, local_state=entry, mass=2000.0, origin=None,
        burn_id=None, accelerations=None, check_state=lambda *a: None, build_integrator=lambda: None,
        first_in_evaluation=True, exact_native_start=True, retained_history=[],
    )


def test_earlier_native_start_observes_original_inequality_without_new_gate_operands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    unarmed = _sampled_arc(monkeypatch)
    with session_at(tmp_path):
        armed = _sampled_arc(monkeypatch)
    assert unarmed == armed
    observed = record(tmp_path)
    assert observed["kind"] == "native-start" and observed["verdict"] == "passed"
    assert observed["stages"] == ["history", "constructor", "inequality", "predicates"]
    assert observed["results"]["not_equal"]["value"] is False
    assert observed["results"]["equal"] is observed["results"]["offset"] is observed["results"]["projected"] is None
    assert observed["operands"]["difference"] is None


@pytest.mark.parametrize("empty", [False, True])
def test_earlier_native_start_refusal_is_preserved_with_missing_history_distinguished(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, empty: bool,
) -> None:
    with session_at(tmp_path) as session:
        with pytest.raises(TrajectoryRefinementError, match="start differs") as caught:
            _sampled_arc(monkeypatch, shifted=not empty, empty=empty)
    assert isinstance(caught.value.__cause__, ValueError)
    observed = record(tmp_path)
    assert observed["kind"] == "native-start" and observed["verdict"] == "refused"
    assert observed["predicates"]["native_history_empty"]["value"] is empty
    if empty:
        assert observed["operands"]["actual"] is observed["operands"]["expected"] is None
        assert observed["capture"]["status"] == "incomplete"
    else:
        assert observed["results"]["not_equal"]["value"] is True
        assert observed["capture"]["status"] == "complete"
    assert session.evidence()["first_failure"]["original_error"]["type"] == "builtins.ValueError"


@pytest.mark.live
@pytest.mark.skipif(platform.system() != "Darwin" or platform.machine() != "arm64", reason="pinned native Time ABI")
def test_constructed_pinned_native_time_exact_alias_rollover_and_zero(tmp_path: Path) -> None:
    from tudatpy.astro.time_representation import Time as NativeTime
    from space_nav.research_native_epoch import audit

    assert qualified_clock()["binding_source_sha256"]
    start = 272_000 * 3600.0 + 500.0
    for ordinal, actual in enumerate((
        NativeTime(start), NativeTime(272_000, 500.0 + 2.0**-27),
        NativeTime(272_000, 3599.0), NativeTime(272_001, 0.0), NativeTime(0, -0.0),
        NativeTime(272_000, nextafter(1.0, -inf)),
    )):
        directory = tmp_path / str(ordinal)
        directory.mkdir()
        scheduled = actual.to_float()
        with CaptureSession(directory, {"invocation": "constructed-Time-only"}) as session:
            with session.bind_arc("constructed", incoming=[0.0.hex()] * 6 + [2000.0.hex()],
                                  origin=None, metadata={"start_epoch_tdb_s_hex": scheduled.hex(),
                                                         "end_epoch_tdb_s_hex": (scheduled + 1.0).hex()}):
                if ordinal in (1, 5):
                    with pytest.raises(ValueError, match="native boundary differs"):
                        propagation._exact_native_epoch_receipt(actual, scheduled)
                else:
                    propagation._exact_native_epoch_receipt(actual, scheduled)
        observed = record(directory)
        assert observed["capture"]["status"] == "complete"
        independently_audited = audit.audit_capture(observed, expected_identity=observed["identity"],
                                                   expected_scope=observed["scope"])
        assert independently_audited["artifact_valid"], independently_audited["errors"]
        assert independently_audited["exact_witness_valid"]
        assert independently_audited["epoch_gate_passed"] is (ordinal not in (1, 5))
        if ordinal == 5:
            assert observed["results"]["equal"]["value"] is False
            assert float.fromhex(observed["results"]["offset"]["hex"]) == 0.0
            assert independently_audited["witnesses"]["mathematical_actual_minus_expected_s"] == "-1/9007199254740992"
        assert observed["operands"]["actual"]["type"] == "tudatpy.kernel.astro.time_representation.Time"
        for snapshot in observed["operands"].values():
            assert snapshot["roundtrip"]["equal"]["value"] is True
            assert snapshot["roundtrip"]["zero_native_equal"]["value"] is True
        assert session.evidence()["checks"][0]["sha256"]


@pytest.mark.live
@pytest.mark.skipif(platform.system() != "Darwin" or platform.machine() != "arm64", reason="pinned native Time ABI")
def test_constructed_native_normalization_subtraction_and_projection_match_independent_oracle() -> None:
    from tudatpy.astro.time_representation import Time as NativeTime
    from space_nav.research_native_epoch import audit

    qualified_clock()

    def split(native: Any) -> Any:
        periods, seconds = native.__getstate__()
        return audit._Split(periods, audit._word(seconds.hex(), "constructed component"))

    for periods in (-1, 0, 272_000):
        for seconds in (-3600.0, -0.01, -2.0**-50, -0.0, 0.0, 0.01,
                        nextafter(3600.0, -inf), 3600.0, 3600.0 + 2.0**-40):
            native = NativeTime(periods, seconds)
            observed = split(native)
            expected = audit._normalize(periods, audit._word(seconds.hex(), "constructor"))
            assert (observed.periods, observed.seconds.word) == (expected.periods, expected.seconds.word)
            assert native.to_float().hex() == audit._projection(observed).word
    pairs = [((272_000, a), (272_000, b)) for a, b in (
        (0.01, 1.99), (1.99, 0.01), (1.0, nextafter(1.0, -inf)),
        (nextafter(1.0, -inf), 1.0), (0.0, -0.0), (-0.0, 0.0),
    )]
    pairs += [((272_001, 2.0**-50), (272_000, nextafter(3600.0, -inf))),
              ((272_000, nextafter(3600.0, -inf)), (272_001, 2.0**-50))]
    for left, right in pairs:
        native_left, native_right = NativeTime(*left), NativeTime(*right)
        native_difference = native_left - native_right
        observed = split(native_difference)
        expected = audit._difference(split(native_left), split(native_right))
        assert (observed.periods, observed.seconds.word) == (expected.periods, expected.seconds.word), (
            left, right, observed, expected)
        assert native_difference.to_float().hex() == audit._projection(observed).word


@pytest.mark.parametrize("kind", ["integer-equality", "offset", "projection-type"])
def test_original_typed_predicates_are_not_coerced_or_replaced(tmp_path: Path, kind: str) -> None:
    class Typed(Time):
        remaining = True

        def __eq__(self, other: object) -> Any:
            if kind == "integer-equality" and type(self).remaining:
                type(self).remaining = False
                return 1
            return super().__eq__(other)

        def __sub__(self, other: Time | float) -> Time:
            if kind == "offset" and type(self).remaining:
                type(self).remaining = False
                return type(self).from_fraction(Fraction(1), role="difference")
            return super().__sub__(other)

        def to_float(self) -> Any:
            if kind == "projection-type" and self.role == "actual" and type(self).remaining:
                type(self).remaining = False
                return 1_000_000_000
            return super().to_float()

    actual = Typed(1_000_000_000.0)
    with session_at(tmp_path):
        with pytest.raises(ValueError, match="native boundary differs"):
            propagation._exact_native_epoch_receipt(actual, 1_000_000_000.0)
    observed = record(tmp_path)
    assert observed["verdict"] == "refused" and observed["capture"]["status"] == "complete"
    expected = {"integer-equality": "equal_is_not_true", "offset": "offset_is_not_zero",
                "projection-type": "projected_not_float"}[kind]
    assert observed["predicates"][expected]["value"] is True
    if kind == "integer-equality":
        assert observed["results"]["equal"] == {"type": "builtins.int", "status": "value", "value": 1}
        assert set(observed["predicates"]) == {"equal_is_not_true"}
    if kind == "projection-type":
        assert observed["results"]["projected"]["type"] == "builtins.int"
        assert "projected_word_differs" not in observed["predicates"]


@pytest.mark.parametrize("stage", ["constructor", "inequality"])
def test_original_start_operation_errors_do_not_execute_later_original_stages(tmp_path: Path, stage: str) -> None:
    actual = Time(1_000_000_000.0)
    fault = RuntimeError("original start " + stage)
    Time.fault_stage, Time.fault = stage, fault
    with session_at(tmp_path):
        with pytest.raises(RuntimeError) as caught:
            propagation._exact_native_start_receipt([actual], 1_000_000_000.0, Time, "day-coast")
    assert caught.value is fault
    observed = record(tmp_path)
    assert observed["operation_stage"] == stage and observed["verdict"] == "operation-error"
    assert observed["stages"] == (["history"] if stage == "constructor" else ["history", "constructor"])
    assert observed["results"]["not_equal"] is None
    assert set(observed["predicates"]) == {"native_history_empty"}


@pytest.mark.parametrize("refused", [False, True])
def test_interrupting_writer_keeps_prior_original_refusal_authoritative(tmp_path: Path, refused: bool) -> None:
    cancellation = KeyboardInterrupt("publication cancelled")

    def writer(path: Path, raw: bytes) -> None:
        raise cancellation

    actual = Time.from_fraction(Fraction(1_000_000_000) + Fraction(1, 2**30)) if refused else Time(1_000_000_000.0)
    with session_at(tmp_path, writer=writer) as session:
        with pytest.raises(ValueError if refused else KeyboardInterrupt) as caught:
            propagation._exact_native_epoch_receipt(actual, 1_000_000_000.0)
    if not refused:
        assert caught.value is cancellation
    assert session.evidence()["status"] == "capture-incomplete"
    assert session.evidence()["capture_errors"][-1]["type"] == "builtins.KeyboardInterrupt"


def test_session_context_isolation_and_inherited_task_refusal(tmp_path: Path) -> None:
    import asyncio

    async def inherited() -> None:
        with pytest.raises(EpochCaptureError, match="another execution context"):
            propagation._exact_native_epoch_receipt(Time(1_000_000_000.0), 1_000_000_000.0)

    async def owner() -> None:
        with session_at(tmp_path) as session:
            await asyncio.create_task(inherited())
            propagation._exact_native_epoch_receipt(Time(1_000_000_000.0), 1_000_000_000.0)
        assert len(session.evidence()["checks"]) == 1

    asyncio.run(owner())
    assert len(list(tmp_path.glob("epoch-check-*.json"))) == 1


@pytest.mark.parametrize("identity", [{1: "silently stringified"}, {"invalid": float("inf")}, {"object": object()}])
def test_identity_accepts_only_data_json_without_coercion(tmp_path: Path, identity: Any) -> None:
    with pytest.raises(EpochCaptureError, match="finite JSON"):
        CaptureSession(tmp_path, identity, qualifier=clock)


def test_component_extraction_interrupt_after_original_pass_stops_session(tmp_path: Path) -> None:
    fault = KeyboardInterrupt("capture component extraction cancelled")

    class Interrupted(Time):
        def __getstate__(self) -> tuple[int, float]:
            raise fault

    with session_at(tmp_path) as session:
        with pytest.raises(KeyboardInterrupt) as caught:
            propagation._exact_native_epoch_receipt(Interrupted(1_000_000_000.0), 1_000_000_000.0)
        with pytest.raises(EpochCaptureError, match="already stopped"):
            propagation._exact_native_epoch_receipt(Time(1_000_000_000.0), 1_000_000_000.0)
    assert caught.value is fault
    report = session.evidence()
    assert report["status"] == "capture-incomplete" and report["first_failure"] is None
    assert report["capture_errors"][-1] == {
        "ordinal": 0, "stage": "capture", "type": "builtins.KeyboardInterrupt", "message": str(fault),
    }
    assert not list(tmp_path.glob("epoch-check-*.json"))


def test_failed_scope_admission_cannot_be_retried_inside_the_session(tmp_path: Path) -> None:
    with CaptureSession(tmp_path, {"test": "bad scope"}, qualifier=clock) as session:
        with pytest.raises(EpochCaptureError, match="both scheduled arc epochs"):
            with session.bind_arc("day-coast", incoming=[0.0.hex()] * 7, origin=None):
                pytest.fail("missing arc epochs admitted")
        with pytest.raises(EpochCaptureError, match="already stopped"):
            with session.bind_arc("day-coast", incoming=[0.0.hex()] * 7, origin=None,
                                  metadata={"start_epoch_tdb_s_hex": 0.0.hex(), "end_epoch_tdb_s_hex": 1.0.hex()}):
                pytest.fail("failed capture admission retried")
    assert session.evidence()["status"] == "capture-incomplete"

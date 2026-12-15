"""Manufactured observation protocol only; no optimizer or trajectory dispatch."""
from __future__ import annotations

from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

import _e29_solver_trace as module
from _e29_solver_trace import SolverTrace


def _returned(x: Any, fun: Any) -> Any:
    return SimpleNamespace(x=x, fun=fun, status=0, nfev=1, njev=1)


def test_trace_preserves_objects_settings_and_every_unfiltered_callback() -> None:
    trace = SolverTrace()
    x0 = np.array([.25, -.5])
    value = np.array([1., -2.])
    matrix = np.array([[1., 0.], [0., 2.]])
    bounds = (np.array([-1., -1.]), np.array([1., 1.]))
    calls: list[str] = []
    snapshots: list[dict[str, Any]] = []
    expected = _returned(x0, value)

    def fun(x: Any) -> Any:
        calls.append("fun")
        assert x is x0
        return value

    def jac(x: Any) -> Any:
        calls.append("jac")
        assert x is x0
        return matrix

    def callback(intermediate_result: Any) -> None:
        calls.append("callback")
        snapshots.append(dict(trace.record["events"][-1]))
        if intermediate_result.forward:
            calls.append("forwarded")

    def fake_solver(actual_fun: Any, actual_x0: Any, **settings: Any) -> Any:
        assert actual_x0 is x0 and settings["bounds"] is bounds and settings["max_nfev"] == 18
        assert sys.getprofile() is not None
        assert actual_fun(actual_x0) is value
        assert settings["jac"](actual_x0) is matrix
        for forward in (False, True):
            settings["callback"](intermediate_result=SimpleNamespace(x=x0, fun=value, forward=forward))
        return expected

    actual = trace.run(fun, x0, solver=fake_solver, jac=jac, callback=callback,
                       callback_will_forward=lambda row: row.forward, bounds=bounds, max_nfev=18)
    assert actual is expected
    assert calls == ["fun", "jac", "callback", "callback", "forwarded"]
    assert [row["kind"] for row in trace.record["events"]] == [
        "fun-return", "jac-return", "callback", "callback", "optimizer-return"]
    assert [row["forwarded"] for row in snapshots] == [False, True]
    assert trace.record["complete"] is trace.record["solver_returned"] is trace.record["solver_dispatched"] is True
    assert trace.record["first_error"] is trace.record["observer_error"] is trace.record["solver_error"] is None
    assert trace.record["events"][0]["x_hex"] == [.25.hex(), (-.5).hex()]
    value[:] = 99.
    matrix[:] = 99.
    x0[:] = 99.
    assert trace.record["events"][0]["fun_hex"] == [1..hex(), (-2.).hex()]
    assert trace.record["events"][1]["matrix_hex"] == [[1..hex(), 0..hex()], [0..hex(), 2..hex()]]
    assert [row["index"] for row in trace.record["events"]] == list(range(5))
    assert sys.getprofile() is None
    assert len(json.dumps(trace.record, allow_nan=False).encode()) < module.MAX_BYTES
    for name, pin in trace.record["source_sha256"].items():
        assert sha256(Path(name).read_bytes()).hexdigest() == pin


def test_profile_observes_original_tiny_trust_helpers_without_replacing_them() -> None:
    common = importlib.import_module("scipy.optimize._lsq.common")
    trf = importlib.import_module("scipy.optimize._lsq.trf")
    original_step, original_update = common.solve_lsq_trust_region, common.update_tr_radius
    codes = original_step.__code__, original_update.__code__
    trace = SolverTrace()

    def fake(fun: Any, x0: Any, **settings: Any) -> Any:
        step = original_step(1, 1, np.array([2.]), np.array([3.]), np.eye(1), .1, initial_alpha=0.)
        update = original_update(1., .1, 1., .4, False)
        assert step[0].shape == (1,) and update == (.1, .1)
        return _returned(x0, [0.])

    trace.run(lambda x: [0.], [0.], solver=fake, jac=lambda x: [[1.]])
    events = trace.record["events"]
    assert [row["kind"] for row in events] == ["trust-step", "trust-update", "optimizer-return"]
    step, update = events[:2]
    assert step["n"] == step["m"] == 1 and step["full_rank"] is True
    assert step["uf_hex"] == [2..hex()] and step["s_hex"] == [3..hex()] and step["suf_hex"] == [6..hex()]
    assert step["V_hex"] == [[1..hex()]] and step["Delta_hex"] == .1.hex()
    assert step["returned"]["n_iter"] > 0 and step["returned"]["alpha_hex"] is not None
    assert update["Delta_hex"] is None and update["Delta_source"] is None  # Tiny direct call has no TRF parent.
    assert update["local_Delta_hex"] == .1.hex()
    assert update["returned"] == {"Delta_new_hex": .1.hex(), "ratio_hex": .1.hex()}
    assert common.solve_lsq_trust_region is trf.solve_lsq_trust_region is original_step
    assert common.update_tr_radius is trf.update_tr_radius is original_update
    assert (original_step.__code__, original_update.__code__) == codes
    assert trace.record["complete"] is True and sys.getprofile() is None


def test_profile_copies_parent_original_radius_before_mutated_common_return() -> None:
    common = importlib.import_module("scipy.optimize._lsq.common")
    trf = importlib.import_module("scipy.optimize._lsq.trf")
    trace = SolverTrace()
    trace._sources()
    x = np.array([.5])
    parent = SimpleNamespace(f_code=trf.trf_bounds.__code__, f_locals={
        "Delta": 4., "nfev": 3, "iteration": 2, "x": x, "x_new": np.array([.6]),
        "d": np.array([.2]), "diag_h": np.array([.1]), "cost": 2., "cost_new": 1.9})
    frame = SimpleNamespace(f_code=common.update_tr_radius.__code__, f_back=parent,
                            f_locals={"Delta": .25, "actual_reduction": .1, "predicted_reduction": 1.,
                                      "step_norm": 1., "bound_hit": False})
    trace._profile(frame, "call", (.25, .1))
    assert trace.record["events"] == []
    trace._profile(frame, "return", (.25, .1))
    event = trace.record["events"][0]
    assert event["Delta_hex"] == 4..hex() and event["local_Delta_hex"] == .25.hex()
    assert event["Delta_source"] == "parent-trf"
    assert event["parent"]["nfev"] == 3 and event["parent"]["iteration"] == 2
    x[:] = 99.
    assert event["parent"]["x_hex"] == [.5.hex()]
    assert event["prediction_identity"] != "plain-jacobian"


@pytest.mark.parametrize("where", ["fun", "jac", "callback", "solver"])
def test_solver_exception_is_identical_and_profiler_always_restored(where: str) -> None:
    trace = SolverTrace()
    error = RuntimeError("manufactured "+where+" failure")

    def objective(x: Any) -> Any:
        if where == "fun":
            raise error
        return [0.]

    def jacobian(x: Any) -> Any:
        if where == "jac":
            raise error
        return [[1.]]

    def callback(intermediate_result: Any) -> None:
        if where == "callback":
            raise error

    def fake(fun: Any, x0: Any, **settings: Any) -> Any:
        fun(x0)
        settings["jac"](x0)
        settings["callback"](intermediate_result=SimpleNamespace(x=x0, fun=[0.]))
        raise error

    with pytest.raises(RuntimeError) as caught:
        trace.run(objective, [0.], solver=fake, jac=jacobian, callback=callback)
    assert caught.value is error and sys.getprofile() is None
    assert trace.record["first_error"] == trace.record["solver_error"] == str(type(error).__name__+": "+str(error))
    assert trace.record["complete"] is trace.record["solver_returned"] is False


def test_existing_profiler_is_refused_before_dispatch_and_left_unchanged() -> None:
    assert sys.getprofile() is None
    def prior(frame: Any, event: str, result: Any) -> None:
        pass

    trace = SolverTrace()
    sys.setprofile(prior)
    try:
        with pytest.raises(RuntimeError, match="existing profiler"):
            trace.run(lambda x: [0.], [0.], solver=lambda *args: pytest.fail("must not dispatch"),
                      jac=lambda x: [[1.]])
        assert sys.getprofile() is prior
        assert trace.record["solver_dispatched"] is False
    finally:
        sys.setprofile(None)


def test_event_overflow_stops_observing_without_extra_or_missing_solver_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, "MAX_EVENTS", 2)
    trace = SolverTrace()
    calls: list[int] = []
    expected = _returned([0.], [0.])

    def objective(x: Any) -> Any:
        calls.append(1)
        return [0.]

    def fake(fun: Any, x0: Any, **settings: Any) -> Any:
        for _ in range(4):
            assert fun(x0) == [0.]
        return expected

    assert trace.run(objective, [0.], solver=fake, jac=lambda x: [[1.]]) is expected
    assert len(calls) == 4 and len(trace.record["events"]) == 2
    assert trace.record["complete"] is False and trace.record["solver_returned"] is True
    assert "event ceiling" in trace.record["observer_error"] == trace.record["first_error"]
    assert sys.getprofile() is None


def test_byte_overflow_returns_unmodified_full_value_but_marks_incomplete(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, "MAX_BYTES", module._RESERVED_BYTES+2048)
    trace = SolverTrace()
    value = [1.]*2000
    expected = _returned([0.], [0.])

    def fake(fun: Any, x0: Any, **settings: Any) -> Any:
        assert fun(x0) is value and len(value) == 2000
        return expected

    assert trace.run(lambda x: value, [0.], solver=fake, jac=lambda x: [[1.]]) is expected
    assert trace.record["events"] == [] and trace.record["complete"] is False
    assert "byte ceiling" in trace.record["observer_error"]
    assert len(json.dumps(trace.record, allow_nan=False).encode()) < module.MAX_BYTES


def test_observer_copy_failure_does_not_replace_original_object_or_solver_error() -> None:
    trace = SolverTrace()
    error = ValueError("original solver failure after observation failed")

    class Unreadable:
        def __iter__(self) -> Any:
            raise RuntimeError("manufactured observation copy failure")

    value = Unreadable()

    def fake(fun: Any, x0: Any, **settings: Any) -> Any:
        assert fun(x0) is value
        raise error

    with pytest.raises(ValueError) as caught:
        trace.run(lambda x: value, [0.], solver=fake, jac=lambda x: [[1.]])
    assert caught.value is error
    assert "observation copy failure" in trace.record["first_error"]
    assert trace.record["solver_error"] == "ValueError: "+str(error)
    assert sys.getprofile() is None


def test_pinned_source_refusal_dispatches_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(module._PINS, "common.py", "0"*64)
    trace = SolverTrace()
    with pytest.raises(ValueError, match="pinned source"):
        trace.run(lambda x: pytest.fail("no objective call"), [0.], jac=lambda x: [[1.]],
                  solver=lambda *args: pytest.fail("no solver call"))
    assert trace.record["solver_dispatched"] is False and trace.record["complete"] is False
    assert trace.record["observer_error"] is not None and sys.getprofile() is None


def test_no_callback_is_added_and_trace_is_single_use() -> None:
    trace = SolverTrace()
    expected = _returned([0.], [0.])

    def fake(fun: Any, x0: Any, **settings: Any) -> Any:
        assert settings["callback"] is None
        assert fun(x0) == [0.] and settings["jac"](x0) == [[1.]]
        return expected

    assert trace.run(lambda x: [0.], [0.], solver=fake, jac=lambda x: [[1.]], callback=None) is expected
    original = json.dumps(trace.record, sort_keys=True)
    with pytest.raises(ValueError, match="single-use"):
        trace.run(lambda x: [0.], [0.], solver=fake, jac=lambda x: [[1.]])
    assert json.dumps(trace.record, sort_keys=True) == original and sys.getprofile() is None



def test_unicode_failure_text_is_bounded_after_json_escaping_without_masking_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, "MAX_BYTES", module._RESERVED_BYTES+2048)
    trace = SolverTrace()
    error = RuntimeError("\U0001f30c"*10000)

    def fake(fun: Any, x0: Any, **settings: Any) -> Any:
        raise error

    with pytest.raises(RuntimeError) as caught:
        trace.run(lambda x: [0.], [0.], solver=fake, jac=lambda x: [[1.]])
    assert caught.value is error and sys.getprofile() is None
    assert "diagnostic error text exceeds limit" in trace.record["first_error"]
    assert len(json.dumps(trace.record["first_error"], ensure_ascii=True).encode()) <= 4096
    assert len(json.dumps(trace.record, ensure_ascii=True, allow_nan=False).encode()) <= module.MAX_BYTES
    assert trace.record["complete"] is False and trace.record["solver_error"] == trace.record["first_error"]


def test_broken_exception_text_does_not_replace_original_solver_exception() -> None:
    trace = SolverTrace()

    class Unprintable(RuntimeError):
        def __str__(self) -> str:
            raise ValueError("manufactured exception formatting failure")

    error = Unprintable()

    def fake(fun: Any, x0: Any, **settings: Any) -> Any:
        raise error

    with pytest.raises(Unprintable) as caught:
        trace.run(lambda x: [0.], [0.], solver=fake, jac=lambda x: [[1.]])
    assert caught.value is error and sys.getprofile() is None
    assert trace.record["first_error"] == "Unprintable: [unprintable exception; ValueError]"
    assert trace.record["solver_error"] == trace.record["first_error"] and trace.record["complete"] is False
    assert len(json.dumps(trace.record, allow_nan=False).encode()) <= module.MAX_BYTES

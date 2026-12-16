from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
from fractions import Fraction
import json
import time
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as composer
from space_nav.errors import TrajectoryRefinementError
from space_nav.research_precision_profiles import (
    EXPLICIT_PROFILE_IDS, FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID, get_profile,
)
from test_research_fixed_origin import _translated
from test_research_report import _report


@dataclass(frozen=True, order=True)
class _Time:
    value: Fraction

    def __sub__(self, other: object) -> _Time:
        value = other.value if isinstance(other, _Time) else Fraction(other)
        return _Time(self.value-value)

    def to_float(self) -> float:
        return float(self.value)


def _trace(start: float, end: float, arc: str = "coast") -> dict[str, Any]:
    start_time, end_time = _Time(Fraction(start)), _Time(Fraction(end))
    times = [start_time]
    while times[-1].value < end_time.value:
        times.append(_Time(min(times[-1].value+Fraction(1,2), end_time.value)))
    native = SimpleNamespace(state_history_time_object=dict.fromkeys(times))
    coupled = SimpleNamespace(processing_settings=SimpleNamespace(results_save_frequency_in_steps=1))
    return composer._accepted_step_trace("artificial-steps", arc, native, coupled, start, end, 2700. if arc == "coast" else .9375)


def test_t3_uses_literal_t2_tolerances_with_half_steps_not_p3_alias() -> None:
    baseline = get_profile(FIXED_ORIGIN_PROFILE_IDS[2])
    profile = get_profile(STEP_REFINEMENT_PROFILE_ID)
    assert profile.origin_mode == baseline.origin_mode == "arc-start-constant-inertial"
    assert len(FIXED_ORIGIN_PROFILE_IDS) == 3
    for arc, prior in baseline.settings().items():
        expected = dict(prior)
        expected["initial_step_s"] /= 2
        expected["maximum_step_s"] /= 2
        assert profile.settings_for(arc) == expected
        assert profile.settings_for(arc) != get_profile(EXPLICIT_PROFILE_IDS[3]).settings_for(arc)
    settings = profile.settings()
    settings["coast"]["absolute_tolerances_si"][0] = 100.
    assert profile.settings_for("coast")["absolute_tolerances_si"] == [1e-6]*3+[1e-9]*3+[1e-12]


def test_accepted_intervals_subtract_native_time_before_float_labels() -> None:
    start = 1004169273.4122404
    times = [_Time(Fraction(start)), _Time(Fraction(start)+Fraction(1,100000000)), _Time(Fraction(start)+Fraction(1,4))]
    assert times[0].to_float() == times[1].to_float()
    native = SimpleNamespace(state_history_time_object=dict.fromkeys(times))
    coupled = SimpleNamespace(processing_settings=SimpleNamespace(results_save_frequency_in_steps=1))
    trace = composer._accepted_step_trace("artificial-steps", "coast", native, coupled, start, start+.25, 2700.)
    assert trace["intervals_s_hex"][0] == float(Fraction(1,100000000)).hex()
    assert trace["native_span_s_hex"] == (.25).hex()
    assert trace["native_start_error_s_hex"] == trace["native_final_error_s_hex"] == (0.).hex()


@pytest.mark.parametrize("fault", ["frequency", "empty", "one", "ceiling", "start", "final"])
def test_native_trace_refuses_missing_or_unsafe_diagnostics(fault: str) -> None:
    times = [_Time(Fraction(10)),_Time(Fraction(20))]
    frequency = 2 if fault == "frequency" else 1
    native = SimpleNamespace(state_history_time_object=dict.fromkeys(
        [] if fault == "empty" else times[:1] if fault == "one" else times))
    coupled = SimpleNamespace(processing_settings=SimpleNamespace(results_save_frequency_in_steps=frequency))
    with pytest.raises(TrajectoryRefinementError, match="accepted-steps"):
        composer._accepted_step_trace("artificial-steps", "coast", native, coupled,
            11. if fault == "start" else 10., 21. if fault == "final" else 20., 1. if fault == "ceiling" else 2700.)


def _step_result(monkeypatch: pytest.MonkeyPatch) -> Any:
    result,_,_ = _translated(monkeypatch)
    trace = {"schema":"ariadna-native-accepted-step-trace-v1", "arcs":[
        _trace(a.epoch_tdb_s,b.epoch_tdb_s,arc)
        for a,b,arc in zip(result.boundaries,result.boundaries[1:],("departure-burn","coast","arrival-burn"))
    ]}
    return replace(result,profile=STEP_REFINEMENT_PROFILE_ID,
        integrator_settings_json=json.dumps(get_profile(STEP_REFINEMENT_PROFILE_ID).settings()),
        accepted_step_trace_json=json.dumps(trace))


def test_t3_result_requires_trace_and_legacy_serialization_stays_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    result = _step_result(monkeypatch)
    assert len(json.loads(result.accepted_step_trace_json)["arcs"]) == 3
    with pytest.raises(ValueError,match="accepted_step_trace_json"):
        replace(result,accepted_step_trace_json=None)
    with pytest.raises(ValueError,match="only to step-refinement"):
        replace(result,profile=FIXED_ORIGIN_PROFILE_IDS[0])


@pytest.mark.parametrize("fault", ["schema", "count", "order", "frequency", "noncanonical", "zero", "ceiling", "extrema", "error", "epoch", "span"])
def test_t3_result_rejects_malformed_trace(monkeypatch: pytest.MonkeyPatch,fault: str) -> None:
    result = _step_result(monkeypatch)
    trace = json.loads(result.accepted_step_trace_json)
    first = trace["arcs"][0]
    if fault == "schema":
        trace["schema"] = "wrong"
    elif fault == "count":
        first["interval_count"] = True
    elif fault == "order":
        first["arc"] = "coast"
    elif fault == "frequency":
        first["save_frequency_in_steps"] = True
    elif fault == "noncanonical":
        first["intervals_s_hex"][0] = "0.5"
    elif fault == "zero":
        first["intervals_s_hex"][0] = (0.).hex()
    elif fault == "ceiling":
        first["intervals_s_hex"][0] = (1.).hex()
    elif fault == "extrema":
        first["maximum_interval_s_hex"] = (.25).hex()
    elif fault == "error":
        first["native_final_error_s_hex"] = (2e-6).hex()
    elif fault == "epoch":
        first["terminal_epoch_tdb_s_hex"] = first["initial_epoch_tdb_s_hex"]
    else:
        first["native_span_s_hex"] = (0.).hex()
    with pytest.raises(ValueError,match="trace|canonical"):
        replace(result,accepted_step_trace_json=json.dumps(trace))


@pytest.mark.parametrize("fault,trace_count", [("native",0),("coast-mass",1)])
def test_t3_partial_preserves_only_completed_step_traces(
    monkeypatch: pytest.MonkeyPatch,fault: str,trace_count: int,
) -> None:
    import test_research_fixed_origin as fixture
    boundaries = _report().nominal.boundaries
    traces = {arc:_trace(a.epoch_tdb_s,b.epoch_tdb_s,arc)
        for a,b,arc in zip(boundaries,boundaries[1:],("departure-burn","coast","arrival-burn"))}
    monkeypatch.setattr(fixture,"get_profile",lambda _:get_profile(STEP_REFINEMENT_PROFILE_ID))
    monkeypatch.setattr(composer,"_accepted_step_trace",lambda cid,arc,*args:deepcopy(traces[arc]))
    result,_,_ = fixture._translated(monkeypatch,fault)
    assert result.outcome == "aborted"
    assert len(json.loads(result.accepted_step_trace_json)["arcs"]) == trace_count
    assert not result.boundaries and not result.burns


def test_native_api_forwards_t3_trace_without_adding_it_to_legacy_rows(
    tmp_path: Any,monkeypatch: pytest.MonkeyPatch,
) -> None:
    from space_nav import research_sensitivity_native as native
    from test_research_precision_native import translated_case
    inputs,numerical,engineering,_ = translated_case(tmp_path,monkeypatch)
    api = native._dependencies()
    original = api.compose
    trace = {"schema":"ariadna-native-accepted-step-trace-v1", "arcs":[
        _trace(start,end,arc) for start,end,arc in (
            (100.,150.,"departure-burn"),(150.,1050.,"coast"),(1050.,1100.,"arrival-burn"))]}

    def compose(*args: Any,origin_mode: str,**kwargs: Any) -> Any:
        result = original(*args,**kwargs)
        result.origin_mode = origin_mode
        result.origin_ledger_json = json.dumps({"mode":origin_mode,"arcs":[]})
        result.accepted_step_trace_json = json.dumps(trace)
        return result

    api.compose = compose
    evaluate,_ = native.prepare_precision_trial(inputs,time.monotonic()+10,
        numerical_source_sha256=numerical,engineering_source_sha256=engineering,
        origin_mode="arc-start-constant-inertial")
    row = {"index":0,"profile":STEP_REFINEMENT_PROFILE_ID,
        "controls_hex":[float(v).hex() for v in (0,0,50,0,0,50)]}
    evaluate(row,time.monotonic()+10)
    assert row["accepted_step_trace"] == trace

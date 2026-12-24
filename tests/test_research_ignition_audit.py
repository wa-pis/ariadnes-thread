"""Independent analytic operands for E45 terminal, vector and custody checks."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from pathlib import Path

import pytest

from space_nav.research_e36.trial import CaseData
from space_nav.research_e37.inputs import read
from space_nav.research_native_epoch.ignition_audit import audit_endpoint, compare, metadata, seam
from space_nav.research_native_epoch.ignition_contract import PLAN_PATH, PROFILE_IDS
from test_research_checkpoint_contract import _digest, _encoded, _endpoint, _native, _scalar

REPO = Path(__file__).resolve().parents[1]


def endpoint_fixture(index: int, role: str = "T2", *, refused: bool = False) -> CaseData:
    """The independent last step is exactly +.5 s, including hour rollover."""
    import gzip
    import hashlib
    import json

    plan = json.loads(gzip.decompress((REPO/PLAN_PATH).read_bytes()))
    segment = plan["segments"][index]
    value = _endpoint(24 if segment["endpoint_kind"] == "final-same-hour-even" else 1, role, refused=refused)
    hour = segment["target_native"]["full_hours"]
    seconds = float.fromhex(segment["target_native"]["seconds_into_hour_hex"])
    previous_hour, previous_seconds = (hour-1, 3599.5) if seconds == 0 else (hour, seconds-.5)
    expected, before = _native(hour, seconds), _native(previous_hour, previous_seconds)
    actual = _native(hour, seconds+2**-41) if refused else deepcopy(expected)
    actual_seconds = float.fromhex(actual["seconds_into_period_hex"])
    projected = float(Fraction(hour*3600)+Fraction(actual_seconds))
    previous_word = float(Fraction(previous_hour*3600)+Fraction(previous_seconds)).hex()
    invocation = value["expected_identity"] | {"stage": "artificial-e45-no-native"}
    scope = value["expected_scope"] | {"arc": segment["name"], "arc_ordinal": index,
        "metadata": metadata(segment, PROFILE_IDS[0 if role == "T2" else 1])}
    epoch = value["expected_epoch_witness"]
    epoch.update(identity=invocation, scope=scope, ordinal=3*index+2,
                 scheduled=_scalar(float.fromhex(segment["end_epoch_tdb_s_hex"])))
    epoch["operands"].update(actual=actual, expected=expected)
    epoch["results"]["projected"] = _scalar(projected)
    capsule = value["record"]
    capsule.update(identity=invocation, scope=scope, ordinal=index)
    capsule["epoch_witness"].update(ordinal=epoch["ordinal"], path=f"epoch-check-{epoch['ordinal']:08d}.json",
                                     sha256=hashlib.sha256(_encoded(epoch)).hexdigest())
    labels = [segment["start_epoch_tdb_s_hex"], previous_word, projected.hex()]
    rows = capsule["saved"]["ordered_local_rows"]
    history = value["expected_history"]
    for row, sample, label in zip(rows, history, labels, strict=True):
        row["epoch_tdb_s_hex"], sample["epoch"] = label, label
    capsule["saved"]["ordered_local_rows_sha256"] = _digest(rows)
    capsule["saved"]["ordered_ssb_rows_sha256"] = _digest([
        {"epoch_tdb_s_hex": sample["epoch"], "vehicle": sample["vehicle"]} for sample in history])
    for name, native, word in (("predecessor", before, previous_word), ("terminal", actual, projected.hex())):
        capsule["saved"][name].update(native=native, projected=_scalar(float.fromhex(word)))
    capsule["replay"].update(scheduled=expected, clone_before=before, clone_after=expected,
                            saved_predecessor_after=before, saved_terminal_after=actual)
    if index == 0:
        from space_nav.research_native_epoch.ignition_contract import profile_settings

        for side in ("before", "after"):
            capsule["settings"][side]["constructor"]["settings"] = profile_settings(role, coast=False)
    value.update(segment=segment, expected_scope=scope, expected_identity=invocation)
    return value


@pytest.mark.parametrize("index", [0, 1, 24, 25, 99, 100, 4397])
@pytest.mark.parametrize("role", ["T2", "T3"])
def test_independent_half_second_terminal_oracle_across_full_plan(index: int, role: str) -> None:
    kwargs = endpoint_fixture(index, role)
    before = deepcopy(kwargs)
    result = audit_endpoint(**kwargs)
    assert result["artifact_valid"] and result["capture_complete"], result
    assert result["qualified_for_next_dispatch"] and result["epoch_gate_passed"]
    assert result["domain_valid"] and not result["direct_internal_observation"]
    assert kwargs == before


def test_original_refusal_remains_first_when_auxiliary_settings_are_tampered() -> None:
    value = endpoint_fixture(4397, refused=True)
    result = audit_endpoint(**value)
    assert result["artifact_valid"] and not result["epoch_gate_passed"], result
    original = value["expected_epoch_witness"]["original_error"]
    assert result["first_error"] == original and not result["qualified_for_next_dispatch"]
    value["record"]["settings"]["before"]["constructor"]["settings"]["minimum_step_s"] = 1.0
    result = audit_endpoint(**value)
    assert not result["artifact_valid"] and result["first_error"] == original


@pytest.mark.parametrize("damage", ["typed-index", "method", "scope", "settings", "row", "raw-epoch", "bridge", "unavailable"])
def test_saved_operand_tamper_and_unavailable_proofs_fail_closed(damage: str) -> None:
    value = endpoint_fixture(100)
    if damage == "typed-index":
        value["expected_scope"]["metadata"]["index"] = True
    elif damage == "method":
        value["expected_scope"]["metadata"]["method_id"] = "exact-hour-checkpoint-coast-v1"
    elif damage == "scope":
        value["expected_scope"]["arc"] = "day-coast"
    elif damage == "settings":
        value["record"]["settings"]["after"]["constructor"]["settings"]["maximum_step_s"] = 1.0
    elif damage == "row":
        value["expected_history"][-1]["vehicle"][0] = 4.0.hex()
    elif damage == "raw-epoch":
        value["expected_epoch_witness"]["results"]["equal"]["value"] = False
    elif damage == "bridge":
        value["bridge_qualification"]["qualified"] = False
    else:
        value["record"]["capture"] = {"status": "incomplete", "errors": [
            {"stage": "replay", "type": "builtins.RuntimeError", "message": "unavailable"}]}
        value["record"]["replay"] = None
    result = audit_endpoint(**value)
    assert not result["qualified_for_next_dispatch"]
    if damage == "unavailable":
        assert result["artifact_valid"] and not result["capture_complete"]


def test_signed_vector_seam_uses_exact_stored_operands_and_no_norm_only_join() -> None:
    a = [v.hex() for v in (2**40+3.0, -4.0, 0.0, 0.003, -0.004, 0.0, 1000.0)]
    b = [v.hex() for v in (float(2**40), 0.0, 0.0, 0.0, 0.0, 0.0, 1000.5)]
    result = seam(a, b)
    assert result["position_m"] == 5.0 and result["speed_m_s"] == .005 and result["mass_kg"] == .5
    delta = [float.fromhex(v) for v in result["signed_rL_minus_rR_vL_minus_vR_mass_kg_hex"]]
    assert delta == [3.0, -4.0, 0.0, .003, -.004, 0.0, -.5]
    assert not compare(a, b)["passed"]


@pytest.mark.parametrize("component,limit", [(0, 10.0), (3, .0001), (6, .000001)])
def test_original_inclusive_profile_gates(component: int, limit: float) -> None:
    import math

    base = [0.0.hex()]*7
    boundary = list(base)
    boundary[component] = limit.hex()
    assert compare(boundary, base)["passed"]
    boundary[component] = math.nextafter(limit, math.inf).hex()
    assert not compare(boundary, base)["passed"]


def test_original_trial_and_published_plan_are_data_only() -> None:
    from space_nav.research_native_epoch.ignition_contract import TRIAL_PATH, plan

    saved = read(REPO/TRIAL_PATH)
    assert len(plan(saved)["segments"]) == 4398
    assert saved["controls_hex"][1] == "0x1.d0ad2c80276eap-3"

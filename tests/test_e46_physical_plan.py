"""Independent artificial/static E46 hour plans and the shared physical engine.

No ephemerides, native runtime or retained scientific propagation are invoked.
"""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_native_epoch import ignition_contract as contract
from space_nav.research_native_epoch import ignition_flight as flight
from space_nav.research_native_epoch.ignition_budget import (
    IgnitionBudget, IgnitionBudgetError, TrialIgnitionBudget,
)
import test_research_ignition_flight as manufactured

REPO = Path(__file__).resolve().parents[1]


def saved_trial() -> dict[str, Any]:
    path = REPO/contract.TRIAL_PATH
    assert sha256(path.read_bytes()).hexdigest() == contract.TRIAL_SHA256
    return json.loads(path.read_bytes())


def changed_trial(*, cutoff: float | None = None, ignition: float | None = None) -> dict[str, Any]:
    trial = saved_trial()
    epochs = [float.fromhex(w) for w in trial["epochs"]]
    controls = [float.fromhex(w) for w in trial["controls_hex"]]
    if cutoff is not None:
        epochs[1] = cutoff
        controls[2] = cutoff-epochs[0]
    if ignition is not None:
        epochs[3] = ignition
        controls[5] = epochs[4]-ignition
    trial["epochs"] = [x.hex() for x in epochs]
    trial["controls_hex"] = [x.hex() for x in controls]
    trial["time_margins_s"] = [b-a for a, b in zip(epochs, epochs[1:], strict=False)]
    return trial


def rational_oracle(trial: dict[str, Any]) -> list[tuple[str, int, Fraction, Fraction, str]]:
    """Independent exact enumeration by sorted set of all interior hour cuts."""
    epochs = [Fraction(float.fromhex(w)) for w in trial["epochs"]]
    result = [("departure-burn", 0, epochs[0], epochs[1], "original-burn")]
    for name, slot, a, b in (("day-coast", 1, epochs[1], epochs[2]),
                              ("transit-coast", 3, epochs[2], epochs[3])):
        cuts = sorted({a, b} | {Fraction(k*3600) for k in range(a//3600, b//3600+2)
                               if a < k*3600 < b})
        for at, end in zip(cuts, cuts[1:], strict=False):
            kind = "exact-hour" if end % 3600 == 0 else "final-same-hour-even"
            result.append((name, slot, at, end, kind))
    return result


def test_saved_baseline_dynamic_topology_matches_frozen_rows_without_relabeling() -> None:
    trial = saved_trial()
    current, frozen = contract.trial_plan(trial), contract.plan(trial)
    assert current["segments"] == frozen["segments"]
    assert current["method_id"] == contract.CONTINUATION_METHOD_ID != frozen["method_id"]
    assert current["schema"] != frozen["schema"]
    assert current["execution_authority"] is current["physical_validation"] is current["target_closure"] is False
    with pytest.raises(contract.IgnitionContractError):
        contract.validate_plan(current)
    with pytest.raises(contract.IgnitionContractError):
        contract.validate_trial_plan(frozen)


@pytest.mark.parametrize("mode", ["cross-hour", "cutoff-exact-hour", "ignition-exact-hour", "same-hour-day"])
def test_dynamic_clock_corners_match_exact_independent_oracle(mode: str) -> None:
    trial = saved_trial()
    epochs = [float.fromhex(w) for w in trial["epochs"]]
    cutoff, ignition = epochs[1], epochs[3]
    if mode == "cross-hour":
        cutoff += 3600.0
        ignition -= 3600.0
    elif mode == "cutoff-exact-hour":
        cutoff = float((Fraction(cutoff)//3600+1)*3600)
    elif mode == "ignition-exact-hour":
        ignition = float((Fraction(ignition)//3600)*3600)
    else:
        cutoff = epochs[2]-100.0
    trial = changed_trial(cutoff=cutoff, ignition=ignition)
    recipe = contract.trial_plan(trial)
    rows = recipe["segments"]
    oracle = rational_oracle(trial)
    assert len(rows) == len(oracle)
    assert recipe["native_attempts_if_both_profiles_complete"] == 2*len(oracle)
    for index, (row, expected) in enumerate(zip(rows, oracle, strict=True)):
        name, slot, at, end, kind = expected
        assert row["index"] == index
        assert (row["logical_arc"], row["origin_slot"], Fraction(float.fromhex(row["start_epoch_tdb_s_hex"])),
                Fraction(float.fromhex(row["end_epoch_tdb_s_hex"])), row["endpoint_kind"]) == (name, slot, at, end, kind)
        native = row["target_native"]
        assert Fraction(native["full_hours"]*3600)+Fraction(float.fromhex(native["seconds_into_hour_hex"])) == end
        if kind == "final-same-hour-even":
            assert at//3600 == end//3600 and end % 3600 != 0
        if index:
            assert row["start_epoch_tdb_s_hex"] == rows[index-1]["end_epoch_tdb_s_hex"]
    assert all(float.fromhex(row["end_epoch_tdb_s_hex"]) > float.fromhex(row["start_epoch_tdb_s_hex"]) for row in rows)
    first_transit = next(i for i, row in enumerate(rows) if row["origin_slot"] == 3)
    if mode in ("cross-hour", "same-hour-day"):
        assert first_transit != 25


@pytest.mark.parametrize("angle", [-math.pi, -3.0, -0.0, 0.0, math.nextafter(math.pi, -math.inf)])
def test_existing_canonical_signed_azimuth_chart_is_preserved(angle: float) -> None:
    trial = saved_trial()
    trial["controls_hex"][0] = trial["controls_hex"][3] = angle.hex()
    recipe = contract.trial_plan(trial)
    assert recipe["trial"]["controls_hex"][0] == angle.hex()


@pytest.mark.parametrize("angle", [math.pi, math.nextafter(-math.pi, -math.inf), math.tau])
def test_noncanonical_wrapped_azimuth_is_not_silently_normalized(angle: float) -> None:
    trial = saved_trial()
    trial["controls_hex"][0] = angle.hex()
    with pytest.raises(contract.IgnitionContractError, match="angle domain"):
        contract.trial_plan(trial)


@pytest.mark.parametrize("change", ["fixed-date", "field", "typed-margin", "nonfinite", "margin", "epoch-word", "zero-duration"])
def test_trial_refuses_changed_mission_and_inconsistent_words(change: str) -> None:
    trial = saved_trial()
    if change == "fixed-date":
        trial["epochs"][0] = math.nextafter(float.fromhex(trial["epochs"][0]), math.inf).hex()
    elif change == "field":
        trial["unexpected"] = True
    elif change == "typed-margin":
        trial["time_margins_s"][0] = True
    elif change == "nonfinite":
        trial["analytic_reserve_kg"] = float("nan")
    elif change == "margin":
        trial["time_margins_s"][1] += 1.0
    elif change == "epoch-word":
        trial["epochs"][2] = "0x1.0p+99"
    else:
        trial["controls_hex"][2] = 0.0.hex()
    with pytest.raises(contract.IgnitionContractError):
        contract.trial_plan(trial)


def test_static_domain_for_authenticated_saved_accepted_and_partial_probe_inputs() -> None:
    """Bind individual retained words to the immutable original retention map."""
    retention_path = REPO/contract.RETENTION_PATH
    assert sha256(retention_path.read_bytes()).hexdigest() == contract.RETENTION_SHA256
    retention = json.loads(retention_path.read_bytes())
    for case in (30, 31, 32, 33, 34, 35, 36, 37, 38, 39):
        name = f"campaign/observations/case-{case:08d}/pair/trial.json"
        path = retention_path.parent/name
        assert sha256(path.read_bytes()).hexdigest() == retention["digests"][name]
        trial = json.loads(path.read_bytes())
        recipe = contract.trial_plan(trial)
        assert contract.validate_trial_plan(recipe) == recipe
        assert recipe["segments"][-1]["end_epoch_tdb_s_hex"] == trial["epochs"][3]


def test_new_budget_keeps_private_plan_copy_and_old_budget_refuses_dynamic_authority() -> None:
    recipe = contract.trial_plan(saved_trial())
    with pytest.raises(ValueError):
        IgnitionBudget("d0004-t0001", plan=recipe, profile="T2")
    budget = TrialIgnitionBudget("d0004-t0001", plan=recipe, profile="T2")
    first = deepcopy(recipe["segments"][0])
    budget.begin_control()
    budget.prepare_segment(first)
    recipe["segments"][0]["origin_slot"] = False
    budget.begin_arc(first_in_evaluation=True)
    budget.accept_segment(first)
    assert budget.accepted_segments == budget.native_arc_propagations == 1
    with pytest.raises(IgnitionBudgetError):
        budget.begin_control()
    assert budget.as_record()["stopped"] is True


@pytest.mark.parametrize("profile", contract.PROFILE_IDS)
def test_dynamic_full_controller_uses_actual_origin_transition_and_original_carry(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, profile: str,
) -> None:
    artificial = manufactured.ArtificialFlight(monkeypatch)
    cutoff = float.fromhex(saved_trial()["epochs"][1])+3600.0
    trial = changed_trial(cutoff=cutoff)
    recipe = contract.trial_plan(trial)
    row = flight.evaluate_trial(artificial.setup, trial, profile, tmp_path, artificial.save,
                                endpoint_check=artificial.endpoint)
    assert row["status"] == "complete" and row["error"] is None
    assert row["attempted_arcs"] == row["budget"]["accepted_segments"] == len(recipe["segments"])
    first_transit = next(i for i, s in enumerate(recipe["segments"]) if s["origin_slot"] == 3)
    assert first_transit == 24
    assert [i for i, s in enumerate(artificial.raw) if s["origin_action"] == "install"] == [1, first_transit]
    for index, arc in enumerate(artificial.raw):
        assert arc["segment"] == recipe["segments"][index]
        if index:
            assert arc["entry"] == artificial.raw[index-1]["end"]
            assert arc["end"][-1] == artificial.raw[0]["end"][-1]
        if index not in (0, 1, first_transit):
            assert arc["local_entry_si_hex"] == artificial.raw[index-1]["local_end_si_hex"]
    transition = artificial.raw[first_transit]
    assert transition["local_entry_si_hex"][:3] == [0.0.hex()]*3
    assert transition["local_entry_si_hex"][3:] == artificial.raw[first_transit-1]["end"][3:]


def test_dynamic_first_native_failure_is_not_retried_or_replaced(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    artificial = manufactured.ArtificialFlight(monkeypatch, fault="alias-end", fault_at=24)
    trial = changed_trial(cutoff=float.fromhex(saved_trial()["epochs"][1])+3600.0)
    row = flight.evaluate_trial(artificial.setup, trial, contract.PROFILE_IDS[0], tmp_path,
                                artificial.save, endpoint_check=artificial.endpoint)
    assert row["status"] == "blocked" and "scheduled constructor" in row["error"]["message"]
    assert row["attempted_arcs"] == 25 and row["budget"]["accepted_segments"] == 24
    assert row["budget"]["stopped"] is True
    assert artificial.raw[-1]["end"] is None

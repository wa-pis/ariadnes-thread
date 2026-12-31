"""Independent boundary, scaling and corrupted-return checks for joint-open E47."""
from copy import deepcopy
from fractions import Fraction
import math
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav.research_e47 import optimization as o
from test_e47_optimization import domain, model, row
from test_e47_pareto import scalar_gains, tradeoff


@pytest.mark.parametrize("difference", [0.0, 2.0**-30])
def test_parallel_and_nearly_parallel_rank_one_responses(difference: float) -> None:
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][0], matrix[3][0] = -4.0, -4.0 - difference
    proposal = o.solve(model(matrix), row((20.0, 0, 0, 20.0, 0, 0)), domain(), 1.0)
    assert proposal["admitted"], proposal
    x = Fraction(float.fromhex(proposal["offset_hex"][0]))
    assert Fraction(999, 1000) <= x <= 1
    assert all(value > 3.99 for value in proposal["fine_reductions"])


def test_opposing_rank_one_responses_cannot_buy_joint_progress() -> None:
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][0], matrix[3][0] = -1.0, 1.0
    value, baseline = model(matrix, noise=(0.1, 0.1)), row((20.0, 0, 0, 20.0, 0, 0))
    proposal = o.solve(value, baseline, domain(), 1.0)
    # Five-noise caps require x>=.5 AND x<=-.5. A numerical refusal cannot
    # be promoted into a physical impossibility certificate.
    assert not proposal["admitted"] and not proposal["certificate"]["passed"]
    assert proposal["classification"] == "numerical-error"
    assert proposal["action"] == "stop" and proposal["radius"] == 1.0
    assert o.audit_prediction(value, baseline, proposal, domain()) == proposal


@pytest.fixture(scope="module")
def replay_case() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    value, baseline = tradeoff(position=100.0)
    proposal = o.solve(value, baseline, domain(), 1.0)
    assert proposal["admitted"]
    return value, baseline, proposal


@pytest.mark.parametrize("field", ["stage-order", "stage-cap", "dual", "raw-counter",
                                   "raw-gradient", "beta", "endpoint", "gap", "aggregate", "acceptance",
                                   "attempt-guard", "attempt-counter", "attempt-proof", "extra-attempt"])
def test_cold_replay_rejects_rewritten_selection_or_acceptance(
        replay_case: tuple[dict[str, Any], dict[str, Any], dict[str, Any]], field: str) -> None:
    value, baseline, original = replay_case
    changed = deepcopy(original)
    stages = changed["selection"]["stages"]
    if field == "stage-order":
        stages[0], stages[1] = stages[1], stages[0]
    elif field == "stage-cap":
        stages[0]["problem"]["cones"][0]["cap"] = ["1000000", "1"]
    elif field == "dual":
        stages[0]["candidate_proofs"][0]["dual_multipliers"][0] = ["-1", "1"]
    elif field == "raw-counter":
        stages[0]["solver_returns"][0]["nit"] = True
    elif field == "raw-gradient":
        stages[0]["solver_returns"][0]["raw_jac_hex"][-1] = (123.0).hex()
    elif field == "beta":
        changed["selection"]["compromise"]["derived_velocity_gain_floor"] = ["1000000", "1"]
    elif field == "endpoint":
        changed["selection"]["endpoints"][0]["gain"] = ["1", "1"]
    elif field == "gap":
        stages[0]["certificate"]["gap_fraction"] = ["0", "1"]
    elif field == "aggregate":
        changed["solver_returns"] = []
    elif field == "attempt-guard":
        stages[0]["attempts"][0]["solver_returns"][0]["interior_hex"][0] = (0.25).hex()
    elif field == "attempt-counter":
        stages[0]["attempts"][0]["solver_returns"][0]["nfev"] = True
    elif field == "attempt-proof":
        stages[0]["attempts"][0]["candidate_proofs"][0]["certificate"]["passed"] = False
    elif field == "extra-attempt":
        stages[0]["attempts"].append(deepcopy(stages[0]["attempts"][0]))
    else:
        changed["uncertainty_screen"]["formal_physical_bound"] = True
    with pytest.raises(ValueError):
        o.audit_prediction(value, baseline, changed, domain())


def test_zero_response_stops_before_an_optimizer_without_claiming_infeasibility(
        monkeypatch: pytest.MonkeyPatch) -> None:
    import scipy.optimize

    monkeypatch.setattr(scipy.optimize, "minimize", lambda *a, **k: pytest.fail("optimizer called"))
    value, baseline = model([[0.0] * 7 for _ in range(6)]), row((20.0, 0, 0, 20.0, 0, 0))
    proposal = o.solve(value, baseline, domain(), 1.0)
    assert not proposal["admitted"] and proposal["solver_returns"] == []
    assert proposal["reason"] == "unresolved-attainable-gain-scale"
    assert proposal["classification"] == "numerical-error"


@pytest.mark.parametrize("position_scale,speed_scale", [(1 / 32, 1 / 4), (32.0, 16.0)])
def test_attainable_gain_normalization_survives_independent_block_scaling(
        position_scale: float, speed_scale: float) -> None:
    value, _ = tradeoff(position=100.0)
    for level in ("fine", "coarse"):
        for i in range(6):
            factor = position_scale if i < 3 else speed_scale
            value[level][i] = [factor * v for v in value[level][i]]
    baseline = row((100.0 * position_scale, 0, 0, 20.0 * speed_scale, 0, 0))
    proposal = o.solve(value, baseline, domain(), 1.0)
    assert proposal["admitted"], proposal
    gains = scalar_gains(proposal)
    assert min(gains) > Fraction(19, 10) and sum(gains) <= 4


def test_equivalent_controls_have_reproducible_receipts_and_certified_gains() -> None:
    value, baseline = tradeoff(position=100.0)
    for level in ("fine", "coarse"):
        for i in range(6):
            value[level][i][6] = value[level][i][1]
    first = o.solve(value, baseline, domain(), 1.0)
    second = o.solve(value, baseline, domain(), 1.0)
    assert first["admitted"] and first == second
    z = tuple(Fraction(float.fromhex(word)) for word in first["offset_hex"])
    assert min(4 * z[0] + 2 * (z[1] + z[6]), -4 * z[0] + 2 * (z[1] + z[6])) > Fraction(39, 10)


@pytest.mark.parametrize("fault", ["nonfinite", "short-point", "false-success"])
def test_raw_solver_faults_are_retained_before_refusal(
        monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    import scipy.optimize

    coordinates = [0.0] * (7 if fault == "short-point" else 8)
    if fault == "nonfinite":
        coordinates[0] = math.nan
    monkeypatch.setattr(scipy.optimize, "minimize", lambda *a, **k: SimpleNamespace(
        x=coordinates, jac=[0.0] * 7 + [-1.0], fun=0.0,
        status=0, success=True, message="manufactured false success", nit=1, nfev=1, njev=1))
    value, baseline = tradeoff(position=100.0)
    retained: list[dict[str, Any]] = []
    proposal = o.solve(value, baseline, domain(), 1.0, record_return=retained.append)
    assert retained == proposal["solver_returns"] and retained[0]["success"]
    assert not proposal["admitted"] and proposal["classification"] == "numerical-error"
    assert not proposal["certificate"]["passed"]
    assert o.audit_prediction(value, baseline, proposal, domain()) == proposal

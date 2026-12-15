"""Manufactured seven-control qualification: no archives, SPICE or real forces."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import math
from types import SimpleNamespace
from typing import Any

import pytest
from space_nav import research_orbit_closure as closure
from space_nav import research_orbit_goal as orbit
from test_research_native_closure import bundle as native_bundle, Toy


def bundle(*, zero: bool = False) -> dict[str, Any]:
    data = native_bundle(zero=zero)
    goal = orbit.OrbitGoal(10000., (-1000., 0., 0., 0., -math.sqrt(1000.), 0.),
                           1000., 0., 0., 0., 0., 1e6)
    data.update(schema="ariadna-e29-input-v1", method=orbit.METHOD, goal=goal.to_record())
    data["provenance"]["data_profile"] = "synthetic-qualification"
    return data


def fit(x: Any, residual: Any, *, nfev: int, njev: int, status: int = 0, **changes: Any) -> SimpleNamespace:
    fields = {"x": list(x), "fun": list(residual), "grad": [0.]*7, "active_mask": [0]*7,
              "cost": sum(v*v for v in residual)/2, "optimality": 0., "status": status,
              "success": status > 0, "message": "manufactured bounded return", "nfev": nfev, "njev": njev}
    return SimpleNamespace(**(fields | changes))


def one_batch(fun: Any, x: Any, **settings: Any) -> SimpleNamespace:
    residual = fun(x)
    settings["jac"](x)
    return fit(x, residual, nfev=1, njev=1)


def test_actual_pinned_six_by_seven_trf_and_independent_native_rows() -> None:
    data = bundle()
    original = deepcopy(data)
    toy = Toy(data)
    result = closure.solve(data, factory=toy, deadline_s=closure.time.monotonic()+120)
    assert result["status"] == "completed", result["first_error"]
    assert result["solver_calls"] == 1 and result["objective_requests"] <= 18
    assert len(result["jacobians"]) >= 2
    selected = result["observations"][result["selected_row_id"]]
    actual_closure = math.hypot(*selected["residual_si"][:3]) <= 1000 and math.hypot(*selected["residual_si"][3:]) <= .01
    assert result["nominal_closure"] is actual_closure
    assert result["closure_candidate"] is bool(actual_closure and result["tighter_closure"] and result["numerical_agreement"])
    # Finite-budget success/target closure are distinct: a full-rank affine
    # response with a nonlinear orbit goal does not guarantee18-step closure.
    assert result["qualification_only"] and not result["scientific_acceptance"]
    assert all(len(row["parameters_hex"]) == 6 for row in result["rows"])
    assert all(len(obs["parameters_hex"]) == 7 for obs in result["observations"])
    assert all(obs["phase_hex"] == result["observations"][result["selected_row_id"]]["phase_hex"]
               for obs in result["observations"] if obs["role"] in ("returned-repeat", "returned-tighter"))
    assert data == original


def test_exact_new_secants_analytic_column_and_separate_seed_call() -> None:
    data = bundle()
    result = closure.solve(data, factory=Toy(data), deadline_s=120., clock=lambda: 0., solver=one_batch)
    assert result["status"] == "completed", result["first_error"]
    assert [row["role"] for row in result["rows"][:2]] == ["seed-first", "objective"]
    assert result["native_evaluations"] == 16
    batch = result["jacobians"][0]
    for axis in range(6):
        plus, minus = [result["observations"][i] for i in batch["probe_ids"][2*axis:2*axis+2]]
        span = Fraction(plus["parameters"][axis])-Fraction(minus["parameters"][axis])
        assert [row[axis] for row in batch["matrix"]] == [float((Fraction(a)-Fraction(b))/span)
            for a,b in zip(plus["scaled_residual"], minus["scaled_residual"])]
    center = result["observations"][batch["center_id"]]
    assert [row[-1] for row in batch["matrix"]] == [-d/s for d,s in zip(center["derivative_si_per_rad"], orbit.SCALES)]
    assert result["progress"]["joint_progress_passed"] is False


def test_complete_239_by_717_volume_with_all_confirmation_reserves() -> None:
    data = bundle(zero=True)
    def full(fun: Any, x: Any, **settings: Any) -> SimpleNamespace:
        for _ in range(18):
            residual = fun(x)
            settings["jac"](x)
        return fit(x, residual, nfev=18, njev=18)
    result = closure.solve(data, factory=Toy(data), solver=full, deadline_s=1320., clock=lambda: 0.)
    assert result["status"] == "completed", result["first_error"]
    assert result["native_evaluations"] == 239
    assert result["attempted_arcs"] == result["completed_arcs"] == 717
    assert len(result["jacobians"]) == 18
    assert result["verification"]["center_last_id"] is not None
    assert result["verification"]["returned_tighter_id"] is not None
    assert result["progress"]["command_progress_passed"] is False


@pytest.mark.parametrize("failure", ["native", "seed", "settings", "mass", "plan", "repeat", "final"])
def test_native_failures_preserved_without_retry(failure: str) -> None:
    data = bundle()
    toy = Toy(data, failure=failure)
    result = closure.solve(data, factory=toy, solver=one_batch, deadline_s=1320., clock=lambda: 0.)
    assert result["status"] == "partial-failed" and result["first_error"]
    assert not result["closure_candidate"]
    assert toy.roles.count("returned-repeat") <= 1
    assert all(value <= 239 for value in [result["native_evaluations"]])


@pytest.mark.parametrize("mutation", ["goal", "method", "schema", "profile", "zero-parity", "mass-floor"])
def test_invalid_bundle_refuses_before_initializer_or_native(mutation: str) -> None:
    data = bundle()
    if mutation in ("method", "schema"):
        data[mutation] = "unknown"
    elif mutation == "goal":
        data["goal"]["eccentricity"] = True
    elif mutation == "profile":
        data["provenance"]["data_profile"] = "unverified"
    elif mutation == "mass-floor":
        data["seed"]["boundary_masses_kg"][-1] = data["inputs"]["dry_mass_kg"]
    else:
        data["goal"]["body_state_si"][0] += 1.
    result = closure.solve(data, solver=one_batch, deadline_s=1320., clock=lambda: 0.)
    assert result["status"] == "preflight-refused" and result["first_error"]
    assert result["native_evaluations"] == 0 and not result["initializer"]


def test_original_clock_does_not_restart_after_archive_admission() -> None:
    data = bundle()
    data["provenance"].update(campaign_start_s=0., preparation_deadline_s=120.)
    result = closure.solve(data, factory=Toy(data), solver=one_batch, deadline_s=1320., clock=lambda: 120.)
    assert result["status"] == "preflight-refused" and "deadline" in result["first_error"]
    assert result["started_monotonic_s"] == 0. and result["preparation_deadline_s"] == 120.
    assert result["native_evaluations"] == 0


@pytest.mark.parametrize("bad", ["x", "grad", "fun", "nfev", "njev", "status", "probe"])
def test_fabricated_optimizer_result_is_not_selected(bad: str) -> None:
    data = bundle()
    def wrong(fun: Any, x: Any, **settings: Any) -> SimpleNamespace:
        residual = fun(x)
        settings["jac"](x)
        result = fit(x, residual, nfev=1, njev=1)
        if bad in ("x", "grad", "fun"):
            setattr(result, bad, [0.])
        elif bad == "probe":
            result.x = list(x)
            result.x[0] += 2**-10
        else:
            setattr(result, bad, 20)
        return result
    result = closure.solve(data, factory=Toy(data), solver=wrong, deadline_s=1320., clock=lambda: 0.)
    assert result["status"] == "partial-failed" and result["first_error"]
    assert result["selected_row_id"] is None


def test_phase_only_retargeting_does_not_earn_command_progress() -> None:
    base = {"source_row_id": 0, "scaled_residual": [2.]*6, "residual_si": [2.]*6}
    trial = {"source_row_id": 1, "scaled_residual": [1.]*6, "residual_si": [1.]*6}
    result = closure._track([base,base], [trial,trial], [[0.]*6 for _ in range(6)], [Fraction()]*6)
    assert not result["progress_passed"]
    assert all(c["quality_ratio"] is None for c in result["comparisons"])


def test_rank_zero_deficiency_and_control_scale_validation() -> None:
    report = closure.svd_report([[0.]*7 for _ in range(6)], [0.]*6, closure.SETTINGS["x_scale"])
    assert report["numerical_rank"] == 0 and report["condition_number"] is None
    with pytest.raises(ValueError, match="positive control scales"):
        closure.svd_report([[0.]*7 for _ in range(6)], [0.]*6, [0.]*7)


def test_cold_import_does_not_import_native_or_scipy(tmp_path: Any) -> None:
    import subprocess
    import sys
    script = "import sys; import space_nav.research_orbit_closure; assert not any(n in sys.modules for n in ('tudatpy','spiceypy','scipy','numpy'))"
    completed = subprocess.run([sys.executable,"-c",script], capture_output=True, text=True, timeout=30)
    assert completed.returncode == 0, completed.stderr

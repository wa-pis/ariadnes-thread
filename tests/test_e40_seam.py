"""Saved-domain and independently manufactured response checks for E40."""

from copy import deepcopy
import math
from pathlib import Path
import subprocess
import sys

import pytest

from test_historical_ci_admission import (
    artificial_e40_command,
    cold_saved_result,
    portable_e40_inputs,
    recorded_runtime,
)

from space_nav.research_e36.trial import decode, words
from space_nav.research_e31.tnw_refusal_contract import runtime_id
from space_nav.research_e37.inputs import read
from space_nav.research_e40.__main__ import repeat_ok
from space_nav.research_e40.anchor import PROFILE_GATES, seam
from space_nav.research_e40.branch import Trial, make_trial, right_plan
from space_nav.research_e40.response import (
    Probe,
    diagnostics,
    plan,
    proposal,
    step_result,
)

REPO = Path(__file__).resolve().parents[1]


def test_cold_saved_domain_and_unqualified_run(tmp_path: Path) -> None:
    command = [sys.executable, "-IB", "-m", "space_nav.research_e40"]
    result = tmp_path / "saved.json"
    process = subprocess.run(
        [*command, "saved", str(result), str(REPO)], check=False, capture_output=True
    )
    data = cold_saved_result(process, result, REPO, "E40-output")
    t2 = data["anchor"]["states"]["T2"]["residual"]
    assert t2["position_m"] == pytest.approx(17106240981.91845, abs=1e-5, rel=0)
    assert t2["speed_m_s"] == pytest.approx(1514.2306006934, abs=1e-10, rel=0)
    assert t2["mass_kg"] < 2e-10
    assert len(data["trials"]) == 29 and data["anchor"]["science_dispatches"] == 0
    assert tuple(
        math.copysign(1, x)
        for x in decode(t2["signed_rL_minus_rR_vL_minus_vR_mass_kg_hex"], 7)
    ) == (1, 1, 1, -1, 1, -1, -1)
    output = tmp_path / "unauthorized"
    refused = subprocess.run(
        [*command, "run", str(output), str(REPO)], check=False, capture_output=True
    )
    assert (
        refused.returncode == 2
        and b"explicit qualified receipt" in refused.stderr
        and not output.exists()
    )


def test_duration_changes_actual_epoch_and_carried_mass() -> None:
    anchor, base, trials = portable_e40_inputs(REPO)
    reference = trials[0]
    dep = trials[1 + 2 * 4]
    arr = trials[1 + 5 * 4]
    assert dep.epochs[1] == reference.epochs[1] + 2.5
    assert arr.epochs[3] == reference.epochs[3] - 2.5
    m = float.fromhex(anchor["states"]["T2"]["left_state_hex"][-1])
    q = float.fromhex(base["mass_rate"])

    def cutoff(trial: Trial, m_left: float) -> float:
        sample = {
            "epoch": trial.epochs[3].hex(),
            "vehicle": words((0.0,) * 6 + (m_left,)),
        }
        return float.fromhex(right_plan(trial, base, sample)["cutoff"][-1])

    left_reference = cutoff(reference, m)
    assert cutoff(dep, m - q * 2.5) == pytest.approx(
        left_reference - q * 2.5, rel=0, abs=3e-13
    )
    assert cutoff(arr, m) == pytest.approx(left_reference - q * 2.5, rel=0, abs=3e-13)
    with pytest.raises(ValueError, match="epoch"):
        right_plan(arr, base, {"epoch": reference.epochs[3].hex()})
    minus_az = trials[1 + 3 * 4 + 1]
    assert math.pi - 0.01 < minus_az.controls[3] < math.pi
    assert (
        make_trial(Probe("fuel", (0.0, 0.0, 10000.0, 0.0, 0.0, 0.0, 0.0)), anchor, base)
        is None
    )


def manufactured(
    *, rank_five: bool = False, nonlinear: bool = False
) -> tuple[dict, list[dict]]:
    """Construct exact simple scale/columns from physical operands, not a stored Jacobian."""
    r0 = (20.0, 30.0, -40.0, 4.0, -3.0, 2.0)
    rows = []
    for p in plan():
        z = p.offset
        scaled = tuple(
            r + 100 * z[i] + (50 * z[6] if i in (0, 3) else 0)
            if not (rank_five and i == 5)
            else r
            for i, r in enumerate(r0)
        )
        if nonlinear:
            scaled = (scaled[0] + 4000 * z[0] ** 3, *scaled[1:])
        x = words(
            tuple(v * PROFILE_GATES[i // 3] for i, v in enumerate(scaled)) + (1000.0,)
        )
        y = words((0.0,) * 6 + (1000.0,))
        rows.append(
            {
                "left_state_hex": x,
                "right_state_hex": y,
                "status": "complete",
                "eligible": True,
                "cutoff_reserve_kg": 100.0,
                "residual": seam(x, y),
            }
        )
    zero = {"position_m": 1e-10, "speed_m_s": 1e-14}
    return {
        "states": {"T2": rows[0]},
        "left_profile_spread": zero,
        "right_profile_spread": zero,
    }, rows


def test_response_recovers_two_blocks_and_requires_actual_progress() -> None:
    anchor, rows = manufactured()
    model = diagnostics(anchor, rows)
    assert model["admitted"] and model["effective_rank"] == 6
    assert model["fine"][0] == pytest.approx([100, 0, 0, 0, 0, 0, 50])
    assert model["coarse"][3] == pytest.approx([0, 0, 0, 100, 0, 0, 50])
    assert model["singular_values"] == pytest.approx(
        [math.sqrt(15000), 100, 100, 100, 100, 100]
    )
    z = proposal(rows, model)
    assert z["admitted"] and max(abs(x) for x in decode(z["offset_hex"], 7)) < 1
    assert repeat_ok(anchor, rows[0])
    x = words((0.0,) * 6 + (1000.0,))
    good = rows[0] | {"residual": seam(x, x)}
    assert step_result(rows[0], good, model, z)["confirmed"]
    no_velocity_benefit = words((0.0, 0.0, 0.0, 0.0004, -0.0003, 0.0002, 1000.0))
    bad = rows[0] | {"residual": seam(no_velocity_benefit, x)}
    assert not step_result(rows[0], bad, model, z)["confirmed"]
    assert not step_result(rows[0], good | {"eligible": False}, model, z)["confirmed"]


@pytest.mark.parametrize("reason", ["rank", "noise", "nonlinear"])
def test_unresolved_response_never_proposes_a_physical_step(reason: str) -> None:
    anchor, rows = manufactured(
        rank_five=reason == "rank", nonlinear=reason == "nonlinear"
    )
    anchor = deepcopy(anchor)
    if reason == "noise":
        anchor["left_profile_spread"]["position_m"] = 1000.0
    model = diagnostics(anchor, rows)
    assert not proposal(rows, model)["admitted"]


def test_cold_gate_audits_first_refusal_and_denies_an_extra_pair(
    tmp_path: Path,
    *, artificial: bool = False,
) -> None:
    from space_nav.research_e31.tnw_refusal_contract import file_sha256
    from space_nav.research_e37.inputs import ARCS, PROFILES, SETTINGS
    from space_nav.research_e38.__main__ import write
    from space_nav.research_e40.__main__ import BASE, files
    from space_nav.research_e40.branch import publish_arc
    from space_nav.research_precision_profiles import get_profile

    _, base, trials = portable_e40_inputs(REPO)
    write(
        tmp_path / "request.json",
        {
            "stage": "E40.3",
            "qualification_sha256": base["manifest"]["qualification_sha256"],
        },
    )
    write(
        tmp_path / "base.json",
        {"base": base, "baseline_sha256": file_sha256(REPO / BASE)},
    )
    row_dir = tmp_path / "rows" / "baseline"
    left = row_dir / "left"
    left.mkdir(parents=True)
    write(row_dir / "trial.json", trials[0].record())
    error = {"type": "ValueError", "message": "manufactured pre-dispatch failure"}
    publish_arc(
        left / "arc-0.json.gz",
        {
            "name": ARCS[0],
            "settings": get_profile(PROFILES[0]).settings_for(SETTINGS[0]),
            "attempted": False,
            "complete": False,
            "end": None,
            "entry": [
                *base["seed"]["initial_state_si_hex"],
                base["seed"]["initial_mass_kg_hex"],
            ],
            "checks": 0,
            "history": [],
            "termination_samples": [],
            "last_admissible": None,
            "first_rejected": None,
        },
    )
    write(
        left / "profile.json",
        {
            "profile": PROFILES[0],
            "status": "blocked",
            "arc_records": 1,
            "attempted_arcs": 0,
            "error": error | {"stage": ARCS[0]},
            "capture": {
                "status": "not-reached",
                "admissions": [],
                "sidecar_sha256": None,
                "first_error": {
                    "causes": [error],
                    "arc": ARCS[0],
                    "profile": PROFILES[0],
                    "native_arc_started": False,
                },
            },
        },
    )
    command = ([sys.executable, "-IB", "-m", "space_nav.research_e40"]
               if not artificial and runtime_id() == recorded_runtime(REPO)
               else artificial_e40_command(tmp_path))
    subprocess.run(
        [*command, "_gate", str(tmp_path), str(REPO)], check=True, capture_output=True
    )
    gate = read(tmp_path / "gate.json")
    assert gate["outcome"] == "baseline-refused" and gate["attempted_arcs"] == 0
    assert (
        gate["rows"][0]["error"]["message"] == error["message"]
        and gate["proposal"] is None
    )
    write(
        tmp_path / "process.json",
        {
            "status": "returned",
            "digests": files(tmp_path),
            "elapsed_s": 0.0,
        },
    )
    subprocess.run(
        [*command, "audit", str(tmp_path), str(REPO)], check=True, capture_output=True
    )
    assert read(tmp_path / "audit.json")["outcome"] == gate["outcome"]

    (tmp_path / "rows" / "correction").mkdir()
    checked = subprocess.run(
        [*command, "_gate", str(tmp_path), str(REPO)], check=False, capture_output=True
    )
    assert checked.returncode != 0 and b"unexpected physical dispatch" in checked.stderr


def test_artificial_cold_gate_audits_first_refusal_and_denies_an_extra_pair(tmp_path: Path) -> None:
    """The actual cold gate also receives an explicitly artificial data boundary."""
    test_cold_gate_audits_first_refusal_and_denies_an_extra_pair(tmp_path, artificial=True)


def test_audits_frozen_proposal_without_another_solver(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scipy import optimize

    from space_nav.research_e40.response import prediction

    anchor, rows = manufactured()
    model = diagnostics(anchor, rows)
    first = proposal(rows, model)
    assert first["admitted"]

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("independent prediction audit dispatched an optimizer")

    monkeypatch.setattr(optimize, "least_squares", unexpected)
    assert prediction(rows, model, first) == first
    with pytest.raises(ValueError, match="outside local box"):
        prediction(
            rows,
            model,
            first | {"offset_hex": words((2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0))},
        )

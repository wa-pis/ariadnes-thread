"""Artificial E31 run, failure receipts, and independent ledger verification."""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest
from space_nav import research_central_trial as chart
from space_nav import research_orbit_goal as orbit
from space_nav import research_precision_profiles as profiles
from space_nav import research_sensitivity as sensitivity
from space_nav.research_e31 import campaign, ledger_checker

from test_research_continuous_shooting import one_batch, records
from test_research_orbit_padded_exact import bundle as artificial_bundle


def _plan() -> dict[str, Any]:
    bundle = artificial_bundle()
    inputs = bundle["inputs"]
    inputs.update(
        initial_mass_kg=2000.,
        dry_mass_kg=450.,
        maximum_burn_s=1550./inputs["mass_rate_kg_s"],
        flight_time_s=2.**29,
        settings={name: profiles.get_profile(pid).settings() for name, pid in
                  (("nominal", campaign.T2), ("tighter", campaign.T3))},
    )
    bundle["provenance"]["data_profile"] = "synthetic-qualification"
    seed = sensitivity.decode(bundle["seed"]["parameters_hex"])
    probe = list(seed)
    probe[2] += 1./(inputs["mass_rate_kg_s"]*inputs["maximum_burn_s"])
    return {
        "scenario_id": campaign.SCENARIO,
        "bundle": bundle,
        "phase_hex": (.375).hex(),
        "seed_q_hex": sensitivity.words(seed),
        "probe_q_hex": sensitivity.words(probe),
        "seed_controls_hex": sensitivity.words(chart._physical(seed, inputs)),
        "probe_controls_hex": sensitivity.words(chart._physical(probe, inputs)),
    }


class ArtificialMeasurements:
    def __init__(self, mode: str):
        self.mode = mode
        self.roles: list[str] = []
        self.prepared = False
        self.verified = False

    def prepare(self, plan: dict[str, Any]):
        assert plan["bundle"]["provenance"]["data_profile"] == "synthetic-qualification"
        self.prepared = True
        inputs = plan["inputs"]
        d = inputs["context"]["candidate"]["departure_epoch_tdb_s"]
        a = inputs["context"]["candidate"]["arrival_epoch_tdb_s"]
        goal = orbit.from_record(plan["bundle"]["goal"])
        endpoint = orbit.target(goal, float.fromhex(plan["phase_hex"]))[0]
        origin = inputs["context"].get("initial_state") or {"position_m": [0.]*3, "velocity_m_s": [0.]*3}

        def evaluate(row, deadline):
            assert deadline == campaign.DEADLINE
            role = row["role"]
            self.roles.append(role)
            if role == "seed-t3" and self.mode == "partial":
                row.update(control_attempts=1, attempted_arcs=2, completed_arcs=1)
                raise ValueError("artificial second-arc failure")
            observed = list(endpoint)
            if role.startswith("probe-") and self.mode != "unresolved":
                observed[0] += 25.
                observed[3] += .001
            if role == "objective" and self.mode == "nominal-miss":
                observed[0] += 1100.
            cmd = sensitivity.decode(row["controls_hex"])
            residual = [x-y for x, y in zip(observed, inputs["target_state_si"], strict=True)]
            initial, rate = inputs["initial_mass_kg"], inputs["mass_rate_kg_s"]
            departure_mass = initial-rate*cmd[2]
            arrival_mass = initial-rate*(cmd[2]+cmd[5])
            epochs = [d, d+cmd[2], a-cmd[5], a]
            receipts = [{"actual": time.hex(), "scheduled": time.hex()} for time in epochs]
            if role == "seed-t3" and self.mode == "bad-key":
                receipts[1]["actual"] = "forged"
            departure_state = [-0. if role == "returned-repeat" and self.mode == "replay-drift" else 0.]+[0.]*5
            row.update(
                actual_profile=row["profile"], e31_actual_profile=row["e31_profile"],
                e31_native_epochs=receipts, outcome="completed", reason=None, control_attempts=1,
                attempted_arcs=3, completed_arcs=3, settings=deepcopy(inputs["settings"][row["profile"]]),
                final_mass_kg=arrival_mass, final_state_si=observed,
                residual_si=residual, scaled_residual=[v/s for v,s in zip(residual,sensitivity.SCALES,strict=True)],
                boundary_epochs_tdb_s=epochs,
                boundary_labels=["departure-ignition", "departure-cutoff", "arrival-ignition", "arrival-cutoff"],
                boundary_states_si=[[*origin["position_m"], *origin["velocity_m_s"]],
                                    departure_state, [0.]*6, observed],
                boundary_masses_kg=[initial, departure_mass, departure_mass, arrival_mass],
                event_coverage={"complete": True, "checked_arc_count": 3},
            )

        def verify(deadline):
            assert deadline == campaign.DEADLINE
            self.verified = True

        return evaluate, verify


def _run(directory: Path, mode: str, *, real_solver: bool = False):
    plan = _plan()
    source = deepcopy(plan)
    artificial = ArtificialMeasurements(mode)
    result = campaign.execute(plan, directory, prepare=artificial.prepare,
                              solver=None if real_solver else one_batch, clock=lambda: 0.)
    assert source == plan
    assert artificial.prepared and artificial.verified
    assert result["qualification_only"] is True
    assert not any(result[k] for k in ("model_adopted", "scientific_acceptance", "continuous_safety_verified"))
    return result, artificial


@pytest.mark.parametrize(("mode", "closure", "confirmation_roles"), [
    ("confirmed", True, ["returned-repeat", "returned-tighter"]),
    ("nominal-miss", False, []),
    ("unresolved", False, []),
])
def test_one_e31_campaign_and_offline_audit(tmp_path, mode, closure, confirmation_roles):
    directory = tmp_path / "run"
    result, artificial = _run(directory, mode)
    assert result["status"] == "completed", result["first_error"]
    assert result["final_resources_verified"] is True
    assert result["confirmed_closure"] is closure
    assert result["counters"]["solver_calls"] == (mode != "unresolved")
    assert result["counters"]["completed_arcs"] == result["counters"]["native_evaluations"] * 3
    assert artificial.roles[:4] == ["seed-t2", "seed-t3", "probe-t2", "probe-t3"]
    assert [r for r in artificial.roles if r.startswith("returned-")] == confirmation_roles
    independent = ledger_checker.verify(directory)
    assert independent["passed"] and independent["complete_process"]
    assert independent["confirmed_closure"] is closure
    assert independent["checked_rows"] == result["counters"]["native_evaluations"]


@pytest.mark.parametrize(("mode", "failure", "failed_role"), [
    ("partial", "artificial second-arc failure", "seed-t3"),
    ("bad-key", "exact native epoch receipts", "seed-t3"),
    ("replay-drift", "exact T2 return replay", "returned-repeat"),
])
def test_first_failure_is_retained_and_prevents_later_science(tmp_path, mode, failure, failed_role):
    directory = tmp_path / "run"
    result, artificial = _run(directory, mode)
    assert result["status"] == "partial-failed"
    assert failure in result["first_error"]
    assert not result["confirmed_closure"]
    assert artificial.roles[-1] == failed_role
    if mode == "replay-drift":
        assert result["confirmation"]["repeat_exact"] is False
        assert result["confirmation"]["nominal_closure"] is True
    else:
        assert result["response"] is result["confirmation"] is None
        assert result["counters"]["solver_calls"] == 0
    independent = ledger_checker.verify(directory)
    assert independent["passed"] and not independent["complete_process"]
    assert independent["first_error"] == result["first_error"]


def test_independent_ledger_rejects_relabelled_result_and_changed_record(tmp_path):
    directory = tmp_path / "run"
    result, _ = _run(directory, "unresolved")
    assert result["status"] == "completed", result["first_error"]
    # A changed result may leave every record hash intact.
    result_path = directory/"result.json"
    original = result_path.read_bytes()
    result["confirmed_closure"] = True
    result_path.write_text(json.dumps(result, sort_keys=True))
    with pytest.raises(ValueError, match="unsupported closure"):
        ledger_checker.verify(directory)
    result_path.write_bytes(original)

    path = sorted((directory/"records").glob("*.json"))[1]
    raw = json.loads(path.read_bytes())
    raw["payload"]["row"]["boundary_states_si"][-1][0] += 1.
    path.write_text(json.dumps(raw, sort_keys=True))
    with pytest.raises(ValueError, match="actual terminal state|immutable journal chain"):
        ledger_checker.verify(directory)
    assert len(records(directory, "native-attempt")) == 4


def test_pinned_scipy_returns_and_confirms_only_artificial_measurements(tmp_path):
    directory = tmp_path / "run"
    result, artificial = _run(directory, "confirmed", real_solver=True)
    assert result["status"] == "completed", result["first_error"]
    assert result["confirmed_closure"] is True
    assert result["termination"] == "stationary"
    assert result["counters"]["solver_calls"] == 1
    assert artificial.roles[-2:] == ["returned-repeat", "returned-tighter"]
    assert ledger_checker.verify(directory)["confirmed_closure"] is True


def _cold(command, *args, artificial=False):
    # This is a new process. Only the static plan is substituted in the artificial
    # exercise; the entry point, fixture loading, campaign and evidence are real.
    bootstrap = """
import sys
from space_nav.research_e31 import __main__ as cli
if sys.argv[1] == "artificial":
    sys.path.insert(0, sys.argv[2])
    from test_research_e31_cli import _plan
    cli._static = lambda repository: (_plan(), {"fixture": True})
sys.argv = ["space_nav.research_e31", *sys.argv[3:]]
code = cli.main()
assert not any(name.startswith(("tudatpy", "spiceypy", "space_nav.research_e31.native"))
               for name in sys.modules)
if sys.argv[1] in ("audit", "check", "run"):
    assert not any(name.startswith("scipy.optimize") for name in sys.modules)
if sys.argv[1] == "audit":
    assert "space_nav.research_e31.campaign" not in sys.modules
raise SystemExit(code)
"""
    return subprocess.run(
        [sys.executable, "-B", "-c", bootstrap, "artificial" if artificial else "plain",
         str(Path(__file__).parent), command, *map(str, args)],
        capture_output=True, text=True, timeout=30, check=False,
    )


def test_cold_exercise_and_audit_use_new_processes(tmp_path):
    fixture = tmp_path / "fixture.py"
    fixture.write_text(
        "from test_research_e31_cli import ArtificialMeasurements\n"
        "qualification_only = True\n"
        "prepare = ArtificialMeasurements('unresolved').prepare\n"
    )
    output = tmp_path / "synthetic-run"
    exercised = _cold("exercise", "--repository", tmp_path, "--fixture", fixture, "--output", output, artificial=True)
    assert exercised.returncode == 0, exercised.stdout+exercised.stderr
    state = json.loads((output/"result.json").read_bytes())
    assert state["qualification_only"] is True
    assert state["termination"] == "response-unresolved"
    audit_output = tmp_path/"audit.json"
    audited = _cold("audit", output, "--output", audit_output)
    assert audited.returncode == 0, audited.stdout+audited.stderr
    independent = json.loads(audit_output.read_bytes())
    assert independent["passed"] is True and independent["checked_rows"] == 4
    assert independent["confirmed_closure"] is False
    before = audit_output.read_bytes()
    assert _cold("audit", output, "--output", audit_output).returncode == 2
    assert audit_output.read_bytes() == before


def test_cold_static_check_uses_saved_inputs_without_dynamics(tmp_path):
    root = Path(__file__).resolve().parents[1]
    # The same suite also supports a temporary test/source overlay.
    if not (root/"openspec/ROADMAP.md").is_file():
        root = Path(orbit.__file__).resolve().parents[2]
    output = tmp_path/"static.json"
    checked = _cold("check", "--repository", root, "--output", output)
    assert checked.returncode == 0, checked.stdout+checked.stderr
    report = json.loads(output.read_bytes())
    assert report["schema"] == "ariadna-e31-static-v1"
    assert report["phase_hex"] == "0x1.4c3cec0ed1b89p+1"
    assert report["seed_q_hex"][2] == "0x1.ef7bb2a8a2ab4p-1"
    assert float.fromhex(report["probe_q_hex"][2]) > float.fromhex(report["seed_q_hex"][2])


def test_retained_cli_refuses_before_reading_any_inputs_without_authority(tmp_path):
    refused = _cold("run", "--repository", tmp_path, "--qualification", tmp_path/"missing.json",
                    "--qualification-sha256", "0"*64, "--output", tmp_path/"run")
    assert refused.returncode == 2 and "separate explicit execution authority" in refused.stderr
    assert not (tmp_path/"run").exists()

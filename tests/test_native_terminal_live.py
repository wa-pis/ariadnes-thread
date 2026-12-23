"""Frozen manufactured clock controls; no retained mission or ephemeris setup."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from math import isfinite
from pathlib import Path
import platform
import resource
import sys
import time
from typing import Any

import pytest

from space_nav import research_propagation as propagation
from space_nav import trajectory as physical
from space_nav.research_native_epoch import capture
from space_nav.research_precision_profiles import get_profile

ROOT = Path(__file__).resolve().parents[1]
CONTROL_PATH = "docs/adr/experiments/0448-native-control-inputs-v2.json"
CONTROL_SHA = "561e9e151c1a1d49e5f56b6248545abc42f2ea1f1adc97b9eaf1cb11b85f792e"


def controls() -> dict[str, Any]:
    """Authenticate the prospective manufactured inputs before native access."""
    raw = (ROOT / CONTROL_PATH).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == CONTROL_SHA
    result = json.loads(raw)
    assert result["schema"] == "ariadna-e43-frozen-native-control-inputs-v2"
    assert len(result["controls"]) == 27
    prior = result["prior_manifest"]
    prior_raw = (ROOT / prior["path"]).read_bytes()
    assert hashlib.sha256(prior_raw).hexdigest() == prior["sha256"]
    original = json.loads(prior_raw)
    for key in ("controls", "constant_state_hex", "coefficient_set", "minor_step_termination"):
        assert result[key] == original[key]
    return result


def test_frozen_native_terminal_inputs_are_canonical_and_distinct() -> None:
    data = controls()
    names = [item["id"] for item in data["controls"]]
    assert len(set(names)) == len(names)
    assert sum(item["kind"] == "time" for item in data["controls"]) == 18
    assert sum(item["kind"] == "zero-ode" for item in data["controls"]) == 9
    assert data["minor_step_termination"] is False
    assert len(data["constant_state_hex"]) == 7
    for item in data["controls"]:
        constructor = item["predecessor_constructor"]
        assert type(constructor["full_periods"]) is int
        remainder = float.fromhex(constructor["seconds_into_period_hex"])
        stop = float.fromhex(item["scheduled_hex"])
        assert isfinite(remainder) and 0 <= remainder < 3600 and isfinite(stop)
        assert remainder.hex() == constructor["seconds_into_period_hex"]
        if item["kind"] == "zero-ode":
            at = constructor["full_periods"] * 3600.0 + remainder
            step = float.fromhex(item["first_step_s_hex"])
            # Exact rational direction/overshoot is also checked after native
            # capture; projected colliding labels alone do not prove direction.
            assert step != 0 and abs(step) <= 5400 and (at + step - stop) * step > 0


def _constant_history(native_history: dict[Any, Any], keys: list[Any]) -> list[dict[str, Any]]:
    return [{"epoch_tdb_s_hex": at.to_float().hex(),
             "local_si_hex": [float(v).hex() for v in native_history[at].reshape(-1)]}
            for at in keys]



def _clock_simulator(folder: Path, bodies: Any, coupled: Any) -> Any:
    """Retain actual manufactured simulator-call attempts and original errors."""
    from tudatpy.dynamics import simulator

    process = {"kind": "auxiliary-coordinate-zero-ode-clock-control", "attempted_simulator_calls": 1,
               "returned_simulator_calls": 0, "first_error": None}
    path = folder / "native-control-process.json"
    path.write_text(json.dumps(process, indent=2, sort_keys=True) + "\n")
    start, cpu = time.monotonic(), time.process_time()
    try:
        result = simulator.create_dynamics_simulator(bodies, coupled)
        process["returned_simulator_calls"] = 1
        return result
    except BaseException as fault:
        process["first_error"] = {"type": type(fault).__name__, "message": str(fault)}
        raise
    finally:
        process.update(elapsed_s=time.monotonic()-start, cpu_s=time.process_time()-cpu,
                       maximum_process_rss_to_date_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        path.write_text(json.dumps(process, indent=2, sort_keys=True, allow_nan=False) + "\n")


def _qualified_control(tmp_path: Path, item: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    import numpy as np
    from tudatpy.astro.time_representation import Time
    from tudatpy.dynamics import environment_setup, propagation_setup

    from space_nav.research_native_epoch.terminal import (
        stage_terminal_constructor_argument, stage_terminal_history, stage_terminal_settings,
    )
    from space_nav.research_native_epoch.terminal_audit import audit_terminal

    folder = tmp_path / item["id"]
    folder.mkdir()
    epoch_dir = folder / "epoch-capture"
    epoch_dir.mkdir()
    c = item["predecessor_constructor"]
    predecessor = Time(c["full_periods"], float.fromhex(c["seconds_into_period_hex"]))
    stop = float.fromhex(item["scheduled_hex"])
    start = c["full_periods"] * 3600.0 + float.fromhex(c["seconds_into_period_hex"])
    state = np.array([float.fromhex(v) for v in data["constant_state_hex"]])
    settings = get_profile("precision-fixed-origin-rkdp87-t2-v1").settings_for("coast")
    if item["kind"] == "zero-ode":
        settings["initial_step_s"] = float.fromhex(item["first_step_s_hex"])
    identity = {"stage": "E43.2", "kind": "manufactured-clock-only", "control_id": item["id"],
                "frozen_inputs_sha256": CONTROL_SHA}
    metadata = {"index": 0, "profile": "manufactured-rkdp87-clock-control",
                "start_epoch_tdb_s_hex": start.hex(), "end_epoch_tdb_s_hex": stop.hex()}
    expected_error: BaseException | None = None
    with capture.CaptureSession(epoch_dir, identity, terminal=True) as session:
        with session.bind_arc("clock-control", incoming=data["constant_state_hex"], origin=None,
                              metadata=metadata):
            integrator = physical._build_integrator_from_profile("E43-clock-control", "coast", settings)
            stage_terminal_constructor_argument(settings, integrator)
            termination = propagation_setup.propagator.time_termination(stop, terminate_exactly_on_final_condition=True)
            # Source-qualified auxiliary coordinates realize the same y'=0_7.
            # Their signed words are manufactured clock data, not body masses.
            recipe = data["qualification_backend"]
            names, rate_models = list(recipe["auxiliary_names"]), {}
            coupled = propagation_setup.propagator.mass(
                names, rate_models, state, predecessor, integrator, termination,
            )
            backend = {
                "kind": "source-bound-factory-arguments", "factory": "mass",
                "settings_type": type(coupled).__name__, "auxiliary_names": names,
                "mass_rate_models": rate_models,
                "initial_state_hex": [float(v).hex() for v in coupled.initial_states.reshape(-1)],
                "set_integrated_result": coupled.processing_settings.set_integrated_result,
                "clear_numerical_solution": coupled.processing_settings.clear_numerical_solution,
                "native_names_and_rates_readback": "unavailable",
                "source_sha256": recipe["source_sha256"],
            }
            assert backend["settings_type"] == "MassPropagatorSettings"
            assert backend["initial_state_hex"] == data["constant_state_hex"]
            assert backend["set_integrated_result"] is False
            assert backend["clear_numerical_solution"] is False
            stage_terminal_settings(coupled, integrator, phase="before")
            if item["kind"] == "zero-ode":
                body_settings = environment_setup.BodyListSettings("SSB", "J2000")
                for name in names:
                    body_settings.add_empty_settings(name)
                bodies = environment_setup.create_system_of_bodies(body_settings)
                native = _clock_simulator(folder, bodies, coupled)
                assert native.integration_completed_successfully is True
                history = native.state_history_time_object
            else:
                # Manufactured Time-only generator, independent of the rational
                # auditor and the diagnostic's replay helper. It exercises native
                # component construction, scalarization and explicit mutation.
                expected = Time(stop)
                eh, er = expected.__getstate__()
                ph, pr = predecessor.__getstate__()
                difference = Time(eh - ph, er - pr)
                duration = difference.to_float()
                endpoint = Time(ph, pr)
                returned = endpoint.__iadd__(duration)
                assert returned is None
                history = {predecessor: state.copy(), endpoint: state.copy()}
            stage_terminal_settings(coupled, integrator, phase="after")
            backwards = stop < start or (stop == start and item["id"].endswith("backward"))
            keys = sorted(history, reverse=backwards)
            stage_terminal_history(keys, history, backward=backwards)
            assert keys, "native control returned no actual endpoint key"
            try:
                with session.bind_boundary("end"):
                    propagation._exact_native_epoch_receipt(keys[-1], stop)
            except ValueError as fault:
                assert str(fault) == "actual native boundary differs from the scheduled constructor"
                expected_error = fault
            report = session.evidence()
    # Known-rollback topology and extra proofs follow the unchanged decision.
    assert len(keys) == 2, (item["id"], len(keys))
    known = capture._snapshot(predecessor)
    assert known["status"] == "exact"
    row_history = _constant_history(history, keys)
    terminal = report["terminal"]
    assert terminal["status"] == "complete", report
    assert len(terminal["capsules"]) == 1 and not terminal["capture_errors"]
    receipt = terminal["capsules"][0]
    raw = (epoch_dir / receipt["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == receipt["sha256"]
    capsule = json.loads(raw)
    epoch_witness = json.loads((epoch_dir / f"epoch-check-{receipt['epoch_ordinal']:08d}.json").read_bytes())
    verdict = audit_terminal(capsule, expected_scope=capsule["scope"], expected_identity=identity,
                             expected_history=row_history, expected_epoch_witness=epoch_witness)
    assert verdict["artifact_valid"], verdict
    assert verdict["source_sequence_consistent"], verdict
    assert not verdict["direct_internal_observation"]
    if expected_error is not None:
        assert report["first_failure"]["original_error"]["message"] == str(expected_error)
    return {"id": item["id"], "kind": item["kind"], "input": deepcopy(item),
            "capsule": capsule, "epoch_witness": epoch_witness, "known_predecessor": known,
            "constant_state_hex": data["constant_state_hex"], "history": row_history,
            "backend": backend}


@pytest.mark.live
@pytest.mark.skipif(platform.system() != "Darwin" or platform.machine() != "arm64", reason="pinned native Time ABI")
def test_frozen_time_and_known_rollback_controls_qualify_bridge(tmp_path: Path) -> None:
    from space_nav.research_native_epoch.terminal_audit import audit_bridge_qualification

    data = controls()
    installed = json.loads((ROOT / "docs/adr/experiments/0448-terminal-time-design.json").read_bytes())["installed_source_binary_sha256"]
    installed |= {"lib/python3.12/site-packages/tudatpy/dynamics/propagation_setup/integrator/expose_integrator.cpp":
                  "325bb3952d05c144fe88277b61efe3d93a04e8f123eead99d98c630c44d7dcf6"}
    installed |= data["qualification_backend"]["source_sha256"]
    for name, pin in installed.items():
        assert hashlib.sha256((Path(sys.prefix) / name).read_bytes()).hexdigest() == pin
    rows = [_qualified_control(tmp_path, item, data) for item in data["controls"]]
    qualification = {"schema": "ariadna-native-terminal-bridge-v1",
                     "status": "conditional-lossless-saved-domain", "direct_internal_observation": False,
                     "inputs_sha256": CONTROL_SHA, "installed_sha256": installed, "controls": rows}
    report = audit_bridge_qualification(qualification, expected_inputs_sha256=CONTROL_SHA,
                                        expected_installed_sha256=installed, expected_inputs=data)
    assert report["artifact_valid"], report
    # Retain exact qualification evidence only outside the checkout. The runner
    # copies this file after the frozen suite has exited.
    output = tmp_path / "bridge-qualification.json"
    output.write_text(json.dumps(qualification, indent=2, sort_keys=True, allow_nan=False) + "\n")
    (tmp_path / "bridge-audit.json").write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")

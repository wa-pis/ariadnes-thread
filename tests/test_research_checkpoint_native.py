"""Frozen manufactured E44 native qualification; never a mission run.

The constant seven-state clock ladder is separate from the real controller's
nonzero TNW thrust/mass-law burn and inertial ballistic coasts.  Native imports
are lazy.  Every collector writes partial evidence before propagating a failure.
"""
from __future__ import annotations

from contextlib import ExitStack
from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
import gzip
import hashlib
import json
import math
from pathlib import Path
import platform
import resource
import sys
import time
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as propagation
from space_nav import trajectory as physical
from space_nav.models import SpacecraftSpec
from space_nav.errors import TrajectoryRefinementError
from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e36.trial import digest, words
from space_nav.research_e37.inputs import PROFILES, read
from space_nav.research_native_epoch import capture, ladder_entry, ladder_workflow
from space_nav.research_precision_profiles import get_profile
from checkpoint_ci_admission import checkpoint_operands, control_source_refusal
from native_epoch_clock_contract import assert_exact_refusal

ROOT = Path(__file__).resolve().parents[1]
CONTROL_PATH = "docs/adr/experiments/0450-checkpoint-controlled-inputs-v3.json"
CONTROL_SHA = "84688bee159fc9ba83f6850a92559a421bcc17302e9842a6bc9b342588fd0d67"
CLOCK_METHOD = "e44-constant-seven-clock-control-v1"


def fixture_contract(bundle: dict[str, Any]) -> dict[str, Any]:
    """Return the prospective SI/SSB/J2000 manufactured controller inputs."""
    others = [name for name in physical.PHYSICAL_BODY_NAMES if name != "Moon"]
    states = {name: words((float((others.index(name)+1)*2**40), 0.0, 0.0, 0.0, 0.0, 0.0))
              if name != "Moon" else words((0.0,)*6) for name in physical.PHYSICAL_BODY_NAMES}
    return {
        "model_id": "manufactured-tnw-thrust-ballistic-checkpoint-v1", "candidate_id": "d0004-t0001",
        "initial_state_si_hex": words((float(2**26), 0.0, 0.0, 0.0, 1024.0, 0.0)),
        "spacecraft": deepcopy(bundle["original_base"]["seed"]["archive"]["normalized_scenario"]["spacecraft"]),
        "body_states_si_hex": states, "collision_radius_m_hex": 1.0.hex(),
        "environment_dependencies": {
            "scope": "full-controller-only", "factory": "multitype.output_variables",
            "outputs": [{"factory": name, "body": "Moon", "relative_body": "SSB"}
                        for name in ("relative_position", "relative_velocity")],
            "purpose": "declare-Moon-current-Cartesian-state-for-original-TNW-callback", "force_change": False},
        "frame": {"origin": "SSB", "orientation": "J2000", "time_scale": "TDB",
                  "epoch_unit": "s since J2000", "position_unit": "m", "velocity_unit": "m/s", "mass_unit": "kg"},
        "forces": {"burn": "thrust_from_engine:departure-main", "coast": "empty-acceleration-models",
                   "gravity": False, "srp": False, "relativity": False,
                   "tnw": "original-shared-engine-and-startup-attestation",
                   "mass": "original-from-thrust-burn-and-zero-rate-coast"},
        "coast_analytic_tolerances": {"position_m": 1e-3, "velocity_m_s": 1e-9, "mass": "exact-binary64-word"},
        "profile_comparison_tolerances": {"position_m": 10.0, "velocity_m_s": 0.0001, "mass_kg": 1e-6},
        "physical_validation": False, "target_closure": False,
    }


def controls(bundle: dict[str, Any]) -> dict[str, Any]:
    """Authenticate the prospective bytes and full fixed schedule before native access."""
    raw = (ROOT / CONTROL_PATH).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == CONTROL_SHA
    data = json.loads(raw)
    assert data["schema"] == "ariadna-e44-frozen-checkpoint-controls-v1"
    assert data["fixture"] == fixture_contract(bundle)
    assert data["plan_sha256"] == digest(bundle["plan"])
    assert data["constant_controls"] == bundle["plan"]["segments"][1:]
    prior = read(ROOT / "docs/adr/experiments/0448-native-control-inputs-v2.json")
    assert data["constant_state_hex"] == prior["constant_state_hex"]
    assert data["qualification_backend"] == prior["qualification_backend"]
    return data


def _write(path: Path, value: Any) -> None:
    path.write_bytes(encode(value))


def _error(fault: BaseException) -> dict[str, str]:
    return {"type": f"{type(fault).__module__}.{type(fault).__qualname__}", "message": str(fault)}



def _remember_before_cleanup(
    process: dict[str, Any], primary: BaseException | None, row: dict[str, Any] | None = None,
) -> None:
    if process["first_error"] is None:
        if row is not None and row["error"] is not None:
            process["first_error"] = deepcopy(row["error"])
        elif primary is not None:
            process["first_error"] = _error(primary)


def _publish_cleanup(
    path: Path, produce: Callable[[], Any], process: dict[str, Any], *, primary: BaseException | None,
) -> None:
    """Keep the original refusal/interrupt authoritative over cleanup custody faults."""
    try:
        _write(path, produce())
    except BaseException as fault:
        preserve = primary is not None or process["first_error"] is not None
        _remember_before_cleanup(process, primary)
        if process["first_error"] is None:
            process["first_error"] = _error(fault)
        process.setdefault("publication_errors", []).append({"path": path.name, **_error(fault)})
        if not preserve:
            raise
        if primary is not None:
            primary.add_note(f"secondary {path.name} custody failure: {fault!r}")


def _outside(root: Path) -> None:
    assert not root.resolve().is_relative_to(ROOT.resolve()), "native qualification evidence must stay outside the checkout"
    root.mkdir()


def _checks(folder: Path, report: dict[str, Any], ordinal: int) -> list[dict[str, Any]]:
    checks = []
    for item in report["checks"]:
        raw_check = (folder / item["path"]).read_bytes()
        assert hashlib.sha256(raw_check).hexdigest() == item["sha256"]
        check = json.loads(raw_check)
        if check["scope"]["arc_ordinal"] == ordinal:
            checks.append(check)
    assert len(checks) == 3
    return checks


def _sealed(folder: Path, report: dict[str, Any], ordinal: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    receipt, = [v for v in report["terminal"]["capsules"] if v["ordinal"] == ordinal]
    raw = (folder / receipt["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == receipt["sha256"]
    checks = _checks(folder, report, ordinal)
    assert checks[-1]["ordinal"] == receipt["epoch_ordinal"]
    return json.loads(raw), checks


def _setup(data: dict[str, Any], bundle: dict[str, Any], sources: dict[str, str]) -> Any:
    """Build only explicitly manufactured constant ephemerides; never query SPICE."""
    import numpy as np
    from tudatpy.dynamics import environment_setup

    fixture = data["fixture"]
    vehicle = SpacecraftSpec(**{k: float.fromhex(v["binary64"]) for k, v in fixture["spacecraft"].items()})
    settings = environment_setup.BodyListSettings("SSB", "J2000")
    for name in physical.PHYSICAL_BODY_NAMES:
        settings.add_empty_settings(name)
        settings.get(name).ephemeris_settings = environment_setup.ephemeris.constant(
            np.asarray([float.fromhex(v) for v in fixture["body_states_si_hex"][name]]), "SSB", "J2000")
    settings.add_empty_settings(physical.SPACECRAFT_BODY_NAME)
    settings.get(physical.SPACECRAFT_BODY_NAME).constant_mass = vehicle.initial_mass_kg
    radius = float.fromhex(fixture["collision_radius_m_hex"])
    collision = physical._CollisionResource("manufactured-no-PCK", digest(fixture), digest(fixture), 0.0,
        tuple(physical._CollisionSurfaceResource(name, (radius,)*3, (radius,)*3, radius)
              for name in physical.PHYSICAL_BODY_NAMES))
    seed = SimpleNamespace(candidate=SimpleNamespace(candidate_id=fixture["candidate_id"]),
        scenario=SimpleNamespace(spacecraft=vehicle), resources=SimpleNamespace(qualification_sha256=CONTROL_SHA),
        initial_state_si=tuple(float.fromhex(v) for v in fixture["initial_state_si_hex"]),
        initial_mass_kg=vehicle.initial_mass_kg, sha256=digest({"fixture": fixture, "inputs_sha256": CONTROL_SHA}))
    # This is the explicitly injected manufactured data boundary, not archive admission.
    env = SimpleNamespace(bodies=environment_setup.create_system_of_bodies(settings), origin="SSB", orientation="J2000",
        initial_epoch_tdb_s=float.fromhex(bundle["trial"]["epochs"][0]),
        final_epoch_tdb_s=float.fromhex(bundle["trial"]["epochs"][-1]), collision_resource=collision)
    return SimpleNamespace(seed=seed, environment=env, manifest={"sources": sources})


def _ballistic(record: dict[str, Any], cutoff: dict[str, Any], tolerance: dict[str, Any]) -> dict[str, Any]:
    """Compare saved SSB rows against exact-rational uniform motion from the burn end."""
    initial = [Fraction(float.fromhex(v)) for v in cutoff["end"]]
    at = Fraction(float.fromhex(cutoff["segment"]["end_epoch_tdb_s_hex"]))
    position, velocity = 0.0, 0.0
    for row in record["history"]:
        dt = Fraction(float.fromhex(row["epoch"])) - at
        expected = [float(initial[i] + initial[i+3]*dt) for i in range(3)]
        state = [float.fromhex(v) for v in row["vehicle"]]
        position = max(position, math.dist(state[:3], expected))
        velocity = max(velocity, math.dist(state[3:6], [float(v) for v in initial[3:6]]))
        assert row["vehicle"][-1] == cutoff["end"][-1]
    assert position <= tolerance["position_m"] and velocity <= tolerance["velocity_m_s"], (position, velocity)
    return {"maximum_position_m": position, "maximum_velocity_m_s": velocity, "mass_words_exact": True}



def _multitype_with_moon_outputs(
    factory: Callable[..., Any], dependent_variable: Any, *args: Any, **kwargs: Any,
) -> Any:
    """Declare native Moon state dependencies without changing dynamics/settings."""
    positional = list(args)
    forwarded = dict(kwargs)
    if len(positional) > 4 and "output_variables" in forwarded:
        raise ValueError("manufactured multitype has duplicate output arguments")
    existing = positional[4] if len(positional) > 4 else forwarded.get("output_variables", ())
    if type(existing) not in (list, tuple) or existing:
        raise ValueError("manufactured multitype expects the original empty output list")
    outputs = [dependent_variable.relative_position("Moon", "SSB"),
               dependent_variable.relative_velocity("Moon", "SSB")]
    if len(positional) > 4:
        positional[4] = outputs
    else:
        forwarded["output_variables"] = outputs
    return factory(*positional, **forwarded)




def _record_moon_multitype(
    factory: Callable[..., Any], dependent_variable: Any, profile: str, receipts: list[dict[str, Any]],
    *args: Any, **kwargs: Any,
) -> Any:
    """Bind the source argument receipt to one successful actual factory call."""
    def forwarded(*actual: Any, **keywords: Any) -> Any:
        result = factory(*actual, **keywords)
        outputs = actual[4] if len(actual) > 4 else keywords["output_variables"]
        receipts.append({"profile": profile, "index": len(receipts),
            "constructor_outputs": [{"factory": name, "body": "Moon", "relative_body": "SSB"}
                                    for name in ("relative_position", "relative_velocity")],
            "native_output_arguments": tuple(outputs)})
        return result

    return _multitype_with_moon_outputs(forwarded, dependent_variable, *args, **kwargs)


def _native_dependency_receipt(
    simulator: Any, profile: str, index: int, outputs: list[dict[str, Any]], moon_words: list[str],
    publish: Callable[[dict[str, Any]], None],
) -> dict[str, Any]:
    """Retain actual native output rows only after the original arc decision."""
    receipt: dict[str, Any] = {"profile": profile, "index": index, "constructor_outputs": deepcopy(outputs),
        "history": [], "state_history_count": None, "state_native_keys": []}
    try:
        state_history = simulator.state_history_time_object
        dependent_history = simulator.dependent_variable_history_time_object
        state_keys, dependent_keys = sorted(state_history), sorted(dependent_history)
        receipt["state_history_count"] = len(state_keys)
        for key in state_keys:
            receipt["state_native_keys"].append(capture._snapshot(key))
        for key in dependent_keys:
            raw = dependent_history[key]
            flattened = raw.reshape(-1) if callable(getattr(raw, "reshape", None)) else raw
            values = physical._finite_cartesian_values(flattened, "manufactured Moon dependent output")
            receipt["history"].append({"native": capture._snapshot(key), "state_si_hex": words(values)})
    except BaseException as fault:
        try:
            publish(receipt)
        except BaseException as custody_fault:
            fault.add_note("secondary native dependency custody failure: " + repr(custody_fault))
        raise
    publish(receipt)
    if not state_keys or len(state_keys) != len(dependent_keys):
        raise ValueError("manufactured Moon output/state native key counts differ")
    for state_key, dependent_key, snapshot, row in zip(
            state_keys, dependent_keys, receipt["state_native_keys"], receipt["history"], strict=True):
        equal = state_key == dependent_key
        if (equal is not True or snapshot.get("status") != "exact" or snapshot != row["native"]
                or row["state_si_hex"] != moon_words):
            raise ValueError("manufactured Moon output native key or frozen six-state words differ")
    return receipt


def collect_controlled(root: Path, data: dict[str, Any], *, expected: dict[str, Any],
                       bundle: dict[str, Any], authority: dict[str, Any]) -> dict[str, Any]:
    """Execute the actual two-profile controller with original guards and native gates."""
    assert data == controls(bundle)
    _outside(root)
    from tudatpy.dynamics import propagation_setup
    sources = expected["inputs"]["sources"]
    raw: dict[str, Any] = {"schema": "ariadna-e44-controlled-ladder-v1", "plan_sha256": digest(bundle["plan"]),
                          "source_sha256": sources, "observations": [], "native_dependencies": []}
    process: dict[str, Any] = {"attempted_native_arcs": 0, "returned_native_arcs": 0, "first_error": None,
                               "dependency_capture_errors": []}
    native_results: dict[str, list[Any]] = {profile: [] for profile in PROFILES}
    constructor_receipts: dict[str, list[dict[str, Any]]] = {profile: [] for profile in PROFILES}
    dependency_seen: set[tuple[str, int]] = set()
    start, cpu = time.monotonic(), time.process_time()
    original_native = physical._run_native_arc
    original_multitype = propagation_setup.propagator.multitype

    def multitype(*args: Any, **kwargs: Any) -> Any:
        result = _record_moon_multitype(original_multitype, propagation_setup.dependent_variable,
                                      profile, constructor_receipts[profile], *args, **kwargs)
        call = constructor_receipts[profile][-1]
        _write(root / profile / f'multitype-call-{call["index"]:02d}.json',
               {key: call[key] for key in ("profile", "index", "constructor_outputs")})
        return result

    def run_native(budget: Any, *args: Any, **kwargs: Any) -> Any:
        before = budget.native_arc_propagations
        try:
            result = original_native(budget, *args, **kwargs)
            process["returned_native_arcs"] += 1
            native_results[profile].append(result)
            return result
        except BaseException as fault:
            if process["first_error"] is None:
                process["first_error"] = _error(fault)
            raise
        finally:
            process["attempted_native_arcs"] += budget.native_arc_propagations - before

    def forces(candidate: str, env: Any, *, burn_id: str | None) -> Any:
        assert candidate == data["fixture"]["candidate_id"] and burn_id in ("departure", None)
        requested = {} if burn_id is None else {physical.SPACECRAFT_BODY_NAME: [
            propagation_setup.acceleration.thrust_from_engine("departure-main")]}
        return propagation_setup.create_acceleration_models(env.bodies,
            {physical.SPACECRAFT_BODY_NAME: requested}, [physical.SPACECRAFT_BODY_NAME], ["SSB"])

    records_by_profile: list[list[dict[str, Any]]] = []
    try:
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(physical, "_build_arc_force_models", forces)
            patch.setattr(physical, "_run_native_arc", run_native)
            patch.setattr(propagation_setup.propagator, "multitype", multitype)
            for profile in PROFILES:
                folder = root / profile
                folder.mkdir()
                flight_dir, epoch_dir = folder / "flight", folder / "epoch-capture"
                flight_dir.mkdir()
                epoch_dir.mkdir()
                setup = _setup(data, bundle, sources)
                invocation = {"stage": "E44.2", "kind": data["fixture"]["model_id"], "profile": profile,
                    "frozen_inputs_sha256": CONTROL_SHA, "source_sha256": sources, "clock": bundle["clock"],
                    "plan_sha256": digest(bundle["plan"]), "terminal_bridge_sha256": authority["canonical_record_sha256"]}
                session = capture.CaptureSession(epoch_dir, invocation, qualifier=lambda: bundle["clock"], terminal=True)
                records: list[dict[str, Any]] = []
                coast_origin: list[str] | None = None
                row: dict[str, Any] | None = None

                def dependency(index: int) -> None:
                    def publish(receipt: dict[str, Any]) -> None:
                        dependency_seen.add((profile, index))
                        raw["native_dependencies"].append(deepcopy(receipt))
                        _write(folder / f"native-dependency-{index:02d}.json", receipt)
                        _write(root / "controlled-ladder-partial.json", raw)

                    calls = constructor_receipts[profile]
                    if len(calls) != len(native_results[profile]) or index >= len(calls):
                        raise ValueError("manufactured native result/constructor call association differs")
                    call = calls[index]
                    if (call["profile"] != profile or call["index"] != index or len(call["native_output_arguments"]) != 2
                            or call["constructor_outputs"] != data["fixture"]["environment_dependencies"]["outputs"]):
                        raise ValueError("manufactured Moon output actual constructor receipt differs")
                    _native_dependency_receipt(native_results[profile][index], profile, index,
                        call["constructor_outputs"], data["fixture"]["body_states_si_hex"]["Moon"], publish)
                with ExitStack() as stack:
                    stack.enter_context(session)

                    def bind(index: int, incoming: list[str]) -> None:
                        nonlocal coast_origin
                        segment = bundle["plan"]["segments"][index]
                        if index == 1:
                            coast_origin = incoming[:3]
                        origin = incoming[:3] if index == 0 else coast_origin
                        assert origin is not None
                        stack.enter_context(session.bind_arc(segment["name"], incoming=incoming, origin=origin,
                            metadata=ladder_workflow.metadata(segment, profile)))

                    bind(0, words((*setup.seed.initial_state_si, setup.seed.initial_mass_kg)))

                    def retain(index: int, record: dict[str, Any]) -> None:
                        assert index == len(records)
                        (flight_dir / f"arc-{index}.json.gz").write_bytes(gzip.compress(encode(record), mtime=0))
                        records.append(deepcopy(record))

                    def checked(index: int, record: dict[str, Any]) -> None:
                        segment = bundle["plan"]["segments"][index]
                        capsule, witnesses = _sealed(epoch_dir, session.evidence(), index)
                        item = {"profile": profile, "segment": segment, "arc": deepcopy(record),
                                "identity": invocation, "capsule": capsule, "epoch_witness": witnesses[-1],
                                "epoch_witnesses": witnesses}
                        raw["observations"].append(item)
                        _write(root / "controlled-ladder-partial.json", raw)
                        dependency(index)
                        proof = ladder_workflow.endpoint(folder, session.evidence(), record, segment, invocation, authority)
                        decision: dict[str, Any] = {"proof": proof}
                        assert proof["qualified_for_next_dispatch"] is True, proof
                        if index:
                            decision["ballistic"] = _ballistic(record, records[0], data["fixture"]["coast_analytic_tolerances"])
                        if records_by_profile:
                            decision["comparison"] = ladder_workflow.compare(records_by_profile[0][index], record, segment)
                            assert decision["comparison"]["passed"], decision
                        _write(folder / f"decision-{index:02d}.json", decision)
                        if index + 1 < len(bundle["plan"]["segments"]):
                            bind(index + 1, record["end"])

                    try:
                        row = ladder_workflow.NativeBoundary.evaluate(setup, bundle["trial"], profile, flight_dir,
                            retain, prefix_check=None, endpoint_check=checked, cancelled=lambda: None)
                        _write(folder / "profile.json", row)
                    finally:
                        primary = sys.exception()
                        _remember_before_cleanup(process, primary, row)
                        for index in range(len(native_results[profile])):
                            if (profile, index) in dependency_seen:
                                continue
                            try:
                                dependency(index)
                            except BaseException as fault:
                                process["dependency_capture_errors"].append(_error(fault))
                                if primary is not None:
                                    primary.add_note("secondary native dependency failure: " + repr(fault))
                                elif row is None or row["error"] is None:
                                    raise
                        _publish_cleanup(folder / "capture.json", session.evidence, process, primary=primary)
                assert row is not None
                if row["error"] is not None and process["first_error"] is None:
                    process["first_error"] = deepcopy(row["error"])
                assert row["status"] == "complete" and row["attempted_arcs"] == 25, row
                assert len(records) == 25 and len(session.evidence()["checks"]) == 75
                records_by_profile.append(records)
        assert process["attempted_native_arcs"] == process["returned_native_arcs"] == 50
        ladder_entry.controlled(raw, expected, bundle, authority)
        _write(root / "controlled-ladder.json", raw)
        return raw
    except BaseException as fault:
        if process["first_error"] is None:
            process["first_error"] = _error(fault)
        _publish_cleanup(root / "first-error.json", lambda: process["first_error"], process, primary=fault)
        raise
    finally:
        primary = sys.exception()
        _remember_before_cleanup(process, primary)
        process.update(elapsed_s=time.monotonic()-start, cpu_s=time.process_time()-cpu,
            maximum_process_rss_to_date_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        try:
            _publish_cleanup(root / "controlled-ladder-partial.json", lambda: raw, process, primary=primary)
        finally:
            _publish_cleanup(root / "process.json", lambda: process, process, primary=sys.exception() or primary)


def _clock_control(folder: Path, data: dict[str, Any], kind: str, segment: dict[str, Any] | None,
                   outside: dict[str, Any] | None, session: capture.CaptureSession,
                   ordinal: int, sources: dict[str, str], authority: dict[str, Any]) -> dict[str, Any]:
    import numpy as np
    from tudatpy.astro.time_representation import Time
    from tudatpy.dynamics import environment_setup, propagation_setup, simulator
    from space_nav.research_native_epoch.terminal import (
        stage_terminal_constructor_argument, stage_terminal_history, stage_terminal_settings,
    )

    state = np.array([float.fromhex(v) for v in data["constant_state_hex"]])
    if outside is None:
        assert segment is not None
        start = float.fromhex(segment["start_epoch_tdb_s_hex"])
        stop = float.fromhex(segment["end_epoch_tdb_s_hex"])
        predecessor = Time(start)
        name = f'{kind}-{segment["name"]}'
    else:
        c = outside["predecessor_constructor"]
        predecessor = Time(c["full_hours"], float.fromhex(c["seconds_into_hour_hex"]))
        start, stop, name = predecessor.to_float(), float.fromhex(outside["scheduled_hex"]), outside["id"]
    identity = {"stage": "E44.2", "kind": CLOCK_METHOD, "frozen_inputs_sha256": CONTROL_SHA,
                "source_sha256": sources, "terminal_bridge_sha256": authority["canonical_record_sha256"]}
    metadata = {"index": ordinal, "segment_index": None if segment is None else segment["index"],
                "profile": PROFILES[0], "start_epoch_tdb_s_hex": start.hex(), "end_epoch_tdb_s_hex": stop.hex(),
                "method_id": CLOCK_METHOD, "kind": kind}
    original_error = None
    with session.bind_arc(name, incoming=data["constant_state_hex"], origin=words((0.0,)*3), metadata=metadata):
        settings = get_profile(PROFILES[0]).settings_for("coast")
        integrator = physical._build_integrator_from_profile("E44-clock-control", "coast", settings)
        stage_terminal_constructor_argument(settings, integrator)
        termination = propagation_setup.propagator.time_termination(stop, terminate_exactly_on_final_condition=True)
        recipe = data["qualification_backend"]
        names, rates = list(recipe["auxiliary_names"]), {}
        coupled = propagation_setup.propagator.mass(names, rates, state, predecessor, integrator, termination)
        backend = {"kind": "source-bound-factory-arguments", "factory": "mass", "settings_type": type(coupled).__name__,
                   "auxiliary_names": names, "mass_rate_models": rates,
                   "initial_state_hex": [float(v).hex() for v in coupled.initial_states.reshape(-1)],
                   "set_integrated_result": coupled.processing_settings.set_integrated_result,
                   "clear_numerical_solution": coupled.processing_settings.clear_numerical_solution,
                   "native_names_and_rates_readback": "unavailable", "source_sha256": recipe["source_sha256"]}
        stage_terminal_settings(coupled, integrator, phase="before")
        if kind == "zero-ode":
            body_settings = environment_setup.BodyListSettings("SSB", "J2000")
            for auxiliary in names:
                body_settings.add_empty_settings(auxiliary)
            bodies = environment_setup.create_system_of_bodies(body_settings)
            process = {"attempted_simulator_calls": 1, "returned_simulator_calls": 0, "first_error": None}
            _write(folder / f"process-{ordinal:02d}.json", process)
            try:
                result = simulator.create_dynamics_simulator(bodies, coupled)
                process["returned_simulator_calls"] = 1
                assert result.integration_completed_successfully is True
                history = result.state_history_time_object
            except BaseException as fault:
                process["first_error"] = _error(fault)
                raise
            finally:
                _write(folder / f"process-{ordinal:02d}.json", process)
        else:
            # Native generator independent of the diagnostic and rational oracle.
            expected = Time(stop)
            eh, er = expected.__getstate__()
            ph, pr = predecessor.__getstate__()
            difference = Time(eh-ph, er-pr)
            scalar_step = difference.to_float()
            endpoint = Time(ph, pr)
            returned = endpoint.__iadd__(scalar_step)
            history = {predecessor: state.copy(), endpoint: state.copy()}
        stage_terminal_settings(coupled, integrator, phase="after")
        keys = sorted(history)
        stage_terminal_history(keys, history)
        gate_fault: BaseException | None = None
        try:
            propagation._exact_native_start_receipt(keys, start, Time, "coast")
            propagation._exact_native_epoch_receipt(keys[0], start)
            try:
                propagation._exact_native_epoch_receipt(keys[-1], stop)
            except ValueError:
                original_error = deepcopy(session.evidence()["first_failure"]["original_error"])
                if outside is None:
                    raise
        except BaseException as fault:
            gate_fault = fault
            raise
        finally:
            # This full raw history publication follows every reached original
            # decision, including refusals. It supplies no replacement key.
            try:
                _write(folder / f"native-history-{ordinal:02d}.json", [
                    {"epoch_tdb_s_hex": key.to_float().hex(),
                     "local_si_hex": [float(v).hex() for v in history[key].reshape(-1)]} for key in keys])
            except BaseException as custody_fault:
                if gate_fault is None:
                    raise
                gate_fault.add_note("secondary native-history custody failure: " + repr(custody_fault))
        if outside is None:
            capsule, witnesses = _sealed(folder / "epoch-capture", session.evidence(), ordinal)
        else:
            capsule, witnesses = None, _checks(folder / "epoch-capture", session.evidence(), ordinal)
    # Extra getters/proofs follow the sealed original endpoint decision.
    if kind == "time":
        assert returned is None and len(keys) == 2
    item = {"segment": segment, "kind": kind, "input": outside, "identity": identity,
            "capsule": capsule, "epoch_witness": witnesses[-1], "epoch_witnesses": witnesses,
            "history": [{"epoch_tdb_s_hex": key.to_float().hex(),
                         "local_si_hex": [float(v).hex() for v in history[key].reshape(-1)]} for key in keys],
            "first_native": capture._snapshot(keys[0]), "end_native": capture._snapshot(keys[-1]),
            "known_predecessor": capture._snapshot(predecessor) if kind == "time" else None,
            "backend": backend, "original_error": original_error}
    _write(folder / f"control-{ordinal:02d}.json", item)
    assert (original_error is None) is (outside is None)
    if outside is not None:
        assert original_error == {"type": "builtins.ValueError", "message": "actual native boundary differs from the scheduled constructor"}
    return item


def _origin_challenge(folder: Path, challenge: str, data: dict[str, Any]) -> dict[str, Any]:
    import numpy as np
    from tudatpy.dynamics import environment, environment_setup

    bodies = environment_setup.create_system_of_bodies(environment_setup.BodyListSettings("SSB", "J2000"))
    env = SimpleNamespace(bodies=bodies)
    origin = tuple(float.fromhex(v) for v in data["fixture"]["initial_state_si_hex"][:3])
    name = propagation._install_constant_arc_origin("E44-origin-control", bodies, 1, origin)
    bound_body, bound_ephemeris = bodies.get(name), bodies.get(name).ephemeris
    binding = propagation._bind_existing_constant_arc_origin("E44-origin-control", env, index=1, origin=origin)

    def facts() -> dict[str, Any]:
        body, ephemeris = bodies.get(name), bodies.get(name).ephemeris
        return {"body_type": f"{type(body).__module__}.{type(body).__qualname__}",
                "ephemeris_type": f"{type(ephemeris).__module__}.{type(ephemeris).__qualname__}",
                "global_frame_origin": bodies.global_frame_origin(), "global_frame_orientation": bodies.global_frame_orientation(),
                "frame_origin": ephemeris.frame_origin, "frame_orientation": ephemeris.frame_orientation,
                "state_si_hex": words(tuple(float(v) for v in ephemeris.cartesian_state(0.0).reshape(-1))),
                "body_is_bound": capture._scalar(body is bound_body), "ephemeris_is_bound": capture._scalar(ephemeris is bound_ephemeris)}

    item = {"id": challenge, "origin_position_m_hex": words(origin),
            "events": ["install", "bind", challenge, "reuse-check"], "before": facts(), "after": None,
            "binding": binding.as_record(), "returned": capture._scalar(None), "original_error": None}
    if challenge == "replaced-body":
        bodies.create_empty_body(name, process_body=True)
        bodies.get(name).ephemeris = bound_ephemeris
    elif challenge == "replaced-ephemeris":
        bodies.get(name).ephemeris = environment.ConstantEphemeris(np.asarray([*origin, 0.0, 0.0, 0.0]),
            reference_frame_origin="SSB", reference_frame_orientation="J2000")
    elif challenge == "changed-constant-word":
        bound_ephemeris.update_constant_state(np.asarray([math.nextafter(origin[0], math.inf), *origin[1:], 0.0, 0.0, 0.0]))
    else:
        assert challenge == "stable-native-wrapper-reuse"
    item["after"] = facts()
    try:
        returned = propagation._validate_constant_arc_origin_binding("E44-origin-control", env, binding, index=1, origin=origin)
        item["returned"] = capture._scalar(returned)
    except TrajectoryRefinementError as fault:
        item["original_error"] = _error(fault)
    _write(folder / f"{challenge}.json", item)
    assert (item["original_error"] is None) is (challenge == "stable-native-wrapper-reuse")
    return item


def check_installed_control_sources(installed: dict[str, str]) -> None:
    """Preserve the native collector's original current-prefix byte assertions."""
    for name, pin in installed.items():
        if hashlib.sha256((Path(sys.prefix) / name).read_bytes()).hexdigest() != pin:
            # Keep the exact original refusal independent of pytest rewriting.
            raise AssertionError(name)


@pytest.mark.parametrize('damage', ['matching', 'changed', 'missing'])
def test_installed_control_source_guard_matches_exact_predicted_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, damage: str,
) -> None:
    """Only a manufactured prefix is selected; the real byte guard executes."""
    path = tmp_path / 'artificial-header'
    pins = {'artificial-header': hashlib.sha256(b'original artificial bytes').hexdigest()}
    if damage != 'missing':
        path.write_bytes(b'changed artificial bytes' if damage == 'changed' else b'original artificial bytes')
    expected = control_source_refusal({'native_control_installed_sha256': pins}, tmp_path)
    original_sys = sys
    original_prefix = sys.prefix
    monkeypatch.setattr(sys.modules[__name__], 'sys', SimpleNamespace(prefix=str(tmp_path)))
    if expected is None:
        assert damage == 'matching'
        check_installed_control_sources(pins)
    else:
        assert damage != 'matching'
        with pytest.raises(expected.error_type) as caught:
            check_installed_control_sources(pins)
        assert type(caught.value) is expected.error_type
        assert str(caught.value) == expected.message
    assert original_sys.prefix == original_prefix


def collect_clock_controls(root: Path, data: dict[str, Any], *, bundle: dict[str, Any],
                           sources: dict[str, str], authority: dict[str, Any],
                           installed_check: Callable[[dict[str, str]], None] = check_installed_control_sources,
                           ) -> dict[str, Any]:
    """Collect separate constant7 Time/zero-ODE ladders and native identity challenges."""
    assert data == controls(bundle)
    _outside(root)
    installed = bundle["native_control_installed_sha256"]
    assert installed == (bundle["prior_E43_qualification"]["terminal_installed_sha256"]
                         | bundle["installed_source_binary_sha256"] | data["installed_dependency_sha256"])
    installed_check(installed)
    raw: dict[str, Any] = {"schema": "ariadna-e44-native-controls-v1", "inputs_sha256": CONTROL_SHA,
        "source_sha256": sources, "installed_sha256": installed, "time_controls": [], "zero_ode_controls": [],
        "outside_time_controls": [], "origin_challenges": []}
    process: dict[str, Any] = {"first_error": None}
    start, cpu = time.monotonic(), time.process_time()
    try:
        for kind, field in (("time", "time_controls"), ("zero-ode", "zero_ode_controls")):
            folder = root / kind
            folder.mkdir()
            (folder / "epoch-capture").mkdir()
            identity = {"stage": "E44.2", "kind": CLOCK_METHOD, "frozen_inputs_sha256": CONTROL_SHA, "source_sha256": sources,
                        "terminal_bridge_sha256": authority["canonical_record_sha256"]}
            with capture.CaptureSession(folder / "epoch-capture", identity, qualifier=lambda: bundle["clock"], terminal=True) as session:
                try:
                    for ordinal, segment in enumerate(data["constant_controls"]):
                        raw[field].append(_clock_control(folder, data, kind, segment, None, session, ordinal, sources, authority))
                        _write(root / "native-controls-partial.json", raw)
                finally:
                    primary = sys.exception()
                    _remember_before_cleanup(process, primary)
                    _publish_cleanup(folder / "capture.json", session.evidence, process, primary=primary)
        for outside in data["outside_time_controls"]:
            folder = root / outside["id"]
            folder.mkdir()
            (folder / "epoch-capture").mkdir()
            identity = {"stage": "E44.2", "kind": CLOCK_METHOD, "frozen_inputs_sha256": CONTROL_SHA, "source_sha256": sources,
                        "terminal_bridge_sha256": authority["canonical_record_sha256"]}
            with capture.CaptureSession(folder / "epoch-capture", identity, qualifier=lambda: bundle["clock"], terminal=False) as session:
                try:
                    raw["outside_time_controls"].append(_clock_control(folder, data, "time", None, outside, session, 0, sources, authority))
                finally:
                    primary = sys.exception()
                    _remember_before_cleanup(process, primary)
                    _publish_cleanup(folder / "capture.json", session.evidence, process, primary=primary)
        origin_dir = root / "origin-challenges"
        origin_dir.mkdir()
        for challenge in data["origin_challenge_ids"]:
            raw["origin_challenges"].append(_origin_challenge(origin_dir, challenge, data))
        _write(root / "native-controls.json", raw)
        return raw
    except BaseException as fault:
        _remember_before_cleanup(process, fault)
        _publish_cleanup(root / "first-error.json", lambda: process["first_error"], process, primary=fault)
        raise
    finally:
        primary = sys.exception()
        _remember_before_cleanup(process, primary)
        process.update(elapsed_s=time.monotonic()-start, cpu_s=time.process_time()-cpu,
            maximum_process_rss_to_date_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        try:
            _publish_cleanup(root / "native-controls-partial.json", lambda: raw, process, primary=primary)
        finally:
            _publish_cleanup(root / "process.json", lambda: process, process, primary=sys.exception() or primary)







@pytest.mark.parametrize("name", ["capture.json", "first-error.json", "controlled-ladder-partial.json", "process.json"])
def test_cleanup_publication_cannot_replace_original_interrupt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str,
) -> None:
    interrupted = KeyboardInterrupt("original gate interruption")
    custody = OSError("secondary publication failure")
    process: dict[str, Any] = {"first_error": None}

    def write(path: Path, value: Any) -> None:
        raise custody

    monkeypatch.setattr(sys.modules[__name__], "_write", write)
    with pytest.raises(KeyboardInterrupt) as caught:
        try:
            raise interrupted
        finally:
            primary = sys.exception()
            _remember_before_cleanup(process, primary)
            _publish_cleanup(tmp_path / name, lambda: {"captured": True}, process, primary=primary)
    assert caught.value is interrupted
    assert process["first_error"] == {"type": "builtins.KeyboardInterrupt", "message": str(interrupted)}
    assert process["publication_errors"] == [{"path": name, "type": "builtins.OSError", "message": str(custody)}]
    assert any("secondary" in note for note in interrupted.__notes__)


def test_cleanup_publication_preserves_returned_controller_first_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = {"type": "TrajectoryRefinementError", "message": "original native refusal", "stage": "departure-burn"}
    row = {"error": first}
    process: dict[str, Any] = {"first_error": None}

    def write(path: Path, value: Any) -> None:
        raise OSError("capture publication failed")

    monkeypatch.setattr(sys.modules[__name__], "_write", write)
    _remember_before_cleanup(process, None, row)
    _publish_cleanup(tmp_path / "capture.json", lambda: {"captured": True}, process, primary=None)
    assert process["first_error"] == first and row == {"error": first}
    assert process["publication_errors"][0]["type"] == "builtins.OSError"


def test_cleanup_publication_without_prior_error_remains_fatal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    custody = OSError("first publication failure")
    process: dict[str, Any] = {"first_error": None}

    def write(path: Path, value: Any) -> None:
        raise custody

    monkeypatch.setattr(sys.modules[__name__], "_write", write)
    with pytest.raises(OSError) as caught:
        _publish_cleanup(tmp_path / "capture.json", lambda: {}, process, primary=None)
    assert caught.value is custody
    assert process["first_error"] == {"type": "builtins.OSError", "message": str(custody)}


def test_moon_output_receipt_associates_successful_actual_factory_call() -> None:
    position, velocity, result = object(), object(), object()
    native_outputs: list[tuple[object, ...]] = []
    receipts: list[dict[str, Any]] = []
    dependencies = SimpleNamespace(relative_position=lambda *args: position, relative_velocity=lambda *args: velocity)

    def factory(*args: Any, **kwargs: Any) -> object:
        native_outputs.append(tuple(kwargs["output_variables"]))
        return result

    for index in range(2):
        assert _record_moon_multitype(factory, dependencies, PROFILES[0], receipts,
                                     object(), object(), object(), object()) is result
        assert receipts[index]["profile"] == PROFILES[0] and receipts[index]["index"] == index
        assert receipts[index]["native_output_arguments"] == native_outputs[index] == (position, velocity)
        assert receipts[index]["constructor_outputs"] == [
            {"factory": "relative_position", "body": "Moon", "relative_body": "SSB"},
            {"factory": "relative_velocity", "body": "Moon", "relative_body": "SSB"}]


def test_moon_output_receipt_is_not_issued_after_factory_cancellation() -> None:
    interrupted = KeyboardInterrupt("stop original multitype")
    receipts: list[dict[str, Any]] = []
    dependencies = SimpleNamespace(relative_position=lambda *args: object(), relative_velocity=lambda *args: object())

    def factory(*args: Any, **kwargs: Any) -> object:
        raise interrupted

    with pytest.raises(KeyboardInterrupt) as caught:
        _record_moon_multitype(factory, dependencies, PROFILES[0], receipts,
                              object(), object(), object(), object())
    assert caught.value is interrupted and receipts == []


@pytest.mark.parametrize("refusal", [None, "count", "key", "words"])
def test_native_dependency_receipt_binds_actual_rows_and_preserves_refusals(
    monkeypatch: pytest.MonkeyPatch, refusal: str | None,
) -> None:
    def snapshot(key: float) -> dict[str, Any]:
        return {"status": "exact", "type": "artificial.Clock", "full_periods": 0,
                "seconds_into_period_hex": key.hex()}

    monkeypatch.setattr(capture, "_snapshot", snapshot)
    keys = [1.0, 2.0, 3.0]
    dependent = {key: (0.0,)*6 for key in keys}
    if refusal == "count":
        dependent.pop(2.0)
    elif refusal == "key":
        dependent[2.5] = dependent.pop(2.0)
    elif refusal == "words":
        dependent[2.0] = (1.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    simulator = SimpleNamespace(state_history_time_object=dict.fromkeys(keys),
                                dependent_variable_history_time_object=dependent)
    published: list[dict[str, Any]] = []
    outputs = [{"factory": "relative_position", "body": "Moon", "relative_body": "SSB"},
               {"factory": "relative_velocity", "body": "Moon", "relative_body": "SSB"}]

    def collect() -> dict[str, Any]:
        return _native_dependency_receipt(simulator, PROFILES[0], 0, outputs, words((0.0,)*6),
                                          lambda receipt: published.append(deepcopy(receipt)))

    if refusal is None:
        receipt = collect()
        assert receipt == published[0]
        assert receipt["state_history_count"] == len(receipt["history"]) == 3
        assert receipt["state_native_keys"] == [row["native"] for row in receipt["history"]]
    else:
        with pytest.raises(ValueError, match="manufactured Moon output"):
            collect()
    assert len(published) == 1 and published[0]["constructor_outputs"] == outputs
    assert published[0]["state_history_count"] == 3


def test_native_dependency_receipt_retains_partial_before_propagating_cancellation() -> None:
    interrupted = KeyboardInterrupt("stop original output getter")
    published: list[dict[str, Any]] = []

    class Simulator:
        @property
        def state_history_time_object(self) -> dict[Any, Any]:
            raise interrupted

        @property
        def dependent_variable_history_time_object(self) -> dict[Any, Any]:
            raise AssertionError("later native getter reached")

    with pytest.raises(KeyboardInterrupt) as caught:
        _native_dependency_receipt(Simulator(), PROFILES[0], 0, [], words((0.0,)*6),
                                   lambda receipt: published.append(deepcopy(receipt)))
    assert caught.value is interrupted and len(published) == 1
    assert published[0]["state_history_count"] is None and published[0]["history"] == []
    assert published[0]["state_native_keys"] == []


@pytest.mark.parametrize("mode", ["default", "keyword", "positional"])
def test_moon_output_constructor_forwards_original_native_arguments(mode: str) -> None:
    children, integrator, epoch, termination, processing = [object() for _ in range(5)]
    position, velocity, result = object(), object(), object()
    events: list[tuple[str, object, object]] = []
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    def setting(name: str, output: object) -> Callable[[str, str], object]:
        def make(body: str, relative_body: str) -> object:
            events.append((name, body, relative_body))
            return output
        return make

    dependencies = SimpleNamespace(relative_position=setting("position", position),
                                   relative_velocity=setting("velocity", velocity))

    def factory(*args: Any, **kwargs: Any) -> object:
        calls.append((args, kwargs))
        return result

    outputs: list[object] = []
    args = (children, integrator, epoch, termination)
    kwargs = {"processing_settings": processing}
    if mode == "keyword":
        kwargs["output_variables"] = outputs
    elif mode == "positional":
        args += (outputs, processing)
        kwargs = {}
    assert _multitype_with_moon_outputs(factory, dependencies, *args, **kwargs) is result
    actual, keywords = calls[0]
    assert len(calls) == 1 and all(a is b for a, b in zip(actual[:4], args[:4], strict=True))
    if mode == "positional":
        assert len(actual) == 6 and actual[5] is processing and keywords == {}
        assert actual[4] == [position, velocity]
    else:
        assert len(actual) == 4 and keywords["processing_settings"] is processing
        assert keywords["output_variables"] == [position, velocity]
    assert outputs == []
    assert events == [("position", "Moon", "SSB"), ("velocity", "Moon", "SSB")]


def test_moon_output_constructor_cancellation_prevents_factory_dispatch() -> None:
    fault = KeyboardInterrupt("stop original output constructor")
    events: list[str] = []

    def position(*args: Any) -> object:
        events.append("position")
        raise fault

    def velocity(*args: Any) -> object:
        events.append("velocity")
        raise AssertionError("later output constructor dispatched")

    def factory(*args: Any, **kwargs: Any) -> object:
        events.append("factory")
        raise AssertionError("native multitype dispatched after cancellation")

    with pytest.raises(KeyboardInterrupt) as caught:
        _multitype_with_moon_outputs(factory, SimpleNamespace(relative_position=position, relative_velocity=velocity),
                                    object(), object(), object(), object())
    assert caught.value is fault and events == ["position"]


@pytest.mark.parametrize("outputs", [[object()], None])
def test_moon_output_constructor_refuses_unfrozen_existing_outputs(outputs: Any) -> None:
    def unavailable(*args: Any, **kwargs: Any) -> object:
        raise AssertionError("constructor should not be reached")

    with pytest.raises(ValueError, match="original empty output list"):
        _multitype_with_moon_outputs(unavailable, SimpleNamespace(relative_position=unavailable),
                                    object(), object(), object(), object(), output_variables=outputs)


@pytest.mark.parametrize(("error_type", "identifier"), [
    (TrajectoryRefinementError, "space_nav.errors.TrajectoryRefinementError"),
    (ValueError, "builtins.ValueError"),
    (KeyboardInterrupt, "builtins.KeyboardInterrupt"),
    (SystemExit, "builtins.SystemExit"),
])
def test_error_serializer_preserves_qualified_type_and_original_exception(
    error_type: type[BaseException], identifier: str,
) -> None:
    fault = error_type("original refusal")
    cause = RuntimeError("original cause")
    fault.__cause__ = cause
    assert _error(fault) == {"type": identifier, "message": "original refusal"}
    assert type(fault) is error_type and fault.__cause__ is cause and str(fault) == "original refusal"


def test_clock_control_cancellation_stops_before_later_origin_challenges(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise only collector control flow with an artificial evaluator boundary."""
    bundle = checkpoint_operands(ROOT, controlled=True)
    data = controls(bundle)
    interrupted = KeyboardInterrupt("stop original challenge")
    reached: list[str] = []
    clock_calls: list[tuple[str, int]] = []

    class Session:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        def __enter__(self) -> Session:
            return self

        def __exit__(self, kind: Any, fault: Any, traceback: Any) -> None:
            pass

        def evidence(self) -> dict[str, Any]:
            return {"artificial_control_flow_only": True}

    def clock(*args: Any, **kwargs: Any) -> dict[str, Any]:
        clock_calls.append((args[2], args[6]))
        return {"artificial_control_flow_only": True}

    def origin(folder: Path, challenge: str, inputs: dict[str, Any]) -> dict[str, Any]:
        assert inputs is data
        reached.append(challenge)
        if challenge == "replaced-body":
            raise interrupted
        return {"id": challenge, "artificial_control_flow_only": True}

    module = sys.modules[__name__]
    monkeypatch.setattr(capture, "CaptureSession", Session)
    monkeypatch.setattr(module, "_clock_control", clock)
    monkeypatch.setattr(module, "_origin_challenge", origin)
    source_refusal = control_source_refusal(bundle, Path(sys.prefix))
    installed_check = check_installed_control_sources
    if source_refusal is not None:
        assert_exact_refusal(lambda: check_installed_control_sources(bundle['native_control_installed_sha256']),
                             source_refusal)

        def artificial_source_boundary(installed: dict[str, str]) -> None:
            assert installed == bundle['native_control_installed_sha256']

        installed_check = artificial_source_boundary
    folder = tmp_path / "artificial-cancellation-only"
    with pytest.raises(KeyboardInterrupt) as caught:
        collect_clock_controls(folder, data, bundle=bundle, sources={},
                               authority={"canonical_record_sha256": "a"*64}, installed_check=installed_check)
    assert caught.value is interrupted
    assert reached == data["origin_challenge_ids"][:2]
    assert len(clock_calls) == 50
    expected = {"type": "builtins.KeyboardInterrupt", "message": "stop original challenge"}
    assert read(folder / "first-error.json") == expected
    assert read(folder / "process.json")["first_error"] == expected
    partial = read(folder / "native-controls-partial.json")
    assert [item["id"] for item in partial["origin_challenges"]] == data["origin_challenge_ids"][:1]


def test_frozen_checkpoint_native_fixture_is_explicit_and_separate() -> None:
    bundle = checkpoint_operands(ROOT, controlled=True)
    assert_frozen_fixture(bundle)


def assert_frozen_fixture(bundle: dict[str, Any]) -> None:
    """Keep all original frozen manufactured-fixture assertions."""
    data = controls(bundle)
    assert len(data["constant_controls"]) == 24 and len(data["constant_state_hex"]) == 7
    assert data["fixture"]["forces"]["burn"] == "thrust_from_engine:departure-main"
    assert data["fixture"]["forces"]["coast"] == "empty-acceleration-models"
    assert data["fixture"]["physical_validation"] is False


@pytest.mark.archive
def test_strict_historical_checkpoint_native_fixture_positive() -> None:
    assert_frozen_fixture(ladder_workflow.NativeBoundary.saved(ROOT))


@pytest.mark.archive
@pytest.mark.skipif(platform.system() != "Darwin" or platform.machine() != "arm64", reason="pinned native Time ABI")
def test_frozen_checkpoint_clock_and_actual_controller_qualification(tmp_path: Path) -> None:
    """Replay only in the historical E44 source scope; current qualification is E45."""
    bundle = ladder_workflow.NativeBoundary.saved(ROOT)
    data = controls(bundle)
    expected = ladder_entry.inventory(ROOT, ladder_workflow.NativeBoundary(), bundle)
    authority = ladder_entry.bridge(bundle["prior_E43_qualification"]["terminal_bridge"], bundle)
    clock = collect_clock_controls(tmp_path / "clock-controls", data, bundle=bundle, sources=expected["inputs"]["sources"], authority=authority)
    from space_nav.research_native_epoch.ladder_controls_audit import audit_controls
    verdict = audit_controls(clock, expected_inputs=data, expected_inputs_sha256=CONTROL_SHA,
                             expected_source_sha256=expected["inputs"]["sources"],
                             expected_installed_sha256=bundle["native_control_installed_sha256"], bridge_qualification=authority)
    _write(tmp_path / "clock-controls-audit.json", verdict)
    assert verdict["qualified"], verdict
    collect_controlled(tmp_path / "actual-controller", data, expected=expected, bundle=bundle, authority=authority)

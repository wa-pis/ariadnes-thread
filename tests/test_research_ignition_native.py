"""Fixed-plan full-volume manufactured qualification; native execution is explicit.

Current-source inventory is descriptive. Historical E45 mission admission stays
separately restrictive when a later campaign changes executable sources.

Constant-seven clock controls and the actual nonzero-thrust controller are
separate.  Every raw observation is a lossless per-ordinal file; only one
native simulator and constructor argument tuple remain live between callbacks.
"""
from __future__ import annotations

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
import tarfile
import time
from types import SimpleNamespace
from typing import Any

import pytest

import test_research_checkpoint_native as original
from space_nav import research_propagation as propagation, trajectory as physical
from space_nav.errors import TrajectoryRefinementError
from space_nav.models import SpacecraftSpec
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest, words
from space_nav.research_e37.inputs import PROFILES
from space_nav.research_native_epoch import capture, ignition_audit, ignition_flight
from space_nav.research_native_epoch.ignition_contract import CONTROL_INPUTS_PATH, CONTROL_INPUTS_SHA256
from space_nav.research_precision_profiles import get_profile

ROOT = Path(__file__).resolve().parents[1]
CONTROL_SHA = CONTROL_INPUTS_SHA256
CLOCK_METHOD = "e45-constant-seven-clock-control-v1"


def _error(fault: BaseException) -> dict[str, str]:
    return original._error(fault)


def _write(path: Path, value: Any) -> None:
    path.write_bytes(encode(value))


def _write_gzip(path: Path, value: Any) -> dict[str, Any]:
    """Publish once and authenticate the exact compressed observation bytes."""
    data = gzip.compress(encode(value), mtime=0)
    with path.open("xb") as stream:
        stream.write(data)
    assert not path.is_symlink() and path.read_bytes() == data
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def controls(bundle: dict[str, Any]) -> dict[str, Any]:
    raw = (ROOT / CONTROL_INPUTS_PATH).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == CONTROL_SHA
    data = json.loads(raw)
    assert data == bundle["native_control_inputs"]
    assert data["schema"] == "ariadna-e45-frozen-ignition-controls-v1"
    assert data["plan_sha256"] == digest(bundle["plan"])
    fixture = original.fixture_contract(bundle)
    fixture["model_id"] = "manufactured-tnw-thrust-ballistic-ignition-rebaseline-v1"
    assert data["fixture"] == fixture
    return data


def _checks(folder: Path, view: dict[str, Any], ordinal: int) -> list[dict[str, Any]]:
    assert view["arc_ordinal"] == ordinal and len(view["checks"]) == 3
    checks = []
    for item in view["checks"]:
        path = folder / item["path"]
        data = path.read_bytes()
        assert not path.is_symlink() and hashlib.sha256(data).hexdigest() == item["sha256"]
        check = json.loads(data)
        assert check["scope"]["arc_ordinal"] == ordinal
        checks.append(check)
    assert [(item["kind"], item["scope"]["boundary"]) for item in checks] == [
        ("native-start", "start"), ("exact-receipt", "start"), ("exact-receipt", "end")]
    return checks


def _sealed(folder: Path, view: dict[str, Any], ordinal: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    assert view["arc_ordinal"] == ordinal
    receipt, = view["terminal"]["capsules"]
    assert receipt["ordinal"] == ordinal
    path = folder / receipt["path"]
    data = path.read_bytes()
    assert not path.is_symlink() and hashlib.sha256(data).hexdigest() == receipt["sha256"]
    witnesses = _checks(folder, view, ordinal)
    assert receipt["epoch_ordinal"] == witnesses[-1]["ordinal"]
    return json.loads(data), witnesses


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


def _clock_control(folder: Path, data: dict[str, Any], kind: str, segment: dict[str, Any] | None,
                   outside: dict[str, Any] | None, session: capture.CaptureSession,
                   ordinal: int, sources: dict[str, str], authority: dict[str, Any], profile: str) -> dict[str, Any]:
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
    identity = {"stage": "E45.2", "kind": CLOCK_METHOD, "frozen_inputs_sha256": CONTROL_SHA,
                "source_sha256": sources, "terminal_bridge_sha256": authority["canonical_record_sha256"]}
    metadata = {"index": ordinal, "segment_index": None if segment is None else segment["index"],
                "profile": profile, "start_epoch_tdb_s_hex": start.hex(), "end_epoch_tdb_s_hex": stop.hex(),
                "method_id": CLOCK_METHOD, "kind": kind}
    original_error = None
    with session.bind_arc(name, incoming=data["constant_state_hex"], origin=words((0.0,)*3), metadata=metadata):
        settings = get_profile(profile).settings_for("coast")
        integrator = physical._build_integrator_from_profile("E45-clock-control", "coast", settings)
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
                primary = sys.exception()
                original._remember_before_cleanup(process, primary)
                original._publish_cleanup(folder / f"process-{ordinal:02d}.json", lambda: process,
                                          process, primary=primary)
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
                original_error = deepcopy(_checks(folder / "epoch-capture", session.sealed_arc(ordinal), ordinal)[-1]["original_error"])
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
            capsule, witnesses = _sealed(folder / "epoch-capture", session.sealed_arc(ordinal), ordinal)
        else:
            capsule, witnesses = None, _checks(folder / "epoch-capture", session.sealed_arc(ordinal), ordinal)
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
    assert (original_error is None) is (outside is None)
    if outside is not None:
        assert original_error == {"type": "builtins.ValueError", "message": "actual native boundary differs from the scheduled constructor"}
    return item



def _admit_primitive(
    folder: Path, item: dict[str, Any], *, kind: str, ordinal: int, segment: dict[str, Any] | None,
    outside: dict[str, Any] | None, profile: str, frozen: dict[str, Any], sources: dict[str, str],
    authority: dict[str, Any],
) -> None:
    """Audit the already published primitive before any following native work."""
    from space_nav.research_native_epoch.ignition_controls_audit import audit_primitive

    proof = audit_primitive(item, kind=kind, ordinal=ordinal, segment=segment, outside=outside,
        profile=profile, frozen=frozen, frozen_sha256=CONTROL_SHA, sources=sources, bridge=authority)
    _write(folder / f"proof-{ordinal:04d}.json", proof)
    assert proof["qualified"] is True, proof


def _origin_challenge(folder: Path, challenge: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    import numpy as np
    from tudatpy.dynamics import environment, environment_setup

    bodies = environment_setup.create_system_of_bodies(environment_setup.BodyListSettings("SSB", "J2000"))
    env = SimpleNamespace(bodies=bodies)
    slot, allow, name_id = challenge["slot"], challenge["allow_transit_origin"], challenge["id"]
    origin = tuple(float.fromhex(v) for v in data["fixture"]["initial_state_si_hex"][:3])
    name = propagation._install_constant_arc_origin("E45-origin-control", bodies, slot, origin)
    bound_body, bound_ephemeris = bodies.get(name), bodies.get(name).ephemeris

    def facts() -> dict[str, Any]:
        body, ephemeris = bodies.get(name), bodies.get(name).ephemeris
        return {"body_type": f"{type(body).__module__}.{type(body).__qualname__}",
                "ephemeris_type": f"{type(ephemeris).__module__}.{type(ephemeris).__qualname__}",
                "global_frame_origin": bodies.global_frame_origin(), "global_frame_orientation": bodies.global_frame_orientation(),
                "frame_origin": ephemeris.frame_origin, "frame_orientation": ephemeris.frame_orientation,
                "state_si_hex": words(tuple(float(v) for v in ephemeris.cartesian_state(0.0).reshape(-1))),
                "body_is_bound": capture._scalar(body is bound_body), "ephemeris_is_bound": capture._scalar(ephemeris is bound_ephemeris)}

    item = {"id": name_id, "slot": slot, "allow_transit_origin": allow,
            "origin_position_m_hex": words(origin), "events": ["install"], "before": facts(), "after": None,
            "binding": None, "returned": capture._scalar(None), "original_error": None}
    try:
        binding = propagation._bind_existing_constant_arc_origin(
            "E45-origin-control", env, index=slot, origin=origin, allow_transit_origin=allow)
    except TrajectoryRefinementError as fault:
        item["events"].append("bind-refusal")
        item["original_error"] = original._error(fault)
        item["after"] = facts()
        assert name_id == "default-slot3-refused"
        return item
    item["binding"] = binding.as_record()
    item["events"].extend(["bind", name_id, "reuse-check"])
    if name_id == "replaced-body":
        bodies.create_empty_body(name, process_body=True)
        bodies.get(name).ephemeris = bound_ephemeris
    elif name_id == "replaced-ephemeris":
        bodies.get(name).ephemeris = environment.ConstantEphemeris(np.asarray([*origin, 0.0, 0.0, 0.0]),
            reference_frame_origin="SSB", reference_frame_orientation="J2000")
    elif name_id == "changed-constant-word":
        bound_ephemeris.update_constant_state(np.asarray([math.nextafter(origin[0], math.inf), *origin[1:], 0.0, 0.0, 0.0]))
    else:
        assert name_id == "stable-native-wrapper-reuse"
    item["after"] = facts()
    try:
        result = propagation._validate_constant_arc_origin_binding(
            "E45-origin-control", env, binding, index=slot, origin=origin, allow_transit_origin=allow)
        item["returned"] = capture._scalar(result)
    except TrajectoryRefinementError as fault:
        item["original_error"] = original._error(fault)
    assert (item["original_error"] is None) is (name_id == "stable-native-wrapper-reuse")
    return item


def _ballistic(record: dict[str, Any], tolerance: dict[str, Any]) -> dict[str, Any]:
    """Analytic uniform motion from each actual accepted segment entry, in SI."""
    initial = [Fraction(float.fromhex(v)) for v in record["entry"]]
    at = Fraction(float.fromhex(record["segment"]["start_epoch_tdb_s_hex"]))
    position = velocity = 0.0
    for row in record["history"]:
        dt = Fraction(float.fromhex(row["epoch"])) - at
        state = [float.fromhex(v) for v in row["vehicle"]]
        expected = [float(initial[i] + initial[i+3]*dt) for i in range(3)]
        position = max(position, math.dist(state[:3], expected))
        velocity = max(velocity, math.dist(state[3:6], [float(v) for v in initial[3:6]]))
        assert row["vehicle"][-1] == record["entry"][-1]
    assert position <= tolerance["position_m"] and velocity <= tolerance["velocity_m_s"], (position, velocity)
    return {"maximum_position_m": position, "maximum_velocity_m_s": velocity, "mass_words_exact": True,
            "reference": "each-actual-accepted-segment-entry", "global_burn_tail_difference": "not-an-acceptance-gate"}


def _record_constructor(
    factory: Any, dependent_variable: Any, pending: dict[str, Any], profile: str, index: int,
    *args: Any, **kwargs: Any,
) -> Any:
    """Retain only the current successful actual native constructor arguments."""
    assert not pending, "previous native/constructor references were not consumed"

    def forwarded(*actual: Any, **keywords: Any) -> Any:
        result = factory(*actual, **keywords)
        outputs = actual[4] if len(actual) > 4 else keywords["output_variables"]
        pending.update(profile=profile, index=index, outputs=tuple(outputs),
            constructor_outputs=[{"factory": name, "body": "Moon", "relative_body": "SSB"}
                                 for name in ("relative_position", "relative_velocity")])
        return result

    return original._multitype_with_moon_outputs(forwarded, dependent_variable, *args, **kwargs)


def _controller_profiles(root: Path, data: dict[str, Any], bundle: dict[str, Any], sources: dict[str, str],
                         authority: dict[str, Any], process: dict[str, Any],
                         profiles: list[dict[str, Any]], *, dynamic: bool = False,
                         stop_after: int | None = None) -> list[dict[str, Any]]:
    from tudatpy.dynamics import propagation_setup
    from space_nav.research_native_epoch.ignition_contract import CONTINUATION_METHOD_ID

    assert stop_after is None or dynamic and type(stop_after) is int and 0 < stop_after < len(bundle["plan"]["segments"])
    expected_count = len(bundle["plan"]["segments"]) if stop_after is None else stop_after
    reference: list[dict[str, Any]] = []
    pending: dict[str, Any] = {}
    active_profile, active_index = "", 0
    original_native = physical._run_native_arc
    original_multitype = propagation_setup.propagator.multitype

    def multitype(*args: Any, **kwargs: Any) -> Any:
        result = _record_constructor(original_multitype, propagation_setup.dependent_variable,
                                     pending, active_profile, active_index, *args, **kwargs)
        _write(root / active_profile / f"multitype-call-{active_index:04d}.json",
               {key: pending[key] for key in ("profile", "index", "constructor_outputs")})
        return result

    def run_native(budget: Any, *args: Any, **kwargs: Any) -> Any:
        before = budget.native_arc_propagations
        try:
            result = original_native(budget, *args, **kwargs)
            process["returned_native_arcs"] += 1
            assert pending["profile"] == active_profile and pending["index"] == active_index
            assert "simulator" not in pending
            pending["simulator"] = result
            return result
        except BaseException as fault:
            original._remember_before_cleanup(process, fault)
            raise
        finally:
            process["attempted_native_arcs"] += budget.native_arc_propagations - before

    def forces(candidate: str, env: Any, *, burn_id: str | None) -> Any:
        assert candidate == data["fixture"]["candidate_id"] and burn_id in ("departure", None)
        requested = {} if burn_id is None else {physical.SPACECRAFT_BODY_NAME: [
            propagation_setup.acceleration.thrust_from_engine("departure-main")]}
        return propagation_setup.create_acceleration_models(env.bodies,
            {physical.SPACECRAFT_BODY_NAME: requested}, [physical.SPACECRAFT_BODY_NAME], ["SSB"])

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(physical, "_build_arc_force_models", forces)
        patch.setattr(physical, "_run_native_arc", run_native)
        patch.setattr(propagation_setup.propagator, "multitype", multitype)
        for profile in PROFILES:
            active_profile = profile
            active_index = 0
            folder = root / profile
            folder.mkdir()
            flight_dir, epoch_dir = folder / "flight", folder / "epoch-capture"
            flight_dir.mkdir()
            epoch_dir.mkdir()
            setup = _setup(data, bundle, sources)
            invocation = {"stage": "E45.2", "kind": data["fixture"]["model_id"], "profile": profile,
                "frozen_inputs_sha256": CONTROL_SHA, "source_sha256": sources, "clock": bundle["clock"],
                "plan_sha256": digest(bundle["plan"]), "terminal_bridge_sha256": authority["canonical_record_sha256"]}
            if dynamic:
                invocation["method_id"] = CONTINUATION_METHOD_ID
            profile_item = {"profile": profile, "identity": invocation, "controller_row": None, "observations": []}
            profiles.append(profile_item)
            session = capture.CaptureSession(epoch_dir, invocation, qualifier=lambda: bundle["clock"], terminal=True)
            current_scope: Any = None
            origins: dict[int, list[str]] = {}
            row: dict[str, Any] | None = None
            count = 0

            def bind(index: int, incoming: list[str]) -> None:
                nonlocal current_scope, active_index
                if current_scope is not None:
                    current_scope.__exit__(None, None, None)
                active_index = index
                segment = bundle["plan"]["segments"][index]
                slot = segment["origin_slot"]
                if slot not in origins:
                    origins[slot] = incoming[:3]
                metadata = ignition_audit.metadata(segment, profile)
                if dynamic:
                    metadata = ignition_audit.metadata(segment, profile, method_id=CONTINUATION_METHOD_ID)
                current_scope = session.bind_arc(segment["name"], incoming=incoming, origin=origins[slot],
                                                metadata=metadata)
                current_scope.__enter__()

            def dependency(index: int) -> dict[str, Any]:
                current = dict(pending)
                pending.clear()  # A failed observer is retained once, never retried during cleanup.
                assert current["profile"] == profile and current["index"] == index
                assert len(current["outputs"]) == 2 and "simulator" in current
                receipt: dict[str, Any] = {}

                def publish(value: dict[str, Any]) -> None:
                    receipt.update(value)
                    _write(folder / f"native-dependency-{index:04d}.json", value)

                original._native_dependency_receipt(current["simulator"], profile, index,
                    current["constructor_outputs"], data["fixture"]["body_states_si_hex"]["Moon"], publish)
                return receipt

            def retain(index: int, record: dict[str, Any]) -> None:
                nonlocal count
                assert index == count
                _write_gzip(flight_dir / f"arc-{index}.json.gz", record)
                count += 1

            def checked(index: int, record: dict[str, Any]) -> None:
                segment = bundle["plan"]["segments"][index]
                view = session.sealed_arc(index)
                capsule, witnesses = _sealed(epoch_dir, view, index)
                native_dependency = dependency(index)
                item = {"profile": profile, "segment": segment, "arc": record, "identity": invocation,
                        "capsule": capsule, "epoch_witnesses": witnesses, "native_dependency": native_dependency}
                path = folder / f"observation-{index:04d}.json.gz"
                published = _write_gzip(path, item)
                profile_item["observations"].append({"index": index, "path": str(path.relative_to(root)),
                                                      "sha256": published["sha256"]})
                proof, _, _ = ignition_audit.endpoint(folder, view, record, segment, invocation, authority,
                    **({"admitted_plan": bundle["plan"]} if dynamic else {}))
                decision: dict[str, Any] = {"proof": proof}
                assert proof["qualified_for_next_dispatch"] is True, proof
                if index:
                    decision["ballistic"] = _ballistic(record, data["fixture"]["coast_analytic_tolerances"])
                if profile == PROFILES[1]:
                    assert reference[index]["index"] == index
                    decision["comparison"] = ignition_audit.compare(record["end"], reference[index]["end"])
                    assert decision["comparison"]["passed"], decision
                else:
                    # Bound to observation bytes verified at publication; raw
                    # histories and all native references remain only on disk.
                    reference.append({"index": index, "path": str(path.relative_to(root)),
                                      "sha256": published["sha256"], "end": list(record["end"])})
                _write(folder / f"decision-{index:04d}.json", decision)
                if stop_after is not None and index + 1 == stop_after:
                    raise ValueError("manufactured dynamic-prefix stop after admitted endpoint")
                if index + 1 < len(bundle["plan"]["segments"]):
                    bind(index + 1, record["end"])

            with session:
                try:
                    bind(0, words((*setup.seed.initial_state_si, setup.seed.initial_mass_kg)))
                    evaluator = ignition_flight.evaluate_trial if dynamic else ignition_flight.evaluate
                    row = evaluator(setup, bundle["trial"], profile, flight_dir,
                        retain, prefix_check=None, endpoint_check=checked, cancelled=lambda: None)
                    profile_item["controller_row"] = row
                    _write(folder / "profile.json", row)
                finally:
                    primary = sys.exception()
                    original._remember_before_cleanup(process, primary, row)
                    if "simulator" in pending:
                        try:
                            dependency(active_index)
                        except BaseException as fault:
                            process["dependency_capture_errors"].append(original._error(fault))
                            if primary is not None:
                                primary.add_note("secondary native dependency failure: " + repr(fault))
                            elif process["first_error"] is None:
                                raise
                    pending.clear()
                    try:
                        original._publish_cleanup(folder / "capture.json", session.evidence, process, primary=primary)
                    finally:
                        if current_scope is not None:
                            current_scope.__exit__(None, None, None)
                            current_scope = None
            assert row is not None and row["attempted_arcs"] == expected_count, row
            if stop_after is None:
                assert row["status"] == "complete", row
            else:
                assert row["status"] == "blocked" and row["error"]["type"] == "ValueError", row
                assert row["error"]["message"] == "manufactured dynamic-prefix stop after admitted endpoint", row
            assert count == len(profile_item["observations"]) == expected_count
    assert process["attempted_native_arcs"] == process["returned_native_arcs"] == 2*expected_count
    return profiles


def collect(root: Path, data: dict[str, Any], *, expected: dict[str, Any],
            bundle: dict[str, Any], authority: dict[str, Any]) -> dict[str, Any]:
    """Collect prospectively frozen controls once; preserve every failed prefix."""
    assert data == controls(bundle)
    original._outside(root)
    installed, sources = bundle["native_control_installed_sha256"], expected["inputs"]["sources"]
    for name, pin in installed.items():
        assert hashlib.sha256((Path(sys.prefix) / name).read_bytes()).hexdigest() == pin
    collector_sources = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in (
        "tests/test_research_ignition_native.py", "tests/test_research_checkpoint_native.py")}
    manifest: dict[str, Any] = {"schema": "ariadna-e45-controlled-native-pack-v1", "frozen_inputs_sha256": CONTROL_SHA,
        "plan_sha256": digest(bundle["plan"]), "source_sha256": sources, "installed_sha256": installed,
        "collector_source_sha256": collector_sources, "files": {}, "profiles": [], "primitive_controls": [], "origin_controls": []}
    process: dict[str, Any] = {"attempted_native_arcs": 0, "returned_native_arcs": 0, "first_error": None,
                              "dependency_capture_errors": [], "primitive_controls": 0}
    start, cpu = time.monotonic(), time.process_time()
    try:
        for profile in PROFILES:
            for kind in ("time", "zero-ode"):
                folder = root / f"{profile}-{kind}"
                folder.mkdir()
                (folder / "epoch-capture").mkdir()
                identity = {"stage": "E45.2", "kind": CLOCK_METHOD, "frozen_inputs_sha256": CONTROL_SHA,
                    "source_sha256": sources, "terminal_bridge_sha256": authority["canonical_record_sha256"]}
                with capture.CaptureSession(folder / "epoch-capture", identity, qualifier=lambda: bundle["clock"], terminal=True) as session:
                    try:
                        for ordinal, segment in enumerate(bundle["plan"]["segments"][1:]):
                            item = _clock_control(folder, data, kind, segment, None, session, ordinal, sources, authority, profile)
                            published = _write_gzip(folder / f"control-{ordinal:04d}.json.gz", item)
                            manifest["primitive_controls"].append({"kind": kind, "profile": profile, "index": segment["index"],
                                "path": str(Path(published["path"]).relative_to(root)), "sha256": published["sha256"]})
                            process["primitive_controls"] += 1
                            _admit_primitive(folder, item, kind=kind, ordinal=ordinal, segment=segment,
                                outside=None, profile=profile, frozen=data, sources=sources, authority=authority)
                    finally:
                        primary = sys.exception()
                        original._remember_before_cleanup(process, primary)
                        original._publish_cleanup(folder / "capture.json", session.evidence, process, primary=primary)
        for outside in data["outside_time_controls"]:
            folder = root / outside["id"]
            folder.mkdir()
            (folder / "epoch-capture").mkdir()
            identity = {"stage": "E45.2", "kind": CLOCK_METHOD, "frozen_inputs_sha256": CONTROL_SHA,
                "source_sha256": sources, "terminal_bridge_sha256": authority["canonical_record_sha256"]}
            with capture.CaptureSession(folder / "epoch-capture", identity, qualifier=lambda: bundle["clock"], terminal=False) as session:
                try:
                    item = _clock_control(folder, data, "time", None, outside, session, 0, sources, authority, PROFILES[0])
                    published = _write_gzip(folder / "control.json.gz", item)
                    manifest["primitive_controls"].append({"kind": "time", "profile": PROFILES[0], "index": None,
                        "id": outside["id"], "path": str(Path(published["path"]).relative_to(root)), "sha256": published["sha256"]})
                    process["primitive_controls"] += 1
                    _admit_primitive(folder, item, kind="time", ordinal=0, segment=None,
                        outside=outside, profile=PROFILES[0], frozen=data, sources=sources, authority=authority)
                finally:
                    primary = sys.exception()
                    original._remember_before_cleanup(process, primary)
                    original._publish_cleanup(folder / "capture.json", session.evidence, process, primary=primary)
        origin_dir = root / "origin-controls"
        origin_dir.mkdir()
        for challenge in data["origin_challenge_ids"]:
            item = _origin_challenge(origin_dir, challenge, data)
            published = _write_gzip(origin_dir / f'{challenge["slot"]}-{challenge["id"]}.json.gz', item)
            manifest["origin_controls"].append({**challenge, "path": str(Path(published["path"]).relative_to(root)),
                                                 "sha256": published["sha256"]})
        _controller_profiles(root, data, bundle, sources, authority, process, manifest["profiles"])
    except BaseException as fault:
        original._remember_before_cleanup(process, fault)
        original._publish_cleanup(root / "first-error.json", lambda: process["first_error"], process, primary=fault)
        raise
    finally:
        primary = sys.exception()
        original._remember_before_cleanup(process, primary)
        process.update(elapsed_s=time.monotonic()-start, cpu_s=time.process_time()-cpu,
            maximum_process_rss_to_date_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        try:
            original._publish_cleanup(root / "process.json", lambda: process, process, primary=primary)
        finally:
            original._publish_cleanup(root / "manifest-partial.json", lambda: manifest, process,
                                      primary=sys.exception() or primary)
    for path in sorted(root.rglob("*")):
        assert not path.is_symlink()
        if path.is_file():
            raw = path.read_bytes()
            manifest["files"][str(path.relative_to(root))] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    _write(root / "manifest.json", manifest)
    return manifest


def pack(root: Path, archive: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    """Losslessly archive closed regular files, with manifest as first member."""
    assert not archive.exists() and not archive.is_relative_to(root)
    assert (root / "manifest.json").read_bytes() == encode(manifest)
    with tarfile.open(archive, "x:gz", dereference=True) as stream:
        for name in ("manifest.json", *sorted(manifest["files"])):
            path = root / name
            assert not path.is_symlink() and path.is_file()
            if name != "manifest.json":
                assert manifest["files"][name] == {"bytes": path.stat().st_size, "sha256": file_sha256(path)}
            stream.add(path, arcname=name, recursive=False)
    seen: set[str] = set()
    with tarfile.open(archive, "r|gz") as stream:
        for member in stream:
            assert member.isfile() and member.name not in seen
            expected = ({"bytes": (root / "manifest.json").stat().st_size,
                         "sha256": file_sha256(root / "manifest.json")}
                        if not seen and member.name == "manifest.json" else manifest["files"][member.name])
            source = stream.extractfile(member)
            assert source is not None
            size, digest_bytes = 0, hashlib.sha256()
            for block in iter(lambda: source.read(1024 * 1024), b""):
                size += len(block)
                digest_bytes.update(block)
            assert expected == {"bytes": size, "sha256": digest_bytes.hexdigest()}
            seen.add(member.name)
    assert seen == set(manifest["files"]) | {"manifest.json"}
    return {"schema": "ariadna-e45-qualified-controls-archive-v1",
            "parts": [{"path": archive.name, "bytes": archive.stat().st_size, "sha256": file_sha256(archive)}],
            "manifest_sha256": hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest()}


def test_current_constructor_receipt_binds_actual_factory_arguments_and_consumption() -> None:
    outputs = [object(), object()]
    dependent = SimpleNamespace(relative_position=lambda *args: outputs[0], relative_velocity=lambda *args: outputs[1])
    pending: dict[str, Any] = {}
    result = object()
    observed: list[tuple[Any, dict[str, Any]]] = []

    def factory(*args: Any, **kwargs: Any) -> Any:
        observed.append((args, kwargs))
        return result

    assert _record_constructor(factory, dependent, pending, PROFILES[0], 25, "settings", output_variables=[]) is result
    assert observed == [(("settings",), {"output_variables": outputs})]
    assert pending["profile"] == PROFILES[0] and pending["index"] == 25 and pending["outputs"] == tuple(outputs)
    with pytest.raises(AssertionError, match="not consumed"):
        _record_constructor(factory, dependent, pending, PROFILES[0], 26, "settings")
    assert len(observed) == 1
    pending.clear()
    _record_constructor(factory, dependent, pending, PROFILES[0], 26, "settings")
    assert pending["index"] == 26 and len(observed) == 2


def test_factory_interrupt_keeps_identical_exception_and_issues_no_receipt() -> None:
    dependent = SimpleNamespace(relative_position=lambda *args: object(), relative_velocity=lambda *args: object())
    pending: dict[str, Any] = {}
    fault = KeyboardInterrupt("constructor cancelled")

    def factory(*args: Any, **kwargs: Any) -> Any:
        raise fault

    with pytest.raises(KeyboardInterrupt) as caught:
        _record_constructor(factory, dependent, pending, PROFILES[0], 25, "settings")
    assert caught.value is fault and pending == {}


@pytest.mark.parametrize("qualified", [True, False, "yes"])
def test_primitive_admission_requires_typed_positive_proof_before_return(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, qualified: Any,
) -> None:
    from space_nav.research_native_epoch import ignition_controls_audit

    calls: list[dict[str, Any]] = []

    def audit(item: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs)
        return {"qualified": qualified}

    monkeypatch.setattr(ignition_controls_audit, "audit_primitive", audit)
    arguments = {"kind": "time", "ordinal": 0, "segment": None, "outside": {},
                 "profile": PROFILES[0], "frozen": {}, "sources": {}, "authority": {}}
    if qualified is True:
        _admit_primitive(tmp_path, {}, **arguments)
    else:
        with pytest.raises(AssertionError):
            _admit_primitive(tmp_path, {}, **arguments)
    assert len(calls) == 1 and calls[0]["frozen_sha256"] == CONTROL_SHA
    assert json.loads((tmp_path / "proof-0000.json").read_bytes())["qualified"] == qualified


def test_primitive_audit_interrupt_is_not_wrapped_or_retried(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from space_nav.research_native_epoch import ignition_controls_audit

    fault = KeyboardInterrupt("primitive admission cancelled")
    calls: list[object] = []

    def audit(*args: Any, **kwargs: Any) -> Any:
        calls.append(object())
        raise fault

    monkeypatch.setattr(ignition_controls_audit, "audit_primitive", audit)
    with pytest.raises(KeyboardInterrupt) as caught:
        _admit_primitive(tmp_path, {}, kind="time", ordinal=0, segment=None, outside={},
                         profile=PROFILES[0], frozen={}, sources={}, authority={})
    assert caught.value is fault and len(calls) == 1 and list(tmp_path.iterdir()) == []


def test_perordinal_gzip_is_lossless_and_never_overwrites(tmp_path: Path) -> None:
    path = tmp_path / "observation-0100.json.gz"
    item = {"index": 100, "value": "exact artificial words"}
    receipt = _write_gzip(path, item)
    assert gzip.decompress(path.read_bytes()) == encode(item)
    assert receipt["sha256"] == file_sha256(path)
    with pytest.raises(FileExistsError):
        _write_gzip(path, {"index": 101})
    assert gzip.decompress(path.read_bytes()) == encode(item)


def test_pack_seals_manifest_first_and_verifies_all_member_digests(tmp_path: Path) -> None:
    root = tmp_path / "raw"
    root.mkdir()
    source = root / "observation-0100.json.gz"
    _write_gzip(source, {"index": 100})
    manifest = {"files": {source.name: {"bytes": source.stat().st_size, "sha256": file_sha256(source)}}}
    _write(root / "manifest.json", manifest)
    archive = tmp_path / "controls.tar.gz"
    descriptor = pack(root, archive, manifest)
    assert descriptor["parts"][0]["sha256"] == file_sha256(archive)
    with tarfile.open(archive, "r:gz") as stream:
        assert stream.getnames() == ["manifest.json", source.name]
    source.write_bytes(b"changed after the index")
    with pytest.raises(AssertionError):
        pack(root, tmp_path / "changed.tar.gz", manifest)


@pytest.mark.live
@pytest.mark.skipif(platform.system() != "Darwin" or platform.machine() != "arm64", reason="pinned native Time ABI")
def test_frozen_ignition_clock_origin_and_actual_controller_qualification(tmp_path: Path) -> None:
    from space_nav.research_native_epoch import ignition_entry, ignition_workflow
    from space_nav.research_native_epoch.continuation_inventory import current_inventory
    from space_nav.research_native_epoch.ignition_controls_audit import audit_controls

    bundle = ignition_workflow.NativeBoundary.saved(ROOT)
    data = controls(bundle)
    expected = current_inventory(ROOT, ignition_workflow.NativeBoundary(), bundle)
    authority = ignition_entry.bridge(bundle["prior_E43_qualification"]["terminal_bridge"], bundle)
    root = tmp_path / "native-controls"
    manifest = collect(root, data, expected=expected, bundle=bundle, authority=authority)
    verdict = audit_controls(root, manifest, bundle, expected, authority)
    _write(tmp_path / "native-controls-audit.json", verdict)
    assert verdict["qualified"], verdict
    descriptor = pack(root, tmp_path / "native-controls.tar.gz", manifest)
    _write(tmp_path / "native-controls-pack.json", descriptor)

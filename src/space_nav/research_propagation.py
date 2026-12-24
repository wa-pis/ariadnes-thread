"""Isolated sampled-guard research propagation, not a strict-M3 executor."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
import json
import math
from typing import Any

from . import ephemeris, trajectory as physical
from .errors import EphemerisError, TrajectoryRefinementError
from .models import (
    FiniteBurnRecord,
    ImpulsiveTransferCandidate,
    Scenario,
    TrajectoryBoundaryState,
)
from .research import (
    ResearchProgress,
    ResearchReport,
    ResearchRun,
    _ResearchBudget,
    _canonical_object,
)
from .research_e33.tnw_capture import ArcCapture, CaptureCampaign, command_digest
from .research_native_epoch.capture import (
    observe_check, predicate, stage_terminal_history, stage_terminal_settings,
)
from .research_precision_profiles import (
    ExplicitIntegrationProfile, FIXED_ORIGIN_PROFILE_IDS, OriginMode,
    STEP_REFINEMENT_PROFILE_ID, get_profile,
)


_ARCS = ("departure-burn", "coast", "arrival-burn")
_COVERAGE = (
    "Checks count repeated evaluations, not unique epochs: pre-arc states, "
    "custom full-step termination evaluations within the arc, and saved native "
    "history including endpoints. No RK minor-stage or continuous-interval "
    "guarantee; between-check impacts, small bodies and debris are not excluded."
)


def _environment_identity(
    environment: physical._PhysicalEnvironment,
) -> tuple[object, ...]:
    """Immutable resource/model description, excluding native mutable objects."""
    return tuple(
        getattr(environment, name)
        for name in (
            "model_id",
            "initial_epoch_tdb_s",
            "final_epoch_tdb_s",
            "origin",
            "orientation",
            "harmonic_fields",
            "gravity_acceleration_inventory",
            "solar_radiation_pressure",
            "relativity",
            "collision_resource",
        )
    )


def _compare_research_profiles(
    budget: _ResearchBudget,
    scenario: Scenario,
    candidate: ImpulsiveTransferCandidate,
    environment: physical._PhysicalEnvironment,
    initial_state: TrajectoryBoundaryState,
    target_state: TrajectoryBoundaryState,
    controls: tuple[float, ...],
    provenance_json: str,
) -> ResearchReport:
    """Run nominal then tighter once, with fixed commands and the shared clock.

    Caller verifies candidate/resources, prepares nominal environment under this
    budget and holds the science lock. Tighter preparation uses the same deadline.
    Wall time ends at the last budget observation, before report serialization.
    """
    if (
        candidate.candidate_id != budget.candidate_id
        or candidate.departure_epoch_tdb_s != initial_state.epoch_tdb_s
        or candidate.arrival_epoch_tdb_s != target_state.epoch_tdb_s
    ):
        raise ValueError("candidate identity and epochs must match verified boundaries")
    if not isinstance(controls, tuple):
        raise ValueError("fixed seed controls must be an immutable tuple")
    provenance_json = _canonical_object("provenance_json", provenance_json)
    identity = _environment_identity(environment)
    nominal = _propagate_research_run(
        budget,
        scenario,
        environment,
        initial_state,
        target_state,
        controls,
    )
    tighter = ResearchRun(
        profile="tighter",
        outcome="unavailable",
        reason="nominal-not-completed",
        progress=ResearchProgress(0, 0),
        checked_state_count=0,
        check_coverage="No states or events checked; tighter propagation not started.",
    )
    if nominal.outcome == "completed":
        try:
            budget.check()
            fresh = physical._build_physical_environment(
                candidate, scenario.spacecraft, budget=budget
            )
            budget.check()
            if fresh is environment or fresh.bodies is environment.bodies:
                raise ValueError("tighter profile requires a fresh native environment")
            if _environment_identity(fresh) != identity:
                raise ValueError("tighter environment resource/model identity changed")
        except (TrajectoryRefinementError, ValueError) as exc:
            tighter = replace(tighter, reason=f"tighter preparation: {exc}")
        else:
            tighter = _propagate_research_run(
                budget,
                scenario,
                fresh,
                initial_state,
                target_state,
                controls,
                tighter=True,
            )
    return ResearchReport(
        candidate_id=candidate.candidate_id,
        scenario=scenario,
        seed_controls=controls,
        provenance_json=provenance_json,
        nominal=nominal,
        tighter=tighter,
        elapsed_wall_s=budget._last_monotonic_s
        - (budget.deadline_monotonic_s - budget.runtime_seconds),
    )


def _propagate_research_run(
    budget: _ResearchBudget,
    scenario: Scenario,
    environment: physical._PhysicalEnvironment,
    initial_state: TrajectoryBoundaryState,
    target_state: TrajectoryBoundaryState,
    controls: tuple[float, ...],
    *,
    tighter: bool = False,
) -> ResearchRun:
    """Compose one fixed-seed run using a prepared, verified M3 environment.

    Caller serializes native/global SPICE access and verifies candidate/resources.
    Fresh environment per profile; shared budget spans preparation and both runs.
    Stop on detected invalid states; preserve diagnostics, never partial endpoints.
    """
    if not isinstance(budget, _ResearchBudget) or not isinstance(tighter, bool):
        raise ValueError("research budget and boolean tighter profile required")
    expected = 3 if tighter else 0
    if (
        budget.native_arc_propagations != expected
        or budget.completed_arcs != expected
        or budget.control_attempts != int(tighter)
    ):
        raise ValueError("profile must start once, in nominal/tighter order")
    return _compose_research_run(
        budget, scenario, environment, initial_state, target_state, controls,
        tighter=tighter, register_control=not tighter,
    )


def _exact_native_epoch_receipt(actual: Any, scheduled: float) -> dict[str, str]:
    """Bind a native Time to a lossless binary64 constructor word or refuse."""
    with observe_check("exact-receipt", scheduled, actual) as witness:
        if witness is not None:
            witness.attempt("constructor")
        expected = type(actual)(scheduled)
        if witness is not None:
            witness.operand("expected", expected)
            witness.attempt("equality")
        equal = actual == expected
        if witness is not None:
            witness.result("equal", equal)
            witness.attempt("subtraction")
        difference = actual - expected
        if witness is not None:
            witness.operand("difference", difference)
            witness.attempt("offset")
        offset = difference.to_float()
        if witness is not None:
            witness.result("offset", offset)
            witness.attempt("projection")
        projected = actual.to_float()
        if witness is not None:
            witness.result("projected", projected)
            witness.attempt("predicates")
        if (predicate(witness, "equal_is_not_true", equal is not True)
                or predicate(witness, "offset_is_not_zero", offset != 0.0)
                or predicate(witness, "projected_not_float", type(projected) is not float)
                or predicate(witness, "projected_word_differs", projected.hex() != scheduled.hex())):
            if witness is not None:
                witness.complete(refused=True)
            raise ValueError("actual native boundary differs from the scheduled constructor")
        if witness is not None:
            witness.complete()
        # Original native equality precedes projection; capture never supplies
        # a replacement key or changes the legacy successful receipt.
        return {"actual": projected.hex(), "scheduled": scheduled.hex()}


def _exact_native_start_receipt(
    native_times: Sequence[Any], scheduled: float, time_type: Callable[[float], Any], arc: str,
) -> None:
    """Keep the original empty-history/constructor/native-inequality start gate."""
    with observe_check("native-start", scheduled, None, boundary="start") as witness:
        if witness is not None:
            witness.attempt("history")
        empty = not native_times
        if predicate(witness, "native_history_empty", empty):
            if witness is not None:
                witness.stages.append("history")
                witness.attempt("predicates")
                witness.complete(refused=True)
            raise ValueError(f"native {arc} start differs from the common constructor epoch")
        # The original comparison selects the actual operand before invoking
        # the constructor on its right-hand side.
        actual_start = native_times[0]
        if witness is not None:
            witness.operand("actual", actual_start)
            witness.attempt("constructor")
        expected_start = time_type(scheduled)
        if witness is not None:
            witness.operand("expected", expected_start)
            witness.attempt("inequality")
        differs = actual_start != expected_start
        if witness is not None:
            witness.result("not_equal", differs)
            witness.attempt("predicates")
        if predicate(witness, "native_start_differs", differs):
            if witness is not None:
                witness.complete(refused=True)
            raise ValueError(f"native {arc} start differs from the common constructor epoch")
        if witness is not None:
            witness.complete()


def _compose_research_run(
    budget: _ResearchBudget,
    scenario: Scenario,
    environment: physical._PhysicalEnvironment,
    initial_state: TrajectoryBoundaryState,
    target_state: TrajectoryBoundaryState,
    controls: tuple[float, ...],
    *,
    tighter: bool,
    register_control: bool,
    explicit_profile: ExplicitIntegrationProfile | None = None,
    origin_mode: OriginMode = "ssb",
    native_epoch_receipts: list[dict[str, str]] | None = None,
    tnw_capture: CaptureCampaign | None = None,
) -> ResearchRun:
    """Shared three-arc engine; caller enforces study ordering and budget policy."""
    if not isinstance(tighter, bool) or not isinstance(register_control, bool):
        raise ValueError("tighter and register_control must be boolean")
    if explicit_profile is not None and (
        type(explicit_profile) is not ExplicitIntegrationProfile or tighter
    ):
        raise ValueError("registered explicit profile requires tighter=False")
    if (origin_mode not in ("ssb", "arc-start-constant-inertial")
            or origin_mode != (explicit_profile.origin_mode if explicit_profile is not None else "ssb")):
        raise ValueError("origin mode must match the complete profile identity")
    expected = budget.native_arc_propagations
    profile = explicit_profile.profile_id if explicit_profile is not None else (
        "tighter" if tighter else "nominal"
    )
    settings = explicit_profile.settings() if explicit_profile is not None else {
        arc: physical._arc_integrator_profile(
            budget.candidate_id, arc, tighter=tighter,
        )
        for arc in _ARCS
    }
    if native_epoch_receipts is not None and (
        type(native_epoch_receipts) is not list or native_epoch_receipts
        or profile not in (FIXED_ORIGIN_PROFILE_IDS[2], STEP_REFINEMENT_PROFILE_ID)
    ):
        raise ValueError("exact native epoch receipts require a fresh T2/T3 sink")
    if tnw_capture is not None and (
        native_epoch_receipts is None
        or tnw_capture.candidate_id != budget.candidate_id
        or tnw_capture.command_sha256 != command_digest(controls)
    ):
        raise ValueError("TNW capture does not bind this fixed-origin evaluation")
    settings_json = json.dumps(settings)
    ledger: dict[str, Any] = {
        "mode": origin_mode, "origin_rule": "incoming-canonical-ssb-position-v1",
        "global_origin": "SSB", "orientation": "J2000", "arcs": [],
    }
    step_trace: dict[str, Any] | None = (
        {"schema": "ariadna-native-accepted-step-trace-v1", "arcs": []}
        if profile == STEP_REFINEMENT_PROFILE_ID else None
    )
    checked = 0
    arc = "preflight"
    epoch = initial_state.epoch_tdb_s
    states: list[TrajectoryBoundaryState] = []
    masses: list[float] = []
    before_current_arc = expected

    def check_state(at: float, state: object, mass: object) -> None:
        nonlocal checked
        rejection = physical._classify_environment_trial_state(
            budget,
            environment,
            at,
            state,
            mass,
            scenario.spacecraft.dry_mass_kg,
        )
        checked += 1
        # Research contract rejects reaching dry mass, unlike the legacy < gate.
        if mass == scenario.spacecraft.dry_mass_kg:
            rejection = "rejected-dry-mass"
        if rejection is not None:
            raise TrajectoryRefinementError(f"{arc} at {at} TDB s: {rejection}")

    try:
        budget.check()
        if register_control:
            budget.begin_control()
        if (
            environment.model_id != physical.PHYSICAL_MODEL_IDENTIFIER
            or (environment.origin, environment.orientation) != ("SSB", "J2000")
            or environment.initial_epoch_tdb_s != initial_state.epoch_tdb_s
            or environment.final_epoch_tdb_s != target_state.epoch_tdb_s
        ):
            raise ValueError(
                "verified environment must match the boundary interval and pinned model"
            )
        prepared = physical._prepare_burn_controls(
            budget.candidate_id,
            scenario.spacecraft,
            initial_state.epoch_tdb_s,
            target_state.epoch_tdb_s,
            controls,
        )
        if isinstance(prepared, str):
            raise TrajectoryRefinementError(prepared)
        if prepared != controls:
            raise ValueError("controls must already be canonical")
        epochs = (
            epoch,
            epoch + controls[2],
            target_state.epoch_tdb_s - controls[5],
            target_state.epoch_tdb_s,
        )
        states.append(replace(initial_state, label="departure-ignition"))
        masses.append(scenario.spacecraft.initial_mass_kg)
        burns: list[FiniteBurnRecord] = []
        state = (*initial_state.position_m, *initial_state.velocity_m_s)
        mass = masses[0]
        propagation_setup = physical._import_tudat_propagation_setup()
        for index, arc in enumerate(_ARCS):
            before_current_arc = budget.native_arc_propagations
            epoch, end = epochs[index : index + 2]
            check_state(epoch, state, mass)
            burn_id = "departure" if index == 0 else "arrival" if index == 2 else None
            offset = 0 if index == 0 else 3
            arc_capture = (
                tnw_capture.for_arc(profile, burn_id)
                if tnw_capture is not None and burn_id is not None else None
            )
            if burn_id is not None:
                physical._install_tnw_engine(
                    budget.candidate_id,
                    environment.bodies,
                    scenario.spacecraft,
                    burn_id,
                    *controls[offset : offset + 2],
                    **({"refusal_recorder": arc_capture} if arc_capture is not None else {}),
                )
            accelerations = physical._build_arc_force_models(
                budget.candidate_id,
                environment,
                burn_id=burn_id,
            )

            def build_integrator() -> Any:
                if explicit_profile is None:
                    return physical._build_arc_integrator(budget.candidate_id, arc, tighter=tighter)
                return physical._build_integrator_from_profile(
                    budget.candidate_id, arc, json.loads(settings_json)[arc],
                )

            origin = state[:3] if origin_mode != "ssb" else None
            local_state = state if origin is None else (0.0, 0.0, 0.0, *state[3:])
            next_state, next_mass, _, trace, native_keys = _run_sampled_arc(
                budget, environment, propagation_setup, arc,
                index=index, epoch=epoch, end=end, state=state, local_state=local_state,
                mass=mass, origin=origin, burn_id=burn_id, accelerations=accelerations,
                check_state=check_state, build_integrator=build_integrator,
                first_in_evaluation=index == 0, origin_rows=ledger["arcs"],
                trace_maximum_step_s=settings[arc]["maximum_step_s"] if step_trace is not None else None,
                **({"exact_native_start": True} if native_epoch_receipts is not None else {}),
                **({"tnw_capture": arc_capture} if arc_capture is not None else {}),
            )
            if native_epoch_receipts is not None:
                if native_keys is None or len(native_keys) != 2:
                    raise ValueError("exact native start and terminal keys required")
                start_receipt = _exact_native_epoch_receipt(native_keys[0], epoch)
                end_receipt = _exact_native_epoch_receipt(native_keys[1], end)
                if index == 0:
                    native_epoch_receipts.append(start_receipt)
                elif native_epoch_receipts[-1] != start_receipt:
                    raise ValueError("exact native epoch handoff differs")
                native_epoch_receipts.append(end_receipt)
            if step_trace is not None:
                step_trace["arcs"].append(trace)
            if burn_id is None:
                if next_mass != mass:
                    raise ValueError("coast mass changed")
            else:
                burns.append(
                    FiniteBurnRecord(
                        burn_id=burn_id,
                        start_epoch_tdb_s=epoch,
                        end_epoch_tdb_s=end,
                        direction_frame="Moon-relative TNW"
                        if index == 0
                        else "Mars-relative TNW",
                        direction_tnw=physical._direction_tnw_from_angles(
                            *controls[offset : offset + 2]
                        ),
                        thrust_n=scenario.spacecraft.max_thrust_n,
                        isp_s=scenario.spacecraft.isp_s,
                        initial_mass_kg=mass,
                        final_mass_kg=next_mass,
                        propellant_mass_kg=mass - next_mass,
                        ideal_equivalent_delta_v_m_s=physical.STANDARD_GRAVITY_M_S2
                        * scenario.spacecraft.isp_s
                        * math.log(mass / next_mass),
                    )
                )
            states.append(
                TrajectoryBoundaryState(
                    label=("departure-cutoff", "arrival-ignition", "arrival-cutoff")[
                        index
                    ],
                    epoch_utc=ephemeris.tdb_to_utc(end),
                    epoch_tdb_s=end,
                    origin="SSB",
                    orientation="J2000",
                    position_m=next_state[:3],
                    velocity_m_s=next_state[3:],
                )
            )
            masses.append(next_mass)
            state, mass = next_state, next_mass
            if index < 2:
                budget.complete_arc()
        result = ResearchRun(
            profile=profile,
            outcome="completed",
            reason=None,
            progress=ResearchProgress(3, 3),
            checked_state_count=checked,
            check_coverage=_COVERAGE,
            integrator_settings_json=settings_json,
            origin_mode=origin_mode,
            origin_ledger_json=json.dumps(ledger) if origin_mode != "ssb" else None,
            accepted_step_trace_json=json.dumps(step_trace) if step_trace is not None else None,
            boundaries=tuple(states),
            boundary_masses_kg=tuple(masses),
            burns=tuple(burns),
            target_state=target_state,
        )
        budget.complete_arc()
        return result
    except (TrajectoryRefinementError, EphemerisError, ValueError, RuntimeError) as exc:
        if tnw_capture is not None:
            tnw_capture.remember_error(
                profile=profile,
                arc=arc,
                native_arc_started=budget.native_arc_propagations > before_current_arc,
                error=exc,
                partial_boundaries=[
                    {
                        "label": boundary.label,
                        "epoch_tdb_s_hex": boundary.epoch_tdb_s.hex(),
                        "state_si_hex": [v.hex() for v in (*boundary.position_m, *boundary.velocity_m_s)],
                        "mass_kg_hex": mass_kg.hex(),
                    }
                    for boundary, mass_kg in zip(states, masses, strict=True)
                ],
            )
        return ResearchRun(
            profile=profile,
            outcome="aborted",
            reason=f"{arc} from {epoch} TDB s: {exc}",
            progress=ResearchProgress(
                budget.native_arc_propagations - expected,
                budget.completed_arcs - expected,
            ),
            checked_state_count=checked,
            check_coverage=_COVERAGE,
            integrator_settings_json=settings_json,
            origin_mode=origin_mode,
            origin_ledger_json=json.dumps(ledger) if origin_mode != "ssb" else None,
            accepted_step_trace_json=json.dumps(step_trace) if step_trace is not None else None,
        )


def _run_sampled_arc(
    budget: physical._RefinementBudget,
    environment: physical._PhysicalEnvironment,
    propagation_setup: Any,
    arc: str,
    *,
    index: int,
    epoch: float,
    end: float,
    state: tuple[float, ...],
    local_state: tuple[float, ...],
    mass: float,
    origin: tuple[float, ...] | None,
    burn_id: str | None,
    accelerations: Any,
    check_state: Callable[[float, object, object], None],
    build_integrator: Callable[[], Any],
    first_in_evaluation: bool,
    origin_rows: list[dict[str, Any]] | None = None,
    trace_maximum_step_s: float | None = None,
    exact_native_start: bool = False,
    retained_history: list[dict[str, object]] | None = None,
    tnw_capture: ArcCapture | None = None,
    history_check_state: Callable[[float, object, object], None] | None = None,
    backward: bool = False,
    origin_binding: _FixedOriginBinding | None = None,
    origin_binding_sink: Callable[[_FixedOriginBinding], None] | None = None,
    allow_transit_origin: bool = False,
) -> tuple[
    physical.Cartesian6, float, physical.Cartesian6, dict[str, object] | None, tuple[Any, ...] | None,
]:
    """Apply the shared research guard and coupled/native history contract."""
    if backward and (not end < epoch or not exact_native_start or trace_maximum_step_s is not None):
        raise ValueError("backward arc requires decreasing exact native epochs and no forward step trace")
    if type(allow_transit_origin) is not bool:
        raise ValueError("fixed origin transit option requires a literal boolean")
    if allow_transit_origin and (index != 3 or arc != "coast" or burn_id is not None
            or tnw_capture is not None or backward
            or (origin_binding is None and origin_binding_sink is None)):
        raise ValueError("fixed transit origin requires an explicit immutable forward coast binding")
    detected: TrajectoryRefinementError | None = None

    def stop(at: float) -> bool:
        nonlocal detected
        budget.check()
        if detected is not None:
            return True
        # Exact time termination can evaluate a trial past the arc end.
        # It is outside this requested arc, not counted as checked.
        past_end = at < end if backward else at > end
        if past_end:
            return False
        try:
            body = environment.bodies.get(physical.SPACECRAFT_BODY_NAME)
            sample, sample_mass = body.state, body.mass
        except Exception as exc:
            physical._raise_refinement_error(
                budget.candidate_id, "research-guard", str(exc), exc
            )
        try:
            check_state(at, sample, sample_mass)
        except TrajectoryRefinementError as exc:
            detected = exc
            return True
        return False

    try:
        termination = propagation_setup.propagator.hybrid_termination(
            [
                propagation_setup.propagator.custom_termination(stop),
                propagation_setup.propagator.time_termination(
                    end, terminate_exactly_on_final_condition=True
                ),
            ],
            fulfill_single_condition=True,
        )
    except Exception as exc:
        physical._raise_refinement_error(
            budget.candidate_id, "research-termination", str(exc), exc
        )
    integrator = build_integrator()
    binding = None
    if origin_binding is not None or origin_binding_sink is not None:
        if (origin is None or arc != "coast" or burn_id is not None
                or tnw_capture is not None or backward
                or (origin_binding is not None and origin_binding_sink is not None)
                or (origin_binding_sink is not None and not callable(origin_binding_sink))):
            raise ValueError("fixed origin binding requires one explicit forward coast path")
        if origin_binding is None:
            _fixed_origin_words(index=index, origin=origin, allow_transit_origin=allow_transit_origin)
            try:
                if environment.bodies.does_body_exist(f"AriadnaResearchOrigin{index}") is not False:
                    raise ValueError("fixed origin binding installation requires a fresh origin name")
            except Exception as exc:
                physical._raise_refinement_error(
                    budget.candidate_id, "research-origin", str(exc), exc,
                )
            origin_name = _install_constant_arc_origin(
                budget.candidate_id, environment.bodies, index, origin,
            )
            binding = _bind_existing_constant_arc_origin(
                budget.candidate_id, environment, index=index, origin=origin,
                allow_transit_origin=allow_transit_origin,
            )
            assert origin_binding_sink is not None
            origin_binding_sink(binding)
        else:
            binding = origin_binding
            origin_name = _validate_constant_arc_origin_binding(
                budget.candidate_id, environment, binding, index=index, origin=origin,
                allow_transit_origin=allow_transit_origin,
            )
    else:
        origin_name = "SSB" if origin is None else _install_constant_arc_origin(
            budget.candidate_id, environment.bodies, index, origin,
        )
    origin_entry = None if origin is None else {
        "arc": arc, "origin_name": origin_name,
        "origin_position_m_hex": [v.hex() for v in origin],
        "initial_epoch_tdb_s_hex": epoch.hex(),
        "initial_local_state_si_hex": [v.hex() for v in (*local_state, mass)],
        "terminal_local_state_si_hex": None,
    }
    coupled = physical._build_coupled_arc_settings(
        budget.candidate_id,
        environment.bodies,
        accelerations,
        local_state,
        mass,
        epoch,
        integrator,
        termination,
        thrust_enabled=burn_id is not None,
        **({"integration_origin_name": origin_name} if origin is not None else {}),
    )
    stage_terminal_settings(coupled, integrator)
    prior_attempts = budget.native_arc_propagations
    try:
        if tnw_capture is not None:
            if (
                burn_id is None or origin is None
                or environment.bodies.global_frame_origin() != "SSB"
                or environment.bodies.global_frame_orientation() != "J2000"
            ):
                raise ValueError("TNW capture requires a powered fixed-origin SSB/J2000 body system")
            tnw_capture.arm(
                bodies=environment.bodies,
                coupled=coupled,
                origin_name=origin_name,
                origin_position_m=origin,
                initial_state=state,
                local_state=local_state,
                epoch_tdb_s=epoch,
            )
        if binding is not None:
            _validate_constant_arc_origin_binding(
                budget.candidate_id, environment, binding, index=index, origin=origin,
                allow_transit_origin=allow_transit_origin,
            )
        simulator = physical._run_native_arc(
            budget, environment.bodies, coupled, first_in_evaluation=first_in_evaluation
        )
    finally:
        if tnw_capture is not None:
            tnw_capture.close()
        if (origin_entry is not None and origin_rows is not None
                and budget.native_arc_propagations > prior_attempts):
            origin_rows.append(origin_entry)
    try:
        succeeded = simulator.integration_completed_successfully
    except Exception as exc:
        physical._raise_refinement_error(
            budget.candidate_id, "research-completion", str(exc), exc
        )
    if succeeded is not True:
        raise TrajectoryRefinementError(
            f"native integration failed; detected event: {detected}"
        )
    if detected is not None:
        raise detected  # Known event before final-epoch mismatch.
    if tnw_capture is not None:
        tnw_capture.require_attestation()
    stage_terminal_settings(coupled, integrator, phase="after")
    native_times = None
    try:
        if exact_native_start or retained_history is not None:
            from tudatpy.astro.time_representation import Time

            # An epoch can round to the same float label as its neighbor.
            # Guard every saved native state, even in that case.
            native_history = simulator.state_history_time_object
            native_times = sorted(native_history, reverse=backward)
            stage_terminal_history(native_times, native_history, backward=backward)
            _exact_native_start_receipt(native_times, epoch, Time, arc)
            samples = [(at.to_float(), native_history[at]) for at in native_times]
        else:
            samples = sorted(simulator.state_history.items())
    except Exception as exc:
        physical._raise_refinement_error(
            budget.candidate_id, "research-history", str(exc), exc
        )
    for at, raw in samples:
        budget.check()
        try:
            flatten = getattr(raw, "reshape", None)
            values = tuple(flatten(-1) if callable(flatten) else raw)
            if len(values) != 7:
                raise ValueError("saved state must have seven components")
            at = physical._finite_float("history epoch", at)
        except (TypeError, ValueError) as exc:
            physical._raise_refinement_error(
                budget.candidate_id, "research-history", str(exc), exc
            )
        (history_check_state or check_state)(at, _restore_ssb(values[:6], origin), values[6])
        if burn_id is None and values[6] != mass:
            raise ValueError("coast mass changed in saved history")
        if retained_history is not None:
            retained_history.append({"epoch_tdb_s_hex": at.hex(),
                                     "local_si_hex": [float(v).hex() for v in values]})
    if not samples or samples[0][0] != epoch:
        raise ValueError("native history must begin at the supplied epoch")
    first = samples[0][1]
    flatten = getattr(first, "reshape", None)
    first = tuple(flatten(-1) if callable(flatten) else first)
    initial_matches = first == (*local_state, mass)
    if origin is not None:
        initial_matches = (
            [float(v).hex() for v in first] == [v.hex() for v in (*local_state, mass)]
            and [float(v).hex() for v in (*_restore_ssb(first[:6], origin), first[6])]
            == [v.hex() for v in (*state, mass)]
        )
    if not initial_matches:
        raise ValueError(
            "native initial state/mass differs from supplied handoff"
        )
    if retained_history is not None or backward:
        # The float-keyed view can collapse a penultimate key into the terminal
        # label. Read the actual final native state while preserving both guards.
        if not native_times:
            raise ValueError("retained powered history requires native keys")
        cutoff_sample = samples[-1][1]
        flatten = getattr(cutoff_sample, "reshape", None)
        last = tuple(flatten(-1) if callable(flatten) else cutoff_sample)
        offset_s = (native_times[-1] - end).to_float()
        if (abs(samples[-1][0] - end) > physical._TIME_TOLERANCE_S
                or not math.isfinite(offset_s) or abs(offset_s) > physical._TIME_TOLERANCE_S):
            raise ValueError(f"{arc} final epoch mismatch: native offset {offset_s} s")
        next_state = physical._finite_cartesian_values(last[:6], "terminal state")
        next_mass = physical._positive_finite("terminal mass_kg", last[6])
    else:
        next_state, next_mass = physical._read_completed_arc_state(
            budget.candidate_id, arc, simulator, end,
        )
        if native_times is not None:
            raw = samples[-1][1]
            flatten = getattr(raw, "reshape", None)
            last = tuple(flatten(-1) if callable(flatten) else raw)
            if [float(v).hex() for v in last] != [v.hex() for v in (*next_state, next_mass)]:
                raise ValueError("native and projected terminal coast state words differ")
    trace = None
    if trace_maximum_step_s is not None:
        trace = _accepted_step_trace(
            budget.candidate_id, arc, simulator, coupled, epoch, end,
            trace_maximum_step_s,
            **({"native_times": native_times} if native_times is not None else {}),
        )
    if origin_entry is not None:
        origin_entry["terminal_local_state_si_hex"] = [v.hex() for v in (*next_state, next_mass)]
        origin_entry["terminal_epoch_tdb_s_hex"] = float(samples[-1][0]).hex()
    return (
        _restore_ssb(next_state, origin), next_mass, next_state, trace,
        (tuple(native_times) if retained_history is not None else
         (native_times[0], native_times[-1])) if native_times else None,
    )


def _propagate_common_entry_coast(
    budget: physical._RefinementBudget,
    scenario: Scenario,
    environment: physical._PhysicalEnvironment,
    entry: dict[str, Any],
    profile_id: str,
    row: dict[str, Any],
) -> Any:
    """Collect one legacy common-entry coast and return its native terminal key."""
    if profile_id not in (FIXED_ORIGIN_PROFILE_IDS[2], STEP_REFINEMENT_PROFILE_ID):
        raise ValueError("common-entry qualification accepts T2 and T3 only")
    return _propagate_isolated_coast(budget, scenario, environment, entry, profile_id, row)[1]


def _propagate_cutoff_state_coast(
    budget: physical._RefinementBudget,
    scenario: Scenario,
    environment: physical._PhysicalEnvironment,
    entry: dict[str, Any],
    row: dict[str, Any],
) -> tuple[Any, Any]:
    """Collect one admitted fixed-origin T3 role, retaining both native keys."""
    role = row.get("role")
    if role not in ("replay-control", "switched-cutoff") or row.get("profile") != STEP_REFINEMENT_PROFILE_ID:
        raise ValueError("fixed-origin cutoff coast requires a declared T3 role")
    return _propagate_isolated_coast(
        budget, scenario, environment, entry, STEP_REFINEMENT_PROFILE_ID, row,
        switched_cutoff=role == "switched-cutoff",
    )


def _propagate_isolated_coast(
    budget: physical._RefinementBudget,
    scenario: Scenario,
    environment: physical._PhysicalEnvironment,
    entry: dict[str, Any],
    profile_id: str,
    row: dict[str, Any],
    *,
    switched_cutoff: bool = False,
) -> tuple[Any, Any]:
    """Run the same guard, sampling and force path for either coast experiment."""
    if budget.control_attempts != 0 or budget.native_arc_propagations != 0:
        raise ValueError("common-entry coast requires an unused budget; no retry")
    if (
        environment.model_id != physical.PHYSICAL_MODEL_IDENTIFIER
        or (environment.origin, environment.orientation) != ("SSB", "J2000")
    ):
        raise ValueError("common-entry environment must match the pinned model and frame")
    origin = tuple(map(float.fromhex, entry["origin_position_m_hex"]))
    local = tuple(map(float.fromhex, entry["initial_local_state_si_hex"]))
    epoch = float.fromhex(entry["initial_epoch_tdb_s_hex"])
    end = float.fromhex(entry["scheduled_end_epoch_tdb_s_hex"])
    if (
        entry.get("origin_name") != "AriadnaResearchOrigin1"
        or len(origin) != 3 or len(local) != 7
        or (not switched_cutoff and [v.hex() for v in local[:3]] != ["0x0.0p+0"] * 3)
        or (switched_cutoff and not any(local[:3]))
        or not all(math.isfinite(value) for value in (*origin, *local, epoch, end))
        or not environment.initial_epoch_tdb_s <= epoch < end <= environment.final_epoch_tdb_s
    ):
        raise ValueError("invalid common-entry coast input or environment interval")
    local_state, mass = local[:6], local[6]
    state = _restore_ssb(local_state, origin)
    settings = get_profile(profile_id).settings_for("coast")
    checked = 0
    origin_rows: list[dict[str, Any]] = []

    def check_state(at: float, sampled: object, sampled_mass: object) -> None:
        nonlocal checked
        rejection = physical._classify_environment_trial_state(
            budget, environment, at, sampled, sampled_mass, scenario.spacecraft.dry_mass_kg,
        )
        checked += 1
        if sampled_mass == scenario.spacecraft.dry_mass_kg:
            rejection = "rejected-dry-mass"
        if rejection is not None:
            raise TrajectoryRefinementError(f"coast at {at} TDB s: {rejection}")

    def build_integrator() -> Any:
        return physical._build_integrator_from_profile(budget.candidate_id, "coast", settings)

    try:
        budget.check()
        check_state(epoch, state, mass)
        propagation_setup = physical._import_tudat_propagation_setup()
        accelerations = physical._build_arc_force_models(
            budget.candidate_id, environment, burn_id=None,
        )
        ssb_end, final_mass, local_end, trace, native_keys = _run_sampled_arc(
            budget, environment, propagation_setup, "coast",
            index=1, epoch=epoch, end=end, state=state, local_state=local_state,
            mass=mass, origin=origin, burn_id=None, accelerations=accelerations,
            check_state=check_state, build_integrator=build_integrator,
            first_in_evaluation=True, origin_rows=origin_rows,
            trace_maximum_step_s=settings["maximum_step_s"],
            exact_native_start=True,
        )
        if final_mass != mass or trace is None or native_keys is None or len(origin_rows) != 1:
            raise ValueError("common-entry coast must retain its handoff, constant mass and native steps")
        readback = {
            key: origin_rows[0][key]
            for key in ("origin_name", "origin_position_m_hex", "initial_local_state_si_hex",
                        "initial_epoch_tdb_s_hex")
        }
        readback["scheduled_end_epoch_tdb_s_hex"] = end.hex()
        if readback != entry:
            raise ValueError("native common-entry constructor words changed")
        budget.check()
        row.update(
            outcome="completed", actual_profile=profile_id, settings=settings, thrust_enabled=False,
            entry=readback,
            local_end_si_hex=[v.hex() for v in (*local_end, final_mass)],
            end_si_hex=[v.hex() for v in (*ssb_end, final_mass)],
            step_trace=trace, completed_arcs=1,
        )
        return native_keys
    finally:
        row.update(
            attempted_arcs=budget.native_arc_propagations,
            control_attempts=budget.control_attempts,
            checked_state_count=checked, check_coverage=_COVERAGE,
        )

def _propagate_powered_departure(
    budget: physical._RefinementBudget,
    scenario: Scenario,
    environment: physical._PhysicalEnvironment,
    entry: dict[str, Any],
    controls: tuple[float, ...],
    row: dict[str, Any],
) -> tuple[Any, ...]:
    """Use the original powered departure setup with native accepted-state receipts."""
    profile_id = row["profile"]
    profile_ids = {"departure-t2": FIXED_ORIGIN_PROFILE_IDS[2], "departure-t3": STEP_REFINEMENT_PROFILE_ID}
    if profile_id != profile_ids.get(row.get("role")):
        raise ValueError("powered departure requires the matching T2 or T3 role")
    if budget.control_attempts != 0 or budget.native_arc_propagations != 0:
        raise ValueError("powered departure requires an unused budget; no retry")
    origin = tuple(map(float.fromhex, entry["origin_position_m_hex"]))
    local = tuple(map(float.fromhex, entry["initial_local_state_si_hex"]))
    epoch = float.fromhex(entry["initial_epoch_tdb_s_hex"])
    end = float.fromhex(entry["scheduled_end_epoch_tdb_s_hex"])
    if (
        environment.model_id != physical.PHYSICAL_MODEL_IDENTIFIER
        or (environment.origin, environment.orientation) != ("SSB", "J2000")
        or entry.get("origin_name") != "AriadnaResearchOrigin0"
        or len(origin) != 3 or len(local) != 7
        or [v.hex() for v in local[:3]] != [0.0.hex()] * 3
        or not all(math.isfinite(v) for v in (*origin, *local, epoch, end))
        or not environment.initial_epoch_tdb_s <= epoch < end <= environment.final_epoch_tdb_s
    ):
        raise ValueError("invalid powered departure ignition or environment")
    prepared = physical._prepare_burn_controls(
        budget.candidate_id, scenario.spacecraft, epoch, environment.final_epoch_tdb_s, controls,
    )
    if isinstance(prepared, str):
        raise TrajectoryRefinementError(prepared)
    if prepared != controls or (epoch + controls[2]).hex() != end.hex():
        raise ValueError("powered departure must preserve the admitted controls and cutoff")
    arc = "departure-burn"
    local_state, mass = local[:6], local[6]
    state = _restore_ssb(local_state, origin)
    settings = get_profile(profile_id).settings_for(arc)
    checked = 0
    origin_rows: list[dict[str, Any]] = []
    history: list[dict[str, object]] = []
    row["history"] = history

    def check_state(at: float, sampled: object, sampled_mass: object) -> None:
        nonlocal checked
        rejection = physical._classify_environment_trial_state(
            budget, environment, at, sampled, sampled_mass, scenario.spacecraft.dry_mass_kg,
        )
        checked += 1
        if sampled_mass == scenario.spacecraft.dry_mass_kg:
            rejection = "rejected-dry-mass"
        if rejection is not None:
            raise TrajectoryRefinementError(f"{arc} at {at} TDB s: {rejection}")

    def build_integrator() -> Any:
        return physical._build_integrator_from_profile(budget.candidate_id, arc, settings)

    try:
        budget.check()
        check_state(epoch, state, mass)
        if mass != scenario.spacecraft.initial_mass_kg:
            raise ValueError("powered departure ignition mass differs from the scenario")
        physical._install_tnw_engine(
            budget.candidate_id, environment.bodies, scenario.spacecraft, "departure", *controls[:2],
        )
        accelerations = physical._build_arc_force_models(budget.candidate_id, environment, burn_id="departure")
        ssb_end, final_mass, local_end, trace, native_keys = _run_sampled_arc(
            budget, environment, physical._import_tudat_propagation_setup(), arc,
            index=0, epoch=epoch, end=end, state=state, local_state=local_state,
            mass=mass, origin=origin, burn_id="departure", accelerations=accelerations,
            check_state=check_state, build_integrator=build_integrator, first_in_evaluation=True,
            origin_rows=origin_rows, trace_maximum_step_s=settings["maximum_step_s"], retained_history=history,
        )
        if trace is None or native_keys is None or len(history) != len(native_keys) or len(origin_rows) != 1:
            raise ValueError("powered departure must retain its complete native history")
        readback = {key: origin_rows[0][key] for key in entry if key != "scheduled_end_epoch_tdb_s_hex"}
        readback["scheduled_end_epoch_tdb_s_hex"] = end.hex()
        if readback != entry or not scenario.spacecraft.dry_mass_kg < final_mass < mass:
            raise ValueError("powered departure constructor or mass consumption differs")
        from tudatpy.astro.time_representation import Time

        cutoff = Time(end)
        end_key = native_keys[-1]
        at_cutoff = end_key == cutoff
        delta_s = (end_key - cutoff).to_float()
        if at_cutoff != (delta_s == 0.0) or delta_s.hex() != trace["native_final_error_s_hex"]:
            raise ValueError("powered departure native cutoff receipt differs")
        budget.check()
        row.update(
            outcome="completed", actual_profile=profile_id, settings=settings, thrust_enabled=True,
            entry=readback, local_end_si_hex=[v.hex() for v in (*local_end, final_mass)],
            end_si_hex=[v.hex() for v in (*ssb_end, final_mass)], step_trace=trace, completed_arcs=1,
            scheduled_cutoff_time={"equal": at_cutoff, "delta_s_hex": delta_s.hex()},
        )
        return native_keys
    finally:
        row.update(
            attempted_arcs=budget.native_arc_propagations, control_attempts=budget.control_attempts,
            checked_state_count=checked, check_coverage=_COVERAGE,
        )


def _restore_ssb(state: object, origin: tuple[float, ...] | None) -> physical.Cartesian6:
    """Add the constant origin to position only, once at a history/output boundary."""
    values = physical._finite_cartesian_values(state, "propagation-frame state")
    if origin is None:
        return values
    return (values[0]+origin[0], values[1]+origin[1], values[2]+origin[2], *values[3:])


_FIXED_ORIGIN_SEAL = object()


@dataclass(frozen=True, slots=True)
class _FixedOriginBinding:
    """Opaque references minted after installation and before native dispatch."""

    _environment: object = field(repr=False, compare=False)
    _bodies: Any = field(repr=False, compare=False)
    _body: Any = field(repr=False, compare=False)
    _ephemeris: Any = field(repr=False, compare=False)
    _index: int
    _origin_hex: tuple[str, ...]
    _ephemeris_type: type[Any] = field(repr=False, compare=False)
    _seal: object = field(repr=False, compare=False)

    def as_record(self) -> dict[str, Any]:
        """Serialize installation checks without inspecting mutable native state."""
        return {
            "name": f"AriadnaResearchOrigin{self._index}",
            "index": self._index,
            "origin_position_m_hex": list(self._origin_hex),
            "frame_origin": "SSB", "frame_orientation": "J2000",
            "constant_state_si_hex": [*self._origin_hex, *([0.0.hex()] * 3)],
            "lineage": "captured-at-installation-before-native-dispatch",
            "body_identity_checked": True, "ephemeris_identity_checked": True,
        }


def _constant_origin_ephemeris_type() -> type[Any]:
    """Import the installed native type only for an explicitly armed binding."""
    from tudatpy.dynamics import environment

    return environment.ConstantEphemeris


def _fixed_origin_words(
    *, index: int, origin: tuple[float, ...], allow_transit_origin: bool = False,
) -> tuple[str, ...]:
    """Admit original slot1, or explicitly selected original transit slot3."""
    if type(allow_transit_origin) is not bool:
        raise ValueError("fixed origin transit option requires a literal boolean")
    slot = 3 if allow_transit_origin else 1
    if type(index) is not int or index != slot:
        label = "fixed transit origin" if allow_transit_origin else "fixed origin"
        raise ValueError(f"{label} binding requires logical coast index {slot}")
    if (type(origin) is not tuple or len(origin) != 3
            or any(type(v) is not float or not math.isfinite(v) for v in origin)):
        raise ValueError("fixed origin binding requires three finite binary64 words")
    return tuple(v.hex() for v in origin)


def _fixed_origin_objects(
    environment: physical._PhysicalEnvironment, *, index: int, origin: tuple[float, ...],
    binding: _FixedOriginBinding | None = None, allow_transit_origin: bool = False,
) -> tuple[Any, Any, Any, type[Any], tuple[str, ...]]:
    """Read the exact existing constant origin, rejecting replaced references."""
    origin_hex = _fixed_origin_words(index=index, origin=origin, allow_transit_origin=allow_transit_origin)
    if binding is not None:
        if (type(binding) is not _FixedOriginBinding or binding._seal is not _FIXED_ORIGIN_SEAL
                or environment is not binding._environment
                or index != binding._index or origin_hex != binding._origin_hex):
            raise ValueError("fixed origin binding environment, index or original words changed")
    bodies = environment.bodies
    if binding is not None and bodies is not binding._bodies:
        raise ValueError("fixed origin binding bodies changed")
    if (bodies.global_frame_origin(), bodies.global_frame_orientation()) != ("SSB", "J2000"):
        raise ValueError("fixed origin binding global frame changed")
    name = f"AriadnaResearchOrigin{index}"
    if bodies.does_body_exist(name) is not True:
        raise ValueError("fixed origin binding body is missing")
    body = bodies.get(name)
    if binding is not None and body is not binding._body:
        raise ValueError("fixed origin binding body was replaced")
    ephemeris = body.ephemeris
    if binding is not None and ephemeris is not binding._ephemeris:
        raise ValueError("fixed origin binding ephemeris was replaced")
    native_type = _constant_origin_ephemeris_type() if binding is None else binding._ephemeris_type
    if type(ephemeris) is not native_type:
        raise ValueError("fixed origin binding requires the installed ConstantEphemeris")
    if (ephemeris.frame_origin, ephemeris.frame_orientation) != ("SSB", "J2000"):
        raise ValueError("fixed origin binding ephemeris frame changed")
    values = physical._finite_cartesian_values(
        ephemeris.cartesian_state(0.0), "fixed origin constant state",
    )
    if tuple(v.hex() for v in values) != (*origin_hex, *([0.0.hex()] * 3)):
        raise ValueError("fixed origin binding constant state words changed")
    return bodies, body, ephemeris, native_type, origin_hex


def _bind_existing_constant_arc_origin(
    candidate_id: object, environment: physical._PhysicalEnvironment, *,
    index: int, origin: tuple[float, ...], allow_transit_origin: bool = False,
) -> _FixedOriginBinding:
    """Hold the newly installed origin references before its first native arc."""
    try:
        bodies, body, ephemeris, native_type, origin_hex = _fixed_origin_objects(
            environment, index=index, origin=origin, allow_transit_origin=allow_transit_origin,
        )
    except Exception as exc:
        physical._raise_refinement_error(candidate_id, "research-origin", str(exc), exc)
    return _FixedOriginBinding(
        environment, bodies, body, ephemeris, index, origin_hex, native_type, _FIXED_ORIGIN_SEAL,
    )


def _validate_constant_arc_origin_binding(
    candidate_id: object, environment: physical._PhysicalEnvironment,
    binding: _FixedOriginBinding, *, index: int, origin: tuple[float, ...],
    allow_transit_origin: bool = False,
) -> str:
    """Check original references/readback before reuse; never mutate the origin."""
    try:
        _fixed_origin_objects(environment, index=index, origin=origin, binding=binding,
                              allow_transit_origin=allow_transit_origin)
    except Exception as exc:
        physical._raise_refinement_error(candidate_id, "research-origin", str(exc), exc)
    return f"AriadnaResearchOrigin{index}"


def _install_constant_arc_origin(
    candidate_id: object, bodies: Any, index: int, origin: tuple[float, ...],
) -> str:
    """Install an empty constant SSB/J2000 origin; never a source of force."""
    name = f"AriadnaResearchOrigin{index}"
    try:
        import numpy as np
        from tudatpy.dynamics import environment

        bodies.create_empty_body(name, process_body=True)
        bodies.get(name).ephemeris = environment.ConstantEphemeris(
            np.asarray([*origin, 0.0, 0.0, 0.0]),
            reference_frame_origin="SSB", reference_frame_orientation="J2000",
        )
    except Exception as exc:
        physical._raise_refinement_error(candidate_id, "research-origin", str(exc), exc)
    return name


def _accepted_step_trace(
    candidate_id: object, arc: str, simulator: Any, coupled: Any,
    start_epoch_tdb_s: float, final_epoch_tdb_s: float, maximum_step_s: float,
    *, native_times: list[Any] | None = None,
) -> dict[str, object]:
    """Record native-Time accepted full steps; absolute float labels are not durations."""
    try:
        frequency = coupled.processing_settings.results_save_frequency_in_steps
        if type(frequency) is not int or frequency != 1:
            raise ValueError("accepted step trace requires saving every full step")
        times = sorted(simulator.state_history_time_object) if native_times is None else native_times
        if len(times) < 2:
            raise ValueError("accepted step trace requires native initial/final epochs")
        intervals = [(right-left).to_float() for left, right in zip(times, times[1:])]
        start_error = (times[0]-start_epoch_tdb_s).to_float()
        final_error = (times[-1]-final_epoch_tdb_s).to_float()
        span = (times[-1]-times[0]).to_float()
        values = [*intervals, start_error, final_error, span]
        if (any(not math.isfinite(value) for value in values)
                or any(not 0 < value <= maximum_step_s for value in intervals)
                or abs(start_error) > 1e-6 or abs(final_error) > 1e-6 or span <= 0):
            raise ValueError("accepted step trace progress, ceiling or native epoch differs")
        return {
            "arc": arc,
            "initial_epoch_tdb_s_hex": float(times[0].to_float()).hex(),
            "terminal_epoch_tdb_s_hex": float(times[-1].to_float()).hex(),
            "save_frequency_in_steps": frequency,
            "intervals_s_hex": [float(value).hex() for value in intervals],
            "interval_count": len(intervals),
            "minimum_interval_s_hex": float(min(intervals)).hex(),
            "maximum_interval_s_hex": float(max(intervals)).hex(),
            "native_start_error_s_hex": float(start_error).hex(),
            "native_final_error_s_hex": float(final_error).hex(),
            "native_span_s_hex": float(span).hex(),
        }
    except Exception as exc:
        physical._raise_refinement_error(candidate_id, "research-accepted-steps", str(exc), exc)

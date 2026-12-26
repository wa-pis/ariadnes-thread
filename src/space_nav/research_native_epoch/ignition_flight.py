"""Fresh E45 ignition rebaseline over the unchanged guarded native arc engine."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .ignition_budget import IgnitionBudget

from .. import research_propagation as propagation, trajectory as physical
from ..errors import EphemerisError, TrajectoryRefinementError
from ..research_e31.tnw_refusal_contract import encode
from ..research_e33.native import NativeSetup
from ..research_e33.tnw_capture import CaptureCampaign, command_digest, native_binding_probe
from ..research_e36.trial import CaseData, State, decode, mass_rate, words
from ..research_e37.flight import _checkpoint_native_handoff
from ..research_e37.inputs import PROFILES, require
from ..research_precision_profiles import IntegrationProfileId, get_profile


def evaluate(
    setup: NativeSetup, saved: CaseData, profile: IntegrationProfileId, directory: Path,
    save_arc: Callable[[int, CaseData], None], *,
    prefix_check: Callable[[CaseData], None] | None = None,
    endpoint_check: Callable[[int, CaseData], None] | None = None,
    cancelled: Callable[[], None] | None = None,
) -> CaseData:
    """Run fresh E45 forward halves in SI/SSB/J2000 with exact local7 carry.

    Original epoch gates and native handoff checks precede raw publication.
    The caller's endpoint callback must admit each published arc before any
    further dispatch, and owns one active CaptureSession scope. No archived
    state is used as an integration initial condition.
    """
    from .ignition_budget import IgnitionBudget
    from .ignition_contract import plan

    frozen = plan(saved)
    budget = IgnitionBudget(setup.seed.candidate.candidate_id, plan=frozen,
                            profile=profile, cancelled=cancelled)
    return _evaluate_plan(setup, saved, profile, directory, save_arc, frozen=frozen,
        budget=budget, prefix_check=prefix_check, endpoint_check=endpoint_check,
        cancelled=cancelled)


def evaluate_trial(
    setup: NativeSetup, saved: CaseData, profile: IntegrationProfileId, directory: Path,
    save_arc: Callable[[int, CaseData], None], *,
    prefix_check: Callable[[CaseData], None] | None = None,
    endpoint_check: Callable[[int, CaseData], None] | None = None,
    cancelled: Callable[[], None] | None = None,
) -> CaseData:
    """Run one trial's whole forward half through the shared guarded arc engine."""
    from .ignition_budget import TrialIgnitionBudget
    from .ignition_contract import trial_plan

    frozen = trial_plan(saved)
    budget = TrialIgnitionBudget(setup.seed.candidate.candidate_id, plan=frozen,
                                 profile=profile, cancelled=cancelled)
    return _evaluate_plan(setup, saved, profile, directory, save_arc, frozen=frozen,
        budget=budget, prefix_check=prefix_check, endpoint_check=endpoint_check,
        cancelled=cancelled)


def _evaluate_plan(
    setup: NativeSetup, saved: CaseData, profile: IntegrationProfileId, directory: Path,
    save_arc: Callable[[int, CaseData], None], *, frozen: CaseData,
    budget: "IgnitionBudget", prefix_check: Callable[[CaseData], None] | None,
    endpoint_check: Callable[[int, CaseData], None] | None,
    cancelled: Callable[[], None] | None,
) -> CaseData:
    from .ignition_contract import profile_settings

    require(callable(save_arc) and callable(endpoint_check), "ignition publication and endpoint checks are required")
    require(prefix_check is None or callable(prefix_check), "ignition prefix check must be callable")
    require(cancelled is None or callable(cancelled), "ignition cancellation check must be callable")
    segments = frozen["segments"]
    seed, env = setup.seed, setup.environment
    candidate, vehicle = seed.candidate.candidate_id, seed.scenario.spacecraft
    start, cutoff, day, ignition, finish = decode(saved["epochs"], 5)
    controls = decode(saved["controls_hex"], 6)
    require(profile in PROFILES and env.initial_epoch_tdb_s == start and env.final_epoch_tdb_s == finish,
            "configured ignition profile or full force interval differs")
    require((start + controls[2], finish - controls[5]) == (cutoff, ignition)
            and start < cutoff < day < ignition < finish
            and physical._prepare_burn_controls(candidate, vehicle, start, finish, controls) == controls,
            "configured ignition controls or mission boundaries differ")
    pin = seed.resources.qualification_sha256
    capture = CaptureCampaign(directory, candidate_id=candidate, inputs_sha256=seed.sha256,
                              command_sha256=command_digest(controls), qualification_sha256=pin,
                              binding_probe=native_binding_probe(pin))
    capture.begin_trial()
    budget.begin_control()
    state, mass = seed.initial_state_si, seed.initial_mass_kg
    local: tuple[float, ...] | None = None
    origins: dict[int, tuple[float, ...]] = {}
    bindings: dict[int, object] = {}
    previous_end: object | None = None
    previous_snapshot: CaseData | None = None
    arc_records = 0
    boundaries: list[CaseData] = []
    error: CaseData | None = None
    status = "complete"
    publication_errors: list[CaseData] = []
    handled = (EphemerisError, TrajectoryRefinementError, OSError, TypeError, ValueError,
               ArithmeticError, RuntimeError)
    for segment in segments:
        index, name = segment["index"], segment["name"]
        at, end = (float.fromhex(segment[key]) for key in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex"))
        engine = "departure" if index == 0 else None
        arc_kind = "departure-burn" if index == 0 else "coast"
        settings = get_profile(profile).settings_for(arc_kind)
        require(settings == profile_settings(profile, coast=engine is None),
                "ignition profile settings differ from the admitted plan")
        slot = segment["origin_slot"]
        install = index > 0 and slot not in origins
        require(slot == (0 if index == 0 else 1 if segment["logical_arc"] == "day-coast" else 3)
                and (index == 0 or segment["logical_arc"] in ("day-coast", "transit-coast")),
                "ignition original logical origin slot differs")
        origin = state[:3] if index == 0 or install else origins.get(slot)
        if index == 0 or install:
            local = (0.0, 0.0, 0.0, *state[3:])
        if install:
            require(slot not in origins and origin is not None, "ignition logical origin installed twice")
            origins[slot] = origin
        require(local is not None and origin is not None, "ignition local state/origin is missing")
        data: CaseData = {"name": name, "settings": settings, "entry": words((*state, mass)),
                          "attempted": False, "complete": False, "native_epochs": None,
                          "end": None, "origin": [], "checks": 0, "history": [], "last_admissible": None,
                          "first_rejected": None, "termination_samples": [], "segment": dict(segment),
                          "local_entry_si_hex": words((*local, mass)), "local_end_si_hex": None,
                          "origin_action": "burn" if index == 0 else "install" if install else "reuse",
                          "origin_binding": None, "native_handoff": {}}
        arc_records += 1
        before = budget.native_arc_propagations
        kind = "entry"
        failure: BaseException | None = None

        def observe(epoch: float, vehicle_state: State, m: float, bodies: dict[str, State],
                    refusal: str | None) -> None:
            sample = {"epoch": epoch.hex(), "vehicle": words((*vehicle_state, m)), "kind": kind,
                      "mars": words(bodies["Mars"]), "moon": words(bodies["Moon"]),
                      "positions": {body: words(x[:3]) for body, x in bodies.items()}}
            data["checks"] += 1
            if m == vehicle.dry_mass_kg:
                refusal = "rejected-dry-mass"
            if refusal is not None:
                if data["first_rejected"] is None:
                    data["first_rejected"] = sample | {"reason": refusal}
            else:
                data["last_admissible"] = sample
                if kind == "history":
                    data["history"].append(sample)
                elif kind == "termination" and engine is None:
                    data["termination_samples"].append(sample)

        def check(epoch: float, sample: object, m: object) -> None:
            refusal = physical._classify_environment_trial_state(
                budget, env, epoch, sample, m, vehicle.dry_mass_kg, body_observer=observe,
            )
            if m == vehicle.dry_mass_kg:
                refusal = "rejected-dry-mass"
            if refusal is not None:
                raise TrajectoryRefinementError(f"{name} at {epoch} TDB s: {refusal}")

        def history_check(epoch: float, sample: object, m: object) -> None:
            nonlocal kind
            kind = "history"
            check(epoch, sample, m)

        def remember(fault: BaseException) -> None:
            nonlocal error, status
            if error is not None:
                return
            status = ("tnw-refused" if capture.status == "captured" else
                      "guard-refused" if data["first_rejected"] is not None else "blocked")
            error = {"type": type(fault).__name__, "message": str(fault), "stage": name}
            if isinstance(fault, Exception):
                try:
                    capture.remember_error(profile=profile, arc=name, error=fault,
                        native_arc_started=budget.native_arc_propagations > before,
                        partial_boundaries=list(boundaries))
                except BaseException as secondary:
                    fault.add_note(f"ignition first-error capture also failed: {secondary!r}")
                    publication_errors.append({"index": index, "type": type(secondary).__name__,
                                               "message": str(secondary)})

        def bind_origin(binding: object) -> None:
            require(install and slot not in bindings, "ignition logical coast origin installed twice")
            record = getattr(binding, "as_record", None)
            require(callable(record), "ignition origin binding lacks its receipt")
            receipt = record()
            require(receipt["index"] == slot and receipt["origin_position_m_hex"] == words(origin),
                    "ignition origin installation receipt differs")
            bindings[slot] = binding
            data["origin_binding"] = receipt

        try:
            if cancelled is not None:
                cancelled()
            check(at, state, mass)
            kind = "termination"
            window = capture.for_arc(profile, engine) if engine is not None else None
            if engine is not None:
                physical._install_tnw_engine(candidate, env.bodies, vehicle, engine,
                                             *controls[:2], refusal_recorder=window)
            forces = physical._build_arc_force_models(candidate, env, burn_id=engine)

            def integrator() -> object:
                result = physical._build_integrator_from_profile(candidate, arc_kind, settings)
                from ..research_native_epoch.capture import stage_terminal_constructor_argument

                stage_terminal_constructor_argument(settings, result)
                return result

            optional: CaseData = {}
            local_history: list[CaseData] = []
            if install:
                optional["origin_binding_sink"] = bind_origin
            elif engine is None:
                binding = bindings.get(slot)
                require(binding is not None, "ignition coast origin binding is missing")
                record = getattr(binding, "as_record", None)
                require(callable(record), "ignition origin binding lost its receipt")
                data["origin_binding"] = record()
                optional["origin_binding"] = binding
            if slot == 3:
                optional["allow_transit_origin"] = True
            if engine is None:
                optional["retained_history"] = local_history
            if cancelled is not None:
                cancelled()
            budget.prepare_segment(segment)
            new_state, new_mass, new_local, _, keys = propagation._run_sampled_arc(
                budget, env, physical._import_tudat_propagation_setup(), arc_kind,
                index=segment["origin_slot"], epoch=at, end=end, state=state, local_state=local,
                mass=mass, origin=origin, burn_id=engine, accelerations=forces, check_state=check,
                build_integrator=integrator, first_in_evaluation=index == 0, origin_rows=data["origin"],
                exact_native_start=True, tnw_capture=window, history_check_state=history_check, **optional,
            )
            terminal_local = words((*new_local, new_mass))
            require(keys is not None and len(keys) >= 2, "missing ignition native epoch keys")
            data["native_epochs"] = [propagation._exact_native_epoch_receipt(key, epoch)
                                     for key, epoch in ((keys[0], at), (keys[-1], end))]
            _checkpoint_native_handoff(previous_end, previous_snapshot, keys[0], keys[-1], data["native_handoff"])
            updated = words((*new_state, new_mass))
            require(data["history"][0]["vehicle"] == data["entry"]
                    and data["history"][-1]["vehicle"] == updated,
                    "ignition native history did not carry exact boundary words")
            if engine is None:
                require(len(local_history) == len(keys) == len(data["history"])
                        and all(local_row["epoch_tdb_s_hex"] == ssb_row["epoch"]
                                for local_row, ssb_row in zip(local_history, data["history"], strict=True)),
                        "ignition raw local/scientific row count or epoch words differ")
                require(bool(local_history) and local_history[0]["local_si_hex"] == data["local_entry_si_hex"]
                        and local_history[-1]["local_si_hex"] == terminal_local,
                        "ignition raw local history did not carry exact boundary words")
                require(all(row["local_si_hex"][6] == mass.hex() for row in local_history)
                        and all(row["vehicle"][6] == mass.hex() for row in data["history"])
                        and new_mass.hex() == mass.hex(), "ignition coast changed mass words")
                require(slot in bindings, "ignition coast installation lineage is missing")
            else:
                used = mass_rate(vehicle) * (end - at)
                require(abs(mass - new_mass - used) <= max(1e-8, 1e-11 * used), "powered mass law differs")
            data.update(complete=True, end=updated, local_end_si_hex=terminal_local)
            if index == 0:
                boundaries.append({"label": "departure-ignition", "epoch_tdb_s_hex": at.hex(),
                                   "state_si_hex": data["entry"][:6], "mass_kg_hex": data["entry"][6]})
            boundaries.append({"label": "departure-cutoff" if index == 0 else name,
                               "epoch_tdb_s_hex": end.hex(), "state_si_hex": updated[:6],
                               "mass_kg_hex": updated[6]})
        except BaseException as fault:
            failure = fault
            remember(fault)
        data["attempted"] = budget.native_arc_propagations > before
        if data["complete"]:
            data["termination_samples"] = []
        published: bytes | None = None
        try:
            published = encode(data)
            save_arc(index, data)
            require(encode(data) == published, "published ignition record mutated during publication")
        except BaseException as fault:
            publication_errors.append({"index": index, "type": type(fault).__name__, "message": str(fault)})
            if failure is None:
                failure = fault
                remember(fault)
        if failure is None:
            try:
                if index == 0 and prefix_check is not None:
                    prefix_check(data)
                assert endpoint_check is not None
                endpoint_check(index, data)
                require(encode(data) == published, "published ignition record mutated during endpoint check")
                budget.accept_segment(segment)
            except BaseException as fault:
                failure = fault
                remember(fault)
        if failure is not None:
            budget.stop()
            if not isinstance(failure, handled):
                raise failure
            break
        state, mass, local = new_state, new_mass, new_local
        previous_end = keys[-1]
        previous_snapshot = data["native_handoff"]["current_end"]
    return {"profile": profile, "status": status, "attempted_arcs": budget.native_arc_propagations,
            "arc_records": arc_records, "capture": capture.evidence(), "error": error,
            "publication_errors": publication_errors, "budget": budget.as_record()}

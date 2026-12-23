"""One profile of the fixed E37 transfer, using the existing native arc engine."""

from __future__ import annotations

from collections.abc import Callable
import math
from pathlib import Path
import sys
from typing import cast

from .inputs import ARCS, BOUNDARIES, ORIGIN_SLOTS, PROFILES, ROLES, SETTINGS, require
from .. import research_propagation as propagation, trajectory as physical
from ..errors import EphemerisError, TrajectoryRefinementError
from ..research_e33.native import NativeSetup
from ..research_e33.tnw_capture import CaptureCampaign, command_digest, native_binding_probe
from ..research_e36.trial import CaseData, State, decode, mass_rate, words
from ..research_precision_profiles import IntegrationProfileId, get_profile


def boundary(epoch: CaseData, state: list[str]) -> CaseData:
    return {"epoch": epoch, "state": state}


def reached(arcs: list[CaseData]) -> list[CaseData]:
    complete = [a for a in arcs if a["native_epochs"] is not None and a["end"] is not None]
    if not complete:
        return []
    first = complete[0]
    return [boundary(first["native_epochs"][0], first["entry"]), *(
        boundary(arc["native_epochs"][1], arc["end"]) for arc in complete
    )]


def require_checkpoint(arcs: list[CaseData], prefix: CaseData) -> None:
    observed = reached(arcs)[:3]
    expected = [boundary(at, state) for at, state in zip(prefix["epochs"], prefix["states"], strict=True)]
    require(observed == expected, "same-profile E36 native checkpoint differs")


def evaluate(
    setup: NativeSetup, saved: CaseData, profile: IntegrationProfileId, directory: Path,
    save_arc: Callable[[int, CaseData], None], *, approach_only: bool = False,
    stop_after_day: bool = False,
) -> CaseData:
    """Use propagated state only; return first failure and the attempted arc ledger."""
    require(type(stop_after_day) is bool and (not stop_after_day or approach_only),
            "day-only diagnostic requires approach-only mode")
    seed, env = setup.seed, setup.environment
    candidate, vehicle = seed.candidate.candidate_id, seed.scenario.spacecraft
    start, cutoff, day, ignition, finish = epochs = decode(saved["epochs"], 5)
    controls = decode(saved["controls_hex"], 6)
    require(profile in PROFILES and env.initial_epoch_tdb_s == start and env.final_epoch_tdb_s == finish,
            "configured profile or force interval differs")
    require((start + controls[2], finish - controls[5]) == (cutoff, ignition)
            and start < cutoff < day < ignition < finish
            and physical._prepare_burn_controls(candidate, vehicle, start, finish, controls) == controls,
            "configured controls or boundaries differ")
    pin = seed.resources.qualification_sha256
    capture = CaptureCampaign(directory, candidate_id=candidate, inputs_sha256=seed.sha256,
                              command_sha256=command_digest(controls), qualification_sha256=pin,
                              binding_probe=native_binding_probe(pin))
    capture.begin_trial()
    budget = physical._RefinementBudget(candidate, sys.float_info.max, max_arcs_per_evaluation=4)
    budget.begin_control()
    state, mass = seed.initial_state_si, seed.initial_mass_kg
    error = None
    status = "complete"
    arcs: list[CaseData] = []
    selected_arcs = ARCS[:2] if stop_after_day else ARCS[:3] if approach_only else ARCS
    for i, name in enumerate(selected_arcs):
        at, end = epochs[i:i + 2]
        engine = "departure" if i == 0 else "arrival" if i == 3 else None
        settings = get_profile(profile).settings_for(SETTINGS[i])
        data: CaseData = {"name": name, "settings": settings, "entry": words((*state, mass)),
                          "attempted": False, "complete": False, "native_epochs": None,
                          "end": None, "origin": [], "checks": 0, "history": [], "last_admissible": None,
                          "first_rejected": None, "termination_samples": []}
        arcs.append(data)
        before = budget.native_arc_propagations
        kind = "entry"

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
                elif kind == "termination" and i in (1, 2):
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

        try:
            check(at, state, mass)
            if i == 3:
                reserve = mass - mass_rate(vehicle) * (end - at) - vehicle.dry_mass_kg
                require(reserve > 0, "fixed arrival burn lacks positive dry-mass reserve")
            kind = "termination"
            window = capture.for_arc(profile, engine) if engine is not None else None
            if engine is not None:
                off = 0 if i == 0 else 3
                physical._install_tnw_engine(candidate, env.bodies, vehicle, engine,
                                             *controls[off:off + 2], refusal_recorder=window)
            forces = physical._build_arc_force_models(candidate, env, burn_id=engine)

            def integrator() -> object:
                result = physical._build_integrator_from_profile(candidate, SETTINGS[i], settings)
                from ..research_native_epoch.capture import stage_terminal_constructor_argument

                stage_terminal_constructor_argument(settings, result)
                return result

            new_state, new_mass, _, _, keys = propagation._run_sampled_arc(
                budget, env, physical._import_tudat_propagation_setup(), SETTINGS[i],
                index=ORIGIN_SLOTS[i], epoch=at, end=end, state=state, local_state=(0.0, 0.0, 0.0, *state[3:]),
                mass=mass, origin=state[:3], burn_id=engine, accelerations=forces, check_state=check,
                build_integrator=integrator, first_in_evaluation=i == 0, origin_rows=data["origin"],
                exact_native_start=True, tnw_capture=window, history_check_state=history_check,
            )
            if keys is None:
                raise ValueError("missing exact native epoch keys")
            data["native_epochs"] = [propagation._exact_native_epoch_receipt(key, epoch)
                                     for key, epoch in zip(keys, (at, end), strict=True)]
            updated = words((*new_state, new_mass))
            require(data["history"][0]["vehicle"] == data["entry"]
                    and data["history"][-1]["vehicle"] == updated, "native history did not carry exact boundary words")
            if engine is None:
                require(new_mass == mass, "coast changed mass")
            else:
                used = mass_rate(vehicle) * (end - at)
                require(abs(mass - new_mass - used) <= max(1e-8, 1e-11 * used), "powered mass law differs")
            data.update(complete=True, end=updated)
            state, mass = new_state, new_mass
            if i == 1 and not approach_only:
                require_checkpoint(arcs, saved["prefix"][ROLES[PROFILES.index(profile)]])
        except (EphemerisError, TrajectoryRefinementError, OSError, TypeError, ValueError, ArithmeticError,
                RuntimeError) as fault:
            rejected = data["first_rejected"]
            status = ("tnw-refused" if capture.status == "captured" else
                      "guard-refused" if rejected is not None else "blocked")
            error = {"type": type(fault).__name__, "message": str(fault), "stage": name}
            capture.remember_error(profile=profile, arc=name, error=fault,
                native_arc_started=budget.native_arc_propagations > before, partial_boundaries=[
                    {"label": label, "epoch_tdb_s_hex": b["epoch"]["actual"],
                     "state_si_hex": b["state"][:6], "mass_kg_hex": b["state"][6]}
                    for label, b in zip(BOUNDARIES, reached(arcs))
                ])
        data["attempted"] = budget.native_arc_propagations > before
        if data["complete"]:
            data["termination_samples"] = []  # Native accepted history supersedes callback samples.
        save_arc(i, data)
        if error is not None:
            break
    return {"profile": profile, "status": status, "attempted_arcs": budget.native_arc_propagations,
            "arc_records": len(arcs), "capture": capture.evidence(), "error": error}


def approach(sample: CaseData, goal: CaseData) -> CaseData:
    """Compute one sampled Mars-relative diagnostic; all numeric fields use SI."""
    vehicle, mars = decode(sample["vehicle"], 7), decode(sample["mars"], 6)
    r = cast(physical.Vector3, tuple(a - b for a, b in zip(vehicle[:3], mars[:3], strict=True)))
    v = cast(physical.Vector3, tuple(a - b for a, b in zip(vehicle[3:6], mars[3:], strict=True)))
    radius, speed = math.hypot(*r), math.hypot(*v)
    require(radius > 0, "Mars-relative diagnostics undefined at the center")
    h = physical._cross_product(r, v)
    inc, node = goal["inclination_rad"], goal["raan_rad"]
    normal = (math.sin(inc) * math.sin(node), -math.sin(inc) * math.cos(node), math.cos(inc))
    angle = math.atan2(math.hypot(*physical._cross_product(h, normal)), math.fsum(
        a * b for a, b in zip(h, normal, strict=True))) if math.hypot(*h) else None
    return {"epoch_tdb_s": float.fromhex(sample["epoch"]), "position_m": r, "velocity_m_s": v,
            "distance_m": radius, "speed_m_s": speed, "radial_m_s": math.fsum(
                a * b for a, b in zip(r, v, strict=True)) / radius,
            "energy_j_kg": speed**2 / 2 - goal["gm_m3_s2"] / radius, "plane_angle_rad": angle,
            "mass_kg": vehicle[-1]}

def _checkpoint_native_handoff(
    previous: object | None, previous_snapshot: CaseData | None,
    first: object, last: object, receipt: CaseData,
) -> None:
    """Prove actual key/component carry only after both original epoch gates."""
    from ..research_native_epoch.capture import _scalar, _snapshot

    receipt.update(previous_end=None, current_first=_snapshot(first), current_end=_snapshot(last),
                   equal=None, components_equal=None)
    for key in ("current_first", "current_end"):
        require(receipt[key]["status"] == "exact", f"checkpoint {key} scalar witness unavailable")
    require(receipt["current_first"]["type"] == receipt["current_end"]["type"],
            "checkpoint native key types differ")
    if previous is None:
        require(previous_snapshot is None, "checkpoint lacks its previous actual key")
        return
    receipt["previous_end"] = _snapshot(previous)
    require(receipt["previous_end"]["status"] == "exact", "previous checkpoint scalar witness unavailable")
    require(receipt["previous_end"] == previous_snapshot, "previous checkpoint native key changed")
    same = first == previous
    receipt["equal"] = _scalar(same)
    component_keys = ("type", "full_periods", "seconds_into_period_hex")
    receipt["components_equal"] = all(
        receipt["previous_end"][key] == receipt["current_first"][key] for key in component_keys
    )
    require(same is True and receipt["components_equal"] is True,
            "checkpoint actual native first key differs from previous endpoint")


def evaluate_checkpoint_ladder(
    setup: NativeSetup, saved: CaseData, profile: IntegrationProfileId, directory: Path,
    save_arc: Callable[[int, CaseData], None], *,
    prefix_check: Callable[[CaseData], None] | None = None,
    endpoint_check: Callable[[int, CaseData], None] | None = None,
    cancelled: Callable[[], None] | None = None,
) -> CaseData:
    """Run the optional E44 fixed ladder in SI/SSB/J2000, preserving local7.

    ``save_arc`` publishes raw data before the required ``endpoint_check``
    admits the next dispatch. Its proof/comparison disposition belongs to the
    caller's separate ledger; a published native completion is never rewritten.
    Cancellation callbacks may raise, including KeyboardInterrupt. Legacy
    ``evaluate`` and its default four-arc path remain unchanged.
    """
    from ..research_e31.tnw_refusal_contract import encode
    from ..research_native_epoch.ladder_contract import plan

    require(callable(save_arc) and callable(endpoint_check), "checkpoint publication and endpoint checks are required")
    require(prefix_check is None or callable(prefix_check), "checkpoint prefix check must be callable")
    require(cancelled is None or callable(cancelled), "checkpoint cancellation check must be callable")
    segments = plan(saved)["segments"]
    seed, env = setup.seed, setup.environment
    candidate, vehicle = seed.candidate.candidate_id, seed.scenario.spacecraft
    start, cutoff, day, ignition, finish = decode(saved["epochs"], 5)
    controls = decode(saved["controls_hex"], 6)
    require(profile in PROFILES and env.initial_epoch_tdb_s == start and env.final_epoch_tdb_s == finish,
            "configured checkpoint profile or full force interval differs")
    require((start + controls[2], finish - controls[5]) == (cutoff, ignition)
            and start < cutoff < day < ignition < finish
            and physical._prepare_burn_controls(candidate, vehicle, start, finish, controls) == controls,
            "configured checkpoint controls or mission boundaries differ")
    pin = seed.resources.qualification_sha256
    capture = CaptureCampaign(directory, candidate_id=candidate, inputs_sha256=seed.sha256,
                              command_sha256=command_digest(controls), qualification_sha256=pin,
                              binding_probe=native_binding_probe(pin))
    capture.begin_trial()
    budget = physical._RefinementBudget(candidate, sys.float_info.max, max_arcs_per_evaluation=len(segments))
    budget.begin_control()
    state, mass = seed.initial_state_si, seed.initial_mass_kg
    local: tuple[float, ...] | None = None
    coast_origin: tuple[float, ...] | None = None
    coast_binding: object | None = None
    previous_end: object | None = None
    previous_snapshot: CaseData | None = None
    arcs: list[CaseData] = []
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
        origin = state[:3] if index <= 1 else coast_origin
        if index <= 1:
            local = (0.0, 0.0, 0.0, *state[3:])
        if index == 1:
            coast_origin = origin
        require(local is not None and origin is not None, "checkpoint local state/origin is missing")
        data: CaseData = {"name": name, "settings": settings, "entry": words((*state, mass)),
                          "attempted": False, "complete": False, "native_epochs": None,
                          "end": None, "origin": [], "checks": 0, "history": [], "last_admissible": None,
                          "first_rejected": None, "termination_samples": [], "segment": dict(segment),
                          "local_entry_si_hex": words((*local, mass)), "local_end_si_hex": None,
                          "origin_action": "burn" if index == 0 else "install" if index == 1 else "reuse",
                          "origin_binding": None, "native_handoff": {}}
        arcs.append(data)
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
                complete = reached(arcs)
                labels = ["departure-ignition", "departure-cutoff", *(
                    item["name"] for item in segments[1:]
                )]
                capture.remember_error(profile=profile, arc=name, error=fault,
                    native_arc_started=budget.native_arc_propagations > before, partial_boundaries=[
                        {"label": label, "epoch_tdb_s_hex": b["epoch"]["actual"],
                         "state_si_hex": b["state"][:6], "mass_kg_hex": b["state"][6]}
                        for label, b in zip(labels, complete)
                    ])

        def bind_origin(binding: object) -> None:
            nonlocal coast_binding
            require(coast_binding is None, "checkpoint coast origin installed twice")
            record = getattr(binding, "as_record", None)
            require(callable(record), "checkpoint origin binding lacks its receipt")
            coast_binding = binding
            data["origin_binding"] = record()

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
            if index == 1:
                optional["origin_binding_sink"] = bind_origin
            elif index > 1:
                require(coast_binding is not None, "checkpoint coast origin binding is missing")
                record = getattr(coast_binding, "as_record", None)
                require(callable(record), "checkpoint origin binding lost its receipt")
                data["origin_binding"] = record()
                optional["origin_binding"] = coast_binding
            if engine is None:
                optional["retained_history"] = local_history
            if cancelled is not None:
                cancelled()
            new_state, new_mass, new_local, _, keys = propagation._run_sampled_arc(
                budget, env, physical._import_tudat_propagation_setup(), arc_kind,
                index=segment["origin_slot"], epoch=at, end=end, state=state, local_state=local,
                mass=mass, origin=origin, burn_id=engine, accelerations=forces, check_state=check,
                build_integrator=integrator, first_in_evaluation=index == 0, origin_rows=data["origin"],
                exact_native_start=True, tnw_capture=window, history_check_state=history_check, **optional,
            )
            terminal_local = words((*new_local, new_mass))
            require(keys is not None and len(keys) >= 2, "missing checkpoint native epoch keys")
            data["native_epochs"] = [propagation._exact_native_epoch_receipt(key, epoch)
                                     for key, epoch in ((keys[0], at), (keys[-1], end))]
            _checkpoint_native_handoff(previous_end, previous_snapshot, keys[0], keys[-1], data["native_handoff"])
            updated = words((*new_state, new_mass))
            require(data["history"][0]["vehicle"] == data["entry"]
                    and data["history"][-1]["vehicle"] == updated,
                    "checkpoint native history did not carry exact boundary words")
            if engine is None:
                require(len(local_history) == len(keys) == len(data["history"])
                        and all(local_row["epoch_tdb_s_hex"] == ssb_row["epoch"]
                                for local_row, ssb_row in zip(local_history, data["history"], strict=True)),
                        "checkpoint raw local/scientific row count or epoch words differ")
                require(bool(local_history) and local_history[0]["local_si_hex"] == data["local_entry_si_hex"]
                        and local_history[-1]["local_si_hex"] == terminal_local,
                        "checkpoint raw local history did not carry exact boundary words")
                require(all(row["local_si_hex"][6] == mass.hex() for row in local_history)
                        and all(row["vehicle"][6] == mass.hex() for row in data["history"])
                        and new_mass.hex() == mass.hex(), "checkpoint coast changed mass words")
                require(coast_binding is not None, "checkpoint coast installation lineage is missing")
            else:
                used = mass_rate(vehicle) * (end - at)
                require(abs(mass - new_mass - used) <= max(1e-8, 1e-11 * used), "powered mass law differs")
            data.update(complete=True, end=updated, local_end_si_hex=terminal_local)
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
            require(encode(data) == published, "published checkpoint record mutated during publication")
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
                require(encode(data) == published, "published checkpoint record mutated during endpoint check")
            except BaseException as fault:
                failure = fault
                remember(fault)
        if failure is not None:
            if not isinstance(failure, handled):
                raise failure
            break
        state, mass, local = new_state, new_mass, new_local
        previous_end = keys[-1]
        previous_snapshot = data["native_handoff"]["current_end"]
    return {"profile": profile, "status": status, "attempted_arcs": budget.native_arc_propagations,
            "arc_records": len(arcs), "capture": capture.evidence(), "error": error,
            "publication_errors": publication_errors}

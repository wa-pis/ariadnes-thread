"""One signed-time arrival burn through the unchanged native force and TNW engine."""

from __future__ import annotations

from pathlib import Path
import sys

from . import evidence as ev
from .. import research_propagation as propagation, trajectory as physical
from ..errors import EphemerisError, TrajectoryRefinementError
from ..research_e33.native import NativeSetup
from ..research_e33.tnw_capture import CaptureCampaign, command_digest, native_binding_probe
from ..research_e36.trial import CaseData, State, decode, mass_rate, words
from ..research_precision_profiles import get_profile


def evaluate(setup: NativeSetup, plan: CaseData, role: str, leg: str,
             entry: list[str], directory: Path, *, coast_duration_s: float | None = None) -> CaseData:
    """Run one guarded arc, with an optional backward no-thrust coast at ignition."""
    seed, env = setup.seed, setup.environment
    profile = ev.PROFILES[ev.ROLES.index(role)]
    controls = decode(plan["saved"]["saved"]["controls_hex"], 6)
    t0, _, _, at, finish = decode(plan["saved"]["saved"]["epochs"], 5)
    vehicle = seed.scenario.spacecraft
    name = seed.candidate.candidate_id
    ev.need(leg in ("reverse", "forward") and env.initial_epoch_tdb_s <= at < finish <= env.final_epoch_tdb_s
            and physical._prepare_burn_controls(name, vehicle, t0, finish, controls) == controls,
            "native arc is not the fixed admissible Mars burn")
    coasting = coast_duration_s is not None
    if coasting:
        ev.need(leg == "reverse" and 0 < coast_duration_s <= at-env.initial_epoch_tdb_s,
                "invalid backward coast duration")
    backward = leg == "reverse"
    arc = "coast" if coasting else ev.ARC
    start, stop = ((at, at-coast_duration_s) if coasting else (finish, at)) if backward else (at, finish)
    values = decode(entry, 7)
    state, mass = values[:6], values[-1]
    local = (0., 0., 0., *state[3:])
    settings = get_profile(profile).settings_for(arc)
    if backward:
        settings["initial_step_s"] = -float(settings["initial_step_s"])
    pin = seed.resources.qualification_sha256
    capture = CaptureCampaign(directory, candidate_id=name, inputs_sha256=seed.sha256,
                              command_sha256=command_digest(controls), qualification_sha256=pin,
                              binding_probe=native_binding_probe(pin))
    capture.begin_trial()
    budget = physical._RefinementBudget(name, sys.float_info.max, max_arcs_per_evaluation=1)
    budget.begin_control()
    data: CaseData = {"role": role, "leg": leg, "profile": profile, "settings": settings, "entry": entry,
                      "end": None, "epochs": None, "origin": [], "history": [], "checks": 0,
                      "last_admissible": None, "first_rejected": None, "error": None,
                      "attempted": False, "status": "complete"}
    kind = "entry"

    def observe(epoch: float, x: State, m: float, bodies: dict[str, State], refused: str | None) -> None:
        row = {"epoch": epoch.hex(), "vehicle": words((*x, m)), "kind": kind,
               "positions": {b: words(y[:3]) for b, y in bodies.items()},
               "mars": words(bodies["Mars"]), "moon": words(bodies["Moon"])}
        data["checks"] += 1
        if m <= vehicle.dry_mass_kg:
            refused = "rejected-dry-mass"
        if refused is not None:
            if data["first_rejected"] is None:
                data["first_rejected"] = row | {"reason": refused}
        else:
            data["last_admissible"] = row
            if kind == "history":
                data["history"].append(row)

    def check(epoch: float, sample: object, m: object) -> None:
        reason = physical._classify_environment_trial_state(
            budget, env, epoch, sample, m, vehicle.dry_mass_kg, body_observer=observe,
        )
        if m == vehicle.dry_mass_kg:
            reason = "rejected-dry-mass"
        if reason is not None:
            raise TrajectoryRefinementError(f"{leg} at {epoch} TDB s: {reason}")

    def history(epoch: float, sample: object, m: object) -> None:
        nonlocal kind
        kind = "history"
        check(epoch, sample, m)

    try:
        check(start, state, mass)
        kind = "termination"
        window = None
        if not coasting:
            window = capture.for_arc(profile, "arrival")
            physical._install_tnw_engine(name, env.bodies, vehicle, "arrival", *controls[3:5], refusal_recorder=window)
        burn_id = None if coasting else "arrival"
        forces = physical._build_arc_force_models(name, env, burn_id=burn_id)
        next_state, next_mass, _, _, keys = propagation._run_sampled_arc(
            budget, env, physical._import_tudat_propagation_setup(), arc, index=3 if coasting else 2, epoch=start, end=stop,
            state=state, local_state=local, mass=mass, origin=state[:3], burn_id=burn_id, accelerations=forces,
            check_state=check, build_integrator=lambda: physical._build_integrator_from_profile(name, arc, settings),
            first_in_evaluation=True, origin_rows=data["origin"], exact_native_start=True, backward=backward,
            tnw_capture=window, history_check_state=history,
        )
        if keys is None:
            raise ValueError("missing real native epoch keys")
        receipt = [propagation._exact_native_epoch_receipt(key, epoch)
                   for key, epoch in zip(keys, (start, stop), strict=True)]
        actual = words((*next_state, next_mass))
        if coasting:
            ev.need(mass.hex() == next_mass.hex(), "backward coast changed mass")
        else:
            used = mass_rate(vehicle)*(stop-start)
            ev.need(abs(mass-next_mass-used) <= max(1e-8, 1e-11*abs(used)), "signed finite-burn mass law differs")
        ev.need(data["history"][0]["vehicle"] == entry and data["history"][-1]["vehicle"] == actual,
                "native entry or exit state differs from retained history")
        data.update(epochs=receipt, end=actual)
    except (EphemerisError, TrajectoryRefinementError, OSError, TypeError, ValueError, ArithmeticError,
            RuntimeError) as fault:
        data["status"] = ("tnw-refused" if capture.status == "captured" else
                          "guard-refused" if data["first_rejected"] is not None else "blocked")
        data["error"] = {"type": type(fault).__name__, "message": str(fault)}
        if not coasting:
            capture.remember_error(profile=profile, arc=arc, error=fault,
                                   native_arc_started=budget.native_arc_propagations == 1, partial_boundaries=[])
    data["attempted"] = budget.native_arc_propagations == 1
    data["capture"] = capture.evidence()
    return data

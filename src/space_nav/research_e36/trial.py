"""Private M3 lunar seed screen; coordinates are SI/SSB/J2000, time TDB/J2000."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any, cast

from .. import ephemeris, explorer, research_propagation as propagation, trajectory as physical
from ..errors import EphemerisError, TrajectoryRefinementError
from ..models import SpacecraftSpec
from ..research_e31.tnw_refusal_contract import encode
from ..research_e33 import native
from ..research_e33.admission import FrozenSeed
from ..research_e33.tnw_capture import CaptureCampaign, command_digest, native_binding_probe
from ..research_precision_profiles import (
    FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID, IntegrationProfileId, get_profile,
)

ARCHIVED_SEED = "025984b8b1eb540a9d293a3c946207560075514e36bce5821f6e638393206dda"
HORIZON_S = 86400.0
MOON_GUARD_M = 1_737_400.0
T2 = FIXED_ORIGIN_PROFILE_IDS[2]
T3 = STEP_REFINEMENT_PROFILE_ID
CaseData = dict[str, Any]
State = physical.Cartesian6


def words(values: tuple[float, ...]) -> list[str]:
    return [v.hex() for v in values]


def decode(values: object, size: int) -> tuple[float, ...]:
    if not isinstance(values, list) or len(values) != size or any(type(w) is not str for w in values):
        raise ValueError(f"expected {size} canonical binary64 words")
    numbers = tuple(map(float.fromhex, values))
    if not all(map(math.isfinite, numbers)) or words(numbers) != values:
        raise ValueError("nonfinite or noncanonical binary64 words")
    return numbers


def digest(record: object) -> str:
    return hashlib.sha256(encode(record)).hexdigest()


def archived_seed(repo: Path) -> CaseData:
    raw = (repo / "docs/adr/experiments/0433/seed.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != ARCHIVED_SEED:
        raise ValueError("ADR0433 negative-control seed bytes differ")
    return json.loads(raw)


def checked_seed(receipt: CaseData, seed: FrozenSeed) -> None:
    observed = seed.as_record()
    excluded_top = {"resources_sha256", "resources"}
    excluded_resources = {"source_sha256", "qualification_sha256"}
    if ({k: v for k, v in observed.items() if k not in excluded_top}
            != {k: v for k, v in receipt.items() if k not in excluded_top}
            or {k: v for k, v in seed.resources.as_record().items() if k not in excluded_resources}
            != {k: v for k, v in receipt["resources"].items() if k not in excluded_resources}):
        raise ValueError("E36 state, archive, runtime or force resources differ from ADR0433")


@dataclass(frozen=True, slots=True)
class Command:
    """One deterministic chart point, with the arrival command retained only for reserve."""

    id: str
    values: tuple[float, ...]

    def record(self) -> CaseData:
        return {"id": self.id, "controls_hex": words(self.values)}


def commands(seed: CaseData) -> tuple[Command, ...]:
    old = decode(seed["controls_hex"], 6)
    return tuple(
        Command(f"{series}-{index}", (math.radians(az), math.radians(el), duration, *old[3:]))
        for series, duration, points in (
            ("A", old[2], (5, 1, 2, 3, 4, 6, 7, 8, 9)),
            ("B", 3200.0, tuple(range(1, 10))),
        )
        for index in points
        for az, el in (((index - 1) % 3 * 20 - 20, (index - 1) // 3 * 15 - 15),)
    )


def mass_rate(vehicle: SpacecraftSpec) -> float:
    return vehicle.max_thrust_n / (physical.STANDARD_GRAVITY_M_S2 * vehicle.isp_s)


def admit_command(
    candidate: str, vehicle: SpacecraftSpec, start: float, finish: float, command: Command,
) -> tuple[float, float, float]:
    control = command.values
    cutoff, horizon, arrival = start + control[2], start + HORIZON_S, finish - control[5]
    q = mass_rate(vehicle)
    if (
        physical._prepare_burn_controls(candidate, vehicle, start, finish, control) != control
        or not start < cutoff < horizon < arrival < finish
        or (vehicle.initial_mass_kg - q * ((cutoff - start) + (finish - arrival))) <= vehicle.dry_mass_kg
        or physical._direction_tnw_from_angles(*control[:2])[0] <= 0.0
    ):
        raise ValueError(f"E36 {command.id}: invalid canonical, prograde or mass preflight")
    return cutoff, horizon, finish - arrival


def _state(receipt: ephemeris.CartesianState) -> State:
    return (*receipt.position_m, *receipt.velocity_m_s)


def subtract(a: tuple[float, ...], b: tuple[float, ...]) -> tuple[float, ...]:
    return tuple(x - y for x, y in zip(a, b, strict=True))


def freeze_reference(seed: FrozenSeed) -> CaseData:
    """Observe the two Sun states and one M2 Kepler sample before any native arc."""
    start = seed.epochs_tdb_s[0]
    sun_at_start = _state(native._geometric_state("Sun", start))
    sun_at_horizon = _state(native._geometric_state("Sun", start + HORIZON_S))
    moon = _state(seed.resources.moon_state)
    excess = seed.candidate.departure_v_infinity_m_s
    import spiceypy

    offset = subtract(moon, sun_at_start)
    initial = cast(State, (*offset[:3], *(offset[i + 3] + excess[i] for i in range(3))))
    gm = ephemeris._get_body_gravitational_parameter("Sun")
    cspice_gm = float(spiceypy.bodvrd("SUN", "GM", 1)[1][0]) * 1e9
    if not math.isclose(gm, cspice_gm, rel_tol=1e-14):
        raise ValueError("M2 solar GM differs from direct CSPICE")
    local = explorer.propagate_two_body(initial, HORIZON_S, gm)
    terminal = tuple(x + y for x, y in zip(local, sun_at_horizon, strict=True))
    return {
        "start_tdb_s_hex": start.hex(), "horizon_tdb_s_hex": (start + HORIZON_S).hex(),
        "moon_at_start_si_hex": words(moon), "excess_m_s_hex": words(excess),
        "sun_at_start_si_hex": words(sun_at_start), "sun_at_horizon_si_hex": words(sun_at_horizon),
        "solar_gm_m3_s2_hex": gm.hex(), "initial_heliocentric_si_hex": words(initial),
        "heliocentric_si_hex": words(local), "state_si_hex": words(terminal),
    }


def orbit_diagnostics(sample: CaseData) -> tuple[float, float, float]:
    relative = subtract(decode(sample["vehicle"], 7)[:6], decode(sample["moon"], 6))
    r, v = relative[:3], relative[3:]
    radius = math.hypot(*r)
    if not radius:
        raise ValueError("lunar diagnostics are undefined at the body center")
    radial = math.fsum(x*y for x, y in zip(r, v, strict=True)) / radius
    energy = math.fsum(x*x for x in v) / 2 - physical.MOON_HARMONIC_GRAVITATIONAL_PARAMETER_M3_S2 / radius
    return radius - MOON_GUARD_M, radial, energy


def score(row: CaseData, reference: CaseData) -> CaseData | None:
    if row["status"] != "complete":
        return None
    coast = row["arcs"][-1]
    terminal = decode(coast["end_si_hex"], 7)
    ref = decode(reference["state_si_hex"], 6)
    dr, dv = math.dist(terminal[:3], ref[:3]), math.dist(terminal[3:6], ref[3:])
    _, radial, energy = orbit_diagnostics(coast["history"][-1])
    return {"id": row["id"], "position_m": dr, "speed_m_s": dv, "radial_m_s": radial,
            "energy_j_kg": energy, "mass_kg": terminal[6], "reserve_kg": row["reserve_kg"],
            "eligible": radial > 0.0 and energy > 0.0 and row["reserve_kg"] > 0.0,
            "scores_m": [math.hypot(dr, scale * HORIZON_S * dv) for scale in (0.5, 1.0, 2.0)]}


def rank(scores: list[CaseData], scale_index: int) -> list[str]:
    return [row["id"] for row in sorted(
        scores, key=lambda row: (row["scores_m"][scale_index], row["position_m"], row["speed_m_s"], row["id"]),
    )]


@dataclass(slots=True)
class SampleLedger:
    """Observe already-read values without another ephemeris lookup."""

    dry_mass_kg: float
    arc: CaseData
    kind: str = "pre-arc"

    def record(
        self, epoch: float, state: State, mass: float, moon: State,
        positions: dict[str, object], refusal: str | None,
    ) -> None:
        effective = "rejected-dry-mass" if mass == self.dry_mass_kg else refusal
        sample = {"epoch": epoch.hex(), "vehicle": words((*state, mass)), "moon": words(moon), "kind": self.kind}
        self.arc["checks"] += 1
        if effective is not None:
            if self.arc["first_rejected"] is None:
                self.arc["first_rejected"] = sample | {"reason": effective, "bodies": {
                    name: words(cast(tuple[float, ...], xyz)) for name, xyz in positions.items()
                }}
            return
        self.arc["last_admissible"] = sample
        self.arc["accepted_checks"].append(sample)
        height = math.dist(state[:3], moon[:3]) - MOON_GUARD_M
        low = self.arc["lowest_sample"]
        if low is None or height < orbit_diagnostics(low)[0]:
            self.arc["lowest_sample"] = sample
        if self.kind == "history":
            self.arc["history"].append(sample)


def evaluate(
    setup: native.NativeSetup, command: Command, profile: IntegrationProfileId, directory: Path,
) -> CaseData:
    """Propagate only departure and coast in the existing sampled M3 engine."""
    seed, env = setup.seed, setup.environment
    candidate, vehicle = seed.candidate.candidate_id, seed.scenario.spacecraft
    initial, finish = seed.epochs_tdb_s[0], seed.epochs_tdb_s[-1]
    cutoff, horizon, arrival_span = admit_command(candidate, vehicle, initial, finish, command)
    if profile not in (T2, T3):
        raise ValueError("invalid E36 profile")
    pin = seed.resources.qualification_sha256
    capture = CaptureCampaign(directory, candidate_id=candidate, inputs_sha256=seed.sha256,
        command_sha256=command_digest(command.values), qualification_sha256=pin,
        binding_probe=native_binding_probe(pin))
    capture.begin_trial()
    budget = physical._RefinementBudget(candidate, sys.float_info.max, max_arcs_per_evaluation=2)
    result: CaseData = command.record() | {"profile": profile, "status": "blocked", "arcs": [],
                                          "error": None, "reserve_kg": None}
    state, mass = seed.initial_state_si, seed.initial_mass_kg
    arc, before = "preflight", 0
    try:
        budget.begin_control()
        for index, (arc, at, end, burn_id) in enumerate((
            ("departure-burn", initial, cutoff, "departure"), ("coast", cutoff, horizon, None),
        )):
            before = budget.native_arc_propagations
            settings = get_profile(profile).settings_for(arc)
            evidence: CaseData = {"arc": arc, "attempted": False, "complete": False, "checks": 0,
                                  "history": [], "accepted_checks": [],
                                  "last_admissible": None, "first_rejected": None,
                                  "lowest_sample": None, "settings": settings}
            result["arcs"].append(evidence)
            observer = SampleLedger(vehicle.dry_mass_kg, evidence)

            def check(epoch: float, sample: object, sample_mass: object) -> None:
                refusal = physical._classify_environment_trial_state(
                    budget, env, epoch, sample, sample_mass, vehicle.dry_mass_kg,
                    observer=observer.record,
                )
                if sample_mass == vehicle.dry_mass_kg:
                    refusal = "rejected-dry-mass"
                if refusal is not None:
                    raise TrajectoryRefinementError(f"{arc} at {epoch} TDB s: {refusal}")

            def history_check(epoch: float, sample: object, sample_mass: object) -> None:
                observer.kind = "history"
                check(epoch, sample, sample_mass)

            check(at, state, mass)
            observer.kind = "termination"
            capture_handle = capture.for_arc(profile, burn_id) if burn_id is not None else None
            if capture_handle is not None:
                physical._install_tnw_engine(candidate, env.bodies, vehicle, "departure",
                                             *command.values[:2], refusal_recorder=capture_handle)
            forces = physical._build_arc_force_models(candidate, env, burn_id=burn_id)

            def integrator() -> Any:
                return physical._build_integrator_from_profile(candidate, arc, settings)

            origins: list[CaseData] = []
            evidence["origin"] = origins
            new_state, new_mass, _, _, keys = propagation._run_sampled_arc(
                budget, env, physical._import_tudat_propagation_setup(), arc,
                index=index, epoch=at, end=end, state=state, local_state=(0.0, 0.0, 0.0, *state[3:]),
                mass=mass, origin=state[:3], burn_id=burn_id, accelerations=forces, check_state=check,
                build_integrator=integrator, first_in_evaluation=index == 0, origin_rows=origins,
                exact_native_start=True, tnw_capture=capture_handle, history_check_state=history_check,
            )
            if keys is None:
                raise ValueError("missing native boundary keys")
            evidence["native_epochs"] = [propagation._exact_native_epoch_receipt(key, epoch)
                                           for key, epoch in zip(keys, (at, end), strict=True)]
            if burn_id:
                used = mass_rate(vehicle) * (end - at)
                reserve = new_mass - mass_rate(vehicle) * arrival_span - vehicle.dry_mass_kg
                if abs(mass - new_mass - used) > max(1e-8, 1e-11 * used) or reserve <= 0.0:
                    raise ValueError("departure mass law or actual arrival reserve failed")
                result["reserve_kg"] = reserve
            elif new_mass != mass:
                raise ValueError("coast changed mass")
            evidence.update(complete=True, attempted=True, end_si_hex=words((*new_state, new_mass)))
            state, mass = new_state, new_mass
        result["status"] = "complete"
    except (TrajectoryRefinementError, EphemerisError, ValueError, RuntimeError) as error:
        capture.remember_error(profile=profile, arc=arc,
            native_arc_started=budget.native_arc_propagations > before, error=error, partial_boundaries=[])
        if result["arcs"]:
            partial = result["arcs"][-1]
            partial["attempted"] = budget.native_arc_propagations > before
            rejected = partial["first_rejected"]
            expected = (f"{arc} at {float.fromhex(rejected['epoch'])} TDB s: {rejected['reason']}"
                        if rejected is not None else None)
            if expected == str(error):
                result["status"] = "guard-refused"
        if capture.status == "captured":
            result["status"] = "tnw-refused"
        result["error"] = {"type": type(error).__name__, "message": str(error)}
    result["attempted_arcs"] = budget.native_arc_propagations
    result["capture"] = capture.evidence()
    return result

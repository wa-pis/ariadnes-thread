"""Private ADR0429 archive and seed admission; native access is external."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
import tomllib
from typing import Literal, cast

from .. import trajectory
from ..ephemeris import CartesianState
from ..models import ImpulsiveTransferCandidate, OrbitSpec, Scenario
from ..research_e31.tnw_refusal_contract import encode, is_sha256
from ..research_orbit_goal import OrbitGoal, target
from ..scenario import scenario_from_mapping

CASE = "e33-d0004-t0001-fixed-seed-v1"
CANDIDATE_ID = "d0004-t0001"
_DEPARTURE = "0x1.d3de1f6af5aacp+29"
_ARRIVAL = "0x1.db6a1e53afd95p+29"
_M2 = "docs/adr/experiments/0119-m2-reference.json"
_GRID = "docs/adr/experiments/0428/grid.json"
_AUDIT = "docs/adr/experiments/0428/audit.json"
_M3_SCENARIO = "examples/m3_feasible_mission.toml"
_M2_SCENARIO = "examples/r1_m2_reserve_reference.toml"
_KERNELS = "tests/data/reference_kernel_baseline.json"
_PINS = (
    (_M2, "3606bb0a2af29a693a4c5192d88dcffd96a20a81b2d84771e916fbcdda7af8c0"),
    (_GRID, "a7f57d0bd6d0c17a8b37ded9309f82e080133813e64603ed9d3d17ca6e88c50d"),
    (_AUDIT, "4d25ebb1503f4cb85a6f0638c09bc2c343e601243540e6b2ee8cb333cc361c50"),
    (_M3_SCENARIO, "2c3b2a140d6e6ea00c2173caab5c51b1c4be87a112d2dec28a40cd1e2a0a9b42"),
    (_M2_SCENARIO, "f54eddf329d602fb91ff04973acc025abb8cb61b284cf0ad6e6149e369dbed2b"),
    (_KERNELS, "3e8f83250ecb068ac71311f187cc25a41a0230c511b881a4408f83fb9791ef9f"),
)
COVERAGE_ROLES = (*trajectory.PHYSICAL_BODY_NAMES, "J2000->IAU_Moon", "J2000->IAU_Mars")
HARMONIC_COEFFICIENTS = (
    ("Moon", trajectory.MOON_HARMONIC_COEFFICIENT_SHA256),
    ("Mars", trajectory.MARS_HARMONIC_COEFFICIENT_SHA256),
)
_GMS = (
    trajectory.MOON_HARMONIC_GRAVITATIONAL_PARAMETER_M3_S2,
    trajectory.MARS_HARMONIC_GRAVITATIONAL_PARAMETER_M3_S2,
)
_RADII = (trajectory.MOON_ORBIT_SHAPE_RADIUS_M, trajectory.MARS_ORBIT_SHAPE_RADIUS_M)

type KernelList = tuple[tuple[str, str], ...]
type Coverage = tuple[tuple[str, float, float], ...]
type State6 = tuple[float, float, float, float, float, float]


def _digest(record: object) -> str:
    return hashlib.sha256(encode(record)).hexdigest()


def _word(value: float) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("E33 expected a finite binary64 word")
    return float(value).hex()


def _exact(value: object) -> object:
    if isinstance(value, float):
        return {"binary64": _word(value)}
    if isinstance(value, (list, tuple)):
        return [_exact(item) for item in value]
    if isinstance(value, dict):
        return {key: _exact(item) for key, item in value.items()}
    return value


def _equal(left: object, right: object) -> bool:
    return encode(_exact(left)) == encode(_exact(right))


def _read_pins(root: Path) -> dict[str, bytes]:
    result = {}
    for role, expected in _PINS:
        try:
            raw = (root / role).read_bytes()
        except OSError as error:
            raise ValueError(f"E33 could not read pinned {role}") from error
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"E33 archive digest mismatch: {role}")
        result[role] = raw
    return result


def _selected(rows: list[dict[str, object]]) -> dict[str, object]:
    found = [row for row in rows if row.get("candidate_id") == CANDIDATE_ID]
    if len(found) != 1:
        raise ValueError("E33 needs exactly one selected row in each archive role")
    return found[0]


@dataclass(frozen=True, slots=True)
class ArchiveAdmission:
    """One named legacy candidate and exact saved-input custody."""

    candidate: ImpulsiveTransferCandidate
    scenario: Scenario
    kernels: KernelList

    def as_record(self) -> dict[str, object]:
        return {
            "schema": "ariadna-e33-archive-admission-v1",
            "case": CASE,
            "pins": dict(_PINS),
            "candidate": _exact(asdict(self.candidate)),
            "normalized_scenario": _exact(self.scenario.to_dict()),
            "kernels": [list(kernel) for kernel in self.kernels],
        }

    @property
    def sha256(self) -> str:
        return _digest(self.as_record())


def load_archive(root: Path) -> ArchiveAdmission:
    """Authenticate the explicit saved roles without running the M2 search."""
    raw = _read_pins(root)
    m2, grid, audit, baseline = (json.loads(raw[role]) for role in (_M2, _GRID, _AUDIT, _KERNELS))
    pins = dict(_PINS)
    if (
        m2["status"] != "passed"
        or m2["identical_scientific_payloads"] is not True
        or len(m2["runs"]) != 2
        or grid["status"] != "passed"
        or grid["archive_sha256"] != pins[_M2]
        or audit["status"] != "verified"
        or audit["source_sha256"] != pins[_M2]
        or audit["raw_grid_sha256"] != pins[_GRID]
        or audit["physical_transfer_qualified"] is not False
        or CANDIDATE_ID not in audit["legacy_pareto_ids"]
    ):
        raise ValueError("E33 pinned legacy audit linkage is invalid")
    searches = [*(run["search"] for run in m2["runs"]), grid["search"]]
    if any((search["ephemeris_origin"], search["orientation"], search["time_scale"],
            search["transfer_central_body"]) != ("SSB", "J2000", "TDB seconds since J2000", "Sun")
           for search in searches):
        raise ValueError("E33 archive uses the wrong reference state")
    row, *comparison = [_selected(grid["rows"]), *(_selected(search["pareto_front"])
                                                     for search in searches)]
    if not all(_equal(row, other) for other in comparison):
        raise ValueError("E33 candidate rows differ across the four archive roles")
    values = dict(row)
    for name in ("departure_v_infinity_m_s", "arrival_v_infinity_m_s"):
        values[name] = tuple(cast(list[float], values[name]))
    candidate = ImpulsiveTransferCandidate(**values)
    _check_candidate(candidate)
    scenario, reference = (scenario_from_mapping(tomllib.loads(raw[role].decode("utf-8")))
                           for role in (_M3_SCENARIO, _M2_SCENARIO))
    archives = (m2, grid, *m2["runs"])
    if (
        not all(_equal(scenario.to_dict(), source) for source in (
            reference.to_dict(), m2["normalized_scenario"],
            *(doc["provenance"]["normalized_scenario"] for doc in archives),
        ))
        or any(doc["provenance"]["manifest"]["scenario_sha256"] != pins[_M2_SCENARIO]
               for doc in archives)
    ):
        raise ValueError("E33 normalized scenario or raw role mismatch")
    kernels = tuple((row["name"], row["sha256"]) for row in baseline["kernels"])
    if (
        baseline["loaded_kernel_count"] != 13
        or len(kernels) != 13
        or len({name for name, _ in kernels}) != 13
        or not all(is_sha256(digest) for _, digest in kernels)
    ):
        raise ValueError("E33 invalid kernel baseline")
    for doc in archives:
        manifest = doc["provenance"]["manifest"]["spice"]
        if (manifest["loaded_kernel_count"] != len(kernels)
                or tuple((row["name"], row["sha256"]) for row in manifest["kernels"]) != kernels):
            raise ValueError("E33 archived kernel order or identity mismatch")
    return ArchiveAdmission(candidate, scenario, kernels)


def _check_candidate(candidate: ImpulsiveTransferCandidate) -> None:
    if (
        candidate.candidate_id != CANDIDATE_ID
        or _word(candidate.departure_epoch_tdb_s) != _DEPARTURE
        or _word(candidate.arrival_epoch_tdb_s) != _ARRIVAL
        or candidate.mass_feasible is not True
    ):
        raise ValueError("E33 wrong candidate, epochs or ideal mass eligibility")


@dataclass(frozen=True, slots=True)
class ResourceReceipt:
    """Frozen adapter facts; the cold launcher authenticates the native source."""

    kind: Literal["artificial", "native"]
    moon_state: CartesianState
    mars_state: CartesianState
    kernels: KernelList
    coverage: Coverage
    force_model: str
    harmonic_coefficients: KernelList
    runtime_sha256: str
    source_sha256: str
    force_resources_sha256: str
    qualification_sha256: str
    aberration: Literal["NONE"] = "NONE"

    def as_record(self) -> dict[str, object]:
        return {
            "schema": "ariadna-e33-resource-receipt-v1",
            "kind": self.kind,
            "time_scale": "TDB seconds since J2000",
            "position_unit": "m",
            "velocity_unit": "m/s",
            "aberration": self.aberration,
            "moon_state": _exact(asdict(self.moon_state)),
            "mars_state": _exact(asdict(self.mars_state)),
            "kernels": [list(kernel) for kernel in self.kernels],
            "coverage": [[name, _word(start), _word(end)] for name, start, end in self.coverage],
            "force_model": self.force_model,
            "harmonic_coefficients": [list(field) for field in self.harmonic_coefficients],
            "runtime_sha256": self.runtime_sha256,
            "source_sha256": self.source_sha256,
            "force_resources_sha256": self.force_resources_sha256,
            "qualification_sha256": self.qualification_sha256,
        }

    @property
    def sha256(self) -> str:
        return _digest(self.as_record())


@dataclass(frozen=True, slots=True)
class FrozenSeed:
    """Frozen authenticated inputs and one deterministic SI/SSB/J2000 seed."""

    admission: ArchiveAdmission
    resources: ResourceReceipt
    controls: State6
    epochs_tdb_s: tuple[float, float, float, float]
    initial_state_si: State6
    target_state_si: State6
    initial_mass_kg: float
    goal: OrbitGoal

    @property
    def candidate(self) -> ImpulsiveTransferCandidate:
        return self.admission.candidate

    @property
    def scenario(self) -> Scenario:
        return self.admission.scenario

    @property
    def controls_sha256(self) -> str:
        return _digest([_word(value) for value in self.controls])

    @property
    def kind(self) -> Literal["artificial", "native"]:
        return self.resources.kind

    def as_record(self) -> dict[str, object]:
        vehicle = self.scenario.spacecraft
        return {
            "schema": "ariadna-e33-frozen-seed-v1",
            "case": CASE,
            "kind": self.kind,
            "candidate_id": self.candidate.candidate_id,
            "archive_sha256": self.admission.sha256,
            "resources_sha256": self.resources.sha256,
            "controls_sha256": self.controls_sha256,
            "controls_hex": [_word(value) for value in self.controls],
            "epochs_tdb_s_hex": [_word(value) for value in self.epochs_tdb_s],
            "initial_state_si_hex": [_word(value) for value in self.initial_state_si],
            "target_state_si_hex": [_word(value) for value in self.target_state_si],
            "initial_mass_kg_hex": _word(self.initial_mass_kg),
            "dry_mass_kg_hex": _word(vehicle.dry_mass_kg),
            "thrust_n_hex": _word(vehicle.max_thrust_n),
            "isp_s_hex": _word(vehicle.isp_s),
            "goal": self.goal.to_record(),
            "resources": self.resources.as_record(),
            "archive": self.admission.as_record(),
        }

    @property
    def sha256(self) -> str:
        return _digest(self.as_record())


def _check_receipt(
    admission: ArchiveAdmission, receipt: ResourceReceipt, expected: str, *, allow_native: bool,
) -> None:
    if not isinstance(admission, ArchiveAdmission) or not isinstance(receipt, ResourceReceipt):
        raise ValueError("E33 requires typed archive and resource admission")
    _check_candidate(admission.candidate)
    if receipt.kind not in (("native",) if allow_native else ("artificial",)) or receipt.aberration != "NONE":
        raise ValueError("E33 has no qualified native geometric resource adapter")
    if (
        receipt.kernels != admission.kernels
        or receipt.force_model != trajectory.PHYSICAL_MODEL_IDENTIFIER
        or receipt.harmonic_coefficients != HARMONIC_COEFFICIENTS
        or any(not is_sha256(value) for value in (
            receipt.runtime_sha256, receipt.source_sha256,
            receipt.force_resources_sha256, receipt.qualification_sha256,
        ))
    ):
        raise ValueError("E33 resource/runtime/force identity mismatch")
    c = admission.candidate
    roles = tuple(role for role, _, _ in receipt.coverage)
    if len(roles) != len(COVERAGE_ROLES) or set(roles) != set(COVERAGE_ROLES) or any(
        not start <= c.departure_epoch_tdb_s < c.arrival_epoch_tdb_s <= end
        for _, start, end in receipt.coverage
    ):
        raise ValueError("E33 missing whole-interval body or rotation coverage")
    for state, body, epoch, utc in (
        (receipt.moon_state, "Moon", _DEPARTURE, c.departure_epoch_utc),
        (receipt.mars_state, "Mars", _ARRIVAL, c.arrival_epoch_utc),
    ):
        if (not isinstance(state, CartesianState) or state.body != body
                or state.origin != "SSB" or state.orientation != "J2000"
                or _word(state.epoch_tdb_s) != epoch or state.epoch_utc != utc):
            raise ValueError(f"E33 wrong {body} body/frame or exact epoch")
    if not is_sha256(expected) or receipt.sha256 != expected:
        raise ValueError("E33 resource receipt digest mismatch")


def _goal(orbit: OrbitSpec, body: CartesianState, radius_m: float, gm: float) -> OrbitGoal:
    return OrbitGoal(
        body.epoch_tdb_s, (*body.position_m, *body.velocity_m_s),
        radius_m + (orbit.periapsis_altitude_m + orbit.apoapsis_altitude_m) / 2.0,
        orbit.eccentricity, orbit.inclination_rad, orbit.raan_rad,
        orbit.argument_of_periapsis_rad, gm,
    )


def _norm_delta(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    return math.hypot(*(x - y for x, y in zip(a, b, strict=True)))


def _cross(a: tuple[float, ...], b: tuple[float, ...]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _unit(a: tuple[float, ...]) -> tuple[float, ...]:
    norm = math.hypot(*a)
    if not math.isfinite(norm) or norm == 0.0:
        raise ValueError("E33 independent chart has zero or nonfinite norm")
    return tuple(word / norm for word in a)


def _check_chart(
    relative: State6, excess: tuple[float, float, float], az: float, el: float, sign: int,
) -> None:
    # Algebraic oracle in SI/J2000: recover the commanded unit vector using
    # a separately formed Cartesian normal and verify the signed excess.
    tangent = _unit(relative[3:])
    lateral = _unit(_cross(relative[:3], relative[3:]))
    normal = _cross(lateral, tangent)
    ray = tuple(math.fsum((t * math.cos(el) * math.cos(az),
                           n * math.cos(el) * math.sin(az), w * math.sin(el)))
                for t, n, w in zip(tangent, normal, lateral, strict=True))
    expected = _unit(tuple(sign * value for value in excess))
    if _norm_delta(ray, expected) > 1e-12:
        raise ValueError("E33 independent signed TNW chart parity failed")


def prepare_seed(
    admission: ArchiveAdmission,
    resources: ResourceReceipt,
    *,
    expected_resources_sha256: str,
    element_converter: trajectory.ElementConverter,
    allow_native: bool = False,
) -> FrozenSeed:
    """Freeze a seed after archive admission and explicit resource authorization."""
    _check_receipt(admission, resources, expected_resources_sha256, allow_native=allow_native)
    scenario, candidate = admission.scenario, admission.candidate
    vehicle = scenario.spacecraft
    orbit_specs = (scenario.departure_orbit, scenario.target_orbit)
    body_states = (resources.moon_state, resources.mars_state)
    duration = trajectory._seed_burn_durations_s(
        CANDIDATE_ID, vehicle, candidate.departure_delta_v_m_s, candidate.arrival_delta_v_m_s,
    )
    # Cache only each distinct exact set of seven conversion arguments so
    # command geometry and the boundary constructor see the same words.
    converted: dict[tuple[float, ...], State6] = {}

    def convert(a: float, e: float, i: float, w: float, node: float, phase: float, gm: float) -> State6:
        operands = (a, e, i, w, node, phase, gm)
        if operands not in converted:
            converted[operands] = trajectory._finite_cartesian_values(
                element_converter(*operands), "E33 injected element conversion",
            )
        return converted[operands]

    def query(body: str, epoch_tdb_s: float) -> CartesianState:
        for state in body_states:
            if body == state.body and _word(epoch_tdb_s) == _word(state.epoch_tdb_s):
                return state
        raise ValueError("E33 boundary requested an unadmitted body or epoch")

    production = trajectory._build_boundary_states(
        scenario, candidate, *_GMS, state_query=query, element_converter=convert,
    )
    controls: list[float] = []
    goals: list[OrbitGoal] = []
    for index, (burn, orbit, state, radius, gm, excess, sign) in enumerate(zip(
        ("departure", "arrival"), orbit_specs, body_states, _RADII, _GMS,
        (candidate.departure_v_infinity_m_s, candidate.arrival_v_infinity_m_s), (1, -1), strict=True,
    )):
        label = cast(Literal["departure", "arrival"], burn)
        goal = _goal(orbit, state, radius, gm)
        goals.append(goal)
        relative = trajectory._orbit_to_body_relative_state(orbit, radius, gm, element_converter=convert)
        independent, _ = target(goal, orbit.true_anomaly_rad)
        observed = (*production[index].position_m, *production[index].velocity_m_s)
        if (_norm_delta(observed[:3], tuple(independent[:3])) > 1e-3
                or _norm_delta(observed[3:], tuple(independent[3:])) > 1e-6):
            raise ValueError(f"E33 independent {state.body} boundary parity failed")
        az, el = trajectory._seed_burn_angles_rad(CANDIDATE_ID, label, excess, relative)
        # Reconstruct the independent local six-state without subtracting SSB coordinates.
        local_goal = OrbitGoal(
            goal.epoch_tdb_s, (0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
            goal.semi_major_axis_m, goal.eccentricity, goal.inclination_rad,
            goal.raan_rad, goal.argument_of_periapsis_rad, goal.gm_m3_s2,
        )
        local, _ = target(local_goal, orbit.true_anomaly_rad)
        _check_chart(cast(State6, tuple(local)), excess, az, el, sign)
        controls.extend((az, el, duration[index]))

    start, end = candidate.departure_epoch_tdb_s, candidate.arrival_epoch_tdb_s
    canonical = trajectory._prepare_burn_controls(CANDIDATE_ID, vehicle, start, end, tuple(controls))
    if isinstance(canonical, str):
        raise ValueError(f"E33 seed refused: {canonical}")
    return FrozenSeed(
        admission, resources, cast(State6, canonical),
        (start, start + canonical[2], end - canonical[5], end),
        (*production[0].position_m, *production[0].velocity_m_s),
        (*production[1].position_m, *production[1].velocity_m_s),
        vehicle.initial_mass_kg, goals[1],
    )

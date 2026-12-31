"""Fixed-epoch osculating orbit boundary and bounded E29 phase initializer.

States are SI/SSB/J2000, epoch is TDB seconds since J2000. This pure boundary
adapter never queries ephemerides, changes a physical command or certifies
reachability. Initializer evidence records every attempted analytic visit.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction
import math
from typing import Any

from . import research_sensitivity as sensitivity

BOUNDARY = "f0-free-mars-phase-v1"
METHOD = "native-trf-lsmr-free-mars-phase-v1"
SCALES = sensitivity.SCALES
GRID_POINTS = 4096
MAX_ATTEMPTS = 8192
MAX_BRACKETS = 32
_ORBIT_FIELDS = ("epoch_tdb_s", "body_state_si", "semi_major_axis_m", "eccentricity",
                 "inclination_rad", "raan_rad", "argument_of_periapsis_rad", "gm_m3_s2")
_LABELS = {"schema": "ariadna-e29-orbit-goal-v1", "boundary": BOUNDARY,
           "origin": "SSB", "orientation": "J2000", "time_scale": "TDB",
           "position_unit": "m", "velocity_unit": "m/s"}


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError("E29 orbit " + label)


@dataclass(frozen=True, slots=True)
class OrbitGoal:
    """One fixed prograde elliptic osculating target family, with explicit SI."""

    epoch_tdb_s: float
    body_state_si: tuple[float, float, float, float, float, float]
    semi_major_axis_m: float
    eccentricity: float
    inclination_rad: float
    raan_rad: float
    argument_of_periapsis_rad: float
    gm_m3_s2: float

    def __post_init__(self) -> None:
        for field in _ORBIT_FIELDS:
            if field == "body_state_si":
                values = sensitivity.vector(self.body_state_si, field)
                object.__setattr__(self, field, tuple(values))
            else:
                object.__setattr__(self, field, sensitivity.number(getattr(self, field), field))
        _require(self.semi_major_axis_m > 0, "positive semi_major_axis_m required")
        _require(0 <= self.eccentricity < 1, "eccentricity must be in [0,1)")
        _require(0 <= self.inclination_rad <= math.pi, "inclination_rad must be in [0,pi]")
        for label in ("raan_rad", "argument_of_periapsis_rad"):
            _require(0 <= getattr(self, label) < math.tau, label + " must be in [0,tau)")
        _require(self.gm_m3_s2 > 0, "positive gm_m3_s2 required")
        p = self.semi_major_axis_m * (1 - self.eccentricity * self.eccentricity)
        _require(math.isfinite(p) and p > 0, "positive finite semilatus rectum required")

    def to_record(self) -> dict[str, Any]:
        """Serialize the exact scientific operands and coordinate labels."""
        return {**_LABELS, **{name: list(self.body_state_si) if name == "body_state_si"
                             else getattr(self, name) for name in _ORBIT_FIELDS}}


def from_record(value: Any) -> OrbitGoal:
    """Validate the complete E29 goal record without silent unit defaults."""
    _require(type(value) is dict and set(value) == {*_LABELS, *_ORBIT_FIELDS}, "goal fields")
    _require(all(type(value[name]) is str and value[name] == expected
                 for name, expected in _LABELS.items()), "goal schema/coordinate labels")
    return OrbitGoal(**{name: value[name] for name in _ORBIT_FIELDS})


def canonical_phase(phi0: float, psi: float) -> float:
    """Binary64 sum/modulo, including modulo-to-tau and signed-zero handling."""
    base, offset = sensitivity.number(phi0, "phase origin"), sensitivity.number(psi, "phase offset")
    _require(0 <= base < math.tau, "canonical phase origin required")
    unwrapped = sensitivity.number(base + offset, "phase sum")
    value = unwrapped % math.tau
    return 0.0 if value == math.tau or value == 0 else value


def _phase(value: float) -> float:
    phase = sensitivity.number(value, "phase_rad")
    _require(0 <= phase < math.tau and phase.hex() != "-0x0.0p+0", "canonical phase required")
    return phase


def target(goal: OrbitGoal, phase_rad: float) -> tuple[list[float], list[float]]:
    """Compute one common-phase six-state and analytic derivative per radian."""
    _require(isinstance(goal, OrbitGoal), "validated OrbitGoal required")
    phase = _phase(phase_rad)
    cos_phi, sin_phi = math.cos(phase), math.sin(phase)
    e = goal.eccentricity
    p = goal.semi_major_axis_m * (1 - e * e)
    denominator = 1 + e * cos_phi
    rho = p / denominator
    rho_prime = p * e * sin_phi / (denominator * denominator)
    speed = math.sqrt(goal.gm_m3_s2 / p)
    _require(math.isfinite(rho) and rho > 0 and math.isfinite(speed) and speed > 0,
             "finite positive radius and speed required")
    cos_o, sin_o = math.cos(goal.raan_rad), math.sin(goal.raan_rad)
    cos_i, sin_i = math.cos(goal.inclination_rad), math.sin(goal.inclination_rad)
    cos_w, sin_w = math.cos(goal.argument_of_periapsis_rad), math.sin(goal.argument_of_periapsis_rad)
    rotation = (
        (cos_o * cos_w - sin_o * sin_w * cos_i, -cos_o * sin_w - sin_o * cos_w * cos_i),
        (sin_o * cos_w + cos_o * sin_w * cos_i, -sin_o * sin_w + cos_o * cos_w * cos_i),
        (sin_w * sin_i, cos_w * sin_i),
    )
    local = ((rho * cos_phi, rho * sin_phi), (-speed * sin_phi, speed * (e + cos_phi)))
    local_prime = ((rho_prime * cos_phi - rho * sin_phi,
                    rho_prime * sin_phi + rho * cos_phi),
                   (-speed * cos_phi, -speed * sin_phi))
    relative = [row[0] * pair[0] + row[1] * pair[1] for pair in local for row in rotation]
    derivative = [row[0] * pair[0] + row[1] * pair[1] for pair in local_prime for row in rotation]
    state = [base + value for base, value in zip(goal.body_state_si, relative)]
    return sensitivity.vector(state, "target state"), sensitivity.vector(derivative, "target derivative")


def residual(goal: OrbitGoal, final_state_si: Sequence[float], phase_rad: float) -> dict[str, Any]:
    """Retain the binary64 SI-difference-then-division residual policy."""
    final = sensitivity.vector(final_state_si, "terminal state")
    state, derivative = target(goal, phase_rad)
    difference = [value - wanted for value, wanted in zip(final, state)]
    scaled = [value / unit for value, unit in zip(difference, SCALES)]
    return {"target_state_si": state, "derivative_si_per_rad": derivative,
            "residual_si": sensitivity.vector(difference, "orbit residual"),
            "scaled_residual": sensitivity.vector(scaled, "orbit scaled residual")}


def exact_cost(scaled: Sequence[float]) -> Fraction:
    """Exact comparison cost of already-rounded scaled binary64 words."""
    values = sensitivity.vector(scaled, "cost residual")
    return sum((Fraction(value) ** 2 for value in values), Fraction()) / 2


def _brackets(visits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    costs = [Fraction(row["cost_fraction"]) for row in visits]
    count = len(costs)
    _require(count == GRID_POINTS, "complete cyclic grid required")
    edges = [index for index in range(count) if costs[index] != costs[(index - 1) % count]]
    if not edges:
        return []
    groups: list[list[int]] = []
    start = edges[0]
    for distance in range(count):
        index = (start + distance) % count
        if not groups or costs[index] != costs[groups[-1][-1]]:
            groups.append([])
        groups[-1].append(index)
    found = []
    for group in groups:
        first, last = group[0], group[-1]
        left, right = (first - 1) % count, (last + 1) % count
        if costs[first] >= costs[left] or costs[last] >= costs[right]:
            continue
        center = min(group)
        lower, upper = visits[left]["phase_rad"], visits[right]["phase_rad"]
        if lower >= visits[center]["phase_rad"]:
            lower -= math.tau
        if upper <= visits[center]["phase_rad"]:
            upper += math.tau
        _require(lower < upper and upper - lower <= math.tau, "cyclic local bracket")
        found.append({"grid_index": center, "plateau_indices": group,
                      "lower_rad": lower, "upper_rad": upper})
    return sorted(found, key=lambda row: row["grid_index"])


def initialize(goal: OrbitGoal, endpoint_si: Sequence[float], *,
               tick: Callable[[], Any] = lambda: None,
               trace: dict[str, Any] | None = None,
               persist: Callable[[dict[str, Any]], None] | None = None) -> dict[str, Any]:
    """Run one bounded analytic initializer; preserve partial trace on refusal.

    No native calls occur. ``trace`` must be empty and remains populated on an
    exception. Persist checkpoints bound serialization work (every128 grid visits
    and each refinement); all visits remain in memory and final/failure evidence.
    """
    result = {} if trace is None else trace
    _require(type(result) is dict and not result, "fresh initializer trace required")
    result.update(schema="ariadna-e29-initializer-v1", status="running", attempts=0,
                  visits=[], brackets=[], refinements=[], selected_visit=None,
                  selected_phase_rad=None, selected_phase_hex=None, first_error=None)

    def save() -> None:
        tick()
        if persist is not None:
            persist(result)
        tick()

    def visit(unwrapped: float, stage: str, grid_index: int | None) -> float:
        tick()
        _require(result["attempts"] < MAX_ATTEMPTS, "8192 initializer attempt ceiling")
        result["attempts"] += 1
        raw = sensitivity.number(unwrapped, "initializer unwrapped phase")
        phase = canonical_phase(0.0, raw)
        observation = residual(goal, endpoint, phase)
        cost = exact_cost(observation["scaled_residual"])
        rounded = sensitivity.number(float(cost), "initializer scalar cost")
        result["visits"].append({"index": len(result["visits"]), "stage": stage,
                                 "grid_index": grid_index, "unwrapped_phase_rad": raw,
                                 "unwrapped_phase_hex": raw.hex(), "phase_rad": phase,
                                 "phase_hex": phase.hex(), **observation,
                                 "cost_fraction": str(cost), "cost": rounded})
        tick()
        return rounded

    try:
        endpoint = sensitivity.vector(endpoint_si, "initializer endpoint")
        _require(isinstance(goal, OrbitGoal), "validated initializer goal")
        save()
        for index in range(GRID_POINTS):
            visit(math.tau * index / GRID_POINTS, "grid", index)
            if (index + 1) % 128 == 0:
                save()
        brackets = _brackets(result["visits"])
        result["brackets"] = brackets
        _require(len(brackets) <= MAX_BRACKETS, "32 initializer bracket ceiling")
        if brackets:
            import scipy
            from scipy.optimize import minimize_scalar
            _require(scipy.__version__ == "1.17.1", "pinned SciPy1.17.1")
            for bracket in brackets:
                tick()
                bounds = bracket["lower_rad"], bracket["upper_rad"]
                first_visit = len(result["visits"])
                fit = minimize_scalar(lambda phase: visit(phase, "refinement", bracket["grid_index"]),
                                      bounds=bounds, method="bounded",
                                      options={"xatol": 1e-12, "maxiter": 100})
                record = {"grid_index": bracket["grid_index"], "bounds_rad": list(bounds),
                          "x": sensitivity.number(fit.x, "refined phase"),
                          "fun": sensitivity.number(fit.fun, "refined cost"),
                          "success": bool(fit.success), "status": int(fit.status),
                          "message": str(fit.message), "nfev": int(fit.nfev), "nit": int(fit.nit)}
                result["refinements"].append(record)
                _require(record["success"] and record["status"] == 0, "completed scalar refinement required")
                _require(0 < record["nfev"] <= 100 and 0 < record["nit"] <= 100
                         and record["nfev"] == len(result["visits"]) - first_visit,
                         "scalar refinement work counts")
                _require(bounds[0] <= record["x"] <= bounds[1], "scalar returned bracket")
                readback = visit(record["x"], "readback", bracket["grid_index"])
                _require(readback.hex() == record["fun"].hex(), "scalar returned cost words")
                save()
        selected = min(result["visits"], key=lambda row: (Fraction(row["cost_fraction"]),
                       row["phase_rad"], row["index"]))
        result.update(status="completed", selected_visit=selected["index"],
                      selected_phase_rad=selected["phase_rad"], selected_phase_hex=selected["phase_hex"])
        save()
    except (ValueError, TypeError, ArithmeticError, RuntimeError, OSError, ImportError) as exc:
        result.update(status="failed", first_error=f"{type(exc).__name__}: {exc}",
                      selected_visit=None, selected_phase_rad=None, selected_phase_hex=None)
        if persist is not None:
            persist(result)
        raise
    return result

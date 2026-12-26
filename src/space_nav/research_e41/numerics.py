"""Pure affine E41 correction, exact control admission and independent audits.

Controls use radians/seconds, states SI/SSB/J2000, and epochs TDB/J2000.
No propagation, ephemeris or native boundary is imported by this module.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from fractions import Fraction
import math
from numbers import Real
from typing import Any, Callable

Record = dict[str, Any]
Vector = tuple[float, ...]
Matrix = tuple[Vector, ...]
PROFILE_GATES = (10.0, 0.0001, 0.000001)
ANGLE_RAD = math.radians(1.0)
D = (ANGLE_RAD, ANGLE_RAD, 10.0, ANGLE_RAD, ANGLE_RAD, 10.0, ANGLE_RAD)
WIDTHS = (0.25, 0.125)


def need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(f"E41: {message}")


def _number(value: object, field: str, *, nonnegative: bool = False) -> float:
    need(type(value) in (int, float), f"{field} must be a finite number")
    try:
        result = float(value)
    except OverflowError as error:
        raise ValueError(f"E41: {field} overflows binary64") from error
    need(math.isfinite(result), f"{field} must be finite")
    need(not nonnegative or result >= 0.0, f"{field} must be nonnegative")
    return result


def words(values: Vector) -> list[str]:
    need(all(type(v) is float and math.isfinite(v) for v in values), "invalid words")
    return [v.hex() for v in values]


def decode(values: object, size: int) -> Vector:
    need(isinstance(values, list) and len(values) == size, "invalid binary64 word count")
    need(all(type(v) is str for v in values), "invalid binary64 word type")
    try:
        result = tuple(float.fromhex(v) for v in values)
    except (ValueError, OverflowError) as error:
        raise ValueError("E41: invalid binary64 word") from error
    need(all(map(math.isfinite, result)), "nonfinite binary64 word")
    need(words(result) == values, "noncanonical binary64 word")
    return result


def _vector(values: object, size: int, field: str) -> Vector:
    need(isinstance(values, (list, tuple)) and len(values) == size, f"invalid {field}")
    return tuple(_number(v, field) for v in values)


def _word(value: object, field: str) -> float:
    return decode([value], 1)[0]


def scaled(row: Record) -> Vector:
    """Return six signed residuals in the unchanged independent gate units."""
    residual = row["residual"]
    value = decode(residual["signed_rL_minus_rR_vL_minus_vR_mass_kg_hex"], 7)
    result = tuple(v / PROFILE_GATES[i // 3] for i, v in enumerate(value[:6]))
    need(all(map(math.isfinite, result)), "scaled residual overflow")
    for key in ("position_m", "speed_m_s", "mass_kg"):
        _number(residual[key], key, nonnegative=True)
    return result


def _closed_blocks(row: Record) -> tuple[bool, bool]:
    """Classify closure at the original physical scalar gates before scaling."""
    return tuple(_number(row["residual"][key], key, nonnegative=True) <= gate
                 for key, gate in zip(("position_m", "speed_m_s"), PROFILE_GATES[:2], strict=True))


def norms(value: Vector) -> tuple[float, float]:
    need(len(value) == 6 and all(map(math.isfinite, value)), "invalid residual vector")
    result = math.hypot(*value[:3]), math.hypot(*value[3:])
    need(all(map(math.isfinite, result)), "residual norm overflow")
    return result


def delta(first: Vector, second: Vector) -> Vector:
    need(len(first) == len(second), "vector size differs")
    result = tuple(a - b for a, b in zip(first, second, strict=True))
    need(all(map(math.isfinite, result)), "difference overflow")
    return result


@dataclass(frozen=True, slots=True)
class Probe:
    """One signed normalized offset in the continuous angular chart."""

    name: str
    offset: Vector

    def __post_init__(self) -> None:
        need(type(self.name) is str and bool(self.name), "invalid probe name")
        need(type(self.offset) is tuple, "probe offset must be immutable")
        _vector(self.offset, 7, "probe offset")

    def controls(self, start: list[str]) -> Vector:
        center = decode(start, 7)
        result = tuple(
            x if z == 0.0 else x + d * z
            for x, d, z in zip(center, D, self.offset, strict=True)
        )
        need(all(map(math.isfinite, result)), "continuous command overflow")
        return result


@dataclass(frozen=True, slots=True)
class Domain:
    """Immutable control domain with fixed endpoint/day epochs and SI masses."""

    center: Vector
    epochs_tdb_s: Vector
    initial_mass_kg: float
    dry_mass_kg: float
    mass_rate_kg_s: float

    def __post_init__(self) -> None:
        need(type(self.center) is tuple and type(self.epochs_tdb_s) is tuple,
             "domain coordinates must be immutable")
        _vector(self.center, 7, "center")
        _vector(self.epochs_tdb_s, 5, "epochs")
        for field in ("initial_mass_kg", "dry_mass_kg", "mass_rate_kg_s"):
            need(_number(getattr(self, field), field) > 0.0, f"{field} must be positive")
        need(self.initial_mass_kg > self.dry_mass_kg, "initial mass below dry mass")
        first, burnout, _, ignition, cutoff = self.epochs_tdb_s
        need(first + self.center[2] == burnout and cutoff - self.center[5] == ignition,
             "center duration and represented epochs differ")
        need(self.feasible((0.0,) * 7), "center outside exact physical domain")

    def controls(self, offset: Vector) -> Vector:
        return Probe("domain", offset).controls(words(self.center))

    def margins(self, offset: Vector) -> Record:
        """Check analytic and represented-span inequalities with exact fractions."""
        raw = self.controls(offset)
        first, _, day, _, cutoff = self.epochs_tdb_s
        epochs = (first, first + raw[2], day, cutoff - raw[5], cutoff)
        need(all(map(math.isfinite, epochs)), "represented epoch overflow")
        m0, dry, q = map(Fraction, (self.initial_mass_kg, self.dry_mass_kg,
                                      self.mass_rate_kg_s))
        analytic = m0 - dry - q * (Fraction(raw[2]) + Fraction(raw[5]))
        represented = m0 - dry - q * (
            Fraction(epochs[1]) - Fraction(first)
            + Fraction(cutoff) - Fraction(epochs[3])
        )
        times = tuple(b - a for a, b in zip(epochs[:-1], epochs[1:], strict=True))
        elevations = tuple(math.pi / 2.0 - abs(raw[i]) for i in (1, 4))
        feasible = (all(a < b for a, b in zip(epochs[:-1], epochs[1:], strict=True))
                    and all(abs(raw[i]) <= math.pi / 2.0 for i in (1, 4))
                    and raw[2] > 0.0 and raw[5] > 0.0
                    and analytic > 0 and represented > 0)
        values = (*times, *elevations, float(analytic), float(represented))
        need(all(map(math.isfinite, values)), "domain margin overflow")
        return {
            "feasible": feasible,
            "controls_and_phase_hex": words(raw),
            "epochs_tdb_s_hex": words(epochs),
            "time_margins_s": list(times),
            "elevation_margins_rad": list(elevations),
            "analytic_reserve_kg": float(analytic),
            "represented_reserve_kg": float(represented),
        }

    def feasible(self, offset: Vector) -> bool:
        return self.margins(offset)["feasible"]

    def linear(self) -> tuple[Matrix, Vector, tuple[str, ...]]:
        """Return normalized A*z <= b including the coupled propellant row."""
        first, _, day, _, cutoff = self.epochs_tdb_s
        rows: list[Vector] = []
        limits: list[float] = []
        labels: list[str] = []

        def add(coefficients: Vector, limit: float, label: str) -> None:
            need(math.isfinite(limit) and all(map(math.isfinite, coefficients)),
                 "linear domain overflow")
            common = max(1.0, abs(limit), *(abs(v) for v in coefficients))
            rows.append(tuple(v / common for v in coefficients))
            limits.append(limit / common)
            labels.append(label)

        for i in (1, 4):
            for sign in (-1.0, 1.0):
                add(tuple(sign * D[i] if j == i else 0.0 for j in range(7)),
                    math.pi / 2.0 - sign * self.center[i], f"elevation-{i}-{sign}")
        for i, span in ((2, Fraction(day) - Fraction(first)),
                        (5, Fraction(cutoff) - Fraction(day))):
            add(tuple(-D[i] if j == i else 0.0 for j in range(7)),
                self.center[i], f"positive-duration-{i}")
            add(tuple(D[i] if j == i else 0.0 for j in range(7)),
                float(span - Fraction(self.center[i])), f"ordered-epoch-{i}")
        q = self.mass_rate_kg_s
        add(tuple(q * D[i] if i in (2, 5) else 0.0 for i in range(7)),
            float(Fraction(self.initial_mass_kg) - Fraction(self.dry_mass_kg)
                  - Fraction(q) * (Fraction(self.center[2]) + Fraction(self.center[5]))),
            "coupled-total-propellant")
        return tuple(rows), tuple(limits), tuple(labels)


def domain(center_hex: list[str], base: Record, epochs_hex: list[str]) -> Domain:
    """Bind exact binary64 center, resource masses and fixed mission epochs."""
    seed = base["seed"]
    return Domain(decode(center_hex, 7), decode(epochs_hex, 5),
                  _word(seed["initial_mass_kg_hex"], "initial mass"),
                  _word(seed["dry_mass_kg_hex"], "dry mass"),
                  _word(base["mass_rate"], "mass rate"))


def _distinct(dom: Domain, radius: float) -> bool:
    for axis in range(7):
        lo = dom.center[axis] - D[axis] * radius
        hi = dom.center[axis] + D[axis] * radius
        if not (math.isfinite(lo) and math.isfinite(hi)
                and lo < dom.center[axis] < hi):
            return False
    return True


def plan(dom: Domain) -> Record:
    """Halve both shared central widths until all 28 represented points admit."""
    coarse, fine = WIDTHS
    while True:
        if not _distinct(dom, fine):
            return {"admitted": False, "reason": "represented-stencil-collapse",
                    "widths": [coarse, fine], "trials": (), "margins": []}
        probes = [Probe("baseline", (0.0,) * 7)]
        for axis in range(7):
            for level, width in enumerate((coarse, fine)):
                for sign in (1, -1):
                    probes.append(Probe(f"d{axis}-{level}-{'plus' if sign == 1 else 'minus'}",
                                        tuple(sign * width if i == axis else 0.0
                                              for i in range(7))))
        margins = [dom.margins(p.offset) for p in probes]
        if all(m["feasible"] for m in margins):
            return {"admitted": True, "reason": None, "widths": [coarse, fine],
                    "trials": tuple(probes), "margins": margins}
        new = coarse / 2.0, fine / 2.0
        if not (0.0 < new[1] < fine and new[0] < coarse):
            return {"admitted": False, "reason": "represented-stencil-collapse",
                    "widths": [coarse, fine], "trials": (), "margins": margins}
        coarse, fine = new


def _noise(anchor: Record, repeated: Record) -> tuple[float, float]:
    original = anchor["states"]["T2"]
    left, right = (decode(original[k], 7) for k in ("left_state_hex", "right_state_hex"))
    reference = delta(left, right)
    replay = norms(delta(scaled(repeated), scaled(original)))
    values: list[float] = []
    for block, unit in enumerate(("position_m", "speed_m_s")):
        ulps = math.hypot(*(math.ulp(left[k]) + math.ulp(right[k]) + math.ulp(reference[k])
                            for k in range(3 * block, 3 * block + 3)))
        spread = math.fsum(_number(anchor[side][unit], unit, nonnegative=True)
                           for side in ("left_profile_spread", "right_profile_spread"))
        values.append(max(spread / PROFILE_GATES[block], replay[block],
                          ulps / PROFILE_GATES[block]))
    need(all(map(math.isfinite, values)), "noise overflow")
    return values[0], values[1]


def diagnostics(anchor: Record, rows: list[Record], widths: object = WIDTHS) -> Record:
    """Recompute E40 response resolution using the selected shared fine width."""
    import numpy as np
    from scipy.linalg import svdvals

    coarse_width, fine_width = _vector(widths, 2, "stencil widths")
    need(0.0 < fine_width < coarse_width and coarse_width == 2.0 * fine_width,
         "invalid shared stencil widths")
    need(isinstance(rows, list) and len(rows) == 29
         and all(r["status"] == "complete" for r in rows), "incomplete signed stencil")
    values = [scaled(row) for row in rows[1:]]
    coarse, fine = (
        np.asarray([delta(values[4 * i + 2 * level], values[4 * i + 2 * level + 1])
                    for i in range(7)], dtype=float).T / (2.0 * width)
        for level, width in enumerate((coarse_width, fine_width))
    )
    need(bool(np.all(np.isfinite(coarse))) and bool(np.all(np.isfinite(fine))),
         "response derivative overflow")
    n = _noise(anchor, rows[0])
    atol = math.sqrt(2.0) * max(n) / fine_width
    floor = float(svdvals(fine - coarse)[0]) + math.sqrt(7.0) * atol
    sigma = svdvals(fine)
    need(math.isfinite(floor) and bool(np.all(np.isfinite(sigma))), "response SVD overflow")
    rank = int(sum(sigma > floor))
    floors = [math.sqrt(2.0) * value / fine_width for value in n for _ in range(3)]
    measured = (np.abs(fine) > np.array(floors)[:, None]) & (
        np.abs(coarse) > np.array(floors)[:, None])
    signs = bool(np.all((np.sign(coarse) == np.sign(fine)) | ~measured))
    blocks = [bool(np.any(measured[:3, :])), bool(np.any(measured[3:, :]))]
    return {
        "coarse": coarse.tolist(), "fine": fine.tolist(), "noise": list(n),
        "widths": [coarse_width, fine_width], "empirical_svd_floor": floor,
        "effective_rank": rank, "singular_values": sigma.tolist(),
        "resolved_condition": float(sigma[0] / sigma[rank - 1]) if rank else None,
        "resolved_signs_agree": signs, "resolved_blocks": blocks,
        "admitted": rank == 6 and signs and all(blocks),
    }


def _model(model: Record) -> tuple[Matrix, Matrix, tuple[float, float]]:
    need(type(model["admitted"]) is bool, "model admission must be boolean")
    matrices: list[Matrix] = []
    for key in ("fine", "coarse"):
        value = model[key]
        need(isinstance(value, (tuple, list)) and len(value) == 6, f"invalid {key} model")
        matrices.append(tuple(_vector(row, 7, f"{key} row") for row in value))
    n = _vector(model["noise"], 2, "noise")
    need(all(v >= 0.0 for v in n), "negative model noise")
    return matrices[0], matrices[1], (n[0], n[1])


def _dot(first: Vector, second: Vector) -> float:
    value = math.fsum(a * b for a, b in zip(first, second, strict=True))
    need(math.isfinite(value), "affine arithmetic overflow")
    return value


def _constraints(dom: Domain, radius: float) -> tuple[Matrix, Vector]:
    rows, limits, _ = dom.linear()
    box = tuple(tuple(sign if axis == i else 0.0 for axis in range(7))
                for i in range(7) for sign in (1.0, -1.0))
    common = max(1.0, radius)
    return (rows + tuple(tuple(v / common for v in row) for row in box),
            limits + (radius / common,) * 14)


def _margins(rows: Matrix, limits: Vector, offset: Vector) -> Vector:
    result = tuple(b - _dot(a, offset) for a, b in zip(rows, limits, strict=True))
    need(all(map(math.isfinite, result)), "linear constraint overflow")
    return result


def _violation(rows: Matrix, limits: Vector, offset: Vector) -> float:
    return max(0.0, *(-v for v in _margins(rows, limits, offset)))


def _balanced_objective(raw: Record) -> bool:
    if "objective_kind" not in raw:
        return False
    need(type(raw["objective_kind"]) is str and raw["objective_kind"] == "relative-block-v1",
         "unknown affine objective kind")
    return True


def _objective_workview(matrix: Matrix, base: Vector, balance_blocks: bool) -> tuple[Matrix, Vector]:
    """Scale only objective operands; physical residuals and gates stay unchanged."""
    if not balance_blocks:
        return matrix, base
    scales = tuple(max(1.0, value) for value in norms(base))
    return (tuple(tuple(value / scales[i // 3] for value in row)
                  for i, row in enumerate(matrix)),
            tuple(value / scales[i // 3] for i, value in enumerate(base)))


def _objective(matrix: Matrix, base: Vector, common: float) -> tuple[
    Callable[[Vector], float], Callable[[Vector], Vector]
]:
    normalized = tuple(tuple(v / common for v in row) for row in matrix)
    target = tuple(v / common for v in base)

    def residual(offset: Vector) -> Vector:
        return tuple(b + _dot(row, offset) for b, row in zip(target, normalized, strict=True))

    def objective(offset: Vector) -> float:
        values = residual(offset)
        return _dot(values, values) / 2.0

    def gradient(offset: Vector) -> Vector:
        values = residual(offset)
        return tuple(math.fsum(row[i] * v for row, v in zip(normalized, values, strict=True))
                     for i in range(7))

    return objective, gradient


def _common(matrix: Matrix, base: Vector, radius: float) -> float:
    value = max(1.0, *(abs(v) for v in base),
                *(abs(v) * radius for row in matrix for v in row))
    need(math.isfinite(value), "objective normalization overflow")
    return value


def _progress(before_x: Vector, after_x: Vector, before_v: float, after_v: float,
              before_f: float, after_f: float) -> bool:
    violation_ulp = 32.0 * math.ulp(max(1.0, abs(before_v), abs(after_v)))
    objective_ulp = 32.0 * math.ulp(max(1.0, abs(before_f), abs(after_f)))
    return (words(before_x) != words(after_x)
            and (before_v - after_v > violation_ulp
                 or (after_v <= before_v and before_f - after_f > objective_ulp)))


def _raw_float(value: object) -> str:
    need(isinstance(value, Real) and type(value) is not bool, "invalid optimizer number")
    return float(value).hex()


def _capture(result: Any, batch: int, rows: Matrix, limits: Vector,
             objective: Callable[[Vector], float], gradient: Callable[[Vector], Vector],
             dom: Domain) -> Record:
    """Serialize the untyped SciPy return, preserving nonfinite words as strings."""
    raw_x = [_raw_float(v) for v in result.x]
    raw_gradient = [_raw_float(v) for v in result.jac]
    raw_fun = _raw_float(result.fun)
    multipliers = [_raw_float(v) for v in getattr(result, "multipliers", ())]
    need(type(result.status) is int and type(result.success) is bool,
         "invalid optimizer status types")
    counts = {key: getattr(result, key) for key in ("nit", "nfev", "njev")}
    need(all(type(v) is int and v >= 0 for v in counts.values()), "invalid solver counts")
    record: Record = {"maxiter": batch, "x_hex": raw_x, "jac_hex": raw_gradient,
                      "fun_hex": raw_fun, "status": result.status,
                      "success": result.success, "message": str(result.message),
                      "multipliers_hex": multipliers, **counts}
    finite = (len(raw_x) == 7 and len(raw_gradient) == 7
              and all(math.isfinite(float.fromhex(v))
                      for v in (*raw_x, *raw_gradient, raw_fun, *multipliers)))
    record["finite"] = finite
    if finite:
        x = decode(raw_x, 7)
        record |= {"objective_hex": objective(x).hex(),
                   "analytic_gradient_hex": words(gradient(x)),
                   "constraint_values_hex": words(_margins(rows, limits, x)),
                   "violation_hex": _violation(rows, limits, x).hex(),
                   "domain_margins": dom.margins(x)}
    return record


def solve(model: Record, baseline: Record, dom: Domain, radius: float,
          feasible: Callable[[Vector], bool] | None = None, *, initial_batch: int = 64,
          record_return: Callable[[Record], None] | None = None,
          balance_blocks: bool = False) -> Record:
    """Solve the affine problem; optionally balance only its objective workview."""
    need(type(balance_blocks) is bool, "balance_blocks must be boolean")
    recipe = {"objective_kind": "relative-block-v1"} if balance_blocks else {}
    import numpy as np
    from scipy.optimize import minimize

    matrix, _, _ = _model(model)
    matrix, base = _objective_workview(matrix, scaled(baseline), balance_blocks)
    radius = _number(radius, "trust radius")
    need(radius > 0.0, "trust radius must be positive")
    need(type(initial_batch) is int and initial_batch > 0, "invalid SLSQP iteration batch")
    need(record_return is None or callable(record_return), "invalid solver return recorder")
    if not model["admitted"]:
        return {"admitted": False, "action": "stop", "reason": "unresolved-response",
                "solver_returns": [], "radius": radius} | recipe
    if not _distinct(dom, radius):
        return {"admitted": False, "action": "stop", "reason": "represented-radius-collapse",
                "solver_returns": [], "radius": radius} | recipe
    rows, limits = _constraints(dom, radius)
    common = _common(matrix, base, radius)
    objective, gradient = _objective(matrix, base, common)
    offset = (0.0,) * 7
    previous_v, previous_f = _violation(rows, limits, offset), objective(offset)
    ledger: list[Record] = []
    batch = initial_batch
    while True:
        result = minimize(
            objective, np.asarray(offset), method="SLSQP", jac=gradient,
            bounds=[(-radius, radius)] * 7,
            constraints={"type": "ineq", "fun": lambda z: np.asarray(_margins(rows, limits, z)),
                         "jac": lambda z: -np.asarray(rows)},
            options={"maxiter": batch, "ftol": 1e-14, "disp": False},
        )
        returned = _capture(result, batch, rows, limits, objective, gradient, dom)
        ledger.append(returned)
        if not returned["finite"]:
            if record_return is not None:
                record_return(deepcopy(returned))
            return {"admitted": False, "action": "stop", "reason": "solver-nonfinite",
                    "solver_returns": ledger, "radius": radius,
                    "objective_common_hex": common.hex(), "initial_batch": initial_batch} | recipe
        current = decode(returned["x_hex"], 7)
        violation = _word(returned["violation_hex"], "violation")
        value = _word(returned["objective_hex"], "objective")
        continuation = (returned["status"] == 9 and _progress(
            offset, current, previous_v, violation, previous_f, value))
        returned["continue"] = continuation
        if record_return is not None:
            record_return(deepcopy(returned))
        if returned["status"] != 9 or not continuation:
            break
        offset, previous_v, previous_f = current, violation, value
        batch *= 2
    raw: Record = {
        "offset_hex": words(current), "original_offset_hex": words(current),
        "ray_factor_hex": (1.0).hex(), "radius": radius,
        "objective_common_hex": common.hex(), "initial_batch": initial_batch,
        "solver_returns": ledger, "solver_status": returned["status"],
        "solver_calls": sum(row["nfev"] for row in ledger),
        "solver_iterations": sum(row["nit"] for row in ledger),
    } | recipe
    if returned["status"] != 0 or returned["success"] is not True:
        return audit_prediction(model, baseline, raw, dom)
    factor = 1.0
    while True:
        selected = tuple(factor * v for v in current)
        admissible = dom.feasible(selected) and all(abs(v) <= radius for v in selected)
        if admissible and feasible is not None:
            callback_result = feasible(selected)
            need(type(callback_result) is bool, "exact feasibility callback must return boolean")
            admissible = callback_result
        if admissible:
            break
        new_factor = factor / 2.0
        if (not 0.0 < new_factor < factor
                or dom.controls(selected) == dom.center):
            raw |= {"offset_hex": words(selected), "ray_factor_hex": factor.hex(),
                    "ray_stall": True}
            return audit_prediction(model, baseline, raw, dom)
        factor = new_factor
    raw |= {"offset_hex": words(selected), "ray_factor_hex": factor.hex()}
    return audit_prediction(model, baseline, raw, dom)


def _audit_ledger(model: Record, baseline: Record, raw: Record, dom: Domain) -> tuple[bool, str | None]:
    matrix, _, _ = _model(model)
    matrix, base = _objective_workview(matrix, scaled(baseline), _balanced_objective(raw))
    radius = _number(raw["radius"], "trust radius")
    need(radius > 0.0, "nonpositive trust radius")
    rows, limits = _constraints(dom, radius)
    common = _common(matrix, base, radius)
    objective, gradient = _objective(matrix, base, common)
    need(_word(raw["objective_common_hex"], "objective normalization")
         == common, "objective normalization differs")
    ledger = raw["solver_returns"]
    need(isinstance(ledger, list) and bool(ledger), "missing solver returns")
    batch = raw["initial_batch"]
    need(type(batch) is int and batch > 0, "invalid initial iteration batch")
    previous = (0.0,) * 7
    before_v, before_f = _violation(rows, limits, previous), objective(previous)
    for index, row in enumerate(ledger):
        need(type(row["maxiter"]) is int and row["maxiter"] == batch,
             "solver batch was not doubled")
        need(type(row["status"]) is int and type(row["success"]) is bool
             and type(row["finite"]) is bool, "invalid retained solver status")
        need(all(type(row[k]) is int and row[k] >= 0 for k in ("nit", "nfev", "njev")),
             "invalid retained solver counts")
        if not row["finite"]:
            need(index == len(ledger) - 1, "continued after nonfinite return")
            return False, "solver-nonfinite"
        current = decode(row["x_hex"], 7)
        decode(row["jac_hex"], 7)
        multipliers = row["multipliers_hex"]
        need(isinstance(multipliers, list) and len(multipliers) in (0, len(rows)),
             "invalid retained solver multipliers")
        decode(multipliers, len(multipliers))
        _word(row["fun_hex"], "raw objective")
        after_v, after_f = _violation(rows, limits, current), objective(current)
        need(row["objective_hex"] == after_f.hex()
             and row["analytic_gradient_hex"] == words(gradient(current))
             and row["constraint_values_hex"] == words(_margins(rows, limits, current))
             and row["violation_hex"] == after_v.hex()
             and row["domain_margins"] == dom.margins(current), "solver arithmetic receipt differs")
        continuation = row["status"] == 9 and _progress(previous, current, before_v, after_v,
                                                       before_f, after_f)
        need(type(row["continue"]) is bool and row["continue"] == continuation,
             "solver continuation receipt differs")
        if index < len(ledger) - 1:
            need(continuation, "continued without 32-ULP affine progress")
            previous, before_v, before_f = current, after_v, after_f
            batch *= 2
        else:
            need(not continuation, "missing continued affine batch")
    need(raw["original_offset_hex"] == ledger[-1]["x_hex"], "raw solver point changed")
    need(raw["solver_status"] == ledger[-1]["status"]
         and type(raw["solver_status"]) is int
         and raw["solver_calls"] == sum(r["nfev"] for r in ledger)
         and type(raw["solver_calls"]) is int
         and raw["solver_iterations"] == sum(r["nit"] for r in ledger)
         and type(raw["solver_iterations"]) is int, "solver summary differs")
    final = ledger[-1]
    if final["status"] != 0 or final["success"] is not True:
        return False, "solver-representable-stall" if final["status"] == 9 else "solver-failure"
    return True, None


def audit_prediction(model: Record, baseline: Record, rawproposal: Record, dom: Domain) -> Record:
    """Audit frozen raw returns, exact represented controls and both predictions.

    This function never imports or calls an optimizer.
    """
    fine, coarse, noise = _model(model)
    raw = dict(rawproposal)
    _balanced_objective(raw)
    if not model["admitted"]:
        return raw | {"admitted": False, "action": "stop", "reason": "unresolved-response"}
    if not raw.get("solver_returns"):
        need(raw.get("reason") == "represented-radius-collapse"
             and not _distinct(dom, _number(raw["radius"], "radius")),
             "missing solver return")
        return raw | {"admitted": False, "action": "stop", "reason": "represented-radius-collapse"}
    successful, reason = _audit_ledger(model, baseline, raw, dom)
    if not successful:
        return raw | {"admitted": False, "action": "stop", "reason": reason}
    radius = _number(raw["radius"], "radius")
    selected, original = (decode(raw[k], 7) for k in ("offset_hex", "original_offset_hex"))
    factor = _word(raw["ray_factor_hex"], "ray factor")
    need(0.0 < factor <= 1.0 and math.frexp(factor)[0] == 0.5,
         "ray factor must be a positive dyadic contraction")
    need(words(selected) == words(tuple(factor * v for v in original)), "ray point differs")
    exact = dom.feasible(selected) and all(abs(v) <= radius for v in selected)
    base = scaled(baseline)
    initial = norms(base)
    predicted = [norms(tuple(b + _dot(row, selected)
                             for b, row in zip(base, matrix, strict=True)))
                 for matrix in (fine, coarse)]
    reductions = [delta(initial, value) for value in predicted]
    passed = []
    closed_blocks = _closed_blocks(baseline)
    for i in range(2):
        if closed_blocks[i]:
            passed.append(predicted[0][i] <= 1.0 and predicted[1][i] <= 1.0)
        else:
            passed.append((predicted[0][i] <= 1.0 or reductions[0][i] > 5.0 * noise[i])
                          and (predicted[1][i] <= 1.0 or reductions[1][i] > 0.0))
    changing = dom.controls(selected) != dom.center
    admitted = exact and all(passed) and raw.get("ray_stall") is not True
    if admitted:
        action, reason = "dispatch", None
    elif not changing or raw.get("ray_stall") is True:
        action, reason = "stop", "represented-command-stall"
    else:
        action, reason = "contract", "infeasible-proposal" if not exact else "no-robust-two-block-prediction"
    return raw | {"admitted": admitted, "action": action, "reason": reason,
                  "fine_reductions": list(reductions[0]), "coarse_reductions": list(reductions[1]),
                  "fine_norms": list(predicted[0]), "coarse_norms": list(predicted[1]),
                  "initial_norms": list(initial), "block_predictions_pass": passed,
                  "domain_margins": dom.margins(selected)}


def step_result(initial: Record, actual: Record, model: Record, proposed: Record) -> Record:
    """Apply closure before empirical progress, preserving both original block gates."""
    _, _, noise = _model(model)
    need(type(proposed["admitted"]) is bool, "invalid proposal admission")
    if actual["status"] != "complete":
        return {"confirmed": False, "refusal": actual["status"], "action": "stop"}
    need(type(actual["eligible"]) is bool, "eligibility must be boolean")
    reserve = _number(actual["cutoff_reserve_kg"], "cutoff reserve")
    before, after = norms(scaled(initial)), norms(scaled(actual))
    reductions = delta(before, after)
    predicted = _vector(proposed["fine_reductions"], 2, "fine reductions")
    initial_closed, actual_closed = _closed_blocks(initial), _closed_blocks(actual)
    blocks = [actual_closed[i] if initial_closed[i] else
              (actual_closed[i] or (reductions[i] > 5.0 * noise[i]
                                  and predicted[i] > 0.0
                                  and reductions[i] >= 0.25 * predicted[i]))
              for i in range(2)]
    mass_ok = _number(actual["residual"]["mass_kg"], "mass residual", nonnegative=True) <= PROFILE_GATES[2]
    confirmed = (proposed["admitted"] and actual["eligible"] and reserve > 0.0
                 and mass_ok and all(blocks))
    return {"confirmed": confirmed, "action": "accept" if confirmed else "contract",
            "refusal": None if confirmed else "physical-step-not-admitted",
            "scaled_actual_reductions": list(reductions),
            "fraction_of_prediction": [a / p if p > 0.0 else None
                                       for a, p in zip(reductions, predicted, strict=True)],
            "block_pass": blocks, "initial_norms": list(before), "actual_norms": list(after),
            "initial_block_closed": list(initial_closed), "actual_block_closed": list(actual_closed),
            "cutoff_reserve_kg": reserve, "local_capture_eligible": actual["eligible"],
            "mass_gate_pass": mass_ok, "seam_closed": mass_ok and all(actual_closed)}


def update_radius(radius: float, proposed: Record, accepted_result: Record, dom: Domain) -> Record:
    """Double only for strong accepted boundary steps; halve a completed refusal."""
    radius = _number(radius, "trust radius")
    need(radius > 0.0, "trust radius must be positive")
    confirmed = accepted_result["confirmed"]
    need(type(confirmed) is bool, "step confirmation must be boolean")
    next_radius = radius
    if confirmed:
        initial = _vector(accepted_result["initial_norms"], 2, "initial norms")
        actual = _vector(accepted_result["scaled_actual_reductions"], 2, "actual reductions")
        predicted = _vector(proposed["fine_reductions"], 2, "fine reductions")
        offset = decode(proposed["offset_hex"], 7)
        closed = accepted_result.get("initial_block_closed", [v <= 1.0 for v in initial])
        need(isinstance(closed, list) and len(closed) == 2
             and all(type(v) is bool for v in closed), "invalid original block closure")
        if (max(map(abs, offset)) >= 0.9 * radius
                and all(actual[i] >= 0.75 * predicted[i] for i in range(2) if not closed[i])):
            next_radius = radius * 2.0
    else:
        next_radius = radius / 2.0
    valid = (math.isfinite(next_radius) and next_radius > 0.0
             and (confirmed or next_radius < radius) and _distinct(dom, next_radius))
    return {"radius": next_radius if valid else radius,
            "radius_hex": (next_radius if valid else radius).hex(),
            "changed": valid and next_radius != radius,
            "action": "continue" if valid else "stop",
            "reason": None if valid else "represented-radius-collapse"}

"""Robust E47 affine norm gains and exact, cold conic certificates.

Gate units, the physical Domain and empirical envelopes retain their original
meaning. These certificates do not establish physical accuracy or curvature.
"""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
import math
from typing import Any

from ..research_e31.tnw_refusal_contract import encode
from ..research_e41 import numerics as n

Record = dict[str, Any]
Rational = tuple[Fraction, ...]
RECIPE = "joint-open-attainable-gain-regret-v1"
GAP_TOLERANCE = Fraction(1e-7)


def _dot(a: Rational, b: Rational) -> Fraction:
    return sum((x * y for x, y in zip(a, b, strict=True)), Fraction())


def _pack(value: object) -> Any:
    if isinstance(value, Fraction):
        return [str(value.numerator), str(value.denominator)]
    if isinstance(value, (tuple, list)):
        return [_pack(item) for item in value]
    if isinstance(value, dict):
        return {key: _pack(item) for key, item in value.items()}
    return value


def _fraction(value: list[str]) -> Fraction:
    return Fraction(int(value[0]), int(value[1]))


def _sqrt_bounds(square: Fraction) -> tuple[Fraction, Fraction]:
    """Enclose a rational square root through exact adjacent-float checks."""
    n.need(square >= 0, "negative E47 norm square")
    if not square:
        return Fraction(), Fraction()
    exponent = square.numerator.bit_length() - square.denominator.bit_length()
    shift = exponent // 2
    scaled = square / Fraction(2) ** (2 * shift)
    try:
        value = math.ldexp(math.sqrt(float(scaled)), shift)
    except OverflowError as error:
        raise ValueError("E47 norm enclosure overflow") from error
    n.need(math.isfinite(value), "E47 norm enclosure overflow")
    while Fraction(value) ** 2 > square:
        value = math.nextafter(value, -math.inf)
    if Fraction(value) ** 2 == square:
        return Fraction(value), Fraction(value)
    n.need(math.isfinite(math.nextafter(value, math.inf)), "E47 norm enclosure overflow")
    while Fraction(math.nextafter(value, math.inf)) ** 2 < square:
        value = math.nextafter(value, math.inf)
        n.need(math.isfinite(math.nextafter(value, math.inf)), "E47 norm enclosure overflow")
    lower = Fraction(value)
    return (lower, lower) if lower * lower == square else (
        lower, Fraction(math.nextafter(value, math.inf)))


def _norm_bounds(vector: Rational) -> tuple[Fraction, Fraction]:
    return _sqrt_bounds(_dot(vector, vector))


def _movement_scale(bound: Fraction) -> Fraction:
    n.need(bound > 0, "E47 unresolved attainable-gain scale")
    exponent = bound.numerator.bit_length() - bound.denominator.bit_length()
    scale = Fraction(2) ** exponent
    while scale < bound:
        scale *= 2
    while scale / 2 >= bound:
        scale /= 2
    return scale


def _context(model: Record, baseline: Record, dom: n.Domain, radius: float) -> Record:
    from . import optimization as old

    core = old._problem(model, baseline, dom, radius)
    n.need(core["regime"] == "joint-open", "E47 Pareto recipe requires both open blocks")
    base = tuple(map(Fraction, core["base"]))
    matrices = {key: tuple(tuple(map(Fraction, row)) for row in core[key])
                for key in ("fine", "coarse")}
    widths = tuple(map(Fraction, core["box_halfwidths"]))
    envelope = [Fraction(), Fraction()]
    reference = model.get("reference")
    if reference is not None:
        n.need(type(reference) is dict and type(reference.get("column_uncertainty")) is dict,
               "E47 empirical column envelope missing")
        for side, support in (("left", (0, 1, 2, 5)), ("right", (2, 3, 4, 5, 6))):
            columns = reference["column_uncertainty"][side]
            n.need(type(columns) is list and len(columns) == 7,
                   "E47 empirical uncertainty columns differ")
            for axis, column in enumerate(columns):
                if axis not in core["axes"]:
                    if core["scope"] is not None:
                        n.need(column == [None, None], "E47 undefined uncertainty complement differs")
                    continue
                values = n._vector(column, 2, "E47 empirical column uncertainty")
                n.need(all(value >= 0 for value in values), "negative E47 column uncertainty")
                if axis in support:
                    for block in range(2):
                        envelope[block] += widths[axis] * Fraction(values[block])
    bounds = [_norm_bounds(base[3 * b:3 * b + 3]) for b in range(2)]
    movement = [sum((widths[j] * max(_norm_bounds(tuple(
        matrices[level][i][j] for i in range(3 * b, 3 * b + 3)))[1]
        for level in matrices) for j in range(7)), Fraction()) for b in range(2)]
    return {"core": core, "base": base, "matrices": matrices, "widths": widths,
            "baseline_bounds": bounds, "envelope": tuple(envelope), "movement": movement}


def _cone(ctx: Record, block: int, level: str, cap: Fraction,
          slope: Fraction, dimension: int, scale: Fraction) -> Record:
    extra = dimension - 7
    return {"base": tuple(v / scale for v in ctx["base"][3 * block:3 * block + 3]),
            "matrix": tuple(tuple(v / scale for v in row) + (Fraction(),) * extra
                            for row in ctx["matrices"][level][3 * block:3 * block + 3]),
            "cap": (cap - ctx["envelope"][block]) / scale,
            "slope": (Fraction(),) * 7 + ((slope / scale,) if extra else ()),
            "label": f"{level}-{block}"}


def _problem(ctx: Record, kind: str, *, block: int | None = None,
             targets: tuple[Fraction, Fraction] | None = None,
             endpoints: list[Record] | None = None) -> Record:
    dimension = 8
    bounds = tuple((-w, w) for w in ctx["widths"])
    if dimension == 8:
        bounds += ((Fraction(), Fraction(1)),)
    rows = tuple(tuple(map(Fraction, row)) + (Fraction(),) * (dimension - 7)
                 for row in ctx["core"]["rows"])
    limits = tuple(map(Fraction, ctx["core"]["limits"]))
    cones = []
    for level in ("fine", "coarse"):
        for b in range(2):
            cones.append(_cone(ctx, b, level, Fraction(ctx["core"]["caps"][b]),
                               Fraction(), dimension, Fraction(ctx["core"]["scales"][b])))
    linear = [Fraction()] * dimension
    quadratic = [Fraction()] * dimension
    scale = None
    if kind == "regret":
        n.need(endpoints is not None, "E47 regret endpoints missing")
        linear[-1] = Fraction(1)
        for level in ("fine", "coarse"):
            for b in range(2):
                item = endpoints[b]
                cones.append(_cone(ctx, b, level, item["upper"], item["gain"], dimension, item["gain"]))
    else:
        n.need(block in (0, 1), "E47 endpoint block missing")
        scale = _movement_scale(ctx["movement"][block])
        linear[-1] = Fraction(-1)
        for level in ("fine", "coarse"):
            cones.append(_cone(ctx, block, level, ctx["baseline_bounds"][block][0], -scale, dimension, scale))
    if targets is not None:
        for level in ("fine", "coarse"):
            for b in range(2):
                cones.append(_cone(ctx, b, level, targets[b], Fraction(), dimension,
                                   Fraction(ctx["core"]["scales"][b])))
    # A Lorentz cone already implies cap+slope.x>=0. Expose that affine
    # consequence explicitly: at a zero residual its norm has many valid
    # subgradients, and a radial support cannot reliably recover the bound.
    # This adds no restriction, and proves the attainable gain cap directly.
    variable = [cone for cone in cones if any(cone["slope"])]
    rows += tuple(tuple(-value for value in cone["slope"]) for cone in variable)
    limits += tuple(cone["cap"] for cone in variable)
    return {"kind": kind, "block": block, "dimension": dimension, "bounds": bounds,
            "rows": rows, "limits": limits, "cones": cones,
            "linear": tuple(linear), "quadratic": tuple(quadratic), "gain_scale": scale}


def _residual(cone: Record, x: Rational) -> Rational:
    return tuple(b + _dot(row, x) for b, row in zip(cone["base"], cone["matrix"], strict=True))


def _objective(problem: Record, x: Rational) -> tuple[Fraction, Rational]:
    value = _dot(problem["linear"], x) + sum((q * v * v / 2
        for q, v in zip(problem["quadratic"], x, strict=True)), Fraction())
    gradient = tuple(c + q * v for c, q, v in zip(problem["linear"], problem["quadratic"], x, strict=True))
    return value, gradient


def _supports(problem: Record, x: Rational) -> list[Rational]:
    result = []
    for cone in problem["cones"]:
        vector = _residual(cone, x)
        norm = math.hypot(*(float(v) for v in vector))
        raw = tuple(Fraction(float(v) / norm) for v in vector) if norm else (Fraction(),) * 3
        square = _dot(raw, raw)
        if square > 1:
            upper = _sqrt_bounds(square)[1]
            raw = tuple(v / upper for v in raw)
        result.append(raw)
    return result


def _certificate(problem: Record, x: Rational, multipliers: Rational) -> Record:
    """Verify primal/dual cones and their exact supporting-plane box bound."""
    count = len(problem["rows"])
    n.need(len(multipliers) == count + len(problem["cones"])
           and all(value >= 0 for value in multipliers), "E47 conic multipliers differ")
    objective, gradient = _objective(problem, x)
    constant = objective - _dot(gradient, x)
    stationarity = list(gradient)
    violations = [max(lo - v, v - hi) for v, (lo, hi) in zip(x, problem["bounds"], strict=True)]
    for row, limit, weight in zip(problem["rows"], problem["limits"], multipliers[:count], strict=True):
        violations.append(_dot(row, x) - limit)
        constant -= weight * limit
        stationarity = [s + weight * a for s, a in zip(stationarity, row, strict=True)]
    supports = _supports(problem, x)
    cone_checks = []
    for cone, support, weight in zip(problem["cones"], supports, multipliers[count:], strict=True):
        y = _residual(cone, x)
        cap = cone["cap"] + _dot(cone["slope"], x)
        cone_checks.append({"cap_nonnegative": cap >= 0, "squared_feasible": _dot(y, y) <= cap * cap,
                            "dual_ball_feasible": _dot(support, support) <= 1})
        constant += weight * (_dot(support, cone["base"]) - cone["cap"])
        for j in range(problem["dimension"]):
            derivative = sum((row[j] * u for row, u in zip(cone["matrix"], support, strict=True)), Fraction())
            stationarity[j] += weight * (derivative - cone["slope"][j])
    lower = constant + sum((min(lo * s, hi * s) for (lo, hi), s in zip(
        problem["bounds"], stationarity, strict=True)), Fraction())
    gap = objective - lower
    feasible = all(v <= 0 for v in violations) and all(all(row.values()) for row in cone_checks)
    tolerance = GAP_TOLERANCE * max(Fraction(1), abs(objective))
    return {"method": "exact-rational-lorentz-box-lower-bound-v1", "feasible": feasible,
            "objective": float(objective), "objective_fraction": _pack(objective),
            "lower_bound": float(lower), "lower_bound_fraction": _pack(lower),
            "gap": float(gap), "gap_fraction": _pack(gap), "tolerance": float(tolerance),
            "stationarity_inf": float(max(map(abs, stationarity), default=Fraction())),
            "linear_box_violation": float(max(Fraction(), *violations)),
            "cone_checks": cone_checks, "norm_supports": _pack(supports),
            "passed": feasible and 0 <= gap <= tolerance,
            "full_seven_control_optimality_claim": problem["bounds"][:7].count((Fraction(), Fraction())) == 0,
            "physical_accuracy_claim": False}


def _floats(problem: Record, x: tuple[float, ...], *, interior: tuple[float, ...] | None = None) -> tuple[
        float, tuple[float, ...], tuple[float, ...], tuple[tuple[float, ...], ...]]:
    linear = tuple(map(float, problem["linear"]))
    quadratic = tuple(map(float, problem["quadratic"]))
    objective = math.fsum(c * v + q * v * v / 2 for c, q, v in zip(linear, quadratic, x, strict=True))
    gradient = tuple(c + q * v for c, q, v in zip(linear, quadratic, x, strict=True))
    values = [math.fsum(float(a) * v for a, v in zip(row, x, strict=True)) - float(limit)
              for row, limit in zip(problem["rows"], problem["limits"], strict=True)]
    derivatives = [tuple(map(float, row)) for row in problem["rows"]]
    for index, cone in enumerate(problem["cones"]):
        y = tuple(float(b) + math.fsum(float(a) * v for a, v in zip(row, x, strict=True))
                  for b, row in zip(cone["base"], cone["matrix"], strict=True))
        norm = math.hypot(*y)
        cap = float(cone["cap"]) + math.fsum(float(a) * v for a, v in zip(cone["slope"], x, strict=True))
        values.append(norm - cap + (interior[index] if interior is not None else 0.0))
        derivatives.append(tuple(math.fsum(float(row[j]) * value for row, value in zip(
            cone["matrix"], y, strict=True)) / norm - float(cone["slope"][j]) if norm
            else -float(cone["slope"][j]) for j in range(problem["dimension"])))
    n.need(all(math.isfinite(v) for v in (objective, *gradient, *values,
           *(v for row in derivatives for v in row))), "E47 conic arithmetic overflow")
    return objective, gradient, tuple(values), tuple(derivatives)


def _dual_rows(problem: Record, x: Rational) -> tuple[list[Rational], list[Fraction]]:
    rows = list(problem["rows"])
    constants = [-v for v in problem["limits"]]
    for cone, support in zip(problem["cones"], _supports(problem, x), strict=True):
        rows.append(tuple(sum((row[j] * u for row, u in zip(cone["matrix"], support, strict=True)), Fraction())
                          - cone["slope"][j] for j in range(problem["dimension"])))
        constants.append(_dot(support, cone["base"]) - cone["cap"])
    return rows, constants


def _recover_dual(problem: Record, x: Rational) -> list[Record]:
    import numpy as np
    from scipy.optimize import linprog, nnls

    rows, constants = _dual_rows(problem, x)
    _, gradient = _objective(problem, x)
    scales = [max(math.hypot(*(float(a) for a in row)), math.ulp(1.0)) for row in rows]
    matrix = np.asarray([[float(a) / scale for a in row] for row, scale in zip(rows, scales, strict=True)])
    candidates: list[Record] = []
    values = [float(_dot(row, x) + constant) for row, constant in zip(rows, constants, strict=True)]
    active = [i for i, value in enumerate(values) if value >= -1e-6]
    if active:
        try:
            weights, residual = nnls(matrix[active].T, -np.asarray(tuple(map(float, gradient))),
                                     maxiter=max(100, 3 * len(active)))
        except RuntimeError as error:
            candidates.append({"method": "active-nnls", "status": "numerical-refusal", "message": str(error)})
        else:
            result = [0.0] * len(rows)
            for i, weight in zip(active, weights, strict=True):
                result[i] = float(weight / scales[i])
            candidates.append({"method": "active-nnls", "status": "returned",
                "residual": float(residual), "multipliers_hex": n.words(tuple(result))})
            if _certificate(problem, x, tuple(map(Fraction, result)))["passed"]:
                return candidates
    centers = tuple((lo + hi) / 2 for lo, hi in problem["bounds"])
    widths = tuple((hi - lo) / 2 for lo, hi in problem["bounds"])
    objective = [-float(constant + _dot(row, centers)) / scale
                 for row, constant, scale in zip(rows, constants, scales, strict=True)] + list(map(float, widths))
    dim = problem["dimension"]
    answer = linprog(np.asarray(objective), A_ub=np.vstack((np.c_[matrix.T, -np.eye(dim)],
        np.c_[-matrix.T, -np.eye(dim)])), b_ub=np.r_[-np.asarray(tuple(map(float, gradient))),
        tuple(map(float, gradient))], bounds=[(0.0, None)] * (len(rows) + dim), method="highs",
        options={"dual_feasibility_tolerance": 1e-10, "primal_feasibility_tolerance": 1e-10,
                 "ipm_optimality_tolerance": 1e-12})
    returned = {"method": "conic-support-box-linear-program", "status": int(answer.status),
                "success": bool(answer.success), "message": str(answer.message), "nit": int(answer.nit)}
    if answer.x is not None and all(math.isfinite(float(v)) for v in answer.x):
        result = tuple(max(0.0, float(v / scale)) for v, scale in zip(answer.x[:len(rows)], scales, strict=True))
        returned |= {"raw_x_hex": n.words(tuple(float(v) for v in answer.x)), "multipliers_hex": n.words(result)}
    candidates.append(returned)
    return candidates


def _selected_dual(problem: Record, x: Rational, returns: list[Record]) -> Rational:
    rows, _ = _dual_rows(problem, x)
    chosen = (Fraction(),) * len(rows)
    best = _fraction(_certificate(problem, x, chosen)["gap_fraction"])
    n.need(type(returns) is list and all(type(row) is dict for row in returns),
           "E47 conic dual ledger differs")
    for index, returned in enumerate(returns):
        n.need(returned.get("method") in ("active-nnls", "conic-support-box-linear-program"),
               "E47 conic dual method differs")
        if returned["method"] == "active-nnls":
            n.need(index == 0 and returned.get("status") in ("returned", "numerical-refusal"),
                   "E47 NNLS order or status differs")
            expected = {"method", "status", "residual", "multipliers_hex"} if returned["status"] == "returned" else {
                "method", "status", "message"}
            n.need(set(returned) == expected, "E47 NNLS fields differ")
            if returned["status"] == "returned":
                n._number(returned["residual"], "E47 NNLS residual", nonnegative=True)
            else:
                n.need(type(returned["message"]) is str, "E47 NNLS error differs")
        else:
            expected = {"method", "status", "success", "message", "nit"}
            if "raw_x_hex" in returned:
                expected |= {"raw_x_hex", "multipliers_hex"}
            n.need(index == len(returns) - 1 and set(returned) == expected
                   and type(returned["status"]) is int and type(returned["success"]) is bool
                   and type(returned["nit"]) is int and returned["nit"] >= 0
                   and type(returned["message"]) is str, "E47 conic LP metadata differs")
        if "multipliers_hex" not in returned:
            continue
        values = n.decode(returned["multipliers_hex"], len(rows))
        n.need(all(v >= 0 for v in values), "negative E47 conic multiplier")
        if returned["method"] == "conic-support-box-linear-program":
            raw = n.decode(returned["raw_x_hex"], len(rows) + problem["dimension"])
            scales = [max(math.hypot(*(float(a) for a in row)), math.ulp(1.0)) for row in rows]
            n.need(n.words(tuple(max(0.0, float(v / scale)) for v, scale in zip(
                raw[:len(rows)], scales, strict=True))) == returned["multipliers_hex"],
                "E47 conic dual mapping differs")
        candidate = tuple(map(Fraction, values))
        gap = _fraction(_certificate(problem, x, candidate)["gap_fraction"])
        if gap < best:
            chosen, best = candidate, gap
    return chosen


def _upper(ctx: Record, z: Rational, block: int) -> Fraction:
    return max(_norm_bounds(tuple(b + _dot(row, z) for b, row in zip(
        ctx["base"][3 * block:3 * block + 3], matrix[3 * block:3 * block + 3], strict=True)))[1]
        for matrix in ctx["matrices"].values()) + ctx["envelope"][block]


def _point(ctx: Record, problem: Record, q: tuple[float, ...], endpoints: list[Record]) -> Rational:
    z = tuple(Fraction(max(-float(w), min(float(w), float(w) * v)))
              for w, v in zip(ctx["widths"], q[:7], strict=True))
    if problem["dimension"] == 7:
        return z
    if problem["kind"] == "regret":
        value = max(Fraction(), *[(_upper(ctx, z, b) - endpoints[b]["upper"]) / endpoints[b]["gain"]
                                 for b in range(2)])
    else:
        block = problem["block"]
        value = (ctx["baseline_bounds"][block][0] - _upper(ctx, z, block)) / problem["gain_scale"]
    return z + (value,)


def _raw_point(ctx: Record, problem: Record, q: tuple[float, ...]) -> tuple[float, ...]:
    return tuple(float(w) * v for w, v in zip(ctx["widths"], q[:7], strict=True)) + q[7:]


def _coordinates(ctx: Record, problem: Record, seed: Rational) -> tuple[float, ...]:
    transform = tuple(map(float, ctx["widths"])) + (1.0,) * (problem["dimension"] - 7)
    return tuple(float(seed[j]) / transform[j] if transform[j] else 0.0
                 for j in range(problem["dimension"]))


def _ledger(ctx: Record, problem: Record, returns: list[Record],
            seed: Rational, interior: tuple[float, ...]) -> tuple[tuple[float, ...], str | None]:
    from . import optimization as old

    safe = _coordinates(ctx, problem, seed)
    batch = 64
    for i, returned in enumerate(returns):
        n.need(type(returned) is dict and set(returned) == {"stage", "coordinate_hex", "finite",
               "status", "success", "message", "nit", "nfev", "njev", "maxiter", "raw_fun_hex", "raw_jac_hex",
               "interior_hex"} and returned["interior_hex"] == n.words(interior)
               and type(returned["stage"]) is str and returned["stage"] == problem["kind"]
               and type(returned["maxiter"]) is int and returned["maxiter"] == batch
               and type(returned["status"]) is int and type(returned["success"]) is bool
               and type(returned["finite"]) is bool and type(returned["message"]) is str
               and all(type(returned[key]) is int and returned[key] >= 0 for key in ("nit", "nfev", "njev")),
               "E47 conic stage ledger differs")
        q = old._raw_words(returned["coordinate_hex"])
        jacobian = old._raw_words(returned["raw_jac_hex"])
        fun = old._raw_words([returned["raw_fun_hex"]])[0]
        finite = len(q) == len(jacobian) == problem["dimension"] and all(
            math.isfinite(v) for v in (*q, *jacobian, fun))
        n.need(returned["finite"] is finite, "E47 conic finite classification differs")
        if not finite:
            n.need(i == len(returns) - 1, "E47 conic continuation after refusal")
            return safe, "solver-nonfinite-or-malformed"
        try:
            value, gradient, constraints, _ = _floats(problem, _raw_point(ctx, problem, q))
        except (ValueError, OverflowError):
            n.need(i == len(returns) - 1, "E47 conic continuation after overflow")
            return safe, "solver-affine-overflow"
        transform = tuple(map(float, ctx["widths"])) + (1.0,) * (problem["dimension"] - 7)
        n.need(fun.hex() == value.hex() and n.words(jacobian) == n.words(tuple(
            g * t for g, t in zip(gradient, transform, strict=True))),
            "E47 conic raw objective or gradient differs")
        old_f, _, old_g, _ = _floats(problem, _raw_point(ctx, problem, safe))
        continuing = returned["status"] == 9 and n._progress(safe, q,
            max(0.0, *old_g), max(0.0, *constraints), old_f, value)
        n.need(continuing == (i < len(returns) - 1), "E47 conic batch continuation differs")
        safe = q
        batch *= 2
    return safe, None


def _attempt(ctx: Record, problem: Record, endpoints: list[Record], *,
           saved: Record | None, seed: Rational, interior: tuple[float, ...],
           record_return: Callable[[Record], None] | None) -> Record:
    if saved is not None:
        n.need(type(saved) is dict and set(saved) == {"problem", "point", "candidate_proofs",
               "solver_returns", "dual_returns", "dual_multipliers", "certificate", "numerical_refusal"}
               and type(saved["candidate_proofs"]) is list
               and 1 <= len(saved["candidate_proofs"]) <= 2
               and all(type(value) is dict and set(value) == {"source", "point", "dual_returns",
                   "dual_multipliers", "certificate"} for value in saved["candidate_proofs"]),
               "E47 conic refinement attempt differs")
    if saved is None:
        import numpy as np
        from scipy.optimize import minimize

        transform = tuple(map(float, ctx["widths"])) + (1.0,) * (problem["dimension"] - 7)
        q = np.asarray(_coordinates(ctx, problem, seed))
        bounds = [(-1.0, 1.0) if width else (0.0, 0.0) for width in ctx["widths"]]
        if problem["dimension"] == 8:
            bounds.append((0.0, 1.0))
        ledger: list[Record] = []
        batch = 64
        while True:
            before = tuple(map(float, q))
            old_f, _, old_g, _ = _floats(problem, _raw_point(ctx, problem, before))
            answer = minimize(lambda v: _floats(problem, _raw_point(ctx, problem, tuple(v)))[0], q,
                jac=lambda v: np.asarray(_floats(problem, _raw_point(ctx, problem, tuple(v)))[1]) * transform,
                bounds=bounds, method="SLSQP", constraints={"type": "ineq",
                    "fun": lambda v: -np.asarray(_floats(problem, _raw_point(ctx, problem, tuple(v)), interior=interior)[2]),
                    "jac": lambda v: -np.asarray(_floats(problem, _raw_point(ctx, problem, tuple(v)), interior=interior)[3]) * transform},
                options={"ftol": 1e-16, "maxiter": batch, "disp": False})
            raw_x, raw_jac = tuple(map(float, answer.x)), tuple(map(float, answer.jac))
            raw_fun = float(answer.fun)
            returned = {"stage": problem["kind"], "coordinate_hex": [v.hex() for v in raw_x],
                "finite": len(raw_x) == len(raw_jac) == problem["dimension"] and all(
                    math.isfinite(v) for v in (*raw_x, *raw_jac, raw_fun)),
                "status": int(answer.status), "success": bool(answer.success), "message": str(answer.message),
                "nit": int(answer.nit), "nfev": int(answer.nfev), "njev": int(answer.njev),
                "maxiter": batch, "raw_fun_hex": raw_fun.hex(), "raw_jac_hex": [v.hex() for v in raw_jac],
                "interior_hex": n.words(interior)}
            ledger.append(returned)
            if record_return is not None:
                record_return(deepcopy(returned))
            if not returned["finite"]:
                break
            try:
                new_f, _, new_g, _ = _floats(problem, _raw_point(ctx, problem, raw_x))
            except (ValueError, OverflowError):
                break
            if not (answer.status == 9 and n._progress(before, raw_x,
                    max(0.0, *old_g), max(0.0, *new_g), old_f, new_f)):
                break
            q, batch = np.asarray(raw_x), batch * 2
    else:
        ledger = deepcopy(saved["solver_returns"])
    n.need(bool(ledger), "E47 conic raw return missing")
    q, refusal = _ledger(ctx, problem, ledger, seed, interior)
    # A lexicographic target can have no strict interior. Preserve a slightly
    # infeasible raw optimizer return, and independently certify the known
    # numerical seed as a fallback; never substitute an uncertified point.
    proofs: list[Record] = []
    candidates = (("solver-return", q), ("stage-seed", _coordinates(ctx, problem, seed)))
    for source, coordinates in candidates:
        point = _point(ctx, problem, coordinates, endpoints)
        if proofs and _pack(point) == proofs[0]["point"]:
            break
        n.need(saved is None or len(saved["candidate_proofs"]) > len(proofs), "E47 conic proof missing")
        dual_returns = _recover_dual(problem, point) if saved is None and refusal is None else (
            deepcopy(saved["candidate_proofs"][len(proofs)]["dual_returns"]) if saved is not None else [])
        dual = _selected_dual(problem, point, dual_returns)
        certificate = _certificate(problem, point, dual)
        proofs.append({"source": source, "point": _pack(point), "dual_returns": dual_returns,
                       "dual_multipliers": _pack(dual), "certificate": certificate})
        if certificate["passed"] or refusal is not None:
            break
    chosen = next((proof for proof in proofs if proof["certificate"]["passed"]), proofs[0])
    result = {"problem": _pack(problem), "point": chosen["point"], "candidate_proofs": proofs,
        "solver_returns": ledger, "dual_returns": chosen["dual_returns"],
        "dual_multipliers": chosen["dual_multipliers"], "certificate": chosen["certificate"],
        "numerical_refusal": refusal}
    if saved is not None:
        n.need(encode(saved) == encode(result), "E47 conic stage replay differs")
    return result


def _merit(problem: Record, proof: Record) -> Fraction:
    """Numerical refinement diagnostic; never substitutes for admission."""
    x = tuple(_fraction(value) for value in proof["point"])
    violations = [max(lo - value, value - hi, Fraction())
                  for value, (lo, hi) in zip(x, problem["bounds"], strict=True)]
    violations += [max(Fraction(), _dot(row, x) - limit)
                   for row, limit in zip(problem["rows"], problem["limits"], strict=True)]
    for cone in problem["cones"]:
        violations.append(max(Fraction(), _norm_bounds(_residual(cone, x))[1]
                              - cone["cap"] - _dot(cone["slope"], x)))
    weights = tuple(_fraction(value) for value in proof["dual_multipliers"])
    return max(Fraction(), _fraction(proof["certificate"]["gap_fraction"])) + (
        1 + sum(weights, Fraction())) * max(violations, default=Fraction())


def _next_interior(problem: Record, proof: Record, interior: tuple[float, ...]) -> tuple[float, ...] | None:
    """Tighten discovery for primal error, relax it for measured dual cost."""
    x = tuple(_fraction(value) for value in proof["point"])
    weights = tuple(_fraction(value) for value in proof["dual_multipliers"])[len(problem["rows"]):]
    proposed = list(interior)
    if not proof["certificate"]["feasible"]:
        for i, cone in enumerate(problem["cones"]):
            violation = _norm_bounds(_residual(cone, x))[1] - cone["cap"] - _dot(cone["slope"], x)
            if violation > 0:
                proposed[i] = max(interior[i] * 2, interior[i] + 2 * float(violation))
    else:
        tolerance = Fraction(proof["certificate"]["tolerance"])
        # Reserve three quarters of the unchanged gap for other numerical
        # effects; each cone's artificial interior gets an equal gap share.
        share = tolerance / (4 * len(problem["cones"]))
        for i, weight in enumerate(weights):
            if weight:
                proposed[i] = min(interior[i], float(share / weight))
    if not all(math.isfinite(value) and value >= 0 for value in proposed):
        return None
    result = tuple(proposed)
    return result if result != interior else None


def _stage(ctx: Record, problem: Record, endpoints: list[Record], *,
           saved: Record | None, seed: Rational,
           record_return: Callable[[Record], None] | None) -> Record:
    if saved is not None:
        n.need(type(saved) is dict and set(saved) == {"problem", "point", "candidate_proofs",
               "solver_returns", "dual_returns", "dual_multipliers", "certificate", "numerical_refusal",
               "attempts", "refinement"} and type(saved["attempts"]) is list,
               "E47 conic refinement ledger differs")
    interior = tuple(min(1e-12, 32 * math.ulp(max(1.0, abs(float(
        cone["cap"] + _dot(cone["slope"], seed)))))) for cone in problem["cones"])
    attempts: list[Record] = []
    seen: set[tuple[str, ...]] = set()
    previous: Fraction | None = None
    while True:
        n.need(saved is None or len(saved["attempts"]) > len(attempts), "E47 conic refinement missing")
        item = _attempt(ctx, problem, endpoints, saved=None if saved is None else saved["attempts"][len(attempts)],
                        seed=seed, interior=interior, record_return=record_return)
        attempts.append(item)
        if item["certificate"]["passed"] or item["numerical_refusal"] is not None:
            break
        proof = min(item["candidate_proofs"], key=lambda value: _merit(problem, value))
        merit = _merit(problem, proof)
        if previous is not None and merit >= previous:
            break
        previous = merit
        proposed = _next_interior(problem, proof, interior)
        if proposed is None or tuple(n.words(proposed)) in seen:
            break
        seen.add(tuple(n.words(interior)))
        interior = proposed
    result = deepcopy(attempts[-1])
    result["attempts"] = attempts
    result["solver_returns"] = [deepcopy(row) for item in attempts for row in item["solver_returns"]]
    result["refinement"] = "certificate-driven-conic-interior-v1"
    if saved is not None:
        n.need(encode(saved) == encode(result), "E47 conic refinement replay differs")
    return result


def _run(ctx: Record, *, saved: list[Record] | None,
         record_return: Callable[[Record], None] | None) -> tuple[list[Record], list[Record], str | None]:
    stages: list[Record] = []
    endpoints: list[Record] = []
    seed = (Fraction(),) * 8

    def execute(problem: Record) -> Record:
        n.need(saved is None or len(saved) > len(stages), "E47 conic stage missing")
        item = _stage(ctx, problem, endpoints, saved=None if saved is None else saved[len(stages)],
                      seed=seed[:problem["dimension"]], record_return=record_return)
        stages.append(item)
        return item

    def passed(stage: Record) -> bool:
        return stage["numerical_refusal"] is None and stage["certificate"]["passed"]

    for block in range(2):
        if ctx["movement"][block] <= 0:
            return stages, endpoints, "unresolved-attainable-gain-scale"
        problem = _problem(ctx, f"endpoint-{block}", block=block)
        item = execute(problem)
        if not passed(item):
            return stages, endpoints, item["numerical_refusal"] or "uncertified-endpoint"
        z = tuple(_fraction(v) for v in item["point"][:7])
        upper = _upper(ctx, z, block)
        gain = ctx["baseline_bounds"][block][0] - upper
        if gain <= 0:
            return stages, endpoints, "unresolved-attainable-gain"
        lower = max(Fraction(), ctx["baseline_bounds"][block][0] + problem["gain_scale"]
                    * _fraction(item["certificate"]["lower_bound_fraction"]))
        endpoints.append({"lower": lower, "upper": upper, "gain": gain})
    item = execute(_problem(ctx, "regret", endpoints=endpoints))
    if not passed(item):
        return stages, endpoints, item["numerical_refusal"] or "uncertified-regret"
    point = tuple(_fraction(v) for v in item["point"])
    tau = point[-1]
    targets = tuple(v["upper"] + tau * v["gain"] for v in endpoints)
    seed = point[:7] + (Fraction(),)
    for block, kind in ((0, "position-polish"), (1, "velocity-polish")):
        problem = _problem(ctx, kind, block=block, targets=targets)
        item = execute(problem)
        if not passed(item):
            return stages, endpoints, item["numerical_refusal"] or f"uncertified-{kind}"
        point = tuple(_fraction(v) for v in item["point"])
        targets = tuple(min(targets[b], _upper(ctx, point[:7], b)) for b in range(2))
        seed = point[:7] + (Fraction(),)
    return stages, endpoints, None


def _result(model: Record, baseline: Record, dom: n.Domain, radius: float, *,
            saved: list[Record] | None = None,
            record_return: Callable[[Record], None] | None = None) -> Record:
    from . import optimization as old

    ctx = _context(model, baseline, dom, radius)
    model_ready = model["admitted"] and all(v > 0 for v in ctx["core"]["caps"])
    represented = old._represented_scope(ctx["core"], dom)
    precondition = model_ready and represented
    classification = "numerical-error"
    if precondition:
        stages, endpoints, refusal = _run(ctx, saved=saved, record_return=record_return)
    else:
        stages, endpoints = [], []
        if not model_ready:
            refusal, classification = "unresolved-response-or-margin", "unreliable-linear-model"
        else:
            refusal, classification = "represented-radius-collapse", "restricted-subspace-refusal"
    if saved is not None:
        n.need(len(saved) == len(stages), "E47 conic stage count differs")
    z = tuple(float(_fraction(v)) for v in stages[-1]["point"][:7]) if stages else (0.0,) * 7
    initial = ctx["core"]["initial"]
    predictions = [n.norms(old._affine(ctx["core"][key], ctx["core"]["base"], z))
                   for key in ("fine", "coarse")]
    reductions = [n.delta(initial, row) for row in predictions]
    passes = [(predictions[0][b] <= 1.0 or reductions[0][b] > 5.0 * ctx["core"]["noise"][b])
              and (predictions[1][b] <= 1.0 or reductions[1][b] > 0.0) for b in range(2)]
    margins = [[ctx["core"]["caps"][b] - row[b] - float(ctx["envelope"][b])
                for b in range(2)] for row in predictions]
    uncertainty = {"method": "fixed-measured-box-column-empirical-envelope-v1",
        "formal_physical_bound": False, "column_envelope_gate_units": list(map(float, ctx["envelope"])),
        "open_block_margins_gate_units": margins, "passed": all(v >= 0 for row in margins for v in row)}
    exact = dom.feasible(z) and all(abs(v) <= float(w) for v, w in zip(z, ctx["widths"], strict=True))
    admitted = refusal is None and exact and all(passes) and uncertainty["passed"] and dom.controls(z) != dom.center
    if refusal is None and not admitted:
        if not uncertainty["passed"]:
            refusal, classification = "open-block-uncertainty-margin", "unreliable-linear-model"
        elif not exact:
            refusal, classification = "represented-domain-refused", "physical-inadmissibility"
        else:
            refusal = "no-robust-two-block-prediction"
            classification = "restricted-subspace-refusal" if ctx["core"]["scope"] is not None else "unsuitable-direction"
    ledger = [deepcopy(row) for stage in stages for row in stage["solver_returns"]]
    certificate = stages[-1]["certificate"] if stages else {
        "method": "exact-rational-lorentz-box-lower-bound-v1", "passed": False, "feasible": False}
    sensitivity = max(((v["upper"] - v["lower"]) / v["gain"] for v in endpoints), default=Fraction())
    compromise = None
    if len(stages) >= 3 and stages[2]["certificate"]["passed"]:
        tau = _fraction(stages[2]["point"][-1])
        lower = _fraction(stages[2]["certificate"]["lower_bound_fraction"])
        final_upper = max((_upper(ctx, tuple(map(Fraction, z)), b) - endpoints[b]["upper"])
                          / endpoints[b]["gain"] for b in range(2))
        compromise = {"tau_feasible_upper": tau, "tau_optimum_lower": lower,
            "derived_velocity_gain_floor": (1 - tau) * endpoints[1]["gain"],
            "final_regret_upper": final_upper,
            "selection_regret_loss_upper": max(Fraction(), final_upper - lower)}
    return {"objective_kind": RECIPE, "radius": radius, "offset_hex": n.words(z),
        "original_offset_hex": n.words(z), "response_scope": deepcopy(ctx["core"]["scope"]),
        "selection": {"stages": stages, "endpoints": _pack(endpoints),
            "baseline_norm_enclosures": _pack(ctx["baseline_bounds"]),
            "movement_bounds": _pack(ctx["movement"]), "empirical_box_envelope": _pack(ctx["envelope"]),
            "endpoint_regret_uncertainty_upper": _pack(sensitivity),
            "compromise": _pack(compromise),
            "tie_rule": "ordered-position-velocity-polish-first-certified-return-then-seed-v1",
            "pareto_claim": "certified-epsilon-affine-Pareto" if admitted else None},
        "solver_returns": ledger, "solver_status": ledger[-1]["status"] if ledger else -1,
        "solver_success": ledger[-1]["success"] if ledger else False,
        "solver_calls": sum(row["nfev"] for row in ledger),
        "solver_iterations": sum(row["nit"] for row in ledger),
        "numerical_refusal": refusal if classification == "numerical-error" else None,
        "certificate": deepcopy(certificate),
        "fine_norms": list(predictions[0]), "coarse_norms": list(predictions[1]),
        "fine_reductions": list(reductions[0]), "coarse_reductions": list(reductions[1]),
        "initial_norms": list(initial), "block_predictions_pass": passes,
        "domain_margins": dom.margins(z), "uncertainty_screen": uncertainty,
        "admitted": admitted, "action": "dispatch" if admitted else "stop", "reason": refusal,
        "classification": ("certified-scoped-affine-proposal" if ctx["core"]["scope"] is not None
                           else "certified-affine-proposal") if admitted else classification,
        "physical_validation": False}


def solve(model: Record, baseline: Record, dom: n.Domain, radius: float, *,
          record_return: Callable[[Record], None] | None = None) -> Record:
    """Select robust joint-open norm gains; retain every numerical stage return."""
    return _result(model, baseline, dom, radius, record_return=record_return)


def audit_prediction(model: Record, baseline: Record, rawproposal: Record, dom: n.Domain) -> Record:
    """Reconstruct endpoints, selection and exact certificates without SciPy."""
    n.need(rawproposal.get("objective_kind") == RECIPE, "E47 Pareto recipe differs")
    stages = rawproposal.get("selection", {}).get("stages")
    n.need(type(stages) is list, "E47 Pareto stage list differs")
    result = _result(model, baseline, dom, rawproposal["radius"], saved=stages)
    n.need(encode(result) == encode(rawproposal), "E47 Pareto selection replay differs")
    return result

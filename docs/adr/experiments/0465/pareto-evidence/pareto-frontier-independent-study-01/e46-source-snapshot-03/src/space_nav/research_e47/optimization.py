"""E47 convex affine proposals and exact-rational weak-duality witnesses.

Residuals retain E41 gate units (10 m and 1e-4 m/s); controls retain its
seven radian/second scales. No propagation is performed here. Cold replay
uses only the standard library, independently of SciPy's success flag.
"""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from fractions import Fraction
import math
from typing import Any

from ..research_e31.tnw_refusal_contract import encode
from ..research_e41 import numerics as n
from ..research_e41 import continuation_model as saved_model

Record = dict[str, Any]
Vector = tuple[float, ...]
RECIPE = "joint-closure-constrained-v1"
PARETO_RECIPE = "joint-open-attainable-gain-regret-v1"
# Relative accuracy of the dimensionless convex objective, not a physical gate.
GAP_TOLERANCE = 1e-7
# Solve strictly inside the separately audited caps; protects boundary rounding.
SOLVER_INTERIOR = 1e-12
CLOSED_SOLVER_INTERIOR = 1e-8
SOLVER_OBJECTIVE_SCALE = 1.0
SOLVER_FTOL = 1e-16


def _scope(model: Record, fine: n.Matrix, coarse: n.Matrix) -> Record | None:
    """Validate a computational extension without claiming absent derivatives."""
    if "scope" not in model:
        return None
    value = model["scope"]
    n.need(type(value) is dict and set(value) == {"kind", "axes", "unmeasured_columns", "radius_cap_normalized"}
           and value["kind"] == "coordinate" and value["unmeasured_columns"] == "undefined",
           "E47 coordinate response scope differs")
    axes = value["axes"]
    n.need(type(axes) is list and 0 < len(axes) < 7
           and all(type(axis) is int and 0 <= axis < 7 for axis in axes)
           and axes == sorted(set(axes)), "E47 validated response axes differ")
    n.need(model.get("physical_rank") is None, "E47 scoped response claims physical rank")
    cap = n._number(value["radius_cap_normalized"], "E47 measured scope radius cap")
    widths = n._vector(model.get("widths"), 2, "E47 scoped measured widths")
    n.need(widths[0] > widths[1] > 0.0 and cap == widths[1],
           "E47 scope radius cap differs from its measured fine width")
    n.need(all(row[j] == 0.0 for matrix in (fine, coarse) for row in matrix
               for j in range(7) if j not in axes),
           "E47 undefined response complement is not a zero computational extension")
    return deepcopy(value)


def _scope_point(problem: Record, z: Vector) -> None:
    """Require an exactly fixed undefined complement in original coordinates."""
    n.need(all(value == 0.0 for j, value in enumerate(z) if j not in problem["axes"]),
           "E47 offset leaves the validated coordinate scope")


def _represented_scope(problem: Record, dom: n.Domain) -> bool:
    """Check representability only for the coordinates this model permits."""
    if problem["scope"] is None:
        return n._distinct(dom, problem["radius"])
    for axis in problem["axes"]:
        width = n.D[axis] * problem["active_radius"]
        lo, hi = dom.center[axis] - width, dom.center[axis] + width
        if not (math.isfinite(lo) and math.isfinite(hi) and lo < dom.center[axis] < hi):
            return False
    return True


def _projection_kind(problem: Record) -> str:
    return ("componentwise-trust-box-before-certification-v1" if problem["scope"] is None
            else "coordinate-scope-trust-box-before-certification-v1")


def _problem(model: Record, baseline: Record, dom: n.Domain, radius: float) -> Record:
    fine, coarse, noise = n._model(model)
    scope = _scope(model, fine, coarse)
    axes = tuple(range(7)) if scope is None else tuple(scope["axes"])
    radius = n._number(radius, "E47 radius")
    n.need(radius > 0.0, "E47 radius must be positive")
    active_radius = radius if scope is None else min(radius, scope["radius_cap_normalized"])
    base = n.scaled(baseline)
    if scope is not None:
        n.need(n._vector(model.get("baseline_scaled"), 6, "E47 scoped baseline") == base,
               "E47 scoped response baseline differs")
    initial = n.norms(base)
    closed = n._closed_blocks(baseline)
    active = tuple(i for i in range(2) if not closed[i])
    scales = tuple(max(1.0, value) for value in initial)
    # The measured five-noise envelope is an empirical margin, not a bound on
    # unobserved curvature. Both response resolutions are constrained separately.
    caps = tuple(1.0 - 5.0 * noise[i] if closed[i] else max(
        1.0, initial[i] - max(5.0 * noise[i], 4096.0 * math.ulp(initial[i])))
        for i in range(2))
    # This stronger box implies the original global trust restriction; its
    # empirical local cap never rewrites the controller's measured radius.
    rows, limits = n._constraints(dom, active_radius)
    objective_matrix = tuple(tuple(v / scales[i // 3] for v in row)
                             for i, row in enumerate(fine) if i // 3 in active)
    objective_base = tuple(v / scales[i // 3] for i, v in enumerate(base)
                           if i // 3 in active)
    constraints = []
    for level, matrix in (("fine", fine), ("coarse", coarse)):
        for block in range(2):
            indices = range(3 * block, 3 * block + 3)
            constraints.append({"label": f"{level}-{block}", "block": block,
                "matrix": tuple(tuple(v / scales[block] for v in matrix[i]) for i in indices),
                "base": tuple(base[i] / scales[block] for i in indices),
                "cap": caps[block] / scales[block]})
    return {"base": base, "fine": fine, "coarse": coarse, "noise": noise,
            "initial": initial, "closed": closed, "scales": scales, "caps": caps,
            "radius": radius, "rows": rows, "limits": limits,
            "objective_matrix": objective_matrix, "objective_base": objective_base,
            "constraints": constraints,
            "scope": scope, "axes": axes, "active_radius": active_radius,
            "box_halfwidths": tuple(active_radius if j in axes else 0.0 for j in range(7)),
            "regime": "closed" if not active else "joint-open" if len(active) == 2
            else "position-open" if active == (0,) else "velocity-open"}


def _affine(matrix: tuple[Vector, ...], base: Vector, z: Vector) -> Vector:
    return tuple(b + n._dot(row, z) for b, row in zip(base, matrix, strict=True))


def _quadratic(matrix: tuple[Vector, ...], base: Vector, z: Vector) -> tuple[float, Vector]:
    values = _affine(matrix, base, z)
    return n._dot(values, values) / 2.0, tuple(math.fsum(
        row[j] * v for row, v in zip(matrix, values, strict=True)) for j in range(7))


def _values(problem: Record, z: Vector, *, interior: bool = False) -> tuple[float, Vector, Vector, tuple[Vector, ...]]:
    objective, gradient = _quadratic(problem["objective_matrix"], problem["objective_base"], z)
    values = [n._dot(row, z) - b for row, b in zip(problem["rows"], problem["limits"], strict=True)]
    gradients = list(problem["rows"])
    for constraint in problem["constraints"]:
        value, derivative = _quadratic(constraint["matrix"], constraint["base"], z)
        margin = CLOSED_SOLVER_INTERIOR if problem["closed"][constraint["block"]] else SOLVER_INTERIOR
        cap = constraint["cap"] - (margin if interior else 0.0)
        values.append(value - cap * cap / 2.0)
        gradients.append(derivative)
    return objective, gradient, tuple(values), tuple(gradients)


def _exact_certificate(problem: Record, z: Vector, multipliers: Vector) -> Record:
    """Bound suboptimality with exact rational convex supporting hyperplanes.

    For nonnegative lambda and g<=0, f* >= L(z) + min_box grad(L).(x-z).
    Every operand is the exact rational represented by its binary64 word.
    This needs neither an inverse Hessian nor a full-rank/unique active set.
    """
    q = tuple(map(Fraction, z))

    def quadratic(matrix: tuple[Vector, ...], base: Vector) -> tuple[Fraction, tuple[Fraction, ...]]:
        rows = tuple(tuple(map(Fraction, row)) for row in matrix)
        residual = tuple(Fraction(b) + sum((a * x for a, x in zip(row, q, strict=True)), Fraction())
                         for b, row in zip(base, rows, strict=True))
        value = sum((v * v for v in residual), Fraction()) / 2
        gradient = tuple(sum((row[j] * v for row, v in zip(rows, residual, strict=True)), Fraction())
                         for j in range(7))
        return value, gradient

    objective, gradient = quadratic(problem["objective_matrix"], problem["objective_base"])
    values = [sum((Fraction(a) * x for a, x in zip(row, q, strict=True)), Fraction()) - Fraction(b)
              for row, b in zip(problem["rows"], problem["limits"], strict=True)]
    derivatives = [tuple(map(Fraction, row)) for row in problem["rows"]]
    for constraint in problem["constraints"]:
        value, derivative = quadratic(constraint["matrix"], constraint["base"])
        values.append(value - Fraction(constraint["cap"]) ** 2 / 2)
        derivatives.append(derivative)
    n.need(len(multipliers) == len(values) and all(v >= 0.0 for v in multipliers),
           "E47 dual multipliers differ")
    dual = tuple(map(Fraction, multipliers))
    stationarity = tuple(gradient[j] + sum((v * row[j] for v, row in zip(dual, derivatives, strict=True)), Fraction())
                         for j in range(7))
    lagrangian = objective + sum((v * g for v, g in zip(dual, values, strict=True)), Fraction())
    halfwidths = tuple(map(Fraction, problem["box_halfwidths"]))
    lower = lagrangian - sum((radius * abs(v) + v * x
                             for radius, v, x in zip(halfwidths, stationarity, q, strict=True)), Fraction())
    gap = objective - lower
    box_violations = tuple(abs(x) - radius for x, radius in zip(q, halfwidths, strict=True))
    feasible = all(v <= 0 for v in (*values, *box_violations))
    tolerance = Fraction(GAP_TOLERANCE) * max(Fraction(1), abs(objective))
    result = {"method": "exact-rational-convex-box-lower-bound-v1", "feasible": feasible,
            "objective": float(objective), "lower_bound": float(lower), "gap": float(gap),
            "gap_fraction": [str(gap.numerator), str(gap.denominator)],
            "tolerance": float(tolerance), "stationarity_inf": float(max(map(abs, stationarity))),
            "primal_violation": float(max(Fraction(), *values, *box_violations)),
            "complementarity_inf": float(max((abs(v * g) for v, g in zip(dual, values, strict=True)), default=Fraction())),
            "passed": feasible and Fraction() <= gap <= tolerance}
    if problem["scope"] is not None:
        result |= {"method": "exact-rational-convex-scoped-box-lower-bound-v1",
            "response_scope": deepcopy(problem["scope"]),
            "box_halfwidths_hex": n.words(problem["box_halfwidths"]),
            "stationarity_inf": float(max(abs(stationarity[j]) for j in problem["axes"])),
            "full_gradient_stationarity_inf": float(max(map(abs, stationarity))),
            "full_seven_control_optimality_claim": False}
    return result


def _dual(problem: Record, z: Vector) -> tuple[Vector, list[Record]]:
    import numpy as np
    from scipy.optimize import linprog, nnls

    _, gradient, values, derivatives = _values(problem, z)
    # Inactive constraints have lambda=0. Normalize columns before NNLS so
    # velocity derivatives cannot swamp the active physical/trust-box rows.
    active = [i for i, value in enumerate(values) if value >= -1e-6]
    result = [0.0] * len(values)
    returns: list[Record] = []
    scales = [max(math.hypot(*derivatives[i]), math.ulp(1.0)) for i in active]
    if active:
        matrix = np.asarray([[derivatives[i][j] / scale for i, scale in zip(active, scales, strict=True)]
                             for j in range(7)])
        try:
            weights, residual = nnls(matrix, -np.asarray(gradient), maxiter=max(3 * len(active), 100))
        except RuntimeError as error:
            returns.append({"method": "active-nnls", "status": "numerical-refusal", "message": str(error)})
        else:
            for i, value, scale in zip(active, weights, scales, strict=True):
                result[i] = float(value / scale)
            returns.append({"method": "active-nnls", "status": "returned", "residual": float(residual),
                            "multipliers_hex": n.words(tuple(result))})
    candidate = tuple(result)
    if _exact_certificate(problem, z, candidate)["passed"]:
        return candidate, returns
    # Independently minimize the convex box-supported dual-gap expression.
    # In a stiff closed direction a very small multiplier on an inactive row
    # can prove a tight bound, although active-only KKT screening cannot.
    scales = [max(math.hypot(*row), math.ulp(1.0)) for row in derivatives]
    normalized = np.asarray([[v / scale for v in row]
                             for row, scale in zip(derivatives, scales, strict=True)])
    count = len(values)
    objective = np.asarray([n._dot(tuple(row), z) - g / scale
                            for row, g, scale in zip(normalized, values, scales, strict=True)]
                           + list(problem["box_halfwidths"]))
    inequalities = np.vstack((np.c_[normalized.T, -np.eye(7)],
                              np.c_[-normalized.T, -np.eye(7)]))
    answer = linprog(objective, A_ub=inequalities, b_ub=np.r_[-np.asarray(gradient), gradient],
                     bounds=[(0.0, None)] * (count + 7), method="highs",
                     options={"dual_feasibility_tolerance": 1e-10,
                              "primal_feasibility_tolerance": 1e-10,
                              "ipm_optimality_tolerance": 1e-12})
    returned = {"method": "convex-box-gap-linear-program", "status": int(answer.status),
                "success": bool(answer.success), "message": str(answer.message), "nit": int(answer.nit)}
    if answer.x is not None and len(answer.x) == count + 7 and all(math.isfinite(float(v)) for v in answer.x):
        proposed = tuple(max(0.0, float(value / scale))
                         for value, scale in zip(answer.x[:count], scales, strict=True))
        returned |= {"raw_x_hex": n.words(tuple(float(v) for v in answer.x)),
                     "multipliers_hex": n.words(proposed)}
        if _exact_certificate(problem, z, proposed)["gap"] < _exact_certificate(problem, z, candidate)["gap"]:
            candidate = proposed
    returns.append(returned)
    return candidate, returns


def _coordinates(problem: Record) -> tuple[tuple[Vector, ...], Record]:
    """Separate closed-block normal and null directions before SLSQP."""
    import numpy as np

    closed = [i for i, value in enumerate(problem["closed"]) if value]
    if problem["scope"] is not None:
        axes = problem["axes"]
        transform = [[0.0] * 7 for _ in range(7)]
        if len(closed) == 1:
            block = closed[0]
            matrix = np.asarray([[row[j] for j in axes]
                                 for row in problem["fine"][3 * block:3 * block + 3]])
            _, values, vt = np.linalg.svd(matrix, full_matrices=True)
            threshold = max(matrix.shape) * np.finfo(float).eps * max(1.0, float(values[0]))
            scales = [1.0 / max(1.0, float(value)) if value > threshold else problem["active_radius"]
                      for value in values] + [problem["active_radius"]] * (len(axes) - len(values))
            reduced = vt.T * np.asarray(scales)
            for i, axis in enumerate(axes):
                for j, coordinate in enumerate(axes):
                    transform[axis][coordinate] = float(reduced[i, j])
            diagnostics = {"kind": "scoped-closed-block-normal-null",
                "singular_values": [float(value) for value in values], "rank_threshold": threshold}
        else:
            for axis in axes:
                transform[axis][axis] = problem["active_radius"]
            diagnostics = {"kind": "scoped-trust-box-scaled"}
        return tuple(tuple(row) for row in transform), diagnostics | {
            "response_scope": deepcopy(problem["scope"])}
    if len(closed) == 1:
        block = closed[0]
        matrix = np.asarray(problem["fine"])[3 * block:3 * block + 3]
        _, values, vt = np.linalg.svd(matrix, full_matrices=True)
        threshold = max(matrix.shape) * np.finfo(float).eps * max(1.0, float(values[0]))
        scales = [1.0 / max(1.0, float(value)) if value > threshold else problem["radius"]
                  for value in values] + [problem["radius"]] * 4
        transform = vt.T * np.asarray(scales)
        return tuple(tuple(float(v) for v in row) for row in transform), {
            "kind": "closed-block-normal-null", "singular_values": [float(v) for v in values],
            "rank_threshold": threshold}
    return tuple(tuple(problem["radius"] if i == j else 0.0 for j in range(7)) for i in range(7)), {
        "kind": "trust-box-scaled"}


def _represented_box(z: Vector, radius: float, *, axes: tuple[int, ...] | None = None) -> Vector:
    """Project raw optimizer words onto the exact trust box before certification.

    Original words remain in the ledger. Every other constraint and the exact
    suboptimality bound are checked anew after projection; projection alone
    supplies no feasibility or optimality claim.
    """
    return tuple(max(-radius, min(radius, v)) if axes is None or j in axes else 0.0
                 for j, v in enumerate(z))


def _uncertainty_screen(model: Record, problem: Record, z: Vector, predicted: list[tuple[float, float]]) -> Record:
    """Screen closed-block forecasts against the retained derivative envelope.

    This empirical screen is not a physical error bound. Inactive branch
    dependencies are exact structural zeros; measured residual columns must
    never be zeroed merely because their position response looks small.
    """
    envelope = [0.0, 0.0]
    reference = model.get("reference")
    if reference is not None:
        n.need(type(reference) is dict and type(reference.get("column_uncertainty")) is dict,
               "E47 response uncertainty missing")
        uncertainties = reference["column_uncertainty"]
        for side, support in (("left", (0, 1, 2, 5)), ("right", (2, 3, 4, 5, 6))):
            columns = uncertainties[side]
            n.need(type(columns) is list and len(columns) == 7, "E47 uncertainty columns differ")
            for axis, column in enumerate(columns):
                if problem["scope"] is not None and axis not in problem["axes"]:
                    n.need(column == [None, None], "E47 undefined uncertainty complement differs")
                    continue
                values = n._vector(column, 2, "E47 column uncertainty")
                n.need(all(v >= 0 for v in values), "negative E47 column uncertainty")
                if axis in support:
                    for block in range(2):
                        envelope[block] += values[block] * abs(z[axis])
    n.need(all(map(math.isfinite, envelope)), "E47 prediction uncertainty overflows")
    margins = [[1.0 - value[i] - 5.0 * problem["noise"][i] - envelope[i]
                if problem["closed"][i] else None for i in range(2)] for value in predicted]
    return {"method": "structured-column-empirical-envelope-v1", "formal_physical_bound": False,
            "column_envelope_gate_units": envelope, "closed_block_margins_gate_units": margins,
            "passed": all(value is None or value >= 0.0 for row in margins for value in row)}


def _audit_ledger(problem: Record, raw: Record) -> None:
    transform = tuple(n.decode(row, 7) for row in raw["coordinate_transform_hex"])
    n.need(len(transform) == 7, "E47 coordinate transform size differs")
    if problem["scope"] is not None:
        n.need(all(value == 0.0 for i, row in enumerate(transform) for j, value in enumerate(row)
                   if i not in problem["axes"] or j not in problem["axes"]),
               "E47 coordinate transform leaves the validated scope")
        n.need(raw["conditioning"].get("response_scope") == problem["scope"],
               "E47 scoped conditioning differs")
    ledger = raw["solver_returns"]
    n.need(type(ledger) is list and all(type(row) is dict for row in ledger), "E47 solver ledger differs")
    traces = raw["numerical_trace"]
    n.need(type(traces) is list and len(traces) == len(ledger), "E47 numerical trace differs")
    previous = (0.0,) * 7
    old_f, _, old_g, _ = _values(problem, previous)
    batch = 64
    for i, returned in enumerate(ledger):
        n.need(set(returned) == {"coordinate_hex", "finite", "status", "success", "message", "nit",
                                 "nfev", "njev", "maxiter", "raw_fun_hex", "raw_jac_hex"}
               and type(returned["status"]) is int and type(returned["success"]) is bool
               and type(returned["maxiter"]) is int
               and returned["maxiter"] == batch
               and all(type(returned[key]) is int and returned[key] >= 0 for key in ("nit", "nfev", "njev")),
               "E47 raw solver field types differ")
        q = _raw_words(returned["coordinate_hex"])
        jacobian = _raw_words(returned["raw_jac_hex"])
        fun = _raw_words([returned["raw_fun_hex"]])[0]
        finite = len(q) == len(jacobian) == 7 and all(math.isfinite(v) for v in (*q, *jacobian, fun))
        n.need(type(returned["finite"]) is bool and returned["finite"] == finite,
               "E47 raw finite classification differs")
        trace = _numerical_trace(problem, transform, returned, previous, old_f, old_g)
        n.need(encode(trace) == encode(traces[i]), "E47 derived numerical trace differs")
        if trace["refusal"] is not None:
            n.need(i == len(ledger) - 1 and raw["numerical_refusal"] == trace["refusal"],
                   "E47 continued after numerical refusal")
            break
        z = n.decode(trace["offset_hex"], 7)
        _scope_point(problem, z)
        value, _, constraints, _ = _values(problem, z)
        continuation = returned["status"] == 9 and n._progress(previous, z,
            max(0.0, *old_g), max(0.0, *constraints), old_f, value)
        n.need(continuation == trace["continue"] and (continuation == (i < len(ledger) - 1)),
               "E47 numerical batch continuation differs")
        old_f, old_g, previous, batch = value, constraints, z, batch * 2
    n.need(raw["original_offset_hex"] == n.words(previous), "E47 last safe coordinates differ")
    _scope_point(problem, previous)
    for field, key in (("solver_calls", "nfev"), ("solver_iterations", "nit")):
        n.need(type(raw[field]) is int and raw[field] == sum(row[key] for row in ledger),
               "E47 solver accounting differs")


def _raw_words(value: object) -> Vector:
    """Decode canonical raw solver words while retaining nonfinite evidence."""
    n.need(type(value) is list and all(type(word) is str for word in value),
           "E47 invalid raw numerical words")
    try:
        numbers = tuple(float.fromhex(word) for word in value)
    except (ValueError, OverflowError) as error:
        raise ValueError("E47 invalid raw numerical word") from error
    n.need([number.hex() for number in numbers] == value, "E47 noncanonical raw numerical word")
    return numbers


def _numerical_trace(problem: Record, transform: tuple[Vector, ...], returned: Record,
                     previous: Vector, old_f: float, old_g: Vector) -> Record:
    """Derive arithmetic only after the raw return has been published."""
    if not returned["finite"]:
        return {"offset_hex": None, "continue": False,
                "refusal": "solver-nonfinite-or-malformed", "phase": "raw-number", "error": None}
    q = _raw_words(returned["coordinate_hex"])
    phase = "coordinate"
    try:
        z = tuple(n._dot(row, q) for row in transform)
        phase = "affine"
        value, _, constraints, _ = _values(problem, z)
        continuation = returned["status"] == 9 and n._progress(previous, z,
            max(0.0, *old_g), max(0.0, *constraints), old_f, value)
    except (ValueError, OverflowError) as error:
        # All input operands have already passed finite/type/domain checks.
        # Preserve an overflow in the derived workview, never replace the
        # original returned optimizer words with a fabricated finite point.
        return {"offset_hex": None, "continue": False,
                "refusal": f"solver-{phase}-overflow", "phase": phase, "error": str(error)}
    return {"offset_hex": n.words(z), "continue": continuation, "refusal": None,
            "phase": "complete", "error": None}


def _audit_dual(problem: Record, z: Vector, raw: Record) -> None:
    returns = raw["dual_returns"]
    n.need(type(returns) is list and all(type(row) is dict for row in returns),
           "E47 dual oracle ledger differs")
    count = len(problem["rows"]) + 4
    candidate = (0.0,) * count
    _, _, _, derivatives = _values(problem, z)
    scales = [max(math.hypot(*row), math.ulp(1.0)) for row in derivatives]
    for i, returned in enumerate(returns):
        n.need(returned["method"] in ("active-nnls", "convex-box-gap-linear-program"),
               "E47 dual oracle method differs")
        if returned["method"] == "convex-box-gap-linear-program":
            n.need(i == len(returns) - 1 and type(returned["status"]) is int
                   and type(returned["success"]) is bool
                   and type(returned["nit"]) is int and returned["nit"] >= 0,
                   "E47 dual linear-program status differs")
            if "raw_x_hex" in returned:
                point = n.decode(returned["raw_x_hex"], count + 7)
                n.need(n.words(tuple(max(0.0, value / scale)
                                     for value, scale in zip(point[:count], scales, strict=True)))
                       == returned["multipliers_hex"], "E47 dual coordinate mapping differs")
        else:
            n.need(i == 0 and returned["status"] in ("returned", "numerical-refusal"),
                   "E47 dual NNLS status differs")
            if returned["status"] == "returned":
                n._number(returned["residual"], "E47 NNLS residual", nonnegative=True)
        if "multipliers_hex" in returned:
            proposed = n.decode(returned["multipliers_hex"], count)
            n.need(all(v >= 0.0 for v in proposed), "negative E47 dual multiplier")
            if returned["method"] == "active-nnls" or _exact_certificate(problem, z, proposed)["gap"] < _exact_certificate(problem, z, candidate)["gap"]:
                candidate = proposed
    n.need(n.words(candidate) == raw["dual_multipliers_hex"], "E47 selected dual witness differs")


def audit_prediction(model: Record, baseline: Record, rawproposal: Record, dom: n.Domain) -> Record:
    """Recompute all affine gates and the dual bound without scientific imports."""
    if rawproposal.get("objective_kind") == PARETO_RECIPE:
        from . import pareto

        return pareto.audit_prediction(model, baseline, rawproposal, dom)
    n.need(rawproposal.get("objective_kind") == RECIPE, "E47 proposal recipe differs")
    raw = deepcopy(rawproposal)
    problem = _problem(model, baseline, dom, raw["radius"])
    n.need(raw["solver_objective_scale_hex"] == SOLVER_OBJECTIVE_SCALE.hex(),
           "E47 solver objective scale differs")
    n.need(raw["solver_ftol_hex"] == SOLVER_FTOL.hex()
           and raw["projection_kind"] == _projection_kind(problem),
           "E47 numerical recipe differs")
    for key in ("admitted", "action", "reason", "classification", "certificate", "fine_reductions",
                "coarse_reductions", "fine_norms", "coarse_norms", "initial_norms", "block_predictions_pass",
                "domain_margins", "uncertainty_screen"):
        raw.pop(key, None)
    expected_operands = {"regime": problem["regime"], "caps_gate_units": list(problem["caps"]),
                         "noise_gate_units": list(problem["noise"])}
    if problem["scope"] is not None:
        expected_operands |= {"response_scope": problem["scope"],
                              "box_halfwidths_hex": n.words(problem["box_halfwidths"])}
        n.need(raw.get("response_scope") == problem["scope"], "E47 proposal response scope differs")
    else:
        n.need("response_scope" not in raw, "E47 unexpected proposal response scope")
    n.need(encode(raw["constraint_operands"]) == encode(expected_operands), "E47 constraint operands differ")
    z = n.decode(raw["offset_hex"], 7)
    _scope_point(problem, z)
    multipliers = n.decode(raw["dual_multipliers_hex"], len(problem["rows"]) + 4)
    n.need(all(v >= 0.0 for v in multipliers), "E47 dual multipliers must be nonnegative")
    objective, gradient, values, derivatives = _values(problem, z)
    n.need(raw["arithmetic"] == {"objective_hex": objective.hex(), "gradient_hex": n.words(gradient),
           "constraints_hex": n.words(values), "constraint_gradients_hex": [n.words(row) for row in derivatives]},
           "E47 arithmetic receipt differs")
    _audit_ledger(problem, raw)
    _audit_dual(problem, z, raw)
    ledger = raw["solver_returns"]
    scope = "solver-point" if ledger and raw["numerical_refusal"] is None else "refused-receipt-safe-workview"
    n.need(raw["point_scope"] == scope, "E47 receipt point scope differs")
    n.need(type(raw["solver_status"]) is int and type(raw["solver_success"]) is bool,
           "E47 solver status types differ")
    if ledger:
        n.need(ledger[-1]["status"] == raw["solver_status"]
               and ledger[-1]["success"] is raw["solver_success"], "E47 solver final return differs")
        n.need(raw["numerical_refusal"] == raw["numerical_trace"][-1]["refusal"],
               "E47 numerical refusal differs")
    original = n.decode(raw["original_offset_hex"], 7)
    _scope_point(problem, original)
    n.need(n.words(_represented_box(original, problem["active_radius"], axes=problem["axes"]))
           == raw["offset_hex"], "E47 represented box repair differs")
    certificate = _exact_certificate(problem, z, multipliers)
    spectrum = saved_model._check_spectrum(problem["fine"], raw["conditioning"]["fine_response_svd"])
    expected_condition = spectrum[0] / spectrum[-1] if spectrum[-1] > 0.0 else None
    n.need(encode(raw["conditioning"]["fine_response_condition"]) == encode(expected_condition),
           "E47 condition report differs")
    predicted = [n.norms(_affine(problem[key], problem["base"], z)) for key in ("fine", "coarse")]
    uncertainty = _uncertainty_screen(model, problem, z, predicted)
    reductions = [n.delta(problem["initial"], value) for value in predicted]
    passes = [all(value[i] <= 1.0 for value in predicted) if problem["closed"][i] else
              (predicted[0][i] <= 1.0 or reductions[0][i] > 5.0 * problem["noise"][i])
              and (predicted[1][i] <= 1.0 or reductions[1][i] > 0.0) for i in range(2)]
    exact = dom.feasible(z) and all(abs(v) <= width
                                  for v, width in zip(z, problem["box_halfwidths"], strict=True))
    changing = dom.controls(z) != dom.center
    valid_model = model["admitted"] and all(v > 0 for v in problem["caps"])
    if not valid_model:
        admitted, classification, reason = False, "unreliable-linear-model", "unresolved-response-or-margin"
    elif not _represented_scope(problem, dom):
        admitted, classification, reason = False, ("physical-infeasibility" if problem["scope"] is None
            else "restricted-subspace-refusal"), "represented-radius-collapse"
    elif raw["numerical_refusal"] is not None:
        admitted, classification, reason = False, "numerical-error", raw["numerical_refusal"]
    elif not certificate["passed"] or any(value[i] > problem["caps"][i]
                                           for value in predicted for i in range(2)):
        admitted, classification, reason = False, "numerical-error", "uncertified-constrained-solution"
    elif not uncertainty["passed"]:
        admitted, classification, reason = False, "unreliable-linear-model", "closed-block-uncertainty-margin"
    elif not exact:
        admitted, classification, reason = False, "physical-infeasibility", "represented-domain-refused"
    elif not changing or not all(passes):
        admitted, classification, reason = False, ("unsuitable-direction" if problem["scope"] is None
            else "restricted-subspace-refusal"), "no-robust-two-block-prediction"
    else:
        admitted, classification, reason = True, ("certified-affine-proposal" if problem["scope"] is None
            else "certified-scoped-affine-proposal"), None
    return raw | {"admitted": admitted, "action": "dispatch" if admitted else "stop", "reason": reason,
        "classification": classification, "certificate": certificate,
        "uncertainty_screen": uncertainty,
        "fine_reductions": list(reductions[0]), "coarse_reductions": list(reductions[1]),
        "fine_norms": list(predicted[0]), "coarse_norms": list(predicted[1]),
        "initial_norms": list(problem["initial"]), "block_predictions_pass": passes,
        "domain_margins": dom.margins(z)}


def solve_legacy(model: Record, baseline: Record, dom: n.Domain, radius: float, *,
                 record_return: Callable[[Record], None] | None = None) -> Record:
    """Retain the original quadratic recipe for replay and closed-block solves."""
    import numpy as np
    from scipy.optimize import minimize

    problem = _problem(model, baseline, dom, radius)
    transform, conditioning = _coordinates(problem)
    witness = saved_model._spectrum(problem["fine"])
    spectrum = saved_model._check_spectrum(problem["fine"], witness)
    conditioning |= {"fine_response_svd": witness, "physical_rank": None,
                     "fine_response_condition": spectrum[0] / spectrum[-1] if spectrum[-1] > 0.0 else None}
    matrix = np.asarray(transform)

    def offset(q: Vector) -> Vector:
        values = tuple(float(v) for v in q)
        n._vector(values, 7, "E47 optimizer coordinates")
        return tuple(n._dot(row, values) for row in transform)

    def objective(q: Vector) -> float:
        return _values(problem, offset(q))[0] * SOLVER_OBJECTIVE_SCALE

    def gradient(q: Vector) -> Any:
        return (np.asarray(_values(problem, offset(q))[1]) @ matrix) * SOLVER_OBJECTIVE_SCALE

    def constraints(q: Vector) -> Any:
        return -np.asarray(_values(problem, offset(q), interior=True)[2])

    def jacobian(q: Vector) -> Any:
        return -np.asarray(_values(problem, offset(q), interior=True)[3]) @ matrix

    q = np.zeros(7)
    ledger: list[Record] = []
    traces: list[Record] = []
    batch = 64
    numerical_refusal = None
    if model["admitted"] and all(v > 0 for v in problem["caps"]) and _represented_scope(problem, dom):
        while True:
            before = offset(q)
            old_f, _, old_g, _ = _values(problem, before)
            result = minimize(objective, q, jac=gradient, method="SLSQP",
                constraints={"type": "ineq", "fun": constraints, "jac": jacobian},
                options={"ftol": SOLVER_FTOL, "maxiter": batch, "disp": False})
            raw_x = tuple(float(v) for v in result.x)
            raw_jacobian = tuple(float(v) for v in result.jac)
            raw_fun = float(result.fun)
            finite = len(raw_x) == len(raw_jacobian) == 7 and all(math.isfinite(v) for v in (*raw_x, *raw_jacobian, raw_fun))
            returned = {"coordinate_hex": [v.hex() for v in raw_x], "finite": finite,
                        "status": int(result.status), "success": bool(result.success),
                        "message": str(result.message), "nit": int(result.nit), "nfev": int(result.nfev),
                        "njev": int(result.njev), "maxiter": batch,
                        "raw_fun_hex": raw_fun.hex(), "raw_jac_hex": [v.hex() for v in raw_jacobian]}
            ledger.append(returned)
            if record_return is not None:
                record_return(deepcopy(returned))
            trace = _numerical_trace(problem, transform, returned, before, old_f, old_g)
            traces.append(trace)
            if trace["refusal"] is not None:
                numerical_refusal = trace["refusal"]
                break
            q = np.asarray(result.x)
            if not trace["continue"]:
                break
            batch *= 2
    original = offset(q)
    z = _represented_box(original, problem["active_radius"], axes=problem["axes"])
    if numerical_refusal is not None:
        dual, dual_returns = (0.0,) * (len(problem["rows"]) + 4), []
    else:
        dual, dual_returns = _dual(problem, z)
    objective_value, objective_gradient, values, derivatives = _values(problem, z)
    raw = {"objective_kind": RECIPE, "offset_hex": n.words(z), "original_offset_hex": n.words(original), "radius": radius,
           "solver_returns": ledger, "solver_status": ledger[-1]["status"] if ledger else -1,
           "solver_success": ledger[-1]["success"] if ledger else False,
           "numerical_trace": traces,
           "numerical_refusal": numerical_refusal,
           "point_scope": "solver-point" if ledger and numerical_refusal is None else "refused-receipt-safe-workview",
           "solver_calls": sum(row["nfev"] for row in ledger),
           "solver_iterations": sum(row["nit"] for row in ledger),
           "solver_objective_scale_hex": SOLVER_OBJECTIVE_SCALE.hex(),
           "solver_ftol_hex": SOLVER_FTOL.hex(),
           "projection_kind": _projection_kind(problem),
           "conditioning": conditioning, "coordinate_transform_hex": [n.words(row) for row in transform],
           "constraint_operands": {"regime": problem["regime"], "caps_gate_units": list(problem["caps"]),
                                   "noise_gate_units": list(problem["noise"])},
           "dual_multipliers_hex": n.words(dual),
           "dual_returns": dual_returns,
           "arithmetic": {"objective_hex": objective_value.hex(), "gradient_hex": n.words(objective_gradient),
                          "constraints_hex": n.words(values),
                          "constraint_gradients_hex": [n.words(row) for row in derivatives]}}
    if problem["scope"] is not None:
        raw["response_scope"] = deepcopy(problem["scope"])
        raw["constraint_operands"] |= {"response_scope": deepcopy(problem["scope"]),
                                       "box_halfwidths_hex": n.words(problem["box_halfwidths"])}
    return audit_prediction(model, baseline, raw, dom)


def solve(model: Record, baseline: Record, dom: n.Domain, radius: float, *,
          record_return: Callable[[Record], None] | None = None) -> Record:
    """Select attainable norm gains jointly, retaining the closed-block recipe."""
    problem = _problem(model, baseline, dom, radius)
    if problem["regime"] == "joint-open" and model["admitted"] and all(
            value > 0.0 for value in problem["caps"]) and _represented_scope(problem, dom):
        from . import pareto

        return pareto.solve(model, baseline, dom, radius, record_return=record_return)
    return solve_legacy(model, baseline, dom, radius, record_return=record_return)


def require_current_proposal(model: Record, baseline: Record, proposal: Record, dom: n.Domain) -> None:
    """Refuse historical joint-open selection at a new native dispatch boundary."""
    problem = _problem(model, baseline, dom, proposal["radius"])
    n.need(problem["regime"] != "joint-open" or proposal.get("objective_kind") == PARETO_RECIPE,
           "E47 joint-open execution requires the Pareto proposal recipe")

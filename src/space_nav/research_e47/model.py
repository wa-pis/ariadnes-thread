"""E47 endpoint-structured response learning, in gate units and SI controls.

The empirical envelope is a screening condition, not a physical error bound.
Its width is measured fine/coarse disagreement plus retained observation noise.
No accepted secant may consume more than that original envelope cumulatively.
Cold audit uses only the standard library and the frozen E46 SVD witnesses.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import math
from typing import Any

from ..research_e31.tnw_refusal_contract import encode
from ..research_e41 import continuation_model as legacy, numerics as n

Record = dict[str, Any]
SCHEMA = "ariadna-e47-structured-endpoint-model-v1"
SUPPORT = {"left": (0, 1, 2, 5), "right": (2, 3, 4, 5, 6)}
LEVELS = ("coarse", "fine")


def _digest(value: Record) -> str:
    return hashlib.sha256(encode(value)).hexdigest()


def _endpoint(row: Record, side: str) -> n.Vector:
    return n.decode(row[side + "_state_hex"], 7)[:6]


def _endpoint_delta(first: Record, second: Record, side: str) -> n.Vector:
    return tuple((a - b) / n.PROFILE_GATES[i // 3] for i, (a, b) in enumerate(
        zip(_endpoint(first, side), _endpoint(second, side), strict=True)))


def _roundoff(*values: float) -> float:
    """Arithmetic screening allowance, matching the existing SVD witness scale."""
    return 4096.0 * math.ulp(max(1.0, *(abs(value) for value in values)))


def _column(matrix: n.Matrix, axis: int, block: int) -> n.Vector:
    return tuple(matrix[i][axis] for i in range(3 * block, 3 * block + 3))


def _noise(old: Record) -> Record:
    anchor = old["inputs"]["profile_anchor"]
    row = old["inputs"]["baseline"]
    result: Record = {}
    for side in SUPPORT:
        state = _endpoint(row, side)
        result[side] = [max(old["noise"][block],
            n._number(anchor[side + "_profile_spread"][unit], unit, nonnegative=True)
            / n.PROFILE_GATES[block],
            math.hypot(*(2.0 * math.ulp(value) for value in state[3 * block:3 * block + 3]))
            / n.PROFILE_GATES[block])
            for block, unit in enumerate(("position_m", "speed_m_s"))]
    return result


def _reference(old: Record) -> Record:
    rows, widths = old["inputs"]["rows"], old["widths"]
    endpoints: Record = {}
    uncertainty: Record = {}
    noise = _noise(old)
    unsupported: list[Record] = []
    for side, support in SUPPORT.items():
        measured: Record = {}
        for level, key in enumerate(LEVELS):
            columns = [_endpoint_delta(rows[1 + 4 * axis + 2 * level],
                rows[2 + 4 * axis + 2 * level], side) for axis in range(7)]
            measured[key] = tuple(tuple(columns[j][i] / (2.0 * widths[level])
                for j in range(7)) for i in range(6))
        bounds = []
        for axis in range(7):
            blocks = []
            for block in range(2):
                fine = _column(measured["fine"], axis, block)
                coarse = _column(measured["coarse"], axis, block)
                observation_bound = (math.sqrt(2.0) * noise[side][block] / widths[1]
                                     + _roundoff(*fine, *coarse))
                bound = math.hypot(*n.delta(fine, coarse)) + observation_bound
                blocks.append(bound)
                if (axis not in support
                        and max(math.hypot(*fine), math.hypot(*coarse)) > observation_bound):
                    unsupported.append({"side": side, "axis": axis, "block": block,
                                        "bound": observation_bound})
            bounds.append(blocks)
        # Numerical noise in physically absent dependencies is retained above,
        # rather than learned as a physical derivative.
        endpoints[side] = {key: [[value if j in support else 0.0
            for j, value in enumerate(row)] for row in measured[key]] for key in LEVELS}
        uncertainty[side] = bounds
    return {"endpoints": endpoints, "column_uncertainty": uncertainty,
            "endpoint_noise": noise, "structural_failures": unsupported,
            "observed_sha256": _digest(old), "widths": list(widths)}


def _validation(axes: list[int], reasons: list[str], widths: list[float]) -> Record:
    selected = sorted(set(axes))
    unresolved = "unresolved-represented-secant" in reasons
    kind = ("represented-secant-check" if unresolved else "full-stencil" if len(selected) == 7
            else "targeted-column-stencil")
    return {"required": bool(reasons), "kind": kind, "axes": selected, "widths": list(widths),
            "new_observations": 0 if unresolved else 4 * len(selected), "reuse_accepted_center": True,
            "reasons": list(reasons), "automatic_dispatch": False,
            "full_refresh_justification": "all seven columns unresolved"
            if kind == "full-stencil" else None}


def _spectral(matrices: Record, noise: list[float], widths: list[float], floor: float,
              witnesses: Record | None) -> Record:
    fine, coarse = (legacy._matrix(matrices[key]) for key in ("fine", "coarse"))
    difference = tuple(n.delta(a, b) for a, b in zip(fine, coarse, strict=True))
    values = {"fine": fine, "coarse": coarse, "difference": difference}
    saved = ({key: legacy._spectrum(matrix) for key, matrix in values.items()}
             if witnesses is None else deepcopy(witnesses))
    n.need(set(saved) == set(values), "E47 spectral fields differ")
    spectra = {key: legacy._check_spectrum(matrix, saved[key]) for key, matrix in values.items()}
    resolution = max(floor, spectra["difference"][0] + math.sqrt(14.0) * max(noise) / widths[1])
    rank = sum(value > resolution for value in spectra["fine"])
    return {"spectra": saved, "surrogate_rank": rank,
            "surrogate_condition": spectra["fine"][0] / spectra["fine"][rank - 1] if rank else None,
            "surrogate_resolution_floor": resolution, "physical_rank": None}


def _build_observed(inputs: Record) -> Record:
    old = legacy.audit(inputs["legacy_observed"])
    n.need(old["kind"] == "observed", "E47 requires a complete observed model")
    reference = _reference(old)
    failures = reference["structural_failures"]
    axes = [row["axis"] for row in failures]
    reasons = ["measured-absent-dependency"] if failures else []
    return {key: deepcopy(old[key]) for key in (
        "fine", "coarse", "noise", "widths", "spectra", "surrogate_rank",
        "surrogate_condition", "surrogate_resolution_floor", "baseline_scaled")} | {
        "schema": SCHEMA, "kind": "observed", "inputs": deepcopy(inputs),
        "reference": reference, "endpoint_response": deepcopy(reference["endpoints"]),
        "admitted": old["admitted"] and not failures, "physical_rank": None,
        "observed_current_response": True, "validation_required": bool(failures),
        "validation_plan": _validation(axes, reasons, old["widths"]),
        "diagnostics": {"reasons": reasons, "structural_failures": failures},
        "provenance": {"observed_sha256": reference["observed_sha256"]}}


def from_legacy(model: Record) -> Record:
    """Convert an authenticated complete E46 observed stencil, never its surrogate."""
    return _build_observed({"kind": "observed", "legacy_observed": deepcopy(model)})


def compare_with_observed(candidate: Record, observed_model: Record) -> Record:
    """Screen a saved response against independently observed endpoint columns.

    This reports model disagreement only; it does not infer physical progress
    or transfer a measurement to another control center.
    """
    audit(observed_model)
    n.need(observed_model["kind"] == "observed", "E47 comparison requires observed columns")
    if candidate.get("schema") == legacy.SCHEMA:
        legacy.audit(candidate)
    else:
        audit(candidate)
    n.need(candidate["baseline_scaled"] == observed_model["baseline_scaled"],
           "E47 observed comparison center differs")
    metrics: list[Record] = []
    axes: list[int] = []
    for key in LEVELS:
        actual = legacy._matrix(observed_model[key])
        predicted = legacy._matrix(candidate[key])
        for axis in range(7):
            for block in range(2):
                measured = _column(actual, axis, block)
                claimed = _column(predicted, axis, block)
                norm = math.hypot(*measured)
                error = math.hypot(*n.delta(claimed, measured))
                bound = math.fsum(observed_model["reference"]["column_uncertainty"][side][axis][block]
                                  for side in SUPPORT) + _roundoff(*measured, *claimed)
                if error > bound:
                    axes.append(axis)
                metrics.append({"level": key, "axis": axis, "block": block,
                    "error_gate_units": error, "measured_norm_gate_units": norm,
                    "relative_error": error / norm if norm > 0.0 else None,
                    "empirical_envelope_gate_units": bound, "within_envelope": error <= bound})
    return {"candidate_sha256": _digest(candidate), "observed_sha256": _digest(observed_model),
            "metrics": metrics, "suspect_axes": sorted(set(axes)),
            "all_columns_within_envelope": not axes, "physical_prediction_proven": False}


def observed(profile_anchor: Record, rows: list[Record], widths: object, *, provenance: Record,
             spectra: Record | None = None, noise_floor: object = (0.0, 0.0)) -> Record:
    """Build an endpoint-structured model from all 29 real signed observations."""
    return from_legacy(legacy.observed(profile_anchor, rows, widths, provenance=provenance,
                                    spectra=spectra, noise_floor=noise_floor))


def _build_update(inputs: Record, spectra: Record | None = None) -> Record:
    reference = inputs["reference"]
    noise = list(n._vector(inputs["noise"], 2, "E47 retained noise"))
    n.need(all(value >= 0.0 for value in noise), "E47 negative noise")
    resolution = legacy.secant_resolution(inputs["previous_hex"], inputs["current_hex"])
    s = tuple(resolution["offset"])
    reasons: list[str] = []
    axes: list[int] = []
    if not resolution["resolved"]:
        reasons.append("unresolved-represented-secant")
        axes.extend(j for j, value in enumerate(s) if value != 0.0)
    response: Record = {}
    diagnostics: Record = {"secant": resolution, "endpoint": {}}
    for side, support in SUPPORT.items():
        displacement = tuple(value if j in support else 0.0 for j, value in enumerate(s))
        denominator = n._dot(displacement, displacement)
        y = _endpoint_delta(inputs["actual"], inputs["previous"], side)
        response[side] = {}
        diagnostics["endpoint"][side] = {}
        for key in LEVELS:
            prior = legacy._matrix(inputs["prior_endpoints"][side][key])
            anchor = legacy._matrix(reference["endpoints"][side][key])
            defect = n.delta(y, tuple(n._dot(row, displacement) for row in prior))
            candidate = tuple(tuple(value + defect[i] * displacement[j] / denominator
                if resolution["resolved"] and denominator > 0.0 else value
                for j, value in enumerate(row))
                for i, row in enumerate(prior))
            legacy._matrix(candidate)
            response[side][key] = [list(row) for row in candidate]
            defects: list[float] = []
            bounds: list[float] = []
            changes: list[list[float]] = []
            for block in range(2):
                defect_norm = math.hypot(*defect[3 * block:3 * block + 3])
                bound = (2.0 * reference["endpoint_noise"][side][block]
                    + math.fsum(reference["column_uncertainty"][side][j][block]
                                * abs(s[j]) for j in support)
                    + _roundoff(*y, *(n._dot(row, displacement) for row in prior)))
                defects.append(defect_norm)
                bounds.append(bound)
                if defect_norm > bound:
                    reasons.append("endpoint-secant-outside-measured-envelope")
                    axes.extend(j for j in support if s[j] != 0.0)
                if denominator == 0.0 and defect_norm > bound:
                    reasons.append("inactive-endpoint-changed")
                    axes.extend(support)
            for axis in range(7):
                axis_changes = []
                for block in range(2):
                    change = math.hypot(*n.delta(_column(candidate, axis, block),
                                                _column(anchor, axis, block)))
                    limit = reference["column_uncertainty"][side][axis][block]
                    axis_changes.append(change)
                    if change > limit:
                        reasons.append("cumulative-column-drift")
                        axes.append(axis)
                changes.append(axis_changes)
            diagnostics["endpoint"][side][key] = {"defect_norms": defects,
                "defect_bounds": bounds, "column_changes_from_observed": changes,
                "supported_denominator": denominator}
    reasons = sorted(set(reasons))
    matrices = {key: [list(n.delta(left, right)) for left, right in zip(
        response["left"][key], response["right"][key], strict=True)] for key in LEVELS}
    spectral = _spectral(matrices, noise, reference["widths"], inputs["resolution_floor"], spectra)
    if spectral["surrogate_rank"] != 6:
        reasons.append("unresolved-structured-response")
        if not axes:
            axes.extend(range(7))
    # A failed candidate is retained for diagnosis but cannot be dispatched.
    return matrices | spectral | {"schema": SCHEMA, "kind": "surrogate",
        "inputs": deepcopy(inputs), "reference": deepcopy(reference),
        "endpoint_response": response, "noise": noise, "widths": list(reference["widths"]),
        "admitted": not reasons, "observed_current_response": False,
        "baseline_scaled": list(n.scaled(inputs["actual"])),
        "validation_required": bool(reasons),
        "validation_plan": _validation(axes, reasons, reference["widths"]),
        "diagnostics": diagnostics | {"reasons": reasons},
        "provenance": {"parent_sha256": inputs["parent_sha256"],
                       "observed_sha256": reference["observed_sha256"]}}


def accepted_update(model: Record, previous: Record, actual: Record,
                    previous_hex: list[str], current_hex: list[str], profile_anchor: Record,
                    *, spectra: Record | None = None) -> Record:
    """Screen an accepted H-to-H secant; rejected learning requires targeted checks."""
    audit(model)
    n.need(model["admitted"], "E47 cannot learn from an unvalidated response")
    n.need(list(n.scaled(previous)) == model["baseline_scaled"], "E47 secant baseline differs")
    n.need(actual.get("status") == "complete" and actual.get("eligible") is True,
           "E47 secant observation is not complete and eligible")
    physical_noise = n._noise(profile_anchor, actual)
    if model.get("scope") is not None:
        return _build_scoped_invalidated({"kind": "coordinate-invalidated",
            "prior_model": deepcopy(model), "previous": legacy._row(previous),
            "actual": legacy._row(actual), "previous_hex": list(previous_hex),
            "current_hex": list(current_hex),
            "noise": [max(a, b) for a, b in zip(model["noise"], physical_noise, strict=True)]})
    return _build_update({"kind": "surrogate", "reference": deepcopy(model["reference"]),
        "prior_endpoints": deepcopy(model["endpoint_response"]),
        "noise": [max(a, b) for a, b in zip(model["noise"], physical_noise, strict=True)],
        "resolution_floor": model["surrogate_resolution_floor"],
        "previous": legacy._row(previous), "actual": legacy._row(actual),
        "previous_hex": list(previous_hex), "current_hex": list(current_hex),
        "parent_sha256": _digest(model)}, spectra)


def propose_update(model: Record, previous: Record, actual: Record,
                   previous_hex: list[str], current_hex: list[str], profile_anchor: Record) -> Record:
    """Return a screened model and its explicit cheapest unresolved-column plan."""
    updated = accepted_update(model, previous, actual, previous_hex, current_hex, profile_anchor)
    return {"accepted": updated["admitted"], "model": updated,
            "diagnostics": updated["diagnostics"], "validation_plan": updated["validation_plan"]}


def audit(model: Record) -> Record:
    """Reconstruct all structured updates and SVD witnesses without native imports."""
    n.need(model.get("schema") == SCHEMA, "E47 model schema differs")
    inputs = model["inputs"]
    n.need(inputs.get("kind") in ("observed", "surrogate", "coordinate-observed",
        "coordinate-invalidated"), "E47 model kind differs")
    if inputs["kind"] == "coordinate-observed":
        rebuilt = _build_scoped(inputs, model["spectra"])
    elif inputs["kind"] == "coordinate-invalidated":
        rebuilt = _build_scoped_invalidated(inputs)
    else:
        rebuilt = (_build_observed(inputs) if inputs["kind"] == "observed"
                   else _build_update(inputs, model["spectra"]))
    n.need(encode(rebuilt) == encode(model), "E47 model differs from saved operands")
    return rebuilt


def _scope(axes: object) -> Record:
    n.need(type(axes) in (list, tuple) and len(axes) > 0
           and all(type(axis) is int and 0 <= axis < 7 for axis in axes)
           and list(axes) == sorted(set(axes)), "E47 coordinate scope differs")
    return {"kind": "coordinate", "axes": list(axes), "unmeasured_columns": "undefined"}


def _build_scoped(inputs: Record, spectra: Record | None = None) -> Record:
    scope = _scope(inputs["axes"])
    axes, rows = scope["axes"], inputs["rows"]
    n.need(len(axes) < 7 and type(rows) is list and len(rows) == 1 + 4 * len(axes),
           "E47 scoped response incomplete")
    n.decode(inputs["center_hex"], 7)
    widths = list(n._vector(inputs["widths"], 2, "E47 scoped widths"))
    n.need(0.0 < widths[1] < widths[0] and widths[0] == 2.0 * widths[1],
           "E47 scoped widths differ")
    scope["radius_cap_normalized"] = widths[1]
    represented = inputs["represented_offsets"]
    n.need(type(represented) is list and len(represented) == len(rows),
           "E47 scoped represented offsets differ")
    offsets = [n._vector(value, 7, "E47 scoped represented offset") for value in represented]
    n.need(offsets[0] == (0.0,) * 7, "E47 scoped baseline offset differs")
    for k, axis in enumerate(axes):
        for level in range(2):
            plus, minus = offsets[1 + 4*k + 2*level:3 + 4*k + 2*level]
            for sign, offset in zip((1.0, -1.0), (plus, minus), strict=True):
                nominal = tuple(sign * widths[level] if j == axis else 0.0 for j in range(7))
                raw = n.words(n.Probe("scoped-input", nominal).controls(inputs["center_hex"]))
                expected = legacy.secant_resolution(inputs["center_hex"], raw)
                n.need(expected["resolved"] and list(offset) == expected["offset"],
                       "E47 scoped represented point differs from commanded width")
            n.need(plus[axis] > 0.0 > minus[axis]
                   and all(value == 0.0 for offset in (plus, minus)
                           for j, value in enumerate(offset) if j != axis),
                   "E47 scoped signed points leave coordinate scope")
    noise = [max(a, b) for a, b in zip(n._noise(inputs["profile_anchor"], rows[0]),
        n._vector(inputs["noise_floor"], 2, "E47 scoped noise floor"), strict=True)]
    n.need(all(value >= 0.0 for value in noise), "E47 scoped noise is negative")
    endpoint_noise = _noise({"inputs": {"profile_anchor": inputs["profile_anchor"],
        "baseline": rows[0]}, "noise": noise})
    response: Record = {}
    uncertainty: Record = {}
    failures: list[Record] = []
    fixed_failures: list[Record] = []
    fixed_screen: Record = {}
    even_response: Record = {}
    for side, support in SUPPORT.items():
        fixed_screen[side] = {"applies": not any(axis in support for axis in axes), "comparisons": []}
        even_response[side] = {}
        if fixed_screen[side]["applies"]:
            baseline = _endpoint(rows[0], side)
            for row_index, row in enumerate(rows[1:], 1):
                endpoint = _endpoint(row, side)
                difference = _endpoint_delta(row, rows[0], side)
                for block in range(2):
                    indices = range(3 * block, 3 * block + 3)
                    error = math.hypot(*(difference[i] for i in indices))
                    allowance = (2.0 * endpoint_noise[side][block]
                        + _roundoff(*(value / n.PROFILE_GATES[block] for i in indices
                                      for value in (baseline[i], endpoint[i]))))
                    comparison = {"row": row_index, "block": block, "error": error,
                                  "empirical_allowance": allowance, "passed": error <= allowance}
                    fixed_screen[side]["comparisons"].append(comparison)
                    if error > allowance:
                        fixed_failures.append({"side": side, **comparison})
        for k, axis in enumerate(axes):
            even_response[side][str(axis)] = {}
            for level, key in enumerate(LEVELS):
                plus = 1 + 4*k + 2*level
                first, second, center = (_endpoint(rows[index], side)
                    for index in (plus, plus + 1, 0))
                even = tuple(math.fsum((a / 2.0, b / 2.0, -c)) / n.PROFILE_GATES[i // 3]
                    for i, (a, b, c) in enumerate(zip(first, second, center, strict=True)))
                even_response[side][str(axis)][key] = {"signed_gate_units_hex": n.words(even),
                    "norms_gate_units": list(n.norms(even))}
        response[side] = {}
        measured: Record = {}
        for level, key in enumerate(LEVELS):
            matrix = [[0.0] * 7 for _ in range(6)]
            for k, axis in enumerate(axes):
                plus = 1 + 4*k + 2*level
                span = offsets[plus][axis] - offsets[plus + 1][axis]
                column = _endpoint_delta(rows[plus], rows[plus + 1], side)
                for i, value in enumerate(column):
                    matrix[i][axis] = value / span
            measured[key] = matrix
            response[side][key] = [[value if axis in support else 0.0
                for axis, value in enumerate(row)] for row in matrix]
        bounds: list[list[float | None]] = [[None, None] for _ in range(7)]
        for k, axis in enumerate(axes):
            half_span = (offsets[3 + 4*k][axis] - offsets[4 + 4*k][axis]) / 2.0
            for block in range(2):
                fine = _column(measured["fine"], axis, block)
                coarse = _column(measured["coarse"], axis, block)
                observation = (math.sqrt(2.0) * endpoint_noise[side][block] / half_span
                               + _roundoff(*fine, *coarse))
                bounds[axis][block] = math.hypot(*n.delta(fine, coarse)) + observation
                if axis not in support and max(math.hypot(*fine), math.hypot(*coarse)) > observation:
                    failures.append({"side": side, "axis": axis, "block": block,
                                     "bound": observation})
        uncertainty[side] = bounds
    matrices = {key: [list(n.delta(left, right)) for left, right in zip(
        response["left"][key], response["right"][key], strict=True)] for key in LEVELS}
    spectral = _spectral(matrices, noise, widths, 0.0, spectra)
    reasons = ["measured-absent-dependency"] if failures else []
    if fixed_failures:
        reasons.append("fixed-endpoint-baseline-disagreement")
    reference = {"endpoints": deepcopy(response), "column_uncertainty": uncertainty,
        "endpoint_noise": endpoint_noise, "structural_failures": failures,
        "observed_sha256": _digest(inputs), "widths": widths, "scope": scope}
    return matrices | spectral | {"schema": SCHEMA, "kind": "coordinate-observed",
        "scope": scope, "inputs": deepcopy(inputs), "reference": reference,
        "endpoint_response": response, "noise": noise, "widths": widths,
        "admitted": not reasons, "physical_rank": None,
        "observed_current_response": True, "validation_required": bool(reasons),
        "validation_plan": _validation(axes, reasons, widths),
        "baseline_scaled": list(n.scaled(rows[0])),
        "diagnostics": {"reasons": reasons, "structural_failures": failures,
            "fixed_endpoint_baseline_screen": fixed_screen,
            "fixed_endpoint_failures": fixed_failures, "even_response": even_response,
            "even_response_is_not_a_curvature_bound": True,
            "inactive_matrix_entries_are_computational_placeholders": True,
            "surrogate_rank_applies_only_to_measured_scope": True},
        "provenance": deepcopy(inputs["provenance"])}


def scoped_observed(profile_anchor: Record, rows: list[Record], widths: object, *,
                    axes: object, center_hex: list[str], represented_offsets: list[list[float]],
                    provenance: Record, spectra: Record | None = None,
                    noise_floor: object = (0.0, 0.0)) -> Record:
    """Measure declared coordinate columns; every complement column is undefined.

    The six-by-seven arrays are a computational zero extension inside the
    declared subspace. Those zeros claim no derivative outside that subspace.
    """
    n.need(all(row.get("status") == "complete" for row in rows),
           "E47 scoped native observations incomplete")
    return _build_scoped({"kind": "coordinate-observed", "axes": list(_scope(axes)["axes"]),
        "center_hex": list(center_hex), "rows": [legacy._row(row) for row in rows],
        "widths": list(n._vector(widths, 2, "E47 scoped widths")),
        "represented_offsets": deepcopy(represented_offsets),
        "profile_anchor": legacy._anchor(profile_anchor), "noise_floor": list(noise_floor),
        "provenance": deepcopy(provenance)}, spectra)


def _build_scoped_invalidated(inputs: Record) -> Record:
    prior = audit(inputs["prior_model"])
    n.need(prior["admitted"] and prior.get("scope") is not None,
           "E47 invalidated response lacks admitted coordinate parent")
    n.need(list(n.scaled(inputs["previous"])) == prior["baseline_scaled"],
           "E47 scoped secant baseline differs")
    n.need(inputs["previous_hex"] == prior["inputs"]["center_hex"],
           "E47 scoped previous control center differs")
    movement = legacy.secant_resolution(inputs["previous_hex"], inputs["current_hex"])
    axes = prior["scope"]["axes"]
    n.need(all(value == 0.0 for j, value in enumerate(movement["offset"]) if j not in axes),
           "E47 accepted step leaves measured coordinate scope")
    noise = list(n._vector(inputs["noise"], 2, "E47 scoped retained noise"))
    n.need(all(value >= floor for value, floor in zip(noise, prior["noise"], strict=True)),
           "E47 scoped uncertainty decreased")
    result = deepcopy(prior)
    result.update({"kind": "coordinate-invalidated", "inputs": deepcopy(inputs),
        "admitted": False, "observed_current_response": False, "validation_required": True,
        "baseline_scaled": list(n.scaled(inputs["actual"])), "noise": noise,
        "validation_plan": _validation(axes, ["measured-scope-center-changed"], prior["widths"]),
        "diagnostics": {"reasons": ["measured-scope-center-changed"],
                        "accepted_secant": movement, "no_column_update_admitted": True},
        "provenance": {"parent_sha256": _digest(prior)}})
    return result

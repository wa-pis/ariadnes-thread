"""Saved-data E46 predictors; gate-normalized SI residuals and control offsets.

SVD construction is lazy. Cold replay authenticates its small orthogonal
factorization with standard-library arithmetic and never imports an optimizer.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import math
from pathlib import Path
from typing import Any

from . import numerics as n
from ..research_e31.tnw_refusal_contract import encode
from ..research_e37.inputs import read

Record = dict[str, Any]
SCHEMA = "ariadna-e46-continuation-model-v1"
RETENTION = "docs/adr/experiments/0445/retention.json"
RETENTION_SHA256 = "1258c686886de592781d6fc4621d06cf9dd255b07bc9616983b7521b62736c86"


def _matrix(value: object) -> tuple[tuple[float, ...], ...]:
    n.need(type(value) in (list, tuple) and len(value) == 6, "invalid continuation matrix")
    return tuple(n._vector(row, 7, "continuation matrix row") for row in value)


def _dot(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    return math.fsum(x*y for x, y in zip(a, b, strict=True))


def _spectrum(matrix: tuple[tuple[float, ...], ...]) -> Record:
    import numpy as np

    u, values, vt = np.linalg.svd(np.asarray(matrix), full_matrices=False)
    return {"u": u.tolist(), "values": values.tolist(), "vt": vt.tolist()}


def _check_spectrum(matrix: tuple[tuple[float, ...], ...], raw: Record) -> tuple[float, ...]:
    """Verify a saved SVD witness, not a claimed physical response rank."""
    n.need(type(raw) is dict and set(raw) == {"u", "values", "vt"}, "SVD witness fields differ")
    values = n._vector(raw["values"], 6, "surrogate singular values")
    n.need(all(v >= 0.0 for v in values) and tuple(sorted(values, reverse=True)) == values,
           "invalid surrogate singular values")
    n.need(type(raw["u"]) is list and len(raw["u"]) == 6, "invalid surrogate left vectors")
    u = tuple(n._vector(row, 6, "surrogate left vector") for row in raw["u"])
    vt = _matrix(raw["vt"])
    # This is an arithmetic witness tolerance, not a physical or research gate.
    tolerance = 4096.0*math.ulp(1.0)
    for rows in (tuple(zip(*u, strict=True)), vt):
        n.need(all(abs(_dot(tuple(a), tuple(b)) - float(i == j)) <= tolerance
                   for i, a in enumerate(rows) for j, b in enumerate(rows)),
               "surrogate SVD vectors are not orthonormal")
    scale = max(1.0, *(abs(v) for row in matrix for v in row))
    n.need(all(abs(matrix[i][j]/scale-math.fsum(
        u[i][k]*(values[k]/scale)*vt[k][j] for k in range(6))) <= tolerance
        for i in range(6) for j in range(7)), "surrogate SVD does not reconstruct matrix")
    return values


def _row(row: Record) -> Record:
    n.scaled(row)
    return deepcopy({key: row[key] for key in ("residual", "left_state_hex", "right_state_hex")})


def _anchor(anchor: Record) -> Record:
    return {"states": {"T2": _row(anchor["states"]["T2"])},
            **{key: deepcopy(anchor[key]) for key in ("left_profile_spread", "right_profile_spread")}}


def secant_resolution(previous_hex: list[str], current_hex: list[str]) -> Record:
    """Describe represented normalized displacement, without inventing a derivative.

    An unresolved finite displacement requests observation refresh. Invalid
    words, nonfinite arithmetic and other model faults remain hard errors.
    """
    previous, current = n.decode(previous_hex, 7), n.decode(current_hex, 7)
    offset = tuple((b-a)/d for a, b, d in zip(previous, current, n.D, strict=True))
    n.need(all(map(math.isfinite, offset)), "nonfinite continuation secant displacement")
    denominator = _dot(offset, offset)
    n.need(math.isfinite(denominator), "continuation secant denominator overflows")
    resolution = math.hypot(*(max(math.ulp(a), math.ulp(b))/d
                              for a, b, d in zip(previous, current, n.D, strict=True)))
    return {"offset": list(offset), "denominator": denominator, "center_resolution": resolution,
            "resolved": denominator > 0.0 and math.sqrt(denominator) > 8.0*resolution}


def _build(inputs: Record, spectra: Record | None = None) -> Record:
    kind = inputs["kind"]
    anchor, baseline = inputs["profile_anchor"], inputs["baseline"]
    physical_noise = n._noise(anchor, baseline)
    previous_noise = n._vector(inputs["prior_noise"], 2, "preserved uncertainty")
    n.need(all(value >= 0.0 for value in previous_noise), "negative preserved uncertainty")
    noise = [max(a, b) for a, b in zip(physical_noise, previous_noise, strict=True)]
    widths = n._vector(inputs["widths"], 2, "continuation widths")
    n.need(0.0 < widths[1] < widths[0] and widths[0] == 2.0*widths[1], "invalid continuation widths")
    update: Record | None = None
    if kind == "observed":
        rows = inputs["rows"]
        n.need(type(rows) is list and len(rows) == 29, "current response incomplete")
        values = [n.scaled(row) for row in rows[1:]]
        matrices = {}
        for level, key in enumerate(("coarse", "fine")):
            matrices[key] = tuple(tuple((values[4*j+2*level][i]-values[4*j+2*level+1][i])/
                                       (2.0*widths[level]) for j in range(7)) for i in range(6))
    else:
        n.need(kind == "surrogate", "unknown continuation model kind")
        n.need(inputs["secant_fidelity"] in ("L-to-L", "H-to-H"), "secant fidelity differs")
        resolution = secant_resolution(inputs["previous_center_hex"], inputs["center_hex"])
        s = tuple(resolution["offset"])
        y = n.delta(n.scaled(inputs["accepted"]), n.scaled(inputs["previous"]))
        denominator = resolution["denominator"]
        n.need(math.isfinite(denominator) and denominator > 0.0,
               "unresolved continuation secant denominator")
        matrices, defects, amplifications = {}, {}, {}
        for key in ("fine", "coarse"):
            prior = _matrix(inputs["prior"][key])
            defect = tuple(a-_dot(row, s) for a, row in zip(y, prior, strict=True))
            matrix = tuple(tuple(v+r*z/denominator for v, z in zip(row, s, strict=True))
                           for row, r in zip(prior, defect, strict=True))
            matrices[key] = _matrix(matrix)
            defects[key] = list(defect)
            amplifications[key] = math.hypot(*defect)/math.sqrt(denominator)
        n.need(all(math.isfinite(v) for v in amplifications.values()), "secant update overflows")
        # A secant indistinguishable from represented center words cannot
        # support derivative learning, even when its dot product is positive.
        n.need(resolution["resolved"], "continuation secant is unresolved")
        update = {"s": list(s), "y": list(y), "denominator": denominator,
                  "defects": defects, "amplification": amplifications,
                  "fidelity": inputs["secant_fidelity"]}
    difference = tuple(tuple(a-b for a, b in zip(x, y, strict=True))
                       for x, y in zip(matrices["fine"], matrices["coarse"], strict=True))
    witnesses = ({key: _spectrum(matrix) for key, matrix in
                  (*matrices.items(), ("difference", difference))} if spectra is None else deepcopy(spectra))
    n.need(set(witnesses) == {"fine", "coarse", "difference"}, "model spectra differ")
    sigma = _check_spectrum(matrices["fine"], witnesses["fine"])
    _check_spectrum(matrices["coarse"], witnesses["coarse"])
    difference_sigma = _check_spectrum(difference, witnesses["difference"])
    retained_floor = n._number(inputs.get("prior_resolution_floor", 0.0),
                               "preserved response resolution", nonnegative=True)
    floor = max(retained_floor, difference_sigma[0]+math.sqrt(14.0)*max(noise)/widths[1])
    n.need(math.isfinite(floor), "continuation resolution floor overflows")
    rank = sum(value > floor for value in sigma)
    component_floor = [math.sqrt(2.0)*noise[i//3]/widths[1] for i in range(6)]
    measured = [[abs(matrices["fine"][i][j]) > component_floor[i]
                 and abs(matrices["coarse"][i][j]) > component_floor[i] for j in range(7)] for i in range(6)]
    signs = all(not measured[i][j] or (matrices["fine"][i][j] > 0) == (matrices["coarse"][i][j] > 0)
                for i in range(6) for j in range(7))
    blocks = [any(measured[i][j] for i in range(3*k, 3*k+3) for j in range(7)) for k in range(2)]
    diagnostics = []
    for saved in inputs.get("diagnostics", []):
        value = deepcopy(saved)
        if "column" in saved:
            measured = n._vector(saved["column"], 6, "saved diagnostic column")
            axis = saved["axis"]
            n.need(type(axis) is int and 0 <= axis < 7 and saved["level"] in matrices,
                   "invalid saved diagnostic column scope")
            predicted = tuple(row[axis] for row in matrices[saved["level"]])
            value["model_minus_saved_column"] = list(n.delta(predicted, measured))
        diagnostics.append(value)
    return {"schema": SCHEMA, "kind": kind, "inputs": deepcopy(inputs),
            **{key: [list(row) for row in matrix] for key, matrix in matrices.items()},
            "noise": noise, "widths": list(widths), "admitted": rank == 6 and signs and all(blocks),
            "spectra": witnesses, "surrogate_rank": rank,
            "surrogate_signs_agree": signs, "surrogate_resolved_blocks": blocks,
            "surrogate_condition": sigma[0]/sigma[rank-1] if rank else None,
            "surrogate_resolution_floor": floor, "physical_rank": None,
            "observed_current_response": kind == "observed", "update": update,
            "baseline_scaled": list(n.scaled(baseline)),
            "provenance": deepcopy(inputs["provenance"]),
            "saved_diagnostics": diagnostics}


def initialize(prior_model: Record, previous_low: Record, accepted_low: Record,
               accepted_high: Record, previous_center_hex: list[str], accepted_center_hex: list[str],
               profile_anchor: Record, *, provenance: Record, diagnostics: object = (),
               spectra: Record | None = None) -> Record:
    """Apply one L-to-L good Broyden update, then anchor at measured H."""
    return _build({"kind": "surrogate", "prior": {key: deepcopy(prior_model[key]) for key in ("fine", "coarse")},
        "prior_noise": list(prior_model["noise"]), "widths": list(prior_model.get("widths", n.WIDTHS)),
        "prior_resolution_floor": prior_model.get("empirical_svd_floor", 0.0),
        "previous": _row(previous_low), "accepted": _row(accepted_low), "baseline": _row(accepted_high),
        "previous_center_hex": list(previous_center_hex), "center_hex": list(accepted_center_hex),
        "profile_anchor": _anchor(profile_anchor), "secant_fidelity": "L-to-L",
        "provenance": deepcopy(provenance), "diagnostics": deepcopy(list(diagnostics))}, spectra)


def accepted_update(model: Record, previous_high: Record, accepted_high: Record,
                    previous_center_hex: list[str], accepted_center_hex: list[str], profile_anchor: Record,
                    *, spectra: Record | None = None) -> Record:
    """Learn only a physically accepted H-to-H secant; retain uncertainty floors."""
    audit(model)
    inputs = {"kind": "surrogate", "prior": {key: deepcopy(model[key]) for key in ("fine", "coarse")},
              "prior_noise": list(model["noise"]), "widths": list(model["widths"]),
              "prior_resolution_floor": model["surrogate_resolution_floor"],
              "previous": _row(previous_high), "accepted": _row(accepted_high), "baseline": _row(accepted_high),
              "previous_center_hex": list(previous_center_hex), "center_hex": list(accepted_center_hex),
              "profile_anchor": _anchor(profile_anchor), "secant_fidelity": "H-to-H",
              "provenance": {"parent_sha256": hashlib.sha256(encode(model)).hexdigest()}}
    return _build(inputs, spectra)


def observed(profile_anchor: Record, rows: list[Record], widths: object, *, provenance: Record,
             spectra: Record | None = None, noise_floor: object = (0.0, 0.0)) -> Record:
    """Build a current model only from all 29 real complete signed observations."""
    n.need(len(rows) == 29 and all(row["status"] == "complete" for row in rows), "current response incomplete")
    return _build({"kind": "observed", "rows": [_row(row) for row in rows], "baseline": _row(rows[0]),
                   "prior_noise": list(n._vector(noise_floor, 2, "preserved observed uncertainty")), "widths": list(widths),
                   "profile_anchor": _anchor(profile_anchor), "provenance": deepcopy(provenance)}, spectra)


def audit(model: Record) -> Record:
    """Replay predictor construction/SVD witnesses without scientific imports."""
    n.need(model.get("schema") == SCHEMA, "continuation model schema differs")
    rebuilt = _build(model["inputs"], model["spectra"])
    n.need(encode(rebuilt) == encode(model), "continuation model differs from saved operands")
    return rebuilt


def saved_initial(repo: Path, accepted_high: Record, profile_anchor: Record, *,
                  t2: str = "baseline-T2", t3: str = "baseline-T3", spectra: Record | None = None) -> Record:
    """Authenticate selected ADR0445 data; caller admits the published H rows."""
    root = repo/"docs/adr/experiments/0445"
    retention = repo/RETENTION
    n.need(hashlib.sha256(retention.read_bytes()).hexdigest() == RETENTION_SHA256,
           "E46 archived retention differs")
    pins = read(retention)["digests"]
    used: dict[str, str] = {}

    def retained(name: str) -> Record:
        path = root/name
        n.need(not root.is_symlink() and all(not parent.is_symlink()
               for parent in (path, *path.parents) if parent.is_relative_to(root)),
               "E46 symbolic retained model path")
        n.need(not path.is_symlink() and path.is_file() and name in pins,
               "E46 retained model file missing")
        pin = hashlib.sha256(path.read_bytes()).hexdigest()
        n.need(pin == pins[name], "E46 retained model bytes differ")
        used[name] = pin
        return read(path)

    prefix = "campaign/nodes/"
    previous, current = (retained(prefix+f"node-{i:08d}/node.json") for i in (0, 1))
    prior = retained(prefix+"node-00000000/attempts/attempt-00000000/gate.json")["model"]
    low = [retained(f"campaign/observations/{node['t2']}/observation.json") for node in (previous, current)]
    probes = [retained(f"campaign/observations/case-{i:08d}/observation.json") for i in range(32, 39)]
    widths = retained(prefix+"node-00000001/plan.json")["widths"]
    n.need(all(row["status"] == "complete" for row in (*low, *probes)), "saved model row incomplete")
    n.need(current["radius_hex"] == (2.0).hex(), "accepted radius differs")
    diagnostics = [{"case": 32+i, "scaled_residual": list(n.scaled(row))} for i, row in enumerate(probes)]
    for level, key in enumerate(("coarse", "fine")):
        column = tuple((a-b)/(2.0*widths[level]) for a, b in zip(
            n.scaled(probes[2*level]), n.scaled(probes[2*level+1]), strict=True))
        diagnostics.append({"axis": 0, "level": key, "column": list(column),
                            "fidelity": "saved-L-current-center"})
    model = initialize(prior, low[0], low[1], accepted_high, previous["center_hex"], current["center_hex"],
                       profile_anchor, provenance={"retention_sha256": RETENTION_SHA256, "files": used},
                       diagnostics=diagnostics, spectra=spectra)
    return {"center_hex": current["center_hex"], "t2": t2, "t3": t3, "model": model,
            "radius_hex": current["radius_hex"]}

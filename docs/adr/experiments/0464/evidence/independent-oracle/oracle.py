"""Independent standard-library calculation for the CI755 diagonal oracle.

No Ariadna, NumPy, SciPy, SPICE or TudatPy import is performed.  The nominal
six-vector and six-by-seven matrix are written analytically, not obtained from
the production problem builder.  Optional JSON paths must contain proposal
objects, a list of proposals, or mappings whose values contain proposals.
"""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any

F = Fraction
LIMIT = F(1, 10**10)


def exact_result(words: list[str]) -> dict[str, Any]:
    """Calculate nominal primal feasibility and objective gap exactly."""
    z = tuple(F(float.fromhex(word)) for word in words)
    if len(z) != 7:
        raise ValueError("expected seven offset words")
    residual = tuple(F(20 if j in (0, 3) else 0) + 10 * z[j]
                     for j in range(6))
    squared_norms = tuple(sum((v * v for v in residual[k:k+3]), F())
                          for k in (0, 3))
    objective = sum(squared_norms, F()) / 800
    delta0, delta3 = z[0] + 1, z[3] + 1
    decomposition = ((delta0 + delta3) / 4
                     + (delta0**2 + z[1]**2 + z[2]**2
                        + delta3**2 + z[4]**2 + z[5]**2) / 8)
    assert objective - F(1, 4) == decomposition
    # The synthetic domain is strictly interior throughout this box:
    # durations 10..30 s, epochs 0 < duration < 100 < 1000-duration < 1000,
    # angle elevations <= 1 degree, reserve at least 1440 kg.
    box_feasible = all(abs(v) <= 1 for v in z)
    cap = F(20.0 - 4096.0 * math.ulp(20.0))
    cap_feasible = all(value <= cap**2 for value in squared_norms)
    feasible = box_feasible and cap_feasible
    if feasible:
        assert decomposition >= 0
        assert squared_norms[0] >= 100 and squared_norms[1] >= 100
        # N_b - 10 = (N_b^2-100)/(N_b+10) <= 40*gap.
        assert all(value - 100 <= 800 * decomposition for value in squared_norms)
    return {
        "box_feasible": box_feasible,
        "response_cap_feasible": cap_feasible,
        "primal_feasible": feasible,
        "objective_exact": [str(objective.numerator), str(objective.denominator)],
        "objective": float(objective),
        "true_gap_exact": [str(decomposition.numerator), str(decomposition.denominator)],
        "true_gap": float(decomposition),
        "independent_gap_requirement_met": feasible and F() <= decomposition < LIMIT,
        "squared_norms_exact": [[str(v.numerator), str(v.denominator)] for v in squared_norms],
        "norm_excess_bound_gate_units": float(40 * decomposition) if feasible else None,
        "norm_excess_bound_position_m": float(400 * decomposition) if feasible else None,
        "norm_excess_bound_speed_m_s": float(F(1, 250) * decomposition) if feasible else None,
    }


def proposal_result(proposal: dict[str, Any]) -> dict[str, Any]:
    result = exact_result(proposal["offset_hex"])
    delta = F(*map(int, result["true_gap_exact"]))
    certificate = proposal["certificate"]
    gap = F(*map(int, certificate["gap_fraction"]))
    objective = F(*map(int, result["objective_exact"]))
    result |= {
        "offset_hex": proposal["offset_hex"],
        "original_offset_hex": proposal.get("original_offset_hex"),
        "solver_objective_scale_hex": proposal.get("solver_objective_scale_hex"),
        "admitted": proposal["admitted"],
        "production_certificate": certificate,
        "certified_gap_bounds_true_gap": F() <= delta <= gap,
        "certificate_exact_gap_requirement_met": F() <= gap < LIMIT,
        "certificate_objective_matches_independent_rounding": certificate["objective"] == float(objective),
        "independent_lower_bound_is_not_above_optimum": objective - gap <= F(1, 4),
    }
    z = [float.fromhex(word) for word in proposal["offset_hex"]]
    reports = []
    for k, norm in zip((0, 3), proposal["fine_norms"], strict=True):
        # Independently calculate the two rounded elementary operations per
        # component.  The production fsum has one nonzero term per row here.
        represented = [float(20 if j == k else 0) + 10.0 * z[j]
                       for j in range(k, k + 3)]
        exact = [F(20 if j == k else 0) + 10 * F(z[j])
                 for j in range(k, k + 3)]
        square = sum((F(v)**2 for v in represented), F())
        lo = F(math.nextafter(norm, -math.inf))
        hi = F(math.nextafter(norm, math.inf))
        affine_rounding_bound = sum((abs(F(v) - r) for v, r in zip(represented, exact, strict=True)), F())
        reports.append({
            "reported_norm_hex": norm.hex(),
            "independent_affine_residual_hex": [v.hex() for v in represented],
            "norm_within_one_ulp_of_independent_represented_residual": lo**2 <= square <= hi**2,
            "affine_rounding_absolute_error_l1": float(affine_rounding_bound),
            "hypot_one_ulp_bound": math.ulp(norm),
            "overall_nominal_norm_rounding_bound": float(affine_rounding_bound + F(math.ulp(norm))),
        })
    result["reported_norm_reconciliation"] = reports
    # Independently instantiate the fixture's nine normalized domain rows,
    # fourteen box rows, and four fine/coarse squared-norm constraints.  This
    # also checks the certificate arithmetic and KKT diagnostics without using
    # either production problem/certificate function.
    rows: list[tuple[Fraction, ...]] = []
    for axis in (1, 4):
        for sign in (-1.0, 1.0):
            rows.append(tuple(F(sign * math.radians(1.0) / (math.pi / 2.0))
                              if j == axis else F() for j in range(7)))
    for axis, span in ((2, 100.0), (5, 900.0)):
        rows.append(tuple(F(-10.0 / 20.0) if j == axis else F() for j in range(7)))
        rows.append(tuple(F(10.0 / (span - 20.0)) if j == axis else F() for j in range(7)))
    rows.append(tuple(F(10.0 / 1460.0) if j in (2, 5) else F() for j in range(7)))
    rows.extend(tuple(F(sign) if j == axis else F() for j in range(7))
                for axis in range(7) for sign in (1, -1))
    q = tuple(map(F, z))
    values = [sum((a * b for a, b in zip(row, q, strict=True)), F()) - 1 for row in rows]
    derivatives = rows.copy()
    residual = tuple(F(20 if j in (0, 3) else 0) + 10 * q[j] for j in range(6))
    cap = F((20.0 - 4096.0 * math.ulp(20.0)) / 20.0)
    for _level in range(2):
        for k in (0, 3):
            values.append(sum((v*v for v in residual[k:k+3]), F()) / 800 - cap**2 / 2)
            derivatives.append(tuple(residual[j] / 40 if k <= j < k+3 else F()
                                     for j in range(7)))
    dual = tuple(F(float.fromhex(word)) for word in proposal["dual_multipliers_hex"])
    if len(dual) != len(values):
        raise ValueError("unexpected diagonal fixture dual length")
    stationarity = tuple((residual[j] / 40 if j < 6 else F())
                         + sum((lam * row[j] for lam, row in zip(dual, derivatives, strict=True)), F())
                         for j in range(7))
    lagrangian = objective + sum((lam * value for lam, value in zip(dual, values, strict=True)), F())
    lower = lagrangian - sum((abs(v) + v*x for v, x in zip(stationarity, q, strict=True)), F())
    complementarity = max(abs(lam * value) for lam, value in zip(dual, values, strict=True))
    result["independent_dual_reconstruction"] = {
        "all_multipliers_nonnegative": all(lam >= 0 for lam in dual),
        "all_exact_constraints_feasible": all(value <= 0 for value in values),
        "gap_fraction_matches": objective - lower == gap,
        "stationarity_inf": float(max(map(abs, stationarity))),
        "stationarity_inf_matches": float(max(map(abs, stationarity))) == certificate["stationarity_inf"],
        "complementarity_inf": float(complementarity),
        "complementarity_inf_matches": float(complementarity) == certificate["complementarity_inf"],
        "lower_bound": float(lower),
        "lower_bound_is_not_above_optimum": lower <= F(1, 4),
    }
    return result


def proposals(value: Any, path: str = "$") -> list[tuple[str, dict[str, Any]]]:
    if isinstance(value, dict):
        if all(key in value for key in ("offset_hex", "certificate", "fine_norms")):
            return [(path, value)]
        return [item for key, child in value.items() for item in proposals(child, path + "." + key)]
    if isinstance(value, list):
        return [item for index, child in enumerate(value) for item in proposals(child, path + f"[{index}]")]
    return []


def main() -> None:
    known = 10.000000000002611
    nominal = [(-1.0).hex(), 0.0.hex(), 0.0.hex(), (-1.0).hex(), 0.0.hex(), 0.0.hex(), 0.0.hex()]
    outside = nominal.copy()
    outside[0] = math.nextafter(-1.0, -math.inf).hex()
    suboptimal = nominal.copy()
    suboptimal[0] = (-0.999).hex()
    result: dict[str, Any] = {
        "scope": "independent analytic oracle only; no optimizer/native/ODE execution",
        "exact_optimum": exact_result(nominal),
        "infeasible_one_ulp_outside_bound_rejected": not exact_result(outside)["independent_gap_requirement_met"],
        "feasible_but_suboptimal_witness_rejected": not exact_result(suboptimal)["independent_gap_requirement_met"],
        "unchanged_test_objective_gap_limit": str(LIMIT),
        "implied_max_norm_excess_gate_units": float(40 * LIMIT),
        "implied_max_norm_excess_position_m": float(400 * LIMIT),
        "implied_max_norm_excess_speed_m_s": float(F(1, 250) * LIMIT),
        "known_ci_scalar": known,
        "known_ci_scalar_hex": known.hex(),
        "known_ci_scalar_excess_gate_units": known - 10.0,
        "known_ci_scalar_excess_ulps_at_10": (known - 10.0) / math.ulp(10.0),
        "known_ci_scalar_excess_position_m": (known - 10.0) * 10.0,
        "known_ci_scalar_excess_speed_m_s": (known - 10.0) * 1e-4,
        "proposal_inputs": [],
    }
    # Source inventory uses bytes only; no source imports or Git mutations.
    root = Path("/Users/agrudin/dev/my/ariadna")
    result["read_only_source_sha256"] = {p: hashlib.sha256((root / p).read_bytes()).hexdigest()
        for p in ("tests/test_e47_optimization.py", "src/space_nav/research_e47/optimization.py",
                  "src/space_nav/research_e41/numerics.py")}
    for name in sys.argv[1:]:
        data = Path(name).read_bytes()
        source = {"path": str(Path(name).resolve()), "sha256": hashlib.sha256(data).hexdigest(),
                  "proposals": []}
        for path, proposal in proposals(json.loads(data)):
            source["proposals"].append({"json_path": path, "calculation": proposal_result(proposal)})
        result["proposal_inputs"].append(source)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

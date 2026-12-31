#!/usr/bin/env python3
"""Independent exact certificate verification, reading JSON without project imports.

A convex diagonal quadratic objective exceeds its tangent at any point. Add
nonnegative multiples of row inequalities and unit-ball norm support inequalities
to that tangent, then minimize the resulting affine function over the exact box.
This gives a rigorous constrained objective lower bound without stationarity or
complementarity assumptions. Primal cones are checked by exact squared norms
only after checking the cap is nonnegative. Supplied norm support vectors are
accepted only if their exact squared norm is at most one; no production
normalization routine is reproduced or trusted.
"""
import argparse
import hashlib
import json
import pathlib
import resource
import sys
import time
from fractions import Fraction as F


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def unpack(v):
    if isinstance(v, list) and len(v) == 2 and all(isinstance(a, str) for a in v):
        return F(int(v[0]), int(v[1]))
    if isinstance(v, list):
        return [unpack(a) for a in v]
    if isinstance(v, dict):
        return {k: unpack(a) for k, a in v.items()}
    return v


def pack(v):
    return [str(v.numerator), str(v.denominator)]


def dot(a, b):
    assert len(a) == len(b)
    return sum((x * y for x, y in zip(a, b)), F())


def proposals(v, path="$", seen=None):
    if seen is None:
        seen = set()
    if isinstance(v, dict):
        if isinstance(v.get("selection"), dict) and isinstance(v["selection"].get("stages"), list):
            key = hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()
            if key not in seen:
                seen.add(key)
                yield path, v
            return
        for k, a in v.items():
            yield from proposals(a, path + "." + k, seen)
    elif isinstance(v, list):
        for i, a in enumerate(v):
            yield from proposals(a, path + "[" + str(i) + "]", seen)


def proof(packed_problem, packed_x, packed_dual, saved):
    p, x, dual = unpack(packed_problem), unpack(packed_x), unpack(packed_dual)
    supports = unpack(saved["norm_supports"])
    n = p["dimension"]
    bounds, rows, limits, cones = p["bounds"], p["rows"], p["limits"], p["cones"]
    c, q = p["linear"], p["quadratic"]
    assert len(x) == len(bounds) == len(c) == len(q) == n
    assert len(rows) == len(limits) and all(len(r) == n for r in rows)
    assert all(len(b) == 2 and b[0] <= b[1] for b in bounds)
    assert len(dual) == len(rows) + len(cones) and len(supports) == len(cones)
    convex, nonnegative = all(a >= 0 for a in q), all(a >= 0 for a in dual)
    objective = dot(c, x) + sum((a * b * b / 2 for a, b in zip(q, x)), F())
    gradient = [a + b * v for a, b, v in zip(c, q, x)]
    constant, stat = objective - dot(gradient, x), list(gradient)
    violations = [max(lo - v, v - hi) for v, (lo, hi) in zip(x, bounds)]
    for row, limit, weight in zip(rows, limits, dual[:len(rows)]):
        violations.append(dot(row, x) - limit)
        constant -= weight * limit
        stat = [s + weight * a for s, a in zip(stat, row)]
    checks = []
    for cone, u, weight in zip(cones, supports, dual[len(rows):]):
        assert len(cone["slope"]) == n
        assert len(cone["base"]) == len(cone["matrix"]) == len(u)
        assert all(len(row) == n for row in cone["matrix"])
        y = [b + dot(row, x) for b, row in zip(cone["base"], cone["matrix"])]
        cap = cone["cap"] + dot(cone["slope"], x)
        checks.append({"cap_nonnegative": cap >= 0,
                       "squared_feasible": dot(y, y) <= cap * cap,
                       "dual_ball_feasible": dot(u, u) <= 1})
        constant += weight * (dot(u, cone["base"]) - cone["cap"])
        for j in range(n):
            stat[j] += weight * (sum((a * row[j] for a, row in zip(u, cone["matrix"])), F()) - cone["slope"][j])
    lower = constant + sum((min(lo * s, hi * s) for (lo, hi), s in zip(bounds, stat)), F())
    gap = objective - lower
    # The published implementation contract supplies a binary64 literal 1e-7.
    # Preserve its exact rational value; decimal 1/10000000 differs slightly.
    tolerance = F.from_float(1e-7) * max(F(1), abs(objective))
    feasible = all(v <= 0 for v in violations) and all(all(c.values()) for c in checks)
    passed = convex and nonnegative and feasible and 0 <= gap <= tolerance
    comparisons = {}
    for k, v in {"objective": objective, "lower_bound": lower, "gap": gap}.items():
        comparisons[k + "_fraction"] = unpack(saved[k + "_fraction"]) == v
        comparisons[k + "_float"] = saved[k] == float(v)
    comparisons.update({"tolerance": saved["tolerance"] == float(tolerance),
        "stationarity_inf": saved["stationarity_inf"] == float(max(map(abs, stat), default=F())),
        "linear_box_violation": saved["linear_box_violation"] == float(max(F(), *violations)),
        "cone_checks": saved["cone_checks"] == checks,
        "feasible": saved["feasible"] == feasible, "passed": saved["passed"] == passed,
        "physical_accuracy_claim_false": saved["physical_accuracy_claim"] is False})
    return {"problem_kind": p["kind"], "block": p["block"], "dimension": n,
        "convex_objective": convex, "dual_multipliers_nonnegative": nonnegative,
        "valid_lower_bound": convex and nonnegative and all(c["dual_ball_feasible"] for c in checks),
        "primal_feasible": feasible, "certificate_passed": passed,
        "objective": pack(objective), "lower_bound": pack(lower), "gap": pack(gap),
        "gap_float": float(gap), "tolerance_float": float(tolerance),
        "cone_checks": checks, "receipt_comparisons": comparisons,
        "receipt_recomputed_exactly": all(comparisons.values())}


def audit(path, value):
    stages = []
    for i, s in enumerate(value["selection"]["stages"]):
        main = proof(s["problem"], s["point"], s["dual_multipliers"], s["certificate"])
        candidates = []
        for c in s.get("candidate_proofs", []):
            checked = proof(s["problem"], c["point"], c["dual_multipliers"], c["certificate"])
            checked["source"] = c.get("source")
            candidates.append(checked)
        selected = not s.get("candidate_proofs") or any(
            c["point"] == s["point"] and c["dual_multipliers"] == s["dual_multipliers"]
            and c["certificate"] == s["certificate"] for c in s["candidate_proofs"])
        stages.append({"index": i, "main": main, "candidate_proofs": candidates,
            "selected_is_saved_candidate": selected, "numerical_refusal": s.get("numerical_refusal"),
            "solver_returns": len(s.get("solver_returns", [])),
            "unsuccessful_solver_returns": sum(not r["success"] for r in s.get("solver_returns", [])),
            "dual_returns": len(s.get("dual_returns", [])),
            "verified": main["receipt_recomputed_exactly"] and selected and all(c["receipt_recomputed_exactly"] for c in candidates)})
    allpass = all(s["main"]["certificate_passed"] for s in stages)
    return {"json_path": path, "objective_kind": value.get("objective_kind"), "radius": value.get("radius"),
        "admitted": value.get("admitted"), "action": value.get("action"), "reason": value.get("reason"),
        "all_stage_receipts_recomputed_exactly": all(s["verified"] for s in stages),
        "all_stage_certificates_pass": allpass,
        "admitted_implies_all_stage_certificates": not value.get("admitted", False) or allpass, "stages": stages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", action="append", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists(), "Preserve prior receipts"
    wall, cpu = time.monotonic(), time.process_time()
    inputs = [{"path": str(p.resolve()), "sha256": sha(p),
               "proposals": [audit(trail, value) for trail, value in proposals(json.loads(p.read_text()))]}
              for p in args.input]
    found = [p for item in inputs for p in item["proposals"]]
    result = {"schema": "independent-exact-conic-certificate-audit-v1",
        "scope": "Serialized affine/quadratic conic programs only; no physical accuracy or nonlinear guarantee.",
        "driver": {"path": str(pathlib.Path(__file__).resolve()), "sha256": sha(pathlib.Path(__file__))},
        "no_project_or_third_party_imports": not any(k.split('.')[0] in {
            "numpy", "scipy", "space_nav", "moon_to_mars", "tudatpy", "spiceypy"} for k in sys.modules),
        "inputs": inputs, "summary": {"proposal_count": len(found),
            "stage_count": sum(len(p["stages"]) for p in found),
            "candidate_proof_count": sum(len(s["candidate_proofs"]) for p in found for s in p["stages"]),
            "passing_proposals": sum(p["all_stage_certificates_pass"] for p in found),
            "all_receipts_recomputed_exactly": bool(found) and all(p["all_stage_receipts_recomputed_exactly"] for p in found),
            "all_admitted_have_passing_stage_certificates": all(p["admitted_implies_all_stage_certificates"] for p in found)},
        "resources": {"wall_s": time.monotonic() - wall, "cpu_s": time.process_time() - cpu,
            "maximum_rss_native": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}}
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result["summary"], sort_keys=True))
    assert result["summary"]["all_receipts_recomputed_exactly"]
    assert result["summary"]["all_admitted_have_passing_stage_certificates"]
    assert result["no_project_or_third_party_imports"]


if __name__ == "__main__":
    main()

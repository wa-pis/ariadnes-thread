"""Read-only independent stdlib reconstruction of saved scoped certificates."""
from __future__ import annotations

import difflib
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
from typing import Any

F = Fraction
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229/numerical-certificate-refinement-01')


def dot(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> Fraction:
    return sum((x*y for x, y in zip(a, b, strict=True)), F())


def quadratic(matrix: tuple[tuple[float, ...], ...], base: tuple[float, ...],
              z: tuple[Fraction, ...]) -> tuple[Fraction, tuple[Fraction, ...]]:
    rows = tuple(tuple(map(F, row)) for row in matrix)
    residual = tuple(F(b)+dot(row, z) for row, b in zip(rows, base, strict=True))
    return sum((v*v for v in residual), F())/2, tuple(
        sum((row[j]*v for row, v in zip(rows, residual, strict=True)), F()) for j in range(7))


def inspect(fixture: dict[str, Any], proposal: dict[str, Any]) -> dict[str, Any]:
    model, baseline, dom = (fixture[key] for key in ('model', 'baseline', 'domain'))
    z = tuple(F(float.fromhex(word)) for word in proposal['offset_hex'])
    z_float = tuple(map(float, z))
    base = tuple(float.fromhex(word)/gate for word, gate in zip(
        baseline['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][:6],
        (10., 10., 10., .0001, .0001, .0001), strict=True))
    scales = tuple(max(1., math.hypot(*base[k:k+3])) for k in (0, 3))
    caps = tuple(value-max(5.*noise, 4096.*math.ulp(value))
                 for value, noise in zip(scales, model['noise'], strict=True))
    axes = tuple(model['scope']['axes'])
    radius = min(proposal['radius'], model['scope']['radius_cap_normalized'])
    widths = tuple(F(radius) if j in axes else F() for j in range(7))
    objective_matrix = tuple(tuple(v/scales[i//3] for v in row) for i, row in enumerate(model['fine']))
    objective_base = tuple(v/scales[i//3] for i, v in enumerate(base))
    objective, gradient = quadratic(objective_matrix, objective_base, z)
    rows: list[tuple[float, ...]] = []
    limits: list[float] = []
    labels: list[str] = []

    def add(coefficients: tuple[float, ...], limit: float, label: str) -> None:
        common = max(1., abs(limit), *(abs(v) for v in coefficients))
        rows.append(tuple(v/common for v in coefficients))
        limits.append(limit/common)
        labels.append(label)

    center = tuple(float.fromhex(word) for word in dom['center_hex'])
    first, _, day, _, cutoff = tuple(float.fromhex(word) for word in dom['epochs_tdb_s_hex'])
    units = (math.radians(1.), math.radians(1.), 10., math.radians(1.),
             math.radians(1.), 10., math.radians(1.))
    for i in (1, 4):
        for sign in (-1., 1.):
            add(tuple(sign*units[i] if j == i else 0. for j in range(7)),
                math.pi/2.-sign*center[i], f'elevation-{i}-{sign}')
    for i, span in ((2, F(day)-F(first)), (5, F(cutoff)-F(day))):
        add(tuple(-units[i] if j == i else 0. for j in range(7)), center[i], f'duration-{i}')
        add(tuple(units[i] if j == i else 0. for j in range(7)), float(span-F(center[i])), f'epoch-{i}')
    mass_rate = dom['mass_rate_kg_s']
    add(tuple(mass_rate*units[j] if j in (2, 5) else 0. for j in range(7)),
        float(F(dom['initial_mass_kg'])-F(dom['dry_mass_kg'])
              -F(mass_rate)*(F(center[2])+F(center[5]))), 'fuel')
    for i in range(7):
        for sign in (1., -1.):
            add(tuple(sign if j == i else 0. for j in range(7)), radius, f'box-{i}-{sign}')
    values = [dot(tuple(map(F, row)), z)-F(limit) for row, limit in zip(rows, limits, strict=True)]
    derivatives = [tuple(map(F, row)) for row in rows]
    for level in ('fine', 'coarse'):
        for block in range(2):
            k = 3*block
            matrix = tuple(tuple(v/scales[block] for v in row) for row in model[level][k:k+3])
            rhs = tuple(v/scales[block] for v in base[k:k+3])
            value, derivative = quadratic(matrix, rhs, z)
            values.append(value-F(caps[block]/scales[block])**2/2)
            derivatives.append(derivative)
            labels.append(f'{level}-{block}')
    dual = tuple(F(float.fromhex(word)) for word in proposal['dual_multipliers_hex'])
    stationarity = tuple(gradient[j]+sum((lam*row[j] for lam, row in zip(dual, derivatives, strict=True)), F())
                         for j in range(7))
    complementarity = tuple(-lam*g for lam, g in zip(dual, values, strict=True))
    support = sum((width*abs(s)+s*x for width, s, x in zip(widths, stationarity, z, strict=True)), F())
    gap = sum(complementarity, F())+support
    saved_gap = F(*map(int, proposal['certificate']['gap_fraction']))
    exact_feasible = all(v <= 0 for v in values) and all(abs(x) <= width for x, width in zip(z, widths, strict=True))
    raw = tuple(c if x == 0. else c+unit*x for c, unit, x in zip(center, units, z_float, strict=True))
    epochs = (first, first+raw[2], day, cutoff-raw[5], cutoff)
    analytic_reserve = F(dom['initial_mass_kg'])-F(dom['dry_mass_kg'])-F(mass_rate)*(F(raw[2])+F(raw[5]))
    represented_reserve = F(dom['initial_mass_kg'])-F(dom['dry_mass_kg'])-F(mass_rate)*(
        F(epochs[1])-F(first)+F(cutoff)-F(epochs[3]))
    physical_domain = (all(a < b for a, b in zip(epochs[:-1], epochs[1:], strict=True))
                       and all(abs(raw[i]) <= math.pi/2. for i in (1, 4))
                       and raw[2] > 0. and raw[5] > 0. and analytic_reserve > 0 and represented_reserve > 0)
    nonzero = [{'index': i, 'label': label, 'multiplier': float(lam), 'exact_slack': float(-g),
                'exact_complementarity': float(comp)}
               for i, (label, lam, g, comp) in enumerate(zip(labels, dual, values, complementarity, strict=True)) if lam]
    tolerance = F(1e-7)*max(F(1), abs(objective))
    return {
        'exact_gap_matches_saved_fraction': gap == saved_gap,
        'objective_matches_saved_rounding': float(objective) == proposal['certificate']['objective'],
        'exact_feasible': exact_feasible,
        'all_dual_nonnegative': all(lam >= 0 for lam in dual),
        'exact_inactive_complement_zero': all(z[j] == 0 for j in range(7) if j not in axes),
        'gap': float(gap), 'tolerance': float(tolerance),
        'passes_unchanged_certificate': exact_feasible and F() <= gap <= tolerance,
        'complementarity_sum': float(sum(complementarity, F())),
        'complementarity_inf': float(max(complementarity)),
        'restricted_box_support_correction': float(support),
        'restricted_stationarity_inf': float(max(abs(stationarity[j]) for j in axes)),
        'full_stationarity_inf': float(max(map(abs, stationarity))),
        'positive_multiplier_rows': nonzero,
        'represented_physical_domain_feasible': physical_domain,
        'analytic_reserve_kg': float(analytic_reserve),
        'represented_reserve_kg': float(represented_reserve),
        'fine_position_gain_above_five_noise_m':
            10.*(proposal['fine_reductions'][0]-5.*model['noise'][0]),
        'position_margin_1e_10_nominal_m': scales[0]*10.*1e-10,
        'position_margin_1e_12_nominal_m': scales[0]*10.*1e-12,
        'caps_match_saved': list(caps) == proposal['constraint_operands']['caps_gate_units'],
        'full_seven_control_optimality_claim': proposal['certificate']['full_seven_control_optimality_claim'],
    }


def main() -> None:
    paths = [WORK/'candidate-fixed-interior-01/tests/fixtures/scoped01-numeric-input.json',
             WORK/'public-api-replay-01/proposal.json', WORK/'candidate-fixed-interior-replay-01/proposal.json',
             WORK/'source-snapshot/src/space_nav/research_e47/optimization.py',
             WORK/'candidate-fixed-interior-01/src/space_nav/research_e47/optimization.py']
    data = [path.read_bytes() for path in paths]
    fixture, old, new = map(json.loads, data[:3])
    old_source, new_source = (v.decode().splitlines() for v in data[3:])
    diff = list(difflib.unified_diff(old_source, new_source, lineterm=''))
    full = json.loads((WORK/'saved-input.json').read_bytes())
    def is_projection(original: Any, projected: Any) -> bool:
        if isinstance(projected, dict):
            return isinstance(original, dict) and all(
                key in original and is_projection(original[key], value) for key, value in projected.items())
        return original == projected
    result = {
        'review_scope': 'independent stdlib calculation and source inspection; no source imports, optimizer, native, ODE, claims, Git or canonical mutations',
        'authorship_overlap': 'This reviewer previously derived the CI755 diagonal analytic oracle and inspected E47 optimization source in this thread; did not author the production margin candidate or saved-case regression.',
        'inputs': [{'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest()} for path, raw in zip(paths, data, strict=True)],
        'actual_saved_fixture_projection_matches_full_numeric_operands':
            all(is_projection(full[key], fixture[key]) for key in ('model', 'baseline', 'domain')),
        'source_diff': diff,
        'only_production_change_is_open_solver_margin': new_source == [line.replace('SOLVER_INTERIOR = 1e-10', 'SOLVER_INTERIOR = 1e-12') for line in old_source],
        'old_saved_receipt': inspect(fixture, old),
        'new_saved_receipt': inspect(fixture, new),
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()

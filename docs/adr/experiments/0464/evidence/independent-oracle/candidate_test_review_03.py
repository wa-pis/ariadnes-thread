"""Review external test mathematics using stdlib and saved JSON only."""
from __future__ import annotations

import ast
from copy import deepcopy
from decimal import Decimal, ROUND_FLOOR, localcontext
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
from typing import Any

WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
ORACLE_SOURCE = WORK/'ci755-scaling-rca-01/candidate/test_e47_optimization.py'
MARGIN_SOURCE = WORK/'numerical-certificate-refinement-01/portable-regression-check-03/tests/test_e47_numerical_interior.py'


def nested_proposals(value: Any, path: str = '$') -> list[tuple[str, dict[str, Any]]]:
    if isinstance(value, dict):
        if all(key in value for key in ('offset_hex', 'certificate', 'fine_norms')):
            return [(path, value)]
        return [item for key, child in value.items() for item in nested_proposals(child, path+'.'+key)]
    if isinstance(value, list):
        return [item for index, child in enumerate(value)
                for item in nested_proposals(child, path+f'[{index}]')]
    return []


def source_record(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    return {'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def scalar_check(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_bytes())
    result, proposal = data['result'], data['proposal']
    # Independent mathematical operands of the manufactured family. No
    # production problem builder is imported or executed.
    e = Fraction(-(-20.*result['eps']/20.))
    b = Fraction((20.*result['beta'])/20.)
    cap = Fraction((20.-4096.*math.ulp(20.))/20.)
    a = e*e+b*b
    with localcontext() as context:
        context.prec = 80
        de, db, dc = (Decimal(v.numerator)/Decimal(v.denominator) for v in (e, b, cap))
        da = de*de+db*db
        root = (de+(de*de-da*(1-dc*dc)).sqrt())/da
        lo = Fraction(root.quantize(Decimal('1e-60'), rounding=ROUND_FLOOR))
        hi = lo+Fraction(1, 10**60)

    def q(x: Fraction) -> Fraction:
        return a*x*x-2*e*x+1-cap*cap

    def f(x: Fraction) -> Fraction:
        return ((1-e*x)**2+(b*x)**2+(1-5*x)**2)/2

    x = Fraction(float.fromhex(proposal['offset_hex'][3]))
    gap = Fraction(*map(int, proposal['certificate']['gap_fraction']))
    derivative_at_hi = -e+a*hi-5*(1-5*hi)
    return {
        'input': source_record(path), 'epsilon': result['eps'], 'margin': result['margin'],
        'upper_branch': lo >= e/a,
        'exact_sign_bracket': q(lo) <= 0 <= q(hi),
        'objective_decreasing_through_upper_enclosure': derivative_at_hi < 0,
        'point_exactly_feasible_on_branch': 0 <= x <= hi < 1 and q(x) <= 0,
        'known_optimum_weak_bound_check': f(x)-gap <= f(hi),
        'passes_unchanged_certificate_tolerance': 0 <= gap <= Fraction(proposal['certificate']['tolerance']),
        'gap': float(gap),
        'root_enclosure_width': str(hi-lo),
        'objective_enclosure_width': float(f(lo)-f(hi)),
    }


def main() -> None:
    tree = ast.parse(ORACLE_SOURCE.read_text(), filename=str(ORACLE_SOURCE))
    helper = next(node for node in tree.body
                  if isinstance(node, ast.FunctionDef) and node.name == '_assert_diagonal_analytic_certificate')
    # Execute only the reviewed pure helper AST. The test module's imports and
    # all test/optimizer functions are excluded from the compilation unit.
    namespace: dict[str, Any] = {'Fraction': Fraction, 'math': math, 'Any': Any}
    exec(compile(ast.Module(body=[helper], type_ignores=[]), str(ORACLE_SOURCE), 'exec'), namespace)
    check = namespace['_assert_diagonal_analytic_certificate']
    inputs = [WORK/'ci755-scaling-rca-01'/name for name in (
        'mac-181.json', 'mac-183.json', 'linux-root/linux-181.json', 'linux-root/linux-183.json')]
    records = []
    baseline: dict[str, Any] | None = None
    inward: dict[str, Any] | None = None
    for path in inputs:
        proposals = nested_proposals(json.loads(path.read_bytes()))
        for key, proposal in proposals:
            check(proposal)
            records.append({'input': str(path), 'json_path': key,
                            'scale_hex': proposal['solver_objective_scale_hex'], 'helper_passed': True})
            if proposal['certificate']['gap'] == 0.:
                baseline = proposal
            if proposal['solver_objective_scale_hex'] == (256.).hex() and proposal['certificate']['gap'] > 0.:
                inward = proposal
    assert baseline is not None and inward is not None
    mutants = []
    for name in ('outside-box', 'objective-gap', 'reported-norm', 'false-zero-gap'):
        proposal = deepcopy(inward if name == 'false-zero-gap' else baseline)
        if name == 'outside-box':
            proposal['offset_hex'][0] = math.nextafter(-1., -math.inf).hex()
        elif name == 'objective-gap':
            proposal['offset_hex'][0] = (-.999).hex()
        elif name == 'reported-norm':
            proposal['fine_norms'][0] = 10.000000001
        else:
            proposal['certificate']['gap_fraction'] = ['0', '1']
        rejected = False
        try:
            check(proposal)
        except AssertionError:
            rejected = True
        assert rejected
        mutants.append({'mutation': name, 'rejected': rejected})
    null_point = deepcopy(baseline)
    null_point['offset_hex'][6] = .5.hex()
    check(null_point)
    margin_tree = ast.parse(MARGIN_SOURCE.read_text(), filename=str(MARGIN_SOURCE))
    scalar_paths = sorted((WORK/'numerical-certificate-refinement-01/analytic-margin-oracle-01').glob('result-*.json'))
    result = {
        'scope': 'Read-only test-mathematics review; only pure extracted helper AST and independent stdlib calculations execute. No project imports, optimizer, SciPy/native, ODE, claims, Git, or canonical writes.',
        'authorship_overlap': 'Reviewer derived earlier diagonal oracle/proof and reviewed margin candidate source; did not author either candidate test file under this review.',
        'candidate_sources': [source_record(path) for path in (ORACLE_SOURCE, MARGIN_SOURCE)],
        'saved_proposal_inputs': [source_record(path) for path in inputs],
        'saved_proposals_checked': len(records), 'saved_proposal_checks': records,
        'invalid_mutants': mutants,
        'null_control_may_be_nonzero_without_changing_optimum': True,
        'margin_source_parses': isinstance(margin_tree, ast.Module),
        'scalar_family_independent_checks': [scalar_check(path) for path in scalar_paths],
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()

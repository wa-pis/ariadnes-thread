"""Independent saved-data inspection; stdlib only, no project imports or solving."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import re
import runpy
from urllib.parse import unquote, urlsplit

W = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
R = Path('/Users/agrudin/dev/my/ariadna')
O = W / 'ci755-independent-oracle-01'
S = W / 'scoped-numerical-ci-integration-01'


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def descriptor(path):
    return {'path': str(path), 'sha256': sha(path)}


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b, strict=True))


def words(a):
    return [x.hex() for x in a]


def main():
    seedpath = S / 'actual-seed-assembly-02/accepted-e47-seed.json'
    proposalpath = S / 'cold-scoped-proposal-01/proposal/proposal.json'
    seed, record = read(seedpath), read(proposalpath)
    p, m, dom = record['proposal'], seed['model'], seed['domain']
    prefix = read(seedpath.with_name('checked-prefix.json'))
    initial = read(seedpath.with_name('initial.json'))
    assembly = read(seedpath.with_name('result.json'))
    coldpath = S / 'cold-scoped-proposal-01/result.json'
    cold = read(coldpath)
    invpath = W / 'numerical-ci-qualification-20261230-02/source-review-01/data/inventory.json'
    inv = read(invpath)
    # Reuse this reviewer's previously retained exact arithmetic, never project code.
    oraclepath = O / 'margin_review_02.py'
    oracle = runpy.run_path(str(oraclepath))
    certificate = oracle['inspect'](seed, p)
    z = tuple(float.fromhex(x) for x in p['offset_hex'])
    base = tuple(float.fromhex(x)/g for x, g in zip(
        seed['baseline']['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'][:6],
        (10., 10., 10., .0001, .0001, .0001), strict=True))
    initial_norms = [math.hypot(*base[k:k+3]) for k in (0, 3)]
    scales = [max(1., x) for x in initial_norms]
    caps = [max(1., v-max(5.*noise, 4096.*math.ulp(v)))
            for v, noise in zip(initial_norms, m['noise'], strict=True)]
    matrix = [[x/scales[i//3] for x in row] for i, row in enumerate(m['fine'])]
    rhs = [x/scales[i//3] for i, x in enumerate(base)]
    residual = [b+dot(row, z) for row, b in zip(matrix, rhs, strict=True)]
    objective = dot(residual, residual)/2.
    gradient = [math.fsum(row[j]*v for row, v in zip(matrix, residual, strict=True)) for j in range(7)]
    exact_objective, _ = oracle['quadratic'](tuple(map(tuple, matrix)), tuple(rhs), tuple(map(F, z)))
    exact_gap = F(*map(int, p['certificate']['gap_fraction']))
    envelope = [0., 0.]
    uncertainty_complement = True
    for side, support in [('left', (0, 1, 2, 5)), ('right', (2, 3, 4, 5, 6))]:
        for j, values in enumerate(m['reference']['column_uncertainty'][side]):
            if j not in (3, 4, 6):
                uncertainty_complement &= values == [None, None]
            elif j in support:
                for k in range(2):
                    envelope[k] += values[k]*abs(z[j])
    forecasts = []
    for level in ('fine', 'coarse'):
        rounded = [b+dot(row, z) for row, b in zip(m[level], base, strict=True)]
        exact = [F(b)+sum((F(x)*F(t) for x, t in zip(row, z, strict=True)), F())
                 for row, b in zip(m[level], base, strict=True)]
        for block, gate in enumerate((10., .0001)):
            k = 3*block
            n = math.hypot(*rounded[k:k+3])
            lo, hi = math.nextafter(n, -math.inf), math.nextafter(n, math.inf)
            squared = sum((F(x)**2 for x in exact[k:k+3]), F())
            rounded_squared = sum((F(x)**2 for x in rounded[k:k+3]), F())
            error = sum((abs(F(a)-b) for a, b in zip(rounded[k:k+3], exact[k:k+3], strict=True)), F())
            lower_gain = F(math.nextafter(initial_norms[block], -math.inf))-F(hi)-error
            forecasts.append({'level': level, 'block': block,
                'reported_norm_matches_independent_float_evaluation': n == p[level+'_norms'][block],
                'rounded_residual_norm_inside_adjacent_float_squared_interval': F(lo)**2 <= rounded_squared <= F(hi)**2,
                'exact_affine_norm_inside_interval_with_residual_rounding_bound': (F(lo)-error)**2 <= squared <= (F(hi)+error)**2,
                'exact_original_unscaled_affine_cap_feasible': squared <= F(caps[block])**2,
                'residual_rounding_l1_bound_gate_units': float(error),
                'reported_forecast_gain_physical_units': gate*(initial_norms[block]-n),
                'lower_bound_on_forecast_gain_physical_units': float(F(gate)*lower_gain),
                'lower_bound_above_five_noise_physical_units': float(F(gate)*(lower_gain-5*F(m['noise'][block]))),
                'fine_five_noise_or_coarse_positive_progress_proved': lower_gain > (5*F(m['noise'][block]) if level == 'fine' else F())})
    T = [[float.fromhex(x) for x in row] for row in p['coordinate_transform_hex']]
    expectedT = [[.125 if i == j and i in (3, 4, 6) else 0. for j in range(7)] for i in range(7)]
    returns = p['solver_returns']
    ledger = []
    for i, row in enumerate(returns):
        rawpath = proposalpath.parent / f'return-{i:08d}.json'
        q = [float.fromhex(x) for x in row['coordinate_hex']]
        mapped = [dot(a, q) for a in T]
        jac = [dot(a, gradient) for a in zip(*T, strict=True)]
        ledger.append({'raw_return': descriptor(rawpath), 'raw_file_is_exact_canonical_ledger_row': rawpath.read_bytes() == encode(row),
            'transform_maps_raw_coordinates_to_original_offset': words(mapped) == p['original_offset_hex'],
            'transform_maps_raw_coordinates_to_certified_offset': words(mapped) == p['offset_hex'],
            'raw_objective_matches_independent_float_evaluation': row['raw_fun_hex'] == objective.hex(),
            'raw_jacobian_matches_independent_float_evaluation': row['raw_jac_hex'] == words(jac),
            'status': row['status'], 'success': row['success'], 'nit': row['nit'], 'nfev': row['nfev'], 'njev': row['njev'], 'maxiter': row['maxiter']})
    scope = {'kind': 'coordinate', 'axes': [3, 4, 6], 'radius_cap_normalized': .125, 'unmeasured_columns': 'undefined'}
    checks = {
        'seed_sha_matches_proposal_and_cold': sha(seedpath) == record['input_sha256'] == cold['input_sha256'],
        'proposal_head_is_published_parent_checkpoint': record['head'] == 'ea9676c41b8e8c8bee094aca5467e86aaec9e5b4',
        'record_sources_match_actual_current_inventory': record['sources'] == inv['inputs']['sources'],
        'record_runtime_matches_actual_inventory': record['runtime'] == inv['proposal_runtime'],
        'model_center_radius_exactly_match_checked_parent': seed['model'] == prefix['last_state']['model'] == initial['model'] and seed['center_hex'] == prefix['last_state']['center_hex'] == initial['center_hex'] and seed['radius_hex'] == prefix['last_state']['radius_hex'] == initial['radius_hex'] == (1.5).hex(),
        'scope_is_exact_and_no_full_control_claim': all(v == scope for v in [m['scope'], p['response_scope'], p['constraint_operands']['response_scope'], p['certificate']['response_scope']]) and p['certificate']['full_seven_control_optimality_claim'] is False,
        'both_blocks_open_and_caps_match': all(v > 1. for v in initial_norms) and caps == p['constraint_operands']['caps_gate_units'] and p['constraint_operands']['regime'] == 'joint-open',
        'noise_matches_admitted_model': m['noise'] == p['constraint_operands']['noise_gate_units'],
        'unchanged_radius_and_exact_frozen_complement': p['radius'] == 1.5 and all(z[j] == 0. for j in (0,1,2,5)) and all(abs(z[j]) <= .125 for j in (3,4,6)),
        'coordinate_transform_is_exact_measured_scope_box': T == expectedT,
        'objective_arithmetic_receipt_matches_independent_float_evaluation': p['arithmetic']['objective_hex'] == objective.hex() and p['arithmetic']['gradient_hex'] == words(gradient),
        'objective_and_lower_bound_match_exact_fraction_rounding': float(exact_objective) == p['certificate']['objective'] and float(exact_objective-exact_gap) == p['certificate']['lower_bound'],
        'selected_dual_witness_is_recorded_nonnegative_NNLS_return': len(p['dual_returns']) == 1 and p['dual_returns'][0]['method'] == 'active-nnls' and p['dual_returns'][0]['status'] == 'returned' and p['dual_returns'][0]['multipliers_hex'] == p['dual_multipliers_hex'] and all(float.fromhex(x)>=0. for x in p['dual_multipliers_hex']),
        'all_raw_returns_retained_and_no_extra_files': set(x.name for x in proposalpath.parent.iterdir()) == {'proposal.json'} | {f'return-{i:08d}.json' for i in range(len(returns))},
        'single_complete_trace_and_unchanged_safe_point': len(returns) == len(p['numerical_trace']) == 1 and p['numerical_trace'][0] == {'continue':False,'error':None,'offset_hex':p['offset_hex'],'phase':'complete','refusal':None} and p['numerical_refusal'] is None and p['original_offset_hex'] == p['offset_hex'],
        'solver_accounting_matches_raw_ledger': p['solver_calls'] == sum(x['nfev'] for x in returns) and p['solver_iterations'] == sum(x['nit'] for x in returns),
        'empirical_envelope_and_undefined_complement_match': envelope == p['uncertainty_screen']['column_envelope_gate_units'] and uncertainty_complement and p['uncertainty_screen']['formal_physical_bound'] is False and p['uncertainty_screen']['closed_block_margins_gate_units'] == [[None,None],[None,None]],
        'no_physical_execution_or_authority_claim': record['physical_validation'] is record['retained_execution_authorized'] is assembly['qualified'] is assembly['retained_execution_authorized'] is False and assembly['native_dispatches'] == assembly['optimizer_calls'] == cold['claims_consumed'] == cold['physical_integrations'] == 0,
    }
    manifestpath = R / 'docs/adr/experiments/0464/evidence/retained-members.json'
    manifest = read(manifestpath)
    bad_members = []
    for item in manifest['members']:
        target = manifestpath.parent / item['destination']
        original = Path(item['source'])
        if target.stat().st_size != item['bytes'] or sha(target) != item['sha256'] or sha(original) != item['sha256']:
            bad_members.append(item['destination'])
    docs = ['CURRENT_STATE.md','docs/adr/README.md','openspec/ROADMAP.md','openspec/changes/refine-physical-trajectory/design.md','openspec/changes/refine-physical-trajectory/proposal.md','openspec/changes/refine-physical-trajectory/tasks.md','docs/adr/0464-refine-open-block-solver-cushion-and-analytic-ci-oracle.md']
    broken = []; count = 0
    for name in docs:
        path = R/name
        for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', path.read_text()):
            parsed = urlsplit(target.strip('<>'))
            if parsed.scheme or not parsed.path:
                continue
            count += 1
            linked = path.parent / unquote(parsed.path)
            if not linked.exists():
                broken.append({'document':name,'target':target})
    result = {'schema':'ariadna-e47-independent-actual-proposal-review-v1',
        'method':'Exact Fraction certificate reconstruction, independent float/rounding/ledger arithmetic, byte hashing and local document reads only. No project imports, optimizer, native, ODE, claims or canonical writes.',
        'inputs':[descriptor(x) for x in [seedpath,proposalpath,coldpath,seedpath.with_name('result.json'),invpath,oraclepath]],
        'prior_overlap':'This reviewer authored the reused stdlib arithmetic helper and reviewed prior candidates/source interfaces, but did not author production changes, the actual saved proposal, handoff regression or successor scripts.',
        'checks':checks,'exact_certificate':certificate,'forecast_checks':forecasts,'raw_solver_ledger':ledger,
        'certificate_proof':'For convex f and g_i<=0 with lambda_i>=0, L(x)>=L(z)+s.(x-z). On the scoped box, min s.x=-sum width_j*abs(s_j), so f*>=L(z)-sum(width_j*abs(s_j)+s_j*z_j). The saved exact gap equals f(z) minus this weak bound. This needs neither unique optimum nor full rank.',
        'retained_packet':{'manifest':descriptor(manifestpath),'member_count':len(manifest['members']),'bytes':manifest['bytes'],'mismatches':bad_members},
        'documents':{'files':[descriptor(R/x) for x in docs],'local_link_count':count,'broken_local_links':broken,
            'semantic_findings':['Current documents still label new-source cold as pending although actual cold static/propose/check now passed; update status with that receipt and keep full/native Q, hosted CI and successor physical execution pending.','Design opening says changes only the solver cushion before describing the seed fix; qualify that as the numerical policy, since two production modules changed.']},
        'qualification_asserted':False,'physical_progress_asserted':False}
    result['numerical_checks_passed'] = all(checks.values()) and all(certificate[k] for k in ['exact_gap_matches_saved_fraction','objective_matches_saved_rounding','exact_feasible','all_dual_nonnegative','exact_inactive_complement_zero','passes_unchanged_certificate','represented_physical_domain_feasible','caps_match_saved']) and all(all(v for k,v in row.items() if k.endswith(('_evaluation','_interval','_bound','_feasible','_proved'))) for row in forecasts) and all(all(row[k] for k in ['raw_file_is_exact_canonical_ledger_row','transform_maps_raw_coordinates_to_original_offset','transform_maps_raw_coordinates_to_certified_offset','raw_objective_matches_independent_float_evaluation','raw_jacobian_matches_independent_float_evaluation']) for row in ledger)
    target = O/'actual-proposal-independent-06.json'
    with target.open('xb') as f:
        f.write(encode(result))
    print(json.dumps({'result':descriptor(target),'numerical_checks_passed':result['numerical_checks_passed'],'packet_mismatches':bad_members,'broken_local_links':broken,'local_links_checked':count,'gap':certificate['gap']},indent=2))


if __name__ == '__main__':
    main()

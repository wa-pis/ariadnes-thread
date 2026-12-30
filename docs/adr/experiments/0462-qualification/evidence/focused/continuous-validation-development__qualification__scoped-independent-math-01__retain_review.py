"""Retain the external read-only scoped math review and actual oracle process."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import time

root = Path(__file__).resolve().parents[2]
out = Path(__file__).resolve().parent
files = ['src/space_nav/research_e47/optimization.py', 'src/space_nav/research_e47/native_entry.py',
    'src/space_nav/research_e47/seed.py', 'src/space_nav/research_e47/parent_check.py',
    'src/space_nav/research_e47/model.py', 'src/space_nav/research_e47/validation.py',
    'src/space_nav/research_e47/policy.py', 'src/space_nav/research_e41/continuation.py',
    'tests/test_e47_optimization_scope.py', 'tests/test_e47_validation.py']
def pins():
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in files}
def write(name, value):
    (out / name).write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
before = pins()
started = time.monotonic()
argv = ['/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python', '-IB', str(out / 'check_support.py')]
with (out / 'oracle-02.stdout').open('xb') as stdout, (out / 'oracle-02.stderr').open('xb') as stderr:
    process = subprocess.Popen(argv, stdout=stdout, stderr=stderr)
    _, status, usage = os.wait4(process.pid, 0)
    process.returncode = os.waitstatus_to_exitcode(status)
result = {'argv': argv, 'returncode': process.returncode, 'raw_wait_status': status,
    'elapsed_s': time.monotonic() - started, 'cpu_s': usage.ru_utime + usage.ru_stime,
    'maximum_rss_bytes': usage.ru_maxrss, 'sources_before': before, 'sources_after': pins(),
    'canonical_writes': 0, 'native_dispatches': 0, 'claims_consumed': 0}
write('oracle-02.process.json', result)
assert process.returncode == 0 and before == pins()
report = {
    'schema': 'ariadna-e47-scoped-independent-math-review-v1',
    'review_scope': ['optimization.py coordinate scope/cap/box lower bound',
        'native_entry.py initial actions and physical-dispatch path', 'declared partial response contract'],
    'authorship_disclosure': {
        'implemented_by_reviewer': ['model.py', 'validation.py', 'policy.py', 'shared continuation.py hooks', 'tests/test_e47_validation.py'],
        'independent_implementation_review': ['optimization.py', 'native_entry.py', 'seed.py terminal adapter'],
        'not_independent_of_own_model_contract': True},
    'sources': before,
    'source_bytes_stable_during_oracle': True,
    'mathematics': {
        'passed': True,
        'claim': 'Restricted affine convex problem with exact represented binary64 operands, not a nonlinear physical optimum',
        'box': 'h_j=min(global_rho,measured_fine_width) for measured axes; h_j=0 otherwise',
        'lower_bound': 'L(z)-sum_j(h_j*abs(dL_j)+dL_j*z_j)',
        'why_valid': 'For nonnegative multipliers and convex objective/constraints, every feasible x has f(x)>=L(x)>=L(z)+gradL(z).(x-z). Minimize the affine support over the declared fixed-coordinate box.',
        'inactive_gradient': 'Inactive gradients may be nonzero, but their support contribution is zero because x_j=z_j=0. The full gradient is retained separately; projected stationarity is labeled.',
        'feasibility': 'Exact rational domain linear rows, fine/coarse block quadratics and scoped box checked; represented Domain.feasible and predicted scalar caps checked separately before dispatch.',
        'physical_rank': None, 'full_seven_control_optimality_claim': False, 'rank_six_required': False,
        'oracle_cases': 12, 'oracle_feasible_grid_points': 8748,
        'oracle_exact_reduced_lower_matches': True},
    'preserved_gates': {
        'both_resolutions_closed_caps': 'Position and speed closed blocks independently use 1-5*noise and active-column empirical uncertainty margins.',
        'joint_open': 'Every open block remains independently useful, with the original strict fine reduction screen and coarse cap; objective decrease alone cannot authorize dispatch.',
        'native': 'Only existing FullObservations preparation/profile/native evidence engine dispatches; T2 gate, conditional T3, paired full profiles, mass/reserve/capture and unreset terminal checks remain required.',
        'ownership': 'Current receipt/source/runtime/standing grant, actual supervisor ownership and per-Q active/permanent claim gates remain required before physical dispatch.'},
    'initial_actions': {
        'historical_first_q': 'Frozen-proposal only; first-experiment policy retained.',
        'continuous_validation': 'Accepted state/pair/profile/radius and exact selected plan checked by entry and common controller initial hook. Bad unscoped model is never globally admitted. Plan durable before probes and descriptor rechecked in cold refresh replay.',
        'continuous_terminal': 'Closed genuine E47 parent pair requires explicit terminal plan. Imported actual forward prefix is reserved for new unreset arrival, never inserted into fresh observation cache.'},
    'refusal_scope': {
        'no_useful_right_span': 'restricted-subspace-refusal carries response_scope and explicitly denies full-seven-control optimality.',
        'numerical_failure': 'Numerical/certificate refusal is not proof of physical infeasibility.',
        'represented_domain_refusal': 'Candidate-specific represented domain failure, not proof every seven-control direction is infeasible.'},
    'meaningful_existing_oracles': [
        'Closed-form z3 box optimum; other active columns add nonnegative squares.',
        'Exact rank-one rational dual .5 optimum with nonzero inactive full gradient.',
        'Symmetric closed position/speed cases controlled by coarse cap.',
        'Fine-width cap min(global,fine) analytic optimum and exact frozen complement.',
        'Cold import-blocked scope/transform/offset/uncertainty tampering refusals.'],
    'resolved_finding': {
        'id': 'S1',
        'finding': 'Signed derivative pairs alone miss a constant fresh-forward left-endpoint displacement relative to imported accepted-center left endpoint.',
        'resolution': 'All fresh right-only probe left endpoints are screened against accepted baseline using retained endpoint noise plus arithmetic allowance. A constant-shift counterexample keeps all signed columns unchanged and is refused. Even responses retained; no curvature-bound claim.',
        'qualification': 'qualification/validation-model/attempt-04:116 passed,5 deselected; Ruff passed. This code is authored by reviewer and requires complementary peer review.'},
    'open_findings': [],
    'limits': [
        'Reviewer authored model/validation/controller code; root/optimization peer reviews complement this report.',
        'Fine-width local cap is an empirical action restriction, not a curvature/error bound.',
        'This artifact performs no native integration, creates no actual candidate controls and claims no physical success, rank or whole-generation qualification.',
        'A still-admitted scoped model after no-useful-direction refusal cannot request broader coverage by pretending it is unadmitted; an explicit coverage-expansion action remains prospective if actual data require it.',
        'Full new-generation cold/native/full-suite/Q qualification and publication are not established by these focused checks.',
        'Native entry remained under root development; report applies only to exact pinned source bytes, and subsequent changes require a narrow delta review.'],
    'status': 'passed_for_pinned_scoped_mathematics_and_read_entry_contract',
    'physical_validation': False}
write('review.json', report)
members = {str(path.relative_to(out)): {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
    'bytes': path.stat().st_size} for path in sorted(out.iterdir()) if path.is_file() and path.name != 'members.json'}
write('members.json', {'schema': 'ariadna-e47-scoped-independent-review-members-v1', 'members': members})
print(json.dumps({'review': str(out / 'review.json'), 'sha256': hashlib.sha256((out / 'review.json').read_bytes()).hexdigest(),
    'oracle_returncode': process.returncode, 'sources_stable': before == pins()}))

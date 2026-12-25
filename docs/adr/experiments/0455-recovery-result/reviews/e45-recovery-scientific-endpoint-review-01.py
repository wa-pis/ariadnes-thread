"""Limited saved-endpoint algebra only; no project or scientific imports."""
from decimal import Decimal, localcontext
from fractions import Fraction
import gzip
import hashlib
import json
import math
from pathlib import Path

REPO = Path('/Users/agrudin/dev/my/ariadna')
RUN = Path('/private/tmp/ariadna-e45-recovery-retained-20261225/run')
OUT = Path('/private/tmp/ariadna-practical-m3-20261225/e45-recovery-scientific-endpoint-review-01.json')
PRIOR = OUT.parent / 'e41-saved-review-20261225-c.json'
hashes = {}
checks = {}


def read(path: Path, *, compressed: bool = False) -> dict:
    raw = path.read_bytes()
    hashes[str(path)] = hashlib.sha256(raw).hexdigest()
    return json.loads(gzip.decompress(raw) if compressed else raw)


def difference(a: list[str], b: list[str]) -> dict:
    delta = [Fraction(float.fromhex(x))-Fraction(float.fromhex(y)) for x, y in zip(a, b, strict=True)]
    with localcontext() as context:
        context.prec = 100
        norms = []
        for block in (delta[:3], delta[3:6]):
            square = sum((x*x for x in block), Fraction(0))
            norms.append((Decimal(square.numerator)/Decimal(square.denominator)).sqrt())
    return {'position_m': float(norms[0]), 'speed_m_s': float(norms[1]),
            'mass_kg': float(abs(delta[6])), 'decimal100_position_m': str(norms[0]),
            'decimal100_speed_m_s': str(norms[1]), 'exact_signed_components': list(map(str, delta)),
            'signed_hex': [float(x).hex() for x in delta]}


def comparison_matches(actual: dict, stored: dict) -> bool:
    # The existing profile comparator uses math.dist. Allow only its last ULP
    # versus the independently correctly rounded exact-operand Decimal norm.
    return all(abs(actual[key]-stored[saved]) <= math.ulp(stored[saved])
               for key, saved in [('position_m', 'position_m'), ('speed_m_s', 'velocity_m_s'), ('mass_kg', 'mass_kg')])


def gates(value: dict) -> bool:
    return all(value[key] <= bound for key, bound in LIMITS.items())


LIMITS = {'position_m': 10.0, 'speed_m_s': 0.0001, 'mass_kg': 0.000001}
prior = read(PRIOR)
checks['prior_review_hash'] = hashes[str(PRIOR)] == '4b01ec2c800f84b06f3feef6457f14224847bb2d716aa817069802b3f5b44821'
process = read(RUN/'process.json')
result = read(RUN/'result.json')
base = read(RUN/'base.json')
checks['base_process_pin'] = hashes[str(RUN/'base.json')] == process['digests']['base.json']
checks['result_process_pin'] = hashes[str(RUN/'result.json')] == process['digests']['result.json']
checks['saved_complete_result'] = result['complete'] is True and result['first_error'] is None and result['attempted_arcs'] == 8796
checks['candidate'] = base['seed']['candidate_id'] == 'd0004-t0001'
roles = {}
for role, case in [('T2', 30), ('T3', 31)]:
    index_path = RUN/role/'indices/segment-00004397.json'
    current = read(index_path)
    rel = str(index_path.relative_to(RUN))
    checks[role+'_final_index_process_pin'] = hashes[str(index_path)] == process['digests'][rel]
    old_dir = REPO/f'docs/adr/experiments/0445/campaign/observations/case-{case:08d}'
    old = read(old_dir/'observation.json')
    reverse = read(old_dir/'pair/right/arc.json.gz', compressed=True)
    for path in (old_dir/'observation.json', old_dir/'pair/right/arc.json.gz'):
        checks[role+'_unchanged_'+path.name] = hashes[str(path)] == prior['source_sha256'][str(path)]
    endpoint, decision = current['endpoint'], current['decision']
    left, right = endpoint['end'], reverse['end']
    checks[role+'_recorded_endpoint'] = (current['index'] == decision['index'] == 4397 and decision['accepted'] is True
        and endpoint['complete'] is True and endpoint['sample']['vehicle'] == left
        and endpoint['sample']['epoch'] == endpoint['segment']['end_epoch_tdb_s_hex'] == old['epoch']
        and endpoint['native_epochs'][-1] == {'actual': old['epoch'], 'scheduled': old['epoch']})
    checks[role+'_original_reverse_endpoint'] = right == old['right_state_hex'] and reverse['entry'] == old['cutoff']
    seam = difference(left, right)
    reported = decision['reverse_oracle']['residual']
    checks[role+'_reported_seam'] = (all(seam[k] == reported[k] for k in LIMITS)
        and seam['signed_hex'] == reported['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'])
    reference = difference(left, old['left_state_hex'])
    checks[role+'_reported_reference_comparison'] = comparison_matches(reference, decision['archived_reference_comparison'])
    checks[role+'_same_profile_reference_gates'] = gates(reference) and decision['archived_reference_comparison']['passed'] is True
    checks[role+'_strict_seam_remains_open'] = not gates(seam) and decision['reverse_oracle']['seam_pass'] is False
    current_profile = result['profiles'][0 if role == 'T2' else 1]
    old_command = reverse['capture']['admissions'][0]['command_sha256']
    checks[role+'_same_recorded_command_digest'] = current_profile['row']['capture']['admissions'][0]['command_sha256'] == old_command
    common = decision['reverse_oracle']['common_cutoff7_hex']
    reserve = float(Fraction(float.fromhex(common[-1]))-Fraction(float.fromhex(base['seed']['dry_mass_kg_hex'])))
    checks[role+'_common_cutoff_and_reserve'] = (common == reverse['entry'] and reserve == decision['reverse_oracle']['cutoff_reserve_kg'] == 189.25153835915376)
    roles[role] = {'left7_hex': left, 'unchanged_reverse_ignition7_hex': right, 'original_left7_hex': old['left_state_hex'],
        'epoch_tdb_s_hex': old['epoch'], 'shared_trial': old['trial'], 'command_sha256': old_command,
        'common_cutoff7_hex': common, 'cutoff_reserve_kg': reserve, 'seam': seam,
        'reported_seam': reported, 'same_profile_old_reference_difference': reference,
        'reported_old_reference_comparison': decision['archived_reference_comparison'],
        'seam_norm_difference_from_original_m_and_m_s': {k: seam[k]-old['residual'][k] for k in ('position_m', 'speed_m_s')}}

profile_difference = difference(roles['T3']['left7_hex'], roles['T2']['left7_hex'])
t3_index = json.loads((RUN/'T3/indices/segment-00004397.json').read_bytes())
checks['reported_T2_T3_full7_comparison'] = comparison_matches(profile_difference, t3_index['decision']['comparison'])
checks['T2_T3_full7_profile_gates'] = gates(profile_difference) and t3_index['decision']['comparison']['passed'] is True
checks['common_frozen_T2_cutoff'] = roles['T2']['common_cutoff7_hex'] == roles['T3']['common_cutoff7_hex']
trial = roles['T2']['shared_trial']
checks['same_original_accepted_trial'] = trial == roles['T3']['shared_trial']
cutoff_mass = float.fromhex(roles['T2']['left7_hex'][-1])-float.fromhex(base['mass_rate'])*(float.fromhex(trial['epochs'][4])-float.fromhex(trial['epochs'][3]))
checks['fresh_T2_reproduces_common_cutoff_mass'] = cutoff_mass.hex() == roles['T2']['common_cutoff7_hex'][-1]
report = {'schema': 'ariadna-limited-e45-endpoint-algebra-v1', 'passed': all(checks.values()), 'checks': checks,
    'scope': 'Only final T2/T3 indices, base/result/process and original case30/31 endpoint files. Reuses prior 399-file E41 authentication; no whole old-archive rehash, full-data audit, project/scientific import, propagation, receipt or consumed audit invocation.',
    'full_maintained_cold_audit_gate': 'PENDING; separate root-owned process not assessed by this limited review',
    'limits_inclusive_SI': LIMITS, 'profile_norm_comparison_rounding_allowance': 'one ULP only, because original profile comparator uses math.dist',
    'profiles': roles, 'T2_T3_left_full7_difference': profile_difference, 'reported_T2_T3_comparison': t3_index['decision']['comparison'],
    'run_resources_saved': {k: v for k, v in process.items() if k != 'digests'},
    'outer_timing_supplied_by_root': {'wall_s': 1106.09, 'user_s': 1019.72, 'system_s': 73.35, 'rss_bytes': 1345060864},
    'interpretation': 'A same-command numerical baseline with small profile/reference differences. The tiny seam changes are numerical-method differences, not accepted control improvement. Seam and orbit closure and independent physical validation remain false; no new optimization is assessed.',
    'physical_validation': False, 'target_closure': False, 'accepted_control_changes': 0,
    'source_sha256': hashes, 'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
with OUT.open('x') as output:
    json.dump(report, output, indent=2, sort_keys=True)
    output.write('\n')
print(json.dumps({'report': str(OUT), 'sha256': hashlib.sha256(OUT.read_bytes()).hexdigest(),
    'passed': report['passed'], 'failed_checks': [k for k, v in checks.items() if not v],
    'seams': {r: {k: roles[r]['seam'][k] for k in LIMITS} for r in roles},
    'reference_differences': {r: {k: roles[r]['same_profile_old_reference_difference'][k] for k in LIMITS} for r in roles},
    'T2_T3_difference': {k: profile_difference[k] for k in LIMITS}}, indent=2))

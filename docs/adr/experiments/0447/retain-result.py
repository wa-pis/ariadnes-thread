import datetime
from fractions import Fraction
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

repo = Path('/Users/agrudin/dev/my/ariadna')
source = Path('/private/tmp/ariadna-e42-capture-wqhsl3ja')
dest = repo / 'docs/adr/experiments/0447'
head = '19e3b38064edebe98212d762228ae1949981de66'
qpin = '5ea6bdfd94e7ff6978a2519069ae16871956e298af7fdc62c062c2ef6c0fc0fd'
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def emit(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo).decode().strip() == head
assert subprocess.check_output(['git', 'status', '--porcelain=v1', '--untracked-files=all'], cwd=repo) == b''
assert not dest.exists()
process = read(source / 'run/process.json')
audit = read(source / 'run/audit.json')
result = read(source / 'run/result.json')
run = read(source / 'run-invocation.json')
cold = read(source / 'audit-invocation.json')
assert process['status'] == 'returned' and run['exit_code'] == 0
assert cold['first_error'] is None and not cold['forbidden_import_attempts'] and not cold['forbidden_imported_modules']
assert audit['artifact_valid'] is True and audit['capture_complete'] is True
assert audit['outcome'] == 'epoch-refusal-captured'
assert audit['scientific_assessment_complete'] is True
assert result['prefix_match'] is True and result['attempted_arcs'] == 2
assert result['row']['error']['stage'] == 'day-coast'
assert audit['target_closure'] is False and audit['physical_validation'] is False
assert sha(source / 'run/qualification.json') == qpin
for name, pin in process['digests'].items():
    assert sha(source / 'run' / name) == pin, name
assert process['retained_bytes'] == sum((source / 'run' / name).stat().st_size for name in process['digests'])
witness = read(source / 'run/epoch-capture/epoch-check-00000005.json')
actual, expected = (witness['operands'][key] for key in ('actual', 'expected'))
a = Fraction(actual['full_periods']*3600) + Fraction(float.fromhex(actual['seconds_into_period_hex']))
e = Fraction(expected['full_periods']*3600) + Fraction(float.fromhex(expected['seconds_into_period_hex']))
delta = a-e
assert delta == Fraction(1, 2**41)
assert witness['results']['equal']['value'] is False
assert witness['results']['projected']['hex'] == witness['scheduled']['hex']
assert list(witness['predicates']) == ['equal_is_not_true']
assert witness['predicates']['equal_is_not_true']['value'] is True
assert all(c['artifact_valid'] is True and c['capture_complete'] is True and c['exact_witness_valid'] is True for c in audit['checks'])
assert [c['epoch_gate_passed'] for c in audit['checks']] == [True]*5+[False]
assert Fraction(audit['checks'][-1]['witnesses']['mathematical_actual_minus_expected_s']) == delta
assert Fraction(audit['checks'][-1]['witnesses']['native_difference']['total_s_rational']) == delta
old = repo / 'docs/adr/experiments/0445/campaign/observations/case-00000039/pair/left/arc-0.json.gz'
new = source / 'run/flight/arc-0.json.gz'
assert json.loads(gzip.decompress(old.read_bytes())) == json.loads(gzip.decompress(new.read_bytes()))
source_files = sorted(p for p in source.rglob('*') if p.is_file())
# This retention helper is included verbatim; nothing in the source tree is altered.
dest.mkdir()
for path in source_files:
    target = dest / path.relative_to(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, target)
reviews = dest / 'reviews'
reviews.mkdir()
for name, path in {
    'static-admission.txt': Path('/private/tmp/e42-capture-static-review.txt'),
    'factual.txt': Path('/private/tmp/e42-result-factual-review.txt'),
    'numerical.txt': Path('/private/tmp/e42-result-numerical-review.txt'),
    'numerical.json': Path('/private/tmp/e42-result-numerical-review.json'),
}.items():
    assert path.is_file(), path
    shutil.copyfile(path, reviews / name)
pins = {p.relative_to(dest).as_posix(): {'sha256': sha(p), 'bytes': p.stat().st_size}
        for p in sorted(dest.rglob('*')) if p.is_file()}
emit(dest / 'retention.json', {
    'schema': 'ariadna-e42-retention-v1', 'measured_revision': head,
    'source_directory': str(source), 'qualification_sha256': qpin,
    'files': pins, 'file_count': len(pins), 'retained_bytes': sum(p['bytes'] for p in pins.values()),
    'source_files_modified': False, 'retained_run_dispatches': 1, 'cold_audit_dispatches': 1,
})
emit(repo / 'docs/adr/experiments/0447-native-epoch-outcome.json', {
    'schema': 'ariadna-e42-native-epoch-outcome-v1', 'stage': 'E42.3',
    'measured_revision': head, 'qualification_sha256': qpin,
    'process_exit_code': 0, 'cold_audit_exit_code': 0,
    'retained_run_dispatches': 1, 'cold_audit_dispatches': 1,
    'attempted_arcs': 2, 'complete_arcs': 1, 'partial_arcs': 1,
    'prefix_match': True, 'raw_epoch_checks': 6, 'passed_epoch_checks': 5,
    'artifact_valid': True, 'capture_complete': True,
    'scientific_assessment_complete': True, 'outcome': audit['outcome'],
    'first_original_error': result['row']['error'],
    'failed_epoch_check': {'ordinal': 5, 'arc': 'day-coast', 'boundary': 'end',
        'original_failed_predicate': 'equal_is_not_true', 'componentwise_native_equal': False,
        'actual': actual, 'expected': expected,
        'mathematical_actual_minus_expected_s': str(delta),
        'native_difference_s_rational': str(delta), 'native_rounding_error_s_rational': '0',
        'native_offset_s_hex': witness['results']['offset']['hex'],
        'actual_projection_tdb_s_hex': witness['results']['projected']['hex'],
        'scheduled_tdb_s_hex': witness['scheduled']['hex'],
        'later_original_predicates_evaluated': False},
    'units': {'state': 'SI', 'epoch': 'TDB seconds since J2000', 'origin': 'SSB', 'orientation': 'J2000'},
    'resources': {'process_elapsed_s': process['elapsed_s'], 'process_cpu_s': process['cpu_s'],
        'process_retained_bytes_before_process_and_audit': process['retained_bytes'],
        'process_files_before_process_and_audit': process['files'],
        'maximum_process_resident_set_size_darwin_bytes': process['maximum_resident_set_size'],
        'invocation_elapsed_s': run['elapsed_s'], 'invocation_user_cpu_s': run['child_user_cpu_s'],
        'invocation_system_cpu_s': run['child_system_cpu_s'],
        'cold_audit_elapsed_s': cold['elapsed_s'], 'cold_audit_cpu_s': cold['cpu_s'],
        'cold_audit_maximum_resident_set_size_darwin_bytes': cold['maximum_resident_set_size_darwin_bytes'],
        'native_ephemeris_query_count': None,
        'query_count_status': 'not instrumented; two arcs do not establish native query count',
        'preflight_elapsed_s': None, 'preflight_elapsed_status': 'not independently timed',
        'preflight_resources': read(source / 'preflight.json')['resources']},
    'cold_forbidden_import_attempts': cold['forbidden_import_attempts'],
    'cold_forbidden_imported_modules': cold['forbidden_imported_modules'],
    'stderr': {'run': 'one preserved TudatPy mass-rate deprecation warning',
        'preflight': 'empty', 'audit': 'empty'},
    'automatic_retry': False, 'scientific_thresholds_changed': False,
    'target_closure': False, 'physical_validation': False,
    'historical_case39_exact_operand_attribution': False,
    'upstream_creation_cause_established': False, 'epoch_refusal_accepted_as_success': False,
    'e41_last_accepted_case': 'case-00000030',
    'retention_path': '0447/retention.json', 'retention_sha256': sha(dest / 'retention.json'),
    'runtime_suites_rerun': False,
    'verification_basis': 'unchanged qualified sources; exact saved evidence checks, independent cold audit and two read-only reviews',
})
print(json.dumps({'files':len(pins), 'bytes':sum(p['bytes'] for p in pins.values()),
    'outcome_sha256':sha(repo / 'docs/adr/experiments/0447-native-epoch-outcome.json')}, indent=2))

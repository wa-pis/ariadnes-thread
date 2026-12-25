"""Read immutable Git blobs and saved E45 refusal evidence, using stdlib only.

This does not import, execute or replay project/native/test/admission/audit code.
Tuple restoration below is an explicitly source-inferred synthetic experiment.
Only this script's external report and supplied stdout/stderr are written.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

REPO = Path('/Users/agrudin/dev/my/ariadna')
EVIDENCE = Path('/private/tmp/ariadna-e45-retained-2a57e25-20261225')
OUT = Path(__file__).resolve().parent
HEAD = '604e155adc3dd5a4b22b68d849668072650c402c'
Q_SHA = 'bee4c0399c2dca8c9d1ee38b062f4ebf01fa22c9d84275beef3352187079271c'
HISTORICAL = 'docs/adr/experiments/0445/campaign/observations/case-00000030/context.json'
CHECKS = []


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    # Exact spelling of maintained tnw_refusal_contract.encode, not imported.
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key: ' + key)
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def read(name):
    return decode((EVIDENCE / name).read_bytes())


def blob(path):
    return subprocess.check_output(['git', '-C', str(REPO), 'show', HEAD + ':' + path])


def check(name, passed, detail=None):
    row = {'name': name, 'passed': bool(passed)}
    if detail is not None:
        row['detail'] = detail
    CHECKS.append(row)


def diff_paths(a, b, path=''):
    result = []
    if type(a) is not type(b):
        result.append({'path': path or '/', 'actual_type': type(a).__name__,
                       'historical_type': type(b).__name__})
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(a.keys() | b.keys()):
            child = path + '/' + key.replace('~', '~0').replace('/', '~1')
            if key not in a or key not in b:
                result.append({'path': child, 'missing': 'actual' if key not in a else 'historical'})
            else:
                result.extend(diff_paths(a[key], b[key], child))
    elif isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            result.append({'path': path, 'actual_length': len(a), 'historical_length': len(b)})
        for index, (left, right) in enumerate(zip(a, b)):
            result.extend(diff_paths(left, right, path + '/' + str(index)))
    elif a != b:
        result.append({'path': path or '/', 'actual': a, 'historical': b})
    return result


def filtered_manifest(base):
    return {k: v for k, v in base['manifest'].items()
            if k not in {'head', 'sources', 'qualification_sha256'}}


def resources(base):
    return {k: v for k, v in base['seed']['resources'].items()
            if k not in {'source_sha256', 'qualification_sha256'}}


def source_evidence(path, needles):
    raw = blob(path)
    text = raw.decode('utf-8')
    return {'path': path, 'head': HEAD, 'sha256': sha(raw),
            'matching_lines': [{'line': number, 'text': line}
                               for number, line in enumerate(text.splitlines(), 1)
                               if any(needle in line for needle in needles)]}


def time_record(raw):
    text = raw.decode('utf-8')
    record = {}
    for name in ('real', 'user', 'sys'):
        match = re.search(r'^' + name + r'\s+([0-9.]+)$', text, re.MULTILINE)
        if match:
            record[name + '_s'] = float(match.group(1))
    for name in ('maximum resident set size', 'peak memory footprint'):
        match = re.search(r'^\s*([0-9]+)\s+' + name + r'$', text, re.MULTILINE)
        if match:
            record[name.replace(' ', '_') + '_bytes'] = int(match.group(1))
    return record


def main():
    check('isolated_bytecode_disabled_stdlib_reader', sys.flags.isolated and sys.flags.dont_write_bytecode)
    root = EVIDENCE / 'run'
    members = sorted(root.iterdir(), key=lambda p: p.name)
    files = {p.name: {'bytes': p.stat().st_size, 'sha256': sha(p.read_bytes())}
             for p in members if p.is_file()}
    directories = [p.name for p in members if p.is_dir()]
    check('exactly_five_regular_files_no_arc_profile_or_other_directories',
          set(files) == {'base.json', 'first-error.json', 'process.json', 'qualification.json', 'request.json'}
          and not directories and len(members) == 5 and not any(p.is_symlink() for p in members))
    process, request, base = (read('run/' + p + '.json') for p in ('process', 'request', 'base'))
    error, q, old = read('run/first-error.json'), read('run/qualification.json'), decode(blob(HISTORICAL))
    check('process_error_and_exact_original_first_error', process['status'] == 'process-error'
          and error == {'type': 'ValueError', 'message': 'E37: E45 physical resources changed'})
    check('four_process_pins_match_actual_bytes_and_no_unpinned_preprocess_files',
          process['digests'] == {name: row['sha256'] for name, row in files.items() if name != 'process.json'})
    pinned_bytes = sum(row['bytes'] for name, row in files.items() if name != 'process.json')
    check('process_retained_bytes_exactly_preprocess_files', process['retained_bytes'] == pinned_bytes == 952795)
    check('fivefile_total_including_final_process_json', sum(row['bytes'] for row in files.values()) == 953341)
    q_raw = (root / 'qualification.json').read_bytes()
    check('qualification_exact_recorded_pin_and_committed_authority', sha(q_raw) == Q_SHA
          == request['qualification_sha256'] and q_raw == blob(request['qualification_path']))
    check('head_stage_and_method_are_exact', request['qualified_head'] == HEAD == base['manifest']['head']
          and request['stage'] == 'E45.3' and request['method_id'] == 'hour-checkpoint-ignition-rebaseline-v1')
    check('manifest_runtime_and_164_source_map_match_Q_exactly',
          {k: base['manifest'][k] for k in ('runtime', 'sources')} == q['inputs']
          and len(q['inputs']['sources']) == 164)
    source_mismatches = {path: {'expected': pin, 'actual': sha(blob(path))}
                         for path, pin in q['inputs']['sources'].items() if sha(blob(path)) != pin}
    check('all_164_scientific_source_blobs_match_qualified_604_authority', not source_mismatches)
    collectors = q['collector_source_sha256']
    collector_mismatches = {path: {'expected': pin, 'actual': sha(blob(path))}
                            for path, pin in collectors.items() if sha(blob(path)) != pin}
    check('both_collector_blobs_match_qualified_604_authority', len(collectors) == 2 and not collector_mismatches)
    check('source_compatibility_new8_subset_and_full164_digest_match_manifest',
          len(request['source_compatibility']['new']) == 8
          and all(q['inputs']['sources'].get(path) == pin
                  for path, pin in request['source_compatibility']['new'].items())
          and request['source_compatibility']['new_sources_sha256'] == sha(encode(q['inputs']['sources']))
          and request['source_compatibility']['reviewed'] is True)
    check('saved_mass_runtime_tangent_and_cutoff_match_correct_accepted_T2_context',
          all(base[k] == old[k] for k in ('saved', 'mass_rate', 'runtime_tangent', 'cutoff')))
    seed_excluded = {'resources', 'resources_sha256'}
    check('physical_seed_matches_correct_accepted_T2_context',
          {k: v for k, v in base['seed'].items() if k not in seed_excluded}
          == {k: v for k, v in old['seed'].items() if k not in seed_excluded})
    resource_diffs = diff_paths(resources(base), resources(old), '/seed/resources')
    manifest_diffs = diff_paths(filtered_manifest(base), filtered_manifest(old), '/manifest')
    check('zero_saved_JSON_differences_after_exact_allowed_resource_and_manifest_filters',
          not resource_diffs and not manifest_diffs)
    force_sha = sha(encode(base['manifest']['forces']))
    check('fresh_and_historical_force_canonical_bytes_match_exact_resource_fingerprint',
          force_sha == sha(encode(old['manifest']['forces']))
          == base['seed']['resources']['force_resources_sha256']
          == old['seed']['resources']['force_resources_sha256'])

    # Synthetic restoration follows declared dataclass field types in exact HEAD.
    # It is not a measurement of the failed Python process's unsaved objects.
    inferred = deepcopy(base)
    forces = inferred['manifest']['forces']
    forces['srp']['occulting_bodies'] = tuple(forces['srp']['occulting_bodies'])
    for surface in forces['collision']['surfaces']:
        for key in ('expected_radius_vector_m', 'actual_radius_vector_m'):
            surface[key] = tuple(surface[key])
    forces['collision']['surfaces'] = tuple(forces['collision']['surfaces'])
    type_diffs = diff_paths(filtered_manifest(inferred), filtered_manifest(old), '/manifest')
    check('source_inferred_synthetic_restoration_has_exactly_18_type_only_differences',
          len(forces['collision']['surfaces']) == 8 and len(type_diffs) == 18
          and all(set(row) == {'path', 'actual_type', 'historical_type'}
                  and row['actual_type'] == 'tuple' and row['historical_type'] == 'list' for row in type_diffs))
    check('source_inferred_synthetic_original_raw_manifest_equality_refuses',
          filtered_manifest(inferred) != filtered_manifest(old))
    check('same_synthetic_operands_have_exact_canonical_manifest_equality',
          encode(filtered_manifest(inferred)) == encode(filtered_manifest(old)))
    mutated = deepcopy(inferred)
    mutated['manifest']['forces']['collision']['surfaces'][0]['guard_radius_m'] += 1.0
    check('canonical_manifest_comparison_still_detects_synthetic_physical_value_change',
          encode(filtered_manifest(mutated)) != encode(filtered_manifest(old)))

    logs = {}
    for name in ('preflight.stdout', 'preflight.stderr', 'run.stdout', 'run.stderr',
                 'audit.stdout', 'audit.stderr', 'audit-import-guard.json',
                 'e45-retained-cold-audit-guard-v2.py', 'before-sole-retained-dispatch.json'):
        raw = (EVIDENCE / name).read_bytes()
        logs[name] = {'bytes': len(raw), 'sha256': sha(raw)}
    run_stderr = (EVIDENCE / 'run.stderr').read_bytes()
    audit_stderr = (EVIDENCE / 'audit.stderr').read_bytes()
    check('run_stderr_records_exact_original_exception_and_preprofile_admit_stack',
          b'ValueError: E37: E45 physical resources changed' in run_stderr
          and b'ignition_workflow.py' in run_stderr and b'in collect' in run_stderr)
    check('audit_stderr_records_expected_incomplete_process_refusal',
          b'ValueError: E37: E45 process incomplete or evidence changed' in audit_stderr
          and b'e45-retained-cold-audit-guard-v2.py' in audit_stderr)
    guard = read('audit-import-guard.json')
    check('audit_guard_reports_no_blocked_or_loaded_scientific_imports',
          guard['blocked_import_attempts'] == [] and guard['loaded_scientific_modules'] == []
          and set(guard['forbidden_roots']) == {'numpy', 'scipy', 'spiceypy', 'tudatpy'}
          and guard['isolated_process'] is True and guard['bytecode_writes'] is False
          and guard['maintained_entry_returned'] is False
          and guard['mode'] == 'audit' and guard['selector'] == '--ignition-rebaseline')
    check('no_successful_maintained_audit_artifact_published', not (EVIDENCE / 'run-audit.json').exists())
    before = read('before-sole-retained-dispatch.json')
    check('saved_immediate_before_record_reports_zero_prior_run_and_audit_attempts',
          before['retained_run_attempts_before_dispatch'] == 0
          and before['retained_audit_attempts_before_dispatch'] == 0)
    claim_records = {}
    for kind, path in before['claims'].items():
        raw = Path(path).read_bytes()
        record = decode(raw)
        claim_records[kind] = {'path': path, 'bytes': len(raw), 'sha256': sha(raw), 'record': record}
        check('consumed_' + kind + '_claim_matches_original_Q_and_run_root',
              record == {'kind': kind, 'output': str(root), 'qualification_sha256': Q_SHA})
    check('exactly_original_run_and_audit_claims_were_observed', set(claim_records) == {'run', 'audit'})
    observed_times = {'run': time_record(run_stderr), 'audit': time_record(audit_stderr)}
    check('both_outer_time_records_complete',
          all(set(row) >= {'real_s', 'user_s', 'sys_s', 'maximum_resident_set_size_bytes',
                           'peak_memory_footprint_bytes'} for row in observed_times.values()))
    check('outer_run_rss_matches_inner_final_process_rss',
          observed_times['run']['maximum_resident_set_size_bytes'] == process['maximum_resident_set_size'])

    sources = [
        source_evidence('src/space_nav/research_native_epoch/ignition_contract.py',
                        ['def _reference', 'case = 30', 'campaign/observations', '"original_base":']),
        source_evidence('src/space_nav/research_native_epoch/ignition_audit.py',
                        ['def admit', 'old = bundle["original_base"]', 'allowed =', 'excluded =',
                         'and {k: v for k, v in base["manifest"]', 'if k not in {"head"',
                         'E45 physical resources changed']),
        source_evidence('src/space_nav/research_native_epoch/workflow.py',
                        ['def prepare', 'old = bundle["original_base"]', 'base = evidence.freeze']),
        source_evidence('src/space_nav/research_e33/native.py',
                        ['"srp": asdict', '"collision": asdict', 'return NativeSetup']),
        source_evidence('src/space_nav/trajectory.py',
                        ['class _SolarRadiationPressureResource', 'occulting_bodies: tuple',
                         'class _CollisionSurfaceResource', 'expected_radius_vector_m: tuple',
                         'actual_radius_vector_m: tuple', 'class _CollisionResource',
                         'surfaces: tuple', 'surfaces=tuple(surfaces)']),
        source_evidence('src/space_nav/research_e38/evidence.py',
                        ['def freeze', '"manifest": manifest', 'encode(manifest["forces"])']),
        source_evidence('src/space_nav/research_e31/tnw_refusal_contract.py',
                        ['def encode', 'json.dumps(data, sort_keys=True, indent=2, allow_nan=False)']),
        source_evidence('src/space_nav/research_native_epoch/ignition_entry.py',
                        ['def audit(', 'process["status"] == "returned"',
                         'E45 process incomplete or evidence changed', 'claim(repo,',
                         'start, cpu =', 'workflow.collect(']),
        source_evidence('src/space_nav/research_native_epoch/ignition_workflow.py',
                        ['def collect(', 'admit(base, bundle', 'folder.mkdir()']),
    ]
    audit_source = blob('src/space_nav/research_native_epoch/ignition_audit.py').decode()
    check('historical_604_admit_used_raw_filtered_manifest_dict_equality',
          'and {k: v for k, v in base["manifest"].items()' in audit_source
          and 'and encode({k: v for k, v in base["manifest"]' not in audit_source)
    check('exact_historical_ignition_audit_source_hash_matches_saved_Q',
          sha(audit_source.encode()) == q['inputs']['sources']['src/space_nav/research_native_epoch/ignition_audit.py'])
    report = {
        'schema': 'ariadna-e45-independent-saved-refusal-review-v1',
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'reviewer_python': {'executable': sys.executable, 'version': sys.version,
                            'isolated': bool(sys.flags.isolated), 'bytecode_disabled': bool(sys.flags.dont_write_bytecode)},
        'script_sha256': sha(Path(__file__).read_bytes()),
        'scope': 'Saved bytes and immutable Git objects only; no project execution or imports, tests, native, SPICE, scientific admission or audit invocation.',
        'recorded_actual_head': HEAD, 'qualification_sha256': Q_SHA,
        'correct_reference': {'path': HISTORICAL, 'sha256': sha(blob(HISTORICAL)),
                              'reason': 'ignition_contract._reference selects accepted case30 T2; admit_static binds original_base to that context.'},
        'checks': CHECKS, 'passed': all(row['passed'] for row in CHECKS),
        'check_count': len(CHECKS), 'passed_count': sum(row['passed'] for row in CHECKS),
        'sealed_run_files': files, 'sealed_run_directories': directories,
        'retained_bytes_before_final_process_json': pinned_bytes,
        'retained_total_bytes_including_final_process_json': sum(row['bytes'] for row in files.values()),
        'process': process, 'first_error': error,
        'request_identity': {k: v for k, v in request.items() if k != 'source_compatibility'},
        'physical_comparison': {'saved_JSON_filtered_resource_differences': resource_diffs,
                                'saved_JSON_filtered_manifest_differences': manifest_diffs,
                                'full_saved_JSON_difference_paths': diff_paths(base, old),
                                'force_canonical_sha256': force_sha,
                                'source_inferred_runtime_type_paths': type_diffs,
                                'inference_limit': 'The failed process did not save runtime Python types; 18 paths are deduced from exact604 dataclass fields/asdict and illustrated synthetically, not directly observed runtime objects.',
                                'classification': 'No saved physical value or filtered resource/runtime/hash drift. Expected excluded receipt/source metadata differs. The inferred tuple/list mismatch is a representation defect in raw equality, not evidence of changed physics.'},
        'retention_and_attempts': {'logs_and_observations': logs, 'claims': claim_records,
                                  'root_observed_run_returncode': 1, 'root_observed_audit_returncode': 1,
                                  'returncode_evidence_limit': 'Exit1 values were observed by root orchestration and supplied to reviewer; saved stderr alone authenticates refusal and timing, not an OS exit status.',
                                  'retained_run_claims_consumed': 1, 'retained_audit_claims_consumed': 1,
                                  'audit_import_guard': guard,
                                  'outer_time_records': observed_times,
                                  'timing_limit': 'Outer time covers the whole CLI process; inner process.json measures only its explicitly timed run block. No native hotspot attribution is inferred.',
                                  'attempted_arcs': 0,
                                  'attempted_arc_evidence': 'collect calls admit before creating T2/T3 or dispatch; exact five root files and traceback at that admit show no retained arc or profile was reached.',
                                  'audit_completed': False},
        'scientific_disposition': {'outcome': 'ignition-baseline-refused-before-first-arc',
                                   'E45_3_single_attempt_consumed': True,
                                   'numerical_baseline_established': False,
                                   'physical_validation': False, 'target_closure': False,
                                   'M3_and_task_3_9_closed': False},
        'technical_recovery_recommendation': {
            'smallest_fix': 'In ignition_audit.admit keep all existing field exclusions and seed/resource gates; compare the two filtered manifests with maintained encode(...) canonical bytes, following existing E38 verify_context forces comparison.',
            'scientific_effect': 'No field/value/order/hash or tolerance is removed or changed. JSON arrays intentionally represent both tuple and list. Canonical encoding still refuses NaN/Infinity and detects changed physical values.',
            'tests_to_run_by_root': ['Use a realistic tuple-bearing fresh SRP/collision manifest against its immutable JSON reference in maintained admit; require pass with canonical equality.',
                                     'Mutate physical SRP/collision/order/radius/guard/runtime/hash values separately; each must still refuse under the same allowed metadata exclusions.',
                                     'Ensure zero retained arc dispatch when input/preflight refuses; use existing full Make output for the fixed source once available, without counting this reader as a test or receipt audit.'],
            'next_stage': 'Preserve E45.3 failure and sole cold refusal in ADR0455; changed scientific source requires fresh Q/native-package validation and fresh output/claims for an explicitly designed E45.4. Do not retry or resume consumed E45.3.'},
        'immutable_source_evidence': sources,
        'limitations': ['No completed numerical operands exist; this review proves refusal custody, not numerical success.',
                        'Current worktree may contain root recovery edits; all scientific source conclusions here use immutable recorded604 Git blobs, never those edits.',
                        'Claim existence and saved before-dispatch records corroborate one consumed authorized route; this reader does not independently reconstruct every historical process invocation.',
                        'The completed cold auditor refused at process integrity before scientific evidence audit; no successful audit report exists.'],
    }
    target = OUT / 'e45-zero-arc-failure-independent-review-v2.json'
    with target.open('xb') as stream:
        stream.write(encode(report))
    print(json.dumps({'report': str(target), 'sha256': sha(target.read_bytes()),
                      'checks': len(CHECKS), 'passed': report['passed_count'], 'ok': report['passed'],
                      'failed': [row['name'] for row in CHECKS if not row['passed']]}, sort_keys=True))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

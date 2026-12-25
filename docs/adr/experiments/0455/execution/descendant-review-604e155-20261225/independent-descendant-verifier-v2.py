#!/usr/bin/env python3
"""Read exact Git blobs and saved main-check evidence only; no project execution.

This independently reconstructs engineering evidence; it does not execute the
saved audit_full.py, a qualification receipt replay, any test, native library,
scientific entry or retained run/audit claim. Only the external report is written.
"""
from __future__ import annotations

import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

REPO = Path('/Users/agrudin/ariadna/ariadnes-thread')
EVIDENCE = Path('/Users/agrudin/ariadna/main-checks-20261225T063000Z')
OUT = Path(__file__).resolve().parent
BASE = '2a57e25cf0ce5ec83a9699c367845edfcb0dc3ff'
TESTED = 'd9d9e8a281a75b73a73731410da434a96e9b14cb'
TIP = '604e155adc3dd5a4b22b68d849668072650c402c'
Q_PATH = 'docs/adr/experiments/0453-integrated-ignition-qualification.json'
Q_SHA = 'bee4c0399c2dca8c9d1ee38b062f4ebf01fa22c9d84275beef3352187079271c'
RECEIPT_PATH = 'docs/checks/2026-12-25-main-checks.json'
RECEIPT_SHA = '859f5cbafe365ca37b7809d060beb002e6b4c0ab54f5ef3d790a233ccf97ed0b'
POSITIVE_SHA = 'a9447f231253178de6bf1350029691284e5c4e7fcb84278045d4afb619605af0'
NEGATIVE_SHA = '8f849786a568fb8ca64905ad0665da3a4e838c4c51905ed053637f66160450f7'
ARCHIVE_REASON = 'exact historical-environment check; enable with --run-archive'
UI_NODE = 'tests/test_payload_planning.py::test_app'


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate JSON key: ' + key)
        result[key] = value
    return result


def bad_constant(value: str) -> object:
    raise ValueError('nonfinite JSON: ' + value)


def decode(raw: bytes) -> object:
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad_constant)


def load(path: Path) -> object:
    return decode(path.read_bytes())


def git(*args: str) -> bytes:
    return subprocess.check_output(['git', '--no-optional-locks', '-C', str(REPO), *args], stderr=subprocess.PIPE)


def blob(revision: str, path: str) -> bytes:
    return git('show', revision + ':' + path)


def tree(revision: str) -> dict[str, tuple[str, str, str]]:
    result: dict[str, tuple[str, str, str]] = {}
    for record in git('ls-tree', '-r', '-z', revision).split(b'\0'):
        if record:
            metadata, name = record.split(b'\t', 1)
            result[name.decode()] = tuple(metadata.decode().split())
    return result


def junit_key(node: str) -> tuple[str, str]:
    address, bracket, parameters = node.partition('[')
    parts = address.split('::')
    parts[0] = parts[0].removesuffix('.py').replace('/', '.')
    return '.'.join(parts[:-1]), parts[-1] + bracket + parameters


def main() -> int:
    checks: dict[str, bool] = {}
    retained: dict[str, object] = {}
    report: dict[str, object] = {
        'schema': 'ariadna-e45-independent-remote-descendant-engineering-review-v2',
        'reviewed_at_utc': datetime.now(timezone.utc).isoformat(),
        'base_revision': BASE, 'locally_tested_revision': TESTED, 'preserved_remote_tip': TIP,
        'scope': 'Stdlib-only saved evidence and Git blobs; no execution of saved auditors, project code, tests, native libraries or science.',
        'verifier_sha256': hash_file(Path(__file__)), 'checks': checks,
        'new_hosted_CI_success_established': False, 'retained_E45_3_execution_authorized_by_this_review': False,
        'physical_validation': False, 'target_closure': False,
        'raw_evidence_root': str(EVIDENCE), 'retained_file_hashes': retained,
        'external_verifier_correction': 'V1 assumed d9 changed only the test file and selected CURRENT_STATE as Python. V2 admits the observed CURRENT_STATE documentation plus the one exact test path; original refusal/script/log are preserved. No project data or test/scientific invocation changed.',
        'limitations': [
            'Local full Make evidence measures exact d9d9e8a, not hosted CI on 604e155 or completion of the separately requested 2a57e25 CI.',
            'The new 604e155 commit adds only documentation; no full Make run on that later documentation commit is claimed.',
            'Both complete frozen snapshots cover4259 paths. Executable/test/tool/config blob bytes and modes are independently hashed; old documentation/archive blob bytes are not rescanned.',
            'Raw index bytes are not retained separately; their equal before/after hashes and independently reconstructed semantic index are checked.',
            'Historical raw native qualification archives are not replayed; canonical runtime/input admission remains a separate immediate preflight obligation.',
            'Original failed Make child status remains unknown; the stored first outer time-wrapper status is not substituted for it.',
        ],
    }

    def check(name: str, value: object) -> None:
        checks[name] = value is True

    def note(path: Path) -> dict[str, object]:
        value = {'bytes': path.stat().st_size, 'sha256': hash_file(path)}
        retained[str(path)] = value
        return value

    def verify_descriptors(mapping: dict[str, object]) -> list[str]:
        failures = []
        for name, descriptor in mapping.items():
            path = Path(name)
            if not path.is_file() or path.is_symlink():
                failures.append(name)
                continue
            measured = note(path)
            if descriptor['bytes'] != measured['bytes'] or descriptor['sha256'] != measured['sha256']:
                failures.append(name)
        return failures

    def collections(root: Path) -> dict[str, list[str]]:
        inventories = {}
        for kind, expected in [('portable', 12154), ('live', 531), ('archive', 53)]:
            nodes = (root / (kind + '.after')).read_text().splitlines()
            summary = load(root / ('collect-' + kind + '.after/summary.json'))
            command = load(root / ('collect-' + kind + '.after.result.json'))
            check(str(root.name) + ':' + kind + ':exact_unique_complete_collection',
                  len(nodes) == len(set(nodes)) == expected and nodes == summary['selected']
                  == (root / ('collect-' + kind + '.after/nodeids.txt')).read_text().splitlines()
                  and summary['collection_errors'] == [] and summary['exitstatus'] == command['returncode'] == 0)
            inventories[kind] = nodes
        return inventories

    def lane(full: Path, lane_name: str, nodes: list[str], archive: set[str], negative: bool) -> dict[str, object]:
        root = full / 'reports' / lane_name
        summary = load(root / 'summary.json')
        phases = summary['reports']
        skipped = archive if lane_name == 'portable' else set()
        failed_nodes = {UI_NODE} if negative else set()
        prefix = full.name + ':' + lane_name + ':'
        check(prefix + 'selected_unique_order_and_complete_summary',
              nodes == summary['selected'] == (root / 'nodeids.txt').read_text().splitlines()
              and len(nodes) == len(set(nodes)) and set(phases) == set(nodes)
              and summary['complete'] is True and summary['incomplete'] == []
              and summary['collection_errors'] == [] and summary['exitstatus'] == int(negative))
        expected_phases = {node: ({'setup': 'skipped', 'teardown': 'passed'} if node in skipped else
                           {'setup': 'passed', 'call': 'failed' if node in failed_nodes else 'passed', 'teardown': 'passed'})
                           for node in nodes}
        check(prefix + 'every_selected_phase_matches_exact_pass_skip_failure_partition', phases == expected_phases)
        events = []
        event_outcomes = True
        durations = True
        failure_messages = []
        for raw in (root / 'events.jsonl').read_bytes().splitlines(keepends=True):
            if not raw.endswith(b'\n') or not raw.strip():
                raise ValueError('incomplete/empty event line: ' + prefix)
            event = decode(raw)
            signature = event['event'], event.get('nodeid'), event.get('phase')
            events.append(signature)
            if event['event'] == 'collection':
                event_outcomes &= event['nodeids'] == nodes
            elif event['event'] == 'report':
                node, phase = event['nodeid'], event['phase']
                event_outcomes &= event['outcome'] == expected_phases.get(node, {}).get(phase)
                duration = event.get('duration_s')
                durations &= type(duration) in (float, int) and math.isfinite(duration) and duration >= 0
                if event['outcome'] == 'skipped':
                    event_outcomes &= node in skipped and ARCHIVE_REASON in event.get('skip_reason', '')
                if event['outcome'] == 'failed':
                    failure_messages.append(event.get('traceback', ''))
        expected_events = [('collection', None, None)]
        for node in nodes:
            expected_events.append(('start', node, None))
            expected_events.extend(('report', node, phase) for phase in expected_phases[node])
        check(prefix + 'exact_full_combined_event_order_without_duplicates_or_missing_phases',
              events == expected_events and len(events) == len(set(events)) and event_outcomes and durations)
        xml = ET.fromstring((root / 'junit.xml').read_bytes())
        cases = xml.findall('.//testcase')
        actual_keys = [(case.get('classname'), case.get('name')) for case in cases]
        expected_keys = [junit_key(node) for node in nodes]
        check(prefix + 'JUnit_exact_ordered_class_method_parameter_identities',
              actual_keys == expected_keys and len(actual_keys) == len(set(actual_keys))
              and len(expected_keys) == len(set(expected_keys)))
        outcomes_match = len(cases) == len(nodes)
        skip_reasons = Counter()
        junit_failure_messages = []
        for node, case in zip(nodes, cases):
            skips, failures, errors = case.findall('skipped'), case.findall('failure'), case.findall('error')
            outcomes_match &= len(skips) == int(node in skipped) and len(failures) == int(node in failed_nodes) and not errors
            if skips:
                skip_reasons[skips[0].get('message', '')] += 1
            if failures:
                junit_failure_messages.append(failures[0].get('message', '') + (failures[0].text or ''))
        suites = xml.findall('.//testsuite')
        check(prefix + 'JUnit_outcomes_and_exact_archive_reasons_match_every_summary_node',
              outcomes_match and dict(skip_reasons) == ({ARCHIVE_REASON: len(skipped)} if skipped else {})
              and len(suites) == 1 and int(suites[0].get('tests')) == len(nodes)
              and int(suites[0].get('failures')) == len(failed_nodes) and int(suites[0].get('errors')) == 0
              and int(suites[0].get('skipped')) == len(skipped))
        if negative:
            check(prefix + 'first_failure_is_exact_retained_15_second_UI_timeout',
                  len(failure_messages) == len(junit_failure_messages) == 1
                  and all('AppTest script run timed out after 15(s)' in text for text in failure_messages + junit_failure_messages))
        begin, finish = load(root / 'observer.start.json'), load(root / 'observer.finish.json')
        expected_args = ['-q', '-ra', '--offline'] if lane_name == 'portable' else ['-q', '-ra', '-m', 'live']
        snapshot = load(full / 'snapshot.before.json')
        check(prefix + 'actual_Make_pytest_options_targets_and_observer_provenance_match',
              begin['argv'][1:] == expected_args and begin['pytest_targets'] == ['tests']
              and begin['cwd'] == str(REPO) and begin['lane'] == finish['lane'] == lane_name
              and begin['observer_sha256'] == hash_file(EVIDENCE / 'main_check_observer.py')
              and begin['reporter_sha256'] == snapshot['files']['scripts/ci_report.py']['sha256'])
        check(prefix + 'observer_completion_and_raw_summary_JUnit_hashes_match',
              finish['observer_complete'] is True and finish['pytest_finish_hook_error'] is None
              and finish['pytest_exitstatus'] == int(negative) and finish['summary_complete'] is True
              and finish['selected'] == finish['junit_cases'] == len(nodes)
              and finish['descendant_transport_cleared'] is True
              and finish['junit_sha256'] == hash_file(root / 'junit.xml')
              and finish['summary_sha256'] == hash_file(root / 'summary.json'))
        counts = dict(Counter(value.get('call', value['setup']) for value in phases.values()))
        return {'selected': len(nodes), 'outcomes': counts, 'phase_events': sum(len(value) for value in phases.values()),
                'event_records': len(events), 'class_method_cases': sum(len(node.partition('[')[0].split('::')) > 2 for node in nodes),
                'pytest_exitstatus': summary['exitstatus'], 'UI_test_passed': phases.get(UI_NODE, {}).get('call') == 'passed',
                'junit_sha256': hash_file(root / 'junit.xml')}

    try:
        receipt_raw = blob(TIP, RECEIPT_PATH)
        receipt = decode(receipt_raw)
        positive = load(EVIDENCE / 'audit-full-02-positive.json')
        negative = load(EVIDENCE / 'audit-full-01-negative.json')
        check('committed_receipt_and_worktree_exact_expected_SHA', sha(receipt_raw) == RECEIPT_SHA
              and receipt_raw == (REPO / RECEIPT_PATH).read_bytes())
        check('positive_and_preserved_negative_audits_exact_expected_SHAs',
              note(EVIDENCE / 'audit-full-02-positive.json')['sha256'] == POSITIVE_SHA
              and note(EVIDENCE / 'audit-full-01-negative.json')['sha256'] == NEGATIVE_SHA)
        check('receipt_authenticates_the_actual_positive_and_negative_audits',
              receipt['full_02']['positive_audit']['sha256'] == POSITIVE_SHA
              and receipt['preserved_full_01']['negative_audit']['sha256'] == NEGATIVE_SHA)
        descriptor_failures = verify_descriptors(receipt['evidence_files'])
        positive_descriptor_failures = verify_descriptors(positive['inputs'])
        negative_descriptor_failures = verify_descriptors(negative['inputs'])
        check('all_committed_receipt_and_both_saved_audit_evidence_file_hashes_match',
              descriptor_failures == positive_descriptor_failures == negative_descriptor_failures == [])
        report['evidence_hash_failures'] = {'committed_receipt': descriptor_failures,
                                           'positive_audit': positive_descriptor_failures,
                                           'negative_audit': negative_descriptor_failures}
        check('exact_linear_two_commit_descendant_history',
              git('show', '-s', '--format=%P', TESTED).decode().split() == [BASE]
              and git('show', '-s', '--format=%P', TIP).decode().split() == [TESTED])
        changed_test = git('diff', '--name-only', '-z', BASE, TESTED).decode().split('\0')[:-1]
        changed_docs = git('diff', '--name-only', '-z', TESTED, TIP).decode().split('\0')[:-1]
        check('d9_commit_changes_exact_UI_test_plus_current_state_documentation',
              changed_test == ['CURRENT_STATE.md', 'tests/test_payload_planning.py'])
        expected_docs = ['CURRENT_STATE.md', 'docs/checks/2026-12-25-main-checks.json', 'docs/checks/2026-12-25-main-checks.md']
        check('604_tip_changes_exactly_three_documentation_paths', changed_docs == expected_docs)
        old_test = blob(BASE, 'tests/test_payload_planning.py').decode()
        new_test = blob(TESTED, 'tests/test_payload_planning.py').decode()
        old_line = '    t = AppTest.from_file(str(ROOT / "app.py")).run(timeout=15)\n'
        new_lines = ('    # Use the same bounded wait for cold startup and every widget rerun.\n'
                     '    t = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()\n')
        check('UI_patch_is_exact_one_wait_policy_replacement_and_comment',
              old_test.count(old_line) == 1 and new_test == old_test.replace(old_line, new_lines, 1))
        old_ast, new_ast = ast.parse(old_test), ast.parse(new_test)
        old_asserts = [ast.dump(node, include_attributes=False) for node in ast.walk(old_ast) if isinstance(node, ast.Assert)]
        new_asserts = [ast.dump(node, include_attributes=False) for node in ast.walk(new_ast) if isinstance(node, ast.Assert)]
        check('every_original_assertion_is_AST_identical', old_asserts == new_asserts and bool(old_asserts))
        tested_tree, tip_tree = tree(TESTED), tree(TIP)
        check('all_tracked_blob_modes_and_bytes_outside_three_docs_identical_d9_to_604',
              {name: value for name, value in tested_tree.items() if name not in expected_docs}
              == {name: value for name, value in tip_tree.items() if name not in expected_docs})
        before, after = load(EVIDENCE / 'full-02/snapshot.before.json'), load(EVIDENCE / 'full-02/snapshot.after.json')
        check('frozen_4259_files_HEAD_status_raw_and_semantic_index_identical_before_after',
              before == after and before['head'] == TESTED and before['status'] == ''
              and len(before['files']) == len(tested_tree) == 4259 and set(before['files']) == set(tested_tree))
        semantic = b''.join((mode + ' ' + oid + ' 0\t' + name + '\0').encode()
                            for name, (mode, kind, oid) in sorted(tested_tree.items()))
        check('semantic_index_independently_reconstructed_from_exact_tested_Git_tree',
              sha(semantic) == before['semantic_index_sha256'])
        paths = sorted(name for name in tested_tree if name.startswith(('src/', 'tests/', 'scripts/', '.github/'))
                       or name in {'Makefile', 'pyproject.toml', 'environment.yml', '.gitattributes', '.gitignore'})
        actual_pins = {name: sha(blob(TESTED, name)) for name in paths}
        check('all_597_executable_test_tool_config_blob_bytes_modes_match_frozen_snapshot',
              len(paths) == 597 and all(before['files'][name]['sha256'] == pin
                  and before['files'][name]['mode'] == (int(tested_tree[name][0], 8) & 0o777)
                  and before['files'][name]['symlink'] is False for name, pin in actual_pins.items()))
        q_raw = blob(TIP, Q_PATH)
        q = decode(q_raw)
        source_paths = sorted(name for name in tip_tree if name.startswith('src/space_nav/') and name.endswith('.py'))
        sources = {name: sha(blob(TIP, name)) for name in source_paths}
        collectors = {name: sha(blob(TIP, name)) for name in q['collector_source_sha256']}
        check('immutable_Q_identical_across_2a_d9_604_and_frozen_snapshot', sha(q_raw) == Q_SHA
              and q_raw == blob(BASE, Q_PATH) == blob(TESTED, Q_PATH)
              and before['files'][Q_PATH]['sha256'] == Q_SHA)
        check('all164_runtime_sources_and_two_collectors_match_Q_and_frozen_tested_tree',
              len(sources) == 164 and sources == q['inputs']['sources']
              and len(collectors) == 2 and collectors == q['collector_source_sha256']
              and all(before['files'][name]['sha256'] == pin for name, pin in (sources | collectors).items()))
        check('original_protected_model_and_environment_Make_workflows_unchanged',
              all(blob(BASE, name) == blob(TIP, name) for name in
                  ['moon_to_mars.py', 'environment.yml', 'Makefile', 'pyproject.toml', '.github/workflows/ci.yml']))
        start, make, process = (load(EVIDENCE / ('full-02/' + name)) for name in ('start.json', 'make.result.json', 'process.json'))
        freeze = load(EVIDENCE / 'full-02/freeze-result.json')
        check('direct_actual_Make_child_wait4_normal_exit_zero_is_independently_captured',
              make['command'] == start['command'] == ['make', 'CONDA=' + str(EVIDENCE / 'conda-task'), 'ENV=space-nav-main-20261225T063000Z', 'check']
              and make['returncode'] == make['wait_status'] == 0 and make['status_capture_method'] == start['status_capture_method'] == 'os.wait4'
              and make['waited_pid'] == process['make_pid'] > 0 and process['wrapper_pid'] != process['make_pid']
              and start['head'] == TESTED and start['cwd'] == str(REPO))
        check('positive_receipt_and_audit_make_identity_and_acceptance_claim_agree',
              positive['integrity_pass'] is True and positive['check_success'] is True
              and positive['head'] == receipt['qualified_source_revision'] == TESTED
              and positive['actual_make'] == make == receipt['full_02']['make'])
        check('freeze_and_nine_external_input_digests_are_exact_and_unchanged',
              freeze == {'checkout_unchanged': True, 'copied_native_pins_match': True, 'external_unchanged': True,
                         'original_prefix_unchanged': True, 'make_returncode': 0}
              and load(EVIDENCE / 'full-02/external.before.json') == load(EVIDENCE / 'full-02/external.after.json')
              == {name: hash_file(EVIDENCE / name) for name in positive['frozen_external_hashes']}
              and len(positive['frozen_external_hashes']) == 9)
        inventories = collections(EVIDENCE / 'collections-before-02')
        later = collections(EVIDENCE / 'collections-after-02')
        check('all_three_before_after_collection_inventories_exactly_identical_in_order', inventories == later)
        check('portable_live_disjoint_with_all53_archive_nodes_in_portable',
              set(inventories['portable']).isdisjoint(inventories['live'])
              and set(inventories['archive']) <= set(inventories['portable']))
        lanes = {name: lane(EVIDENCE / 'full-02', name, inventories[name], set(inventories['archive']), False)
                 for name in ('portable', 'live')}
        check('actual_Make_lanes_have_exact12101_53_and531_0_outcomes',
              lanes['portable']['outcomes'] == {'passed': 12101, 'skipped': 53}
              and lanes['live']['outcomes'] == {'passed': 531})
        check('exact_new_UI_test_edit_is_covered_and_passed_in_full_Make',
              lanes['portable']['UI_test_passed'] is True and UI_NODE in inventories['portable']
              and before['files']['tests/test_payload_planning.py']['sha256'] == sha(blob(TESTED, 'tests/test_payload_planning.py')))
        check('final_current_JUnit_is_exact_completed_live_XML',
              (EVIDENCE / 'full-02/current-junit.xml').read_bytes() == (EVIDENCE / 'full-02/reports/live/junit.xml').read_bytes())
        first_inventories = collections(EVIDENCE / 'collections-before')
        first_lane = lane(EVIDENCE / 'full-01', 'portable', first_inventories['portable'], set(first_inventories['archive']), True)
        note1 = load(EVIDENCE / 'full-01/status-custody-note.json')
        first_command = load(EVIDENCE / 'full-01/make.result.json')
        check('first_failed_attempt_stays_negative_with_unknown_actual_Make_exit_and_unstarted_live',
              negative['integrity_pass'] is True and negative['check_success'] is False
              and first_lane['outcomes'] == {'passed': 12100, 'failed': 1, 'skipped': 53}
              and note1['actual_make_returncode'] is None and note1['actual_make_returncode_independently_captured'] is False
              and note1['recorded_command_kind'] == 'Darwin /usr/bin/time wrapper'
              and first_command['command'][:3] == ['/usr/bin/time', '-lp', 'make'] and first_command['returncode'] == 1
              and negative['actual_make']['returncode'] is None
              and not (EVIDENCE / 'full-01/reports/live').exists()
              and negative['lanes']['live']['executed'] is False and negative['lanes']['live']['unstarted_nodes'] == 531)
        native_before, native_after = load(EVIDENCE / 'full-02/prefixes.before.json'), load(EVIDENCE / 'full-02/prefixes.after.json')
        installed = load(EVIDENCE / 'installed-pins.json')
        task = load(EVIDENCE / 'task-full-02.json')
        copied_actual = {name: hash_file(Path(task['prefix']) / name) for name in installed}
        original = load(EVIDENCE / 'original-prefix.before.json')
        original_actual = {name: hash_file(Path(original['prefix']) / name) for name in original['pins']}
        check('39_copied_native_files_and61_original_protected_files_still_match_recorded_pins',
              native_before == native_after and native_before['copy_39_match'] is True
              and native_before['original_61_unchanged'] is True and len(installed) == 39
              and copied_actual == installed == native_before['copy_39_actual']
              and len(original_actual) == 61 and original_actual == original['pins'])
        report['local_full_Make'] = {'command': make, 'head': TESTED, 'frozen_files': len(before['files']),
                                      'independently_hashed_executable_test_tool_config_paths': len(paths),
                                      'lanes': lanes, 'preserved_first_portable': first_lane,
                                      'positive_audit_sha256': POSITIVE_SHA, 'negative_audit_sha256': NEGATIVE_SHA,
                                      'receipt_sha256': RECEIPT_SHA, 'all_committed_receipt_evidence_files': len(receipt['evidence_files'])}
        report['source_binding'] = {'Q_sha256': Q_SHA, 'production_sources': len(sources),
                                    'collector_source_sha256': collectors, 'source_and_collector_Q_identity_unchanged': True}
        report['descendant_change'] = {'test_commit_paths': changed_test, 'documentation_commit_paths': changed_docs,
                                       'all_original_assertions_preserved': len(old_asserts),
                                       'exact_UI_patch': git('diff', BASE, TESTED, '--', 'tests/test_payload_planning.py').decode()}
        report['conclusion'] = {
            'scientific_runtime_Q_source_collector_model_and_input_authority_remains_byte_applicable': True,
            'full_local_Make_evidence_covers_exact_d9d9_UI_test_edit': True,
            '604_documentation_only_descendant_preserves_tested_executable_tree': True,
            'hosted_CI_for604_established': False,
            'requested_exact2a_CI_condition_established_here': False,
            'canonical_installed_runtime_requires_fresh_actual_preflight': True,
            'no_additional_native_qualification_needed_due_to_this_test_or_docs_delta_alone': True,
        }
    except Exception as error:
        checks['all_required_input_shapes_and_processing_succeeded'] = False
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
    report['failed_checks'] = [name for name, value in checks.items() if value is not True]
    report['verdict'] = 'pass_for_exact_descendant_scope_and_saved_local_Make_only' if checks and all(checks.values()) else 'blocker'
    if report['verdict'] == 'blocker':
        report['conclusion'] = {'scientific_qualification_or_full_Make_acceptance_not_established_by_this_review': True}
    with (OUT / 'independent-descendant-review-v2.json').open('x') as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n')
    print(json.dumps({'verdict': report['verdict'], 'checks': len(checks), 'failed_checks': report['failed_checks'],
                      'error': report.get('error'), 'output': str(OUT / 'independent-descendant-review-v2.json')}, indent=2))
    return 0 if report['verdict'] != 'blocker' else 1


if __name__ == '__main__':
    sys.exit(main())

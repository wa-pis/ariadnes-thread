#!/usr/bin/env python3
"""Read saved CI evidence and Git blobs only; write one external review JSON.

No project modules, tests, scientific modules, qualification receipt replay,
archive extraction, native runtime, retained entry, or network is invoked.
"""
from __future__ import annotations

import argparse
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

QUALIFIED_HEAD = 'fafdaf5e30372dbe53cc26d85ef24c84b3c50680'
HISTORY_MERGE = '380fbc5cbfe4c855c91471f5c5b50995cd1336b4'
DOCUMENTATION_TIP = 'ded19ba6460419d8530656d7b075140afefc4d75'
V2_VERIFIER_SHA = '70b9b10d68604e69c19d75155c387c473e441c50dcf44521442f9f0175f5a6ad'
V2_REVIEW_SHA = 'db341dda91afab2bf65672c6b8340a18f24bff968c94cecb6442cf782c8b17dc'
PARENTS = ['dff8d3d5e5ce3d30b54fb3cf3a27b97cbdc87ab8',
           '0e860d850690db991dd342afef86ff899a315836']
RUN_ID = 51718719995
RECOVERY_REVIEW_SHA = 'dd5b10744c435b1075ab949bb244f16286d2faa8f21829ca8ce75aaafc377268'
PRIOR_VERIFIER_SHA = 'a070e00884f24f09413624ec290c6c9cc2367ed7743e060137ece7abca3381c2'
Q_PATH = 'docs/adr/experiments/0453-integrated-ignition-qualification.json'
Q_SHA = 'bee4c0399c2dca8c9d1ee38b062f4ebf01fa22c9d84275beef3352187079271c'
LIVE_REVIEW_SHA = 'f96f58a89c407dced92edaf93960ec6372fb61ac19c93d73800bb4c707f33246'
EXPECTED_SKIPS = {
    'portable': {
        'exact historical-environment check; enable with --run-archive': 52,
        'pinned native Time ABI': 1,
        'No static SPK reader observation for this platform': 1,
    },
    'live': {
        'pinned native Time ABI': 4,
        'constructed Time qualification targets only the retained osx-arm64 build': 7,
        'Only the Darwin/arm64 fenv ABI has been inspected': 1,
        'No static native arithmetic observation for this platform': 1,
        'Only the installed Darwin/arm64 CSPICE ABI was inspected': 34,
    },
}
REQUIRED_JOBS = {'Python quality', 'portable regression', 'live regression',
                 'Python quality and scientific tests'}


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path('/Users/agrudin/dev/my/ariadna'))
    parser.add_argument('--portable', type=Path, default=Path('/private/tmp/e45-ci-recovery-artifact-portable'))
    parser.add_argument('--live', type=Path, default=Path('/private/tmp/e45-ci-recovery-artifact-live'))
    parser.add_argument('--live-review', type=Path, default=Path('/private/tmp/e45-integration-ci-live-review.json'))
    parser.add_argument('--recovery-review', type=Path, default=Path('/private/tmp/e45-ci-recovery-independent-review.json'))
    parser.add_argument('--run-json', type=Path, default=Path('/private/tmp/e45-ci-recovery-run-final.json'),
                        help='Saved gh run view --json databaseId,headSha,event,status,conclusion,jobs,url')
    parser.add_argument('--remote-output', type=Path, default=Path('/private/tmp/e45-ci-recovery-remote-final.txt'),
                        help='Saved stdout of git ls-remote origin refs/heads/dev')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.output.resolve().is_relative_to(repo):
        raise ValueError('output must be outside the repository')
    checks: dict[str, bool] = {}
    report: dict[str, object] = {
        'schema': 'ariadna-e45-independent-recovery-ci-publication-review-v3',
        'reviewed_at_utc': datetime.now(timezone.utc).isoformat(),
        'scope': 'Saved artifacts and read-only Git blobs only; no tests, native calls, receipt replay or retained work.',
        'history_merge_sha': HISTORY_MERGE, 'qualified_head': QUALIFIED_HEAD, 'ci_run_id': RUN_ID,
        'published_documentation_tip': DOCUMENTATION_TIP, 'CI_measured_documentation_tip': False,
        'prior_unused_verifier_sha256': PRIOR_VERIFIER_SHA,
        'verifier_sha256': sha(Path(__file__).read_bytes()),
        'checks': checks,
        'limitations': [
            'Ubuntu runtime is distinct from the qualified Darwin arm64 runtime.',
            'CI platform skips are explicit and do not count as executed qualification.',
            'This review does not grant E45.3 execution authority or claim physical validation/target closure.',
            'Raw native archives and original full qualification are not replayed or rescanned.',
            'CI ran on the qualified recovery SHA; the later documentation-only descendant was not CI-qualified by this run.',
        ],
    }

    def check(name: str, condition: object) -> None:
        checks[name] = condition is True

    def git(*arguments: str) -> bytes:
        # Only show, ls-tree, diff and merge-base are used; all are read-only.
        return subprocess.check_output(['git', '-C', str(repo), *arguments], stderr=subprocess.PIPE)

    def blob(path: str) -> bytes:
        if Path(path).is_absolute() or '..' in Path(path).parts:
            raise ValueError('unsafe repository blob path')
        return git('show', QUALIFIED_HEAD + ':' + path)

    try:
        q_raw = blob(Q_PATH)
        check('exact_published_Q_sha256', sha(q_raw) == Q_SHA)
        q = decode(q_raw)
        actual_parents = git('show', '-s', '--format=%P', HISTORY_MERGE).decode().split()
        check('historical_ordinary_merge_preserves_both_exact_parents', actual_parents == q['merge_parents'] == PARENTS)
        check('recovery_commit_has_only_the_historical_merge_parent',
              git('show', '-s', '--format=%P', QUALIFIED_HEAD).decode().split() == [HISTORY_MERGE])
        ancestry = subprocess.run(['git', '-C', str(repo), 'merge-base', '--is-ancestor',
                                   HISTORY_MERGE, QUALIFIED_HEAD], capture_output=True, check=False)
        check('historical_merge_is_ancestor_of_qualified_recovery', ancestry.returncode == 0)
        check('Q_unchanged_from_original_published_merge', q_raw == git('show', HISTORY_MERGE + ':' + Q_PATH))

        recovery_raw = args.recovery_review.read_bytes()
        recovery = decode(recovery_raw)
        check('authenticated_saved_and_published_independent_recovery_review',
              sha(recovery_raw) == RECOVERY_REVIEW_SHA
              and blob('docs/adr/experiments/0454-ci-recovery/independent-review.json') == recovery_raw
              and recovery['passed'] is True and recovery['blockers'] == []
              and recovery['verdict'] == 'pass_for_publication_to_full_hosted_CI'
              and recovery['base_revision'] == HISTORY_MERGE)
        changed = sorted(filter(None, git('diff', '--name-only', '-z', HISTORY_MERGE, QUALIFIED_HEAD).decode().split('\0')))
        non_docs = [name for name in changed if name != 'CURRENT_STATE.md'
                    and not name.startswith(('docs/', 'openspec/'))]
        expected_non_docs = ['.github/workflows/ci.yml', 'tests/test_ci_observability.py',
                             'tests/test_research_ignition_contract.py']
        check('only_three_exact_reviewed_non_documentation_paths_changed',
              non_docs == expected_non_docs == recovery['changed_non_documentation_paths'])
        recovery_pins = {name: sha(blob(name)) for name in expected_non_docs}
        check('all_three_non_documentation_bytes_match_independent_review',
              all(recovery_pins[name] == recovery['reviewed_file_identities'][name]['sha256']
                  for name in expected_non_docs))
        prior_evidence = set(filter(None, git('ls-tree', '-r', '--name-only', '-z', HISTORY_MERGE,
                                             '--', 'docs/adr/experiments').decode().split('\0')))
        check('all_preexisting_evidence_and_Q_preserved_without_reading_archives',
              not prior_evidence.intersection(changed))
        unchanged_helpers = ['scripts/ci_runner.py', 'tests/ignition_ci_admission.py',
                             'tests/checkpoint_ci_admission.py',
                             'src/space_nav/research_native_epoch/ignition_contract.py']
        check('reporting_runtime_and_admission_helpers_unchanged',
              all(blob(name) == git('show', HISTORY_MERGE + ':' + name) for name in unchanged_helpers))
        contract_path = 'tests/test_research_ignition_contract.py'
        old_contract = git('show', HISTORY_MERGE + ':' + contract_path).decode()
        new_contract = blob(contract_path).decode()
        def cold_child(text: str) -> str:
            module = ast.parse(text)
            function = next(node for node in module.body if isinstance(node, ast.FunctionDef)
                            and node.name == 'test_actual_retained_admission_is_cold_and_science_free')
            return next(node.value.value for node in function.body if isinstance(node, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == 'code' for target in node.targets))
        check('all_original_science_blocked_cold_child_assertions_byte_unchanged',
              cold_child(old_contract) == cold_child(new_contract)
              and sha(cold_child(new_contract).encode())
              == recovery['independent_static_checks']['cold_child_sha256'])
        old_workflow = git('show', HISTORY_MERGE + ':.github/workflows/ci.yml').decode()
        new_workflow = blob('.github/workflows/ci.yml').decode()
        def without_comments(text: str) -> str:
            return '\n'.join(line for line in text.splitlines() if not line.lstrip().startswith('#'))
        check('workflow_only_portable_scheduling_numbers_changed_besides_comments',
              without_comments(old_workflow).replace('pytest_minutes: 150', 'pytest_minutes: 300')
              .replace('job_minutes: 180', 'job_minutes: 330') == without_comments(new_workflow))
        old_workflow_test = git('show', HISTORY_MERGE + ':tests/test_ci_observability.py').decode()
        expected_test = old_workflow_test.replace(
            '    assert "pytest_minutes: 150" in text and "pytest_minutes: 60" in text',
            '    assert "pytest_minutes: 300" in text and "job_minutes: 330" in text\n'
            '    assert "pytest_minutes: 60" in text and "job_minutes: 90" in text')
        check('workflow_assertion_test_only_updates_and_binds_expected_operational_caps',
              expected_test == blob('tests/test_ci_observability.py').decode())
        spk_path = 'tests/test_trajectory_spk.py'
        check('portable_SPK_platform_guard_and_observation_unchanged',
              blob(spk_path) == git('show', HISTORY_MERGE + ':' + spk_path)
              and blob('tests/data/m3_spk_selector_observation.json')
              == git('show', HISTORY_MERGE + ':tests/data/m3_spk_selector_observation.json'))
        spk_observation = decode(blob('tests/data/m3_spk_selector_observation.json'))
        check('portable_SPK_inspection_is_explicitly_Darwin_arm64',
              (spk_observation['system'], spk_observation['machine']) == ('Darwin', 'arm64'))
        first_run = decode(blob('docs/adr/experiments/0453-merged-ci-attempt1/run.json'))
        first_result = decode(blob('docs/adr/experiments/0453-merged-ci-attempt1/result.json'))
        check('first_failed_workflow_is_preserved_as_failed_and_incomplete',
              first_run['databaseId'] == first_result['run_id'] == 51697084219
              and first_run['headSha'] == first_result['merge_sha'] == HISTORY_MERGE
              and first_run['status'] == 'completed' and first_run['conclusion'] == first_result['ci_conclusion'] == 'failure'
              and first_result['portable_complete'] is False and first_result['qualification_complete'] is False
              and first_result['physical_validation'] is False and first_result['target_closure'] is False
              and first_result['retained_E45_3_executed'] is False)
        report['recovery_binding'] = {'review_sha256': sha(recovery_raw),
                                      'changed_non_documentation_sha256': recovery_pins,
                                      'history_merge_parents': actual_parents,
                                      'old_evidence_paths_protected': len(prior_evidence),
                                      'first_failed_run_id': first_run['databaseId'],
                                      'first_failed_run_conclusion': first_run['conclusion']}
        source_names = git('ls-tree', '-r', '--name-only', '-z', QUALIFIED_HEAD, '--', 'src/space_nav').decode().split('\0')
        source_names = sorted(n for n in source_names if n.endswith('.py'))
        actual_sources = {name: sha(blob(name)) for name in source_names}
        actual_collectors = {name: sha(blob(name)) for name in q['collector_source_sha256']}
        check('all_164_published_production_sources_match_Q',
              len(actual_sources) == 164 and actual_sources == q['inputs']['sources'])
        check('both_published_collectors_match_Q',
              len(actual_collectors) == 2 and actual_collectors == q['collector_source_sha256'])
        encoded_sources = (json.dumps(actual_sources, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')
        check('source_compatibility_digest_matches_exact_published_map',
              sha(encoded_sources) == q['source_compatibility']['new_sources_sha256'])
        inventory = decode(blob('docs/adr/experiments/0453-qualification/inventory.json'))
        check('all_recorded_inventory_fields_match_Q', all(q[key] == value for key, value in inventory.items()))
        source_review_raw = blob(q['source_review']['path'])
        source_review = decode(source_review_raw)
        check('authenticated_source_review_matches_published_sources_and_collectors',
              sha(source_review_raw) == q['source_review']['sha256']
              and source_review['passed'] is True and source_review['reviewed'] is True
              and source_review['blockers'] == []
              and source_review['verified_source_sha256'] == actual_sources
              and source_review['collector_source_sha256'] == actual_collectors
              and source_review['compatibility'] == q['source_compatibility'])
        check('Q_retains_qualification_only_scope',
              q['qualification_only'] is True and q['retained_executed'] is False
              and q['physical_validation'] is False and q['target_closure'] is False)
        report['qualified_Darwin_runtime_record'] = q['inputs']['runtime']
        report['source_binding'] = {'qualification_sha256': sha(q_raw), 'production_sources': len(actual_sources),
                                    'collector_source_sha256': actual_collectors,
                                    'source_review_sha256': sha(source_review_raw)}

        prior_review_raw = args.live_review.read_bytes()
        prior_review = decode(prior_review_raw)
        check('authenticated_independent_live_platform_guard_review',
              sha(prior_review_raw) == LIVE_REVIEW_SHA and prior_review['verdict'] == 'pass'
              and all(value is True for value in prior_review['checks'].values()))

        snapshots: dict[str, object] = {}
        inventories: dict[str, object] = {}
        lane_reports: dict[str, object] = {}
        for lane, root in [('portable', args.portable), ('live', args.live)]:
            def read(name: str) -> object:
                return load(root / name)
            result = read('result.json')
            verified = read('verified.json')
            summary = read('pytest/summary.json')
            before = read('snapshot.before.json')
            after = read('snapshot.after.json')
            env = read('environment.json')
            selected = summary['selected']
            phases = summary['reports']
            cases = ET.parse(root / 'junit.xml').findall('.//testcase')
            # Pytest 8.4.2 represents class components in classname, not the file path.
            # Preserve the selected address before '[' and append parameters unchanged.
            def junit_address_key(nodeid: str) -> tuple[str, str]:
                address, bracket, parameters = nodeid.partition('[')
                parts = address.split('::')
                parts[0] = parts[0].removesuffix('.py').replace('/', '.')
                return '.'.join(parts[:-1]), parts[-1] + bracket + parameters
            expected_junit_keys = [junit_address_key(nodeid) for nodeid in selected]
            actual_junit_keys = [(case.get('classname'), case.get('name')) for case in cases]
            key_to_nodeid = dict(zip(expected_junit_keys, selected, strict=True))
            junit_nodes = [key_to_nodeid.get(key, '<unmatched-JUnit-case-' + str(index) + '>')
                           for index, key in enumerate(actual_junit_keys)]
            passed = {node for node, outcomes in phases.items() if outcomes.get('call') == 'passed'}
            skipped = {node for node, outcomes in phases.items() if 'skipped' in outcomes.values()}
            skip_groups: dict[str, list[str]] = {}
            for node, case in zip(junit_nodes, cases, strict=True):
                skip = case.find('skipped')
                if skip is not None:
                    skip_groups.setdefault(skip.get('message', ''), []).append(node)
            counts = {reason: len(nodes) for reason, nodes in skip_groups.items()}
            prefix = lane + ':'
            check(prefix + 'exact_qualified_recovery_identity',
                  result['head'] == verified['head'] == env['head'] == before['head'] == after['head'] == QUALIFIED_HEAD)
            check(prefix + 'all_runner_checks_and_verified_explicitly_succeed',
                  result['success'] is True and verified == result
                  and all(value is True for value in result['checks'].values()))
            check(prefix + 'clean_equal_checkout_snapshots', before == after and before['status'] == '')
            check(prefix + 'exact_reviewed_recovery_paths_present_in_CI_snapshot',
                  all(before['files'].get(name) == pin for name, pin in recovery_pins.items())
                  and before['files'].get('docs/adr/experiments/0454-ci-recovery/independent-review.json')
                  == RECOVERY_REVIEW_SHA)
            check(prefix + 'Ubuntu_runtime_distinct_from_qualified_Darwin_runtime',
                  env['architecture'] == 'x86_64' and env['platform'].startswith('Linux-')
                  and q['inputs']['runtime']['id'] == 'CPython 3.12.14 (darwin; arm64)')
            check(prefix + 'published_Q_sources_collectors_source_review_match_CI_snapshot',
                  all(before['files'].get(name) == pin for name, pin in (actual_sources | actual_collectors).items())
                  and before['files'].get(Q_PATH) == Q_SHA
                  and before['files'].get(q['source_review']['path']) == q['source_review']['sha256'])
            check(prefix + 'complete_successful_pytest',
                  read('pytest.result.json')['returncode'] == summary['exitstatus'] == 0
                  and summary['complete'] is True and summary['incomplete'] == [] and summary['collection_errors'] == [])
            check(prefix + 'nonempty_unique_selected_and_exact_report_keys',
                  bool(selected) and len(selected) == len(set(selected)) and set(phases) == set(selected))
            check(prefix + 'pass_skip_partition_has_no_unreported_outcomes',
                  passed.isdisjoint(skipped) and passed | skipped == set(selected)
                  and all(set(outcomes.values()) <= {'passed', 'skipped'} for outcomes in phases.values()))
            check(prefix + 'every_selected_test_has_independently_complete_phase_structure',
                  all(set(outcomes) <= {'setup', 'call', 'teardown'}
                      and {'setup', 'teardown'} <= set(outcomes)
                      and outcomes['teardown'] == 'passed'
                      and ((outcomes['setup'] == 'skipped' and 'call' not in outcomes)
                           or (outcomes['setup'] == 'passed' and outcomes.get('call') in {'passed', 'skipped'}))
                      for outcomes in phases.values()))
            check(prefix + 'exact_JUnit_nodeids_and_order_without_failure_error',
                  actual_junit_keys == expected_junit_keys
                  and len(expected_junit_keys) == len(set(expected_junit_keys))
                  and len(actual_junit_keys) == len(set(actual_junit_keys))
                  and junit_nodes == selected and Counter(junit_nodes) == Counter(selected)
                  and not any(case.find('failure') is not None or case.find('error') is not None for case in cases))
            event_collections: list[list[str]] = []
            actual_starts: list[str] = []
            event_reports: dict[str, dict[str, str]] = {}
            phase_event_keys: set[tuple[str, str]] = set()
            duplicate_phase_events = 0
            failed_collection_events = 0
            valid_event_durations = True
            with (root / 'pytest/events.jsonl').open('rb') as stream:
                for raw_line in stream:
                    event = decode(raw_line)
                    if event['event'] == 'collection':
                        event_collections.append(event['nodeids'])
                    elif event['event'] == 'start':
                        actual_starts.append(event['nodeid'])
                    elif event['event'] == 'report':
                        key = (event['nodeid'], event['phase'])
                        if key in phase_event_keys:
                            duplicate_phase_events += 1
                        phase_event_keys.add(key)
                        event_reports.setdefault(event['nodeid'], {})[event['phase']] = event['outcome']
                        duration = event['duration_s']
                        valid_event_durations = (valid_event_durations and type(duration) in (float, int)
                                                 and math.isfinite(duration) and duration >= 0)
                    elif event['event'] == 'collect' and event.get('outcome') == 'failed':
                        failed_collection_events += 1
            check(prefix + 'actual_start_order_and_event_collection_match_every_selected_test',
                  actual_starts == selected and event_collections == [selected])
            check(prefix + 'every_unique_flushed_phase_event_matches_complete_summary',
                  event_reports == phases and duplicate_phase_events == 0
                  and len(phase_event_keys) == sum(len(outcomes) for outcomes in phases.values())
                  and failed_collection_events == 0 and valid_event_durations)
            check(prefix + 'all_skip_nodeids_and_reasons_explicit',
                  skipped == {node for nodes in skip_groups.values() for node in nodes}
                  and counts == EXPECTED_SKIPS[lane])
            suites = ET.parse(root / 'junit.xml').findall('.//testsuite')
            check(prefix + 'JUnit_aggregate_counts_match_report_partition',
                  sum(int(suite.get('tests', '0')) for suite in suites) == len(selected)
                  and sum(int(suite.get('skipped', '0')) for suite in suites) == len(skipped)
                  and sum(int(suite.get('errors', '0')) + int(suite.get('failures', '0')) for suite in suites) == 0)
            if lane == 'live':
                old_skips = {group['reason']: set(group['nodeids']) for group in prior_review['skip_groups']}
                check(prefix + 'all_47_skip_nodeids_match_source_reviewed_platform_restrictions',
                      {reason: set(nodes) for reason, nodes in skip_groups.items()} == old_skips
                      and all(before['files'].get(path) == desc['sha256']
                              for path, desc in prior_review['source_checks'].items()))
            check(prefix + 'isolated_editable_CLI_and_native_smoke_succeeded',
                  all(read(name + '.result.json')['returncode'] == 0
                      for name in ['installed-package', 'cli', 'native-smoke', 'conda-explicit']))
            collected: dict[str, list[str]] = {}
            for kind in ['portable', 'live', 'archive']:
                nodes = (root / (kind + '.after')).read_text().splitlines()
                collection = read('collect-' + kind + '.after/summary.json')
                collected[kind] = nodes
                check(prefix + 'valid_' + kind + '_collection',
                      nodes == collection['selected']
                      == (root / ('collect-' + kind + '.after/nodeids.txt')).read_text().splitlines()
                      and len(nodes) == len(set(nodes)) and bool(nodes)
                      and read('collect-' + kind + '.after.result.json')['returncode'] == collection['exitstatus'] == 0
                      and collection['collection_errors'] == [])
            check(prefix + 'selected_order_matches_lane_inventories',
                  selected == collected[lane] == (root / 'pytest/nodeids.txt').read_text().splitlines())
            check(prefix + 'result_count_matches_all_selected_reports',
                  result['lane'] == lane and result['tests'] == len(selected) == len(phases) == len(cases))
            snapshots[lane] = before
            inventories[lane] = collected
            lane_reports[lane] = {
                'artifact_root': str(root), 'environment': env,
                'selected': len(selected), 'passed': len(passed), 'skipped': len(skipped),
                'class_based_JUnit_cases': sum(len(node.partition('[')[0].split('::')) > 2 for node in selected),
                'exact_ordered_JUnit_key_sha256': sha((json.dumps(actual_junit_keys, indent=2) + '\n').encode()),
                'failures': 0, 'errors': 0, 'frozen_files': len(before['files']),
                'elapsed_pytest_s': read('pytest.result.json')['elapsed_s'],
                'skip_groups': [{'reason': reason, 'count': len(nodes), 'nodeids': nodes}
                                for reason, nodes in skip_groups.items()],
                'artifact_sha256': {name: sha((root / name).read_bytes()) for name in [
                    'result.json', 'verified.json', 'pytest.result.json', 'pytest/summary.json',
                    'junit.xml', 'snapshot.before.json', 'snapshot.after.json', 'environment.json',
                    'history.json', lane + '.after', 'pytest/nodeids.txt', 'pytest/events.jsonl']},
            }
        check('both_lanes_measured_identical_clean_published_checkout', snapshots['portable'] == snapshots['live'])
        check('all_three_collections_identical_across_independent_jobs', inventories['portable'] == inventories['live'])
        check('portable_live_inventories_disjoint',
              set(inventories['portable']['portable']).isdisjoint(inventories['portable']['live']))
        portable_skips = {node for group in lane_reports['portable']['skip_groups'] for node in group['nodeids']}
        spk_node = 'tests/test_trajectory_spk.py::test_spk_record_selector_matches_inspected_binary'
        check('portable_skips_are_exact_archive_inventory_plus_one_named_inspection_platform_skip',
              portable_skips == set(inventories['portable']['archive']) | {spk_node}
              and spk_node not in set(inventories['portable']['archive'])
              and next(group['nodeids'] for group in lane_reports['portable']['skip_groups']
                       if group['reason'] == 'No static SPK reader observation for this platform') == [spk_node])
        check('required_history_checks_identical_in_both_jobs',
              load(args.portable / 'history.json') == load(args.live / 'history.json'))
        report['lanes'] = lane_reports

        workflow = load(args.run_json)
        jobs = workflow['jobs']
        by_name = {job['name']: job for job in jobs}
        check('exact_completed_successful_push_workflow',
              workflow['databaseId'] == RUN_ID and workflow['headSha'] == QUALIFIED_HEAD
              and workflow['event'] == 'push' and workflow['status'] == 'completed'
              and workflow['conclusion'] == 'success')
        check('all_four_required_jobs_explicitly_completed_successfully',
              len(jobs) == len(by_name) == 4 and set(by_name) == REQUIRED_JOBS
              and all(job['status'] == 'completed' and job['conclusion'] == 'success' for job in jobs))
        report['workflow'] = workflow
        remote_raw = args.remote_output.read_bytes()
        remote_lines = [line.split() for line in remote_raw.decode().splitlines() if line.strip()]
        check('saved_actual_origin_dev_equals_reviewed_documentation_tip',
              remote_lines == [[DOCUMENTATION_TIP, 'refs/heads/dev']])
        check('documentation_tip_has_only_qualified_recovery_parent',
              git('show', '-s', '--format=%P', DOCUMENTATION_TIP).decode().split() == [QUALIFIED_HEAD])
        doc_ancestry = subprocess.run(['git', '-C', str(repo), 'merge-base', '--is-ancestor',
                                       QUALIFIED_HEAD, DOCUMENTATION_TIP], capture_output=True, check=False)
        check('qualified_CI_commit_is_ancestor_of_actual_documentation_tip', doc_ancestry.returncode == 0)
        allowed_doc_paths = ['CURRENT_STATE.md', 'openspec/specs/visual-transfer-explorer/spec.md']
        doc_changed = sorted(filter(None, git('diff', '--name-only', '-z', QUALIFIED_HEAD,
                                              DOCUMENTATION_TIP).decode().split('\0')))
        check('remote_advance_changes_exactly_two_reviewed_documentation_paths', doc_changed == allowed_doc_paths)
        def tracked_tree(revision: str) -> dict[str, tuple[str, ...]]:
            entries: dict[str, tuple[str, ...]] = {}
            for record in git('ls-tree', '-r', '-z', revision).split(b'\0'):
                if record:
                    metadata, name = record.split(b'\t', 1)
                    entries[name.decode()] = tuple(metadata.decode().split())
            return entries
        qualified_tree, doc_tree = tracked_tree(QUALIFIED_HEAD), tracked_tree(DOCUMENTATION_TIP)
        check('all_tracked_bytes_and_modes_outside_the_two_docs_are_identical',
              {name: entry for name, entry in qualified_tree.items() if name not in allowed_doc_paths}
              == {name: entry for name, entry in doc_tree.items() if name not in allowed_doc_paths})
        old_evidence_names = {name for name in qualified_tree if name.startswith('docs/adr/experiments/')}
        check('Q_and_every_old_evidence_blob_remain_identical_at_actual_remote_tip',
              all(doc_tree.get(name) == qualified_tree[name] for name in old_evidence_names)
              and git('show', DOCUMENTATION_TIP + ':' + Q_PATH) == q_raw)
        spec_path = 'openspec/specs/visual-transfer-explorer/spec.md'
        old_spec = blob(spec_path).decode()
        new_spec = git('show', DOCUMENTATION_TIP + ':' + spec_path).decode()
        old_purpose = 'TBD - created by archiving change refine-physical-trajectory. Update Purpose after archive.'
        new_purpose = ('Provide an explicitly invoked interactive explorer for visible mission inputs, M2 transfer '
                       'candidates and their approximate two-body trajectories, with scientific units, model limits '
                       'and propellant feasibility shown alongside the results.')
        check('visual_explorer_delta_is_only_the_reviewed_Purpose_replacement',
              old_spec.count(old_purpose) == 1 and new_spec == old_spec.replace(old_purpose, new_purpose, 1))
        check('visual_explorer_requirement_section_byte_identical',
              old_spec.split('## Requirements\n', 1)[1] == new_spec.split('## Requirements\n', 1)[1])
        numstat = sorted(line.split('\t') for line in git('diff', '--numstat', QUALIFIED_HEAD,
                                                          DOCUMENTATION_TIP).decode().splitlines())
        check('documentation_delta_counts_are_state_plus_one_and_Purpose_one_for_one',
              numstat == sorted([['1', '0', 'CURRENT_STATE.md'], ['1', '1', spec_path]]))
        v2_raw = Path('/private/tmp/e45-ci-recovery-publication-verifier-v2.py').read_bytes()
        v2_review_raw = Path('/private/tmp/e45-ci-recovery-publication-review-v2.json').read_bytes()
        v2_review = decode(v2_review_raw)
        check('V2_script_and_failed_review_preserved_unchanged',
              sha(v2_raw) == V2_VERIFIER_SHA and sha(v2_review_raw) == V2_REVIEW_SHA
              and v2_review['verdict'] == 'blocker'
              and v2_review['failed_checks'] == ['portable:exact_JUnit_nodeids_and_order_without_failure_error',
                                                 'saved_actual_origin_dev_equals_qualified_recovery'])
        report['remote_evidence'] = {'path': str(args.remote_output), 'sha256': sha(remote_raw),
                                     'lines': remote_lines, 'qualified_CI_head': QUALIFIED_HEAD,
                                     'documentation_tip': DOCUMENTATION_TIP,
                                     'changed_documentation_paths': doc_changed,
                                     'unchanged_evidence_blob_count': len(old_evidence_names),
                                     'CI_ran_on_documentation_tip': False}
        report['verifier_correction'] = {
            'V2_verifier_sha256': V2_VERIFIER_SHA, 'V2_blocker_report_sha256': V2_REVIEW_SHA,
            'JUnit': 'Forward selected-nodeid to exact (classname,name) keys, preserving class components and parameters; exact order remains mandatory.',
            'remote': 'Exact recorded documentation-only descendant, qualified SHA ancestry, two exact doc paths and all other tracked bytes/modes unchanged; no CI claim for the descendant.'}
        report['input_sha256'] = {'workflow_json': sha(args.run_json.read_bytes()),
                                  'independent_live_review': sha(prior_review_raw),
                                  'independent_recovery_review': sha(recovery_raw)}
    except Exception as error:
        # A partial report is a blocker; earlier successful observations remain visible.
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
        checks['all_required_inputs_and_shapes_present'] = False
    report['verdict'] = 'pass' if checks and all(checks.values()) else 'blocker'
    report['failed_checks'] = [name for name, value in checks.items() if value is not True]
    with args.output.open('x') as output:
        output.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n')
    print(json.dumps({'output': str(args.output), 'verdict': report['verdict'],
                      'checks': len(checks), 'failed_checks': report['failed_checks'],
                      'error': report.get('error')}, indent=2))
    return 0 if report['verdict'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Review one saved hosted PORTABLE lane using only stdlib, ZIP bytes and Git blobs.

This is a prospective PORTABLE-only review for 2a57e25 / CI 51746786608 attempt 2.
Preparing this script establishes no portable outcome; saved artifacts are
opened and assessed only when this verifier is later invoked.
It uses the original ADR0454 verifier's exact JUnit address normalization,
phase structure and ordered event checks, but does not execute that historical
verifier or reuse its old head, remote-tip, workflow-success or two-lane claims.
No project modules, tests, native libraries, scientific imports, receipt replay,
retained admission/audit claims, ZIP extraction or network are invoked.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

REPO = Path('/Users/agrudin/dev/my/ariadna')
ROOT = Path('/private/tmp/ariadna-e45-ci-2a57e25-attempt2-artifacts-20261225')
ZIP = ROOT / 'validation-portable-51746786608-2.zip'
OUTPUT = ROOT / 'portable-independent-review.json'
OBS_ROOT = Path('/private/tmp/ariadna-e45-ci-2a57e25-attempt2-20261225')
OBS_META: Path | None = None
OBS_RAW: Path | None = None
HEAD = '2a57e25cf0ce5ec83a9699c367845edfcb0dc3ff'
RUN_ID = 51746786608
ATTEMPT = 2
Q_PATH = 'docs/adr/experiments/0453-integrated-ignition-qualification.json'
Q_SHA = 'bee4c0399c2dca8c9d1ee38b062f4ebf01fa22c9d84275beef3352187079271c'
OLD_LIVE_PATH = 'docs/adr/experiments/0453-merged-ci-attempt1/independent-live-review.json'
OLD_LIVE_SHA = 'f96f58a89c407dced92edaf93960ec6372fb61ac19c93d73800bb4c707f33246'
ORIGINAL_VERIFIER = 'docs/adr/experiments/0454-merged-ci-result/independent-verifier.py'
EXPECTED_SKIPS = {
    'exact historical-environment check; enable with --run-archive': 52,
    'pinned native Time ABI': 1,
    'No static SPK reader observation for this platform': 1,
}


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


def git(*args: str) -> bytes:
    return subprocess.check_output(['git', '-C', str(REPO), *args], stderr=subprocess.PIPE)


def blob(path: str) -> bytes:
    if PurePosixPath(path).is_absolute() or '..' in PurePosixPath(path).parts:
        raise ValueError('unsafe repository blob path')
    return git('show', HEAD + ':' + path)


def junit_key(nodeid: str) -> tuple[str, str]:
    address, bracket, parameters = nodeid.partition('[')
    parts = address.split('::')
    parts[0] = parts[0].removesuffix('.py').replace('/', '.')
    return '.'.join(parts[:-1]), parts[-1] + bracket + parameters


def main() -> int:
    global ZIP, OUTPUT, OBS_META, OBS_RAW
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path, default=ZIP,
                        help='Saved complete portable artifact ZIP; never extracted')
    parser.add_argument('--observation', type=Path, required=True,
                        help='Saved gh run view JSON stdout with attempt/databaseId/headSha/event/status/conclusion/jobs')
    parser.add_argument('--observation-meta', type=Path,
                        help='Optional separately saved outer observation metadata with returncode/at_utc')
    parser.add_argument('--output', type=Path, default=OUTPUT,
                        help='New external JSON path; existing output is never overwritten')
    args = parser.parse_args()
    ZIP, OUTPUT, OBS_META, OBS_RAW = args.zip, args.output, args.observation_meta, args.observation
    if OUTPUT.resolve() == REPO.resolve() or REPO.resolve() in OUTPUT.resolve().parents:
        raise ValueError('review output must be outside the repository')
    checks: dict[str, bool] = {}
    report: dict[str, object] = {
        'schema': 'ariadna-e45-exact-head-hosted-portable-independent-review-v1',
        'reviewed_at_utc': datetime.now(timezone.utc).isoformat(),
        'scope': 'Saved PORTABLE ZIP and saved CI observation; read-only Git blobs; stdlib only.',
        'expected_head': HEAD, 'ci_run_id': RUN_ID, 'ci_attempt': ATTEMPT,
        'portable_only': True, 'workflow_success_established': False,
        'portable_completion_established': False, 'live_completion_established': False,
        'no_project_imports_tests_native_science_receipt_replay_or_retained_claims': True,
        'verifier_sha256': sha(Path(__file__).read_bytes()),
        'historical_verifier_adaptation': {
            'read_source_path': ORIGINAL_VERIFIER,
            'read_source_sha256': sha(blob(ORIGINAL_VERIFIER)),
            'executed_historical_verifier': False,
            'exact_identity_changes': {
                'head': HEAD, 'run_id': RUN_ID, 'attempt': ATTEMPT,
                'lane': 'portable', 'input': str(ZIP),
            },
            'retained_checks': 'Exact JUnit address mapping/order, selected/start/phase/event and frozen/source/Q checks.',
            'out_of_scope': 'Historical head/remote ancestry/recovery change assumptions and whole-workflow/two-lane success.',
        },
        'checks': checks,
        'limitations': [
            'This review establishes only the saved completed PORTABLE lane, not live or aggregate CI success.',
            'All-four-required-job and aggregate-workflow success must be checked separately by the caller.',
            'Ubuntu x86_64 is distinct from the retained Darwin arm64 native mission runtime.',
            'Explicit platform skips are not executed native qualification.',
            'No raw native archive, Q receipt replay, mission input admission, cold mission audit or scientific invocation occurred.',
            'Every snapshot path is matched to Git inventory; production/test/tool/config blob bytes are independently hashed. Historical docs/archive bytes are not independently reread here.',
            'No GitHub artifact API response was supplied to this review; actual raw ZIP/member metadata is preserved without invented API digest or ID.',
        ],
    }

    def check(name: str, condition: object) -> None:
        checks[name] = condition is True

    try:
        if OUTPUT.exists():
            raise FileExistsError('refuse to overwrite an existing review')
        initial_zip_sha = sha(ZIP.read_bytes())
        with zipfile.ZipFile(ZIP) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            check('zip_unique_safe_regular_members', len(names) == len(set(names)) and all(
                not entry.is_dir() and not PurePosixPath(entry.filename).is_absolute()
                and '..' not in PurePosixPath(entry.filename).parts
                and not stat.S_ISLNK(entry.external_attr >> 16)
                and not entry.flag_bits & 1 for entry in entries))
            raw = {entry.filename: archive.read(entry) for entry in entries}
            check('zip_CRC_and_length_valid_for_every_member', archive.testzip() is None
                  and all(len(raw[entry.filename]) == entry.file_size for entry in entries))
            report['raw_zip'] = {
                'path': str(ZIP), 'bytes': ZIP.stat().st_size, 'sha256': initial_zip_sha,
                'comment_hex': archive.comment.hex(), 'members': len(entries),
                'uncompressed_bytes': sum(entry.file_size for entry in entries),
                'member_manifest': [{
                    'path': entry.filename, 'bytes': entry.file_size,
                    'compressed_bytes': entry.compress_size,
                    'sha256': sha(raw[entry.filename]), 'CRC32': f'{entry.CRC:08x}',
                    'ZIP_date_time': list(entry.date_time), 'compress_type': entry.compress_type,
                    'create_system': entry.create_system, 'external_attr': entry.external_attr,
                    'flag_bits': entry.flag_bits,
                } for entry in entries],
            }

        def read(name: str) -> object:
            return decode(raw[name])

        result, verified = read('result.json'), read('verified.json')
        before, after = read('snapshot.before.json'), read('snapshot.after.json')
        env, summary = read('environment.json'), read('pytest/summary.json')
        phases, selected = summary['reports'], summary['selected']
        q_raw = blob(Q_PATH)
        q = decode(q_raw)
        check('exact_published_Q_sha256', sha(q_raw) == Q_SHA)
        source_paths = sorted(path for path in git('ls-tree', '-r', '--name-only', '-z', HEAD,
                                                 '--', 'src/space_nav').decode().split('\0') if path.endswith('.py'))
        actual_sources = {path: sha(blob(path)) for path in source_paths}
        actual_collectors = {path: sha(blob(path)) for path in q['collector_source_sha256']}
        check('all_164_exact_head_production_sources_match_Q',
              len(actual_sources) == 164 and actual_sources == q['inputs']['sources'])
        check('both_exact_head_collectors_match_Q',
              len(actual_collectors) == 2 and actual_collectors == q['collector_source_sha256'])
        encoded_sources = (json.dumps(actual_sources, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')
        check('source_compatibility_digest_matches_exact_published_map',
              sha(encoded_sources) == q['source_compatibility']['new_sources_sha256'])
        review_raw = blob(q['source_review']['path'])
        source_review = decode(review_raw)
        check('authenticated_source_review_matches_sources_collectors_compatibility',
              sha(review_raw) == q['source_review']['sha256']
              and source_review['passed'] is True and source_review['reviewed'] is True
              and source_review['blockers'] == []
              and source_review['verified_source_sha256'] == actual_sources
              and source_review['collector_source_sha256'] == actual_collectors
              and source_review['compatibility'] == q['source_compatibility'])
        check('Q_stays_qualification_only_with_false_physical_and_target_flags',
              q['qualification_only'] is True and q['retained_executed'] is False
              and q['physical_validation'] is False and q['target_closure'] is False)
        inventory = decode(blob('docs/adr/experiments/0453-qualification/inventory.json'))
        check('all_original_inventory_fields_match_Q', all(q[key] == value for key, value in inventory.items()))
        report['source_binding'] = {
            'qualification_path': Q_PATH, 'qualification_sha256': sha(q_raw),
            'production_sources': len(actual_sources), 'collector_source_sha256': actual_collectors,
            'source_review_path': q['source_review']['path'], 'source_review_sha256': sha(review_raw),
            'qualified_Darwin_runtime_id': q['inputs']['runtime']['id'],
        }

        check('all_lane_identity_records_exact_expected_head',
              result['head'] == verified['head'] == env['head'] == before['head'] == after['head'] == HEAD)
        check('all_runner_checks_and_verified_explicitly_succeed',
              result['success'] is True and verified == result and bool(result['checks'])
              and all(value is True for value in result['checks'].values()))
        check('clean_equal_checkout_snapshots', before == after and before['status'] == '')
        tree_paths = set(filter(None, git('ls-tree', '-r', '--name-only', '-z', HEAD).decode().split('\0')))
        check('full_snapshot_inventory_exactly_matches_all_4259_tracked_paths',
              len(before['files']) == len(tree_paths) == 4259 and set(before['files']) == tree_paths
              and all(isinstance(pin, str) and len(pin) == 64
                      and all(char in '0123456789abcdef' for char in pin) for pin in before['files'].values()))
        executable_paths = sorted(path for path in tree_paths if path.startswith(('src/', 'tests/', 'scripts/', '.github/'))
                                  or path in {'Makefile', 'pyproject.toml', 'environment.yml', '.gitattributes', '.gitignore'})
        executable_pins = {path: sha(blob(path)) for path in executable_paths}
        check('all_snapshot_production_test_tool_workflow_config_bytes_match_exact_Git_blobs',
              all(before['files'].get(path) == pin for path, pin in executable_pins.items()))
        check('snapshot_Q_source_review_sources_collectors_all_exact',
              all(before['files'].get(path) == pin for path, pin in (actual_sources | actual_collectors).items())
              and before['files'].get(Q_PATH) == Q_SHA
              and before['files'].get(q['source_review']['path']) == q['source_review']['sha256'])
        check('Ubuntu_runtime_is_distinct_from_qualified_Darwin_runtime',
              env['architecture'] == 'x86_64' and env['platform'].startswith('Linux-')
              and env['python'].startswith('3.12.14 ')
              and q['inputs']['runtime']['id'] == 'CPython 3.12.14 (darwin; arm64)')

        check('pytest_complete_zero_exit_no_incomplete_or_collection_errors',
              read('pytest.result.json')['returncode'] == summary['exitstatus'] == 0
              and summary['complete'] is True and summary['incomplete'] == [] and summary['collection_errors'] == [])
        check('nonempty_unique_selected_and_exact_report_keys', bool(selected)
              and len(selected) == len(set(selected)) and set(phases) == set(selected))
        passed = {node for node, outcomes in phases.items() if outcomes.get('call') == 'passed'}
        skipped = {node for node, outcomes in phases.items() if 'skipped' in outcomes.values()}
        check('pass_skip_partition_has_no_missing_or_failed_outcomes',
              passed.isdisjoint(skipped) and passed | skipped == set(selected)
              and all(set(outcomes.values()) <= {'passed', 'skipped'} for outcomes in phases.values()))
        check('every_selected_test_has_independently_complete_phase_structure', all(
            set(outcomes) <= {'setup', 'call', 'teardown'} and {'setup', 'teardown'} <= set(outcomes)
            and outcomes['teardown'] == 'passed'
            and ((outcomes['setup'] == 'skipped' and 'call' not in outcomes)
                 or (outcomes['setup'] == 'passed' and outcomes.get('call') in {'passed', 'skipped'}))
            for outcomes in phases.values()))
        junit = ET.fromstring(raw['junit.xml'])
        cases = junit.findall('.//testcase')
        expected_keys = [junit_key(node) for node in selected]
        actual_keys = [(case.get('classname'), case.get('name')) for case in cases]
        check('JUnit_exact_selected_address_identity_and_order_without_failure_error',
              actual_keys == expected_keys and len(expected_keys) == len(set(expected_keys))
              and len(actual_keys) == len(set(actual_keys))
              and not any(case.find('failure') is not None or case.find('error') is not None for case in cases))
        skip_groups: dict[str, list[str]] = {}
        # Exact cardinality/order is checked above; keep this stdlib review
        # compatible with the host's Python 3.9 without importing the project.
        for node, case in zip(selected, cases):
            skip = case.find('skipped')
            if skip is not None:
                skip_groups.setdefault(skip.get('message', ''), []).append(node)
        skip_counts = {reason: len(nodes) for reason, nodes in skip_groups.items()}
        check('all_54_skips_have_exact_explicit_archive_or_platform_reasons',
              skip_counts == EXPECTED_SKIPS and skipped == {node for nodes in skip_groups.values() for node in nodes})
        old_live_raw = blob(OLD_LIVE_PATH)
        old_live = decode(old_live_raw)
        check('prior_independent_SPK_guard_source_review_authenticated', sha(old_live_raw) == OLD_LIVE_SHA
              and old_live['verdict'] == 'pass' and all(v is True for v in old_live['checks'].values()))
        spk_path = 'tests/test_trajectory_spk.py'
        check('portable_SPK_guard_source_matches_prior_review_and_exact_CI_snapshot',
              before['files'].get(spk_path) == old_live['source_checks'][spk_path]['sha256'] == sha(blob(spk_path)))
        spk_observation_path = 'tests/data/m3_spk_selector_observation.json'
        spk_observation_raw = blob(spk_observation_path)
        spk_observation = decode(spk_observation_raw)
        check('SPK_observation_is_explicit_Darwin_arm64_with_exact_CI_snapshot_bytes',
              (spk_observation['system'], spk_observation['machine']) == ('Darwin', 'arm64')
              and before['files'].get(spk_observation_path) == sha(spk_observation_raw))
        suites = junit.findall('.//testsuite')
        check('JUnit_aggregate_tests_skips_errors_failures_match_phase_partition',
              sum(int(suite.get('tests', '0')) for suite in suites) == len(selected)
              and sum(int(suite.get('skipped', '0')) for suite in suites) == len(skipped)
              and sum(int(suite.get('failures', '0')) + int(suite.get('errors', '0')) for suite in suites) == 0)
        collections, starts, event_reports = [], [], {}
        phase_keys: set[tuple[str, str]] = set()
        duplicate_events = failed_collections = 0
        valid_durations = True
        event_types: Counter[str] = Counter()
        for line in raw['pytest/events.jsonl'].splitlines():
            event = decode(line)
            event_types[event['event']] += 1
            if event['event'] == 'collection':
                collections.append(event['nodeids'])
            elif event['event'] == 'start':
                starts.append(event['nodeid'])
            elif event['event'] == 'report':
                key = event['nodeid'], event['phase']
                duplicate_events += key in phase_keys
                phase_keys.add(key)
                event_reports.setdefault(event['nodeid'], {})[event['phase']] = event['outcome']
                duration = event['duration_s']
                valid_durations = valid_durations and type(duration) in (float, int) and math.isfinite(duration) and duration >= 0
            elif event['event'] == 'collect' and event.get('outcome') == 'failed':
                failed_collections += 1
        check('actual_start_and_collection_order_exactly_matches_selected', starts == selected and collections == [selected])
        check('unique_flushed_phase_events_exactly_match_complete_summary',
              event_reports == phases and duplicate_events == 0
              and len(phase_keys) == sum(len(v) for v in phases.values())
              and failed_collections == 0 and valid_durations)
        inventories: dict[str, list[str]] = {}
        for kind in ('portable', 'live', 'archive'):
            nodes = raw[kind + '.after'].decode().splitlines()
            collection = read('collect-' + kind + '.after/summary.json')
            inventories[kind] = nodes
            check('valid_' + kind + '_collection_inventory', nodes == collection['selected']
                  == raw['collect-' + kind + '.after/nodeids.txt'].decode().splitlines()
                  and len(nodes) == len(set(nodes)) and bool(nodes)
                  and read('collect-' + kind + '.after.result.json')['returncode'] == collection['exitstatus'] == 0
                  and collection['collection_errors'] == [])
        check('selected_order_exactly_matches_portable_inventory_and_saved_nodeids',
              selected == inventories['portable'] == raw['pytest/nodeids.txt'].decode().splitlines())
        spk_node = 'tests/test_trajectory_spk.py::test_spk_record_selector_matches_inspected_binary'
        check('portable_skip_nodeids_exactly_equal_archive_inventory_plus_one_SPK_platform_skip',
              skipped == set(inventories['archive']) | {spk_node}
              and len(inventories['archive']) == 53 and spk_node not in set(inventories['archive'])
              and skip_groups.get('No static SPK reader observation for this platform') == [spk_node])
        check('portable_live_inventories_disjoint', set(inventories['portable']).isdisjoint(inventories['live']))
        check('actual_result_count_exactly_matches_expected_12154_selected_reports_and_JUnit',
              result['lane'] == 'portable' and result['tests'] == len(selected) == len(phases) == len(cases) == 12154)
        check('actual_pass_and_skip_counts_exhaust_selected_without_invented_outcomes',
              len(passed) > 0 and len(skipped) == 54 and len(passed) + len(skipped) == len(selected))
        check('saved_isolated_editable_CLI_native_smoke_conda_commands_succeeded',
              all(read(name + '.result.json')['returncode'] == 0
                  for name in ('installed-package', 'cli', 'native-smoke', 'conda-explicit')))
        history = read('history.json')
        check('all_saved_historical_objects_and_paths_exist_readonly', bool(history)
              and all(git('cat-file', '-t', revision).strip() == b'commit'
                      and all(git('cat-file', '-t', revision + ':' + path).strip() == b'blob' for path in paths)
                      for revision, paths in history.items()))
        assert OBS_RAW is not None
        obs_raw = OBS_RAW.read_bytes()
        obs_meta_raw = None if OBS_META is None else OBS_META.read_bytes()
        obs_meta = None if obs_meta_raw is None else decode(obs_meta_raw)
        obs = decode(obs_raw)
        jobs = {job['name']: job for job in obs['jobs']}
        portable_job = jobs['portable regression']
        check('saved_observation_exact_run_attempt_head_and_successful_portable_job',
              (obs_meta is None or obs_meta['returncode'] == 0)
              and obs['databaseId'] == RUN_ID and obs['attempt'] == ATTEMPT
              and obs['headSha'] == HEAD and obs['event'] == 'push'
              and portable_job['status'] == 'completed' and portable_job['conclusion'] == 'success')
        important_steps = {'Run complete required lane', 'Verify mandatory completion and reports',
                           'Sanitize all published lane evidence', 'Upload available lane evidence'}
        steps = {step['name']: step for step in portable_job['steps']}
        check('hosted_portable_required_execution_verification_and_upload_steps_successful',
              all(name in steps and steps[name]['status'] == 'completed' and steps[name]['conclusion'] == 'success'
                  for name in important_steps))
        check('raw_ZIP_unchanged_after_review', sha(ZIP.read_bytes()) == initial_zip_sha)
        report['lane'] = {
            'selected': len(selected), 'passed': len(passed), 'skipped': len(skipped),
            'failures': 0, 'errors': 0, 'frozen_files': len(before['files']),
            'independently_hashed_executable_test_tool_config_paths': len(executable_pins),
            'elapsed_pytest_s': read('pytest.result.json')['elapsed_s'], 'environment': env,
            'selected_order_sha256': sha(raw['pytest/nodeids.txt']),
            'exact_ordered_JUnit_key_sha256': sha((json.dumps(actual_keys, indent=2) + '\n').encode()),
            'class_based_JUnit_cases': sum(len(node.partition('[')[0].split('::')) > 2 for node in selected),
            'event_types': dict(event_types), 'phase_events': len(phase_keys),
            'skip_groups': [{'reason': reason, 'count': len(nodes), 'nodeids': nodes}
                            for reason, nodes in skip_groups.items()],
            'inventory_counts': {kind: len(nodes) for kind, nodes in inventories.items()},
            'history_object_count': len(history), 'history_path_count': sum(map(len, history.values())),
        }
        report['saved_workflow_observation'] = {
            'metadata_path': None if OBS_META is None else str(OBS_META),
            'metadata_sha256': None if obs_meta_raw is None else sha(obs_meta_raw),
            'stdout_path': str(OBS_RAW), 'stdout_sha256': sha(obs_raw),
            'at_utc': None if obs_meta is None else obs_meta.get('at_utc'),
            'workflow_status': obs['status'], 'workflow_conclusion': obs['conclusion'],
            'portable_job': portable_job,
            'other_job_statuses': {name: {'status': job['status'], 'conclusion': job['conclusion']}
                                   for name, job in jobs.items() if name != 'portable regression'},
            'all_four_required_jobs_success_established_by_this_review': False, 'url': obs['url'],
        }
    except Exception as error:
        checks['all_required_input_shapes_and_processing_succeeded'] = False
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
    report['failed_checks'] = [name for name, value in checks.items() if value is not True]
    report['verdict'] = 'pass_for_saved_portable_lane_only' if checks and all(checks.values()) else 'blocker'
    report['portable_completion_established'] = report['verdict'] == 'pass_for_saved_portable_lane_only'
    with OUTPUT.open('x') as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n')
    print(json.dumps({'output': str(OUTPUT), 'verdict': report['verdict'], 'checks': len(checks),
                      'failed_checks': report['failed_checks'], 'error': report.get('error')}, indent=2))
    return 0 if report['verdict'] == 'pass_for_saved_portable_lane_only' else 1


if __name__ == '__main__':
    sys.exit(main())

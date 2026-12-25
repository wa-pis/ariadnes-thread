#!/usr/bin/env python3
"""Combine saved exact-head CI metadata and already completed independent reviews.

Stdlib reads only. No project imports, tests, native/scientific calls, receipt
admission, qualification replay or scientific cold audit is performed. The
earlier LIVE verifier is not executed again.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path('/private/tmp/ariadna-e45-ci-2a57e25-attempt2-artifacts-20261225')
OBS = Path('/private/tmp/ariadna-e45-ci-2a57e25-attempt2-20261225')
HEAD = '2a57e25cf0ce5ec83a9699c367845edfcb0dc3ff'
RUN = 51746786608
ATTEMPT = 2
Q_SHA = 'bee4c0399c2dca8c9d1ee38b062f4ebf01fa22c9d84275beef3352187079271c'
LIVE_REVIEW_SHA = 'c19ccfd9cdd76efd9d75e4c0f130e6c7637865dc5a35351381b2d2549cc6829d'
PORTABLE_SCRIPT_SHA = 'cc6c37240f37b85e61235915967f388b2315e778d15fb7b386ae5419fab145a4'
REQUIRED_JOBS = {'Python quality', 'portable regression', 'live regression', 'Python quality and scientific tests'}
EXPECTED_ARTIFACTS = {
    'portable': (17852421182, '1b0d630250c248ddcee2aa37cda33fa4c3162a96e4f9d30c0cb788edcd769448'),
    'live': (17843953914, '693ab21944e253a9e3d30a620fc980cfd15f9c17d06e50d55b1c1f254b2cb0b0'),
}


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def pairs(values: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in values:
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


def descriptor(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}


def main() -> int:
    checks: dict[str, bool] = {}
    report: dict[str, object] = {
        'schema': 'ariadna-e45-exact-requested-head-final-CI-independent-review-v1',
        'reviewed_at_utc': datetime.now(timezone.utc).isoformat(),
        'scope': 'Saved workflow/metadata/ZIP bytes plus prior independent reviews; no scientific or project execution.',
        'head': HEAD, 'run_id': RUN, 'attempt': ATTEMPT, 'checks': checks,
        'verifier_sha256': sha(Path(__file__).read_bytes()),
        'new_LIVE_verifier_executions': 0, 'new_portable_verifier_executions': 0,
        'scientific_entry_or_audit_or_qualification_replay': False,
        'physical_validation': False, 'target_closure': False,
        'new_hosted_CI_claim_for604e155': False,
        'limitations': [
            'This CI run measures exact requested2a57e25, not later preserved604e155.',
            'Original LIVE review retains its then-pending workflow observation unchanged; this final review adds the saved completed observation.',
            'Ubuntu x86_64 explicit platform skips remain distinct from genuine Darwin native qualification.',
            'Native/scientific qualification archives and retained mission data are not replayed or audited here.',
            'Hosted test elapsed time is retained; hosted CPU, peak RSS and SPICE query counts are not inferred.',
        ],
    }

    def check(name: str, value: object) -> None:
        checks[name] = value is True

    try:
        raw_workflow = (OBS / 'observation-000216.stdout').read_bytes()
        workflow = decode(raw_workflow)
        observation_meta = load(OBS / 'observation-000216.json')
        outcome = load(OBS / 'outcome.json')
        metadata = load(ROOT / 'github-artifact-metadata-final.json')
        check('exact_requested_workflow_run_attempt_head_push_completed_success',
              observation_meta['returncode'] == 0 and workflow['databaseId'] == RUN
              and workflow['attempt'] == ATTEMPT and workflow['headSha'] == HEAD
              and workflow['event'] == 'push' and workflow['status'] == 'completed' and workflow['conclusion'] == 'success')
        jobs = {job['name']: job for job in workflow['jobs']}
        check('all_four_required_jobs_uniquely_and_explicitly_completed_successfully',
              len(jobs) == len(workflow['jobs']) == 4 and set(jobs) == REQUIRED_JOBS
              and all(job['status'] == 'completed' and job['conclusion'] == 'success' for job in jobs.values()))
        check('no_required_job_step_pending_cancelled_failed_or_timed_out',
              all(step['status'] == 'completed' and step['conclusion'] in {'success', 'skipped'}
                  for job in jobs.values() for step in job['steps']))
        check('observer_outcome_matches_exact_final_raw_workflow',
              outcome['run_id'] == RUN and outcome['attempt'] == ATTEMPT and outcome['head'] == HEAD
              and outcome['exact_CI_success'] is True and outcome['final_observation'] == 'observation-000216.stdout'
              and outcome['scientific_dispatch'] is False)
        artifacts = {artifact['name']: artifact for artifact in metadata['artifacts']}
        check('exactly_two_required_unexpired_exact_head_artifact_metadata_entries',
              metadata['total_count'] == len(artifacts) == len(metadata['artifacts']) == 2
              and set(artifacts) == {f'validation-{lane}-{RUN}-{ATTEMPT}' for lane in EXPECTED_ARTIFACTS})
        reviews, snapshots, inventories, lane_reports = {}, {}, {}, {}
        for lane, (expected_id, expected_zip_sha) in EXPECTED_ARTIFACTS.items():
            name = f'validation-{lane}-{RUN}-{ATTEMPT}'
            archive = ROOT / (name + '.zip')
            zip_raw = archive.read_bytes()
            artifact = artifacts[name]
            check(lane + ':API_artifact_identity_size_digest_and_workflow_all_match_actual_raw_ZIP',
                  artifact['id'] == expected_id and artifact['expired'] is False
                  and artifact['size_in_bytes'] == len(zip_raw)
                  and artifact['digest'] == 'sha256:' + sha(zip_raw) == 'sha256:' + expected_zip_sha
                  and artifact['workflow_run']['id'] == RUN and artifact['workflow_run']['head_sha'] == HEAD
                  and artifact['workflow_run']['head_branch'] == 'dev')
            with zipfile.ZipFile(archive) as stream:
                before = decode(stream.read('snapshot.before.json'))
                after = decode(stream.read('snapshot.after.json'))
                snapshots[lane] = before
                inventories[lane] = {kind: stream.read(kind + '.after').decode().splitlines()
                                     for kind in ('portable', 'live', 'archive')}
                result = decode(stream.read('result.json'))
            check(lane + ':completed_result_and_clean_frozen4259_snapshot_exact_requested_head',
                  result['success'] is True and result['head'] == HEAD
                  and before == after and before['head'] == HEAD and before['status'] == ''
                  and len(before['files']) == 4259)
            review_path = ROOT / (lane + '-independent-review.json')
            review = load(review_path)
            reviews[lane] = review
            check(lane + ':independent_review_passes_all_checks_and_binds_same_raw_ZIP',
                  review['verdict'] == 'pass_for_saved_' + lane + '_lane_only'
                  and review['failed_checks'] == [] and all(value is True for value in review['checks'].values())
                  and review['expected_head'] == HEAD and review['ci_run_id'] == RUN and review['ci_attempt'] == ATTEMPT
                  and review['raw_zip']['sha256'] == sha(zip_raw) and review['raw_zip']['bytes'] == len(zip_raw)
                  and review['source_binding']['qualification_sha256'] == Q_SHA
                  and review['lane']['frozen_files'] == 4259)
            if lane == 'live':
                check('original_completed_LIVE_review_preserved_byte_for_byte_without_reexecution',
                      descriptor(review_path)['sha256'] == LIVE_REVIEW_SHA and len(review['checks']) == 39)
            else:
                preparation = load(ROOT / 'portable-verifier-preparation.json')
                check('portable_verifier_is_exact_prospectively_prepared_script_without_gate_relaxation',
                      sha((ROOT / 'portable-independent-verifier.py').read_bytes())
                      == preparation['script_sha256'] == review['verifier_sha256'] == PORTABLE_SCRIPT_SHA
                      and len(review['checks']) == 41)
                check('portable_observation_binding_is_the_actual_final_workflow',
                      review['saved_workflow_observation']['stdout_sha256'] == sha(raw_workflow))
            lane_reports[lane] = {
                'artifact_API_metadata': artifact, 'raw_ZIP': descriptor(archive),
                'independent_review': descriptor(review_path), 'independent_review_checks': len(review['checks']),
                'selected': review['lane']['selected'], 'passed': review['lane']['passed'],
                'skipped': review['lane']['skipped'], 'failures': review['lane']['failures'],
                'errors': review['lane']['errors'], 'frozen_files': review['lane']['frozen_files'],
                'phase_events': review['lane']['phase_events'], 'elapsed_pytest_s': review['lane']['elapsed_pytest_s'],
                'skip_groups': review['lane']['skip_groups'], 'source_binding': review['source_binding'],
            }
        check('both_jobs_measured_the_same_complete_clean4259_file_checkout', snapshots['portable'] == snapshots['live'])
        check('all_three_ordered_inventories_identical_across_independent_jobs', inventories['portable'] == inventories['live'])
        check('both_review_source_Q_collector_and_source_review_bindings_identical',
              reviews['portable']['source_binding'] == reviews['live']['source_binding'])
        check('actual_hosted_counts_preserve_explicit_portable_and_live_platform_skips',
              (lane_reports['portable']['selected'], lane_reports['portable']['passed'], lane_reports['portable']['skipped'])
              == (12154, 12100, 54)
              and (lane_reports['live']['selected'], lane_reports['live']['passed'], lane_reports['live']['skipped'])
              == (531, 484, 47))
        report['lanes'] = lane_reports
        report['workflow'] = workflow
        report['inputs'] = {name: descriptor(path) for name, path in {
            'final_observation': OBS / 'observation-000216.stdout',
            'final_observation_metadata': OBS / 'observation-000216.json',
            'observer_outcome': OBS / 'outcome.json',
            'actual_GitHub_artifact_metadata': ROOT / 'github-artifact-metadata-final.json',
            'actual_GitHub_artifact_metadata_stderr': ROOT / 'github-artifact-metadata-final.stderr',
            'portable_verifier_source': ROOT / 'portable-independent-verifier.py',
            'portable_verifier_stdout': ROOT / 'portable-independent-verifier.stdout',
            'portable_verifier_stderr': ROOT / 'portable-independent-verifier.stderr',
        }.items()}
        report['portable_verifier_execution'] = {
            'session_execution_count': 1, 'observed_tool_returncode': 0,
            'python': '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python',
            'flags': '-IB', 'stdout_stderr_exclusive': True,
            'source_project_native_science_receipt_or_cold_mission_audit_imports': False,
        }
    except Exception as error:
        checks['all_required_input_shapes_and_processing_succeeded'] = False
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
    report['failed_checks'] = [name for name, value in checks.items() if value is not True]
    report['verdict'] = 'pass_exact_requested_CI_and_saved_artifacts' if checks and all(checks.values()) else 'blocker'
    report['exact_requested_CI_success_independently_established'] = report['verdict'] == 'pass_exact_requested_CI_and_saved_artifacts'
    output = ROOT / 'final-ci-independent-review.json'
    with output.open('x') as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n')
    print(json.dumps({'verdict': report['verdict'], 'checks': len(checks), 'failed_checks': report['failed_checks'],
                      'error': report.get('error'), 'output': str(output)}, indent=2))
    return 0 if report['verdict'] != 'blocker' else 1


if __name__ == '__main__':
    sys.exit(main())

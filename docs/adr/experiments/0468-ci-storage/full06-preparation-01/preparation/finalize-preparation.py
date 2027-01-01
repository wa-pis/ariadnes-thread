"""Package inert Full06 support/monitor readiness; execute no campaign entry point."""
from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PYTHON = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12'
FULL = BASE / 'numerical-ci-qualification-20261231-06'
BOUND = HERE / 'bound-01'
WORKFLOW = '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path: Path) -> dict:
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}


def put(path: Path, value: object) -> None:
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')


def main() -> None:
    controls = json.loads((HERE / 'static-controls-result.json').read_bytes())
    assert controls['passed'] and controls['binder_main_monitor_main_full_api_workload_native_claims_not_executed']
    captures = []
    for prefix in ('static-controls-01', 'ruff-01'):
        path = HERE / (prefix + '.process.json')
        raw = json.loads(path.read_bytes())
        assert raw['raw_wait_status'] == raw['returncode'] == 0
        assert (HERE / (prefix + '.stderr')).read_bytes() == b''
        captures.append({'process': desc(path), 'stdout': desc(HERE / (prefix + '.stdout')),
            'stderr': desc(HERE / (prefix + '.stderr')), 'elapsed_s': raw['elapsed_s']})
    launcher = BOUND / 'full-launch.py'
    readiness_root = BASE / 'postfull-retention-readiness-06'
    commands = {
        'bind_after_root_source_review_immediately_before_freeze': [PYTHON, '-IB', str(HERE / 'bind-full06.py'),
            '--workflow-sha256', WORKFLOW, '--requester-pid', 'UNFILLED_ACTUAL_FRESH_REQUESTER_PID'],
        'prepare_support': [PYTHON, '-IB', str(launcher), 'prepare'],
        'actual_preflight': [PYTHON, '-IB', str(launcher), 'preflight', '--output', str(BOUND / 'preflight-root-01.json')],
        'actual_freeze': [PYTHON, '-IB', str(launcher), 'freeze'],
        'actual_cold': [PYTHON, '-IB', str(launcher), 'cold'],
        'actual_launch_root_only': [PYTHON, '-IB', str(launcher), 'launch'],
        'passive_monitor_after_actual_launch_root_only': [PYTHON, '-IB', str(HERE / 'observe-full06.py'),
            '--intent-sha256', 'UNFILLED_ACTUAL_FULL06_FROZEN_INTENT_SHA256',
            '--output', str(BASE / 'full06-observations-01'), '--interval-s', '30'],
        'read_latest_passive_observation': [PYTHON, '-IB', str(HERE / 'read-full06-progress.py'),
            '--output-root', str(BASE / 'full06-observations-01')],
        'audit_after_actual_natural_success': [PYTHON, '-IB', str(launcher), 'audit'],
        'prepare_actual_final_config_after_root_verdict': [PYTHON, '-IB', str(FULL / 'prepare-retention-config.py'),
            str(BOUND / 'retention-spec.pending.json'), str(readiness_root / 'final-config.json'),
            '--final', '--root-frozen-verdict-confirmed'],
        'actual_retainer_only_after_genuine_final_config': [PYTHON, '-IB', str(FULL / 'retain-e47.py'),
            str(readiness_root / 'final-config.json')],
    }
    readiness_path = HERE / 'readiness.commands.json'
    root_binding = {}
    for path in (BOUND / 'binding.json', BASE / 'full06-bind-01.process.json'):
        if path.is_file():
            root_binding[path.name] = desc(path)
    put(readiness_path, {'schema': 'ariadna-full06-source-only-readiness-v1',
        'actual_preparation_utc': datetime.datetime.now(datetime.UTC).isoformat(),
        'status': 'INITIAL_SOURCE_TEMPLATES_ROOT_BINDING_RECORDED_SEPARATELY',
        'subsequent_root_binding': root_binding,
        'do_not_repeat_already_completed_root_commands': True,
        'full_output': str(FULL), 'campaign_generation_prefix_is_not_actual_launch_date': True,
        'distinct_label': 'org.ariadna.e47.paretoqualification06',
        'canonical_targets': ['docs/adr/experiments/0467-base-qualification.json',
            'docs/adr/experiments/0467-qualification', 'docs/adr/experiments/0467-qualification.json'],
        'initial_template_future_actual': dict.fromkeys(('requester_identity', 'full06_intent', 'source_preflight',
            'head', 'index', 'remote', 'full_result', 'native_packages_same_generation', 'owner_completion',
            'root_verdict', 'final_config', 'retainer_result', 'base_Q', 'current_Q', 'publication', 'hosted_CI', 'science_preflight')),
        'commands': commands,
        'root_execution_order': ['review source', 'finish current reviewed checkout changes',
            'observe fresh requester and bind once', 'prepare and actual remote/source preflight',
            'freeze entire checkout/index/claims/support', 'cold then root launch', 'passive monitor',
            'natural successful terminal', 'root audit', 'final config', 'actual retainer last-frozen check'],
        'external_output_note': 'Create fresh external postfull-retention-readiness-06 before recording final config/retainer. Record every actual command through the unchanged absolute WORK record-command.py. Preserve every failed prefix/output.',
        'freeze_release': 'No canonical/index/support mutation until genuine successful retainer terminal and its final frozen check.',
        'no_command_above_executed_by_preparation_agent': True,
        'unknowns': ['Actual fresh requester PID at root binding/freeze', 'actual source/head/index/remote preflight',
            'actual frozen Full06 intent SHA', 'natural full result/resources/current-generation native packages',
            'actual cleanup/root verdict/final config/retainer', 'new publication/exact-head7job CI/science preflight'],
        'deferred_finite_evidence': 'Root may explicitly add its current208-focused/Ruff/collections/baseline/strict and Full06 startup receipts to a distinct external retention specification after actual descriptors are available; no future success is invented here.'})
    report_path = HERE / 'report.json'
    put(report_path, {'schema': 'ariadna-full06-support-monitor-source-preparation-report-v1',
        'actual_preparation_utc': datetime.datetime.now(datetime.UTC).isoformat(),
        'binder': desc(HERE / 'bind-full06.py'), 'binder_diff': desc(HERE / 'binder-vs-full05.diff'),
        'observer': desc(HERE / 'observe-full06.py'), 'reader': desc(HERE / 'read-full06-progress.py'),
        'observer_diff': desc(HERE / 'observe-full06.py.diff'),
        'reader_diff': desc(HERE / 'read-full06-progress.py.diff'),
        'source_saved_data_controls': desc(HERE / 'static-controls-result.json'),
        'raw_captures': captures, 'readiness': desc(readiness_path),
        'qualification_gates_changed': False,
        'launcher_and_three_support_sources_byte_identical_reviewed_Full05': True,
        'source184_original0465_scope_grants_static_cold_parent_unchanged': True,
        'new_full06_dir_label_stage_commands_support_operand_paths': True,
        'initial_source_template_no_requester_identity_observed_or_carried': True,
        'subsequent_actual_root_binding': root_binding,
        'all_future_actual_success_authority_null': True,
        'historical_Full05_is_failed_no_Q': True,
        'monitor_checks': {'saved0304': {'percent': 47, 'F': 0, 'E': 0},
            'saved0305': {'percent': 51, 'F': 8, 'E': 72, 'failure_error_markers': 80},
            'actual0469_empty_resource_samples_no_IndexError': True,
            'manufactured_empty_ps_return1_stdout_preserved_parser_only': True,
            'actual_complete_Full05_failed_log': {'passed_markers': 12801, 'skipped_markers': 53, 'F': 8, 'E': 72},
            'disk_raw_df_and_statvfs_errors_preserved': True,
            'stdout_and_stderr_size_hash_tail_preserved': True,
            'actual_UTC_recorded_separately_from_generation_path': True,
            'no_monitor_qualification_pass_issued': True},
        'only_pure_controls_and_inert_preview_executed': True,
        'no_binder_monitor_main_prepare_preflight_freeze_cold_launch_Make_native_claim_retainer_API_execution_by_preparation_agent': True,
        'canonical_support_or_scientific_evidence_mutation': False,
        'root_independent_source_review_required': True})
    # Root now owns bound-01 and its subsequent active command receipts. Curate only our closed initial source/preview packet.
    selected = [path for path in sorted(HERE.iterdir()) if path.is_file()]
    selected += [path for path in sorted((HERE / 'preview').rglob('*')) if path.is_file()]
    members = [desc(path) for path in selected]
    members_path = HERE / 'members.json'
    put(members_path, {'schema': 'ariadna-external-evidence-members-v1', 'root': str(HERE),
        'file_count': len(members), 'bytes': sum(row['bytes'] for row in members),
        'members': members, 'self_and_delivery_excluded': True})
    delivery = {'report': desc(report_path), 'readiness': desc(readiness_path), 'members': desc(members_path),
        'binder': desc(HERE / 'bind-full06.py'), 'observer': desc(HERE / 'observe-full06.py'),
        'binder_and_monitor_main_not_executed_by_preparation_agent': True,
        'subsequent_root_binding': root_binding,
        'bound01_root_owned_excluded_from_initial_curation': True}
    put(HERE / 'delivery.json', delivery)
    print(json.dumps(delivery, sort_keys=True))


if __name__ == '__main__':
    main()

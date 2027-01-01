"""Pure saved-data/source checks and inert preview; never run binder/monitor main."""
from __future__ import annotations

import ast
from copy import deepcopy
import datetime
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
BASE = HERE.parent


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def descriptor(path: Path) -> dict:
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}


def put(path: Path, value: object) -> None:
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    # These modules contain only stdlib imports/Path constants/definitions before their guarded main.
    binder = load('full06_pure_binding_definitions', HERE / 'bind-full06.py')
    observer = load('full06_pure_observation_definitions', HERE / 'observe-full06.py')
    assert not (HERE / 'bound-01').exists() and not binder.FULL06.exists()
    for name, expected in binder.PINS.items():
        assert sha(binder.ORIGINAL / name) == expected
    for name, expected in binder.SCRIPTS.items():
        assert sha(binder.ORIGINAL / 'support-sources' / name) == expected
    old_plan = binder.read(binder.ORIGINAL / 'launch-plan.json')
    preview = HERE / 'preview'
    preview.mkdir()
    (preview / 'support-sources').mkdir()
    shutil.copyfile(binder.ORIGINAL / 'full-launch.py', preview / 'full-launch.py')
    for name in binder.SCRIPTS:
        shutil.copyfile(binder.ORIGINAL / 'support-sources' / name, preview / 'support-sources' / name)
    assert sha(preview / 'full-launch.py') == binder.PINS['full-launch.py']
    plan = deepcopy(old_plan)
    plan.update(full_output=str(binder.FULL06), label='org.ariadna.e47.paretoqualification06',
        stage=str(HERE / 'bound-01/support-stage-01'), commands_directory=str(HERE / 'bound-01/commands'),
        requester=None, requester_observation=None, remote_observation=None,
        future_authority=dict.fromkeys(old_plan['future_authority']),
        preparation_status='SOURCE_ONLY_PENDING_ACTUAL_ROOT_BINDING',
        checkout_freeze='Root holds actual HEAD/index/all mapped bytes/claims/support through successful Full06 audit and retainer last-frozen check.',
        historical_failed_full05_template=binder.descriptor(binder.ORIGINAL / 'launch-plan.json'),
        pending_template=binder.descriptor(binder.ORIGINAL / 'launch-plan.json'))
    for name, expected in binder.SCRIPTS.items():
        plan['support_operands'][name] = {'path': str(HERE / 'bound-01/support-sources' / name), 'sha256': expected}
    put(preview / 'launch-plan.pending.json', plan)
    spec = binder.pending_spec(HERE / 'bound-01/commands')
    put(preview / 'retention-spec.pending.json', spec)
    assert spec['full'] == str(binder.FULL06)
    assert str(binder.FULL06) in spec['dedicated_owner_intent']
    assert spec['artifacts'][17:102] == binder.read(binder.HISTORICAL_SPEC)['artifacts'][17:]
    assert len(spec['artifacts']) == 109
    assert plan['requester'] is None and not any(plan['future_authority'].values())
    observations = BASE / 'ci-shard-integration-actual-01/full05-observations-01'
    tests = []
    operands = []
    for number, expected_percent, expected_f, expected_e in (('0304', 47, 0, 0), ('0305', 51, 8, 72)):
        path = observations / f'observation-{number}.json'
        resources = observations / f'resources-{number}.json'
        record = json.loads(path.read_bytes())
        sample = json.loads(resources.read_bytes())
        result = observer.summary(record, sample)
        assert result['last_reported_percent'] == expected_percent
        assert result['pytest_marker_counts']['F'] == expected_f
        assert result['pytest_marker_counts']['E'] == expected_e
        assert result['failure_error_markers'] == expected_f + expected_e
        assert result['admission_or_pass_issued'] is False
        tests.append({'saved_observation': number, 'result': result})
        operands.extend([descriptor(path), descriptor(resources)])
    terminal_path = observations / 'observation-0469.json'
    terminal_resources = observations / 'resources-0469.json'
    terminal = json.loads(terminal_path.read_bytes())
    empty_resources = json.loads(terminal_resources.read_bytes())
    assert empty_resources['raw_samples'] == []
    result = observer.summary(terminal, empty_resources)
    assert result['resource_samples'] == 0 and result['raw_ps'] is None
    assert result['resources_pid_ppid_etime_cpu_percent_rss_stat_comm'] == []
    assert result['admission_or_pass_issued'] is False
    tests.append({'saved_observation': '0469_actual_empty_resource_samples_no_IndexError', 'result': result})
    operands.extend([descriptor(terminal_path), descriptor(terminal_resources)])
    manufactured = {'raw_samples': [{'argv': ['/bin/ps', '-p', '12345'], 'returncode': 1,
        'stdout_hex': '', 'stderr_hex': ''}], 'explicitly_manufactured_parser_control': True}
    result = observer.summary(terminal, manufactured)
    assert result['empty_ps_stdout'] is True and result['raw_ps']['returncode'] == 1
    assert result['raw_ps']['stdout_hex'] == '' and result['admission_or_pass_issued'] is False
    tests.append({'explicitly_manufactured_control': 'empty_ps_return1_preserved_without_IndexError_or_pass', 'result': result})
    log_path = binder.FULL05 / 'make.stdout'
    full_log = observer.pytest_markers(log_path.read_bytes())
    assert full_log['pytest_marker_counts']['F'] == 8 and full_log['pytest_marker_counts']['E'] == 72
    assert full_log['failure_error_markers'] == 80
    assert full_log['pytest_marker_counts']['.'] == 12801 and full_log['pytest_marker_counts']['s'] == 53
    assert observer.pytest_markers(b'FAILED test_FEEE\nError: FEE\n')['failure_error_markers'] == 0
    tests.append({'saved_complete_failed_Full05_log': full_log})
    operands.append(descriptor(log_path))
    observer_tree = ast.parse((HERE / 'observe-full06.py').read_bytes())
    assert not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        and node.func.attr in ('kill', 'terminate', 'send_signal') for node in ast.walk(observer_tree))
    for source in (HERE / 'bind-full06.py', HERE / 'observe-full06.py', HERE / 'read-full06-progress.py'):
        ast.parse(source.read_bytes())
    for old_name, new_name in (('observe-full05.py', 'observe-full06.py'), ('read-full05-progress.py', 'read-full06-progress.py')):
        old = BASE / 'ci-shard-integration-actual-01' / old_name
        new = HERE / new_name
        (HERE / (new_name + '.diff')).write_text(''.join(difflib.unified_diff(old.read_text().splitlines(keepends=True),
            new.read_text().splitlines(keepends=True), fromfile=str(old), tofile=str(new))))
    put(HERE / 'static-controls-result.json', {'schema': 'ariadna-full06-source-saved-data-controls-v1',
        'actual_utc': datetime.datetime.now(datetime.UTC).isoformat(), 'passed': True,
        'launcher_and_three_support_scripts_byte_identical_full05': True,
        'original0465_PINNED_INPUTS_parent_cold_proofs_grants_unchanged': True,
        'future_requester_and_authority_null': True,
        'exact_old85_supplemental_history_rows_unchanged': True,
        'controls': tests, 'saved_operand_pins': operands,
        'binder_main_monitor_main_full_api_workload_native_claims_not_executed': True,
        'no_full06_directory_or_intent_created': True})
    print(json.dumps({'passed': True, 'saved_0305_F': 8, 'saved_0305_E': 72,
        'saved_0469_empty_samples_handled': True, 'fresh_argv_empty_ps_control_preserved': True,
        'launcher_scripts_changed': False, 'binder_or_monitor_main_executed': False}, sort_keys=True))


if __name__ == '__main__':
    main()

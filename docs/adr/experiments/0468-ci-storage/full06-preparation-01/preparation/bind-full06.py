"""Bind fresh Full06 support immediately before root freeze; never launch work."""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
REPO = Path('/Users/agrudin/dev/my/ariadna')
ORIGINAL = BASE / 'full05-support-preparation-01/bound-01'
FULL05 = BASE / 'numerical-ci-qualification-20261231-05'
# Historical campaign-generation prefix; actual timestamps are generated at run time.
FULL06 = BASE / 'numerical-ci-qualification-20261231-06'
WORKFLOW = '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae'
OUTPUT = 'docs/adr/experiments/0467-qualification'
QUALIFICATION = 'docs/adr/experiments/0467-base-qualification.json'
CURRENT_QUALIFICATION = 'docs/adr/experiments/0467-qualification.json'
PINS = {
    'launch-plan.json': '5da3b52c71e223beeabb568b3186ff85541d0542f09c0e9cef7e5952e7b19077',
    'full-launch.py': '68ceb3771707fc946a1e743ed439944a9395dd34144f82e892f4600cd301be47',
    'retention-spec.pending.json': '865d24d27521ad43b1017a6116aa3cb0d2b36322b3f81951fb23f67fa006c4fb',
}
SCRIPTS = {
    'retain-e47.py': 'af36ebbca9e560bb873bed982ffcea9b15f07537c6cd2e9a45a205c8b03f20b0',
    'validate-full-for-retention-v3.py': '47b1477a38117c120f59ebfe1a1df1180d91e2e7a2fd62e3f4a0fefef99a7f3b',
    'prepare-retention-config.py': '17cb15d8999d1d8a37e71efc895d516cfc7f388d14c4b572b3d12ab40b5fcca7',
}
HISTORICAL_SPEC = BASE / 'full05-retention-evidence-preparation-01/retention-spec.current-evidence.json'
HISTORICAL_SPEC_SHA = '03f84ffae4583c2b45b3af918f4bb5c734f106b328e695b67d4df45d3f34c9f2'
FAILED_PINS = {
    'result.json': '532ef768fa9a882e1214beb0619b00d62758b522037d1299f71273a51954ce8e',
    'owner-completion.json': '255b8b2d1d932033dc896254bd045a969337553f39c879bd9f31e0e9fdf2a8c5',
    'native-owner-terminal.json': '3f49b3e5baf0fcb03b98eb650d6e83ece0ecbee952994e7826ae7584e2377356',
}


def require(value: object, message: str) -> None:
    if not value:
        raise ValueError(message)


def sha(path: Path) -> str:
    require(path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)), 'Unsafe source: ' + str(path))
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def descriptor(path: Path) -> dict[str, str]:
    return {'path': str(path), 'sha256': sha(path)}


def verify(item: dict[str, str]) -> Path:
    path = Path(item['path'])
    require(path.is_absolute() and sha(path) == item['sha256'], 'Pinned source changed: ' + str(path))
    return path


def read(path: Path):
    return json.loads(path.read_bytes())


def write(path: Path, payload: bytes) -> None:
    with path.open('xb') as stream:
        stream.write(payload)


def put(path: Path, value: object) -> None:
    write(path, (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii'))


def rebind_spec(value, commands: Path):
    if isinstance(value, dict):
        return {key: rebind_spec(item, commands) for key, item in value.items()}
    if isinstance(value, list):
        return [rebind_spec(item, commands) for item in value]
    if isinstance(value, str):
        return value.replace(str(FULL05), str(FULL06)).replace(str(ORIGINAL / 'commands'), str(commands))
    return value


def pending_spec(commands: Path) -> dict:
    original = read(ORIGINAL / 'retention-spec.pending.json')
    history = read(HISTORICAL_SPEC)
    require(len(original['artifacts']) == 17 and history['artifacts'][:17] == original['artifacts'], 'Original evidence prefix changed')
    result = rebind_spec(original, commands)
    # Additional85 actual historical rows stay byte-identical, including labelled Full05 startup receipts.
    result['artifacts'].extend(deepcopy(history['artifacts'][17:]))
    result['artifacts'].extend({'group': 'failure', 'label': 'failed-full05-' + name,
        'source': str(FULL05 / name)} for name in FAILED_PINS)
    result['artifacts'].extend([
        {'group': 'focused', 'label': 'storage-copy-focused26', 'source': str(BASE / 'full05-fixture-cow-fix-preparation-01/focused-01.process.json')},
        {'group': 'focused', 'label': 'storage-copy-ruff', 'source': str(BASE / 'full05-fixture-cow-fix-preparation-01/ruff-01.process.json')},
        {'group': 'runtime', 'label': 'storage-copy-actual-apfs', 'source': str(BASE / 'full05-fixture-cow-fix-preparation-01/actual-copy-probe-01/report.json')},
        {'group': 'runtime', 'label': 'storage-copy-source-review', 'source': str(BASE / 'full05-fixture-cow-fix-independent-review-01/report.json')},
    ])
    require(len({(row['group'], row['label']) for row in result['artifacts']}) == len(result['artifacts']), 'Repeated artifact label')
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workflow-sha256', required=True)
    parser.add_argument('--requester-pid', type=int, required=True)
    parser.add_argument('--output', type=Path, default=HERE / 'bound-01')
    args = parser.parse_args()
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize and sys.version_info[:3] == (3, 12, 14), 'Run pinned CPython3.12.14 -IB without optimization')
    require(args.workflow_sha256 == WORKFLOW and sha(REPO / '.github/workflows/ci.yml') == WORKFLOW, 'Exact final workflow required')
    require(args.requester_pid > 0, 'Actual requester PID required immediately before root freeze')
    out = args.output.absolute()
    require(out.parent == HERE and re.fullmatch(r'bound-[0-9]{2}', out.name) is not None, 'Fresh bound-NN child required')
    require(not out.exists() and not FULL06.exists(), 'Preserve every existing attempt')
    require(all(not (REPO / name).exists() for name in (OUTPUT, QUALIFICATION, CURRENT_QUALIFICATION)), 'Preserve canonical qualification outputs')
    for name, expected in PINS.items():
        require(sha(ORIGINAL / name) == expected, 'Original Full05 support changed: ' + name)
    require(sha(HISTORICAL_SPEC) == HISTORICAL_SPEC_SHA, 'Historical evidence spec changed')
    for name, expected in FAILED_PINS.items():
        require(sha(FULL05 / name) == expected, 'Failed Full05 terminal evidence changed')
    failed = read(FULL05 / 'result.json')
    require(failed['success'] is False and failed['exit_code'] == 2 and failed['raw_wait_status'] == 512, 'Full05 is failed history, never success authority')
    original_plan = read(ORIGINAL / 'launch-plan.json')
    require(original_plan['source_count'] == 184 and original_plan['source_sha256'] == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de', 'Exact source184 required')
    for item in original_plan['support_operands'].values():
        verify(item)
    for key in ('controller', 'native_binary', 'evidence', 'component_proof', 'bound_delivery'):
        verify(original_plan[key])
    require(original_plan['controller']['sha256'] == '960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc', 'Unreviewed owner controller')
    controller = verify(original_plan['controller'])
    spec = importlib.util.spec_from_file_location('full06_identity_only', controller)
    require(spec is not None and spec.loader is not None, 'Controller cannot load')
    assert spec is not None and spec.loader is not None
    lifecycle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lifecycle)
    lifecycle.configure_installation(original_plan['installation'])
    requester = lifecycle.identity(args.requester_pid)
    require(len(lifecycle.sources()) == 184 and lifecycle.digest(lifecycle.sources()) == original_plan['source_sha256'], 'Source184 differs')
    script_sources = {}
    for name, expected in SCRIPTS.items():
        source = verify(original_plan['support_operands'][name])
        require(sha(source) == expected, 'Unexpected Full05 support script')
        script_sources[name] = source
    plan = deepcopy(original_plan)
    plan.update(full_output=str(FULL06), label='org.ariadna.e47.paretoqualification06',
        stage=str(out / 'support-stage-01'), commands_directory=str(out / 'commands'),
        requester=requester, requester_observation=None, remote_observation=None,
        future_authority=dict.fromkeys(original_plan['future_authority']),
        preparation_status='Fresh Full06 binding; no intent/freeze/workload/Q/success observation exists.',
        checkout_freeze='Root holds actual HEAD/index/all mapped bytes/claims/support through successful Full06 audit and retainer last-frozen check.',
        historical_failed_full05_template=descriptor(ORIGINAL / 'launch-plan.json'),
        pending_template=descriptor(ORIGINAL / 'launch-plan.json'),
        fresh_output_absent_at_preparation=True, no_actual_intent_created=True)
    selected_spec = pending_spec(out / 'commands')
    # Every validation above precedes the first output write. Only this fresh external tree is created.
    out.mkdir()
    support = out / 'support-sources'
    support.mkdir()
    for name, source in script_sources.items():
        shutil.copyfile(source, support / name)
        plan['support_operands'][name] = descriptor(support / name)
    shutil.copyfile(ORIGINAL / 'full-launch.py', out / 'full-launch.py')
    put(out / 'requester-observation.json', {'time_ns': time.time_ns(), 'identity': requester,
        'controller': original_plan['controller'], 'method': 'maintained identity(pid); freeze reobserves exact current birth; no launch'})
    plan['requester_observation'] = {'record': descriptor(out / 'requester-observation.json')}
    put(out / 'launch-plan.json', plan)
    put(out / 'retention-spec.pending.json', selected_spec)
    put(out / 'binding.json', {'schema': 'ariadna-full06-external-support-binding-v1',
        'status': 'PREPARED_NOT_FROZEN_NOT_LAUNCHED', 'actual_time_ns': time.time_ns(),
        'historical_generation_path_not_actual_launch_date': str(FULL06),
        'original_plan': descriptor(ORIGINAL / 'launch-plan.json'),
        'launcher_byte_identical_full05': descriptor(out / 'full-launch.py'),
        'support_scripts_byte_identical_full05': {name: descriptor(support / name) for name in SCRIPTS},
        'full_output': str(FULL06), 'requester': requester,
        'original0465_scoped_inputs_grants_cold_native_proofs_unchanged': True,
        'native_evidence': 'Only genuine Full06 Make fixed/dynamic packages in its own same pytest generation may qualify.',
        'future_actual_authority': dict.fromkeys(original_plan['future_authority']),
        'canonical_targets': [OUTPUT, QUALIFICATION, CURRENT_QUALIFICATION],
        'no_full_intent_freeze_workload_claim_canonical_write': True})
    members = [dict(descriptor(path), bytes=path.stat().st_size, relative_path=str(path.relative_to(out)))
        for path in sorted(out.rglob('*')) if path.is_file()]
    put(out / 'members.json', {'schema': 'ariadna-full06-support-members-v1', 'files': members})
    print(json.dumps({'plan': descriptor(out / 'launch-plan.json'), 'members': descriptor(out / 'members.json'),
        'full_output_created': FULL06.exists(), 'intent_or_workload_created': False}, sort_keys=True))


if __name__ == '__main__':
    main()

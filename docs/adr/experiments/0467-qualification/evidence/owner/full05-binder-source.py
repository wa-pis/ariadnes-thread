"""Bind fresh external Full05 support; never freeze, launch or write the checkout."""

from __future__ import annotations

import argparse
import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
from typing import Any

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
REPO = Path('/Users/agrudin/dev/my/ariadna')
ORIGINAL = BASE / 'qualification-full-launch-actual-04'
FULL04 = BASE / 'numerical-ci-qualification-20261230-04'
FULL05 = BASE / 'numerical-ci-qualification-20261231-05'
OLD_WORKFLOW = 'bbb60fe364c3eb4f53efe36038c15e56accb1837f37578df2eb54ce604c3bd60'
OLD_OUTPUT = 'docs/adr/experiments/0465-qualification'
NEW_OUTPUT = 'docs/adr/experiments/0467-qualification'
OLD_Q = 'docs/adr/experiments/0465-qualification.json'
NEW_Q = 'docs/adr/experiments/0467-base-qualification.json'
ORIGINAL_PINS = {
    'launch-plan.json': 'cd92c4e969705bce9676c5a5e3e1918592c9495cda8dc0fedb6b329cab226833',
    'full-launch.py': '357e66e84c5163285f85c4d648d536bb63ce85c8b4932b42621120949955df3a',
    'retention-spec.pending.json': 'aa672bee4cce363451ebdb1ecb0d9c15fb12586f0bfaf5378185bde506cb283d',
}
CHANGED_SCRIPTS = {
    'retain-e47.py': 'f26a8eebc55970af302a2fa00912e9ca4be3f310ca27e2bcbeeb63e634f9ee24',
    'validate-full-for-retention-v3.py': '72c767a37f577eae864aad1f9e3c501bf52b9f54f0e90ebf3110a861a4f86cea',
    'prepare-retention-config.py': 'a4f88059385f87f3c52970409e20c80485bf65262d58d56265a78f523328acbd',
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


def read(path: Path) -> Any:
    return json.loads(path.read_bytes())


def write(path: Path, payload: bytes) -> None:
    with path.open('xb') as stream:
        stream.write(payload)


def put(path: Path, value: object) -> None:
    write(path, (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii'))


def rewritten(text: str, workflow: str, with_workflow: bool) -> str:
    require(text.count(OLD_WORKFLOW) == (1 if with_workflow else 0), 'Unexpected workflow replacement count')
    require(text.count(OLD_OUTPUT) == 2 and text.count(OLD_Q) == 1, 'Unexpected output replacement count')
    return text.replace(OLD_Q, NEW_Q).replace(OLD_OUTPUT, NEW_OUTPUT).replace(OLD_WORKFLOW, workflow)


class LiteralRebinding(ast.NodeTransformer):
    """The only permitted Python changes are these existing string literals."""

    def __init__(self, workflow: str) -> None:
        self.workflow = workflow

    def visit_Constant(self, node: ast.Constant) -> ast.Constant:
        if isinstance(node.value, str):
            value = node.value.replace(OLD_Q, NEW_Q).replace(OLD_OUTPUT, NEW_OUTPUT).replace(OLD_WORKFLOW, self.workflow)
            return ast.copy_location(ast.Constant(value=value, kind=node.kind), node)
        return node


def verify_python_rebinding(before: str, after: str, workflow: str, *, launcher: bool = False) -> None:
    expected = LiteralRebinding(workflow).visit(ast.parse(before))
    if launcher:
        assignment = next(node for node in expected.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "RECORDER" for target in node.targets))
        assignment.value = ast.parse("Path(" + repr(str(BASE / "hosted-ci-status-20261230-01/record-command.py")) + ")", mode="eval").body
    require(ast.dump(expected, include_attributes=False) == ast.dump(ast.parse(after), include_attributes=False), 'Python change beyond allowed literal rebinding')


def rebind_spec(value: Any, commands: Path) -> Any:
    if isinstance(value, dict):
        return {key: rebind_spec(item, commands) for key, item in value.items()}
    if isinstance(value, list):
        return [rebind_spec(item, commands) for item in value]
    if isinstance(value, str):
        old_commands = str(BASE / 'qualification-full-launch-preparation-02/commands')
        return value.replace(str(FULL04), str(FULL05)).replace(old_commands, str(commands))
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workflow-sha256', required=True)
    parser.add_argument('--requester-pid', type=int, required=True)
    parser.add_argument('--output', type=Path, default=HERE / 'bound-01')
    args = parser.parse_args()
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize and sys.version_info[:3] == (3, 12, 14), 'Run with pinned CPython3.12.14 -IB, without optimization')
    workflow = args.workflow_sha256
    require(re.fullmatch(r'[0-9a-f]{64}', workflow) is not None and workflow != OLD_WORKFLOW, 'Final new workflow SHA required')
    require(args.requester_pid > 0, 'Actual requester PID required')
    out = args.output.absolute()
    require(out.parent == HERE and re.fullmatch(r'bound-[0-9]{2}', out.name) is not None, 'Output must be a fresh bound-NN child of this external preparation')
    require(not out.exists() and not FULL05.exists(), 'Preserve existing attempt/full output')
    require(not (REPO / NEW_OUTPUT).exists() and not (REPO / NEW_Q).exists(), 'Preserve existing canonical qualification outputs')
    require(sha(REPO / '.github/workflows/ci.yml') == workflow, 'Current workflow differs from final selected SHA')
    for name, expected in ORIGINAL_PINS.items():
        require(sha(ORIGINAL / name) == expected, 'Original Full04 support changed: ' + name)
    original_plan = read(ORIGINAL / 'launch-plan.json')
    require(original_plan['source_count'] == 184 and original_plan['source_sha256'] == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de', 'Original source binding differs')
    for item in original_plan['support_operands'].values():
        verify(item)
    for key in ('controller', 'native_binary', 'evidence', 'component_proof', 'bound_delivery'):
        verify(original_plan[key])
    controller = verify(original_plan['controller'])
    require(original_plan['controller']['sha256'] == '960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc', 'Unreviewed controller')
    spec = importlib.util.spec_from_file_location('full05_identity_only', controller)
    require(spec is not None and spec.loader is not None, 'Controller cannot load')
    assert spec is not None and spec.loader is not None
    lifecycle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lifecycle)
    lifecycle.configure_installation(original_plan['installation'])
    requester = lifecycle.identity(args.requester_pid)
    require(len(lifecycle.sources()) == 184 and lifecycle.digest(lifecycle.sources()) == original_plan['source_sha256'], 'Source184 differs')
    scripts: dict[str, bytes] = {}
    original_scripts: dict[str, dict[str, str]] = {}
    for name, expected in CHANGED_SCRIPTS.items():
        source = verify(original_plan['support_operands'][name])
        require(sha(source) == expected, 'Unexpected original script pin')
        before = source.read_text()
        after = rewritten(before, workflow, True)
        verify_python_rebinding(before, after, workflow)
        scripts[name] = after.encode()
        original_scripts[name] = descriptor(source)
    launcher_before = (ORIGINAL / 'full-launch.py').read_text()
    launcher_after = rewritten(launcher_before, workflow, False)
    old_recorder = 'RECORDER = HERE.parent / "hosted-ci-status-20261230-01/record-command.py"'
    require(launcher_after.count(old_recorder) == 1, "Original recorder assignment differs")
    launcher_after = launcher_after.replace(old_recorder, "RECORDER = Path(" + repr(str(BASE / "hosted-ci-status-20261230-01/record-command.py")) + ")")
    verify_python_rebinding(launcher_before, launcher_after, workflow, launcher=True)
    original_spec = read(ORIGINAL / 'retention-spec.pending.json')
    commands = out / 'commands'
    pending_spec = rebind_spec(original_spec, commands)
    plan = deepcopy(original_plan)
    plan.update({
        'full_output': str(FULL05), 'label': 'org.ariadna.e47.paretoqualification05',
        'stage': str(out / 'support-stage-01'), 'commands_directory': str(commands),
        'workflow_sha256': workflow, 'requester': requester,
        'remote_observation': None, 'requester_observation': None,
        'future_authority': dict.fromkeys(original_plan['future_authority']),
        'preparation_status': 'Fresh external Full05 binding only; no intent, freeze, workload, Q or remote observation created.',
        'checkout_freeze': 'Root finishes the reviewed auxiliary changes/local commit x and actual requester/runtime/remote preflight, then holds HEAD/index/all mapped bytes/claims/support through successful Full05 final frozen audit and retainer last-freeze gate.',
        'historical_full04_template': descriptor(ORIGINAL / 'launch-plan.json'),
        'pending_template': descriptor(ORIGINAL / 'launch-plan.json'),
        'fresh_output_absent_at_preparation': True, 'no_actual_intent_created': True,
    })
    # All checks above precede the first output write. No checkout writes occur.
    out.mkdir()
    support = out / 'support-sources'
    support.mkdir()
    for name, payload in scripts.items():
        write(support / name, payload)
        plan['support_operands'][name] = descriptor(support / name)
    put(out / 'requester-observation.json', {'time_ns': time.time_ns(), 'identity': requester, 'controller': original_plan['controller'], 'method': 'maintained identity(pid); no signal/launch'})
    plan['requester_observation'] = {'record': descriptor(out / 'requester-observation.json')}
    write(out / 'full-launch.py', launcher_after.encode())
    put(out / 'launch-plan.json', plan)
    put(out / 'retention-spec.pending.json', pending_spec)
    binding = {
        'schema': 'ariadna-full05-external-support-binding-v1',
        'status': 'PREPARED_NOT_FROZEN_NOT_LAUNCHED',
        'workflow_sha256': workflow, 'requester': requester,
        'original_scripts': original_scripts,
        'original_plan': descriptor(ORIGINAL / 'launch-plan.json'),
        'original_pending_spec': descriptor(ORIGINAL / 'retention-spec.pending.json'),
        'launcher_ast_change': 'Two output string literals and explicit original absolute recorder path only; command/gates/control flow preserved.',
        'scripts_ast_change': 'Workflow SHA and two qualification output string literals only.',
        'unchanged_operands': {name: item for name, item in original_plan['support_operands'].items() if name not in CHANGED_SCRIPTS},
        'historical_inputs_unchanged': ['PINNED_INPUTS', 'source_review', 'inventory', 'bound/materialization', 'original0465/scoped parent/static/cold evidence', 'standing/latest grants', 'lifecycle/native executable proofs'],
        'native_evidence': 'Full05 fixed/dynamic fixtures must come from its own genuine full Make and same pytest generation. No historical fixture substitution.',
        'full_output': str(FULL05), 'stage_absent': not Path(plan['stage']).exists(),
        'canonical_targets_absent': not (REPO / NEW_OUTPUT).exists() and not (REPO / NEW_Q).exists(),
        'pending': ['actual local source commit/freeze', 'actual remote ancestry', 'full raw0/before==after', 'cleanup/power/validator', 'final config/retainer/Q', 'publication/exact-head CI/scientific preflight'],
        'commands': {
            name: [original_plan['python'], '-IB', str(out / 'full-launch.py'), name]
            for name in ('prepare', 'freeze', 'cold', 'launch', 'audit')
        },
        'config_command_template': [original_plan['python'], '-IB', str(FULL05 / 'prepare-retention-config.py'), str(out / 'retention-spec.pending.json'), '<FRESH_FINAL_CONFIG>', '--final', '--root-frozen-verdict-confirmed'],
        'retainer_command_template': [original_plan['python'], '-IB', str(FULL05 / 'retain-e47.py'), '<ACTUAL_FINAL_CONFIG>'],
        'scope': 'External support binding only; no full/intent/Make/native/claims/canonical changes.',
    }
    put(out / 'binding.json', binding)
    members = [dict(descriptor(path), bytes=path.stat().st_size, relative_path=str(path.relative_to(out))) for path in sorted(out.rglob('*')) if path.is_file()]
    put(out / 'members.json', {'schema': 'ariadna-full05-support-members-v1', 'files': members})
    print(json.dumps({'binding': descriptor(out / 'binding.json'), 'plan': descriptor(out / 'launch-plan.json'), 'members': descriptor(out / 'members.json'), 'full_output_created': FULL05.exists(), 'intent_or_workload_created': False}, sort_keys=True))


if __name__ == '__main__':
    main()

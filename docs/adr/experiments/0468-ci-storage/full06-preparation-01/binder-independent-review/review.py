"""Independent AST/byte-only Full06 binder source review; execute no binder code."""
import ast
import hashlib
import json
from pathlib import Path
import time

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
AUTHOR = BASE / 'full06-support-preparation-01/bind-full06.py'
ORIGINAL = BASE / 'full05-support-preparation-01/bound-01'
REPO = Path('/Users/agrudin/dev/my/ariadna')


def sha(path):
    assert path.is_file() and not any(p.is_symlink() for p in (path, *path.parents))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    checks = []
    def check(value, label):
        assert value, label
        checks.append(label)
    check(sha(AUTHOR) == '1fe9b90bca0a20d330a87b325e01c4137c2f83f7759e08a711d3d08c23a7847e', 'exact requested binder bytes')
    tree = ast.parse(AUTHOR.read_bytes())
    constants = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    values = {name: ast.literal_eval(constants[name]) for name in ('PINS', 'SCRIPTS', 'FAILED_PINS', 'HISTORICAL_SPEC_SHA', 'WORKFLOW')}
    pins = []
    for name, digest in values['PINS'].items():
        check(sha(ORIGINAL / name) == digest, 'actual Full05 template pin: ' + name)
        pins.append({'path': str(ORIGINAL / name), 'sha256': digest})
    plan = json.loads((ORIGINAL / 'launch-plan.json').read_bytes())
    check(values['PINS']['full-launch.py'] == '68ceb3771707fc946a1e743ed439944a9395dd34144f82e892f4600cd301be47', 'exact reviewed launcher selected without rewriting')
    check(plan['source_count'] == 184 and plan['source_sha256'] == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de', 'exact source184 lineage')
    for name, item in plan['support_operands'].items():
        check(sha(Path(item['path'])) == item['sha256'], 'actual support pin: ' + name)
        if name in values['SCRIPTS']:
            check(item['sha256'] == values['SCRIPTS'][name], 'exact byte-copy script: ' + name)
    for key in ('controller', 'native_binary', 'evidence', 'component_proof', 'bound_delivery'):
        check(sha(Path(plan[key]['path'])) == plan[key]['sha256'], 'actual unchanged lineage operand: ' + key)
    sources = json.loads(Path(plan['support_operands']['expected-sources.json']['path']).read_bytes())
    check(len(sources) == 184 and all(sha(REPO / name) == digest for name, digest in sources.items()), 'fresh read-only source184 equality; no project imports')
    check(plan['workflow_sha256'] == values['WORKFLOW'] == sha(REPO / '.github/workflows/ci.yml'), 'workflow inherited exactly and checked before binding')
    full05 = BASE / 'numerical-ci-qualification-20261231-05'
    for name, digest in values['FAILED_PINS'].items():
        check(sha(full05 / name) == digest, 'actual immutable failed Full05: ' + name)
    failed = json.loads((full05 / 'result.json').read_bytes())
    check(failed['success'] is False and failed['exit_code'] == 2 and failed['raw_wait_status'] == 512, 'Full05 failed history remains failed')
    history_path = BASE / 'full05-retention-evidence-preparation-01/retention-spec.current-evidence.json'
    check(sha(history_path) == values['HISTORICAL_SPEC_SHA'], 'exact historical evidence spec')
    history = json.loads(history_path.read_bytes())
    original_spec = json.loads((ORIGINAL / 'retention-spec.pending.json').read_bytes())
    check(len(history['artifacts']) == 102 and len(original_spec['artifacts']) == 17 and history['artifacts'][:17] == original_spec['artifacts'], '17 operational rows separately rebound;85 historical rows retained')
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    old_tree = ast.parse((BASE / 'full05-support-preparation-01/bind-full05.py').read_bytes())
    old = {n.name: n for n in old_tree.body if isinstance(n, ast.FunctionDef)}
    for name in ('require', 'sha', 'descriptor', 'verify', 'write', 'put'):
        check(ast.dump(functions[name], include_attributes=False) == ast.dump(old[name], include_attributes=False), 'unchanged safe support function: ' + name)
    main_code = ast.unparse(functions['main'])
    for snippet in ("label='org.ariadna.e47.paretoqualification06'", 'full_output=str(FULL06)',
        "stage=str(out / 'support-stage-01')", "commands_directory=str(out / 'commands')",
        'requester=requester', 'requester_observation=None', 'remote_observation=None',
        "future_authority=dict.fromkeys(original_plan['future_authority'])", 'requester = lifecycle.identity(args.requester_pid)',
        "shutil.copyfile(ORIGINAL / 'full-launch.py', out / 'full-launch.py')", 'shutil.copyfile(source, support / name)',
        'not out.exists() and (not FULL06.exists())', "all((not (REPO / name).exists() for name in (OUTPUT, QUALIFICATION, CURRENT_QUALIFICATION)))",
        "failed['success'] is False", "sha(HISTORICAL_SPEC) == HISTORICAL_SPEC_SHA"):
        check(snippet in main_code, 'binder source gate: ' + snippet)
    lifecycle_calls = {n.func.attr for n in ast.walk(functions['main']) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == 'lifecycle'}
    check(lifecycle_calls == {'configure_installation', 'identity', 'sources', 'digest'}, 'binder calls identity/source checks only; no owner freeze/launch')
    check(main_code.index('selected_spec = pending_spec') < main_code.index('out.mkdir()'), 'all binding validation precedes first external output write')
    pending = ast.unparse(functions['pending_spec'])
    check("result['artifacts'].extend(deepcopy(history['artifacts'][17:]))" in pending and "'group': 'failure'" in pending, 'failed Full05 appended only as retained failure artifacts')
    launcher = (ORIGINAL / 'full-launch.py').read_text()
    for snippet in ('assert requester == PLAN["requester"]', 'observed = preflight(remote=True)',
        'assert observed["remote_is_integrated_in_local_head"]', '"--source-count"', '"--source-sha256"',
        'assert not FULL.exists()', 'assert terminal["termination_reason"] == 1 and terminal["termination_status"] == 0'):
        check(snippet in launcher, 'unchanged launcher actual freeze/audit gate: ' + snippet)
    report = {'schema': 'ariadna-full06-binder-independent-source-review-v1', 'time_ns': time.time_ns(),
        'passed': True, 'source_only': True, 'binder': {'path': str(AUTHOR), 'sha256': sha(AUTHOR)},
        'check_count': len(checks), 'checks': checks, 'template_pins': pins,
        'refusal_paths_present': ['wrong workflow/runtime/source184/support pin', 'existing bound attempt or Full06 output',
            'existing canonical qualification output', 'changed or nonfailed Full05 history',
            'stale requester identity or unintegrated remote at actual unchanged launcher freeze',
            'nonzero Full06 native terminal at actual unchanged launcher audit'],
        'limitations': ['Static source review only; refusal branches were inspected, not executed.',
            'First checker capture failed because its exact string expected a standalone terminal status assertion; actual reviewed launcher has the stronger reason==1 AND status==0 assertion. Original checker/raw retained; corrected check passes.',
            'No binder/freeze/native/project module was executed or imported; current PID/remote admission remains future actual work.',
            'Full05 support is reused byte-exact as a template; no failed Full05 result is promoted into Full06 success authority.'],
        'no_binder_freeze_native_or_canonical_write': True}
    with (OUT / 'report.json').open('x') as stream:
        json.dump(report, stream, sort_keys=True, indent=2); stream.write('\n')
    print(json.dumps({'passed': True, 'source_only': True, 'check_count': len(checks), 'report_sha256': sha(OUT / 'report.json')}, sort_keys=True))


if __name__ == '__main__':
    main()

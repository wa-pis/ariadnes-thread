"""Finite source/recorded-pure-controls review; never load the actual producer."""
import ast
import copy
import hashlib
import json
from pathlib import Path

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
R = Path('/Users/agrudin/dev/my/ariadna')
P = B / 'derived-full06-selection-q-producer-preparation-01'
OLD = B / 'derived-full05-selection-q-producer-preparation-01'
O = Path(__file__).parent
checks = []


def need(condition, message):
    if not condition:
        raise AssertionError(message)
    checks.append(message)


def sha(path):
    need(path.is_file() and not path.is_symlink(), 'regular input ' + str(path))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pin(path):
    return {'path': str(path), 'sha256': sha(path)}


def read(path):
    sha(path)
    return json.loads(path.read_text())


def unbind(text):
    return text.replace('Full06', 'Full05').replace('full06', 'full05').replace('FULL06', 'FULL05').replace('numerical-ci-qualification-20261231-06', 'numerical-ci-qualification-20261231-05').replace('4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5', 'ead40be25015c4ee70f950484dc680d7a3bb66413454488130148228b8366eb2')


source = P / 'produce-derived-selection.py'
old_source = OLD / source.name
need(sha(old_source) == 'b1cbf215ac017c58b0782cf497e440ff8a0e9339273f20dd636834b014aac7d1', 'original b1cb source pinned')
need(sha(source) == '718de4c3e999ea93ffe9ac90a255f78f3b9b13fbc10d5f6416b4b28a09895fe5', 'held718de source pinned')
text = source.read_text()
need(unbind(text) == old_source.read_text(), 'exact reversible labels/runroot/intent substitutions only')
old_ast, new_ast = ast.parse(old_source.read_text()), ast.parse(text)
old_nodes = {n.name: n for n in old_ast.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
new_nodes = {n.name: n for n in new_ast.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
need(set(old_nodes) == set(new_nodes), 'no functions/classes added or removed')
old_constants = {n.targets[0].id: n.value for n in old_ast.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
constants = {n.targets[0].id: n.value for n in new_ast.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
fresh = ast.literal_eval(constants['FRESH'])
need(fresh == ast.literal_eval(old_constants['FRESH']), 'all original0465/6f parent seed/plan/prefix/countersign pins exact')
need(ast.literal_eval(constants['SOURCE_SHA']) == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de', 'scientific184/a2db scope unchanged')
need(ast.literal_eval(constants['PARENT_HEAD']) == '6f523137e440defc64d8fa38eab77f4c5bedfa34', 'original published parent6f preserved')
scope = ast.literal_eval(constants['SCOPE'])
need(scope == 'unchanged184-full06-local-accepted-pareto-all7', 'truthful uniqueFull06 qualification-only scope')
labels = [call.args[0].value for call in ast.walk(new_nodes['produce']) if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == 'stable' and call.args and isinstance(call.args[0], ast.Constant)]
expected_labels = ['after-historical', 'after-inherited-receipt', 'after-original-parent-receipt', 'after-complete-scope', 'after-parent-owner', 'after-parent-check', 'after-seed-and-selection', 'after-final-receipt', 'after-genuine-preparation', 'before-candidate-write']
need(labels == expected_labels, 'allTEN custody checkpoint calls retained exactly')
controls_source = P / 'pure-controls.py'
need(sha(controls_source) == '9cd1f8b5ef9cb61762cf185711b6b159af972e924169c1b2f3b18cf8d6879e9d', 'held pure controls source pinned')
need(unbind(controls_source.read_text()) == (OLD / 'pure-controls.py').read_text(), 'all133 original pure controls unchanged exceptFull06 labels')
captures = {}
for prefix in ('pure-controls-01', 'ruff-01'):
    raw = read(P / (prefix + '.process.json'))
    need(raw['returncode'] == raw['raw_wait_status'] == 0, 'genuine raw0 ' + prefix)
    capture = {'process': pin(P / (prefix + '.process.json'))}
    for stream in ('stdout', 'stderr'):
        path = P / (prefix + '.' + stream)
        need(sha(path) == raw[stream + '_sha256'], 'raw stream bound ' + prefix + stream)
        capture[stream] = pin(path)
    need((P / (prefix + '.stderr')).read_bytes() == b'', 'empty stderr ' + prefix)
    captures[prefix] = capture
controls = read(P / 'pure-controls-01.stdout')
need(controls['passed'] is True and controls['checks_count'] == len(controls['checks']) == 133 and controls['producer'] == pin(source), 'actual133 control receipt binds exact718de source')
need(all(controls[key] == 0 for key in ('project_api_imports', 'real_data_modes_entered', 'qualification_seed_or_plan_outputs', 'native_or_science_workloads', 'canonical_writes', 'claims')), 'pure controls assert no real science/authority modes')
template = read(P / 'inputs.template.json')
need(sha(P / 'delivery.json') == '8398bb1d6579d8acd96bd0f0bf60913db874f591658b6c7299eb90e941828ae0', 'author final source delivery pinned')
members = read(P / 'members.json')
need(sha(P / 'members.json') == '3fa896b8f11df95bd8a3cb1d61609b74d0cd89f6aa3079be6f7fe115c3598abc', 'author final17 member catalog pinned')
need(len(members['members']) == 17, 'exact17 author source/control evidence members')
for value in members['members']:
    need(pin(Path(value['path'])) == {key: value[key] for key in ('path', 'sha256')}, 'author member bytes authenticate ' + value['path'])
need(sha(P / 'inputs.template.json') == '150e7641f61e63303e7f9f983f860d2ad3123ac594b764055ad3c00dfeb47430', 'held nullfuture template pin')
need(template['after_actual_result'] is False and template['output'] is None and template['producer_review'] == {'path': None, 'sha256': None} and template['document_review'] == {'path': None, 'sha256': None}, 'template cannot authorize future actual production')
need(template['fresh'] == fresh and template['producer'] == pin(source), 'template original fresh lineage/source exact')
historical = template['historical']
need(historical['full_root'] == str(B / 'numerical-ci-qualification-20261231-06') and historical['local_head'] is None and historical['qualification']['sha256'] is None, 'futureFull06 baseQ/localx actualhashes absent')
for key in ('retainer_capture', 'remote_capture'):
    need(all(value == {'path': None, 'sha256': None} for value in historical[key].values()), 'future raw authority null ' + key)
need(historical['retainer_configuration'] == {'path': None, 'sha256': None}, 'future retainer actual config null')
retainer = B / 'full06-support-preparation-01/bound-01/support-sources/retain-e47.py'
need(sha(retainer) == ast.literal_eval(constants['RETAINER_SHA']) == 'af36ebbca9e560bb873bed982ffcea9b15f07537c6cd2e9a45a205c8b03f20b0', 'actualFull06 bound retainer same reviewed implementation')
need(sha(R / '.github/workflows/ci.yml') == '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae', 'unchanged workflow425 byte pin')
need(sha(B / 'ci-portable-sharding-preparation-02/prospective-hosted-ci-gate.py') == '9d59aae4790137354bcd7348ab37ff8689634f54c6ac8b239bee71daa3d8877e', 'unchanged strict seven-job gate byte pin')
# Three manufactured in-memory checks execute only this isolated pure predicate.
# No producer module, project API, Git/native boundary, plan or Q is loaded.
fragment = ast.Module(body=[copy.deepcopy(new_nodes['need']), copy.deepcopy(new_nodes['fixed_generation'])], type_ignores=[])
namespace = {'Record': dict, 'FULL06': B / 'numerical-ci-qualification-20261231-06', 'REPO': R, 'BASE_Q': ast.literal_eval(constants['BASE_Q']), 'FRESH': fresh}
exec(compile(ast.fix_missing_locations(fragment), '<isolated-pure-generation-predicate>', 'exec'), namespace)
manufactured = {'historical': {'full_root': str(namespace['FULL06']), 'qualification': {'path': str(R / namespace['BASE_Q'])}, 'retainer': {'path': str(namespace['FULL06'] / 'retain-e47.py')}}, 'fresh': fresh, 'intended_qualification_relative': 'docs/adr/experiments/0467-qualification.json'}
need(namespace['fixed_generation'](manufactured) is None, 'isolated pureFull06 generation shape accepted without authority')
for suffix in ('numerical-ci-qualification-20261230-04', 'numerical-ci-qualification-20261231-05'):
    damaged = copy.deepcopy(manufactured)
    damaged['historical']['full_root'] = str(B / suffix)
    damaged['historical']['retainer']['path'] = str(B / suffix / 'retain-e47.py')
    try:
        namespace['fixed_generation'](damaged)
    except ValueError:
        checks.append('isolated pure prior-generation refusal ' + suffix)
    else:
        raise AssertionError('older Full result accepted')
unchanged = [name for name in old_nodes if ast.dump(old_nodes[name], include_attributes=False) == ast.dump(new_nodes[name], include_attributes=False)]
changed = [name for name in old_nodes if name not in unchanged]
report = {
    'schema': 'ariadna-e47-derived-selection-producer-review-v1', 'scope': scope,
    'reviewed': True, 'passed': True, 'source_only_independent_review': True,
    'future_actual_inputs_required': True, 'canonical_retention_authorized': False,
    'physical_execution_authorized': False, 'producer': pin(source),
    'old_reviewed_source': pin(old_source), 'source_diff': pin(P / 'source-vs-reviewed-full05.diff'),
    'pure_control_source': pin(controls_source), 'pure_controls': captures['pure-controls-01'],
    'controls_count': 133, 'ruff': captures['ruff-01'], 'template': pin(P / 'inputs.template.json'),
    'retainer_source': pin(retainer), 'workflow': pin(R / '.github/workflows/ci.yml'),
    'seven_job_gate': pin(B / 'ci-portable-sharding-preparation-02/prospective-hosted-ci-gate.py'),
    'AST_unchanged_functions_and_classes': unchanged, 'AST_changed_functions': changed,
    'AST_added_functions': [], 'all35_functions_semantically_identical_after_exact_rebinding': True,
    'maintained_API_call_changes': [], 'blocking_findings': [], 'custody_checkpoint_labels': labels,
    'producer_modes_executed_by_review': [], 'project_api_imports_by_review': 0,
    'native_or_science_dispatches_by_review': 0, 'canonical_writes_by_review': 0,
    'independent_source_checks': checks, 'independent_source_check_count': len(checks),
    'required_future_facts': ['Actual natural successfulFull06 result and genuine retained Full06 baseQ/native fixture generation, followed by maintained saved receipt admission.', 'Actual clean local checkpointx with exact baseQ Gitblob and Full06 frozen executable/test/config scope; fresh recorded remote ancestry, reviewed document-only additions.', 'All ten unchanged custody snapshots, original52807 parent prefix/state and64outer-owner bytes, five held claims, actual seed09af/all7plan2dd/counter482, and finalhash zeroarc preparation/admission.', 'Distinct actual candidate and independent saved-byte review, canonical retention, final clean publishedheady, actual seven-job same-head CI, preflight and native-owner admission before science.'],
    'limitations': ['No actual producer module/main, project/native APIs, Git/remote/CI, claims, scientific preparation or Q generation was executed by this reviewer.', 'Author pure controls import the candidate under a non-main module name, call manufactured/injected guard cases plus one harmless Python child, and record no real data/project/science modes. Their raw133 result is authenticated; not rerun here.', 'Only the isolated fixed_generation pure AST predicate was independently exercised on manufactured in-memory metadata; this creates no Q/seed/plan/authority.', 'Original Full05 is failed. Rebinding only selects the actual runningFull06 generation; no result success or future receipt is assumed.', 'Outer-owner extra-byte custody remains a mandatory future actual independent candidate-audit duty, exactly as in the reviewedb1cb contract.']
}
(O / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({'passed': True, 'source_only': True, 'checks': len(checks), 'report': pin(O / 'report.json')}))

"""Prepare one external ids-only test patch; static AST validation only."""
import ast
import copy
import difflib
import hashlib
import json
from pathlib import Path
import re

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
O = B / 'ci759-short-oem-parameter-ids-prospective-01'
R = Path('/Users/agrudin/dev/my/ariadna')
RELATIVE = 'tests/test_r1_oem_reader.py'
SOURCE_SHA = '1e6df59fe6f72a8ee101a30a69b3563828e2d0ce376b9aaef6f173b495e2c836'
BRANCH = '0d3188bf856f3417eab2eda3fd959ca38db1fc0c'
IDS = ['empty', 'missing-final-lf', 'truncated-prefix', 'extra-meta-start',
       'non-ascii', 'over-file-limit', 'overlong-originator']

def pin(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def write(name: str, value: object) -> None:
    with (O / name).open('x') as output:
        json.dump(value, output, indent=2, sort_keys=True)
        output.write('\n')

def target(tree: ast.Module) -> ast.Call:
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name == 'test_file_limits_and_truncation']
    assert len(nodes) == 1 and len(nodes[0].decorator_list) == 1
    call = nodes[0].decorator_list[0]
    assert isinstance(call, ast.Call) and ast.unparse(call.func) == 'pytest.mark.parametrize'
    assert len(call.args) == 2 and isinstance(call.args[0], ast.Constant)
    assert call.args[0].value == 'payload' and isinstance(call.args[1], ast.List)
    assert len(call.args[1].elts) == 7
    return call

branch_process = json.loads((O / 'branch-exact-file-01.process.json').read_bytes())
branch_stderr = (O / 'branch-exact-file-01.stderr').read_text()
assert branch_process['returncode'] == 128 and branch_process['raw_wait_status'] == 32768
assert "path 'tests/test_r1_oem_reader.py' exists on disk, but not in '" + BRANCH + "'" in branch_stderr
source = R / RELATIVE
assert pin(source)['sha256'] == SOURCE_SHA
before = source.read_text()
before_tree = ast.parse(before)
before_call = target(before_tree)
assert before_call.keywords == []
old_call = ast.get_source_segment(before, before_call)
assert old_call is not None and old_call.endswith(')') and before.count(old_call) == 1
new_call = old_call[:-1] + ', ids=[\n        "empty", "missing-final-lf", "truncated-prefix", "extra-meta-start",\n        "non-ascii", "over-file-limit", "overlong-originator"])'
after = before.replace(old_call, new_call, 1)
after_tree = ast.parse(after)
after_call = target(after_tree)
assert len(after_call.keywords) == 1 and after_call.keywords[0].arg == 'ids'
assert ast.literal_eval(after_call.keywords[0].value) == IDS
assert len(set(IDS)) == 7 and all(re.fullmatch('[a-z0-9-]+', value) for value in IDS)
assert ast.dump(before_call.args[1], include_attributes=False) == ast.dump(after_call.args[1], include_attributes=False)
assert ast.get_source_segment(before, before_call.args[1]) == ast.get_source_segment(after, after_call.args[1])
normalized = copy.deepcopy(after_tree)
target(normalized).keywords = []
assert ast.dump(before_tree, include_attributes=False) == ast.dump(normalized, include_attributes=False)
fixture_paths = ['tests/fixtures/r1_oem/asymmetric.oem', 'tests/fixtures/r1_oem/expected-si.json']
snapshot = json.loads((B / 'ci759-live-analysis-01/artifact/snapshot.before.json').read_bytes())
assert snapshot['head'] == '0b47656641fd924956f07073c8f34a38424b8657'
fixtures = []
for relative in fixture_paths:
    row = pin(R / relative)
    assert row['sha256'] == snapshot['files'][relative]
    row['relative_path'] = relative
    fixtures.append(row)
assert snapshot['files'][RELATIVE] == SOURCE_SHA
for dirname, text in [('base', before), ('prospective', after)]:
    destination = O / dirname / RELATIVE
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('x') as output:
        output.write(text)
patch = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
              fromfile='a/' + RELATIVE, tofile='b/' + RELATIVE))
with (O / 'ids-only.patch').open('x') as output:
    output.write(patch)
rows = [{'index': index, 'id': label,
         'unchanged_input_expression': ast.get_source_segment(before, item)}
        for index, (label, item) in enumerate(zip(IDS, before_call.args[1].elts, strict=True))]
assert pin(source)['sha256'] == SOURCE_SHA
for row in fixtures:
    assert pin(Path(str(row['path'])))['sha256'] == row['sha256']
report = {'schema': 'ariadna-ci759-short-oem-parameter-ids-prospective-v1',
    'status': 'EXTERNAL_PROSPECTIVE_SOURCE_ONLY_NOT_APPLIED',
    'canonical_source': pin(source), 'base_copy': pin(O / 'base' / RELATIVE),
    'prospective_copy': pin(O / 'prospective' / RELATIVE), 'patch': pin(O / 'ids-only.patch'),
    'fix_ci_performance_exact_path_check': {'commit': BRANCH, 'path': RELATIVE,
        'result': 'Exact path absent in this commit; no existing exact-path fix can be reused.',
        'process': pin(O / 'branch-exact-file-01.process.json'),
        'stderr': pin(O / 'branch-exact-file-01.stderr'),
        'scope_limit': 'This does not assert absence of similar changes at other paths/commits; no fetch or broader branch scan performed.'},
    'case_mapping': rows, 'fixture_and_expected_data': fixtures,
    'ast_checks': {'whole_module_equal_after_removing_only_new_ids_keyword': True,
        'exact_parameter_matrix_source_text_equal': True,
        'parameter_matrix_ast_equal': True, 'case_count_7_and_order_unchanged': True,
        'all_test_bodies_assertions_and_other_decorators_unchanged': True,
        'payload_expressions_not_evaluated_or_reconstructed': True,
        'only_one_parametrize_has_new_ids_keyword': True,
        'ids_ascii_unique_short_and_stable': True},
    'parameter_matrix_ast_sha256': hashlib.sha256(ast.dump(before_call.args[1], include_attributes=False).encode()).hexdigest(),
    'qualification_scope': 'Not applied to canonical, current ADR0466/Q/CI/preflight or active science. For a future necessary test change only.',
    'performance': 'No benchmark or speedup claim. The observed 993-fragment timestamp span24.6704646s is not an exclusive I/O timer and does not explain the job duration.',
    'canonical_source_before_after_equal': True,
    'actions': {'canonical_writes': 0, 'project_or_test_imports': 0, 'tests': 0,
        'api_calls': 0, 'network_calls': 0, 'native_or_scientific_work': 0,
        'claims_changes': 0, 'worktree_changes': 0, 'unrelated_ci_performance_script_access': False}}
write('report.json', report)
with (O / 'README.md').open('x') as output:
    output.write('Prospective ids-only patch for tests/test_r1_oem_reader.py. It adds seven stable short IDs to test_file_limits_and_truncation only; payload expressions, expected data, cases, order and assertions remain unchanged.\n\nThe exact path is absent at fix/ci-performance commit0d3188bf856f3417eab2eda3fd959ca38db1fc0c; the raw Git read is preserved. The entire module AST equals the original after removing only the new ids keyword, and the original parameter-matrix source text is identical. Both referenced fixture/expected-data files match the actual CI759-head snapshot. No project/test import or test execution occurred.\n\nThis external patch is not applied and is not part of current0466/Q/CI/preflight or active science. It makes no measured speedup or job-duration claim.\n')
print(json.dumps({'report': pin(O / 'report.json'), 'patch': pin(O / 'ids-only.patch'),
    'prospective_source': pin(O / 'prospective' / RELATIVE), 'case_count': 7,
    'ast_change': 'only ids keyword', 'canonical_writes': 0}, sort_keys=True))

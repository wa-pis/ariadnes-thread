"""Finite source-only review; never invokes the candidate auditor or project APIs."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import re

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
P = B / 'derived-full06-selection-q-auditor-preparation-01'
O = B / 'derived-full05-selection-q-auditor-preparation-01/review-03.py'
OUT = Path(__file__).parent
checks = []


def need(condition, label):
    if not condition:
        raise ValueError(label)
    checks.append(label)


def sha(path):
    need(path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)), 'regular operand: ' + str(path))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'sha256': sha(path)}


def read(path):
    return json.loads(path.read_bytes())


def refused(call, label):
    try:
        call()
    except ValueError:
        checks.append(label)
    else:
        raise ValueError('false acceptance: ' + label)


old = O.read_text()
newpath = P / 'review.py'
new = newpath.read_text()
need(sha(O) == 'a10ef74a969acb74ce5a64168ead1f9d745eda45601221736feaa40b8c295f79', 'original a10 source')
need(sha(newpath) == 'cbb0b0a932b474cfa623b2edb2b3640891c13c287f467e0d0d9c144c0a2ae25b', 'held cbb source')
substitutions = [
    ('derived-full05-selection-q-actual-01', 'derived-full06-selection-q-actual-01'),
    ('numerical-ci-qualification-20261231-05', 'numerical-ci-qualification-20261231-06'),
    ('FULL05', 'FULL06'),
    ('b1cbf215ac017c58b0782cf497e440ff8a0e9339273f20dd636834b014aac7d1', '718de4c3e999ea93ffe9ac90a255f78f3b9b13fbc10d5f6416b4b28a09895fe5'),
    ('5d99cb400c09d5785b713147ae788dd34e92c579529329e39306f772194e44b6', '9250f17844e793375bdde78e5b3e549b49970b40d8a148ad81d459f4f69eeae1'),
    ('unchanged184-full05-local-accepted-pareto-all7', 'unchanged184-full06-local-accepted-pareto-all7'),
    ('derived-full05-selection-q-producer-preparation-01/produce-derived-selection.py', 'derived-full06-selection-q-producer-preparation-01/produce-derived-selection.py'),
    ('derived-full05-selection-q-producer-independent-review-01/report.json', 'derived-full06-selection-q-producer-independent-review-01/report.json'),
    ('producer b1cb differs', 'producer 718d differs'),
    ('producer review5d99 differs', 'producer review9250 differs'),
    ('ead40be25015c4ee70f950484dc680d7a3bb66413454488130148228b8366eb2', '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'),
    ('Full05', 'Full06'),
]
transformed = old
for before, after in substitutions:
    need(before in transformed, 'explicit substitution exists: ' + before)
    transformed = transformed.replace(before, after)
need(transformed == new, 'only 12 exact substitution classes; every other byte unchanged')
ot, nt = ast.parse(old), ast.parse(new)
of = {n.name: n for n in ot.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
nf = {n.name: n for n in nt.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
need(set(of) == set(nf), 'no functions added or removed')
helpers = sorted(set(of) - {'review'})
need(len(helpers) == 14, '14 nonreview functions')
for name in helpers:
    need(ast.dump(of[name]) == ast.dump(nf[name]), 'exact helper AST: ' + name)
need(ast.dump(ot.body[-1]) == ast.dump(nt.body[-1]), 'exact main and four CLI flags')
imports = [ast.dump(n) for n in nt.body if isinstance(n, (ast.Import, ast.ImportFrom))]
need(imports == [ast.dump(n) for n in ot.body if isinstance(n, (ast.Import, ast.ImportFrom))], 'unchanged stdlib-only imports')
need(all(not isinstance(n, ast.ImportFrom) or n.module == 'pathlib' for n in nt.body if isinstance(n, (ast.Import, ast.ImportFrom))), 'no new from-import/project boundary')
for text in [
    "nested_pins(retainer_config)", "len(parent_map) == 52807", "len(outer_map) == 64",
    "len(current_claims) == 5", "len(sources) == 184 and digest(sources) == SOURCE_SHA",
    "len(native_parts) == 16", "'full05_root': str(FULL06)",
    "'ariadna-full05-candidate-auditor-actual-bindings-v1'",
    "'ariadna-e47-actual-derived-q-independent-custody-review-v1'",
    "sha(OWNER / name, fresh=True)", "cold['actual_readonly_initial_action'] is cold['genuine_preparation_used'] is True",
    "(full / 'before.json').read_bytes() == (full / 'after.json').read_bytes()",
    "full_result['raw_wait_status'] == full_result['exit_code'] == 0",
    "dynamic.parent == fixed.parent", "checkpoint['published_or_physical_authority'] is False",
    "PARENT_HEAD + ':docs/adr/experiments/0465-qualification.json'", "HEAD + ':' + BASE_Q",
]:
    need(text in new, 'preserved exact guard: ' + text)
assigns = {t.id: n.value for n in ast.walk(nf['review']) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
labels = ast.literal_eval(assigns['expected_labels'])
need(labels == {'after-historical', 'after-inherited-receipt', 'after-original-parent-receipt', 'after-complete-scope',
                'after-parent-owner', 'after-parent-check', 'after-seed-and-selection', 'after-final-receipt',
                'after-genuine-preparation', 'before-candidate-write'}, 'TEN exact checkpoint labels')
need("(CANDIDATE / name).read_bytes() == before_path.read_bytes()" in new, 'all ten checkpoint bytes equal before')
need(not (P / 'actual-bindings.json').exists(), 'no actual binding created')
template = read(P / 'actual-bindings.template.json')
need(template == {'schema': 'ariadna-full05-candidate-auditor-actual-bindings-v1', 'after_actual_producer_terminal': False,
                  'config': {'path': None, 'sha256': None},
                  'capture': {k: {'path': None, 'sha256': None} for k in ('process', 'stdout', 'stderr')}}, 'all future bindings null/false')
# Only extracted pure syntax-level binding predicate is executed, not source module/main.
env = {'Path': Path, 're': re}
exec(compile(ast.Module(body=[copy.deepcopy(nf[n]) for n in ('need', 'binding_contract')], type_ignores=[]), '<pure-binding-only>', 'exec'), env)
refused(lambda: env['binding_contract'](template), 'false/null future template refused before operand access')
valid = {'schema': template['schema'], 'after_actual_producer_terminal': True,
         'config': {'path': '/manufactured/config.json', 'sha256': '0' * 64},
         'capture': {k: {'path': '/manufactured/raw.' + s, 'sha256': '1' * 64}
                     for k, s in (('process', 'process.json'), ('stdout', 'stdout'), ('stderr', 'stderr'))}}
env['binding_contract'](valid)
checks.append('manufactured syntactic binding accepts without actual-data authority')
for label, mutate in [
    ('false terminal', lambda v: v.update(after_actual_producer_terminal=False)),
    ('missing raw stderr', lambda v: v['capture'].pop('stderr')),
    ('wrong process hash syntax', lambda v: v['capture']['process'].update(sha256='x' * 64)),
    ('different raw prefix', lambda v: v['capture']['stdout'].update(path='/manufactured/other.stdout')),
    ('relative config', lambda v: v['config'].update(path='relative.json')),
]:
    value = copy.deepcopy(valid)
    mutate(value)
    refused(lambda: env['binding_contract'](value), 'manufactured binding refusal: ' + label)
full = B / 'numerical-ci-qualification-20261231-06'
baseq = 'docs/adr/experiments/0467-base-qualification.json'
repo = Path('/Users/agrudin/dev/my/ariadna')
generation = next(n for n in ast.walk(nf['review']) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                  and n.func.id == 'need' and len(n.args) == 2 and isinstance(n.args[1], ast.Constant)
                  and n.args[1].value == 'genuine new Full06 base required; old Full04/0465/0466 forbidden')
expression = compile(ast.Expression(body=copy.deepcopy(generation.args[0])), '<pure-generation-only>', 'eval')
historical = {'full_root': str(full), 'qualification': {'path': str(repo / baseq)},
              'retainer': {'path': str(full / 'retain-e47.py'), 'sha256': 'af36ebbca9e560bb873bed982ffcea9b15f07537c6cd2e9a45a205c8b03f20b0'}}
scope = {'FULL06': full, 'REPO': repo, 'BASE_Q': baseq, 'historical': historical}
need(eval(expression, scope), 'manufactured Full06 tuple accepts as syntax only')
for label, mutate in [
    ('failed Full05 root', lambda v: v.update(full_root=str(B / 'numerical-ci-qualification-20261231-05'))),
    ('old Full04 root', lambda v: v.update(full_root=str(B / 'numerical-ci-qualification-20261230-04'))),
    ('original Q0465 as base', lambda v: v['qualification'].update(path=str(repo / 'docs/adr/experiments/0465-qualification.json'))),
    ('old Q0466 as base', lambda v: v['qualification'].update(path=str(repo / 'docs/adr/experiments/0466-qualification.json'))),
    ('old Full05 retainer', lambda v: v['retainer'].update(path=str(B / 'numerical-ci-qualification-20261231-05/retain-e47.py'))),
]:
    altered = copy.deepcopy(historical)
    mutate(altered)
    need(not eval(expression, scope | {'historical': altered}), 'manufactured generation refusal: ' + label)
members = read(P / 'members.json')
paths = set()
for item in members['members']:
    path = Path(item['path'])
    need(path.parent == P and path.name not in {'members.json', 'delivery.json'} and path not in paths,
         'unique exact packet path: ' + path.name)
    need(path.stat().st_size == item['bytes'] and sha(path) == item['sha256'], 'packet member pin: ' + path.name)
    paths.add(path)
need(members['file_count'] == len(paths) == 10 and members['bytes'] == sum(p.stat().st_size for p in paths), 'packet10 members/count/size')
raw = read(P / 'prepare-process-01.process.json')
need(raw['raw_wait_status'] == raw['returncode'] == 0, 'actual prepare raw0/return0')
need(raw['stdout_sha256'] == sha(P / 'prepare-process-01.stdout') and raw['stderr_sha256'] == sha(P / 'prepare-process-01.stderr')
     and (P / 'prepare-process-01.stderr').read_bytes() == b'', 'actual prepare streams bound/empty stderr')
need(raw['argv'] == ['/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12', '-IB', str(P / 'prepare.py'), '--producer-review-path', str(B / 'derived-full06-selection-q-producer-independent-review-01/report.json'), '--producer-review-sha256', '9250f17844e793375bdde78e5b3e549b49970b40d8a148ad81d459f4f69eeae1'], 'actual prepare source and exact review-binding argv')
need(sha(full / 'intent.json') == '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5', 'actual read-only Full06 intent pin')
producer = B / 'derived-full06-selection-q-producer-preparation-01/produce-derived-selection.py'
producer_review = B / 'derived-full06-selection-q-producer-independent-review-01/report.json'
need(sha(producer) == '718de4c3e999ea93ffe9ac90a255f78f3b9b13fbc10d5f6416b4b28a09895fe5', 'exact source718 producer pin')
need(sha(producer_review) == '9250f17844e793375bdde78e5b3e549b49970b40d8a148ad81d459f4f69eeae1', 'exact source9250 producer review pin')
need(sha(newpath) == 'cbb0b0a932b474cfa623b2edb2b3640891c13c287f467e0d0d9c144c0a2ae25b', 'held source final stability')
report = {
    'schema': 'ariadna-full06-candidate-auditor-independent-source-review-v1',
    'source_review_passed': True, 'conditional_source_compatibility_only': True,
    'future_actual_inputs_required': True, 'actual_candidate_review_executed': False,
    'canonical_retention_authorized': False, 'physical_execution_authorized': False,
    'sources': {'auditor': desc(newpath), 'original': desc(O), 'producer': desc(producer), 'producer_review': desc(producer_review)},
    'check_count': len(checks), 'checks': checks, 'unchanged_helpers': helpers,
    'preserved_reviewer_attempts': ['01 assumed bare null instead of actual null descriptors in template; 02 assumed preparation had no review-binding flags; both corrected only in reviewer03, inputs and gates unchanged.'],
    'legacy_schema': {'binding': template['schema'], 'report_key': 'full05_root', 'actual_bound_value': str(full)},
    'limits': ['Only stdlib source reads/AST and isolated manufactured predicate checks; no auditor module/main or project APIs executed.',
               'Actual completed Full06/baseQ/retainer/localx/raw producer/candidateQ/members and all ten custody snapshots remain future mandatory inputs.',
               '16 native parts,52807 parent files,64 outer-owner files,5 claims are preserved source obligations, not replayed actual data in this source review.',
               'Final publishedy, strict seven-job same-head CI, zero-arc preflight and native-owner admission remain separate future scientific gates.'],
}
(OUT / 'report.json').write_text(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + '\n')
print(json.dumps({'report': desc(OUT / 'report.json'), 'check_count': len(checks)}, sort_keys=True))

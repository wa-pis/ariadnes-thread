"""Finite read-only source review of two prospective Full06 leaf adapters."""
import ast
import copy
import hashlib
import json
from pathlib import Path

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
OUT = Path(__file__).parent
M = B / 'science-launch-materialization-0467-full06-01'
R = B / 'adr0467-full06-explicit-retention-preparation-01'
checks = []


def need(condition, label):
    if not condition:
        raise ValueError(label)
    checks.append(label)


def sha(path):
    if not path.is_file() or any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('nonregular operand: ' + str(path))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'sha256': sha(path)}


def read(path):
    return json.loads(path.read_bytes())


def assignment(tree, name):
    return next(n.value for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))


common = [
    ('Full05', 'Full06'), ('full05', 'full06'), ('FULL05', 'FULL06'),
    ('numerical-ci-qualification-20261231-05', 'numerical-ci-qualification-20261231-06'),
    ('b1cbf215ac017c58b0782cf497e440ff8a0e9339273f20dd636834b014aac7d1', '718de4c3e999ea93ffe9ac90a255f78f3b9b13fbc10d5f6416b4b28a09895fe5'),
    ('5d99cb400c09d5785b713147ae788dd34e92c579529329e39306f772194e44b6', '9250f17844e793375bdde78e5b3e549b49970b40d8a148ad81d459f4f69eeae1'),
]
materializer_changes = common + [
    ('ead40be25015c4ee70f950484dc680d7a3bb66413454488130148228b8366eb2', '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'),
]
retainer_changes = common + [
    ('science-launch-materialization-0467-01/materialize-science-inputs-0467.py', 'science-launch-materialization-0467-full06-01/materialize-science-inputs-0467.py'),
    ('d2fb703a13bb4fba3e473dfd1c21c4da5f43464e805d5b3cde0dbc937b4dbd89', 'a2c54e3162aae1bf3a0e9254d11710502bda3a59aa7314a2b31b4661af5387b8'),
    ('    "docs/adr/README.md",\n', '    "docs/adr/README.md",\n    "docs/adr/0468-preserve-independent-test-archives-with-cow.md",\n'),
    ('and len(documents) == 8', 'and len(documents) == 9'),
    ('exact eight filled document targets required', 'exact nine filled document targets required'),
    ('only eight explicitly bound publication documents may be replaced', 'only nine explicitly bound publication documents may be replaced'),
    ('"document_count": 8', '"document_count": 9'),
]
configurations = [
    ('materializer', M, M / 'materialize-science-inputs-0467.py',
     B / 'science-launch-materialization-0467-01/materialize-science-inputs-0467.py',
     'a2c54e3162aae1bf3a0e9254d11710502bda3a59aa7314a2b31b4661af5387b8',
     'd2fb703a13bb4fba3e473dfd1c21c4da5f43464e805d5b3cde0dbc937b4dbd89', materializer_changes, 51),
    ('retainer', R, R / 'retain-0467.py',
     B / 'adr0467-explicit-retention-preparation-01/retain-0467-02.py',
     '2b3a9aa8313611a6fe1546e3e22f26a7079c42dd0e3e1cbc19562ed3db7d1d17',
     '5fe42671ebb30d06f335c8053438f0b950200070eff123522d83f0f739aee249', retainer_changes, 41),
]
sources, raw_receipts, trees, texts = {}, {}, {}, {}
for label, folder, path, original, expected, oldexpected, substitutions, count in configurations:
    need(sha(path) == expected and sha(original) == oldexpected, label + ': exact held/original source pins')
    text, old = path.read_text(), original.read_text()
    replaced = old
    for before, after in substitutions:
        need(before in replaced, label + ': explicit substitution exists: ' + before)
        replaced = replaced.replace(before, after)
    need(replaced == text, label + ': all other bytes unchanged')
    oldtree, tree = ast.parse(old), ast.parse(text)
    need([ast.dump(n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
         == [ast.dump(n) for n in oldtree.body if isinstance(n, (ast.Import, ast.ImportFrom))], label + ': unchanged stdlib import boundary')
    need({n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
         == {n.name for n in oldtree.body if isinstance(n, ast.FunctionDef)}, label + ': no functions added or removed')
    need(ast.dump(tree.body[-1]) == ast.dump(oldtree.body[-1]), label + ': main dispatch unchanged')
    trees[label], texts[label] = tree, text
    sources[label], sources[label + '_original'] = desc(path), desc(original)
    proof = read(folder / 'source-substitutions.json')
    need(proof['exact_reverse_bytes_equal_original'] is True and proof['original'] == desc(original), label + ': source proof original pin matches independent comparison')
    members = read(folder / 'members.json')
    names = set()
    for item in members['members']:
        name = item['path']
        need(type(name) is str and Path(name).name == name and name not in names and name not in {'members.json', 'delivery.json'}, label + ': unique flat member: ' + name)
        p = folder / name
        need(sha(p) == item['sha256'] and p.stat().st_size == item['bytes'], label + ': member pin: ' + name)
        names.add(name)
    need(members['file_count'] == len(names) == 12, label + ': exact12 retained source/raw members')
    need(members['total_bytes'] == sum((folder / n).stat().st_size for n in names), label + ': member byte sum')
    for prefix in ('pure-controls-01', 'ruff-01'):
        raw = read(folder / (prefix + '.process.json'))
        need(raw['returncode'] == raw['raw_wait_status'] == 0, label + ': ' + prefix + ' raw0/return0')
        need(raw['stdout_sha256'] == sha(folder / (prefix + '.stdout')) and raw['stderr_sha256'] == sha(folder / (prefix + '.stderr'))
             and (folder / (prefix + '.stderr')).read_bytes() == b'', label + ': ' + prefix + ' bound streams/empty stderr')
        if prefix == 'pure-controls-01':
            need(raw['argv'] == ['/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12', '-IB', str(folder / 'pure-controls.py')], label + ': exact pure control source argv')
            result = read(folder / (prefix + '.stdout'))
            need(result['source'] == desc(path) and result['passed'] is True and result['checks_count'] == count, label + ': exact pure results/source/count')
            need(result['canonical_writes'] == result['project_api_imports'] == result['native_or_science_dispatches'] == result['claims'] == 0,
                 label + ': no data or science operations recorded by pure controls')
            need(result['materializer_main_executed' if label == 'materializer' else 'retention_main_executed'] is False
                 and result['git_or_network_called'] is False, label + ': pure main/Git/network boundary')
            control_tree = ast.parse((folder / 'pure-controls.py').read_bytes())
            need(not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in {'main', 'selected_lineage'} for n in ast.walk(control_tree)), label + ': controls do not call main/data lineage')
        raw_receipts[label + '_' + prefix] = desc(folder / (prefix + '.process.json'))
    readiness = read(folder / 'readiness.json')
    future = {key: value for key, value in readiness.items() if key.startswith('future_actual_')}
    need(len(future) == 7 and all(value is None for value in future.values()), label + ': seven future authorities null')
    need(readiness['canonical_retention_authorized'] is readiness['physical_execution_authorized'] is readiness['helper_main_executed'] is False, label + ': preparation grants no authority')
    need(readiness['independent_leaf_source_review'] is None, label + ': source review had not been invented by author')
    need(sha(path) == expected, label + ': final held-source stability')

mt, rt = trees['materializer'], trees['retainer']
mtxt, rtxt = texts['materializer'], texts['retainer']
for text in [
    'require(len(config) == 11', 'validator.validate_ci(REPO, args.head, ci_descriptor)',
    'remote.returncode == 0 and remote.stderr == b"" and remote.stdout == (args.head + "\\trefs/heads/dev\\n").encode()',
    '"proposal_admitted": None', '"attempted_arcs": 0', '"initial_action_admitted": True',
    '"retained_execution_authorized": False', '"--installation", str(INSTALLATION)',
    'not path.exists() and path.parent.is_dir()', 'git("merge-base", "--is-ancestor", local_head, final_head)',
    '"9d59aae4790137354bcd7348ab37ff8689634f54c6ac8b239bee71daa3d8877e"',
]:
    need(text in mtxt, 'materializer maintained launch gate: ' + text)
config = next(n.value for n in ast.walk(mt) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'config' for t in n.targets))
need(isinstance(config, ast.Dict) and {n.value for n in config.keys} == {
    'schema', 'qualification', 'proposal', 'source_count', 'source_sha256', 'runtime', 'head', 'confirmation_template', 'preflight', 'hosted_ci', 'ci_validator'}, 'exact maintained11 field input schema')
commands = read(M / 'commands.pending.json')
need(commands['executable_with_placeholders'] is commands['actual_materialization_executed'] is commands['freeze_executed'] is commands['launch_executed'] is False,
     'materializer command preparation remains unexecuted')
need(all(value is None for value in commands['future_bindings'].values()), 'materializer future CLI bindings all null')
docs = ast.literal_eval(assignment(rt, 'DOCS'))
old_rt = ast.parse((B / 'adr0467-explicit-retention-preparation-01/retain-0467-02.py').read_bytes())
old_docs = ast.literal_eval(assignment(old_rt, 'DOCS'))
added_doc = 'docs/adr/0468-preserve-independent-test-archives-with-cow.md'
need(docs == old_docs | {added_doc} and len(old_docs) == 8 and len(docs) == 9, 'retainer only ninth publication path is exact ADR0468')
for text in ['report_dir.parent == WORK', 'mapping.generation_contract(', '"all64_outer_owner_bytes_rehashed"',
             'expected_review_argv = [', '"--process-sha256"', '"--qualification-sha256"', '"--members-sha256"', '"--output"',
             'counter_process["argv"] == expected_review_argv', 'review["new_candidate_claim_absent"] is True',
             'candidate_before["semantic_index_hex"] == old_index.hex()', '"full06_local_qualification_only": True',
             '"requires_future_final_publication_ci_preflight_native": True']:
    need(text in rtxt, 'retainer maintained boundary: ' + text)
whitelist = next(n.args[0] for n in ast.walk(rt) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'need'
                 and len(n.args) == 2 and isinstance(n.args[1], ast.Constant) and n.args[1].value == 'exact nine filled document targets required')
predicate = compile(ast.Expression(body=copy.deepcopy(whitelist)), '<only-pure-nine-doc-whitelist>', 'eval')
evaluate = lambda rows: eval(predicate, {'DOCS': docs, 'documents': rows})
valid = [{'target': name} for name in sorted(docs)]
need(evaluate(valid) is True, 'manufactured exact9 publication targets accept without retention')
for label, invalid in [('old8', [row for row in valid if row['target'] != added_doc]), ('wrong10', valid + [{'target': 'arbitrary.md'}]),
                       ('nearby replacement', valid[:-1] + [{'target': 'docs/adr/0468-other.md'}]), ('duplicate', valid[:-1] + [valid[0]]),
                       ('null', None), ('tuple', tuple(valid))]:
    need(evaluate(invalid) is False, 'manufactured publication whitelist refuses: ' + label)
template = read(R / 'inputs.template.json')
need(template['ready_after_actual_candidate_review'] is False and template['expected_head'] is None and template['report_directory'] is None,
     'retainer actual retention/head/output remain unfilled')
need(len(template['documents']) == 9 and {row['target'] for row in template['documents']} == docs
     and all(row['before'] is None and row['source'] == {'path': None, 'sha256': None} for row in template['documents']), 'retainer nine document sources/beforebytes remain null')
for field in ('independent_review', 'independent_review_source'):
    need(template[field] == {'path': None, 'sha256': None}, 'retainer null future descriptor: ' + field)
for field in ('independent_review_capture', 'producer_capture'):
    need(template[field] == {key: {'path': None, 'sha256': None} for key in ('process', 'stdout', 'stderr')}, 'retainer null future raw capture: ' + field)
need(template['candidate_members']['sha256'] is template['candidate_qualification']['sha256'] is None, 'retainer future candidate hashes null')
producer = B / 'derived-full06-selection-q-producer-preparation-01/produce-derived-selection.py'
producer_review = B / 'derived-full06-selection-q-producer-independent-review-01/report.json'
need(sha(producer) == '718de4c3e999ea93ffe9ac90a255f78f3b9b13fbc10d5f6416b4b28a09895fe5', 'actual held producer718 pin')
need(sha(producer_review) == '9250f17844e793375bdde78e5b3e549b49970b40d8a148ad81d459f4f69eeae1', 'actual held producer-review9250 pin')
sources.update(producer=desc(producer), producer_review=desc(producer_review))
report = {'schema': 'ariadna-full06-leaf-adapters-independent-source-review-v1',
          'source_review_passed': True, 'conditional_source_compatibility_only': True, 'future_actual_inputs_required': True,
          'canonical_retention_authorized': False, 'physical_execution_authorized': False,
          'sources': sources, 'raw_pure_and_ruff_receipts': raw_receipts, 'check_count': len(checks), 'checks': checks,
          'source_only_pure_controls_authenticated': {'materializer': 51, 'retainer': 41},
          'only_added_publication_document': added_doc,
          'reviewer_actions': {'project_imports': 0, 'helper_module_imports': 0, 'helper_mains': 0, 'native_calls': 0, 'network_calls': 0, 'tests': 0, 'claims_written': 0, 'canonical_writes': 0},
          'limits': ['This is source compatibility plus authenticated recorded pure controls, not actual Full06/Q/candidate/retention/publication/CI/preflight/native authority.',
                     'Original parent0465/6f, accepted all7 seed/plan and held custody obligations are unchanged source gates; actual bytes must still be replayed by future candidate auditor.',
                     'Author controls import only stdlib leaf modules under non-main names and use manufactured/injected operands. Reviewer executes only isolated nine-document AST predicate.',
                     'The retainer remains an explicit future canonical copy operation, root-filled and separately authorized after genuine actual candidate review.']}
(OUT / 'report.json').write_text(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + '\n')
print(json.dumps({'report': desc(OUT / 'report.json'), 'check_count': len(checks)}, sort_keys=True))

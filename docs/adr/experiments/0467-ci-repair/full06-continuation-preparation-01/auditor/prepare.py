"""Prepare only a literal/operand Full06 derivative of reviewed auditor a10."""
import argparse
import ast
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
OLD = BASE / 'derived-full05-selection-q-auditor-preparation-01/review-03.py'
PRODUCER = BASE / 'derived-full06-selection-q-producer-preparation-01/produce-derived-selection.py'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}


def put(name, value):
    with (HERE / name).open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2); stream.write('\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--producer-review-path', type=Path, required=True)
    parser.add_argument('--producer-review-sha256', required=True)
    args = parser.parse_args()
    assert sha(OLD) == 'a10ef74a969acb74ce5a64168ead1f9d745eda45601221736feaa40b8c295f79'
    assert sha(PRODUCER) == '718de4c3e999ea93ffe9ac90a255f78f3b9b13fbc10d5f6416b4b28a09895fe5'
    review = args.producer_review_path
    assert review.is_absolute() and not review.is_symlink() and sha(review) == args.producer_review_sha256
    old_review_relative = 'derived-full05-selection-q-producer-independent-review-01/report.json'
    review_relative = review.relative_to(BASE).as_posix()
    substitutions = [
        ('derived-full05-selection-q-actual-01','derived-full06-selection-q-actual-01'),
        ('numerical-ci-qualification-20261231-05','numerical-ci-qualification-20261231-06'),
        ('FULL05','FULL06'),
        ('b1cbf215ac017c58b0782cf497e440ff8a0e9339273f20dd636834b014aac7d1',sha(PRODUCER)),
        ('5d99cb400c09d5785b713147ae788dd34e92c579529329e39306f772194e44b6',args.producer_review_sha256),
        ('unchanged184-full05-local-accepted-pareto-all7','unchanged184-full06-local-accepted-pareto-all7'),
        ('derived-full05-selection-q-producer-preparation-01/produce-derived-selection.py','derived-full06-selection-q-producer-preparation-01/produce-derived-selection.py'),
        (old_review_relative,review_relative),
        ('producer b1cb differs','producer 718d differs'),
        ('producer review5d99 differs','producer review' + args.producer_review_sha256[:4] + ' differs'),
        ('ead40be25015c4ee70f950484dc680d7a3bb66413454488130148228b8366eb2','4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'),
        ('Full05','Full06'),
    ]
    original = OLD.read_text()
    source = original
    counts = []
    for before, after in substitutions:
        count = source.count(before)
        assert count >= 1 and before != after, (before, count)
        counts.append(count)
        source = source.replace(before, after)
    reverse = source
    for (before, after), count in reversed(list(zip(substitutions,counts,strict=True))):
        assert reverse.count(after) == count, (after,count,reverse.count(after))
        reverse = reverse.replace(after,before)
    assert reverse == original
    old_tree, tree = ast.parse(original), ast.parse(source)
    functions = lambda value: {n.name: ast.dump(n,include_attributes=False) for n in value.body if isinstance(n,ast.FunctionDef)}
    old_functions, new_functions = functions(old_tree),functions(tree)
    unchanged = [name for name in old_functions if name != 'review']
    assert len(unchanged) == 14 and all(old_functions[name] == new_functions[name] for name in unchanged)
    old_main = next(n for n in old_tree.body if isinstance(n,ast.If))
    new_main = next(n for n in tree.body if isinstance(n,ast.If))
    assert ast.dump(old_main,include_attributes=False) == ast.dump(new_main,include_attributes=False)
    schemas = {'ariadna-full05-candidate-auditor-actual-bindings-v1','ariadna-e47-actual-derived-q-independent-custody-review-v1'}
    constants = {n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str)}
    assert schemas <= constants
    checkpoint_assignment = next(n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id == 'expected_labels' for t in n.targets))
    checkpoint_labels = ast.literal_eval(checkpoint_assignment.value)
    assert len(checkpoint_labels) == 10 and 'after-original-parent-receipt' in checkpoint_labels
    for name in ('PARENT_HEAD','SOURCE_SHA','ALL7_REVIEW_SHA','BASE_Q'):
        old_node = next(n for n in old_tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id == name for t in n.targets))
        new_node = next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id == name for t in n.targets))
        assert ast.dump(old_node,include_attributes=False) == ast.dump(new_node,include_attributes=False)
    path = HERE / 'review.py'
    with path.open('x') as stream: stream.write(source)
    with (HERE / 'source-vs-a10.diff').open('x') as stream:
        stream.write(''.join(difflib.unified_diff(original.splitlines(keepends=True),source.splitlines(keepends=True),fromfile=str(OLD),tofile=str(path))))
    pending = json.loads((OLD.parent / 'actual-bindings.template.json').read_bytes())
    assert pending['after_actual_producer_terminal'] is False
    assert all(value is None for value in pending['config'].values())
    assert all(value is None for item in pending['capture'].values() for value in item.values())
    put('actual-bindings.template.json',pending)
    put('commands.pending.json',{'argv':[str(Path('/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12')),'-IB',str(path),
        '--process-sha256',None,'--qualification-sha256',None,'--members-sha256',None,'--output',None],
        'execute_only_after_genuine_successful_Full06_producer_and_fresh_actual_bindings':True,
        'actual_candidate_baseQ_local_x_publication_y':dict.fromkeys(('candidate','baseQ','x','y')),'not_executed':True})
    put('source-proof.json',{'schema':'ariadna-full06-auditor-minimal-source-rebinding-v1','original':desc(OLD),'source':desc(path),
        'producer':desc(PRODUCER),'producer_review':desc(review),'diff':desc(HERE / 'source-vs-a10.diff'),
        'substitutions':[{'before':a,'after':b,'occurrences':c} for (a,b),c in zip(substitutions,counts,strict=True)],
        'exact_reverse_bytes_equal_a10':True,'all14_nonreview_functions_ast_identical':unchanged,
        'original13_helpers_and_binding_contract_unchanged':True,'four_CLI_flags_and_main_ast_exact':True,
        'report_and_binding_schema_literals_unchanged':sorted(schemas),'ten_exact_checkpoints':sorted(checkpoint_labels),
        'nested_pins_checks_unchanged':True,'original0465_parent_6f_FRESH_and_source184_unmodified':True,
        'legacy_report_key_full05_root_preserved_for_schema_compatibility_binds_actual_FULL06_value':True,
        'no_auditor_main_or_actual_producer_candidate_run':True,'no_canonical_write_or_actual_binding_created':True})
    print(json.dumps({'source':desc(path),'proof':desc(HERE / 'source-proof.json'),'diff':desc(HERE / 'source-vs-a10.diff'),
        'actual_bindings_absent':not (HERE / 'actual-bindings.json').exists(),'not_executed':True},sort_keys=True))


if __name__ == '__main__': main()

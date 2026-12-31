"""AST/source preparation only; never imports or executes the review or run."""
from pathlib import Path
import ast
import hashlib
import json

OUT = Path(__file__).resolve().parent
REPO = Path('/Users/agrudin/dev/my/ariadna')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'sha256': sha(path)}


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


source = OUT / 'review.py'
parsed = ast.parse(source.read_bytes(), filename=str(source))
values = {node.targets[0].id: ast.literal_eval(node.value)
          for node in parsed.body if isinstance(node, ast.Assign)
          and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
          and node.targets[0].id in ('FIXED', 'PRODUCER_SHA', 'DRIVER_SHA')}
imports = sorted(n.module or '' for n in ast.walk(parsed) if isinstance(n, ast.ImportFrom))
imports += sorted(a.name for n in ast.walk(parsed) if isinstance(n, ast.Import) for a in n.names)
allowed = {'pathlib', 'argparse', 'ast', 'datetime', 'hashlib', 'json', 'os', 'platform',
           'plistlib', 're', 'subprocess', 'sys', 'time'}
assert all(name.split('.')[0] in allowed for name in imports)
fixed = {name: {'expected': expected, 'actual': sha(REPO / name)}
         for name, expected in values['FIXED'].items()}
assert all(item['actual'] == item['expected'] for item in fixed.values())
producer = REPO / 'src/space_nav/research_e47/parent_check.py'
assert sha(producer) == values['PRODUCER_SHA']
producer_ast = ast.parse(producer.read_bytes())
driver = next(ast.literal_eval(n.value) for n in producer_ast.body if isinstance(n, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == 'DRIVER' for t in n.targets))
assert hashlib.sha256(driver.encode('ascii')).hexdigest() == values['DRIVER_SHA']
variant = OUT / 'source-variants/review-03.py'
with variant.open('xb') as stream:
    stream.write(source.read_bytes())
value = {'schema': 'ariadna-e47-countersign-static-preparation-v1',
         'preparation_only': True, 'review_executed': False, 'actual_run_files_read': False,
         'passed_review_or_countersign_created': False,
         'review_source': desc(source), 'preserved_final_variant': desc(variant),
         'stdlib_imports': imports, 'fixed_current_source_pins': fixed,
         'parent_check_source': desc(producer), 'fixed_driver_sha256': values['DRIVER_SHA'],
         'checks': 'AST parsing/literal source/DRIVER pins only; no review import/execution, actual run read, project/scientific imports, tests or native calls.'}
with (OUT / 'static-preparation-03.json').open('xb') as stream:
    stream.write(encode(value))
print(json.dumps({'preparation': desc(OUT / 'static-preparation-03.json'),
                  'review_source': desc(source), 'review_executed': False}, sort_keys=True))

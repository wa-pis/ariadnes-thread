"""Explicit manufactured data only: never pytest/CI/project/native execution."""
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
from typing import Any
import ast
import hashlib
import json
import math
import os
import sys
import xml.etree.ElementTree as ET

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
R = Path('/Users/agrudin/dev/my/ariadna')
P = B / 'ci-portable-sharding-preparation-01/prototype/scripts/ci_shards.py'
O = B / 'ci-portable-sharding-independent-review-01'
F = O / 'EXPLICIT-MANUFACTURED-NOT-CI-02'
assert not F.exists()
F.mkdir()
source_sha = 'db6c49f7684b44c48ac505c25182b61d699259fb20d549aaf2af21703b57d6fd'
assert hashlib.sha256(P.read_bytes()).hexdigest() == source_sha


def block(event, args):
    if event == 'import' and args[0].split('.')[0] in {'space_nav', 'numpy', 'pytest', 'spiceypy', 'tudatpy'}:
        raise AssertionError('project/science/test import forbidden')
    if event in ('subprocess.Popen', 'os.system'):
        raise AssertionError('process execution forbidden')


sys.addaudithook(block)
ns = {'Path': Path, 'Counter': Counter, 'Any': Any, 'json': json, 'hashlib': hashlib,
      'os': os, 'ET': ET, 'math': math, 'COUNT': 3, '__file__': str(P)}
tree = ast.parse((R / 'scripts/ci_runner.py').read_text())
node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'validate_collections')
exec(compile(ast.Module(body=[node], type_ignores=[]), '<unchanged-data-inventory-validator>', 'exec'), ns)
runner = SimpleNamespace(__file__=str(R / 'scripts/ci_runner.py'),
    LANES={'portable': ['--offline'], 'live': ['-m', 'live'], 'archive': ['--run-archive', '-m', 'archive']},
    validate_collections=ns['validate_collections'])
ns['runner'] = runner
ns['LANES'] = runner.LANES
chosen = {'need', 'read', 'digest', 'sha', 'inventories', 'plan_for', 'selected', 'validate_shard'}
functions = [n for n in ast.parse(P.read_text()).body if isinstance(n, ast.FunctionDef) and n.name in chosen]
assert len(functions) == len(chosen)
exec(compile(ast.Module(body=functions, type_ignores=[]), '<actual-prototype-data-functions>', 'exec'), ns)
os.environ.update(GITHUB_SHA='f' * 40, GITHUB_RUN_ID='EXPLICIT-MANUFACTURED', GITHUB_RUN_ATTEMPT='1')
portable = ['tests/manufactured_a.py::test_a', 'tests/manufactured_a.py::test_b',
            'tests/manufactured_b.py::test_c', 'tests/manufactured_c.py::test_d']
full = {'all': portable + ['tests/manufactured_live.py::test_live'], 'portable': portable,
        'live': ['tests/manufactured_live.py::test_live'], 'archive': portable[:1]}


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')


weights = F / 'weights.json'
put(weights, {'schema': 'ariadna-ci-portable-file-weights-v1', 'baseline_portable_count': 4,
    'baseline_portable_sorted_sha256': ns['digest'](sorted(portable)),
    'weights_s': {n.split('::')[0]: 1.0 for n in portable}})
for key, nodes in full.items():
    (F / (key + '.after')).write_text(''.join(n + '\n' for n in nodes))
plan = ns['plan_for'](F, weights)
selected = ns['selected'](plan, full, 0)
assert selected == portable[:2]
context = {'shard': 0, 'head': 'f' * 40, 'run_id': 'EXPLICIT-MANUFACTURED', 'run_attempt': '1',
           'executable': '/EXPLICIT-MANUFACTURED/NOT-EXECUTED/python', 'junit_path': str(F / 'junit.xml'),
           'tool_sha256': ns['sha'](P), 'runner_sha256': ns['sha'](R / 'scripts/ci_runner.py')}
command = [context['executable'], '-m', 'pytest', '-p', 'ci_report', '-vv', '-rA',
           '--tb=short', '--show-capture=no', '--offline', '--junitxml=' + context['junit_path'],
           'tests/manufactured_a.py']
put(F / 'shard-plan.json', plan)
put(F / 'shard-context.json', context)
for phase in ('before', 'after'):
    put(F / ('snapshot.' + phase + '.json'), {'head': 'f' * 40, 'status': '', 'files': {'MANUFACTURED': 'e' * 64}})
put(F / 'pytest/summary.json', {'complete': True, 'incomplete': [], 'collection_errors': [],
    'exitstatus': 0, 'selected': selected,
    'reports': {n: {'setup': 'passed', 'call': 'passed', 'teardown': 'passed'} for n in selected}})
put(F / 'pytest.result.json', {'command': command, 'returncode': 0, 'elapsed_s': 0.0})
conda = F / 'conda-explicit.before-install.txt'
raw_conda = b'# EXPLICIT MANUFACTURED INVENTORY; NO ENVIRONMENT OR PYTEST WAS RUN\n'
conda.write_bytes(raw_conda)
put(F / 'environment-verified.json', {'success': True, 'raw_inventory_matches': True,
    'actual_sha256': hashlib.sha256(raw_conda).hexdigest()})
suite = ET.Element('testsuite')
for name in ('test_a', 'test_b'):
    ET.SubElement(suite, 'testcase', classname='tests.manufactured_a', name=name)
ET.ElementTree(suite).write(F / 'junit.xml')
frames = []


def exercise(name, should_refuse=False):
    try:
        result = ns['validate_shard'](F, 0, weights)
    except ValueError as error:
        refused, detail = True, str(error)
    else:
        refused, detail = False, result['checks']
    assert refused is should_refuse
    frames.append({'name': name, 'refused': refused, 'detail': detail, 'actual_CI_authority': False})


exercise('manufactured positive')
conda.unlink()
exercise('raw Conda inventory absent: incorrectly accepted')
conda.write_text('DAMAGED MANUFACTURED INVENTORY\n')
exercise('raw Conda inventory hash mismatch: incorrectly accepted')
conda.write_bytes(raw_conda)
for case in suite:
    case.set('classname', 'WRONG.MANUFACTURED')
    case.set('name', 'duplicate-not-selected')
ET.ElementTree(suite).write(F / 'junit.xml')
exercise('wrong duplicated JUnit identities: incorrectly accepted')
put(F / 'pytest.result.json', {'command': command, 'returncode': 1, 'elapsed_s': 0.0})
exercise('nonzero worker still refuses', True)
result = {'schema': 'ariadna-ci-shard-explicit-manufactured-damage-review-v1',
          'actual_CI_or_test_verdict': False, 'source': {'path': str(P), 'sha256': source_sha},
          'frames': frames, 'checks': len(frames), 'proof_holes_reproduced': 3,
          'project_imports': 0, 'pytest_or_CI_runs': 0, 'native_or_science_calls': 0, 'canonical_writes': 0}
(O / 'manufactured-results-02.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
print(json.dumps(result, sort_keys=True))

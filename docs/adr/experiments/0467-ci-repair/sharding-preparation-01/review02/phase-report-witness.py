"""Manufactured parser-only witness; no test/project/CI execution or authority."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

BASE = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
SOURCE = BASE / 'ci-portable-sharding-preparation-02/prototype/scripts/ci_shard_evidence.py'
OUT = BASE / 'ci-portable-sharding-independent-review-02'
FIXTURE = OUT / 'EXPLICIT-MANUFACTURED-PHASE-REPORTS'
assert not FIXTURE.exists()
FIXTURE.mkdir()


def block(event, args):
    if event == 'import' and args[0].split('.')[0] in {'space_nav', 'pytest', 'numpy', 'spiceypy', 'tudatpy'}:
        raise AssertionError('project/science/test import forbidden')
    if event in {'subprocess.Popen', 'os.system'}:
        raise AssertionError('process execution forbidden')


sys.addaudithook(block)
ns = {'Path': Path, 'Counter': Counter, 'hashlib': hashlib, 'json': json, 're': re, 'ET': ET}
names = {'need', 'junit_identity', 'validate_junit'}
nodes = [node for node in ast.parse(SOURCE.read_text()).body
         if isinstance(node, ast.FunctionDef) and node.name in names]
assert len(nodes) == len(names)
exec(compile(ast.Module(body=nodes, type_ignores=[]), '<actual-data-parser-only>', 'exec'), ns)
expected = ['tests/EXPLICIT_MANUFACTURED.py::test_a', 'tests/EXPLICIT_MANUFACTURED.py::test_b']
tree = ET.Element('testsuite')
for node in expected:
    classname, name = ns['junit_identity'](node)
    ET.SubElement(tree, 'testcase', classname=classname, name=name)
junit = FIXTURE / 'junit.xml'
ET.ElementTree(tree).write(junit)
baseline = {node: {'setup': 'passed', 'call': 'passed', 'teardown': 'passed'} for node in expected}
frames = []
variants = [('positive', baseline)]
for phase in ('setup', 'call', 'teardown'):
    reports = json.loads(json.dumps(baseline))
    reports[expected[1]][phase] = 'failed'
    variants.append(('failed-' + phase, reports))
reports = json.loads(json.dumps(baseline))
del reports[expected[1]]['teardown']
variants.append(('missing-teardown', reports))
for name, reports in variants:
    try:
        detail = ns['validate_junit'](junit, expected, reports)
    except ValueError as error:
        frames.append({'name': name, 'refused': True, 'detail': str(error)})
    else:
        frames.append({'name': name, 'refused': False, 'detail': detail})
result = {'schema': 'explicit-manufactured-parser-witness-v1',
          'actual_CI_authority': False, 'project_or_test_or_native_execution': False,
          'source': {'path': str(SOURCE), 'sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest()},
          'frames': frames}
(OUT / 'phase-report-witness-result.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps(result, sort_keys=True))

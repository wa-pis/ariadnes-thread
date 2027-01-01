"""Finite stdlib source/saved-data checks; manufactured parser controls only."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
P = B / 'ci-portable-sharding-preparation-02'
O = B / 'ci-portable-sharding-independent-review-02'
A = B / 'ci758-portable-analysis-01/artifact'


def sha(path):
    assert path.is_file() and not path.is_symlink()
    return hashlib.sha256(path.read_bytes()).hexdigest()


pins = json.loads((P / 'held-source-pins.json').read_bytes())
for row in pins.values():
    assert sha(Path(row['path'])) == row['sha256']
assert pins['prospective-canonical.patch']['sha256'] == '596da0646edd323811c203c7f27b2f18634a6585da2f2c911662901d7aff8bf7'
source = Path(pins['scripts/ci_shard_evidence.py']['path'])
ns = {'Path': Path, 'Counter': Counter, 'hashlib': hashlib, 'json': json, 're': re, 'ET': ET}
names = {'need', 'junit_identity', 'validate_junit'}
functions = [n for n in ast.parse(source.read_text()).body if isinstance(n, ast.FunctionDef) and n.name in names]
assert len(functions) == 3
exec(compile(ast.Module(body=functions, type_ignores=[]), '<actual-stdlib-parser-only>', 'exec'), ns)
portable = (A / 'portable.after').read_text().splitlines()
actual = ns['validate_junit'](A / 'junit.xml', portable, json.loads((A / 'pytest/summary.json').read_bytes())['reports'])
assert actual['cases'] == 12898
fixture = O / 'EXPLICIT-MANUFACTURED-FINAL-PHASES'
assert not fixture.exists()
fixture.mkdir()
node = 'tests/EXPLICIT_MANUFACTURED.py::test_pass[a::b.c]'
tree = ET.Element('testsuite')
classname, name = ns['junit_identity'](node)
ET.SubElement(tree, 'testcase', classname=classname, name=name)
junit = fixture / 'junit.xml'
ET.ElementTree(tree).write(junit)
baseline = {'setup': 'passed', 'call': 'passed', 'teardown': 'passed'}
assert ns['validate_junit'](junit, [node], {node: baseline})['cases'] == 1
damages = [dict(baseline, **{phase: 'failed'}) for phase in baseline]
damages += [{key: value for key, value in baseline.items() if key != phase} for phase in baseline]
damages += [dict(baseline, extra='passed'), dict(baseline, call='unknown')]
for damaged in damages:
    try:
        ns['validate_junit'](junit, [node], {node: damaged})
    except ValueError:
        continue
    raise AssertionError('damaged manufactured report accepted')
weights = json.loads((P / 'prototype/scripts/ci_portable_shard_weights.json').read_bytes())
fingerprint = hashlib.sha256((json.dumps(sorted(portable), sort_keys=True, indent=2) + '\n').encode()).hexdigest()
assert fingerprint == weights['baseline_portable_sorted_sha256']
files = list(dict.fromkeys(node.split('::', 1)[0] for node in portable))
totals, assignment = [0., 0., 0.], {}
for name in sorted(files, key=lambda value: (-weights['weights_s'].get(value, 1.), value)):
    i = min(range(3), key=lambda value: (totals[value], value))
    assignment[name] = i
    totals[i] += weights['weights_s'].get(name, 1.)
counts = [sum(assignment[node.split('::', 1)[0]] == i for node in portable) for i in range(3)]
assert counts == [4172, 4162, 4564]
original = B / 'pareto-integration-01/hosted-ci-gate-current.py'
prospective = P / 'prospective-hosted-ci-gate.py'
def stable(path):
    tree = ast.parse(path.read_text())
    tree.body = [n for n in tree.body if not (isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
        and n.targets[0].id in {'WORKFLOW_SHA256', 'REQUIRED'})]
    return ast.dump(tree, include_attributes=False)
assert stable(original) == stable(prospective)
tree = ast.parse(prospective.read_text())
values = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
          and isinstance(n.targets[0], ast.Name) and n.targets[0].id in {'WORKFLOW_SHA256', 'REQUIRED'}}
assert values['WORKFLOW_SHA256'] == sha(P / 'prototype/.github/workflows/ci.yml')
assert len(values['REQUIRED']) == 7
for row in pins.values():
    assert sha(Path(row['path'])) == row['sha256']
result = {'passed': True, 'reviewed_source_pins': pins, 'CI758_actual_JUnit_replay': actual,
          'manufactured_positive': 1, 'manufactured_phase_damage_refusals': len(damages),
          'current_baseline_nodes': len(portable), 'partition_nodes': counts,
          'partition_files': [sum(value == i for value in assignment.values()) for i in range(3)],
          'validator_AST_unchanged_except_two_constants': True, 'required_actual_jobs': 7,
          'source_files_stable': True, 'actual_new_CI_authority': False,
          'project_or_test_or_native_execution': False, 'canonical_writes': 0}
(O / 'final-checks-result.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps(result, sort_keys=True))

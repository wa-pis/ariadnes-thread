"""Manufactured in-memory controls; materializer main and all data modes stay idle."""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
SOURCE = HERE / 'materialize-science-inputs-0467.py'
spec = importlib.util.spec_from_file_location('future_materializer_pure_controls', SOURCE)
assert spec is not None and spec.loader is not None
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def descriptor(path: Path) -> dict[str, str]:
    return {'path': str(path), 'sha256': 'a' * 64}


def fixture() -> list[dict[str, Any]]:
    test = descriptor(Path('docs/adr/experiments/0467-qualification/suite-summary.json'))
    snapshot = descriptor(Path('docs/adr/experiments/0467-qualification/full/before.json'))
    base_desc = descriptor(m.BASE_Q)
    review_desc = {'path': str(m.PRODUCER_REVIEW), 'sha256': m.PINS[m.PRODUCER_REVIEW]}
    producer_desc = {'path': str(m.PRODUCER), 'sha256': m.PINS[m.PRODUCER]}
    q = {'test_evidence': test, 'qualified_worktree_snapshot': snapshot,
         'qualification_only': True, 'retained_executed': False,
         'physical_validation': False, 'target_closure': False}
    provenance = {'schema': 'ariadna-e47-derived-selection-provenance-v1',
        'scope': m.SCOPE, 'producer': producer_desc, 'producer_review': review_desc,
        'historical_qualification': base_desc, 'original_parent_qualification': m.ORIGINAL_Q,
        'original_parent_published_head': m.PARENT_HEAD, 'fresh': m.FRESH,
        'historical_local_head': 'b' * 40, 'historical_test_evidence': test,
        'historical_qualified_worktree_snapshot': snapshot}
    base = {'test_evidence': test, 'qualified_worktree_snapshot': snapshot}
    checkpoint = {'local_head': 'b' * 40,
        'scope': 'qualification-only local checkpoint; final publication remains required',
        'base_qualification': base_desc, 'original_parent_qualification': m.ORIGINAL_Q,
        'full_before_head': 'c' * 40, 'published_or_physical_authority': False,
        'actual_remote_head': 'd' * 40}
    verification = {'original_full_root': str(m.FULL06),
        'original_before': descriptor(m.FULL06 / 'before.json'),
        'original_after': descriptor(m.FULL06 / 'after.json'),
        'original_result': descriptor(m.FULL06 / 'result.json')}
    full = {'success': True, 'exit_code': 0, 'raw_wait_status': 0, 'cancelled_signals': [],
        'mode': 'full', 'command': m.MAKE, 'intent_sha256': m.FULL06_INTENT_SHA,
        'frozen_checkout': True, 'diagnostic_lifecycle_frozen': True,
        'source_count': 184, 'source_sha256': m.SOURCE_DIGEST}
    suites = {'schema': 'ariadna-e47-full-qualification-suites-v1',
        'same_pytest_generation': True, 'workflow_sha256': m.WORKFLOW_SHA,
        'dedicated_owner_intent': {'path': str(m.FULL06 / 'intent.json'), 'sha256': m.FULL06_INTENT_SHA},
        'fixed_fixture': str(m.FULL06 / 'pytest/pytest-user/pytest-5/fixed'),
        'dynamic_fixture': str(m.FULL06 / 'pytest/pytest-user/pytest-5/dynamic'), 'full_result': full}
    before = {'head': 'c' * 40, 'files': {'.github/workflows/ci.yml': {'sha256': m.WORKFLOW_SHA, 'bytes': 1}}}
    review = {'schema': 'ariadna-e47-derived-selection-producer-review-v1',
        'producer': producer_desc, 'scope': m.SCOPE, 'reviewed': True, 'passed': True,
        'future_actual_inputs_required': True, 'canonical_retention_authorized': False,
        'physical_execution_authorized': False}
    return copy.deepcopy([q, provenance, base, checkpoint, verification, suites, before, review_desc, review])


def main() -> None:
    checks = 0
    m.generation_contract(*fixture())
    checks += 1
    negative = [
        (1, ('scope',), 'unchanged184-open-unresolved-model-validation'),
        (1, ('producer', 'sha256'), 'e' * 64),
        (1, ('producer_review', 'sha256'), 'e' * 64),
        (1, ('historical_qualification', 'path'), str(m.REPO / 'docs/adr/experiments/0465-qualification.json')),
        (1, ('original_parent_qualification', 'sha256'), 'e' * 64),
        (1, ('original_parent_published_head',), 'e' * 40),
        (1, ('fresh', 'seed', 'sha256'), 'e' * 64),
        (1, ('fresh', 'starting_plan', 'sha256'), 'e' * 64),
        (1, ('fresh', 'countersign', 'sha256'), 'e' * 64),
        (1, ('fresh', 'published_head'), 'e' * 40),
        (3, ('local_head',), 'e' * 40),
        (3, ('scope',), 'published authority'),
        (3, ('published_or_physical_authority',), True),
        (3, ('actual_remote_head',), None),
        (3, ('full_before_head',), 'e' * 40),
        (4, ('original_full_root',), str(m.WORK / 'numerical-ci-qualification-20261230-04')),
        (4, ('original_result', 'path'), str(m.WORK / 'numerical-ci-qualification-20261230-04/result.json')),
        (0, ('test_evidence', 'path'), 'docs/adr/experiments/0465-qualification/suite-summary.json'),
        (0, ('qualified_worktree_snapshot', 'path'), 'docs/adr/experiments/0465-qualification/full/before.json'),
        (5, ('same_pytest_generation',), False),
        (5, ('workflow_sha256',), 'e' * 64),
        (5, ('dedicated_owner_intent', 'sha256'), 'e' * 64),
        (5, ('fixed_fixture',), str(m.WORK / 'numerical-ci-qualification-20261230-04/pytest/fixed')),
        (5, ('dynamic_fixture',), str(m.FULL06 / 'pytest/pytest-user/pytest-4/dynamic')),
        (5, ('full_result', 'success'), False),
        (5, ('full_result', 'exit_code'), 2),
        (5, ('full_result', 'raw_wait_status'), 512),
        (5, ('full_result', 'raw_wait_status'), False),
        (5, ('full_result', 'cancelled_signals'), [15]),
        (5, ('full_result', 'mode'), 'diagnostic'),
        (5, ('full_result', 'intent_sha256'), 'e' * 64),
        (5, ('full_result', 'frozen_checkout'), False),
        (5, ('full_result', 'source_sha256'), 'e' * 64),
        (6, ('files', '.github/workflows/ci.yml', 'sha256'), 'e' * 64),
        (8, ('passed',), False),
        (8, ('physical_execution_authorized',), True),
        (0, ('physical_validation',), True),
        (0, ('retained_executed',), True),
    ]
    for index, keys, value in negative:
        operands = fixture()
        row = operands[index]
        for key in keys[:-1]:
            row = row[key]
        row[keys[-1]] = value
        try:
            m.generation_contract(*operands)
        except ValueError:
            checks += 1
        else:
            raise AssertionError((index, keys))
    old = ast.parse((m.WORK / 'science-launch-materialization-0466-01/materialize-science-inputs-0466.py').read_bytes())
    new = ast.parse(SOURCE.read_bytes())
    old_f = {n.name: ast.dump(n, include_attributes=False) for n in old.body if isinstance(n, ast.FunctionDef)}
    new_f = {n.name: ast.dump(n, include_attributes=False) for n in new.body if isinstance(n, ast.FunctionDef)}
    unchanged = ['require', 'encode', 'safe', 'pin', 'checked', 'read', 'put', 'descriptor_file']
    assert all(old_f[name] == new_f[name] for name in unchanged)
    checks += len(unchanged)
    configs = [n for n in ast.walk(new) if isinstance(n, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == 'config' for t in n.targets)]
    assert len(configs) == 1 and isinstance(configs[0].value, ast.Dict)
    assert {key.value for key in configs[0].value.keys} == {
        'schema', 'qualification', 'proposal', 'source_count', 'source_sha256', 'runtime',
        'head', 'confirmation_template', 'preflight', 'hosted_ci', 'ci_validator'}
    checks += 1
    assert m.PINS[m.VALIDATOR] == '9d59aae4790137354bcd7348ab37ff8689634f54c6ac8b239bee71daa3d8877e'
    assert m.PINS[m.PRODUCER_REVIEW] == '9250f17844e793375bdde78e5b3e549b49970b40d8a148ad81d459f4f69eeae1'
    checks += 2
    imports = {n.names[0].name for n in new.body if isinstance(n, ast.Import)}
    assert not (imports & {'numpy', 'scipy', 'tudatpy', 'spiceypy', 'space_nav'})
    checks += 1
    print(json.dumps({'schema': 'ariadna-e47-science-materializer-pure-controls-v1',
        'source': {'path': str(SOURCE), 'sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest()},
        'passed': True, 'checks_count': checks, 'manufactured_mappings_only': True,
        'materializer_main_executed': False, 'ci_validation_called': False,
        'git_or_network_called': False, 'project_api_imports': 0, 'canonical_writes': 0,
        'preflight_executed': False, 'native_or_science_dispatches': 0, 'claims': 0}, sort_keys=True))


if __name__ == '__main__':
    main()

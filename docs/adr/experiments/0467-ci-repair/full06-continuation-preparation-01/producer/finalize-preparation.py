"""Verify a reversible source-only Full06 rebind and freeze its finite packet."""
from __future__ import annotations

import ast
import copy
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
OLD = BASE / 'derived-full05-selection-q-producer-preparation-01'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path: Path) -> dict:
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}


def put(path: Path, value: object) -> None:
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')


def assignments(path: Path) -> dict:
    return {node.targets[0].id: node.value for node in ast.parse(path.read_bytes()).body
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}


def main() -> None:
    old_path, source_path = OLD / 'produce-derived-selection.py', HERE / 'produce-derived-selection.py'
    assert sha(old_path) == 'b1cbf215ac017c58b0782cf497e440ff8a0e9339273f20dd636834b014aac7d1'
    assert sha(source_path) == '718de4c3e999ea93ffe9ac90a255f78f3b9b13fbc10d5f6416b4b28a09895fe5'
    substitutions = json.loads((HERE / 'source-substitutions.json').read_bytes())['substitutions']
    source = source_path.read_text()
    for row in reversed(substitutions):
        source = source.replace(row['after'], row['before'])
    assert source == old_path.read_text()
    original, changed = assignments(old_path), assignments(source_path)
    unchanged = ['REPO', 'BASE', 'CLAIMS', 'SOURCE_SHA', 'RETAINER_SHA', 'PYTHON', 'MAKE', 'SCHEMA',
        'BASE_Q', 'PARENT_HEAD', 'FRESH', 'DESIGN', 'DESIGN_SHA', 'CODE_SUFFIXES', 'PUBLICATION_DOCS']
    assert all(ast.dump(original[name], include_attributes=False) == ast.dump(changed[name], include_attributes=False)
        for name in unchanged)
    tree = ast.parse(source_path.read_bytes())
    labels = [node.args[0].value for node in ast.walk(tree) if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name) and node.func.id == 'stable' and node.args
        and isinstance(node.args[0], ast.Constant)]
    assert labels == ['after-historical', 'after-inherited-receipt', 'after-original-parent-receipt',
        'after-complete-scope', 'after-parent-owner', 'after-parent-check', 'after-seed-and-selection',
        'after-final-receipt', 'after-genuine-preparation', 'before-candidate-write']
    controls = json.loads((HERE / 'pure-controls-01.stdout').read_bytes())
    assert controls['passed'] and controls['checks_count'] == 133
    assert all(controls[name] == 0 for name in ('canonical_writes', 'claims', 'project_api_imports',
        'native_or_science_workloads', 'real_data_modes_entered', 'qualification_seed_or_plan_outputs'))
    # Definition-only import: fixed_generation reads only the explicitly manufactured shape below.
    spec = importlib.util.spec_from_file_location('full06_pure_generation_shape_only', source_path)
    assert spec and spec.loader
    producer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(producer)
    shape = {'historical': {'full_root': str(producer.FULL06),
        'qualification': {'path': str(producer.REPO / producer.BASE_Q)},
        'retainer': {'path': str(producer.FULL06 / 'retain-e47.py')}},
        'fresh': copy.deepcopy(producer.FRESH),
        'intended_qualification_relative': 'docs/adr/experiments/0467-qualification.json'}
    producer.fixed_generation(shape)
    bad = copy.deepcopy(shape)
    bad['historical']['full_root'] = str(BASE / 'numerical-ci-qualification-20261231-05')
    bad['historical']['retainer']['path'] = str(BASE / 'numerical-ci-qualification-20261231-05/retain-e47.py')
    try:
        producer.fixed_generation(bad)
    except ValueError:
        pass
    else:
        raise AssertionError('failed Full05 substitution was accepted')
    intent_path = BASE / 'numerical-ci-qualification-20261231-06/intent.json'
    assert sha(intent_path) == '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'
    intent = json.loads(intent_path.read_bytes())
    assert intent['mode'] == 'full' and intent['source_count'] == 184
    assert intent['source_sha256'] == producer.SOURCE_SHA
    assert intent['output'] == str(producer.FULL06)
    template = json.loads((HERE / 'inputs.template.json').read_bytes())
    assert template['fresh'] == producer.FRESH and template['after_actual_result'] is False
    assert template['historical']['local_head'] is None and template['output'] is None
    assert template['historical']['qualification']['sha256'] is None
    assert template['producer_review'] == {'path': None, 'sha256': None}
    captures = []
    for prefix in ('pure-controls-01', 'ruff-01'):
        path = HERE / (prefix + '.process.json')
        raw = json.loads(path.read_bytes())
        assert raw['raw_wait_status'] == raw['returncode'] == 0
        assert (HERE / (prefix + '.stderr')).read_bytes() == b''
        captures.append({'process': desc(path), 'stdout': desc(HERE / (prefix + '.stdout')),
            'stderr': desc(HERE / (prefix + '.stderr')), 'elapsed_s': raw['elapsed_s']})
    proof_path = HERE / 'source-proof.json'
    put(proof_path, {'schema': 'ariadna-full06-derived-source-rebind-proof-v1',
        'original': desc(old_path), 'producer': desc(source_path),
        'exact_reverse_source_bytes_equal_original': True, 'substitutions': substitutions,
        'unchanged_assignment_AST': unchanged, 'unchanged_ten_custody_checkpoints': labels,
        'all_other_control_flow_source_bytes_unchanged': True,
        'original_parent52807_outer64_held5claims_guards_unchanged_not_reaudited': True,
        'manufactured_generation_shape_only': {'newFull06shape_accepted': True,
            'failedFull05shape_refused': True, 'scientific_qualification_authority': False},
        'actual_frozen_Full06_intent_pin_only': desc(intent_path),
        'no_actual_producer_or_project_native_claim_execution': True})
    report_path = HERE / 'readiness.json'
    put(report_path, {'schema': 'ariadna-full06-derived-selection-source-preparation-v1',
        'actual_preparation_utc': datetime.datetime.now(datetime.UTC).isoformat(),
        'producer': desc(source_path), 'scope': producer.SCOPE,
        'source_proof': desc(proof_path), 'inputs_template': desc(HERE / 'inputs.template.json'),
        'pure_controls_passed': 133, 'raw_captures': captures,
        'actual_existing_full06_intent': desc(intent_path),
        'source_only_independent_review_pending': True,
        'future_actual': dict.fromkeys(('successful_Full06_result', 'same_generation_native_packages',
            'owner_cleanup_root_verdict', 'retainer_config', 'retainer_raw', 'base_Q_sha256',
            'local_checkpoint_x', 'actual_remote_capture', 'current_document_map_independent_review',
            'actual_candidate', 'actual_candidate_cold_review', 'retention', 'publication_y',
            'exact_head_seven_job_CI', 'new_science_preflight', 'physical_launch')),
        'prerequisites': ['Natural successful Full06 and root audit/cleanup/frozen last check',
            'Genuine base0467 retainer raw0 and immutable canonical baseQ',
            'Clean LOCAL qualification-only checkpoint x; actual remote ancestor/full-before/0465parent history proved',
            'Actual document-only changes map independently reviewed versus Full06 before.json',
            'Root fills exact future raw/pin operands and conditional producer review; no placeholders accepted'],
        'unchanged_original_parent': producer.FRESH,
        'boundary_timing': 'Missing/hash-bound operands refuse before project imports. Semantic maintained parent/prefix/state/custody/countersign and model/seed/plan admission occur at the unchanged maintained replay stages.',
        'outer_owner_caveat': 'Original64 mapped owner bytes are checked; actual independent countersign/candidate review must still authenticate the complete outer-owner extra-file namespace as before.',
        'qualification_only_local_x_not_published_execution_authority': True,
        'future_physics_requires_clean_published_y_remote_equal_seven_job_CI_preflight_native_authorize': True,
        'actual_producer_main_project_API_native_claims_not_executed': True,
        'no_new_Q_seed_plan_or_full_receipts_created': True,
        'no_retention_chain_built_here': True})
    members = [desc(path) for path in sorted(HERE.iterdir()) if path.is_file()]
    members_path = HERE / 'members.json'
    put(members_path, {'schema': 'ariadna-external-evidence-members-v1', 'root': str(HERE),
        'file_count': len(members), 'bytes': sum(row['bytes'] for row in members),
        'members': members, 'self_and_delivery_excluded': True})
    delivery = {'producer': desc(source_path), 'source_diff': desc(HERE / 'source-vs-reviewed-full05.diff'),
        'source_proof': desc(proof_path), 'readiness': desc(report_path), 'members': desc(members_path),
        'source_review_pending': True, 'no_actual_producer_execution': True}
    put(HERE / 'delivery.json', delivery)
    print(json.dumps(delivery, sort_keys=True))


if __name__ == '__main__':
    main()

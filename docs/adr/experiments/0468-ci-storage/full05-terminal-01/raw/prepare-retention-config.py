"""Prepare a new frozen-proposal config; never run the retainer or edit repo.

The external specification selects actual existing evidence. Missing cold/seed
inputs fail; final mode additionally requires actual complete full/freeze/owner
and power cleanup evidence. No success or receipt is manufactured here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
from typing import Any

WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
SOURCE_DIGEST = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
INPUTS = REPO / 'docs/adr/experiments/0465'
LATEST = REPO / 'docs/adr/experiments/0465/baseline-evidence/qualification-interruption-01/user-plan-correction.txt'
GRANT = REPO / 'docs/adr/experiments/0460/authorization-update/user-request.txt'


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def safe(path: Path) -> Path:
    assert path.is_absolute() and '..' not in path.parts
    assert not any(p.is_symlink() for p in (path, *path.parents))
    return path


def pin(path: Path) -> dict[str, str]:
    safe(path)
    assert path.is_file()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def read(path: Path) -> dict[str, Any]:
    safe(path)
    value = json.loads(path.read_bytes())
    assert type(value) is dict
    return value


def path_from(value: object) -> Path:
    assert type(value) is str and value
    return safe(Path(value))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('specification', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--final', action='store_true')
    parser.add_argument('--root-frozen-verdict-confirmed', action='store_true')
    args = parser.parse_args()
    assert not args.final or args.root_frozen_verdict_confirmed
    output = safe(args.output.absolute())
    assert not output.exists() and not output.is_relative_to(REPO)
    spec_path = safe(args.specification.absolute())
    spec = read(spec_path)
    assert spec['schema'] == 'ariadna-e47-scoped-successor-retention-spec-v1'
    full, seeded, cold, checked = (path_from(spec[key]) for key in
        ('full', 'cold_seed_root', 'cold_saved_root', 'cold_proposal_root'))
    for directory in (full, seeded, cold, checked):
        assert directory.is_dir() and not directory.is_relative_to(REPO)
    inventory_path, review_path, verdict_path = (path_from(spec[key]) for key in
        ('inventory', 'source_review', 'owner_verdict'))
    # Static and numerical admission must be genuine existing results before a
    # config can be prepared at all. The retainer reconstructs them again.
    actual_seed, actual_cold, actual_proposal = (read(directory / 'result.json')
        for directory in (seeded, cold, checked))
    assert actual_seed['schema'] == 'ariadna-e47-genuine-scoped-parent-static-v1'
    assert actual_proposal['schema'] == 'ariadna-e47-scoped-frozen-proposal-assembly-v1'
    assert all(v['passed'] is True for v in (actual_seed, actual_cold, actual_proposal))
    assert actual_seed['candidate_sources_sha256'] == actual_proposal['source_sha256'] == SOURCE_DIGEST
    assert actual_seed['initial_model_admitted'] is actual_proposal['proposal_admitted'] is True
    inventory, review = read(inventory_path), read(review_path)
    sources = inventory['inputs']['sources']
    assert len(sources) == 184 and hashlib.sha256(encode(sources)).hexdigest() == SOURCE_DIGEST
    assert review['schema'] == 'ariadna-e47-source-api-review-v1'
    assert review['compatibility'] == inventory['source_compatibility']
    assert all(review[key] is True for key in ('reviewed', 'passed',
        'physical_helpers_settings_and_gates_unchanged', 'numerical_policy_change_explicit'))
    assert pin(GRANT)['sha256'] == '0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa'
    assert pin(LATEST)['sha256'] == 'c63323cd9233d3a633ab938e533712400979a03b8c12dc375693df9aebe0ee5f'
    inputs = {key: pin(INPUTS / name) for key, name in (
        ('proposal', 'proposal.json'), ('seed', 'accepted-e47-seed.json'),
        ('prefix', 'checked-prefix.json'), ('seed_review', 'seed-review.json'),
        ('input_custody', 'input-custody.json'))}
    parent_countersign = read(INPUTS / 'accepted-e47-seed.json')['provenance']['independent_saved_countersign']
    assert parent_countersign == {
        'path': str(WORK / 'scoped01-cold-independent-review-01/report.json'),
        'sha256': '5d0196d8c540925c0b32fa8fd76b11ac1c22e5a70e76995b71673dc80bdb82d5'}
    assert pin(Path(parent_countersign['path'])) == parent_countersign
    custody = read(INPUTS / 'input-custody.json')
    assert custody['schema'] == 'ariadna-e47-scoped-successor-input-custody-v1'
    assert custody['source_digest'] == SOURCE_DIGEST
    assert custody['actual_static_result'] == pin(seeded / 'result.json')
    assert custody['actual_frozen_proposal_result'] == pin(checked / 'result.json')
    for key in ('seed', 'prefix', 'seed_review'):
        original = actual_seed['lineage'][key]
        assert inputs[key]['sha256'] == original['sha256']
        assert Path(original['path']).read_bytes() == Path(inputs[key]['path']).read_bytes()
    assert (cold / 'proposal/proposal.json').read_bytes() == Path(inputs['proposal']['path']).read_bytes()
    retainer = pin(full / 'retain-e47.py')
    pending = [str(path) for path in (full / 'before.json', full / 'after.json', full / 'result.json',
        full / 'supervisor/observer-exit.json', verdict_path) if not path.is_file()]
    intent_path, evidence_path, component_path = (path_from(spec[key]) for key in
        ('dedicated_owner_intent', 'dedicated_owner_evidence', 'lifecycle_proof'))
    intent = read(intent_path)
    assert intent['schema'] == 'ariadna-finite-full-owner-intent-v1' and intent['mode'] == 'full'
    assert intent['output'] == str(full) and intent['source_sha256'] == SOURCE_DIGEST
    assert intent['sources'] == sources and intent['source_count'] == 184
    assert intent['diagnostic_evidence'] == pin(evidence_path)
    assert intent['component_proof'] == pin(component_path)
    diagnostic = read(evidence_path)
    assert diagnostic['schema'] == 'ariadna-production-owner-diagnostic-evidence-v1'
    assert diagnostic['implementation'] == intent['pins']
    assert set(diagnostic['cases']) == {'boundary', 'explicit_cancel', 'descendant_cancel'}
    assert intent['pins']['controller']['path'] == str(REPO / 'scripts/e47_qualification_owner.py')
    assert intent['installation'] == str(Path(intent['pins']['native_binary']['path']).parents[3])
    assert read(component_path)['schema'] == 'ariadna-manual-one-shot-lifecycle-proof-v1'
    component = read(component_path)
    assert set(component['cases']) == {'app_quit_relaunch', 'explicit_cancel', 'worker_death', 'observer_death', 'duplicates'}
    assert component['scope']['interactive_app_identity']['executable'] == intent['pins']['native_binary']['path']
    assert component['scope']['interactive_app_executable_sha256'] == intent['pins']['native_binary']['sha256']
    completion_path = full / 'owner-completion.json'
    if not completion_path.is_file():
        pending.append(str(completion_path))
    cleanup = [pin(completion_path)] if completion_path.is_file() else []
    if args.final:
        assert not pending, pending
        before, after, result = (read(full / name) for name in ('before.json', 'after.json', 'result.json'))
        assert before == after and result['frozen_checkout'] is result['success'] is True
        assert result['exit_code'] == result['raw_wait_status'] == 0 and result['cancelled_signals'] == []
        assert result['source_count'] == 184 and result['source_sha256'] == SOURCE_DIGEST
        completion = read(completion_path)
        assert completion['schema'] == 'ariadna-finite-owner-completion-v1'
        assert completion['success'] is True and completion['worker_result'] == result
        assert completion['receipt']['raw_wait_status'] == completion['receipt']['returncode'] == 0
        assert len(completion['cleanup']) == 2 and all(row['print_after'] == 113 for row in completion['cleanup'])
        assert not any(completion['final_same_identities'].values()) and completion['power_assertion_released'] is True
        verdict = read(verdict_path)
        assert verdict['schema'] == 'ariadna-e47-root-final-read-only-validation-v3'
        assert all(verdict[k] is True for k in ('passed', 'frozen_checkout',
            'permanent_claims_unchanged', 'original_observer_exited', 'same_pytest_generation',
            'dedicated_owner_exited', 'attribution_contract_replayed'))
        assert verdict['source_sha256'] == SOURCE_DIGEST and verdict['make_result'] == result
        assert verdict['observer_child_returncode'] == 0 and verdict['observer_launchctl_returncode'] == 113
        assert verdict['claims_consumed'] == verdict['checkout_writes'] == 0
        assert verdict['scientific_imports'] == [] and verdict['native_collection_repeated'] is False
    artifacts = []
    assert type(spec['artifacts']) is list
    for item in spec['artifacts']:
        assert type(item) is dict and set(item) == {'group', 'label', 'source'}
        assert all(type(item[key]) is str and re.fullmatch(r'[A-Za-z0-9_.-]+', item[key])
            for key in ('group', 'label'))
        artifacts.append({'group': item['group'], 'label': item['label'],
            'source': pin(path_from(item['source']))})
    assert {'failure', 'focused', 'owner', 'cold', 'runtime'} <= {item['group'] for item in artifacts}
    assert len({(item['group'], item['label']) for item in artifacts}) == len(artifacts)
    config = {'schema': 'ariadna-e47-continuous-retention-config-v1',
        'repo': str(REPO), 'full': str(full), 'ready_for_retention': args.final,
        'root_make_exit_and_frozen_verdict_confirmed': args.final,
        'pending_external_inputs': pending, 'initial_action': 'frozen-proposal',
        'parent_run': '/Users/agrudin/ariadna/e47-science-20261230/scoped-01/run',
        'retainer': retainer, 'standing_grant': pin(GRANT), 'latest_grant': pin(LATEST), **inputs,
        'parent_countersign': parent_countersign,
        'inventory': pin(inventory_path), 'source_review': pin(review_path),
        'owner_verdict': pin(verdict_path) if verdict_path.is_file()
            else {'path': str(verdict_path), 'sha256': None},
        'cold_saved_root': str(cold), 'cold_seed_root': str(seeded), 'cold_proposal_root': str(checked),
        'lifecycle_proof': pin(component_path),
        'dedicated_owner_intent': pin(intent_path), 'dedicated_owner_evidence': pin(evidence_path),
        'power_cleanup': cleanup, 'artifacts': artifacts,
        'workflow_sha256': '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae',
        'output_relative': 'docs/adr/experiments/0467-qualification',
        'qualification_relative': 'docs/adr/experiments/0467-base-qualification.json',
        'preparation_specification': pin(spec_path), 'producer': pin(Path(__file__).resolve()),
        'notes': ['Ready only in final mode after actual full0/freeze/owner/power verification.',
            'This producer does not execute the retainer, write the canonical checkout or grant a claim.',
            'The retainer reconstructs the genuine scoped parent/store/frozen proposal, exact raw ledger, full freeze and same-generation native audits.',
            'Standing full-campaign grant remains the maintained-entry authority; newest CI/E47 request is separately retained.',
            'Qualification is pre-execution evidence; physical T2/T3/unreset work still follows publication/remote/preflight and qualified fresh ownership.']}
    with output.open('xb') as stream:
        stream.write(encode(config))
    print(json.dumps({'configuration': pin(output), 'ready_for_retention': args.final,
        'pending': pending, 'artifacts': len(artifacts), 'retainer_executed': False}, sort_keys=True))


if __name__ == '__main__':
    main()

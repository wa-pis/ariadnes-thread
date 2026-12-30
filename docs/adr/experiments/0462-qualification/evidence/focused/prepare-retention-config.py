"""Prepare external continuous E47 operands; never run retainer or edit repo.

Do not invoke during frozen Make. Final mode requires the root's completed
frozen verdict, successful same-directory Make, durable owner exit and cleanup.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
ORIGINAL_FULL = ROOT / 'continuous-qualification-20261230'
ORIGINAL_FAILED_RETRY = ROOT / 'continuous-qualification-20261230-retry01'
FULL = ROOT / 'continuous-qualification-20261230-retry02'
PRIOR = ROOT / 'qualification'
CANDIDATE = ROOT / 'continuous-validation-development'
EXPECTED_SOURCES = '9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c'
REPO = Path('/Users/agrudin/dev/my/ariadna')


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def pin(path):
    path = Path(path)
    assert path.is_absolute() and path.is_file()
    assert not any(p.is_symlink() for p in (path, *path.parents))
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def save(path, value):
    assert not path.exists(), path
    path.write_bytes(encode(value))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--final', action='store_true')
    parser.add_argument('--root-frozen-verdict-confirmed', action='store_true')
    parser.add_argument('--label')
    parser.add_argument('--owner-verdict', type=Path)
    args = parser.parse_args()
    assert not args.final or (args.root_frozen_verdict_confirmed and args.owner_verdict)
    owner_verdict_path = args.owner_verdict or FULL / 'final-validation/result.json'
    suffix = args.label or ('final' if args.final else 'prepared')
    assert suffix and suffix.replace('-', '').replace('_', '').isalnum()
    index_path = FULL / ('failure-evidence-index-' + suffix + '.json')
    config_path = FULL / ('retention-config-' + suffix + '.json')
    assert not index_path.exists() and not config_path.exists()
    inventory_path = FULL / 'source-review-01/data/inventory.json'
    review_path = FULL / 'source-review-01/data/source-api-review.json'
    cold = ORIGINAL_FULL / 'cold-saved'
    seeded = CANDIDATE / 'qualification/real-e47-parent-static/attempt-02/data'
    lifecycle = ROOT / 'lifecycle/qualified-03/proof.json'
    cold_result = json.loads((cold / 'result.json').read_bytes())
    seed_result = json.loads((seeded / 'result.json').read_bytes())
    assert cold_result['passed'] is seed_result['passed'] is True
    proposal = REPO / 'docs/adr/experiments/0462/starting-validation-plan.json'
    seed = REPO / 'docs/adr/experiments/0462/accepted-e47-seed.json'
    prefix = REPO / 'docs/adr/experiments/0462/checked-prefix.json'
    seed_review = REPO / 'docs/adr/experiments/0462/seed-review.json'
    grant = REPO / 'docs/adr/experiments/0460/authorization-update/user-request.txt'
    assert seed_result['plan']['sha256'] == pin(proposal)['sha256']
    assert seed_result['candidate_sources_sha256'] == EXPECTED_SOURCES
    assert seed_result['static_admitted'] is True and seed_result['represented_points'] == 13
    assert seed_result['selected_axes'] == [3, 4, 6]
    assert seed_result['actual_native_boundary_store'] is True
    assert seed_result['actual_open_seed_review_reconstruction'] is True
    assert seed_result['qualified'] is seed_result['qualification_authority'] is False
    assert pin(grant)['sha256'] == '0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa'
    for key, path in (('seed', seed), ('prefix', prefix), ('seed_review', seed_review)):
        original = seed_result['lineage'][key]
        assert pin(path)['sha256'] == original['sha256']
        assert path.read_bytes() == Path(original['path']).read_bytes()
    blockers = []
    for path in (inventory_path, review_path, FULL / 'result.json', FULL / 'after.json', owner_verdict_path):
        if not path.is_file():
            blockers.append(str(path))
    power_cleanup = []
    for sleep_started in sorted(FULL.glob('sleep-inhibitor*/started.json')):
        sleep_finished = sleep_started.parent / 'finished/result.json'
        if not sleep_finished.is_file():
            blockers.append(str(sleep_finished))
        else:
            value = json.loads(sleep_finished.read_bytes())
            assert value['schema'] == 'ariadna-e47-temporary-idle-sleep-cleanup-v1'
            assert value['job_absent'] is value['original_observer_exited'] is value['pid_bound_assertion_released'] is True
            assert value['settings_changed'] is False and value['checkout_writes'] == value['claims_consumed'] == 0
            assert value['started'] == pin(sleep_started)
            power_cleanup.append(pin(sleep_finished))
    full_result = None
    if args.final:
        assert not blockers, blockers
        before = json.loads((FULL / 'before.json').read_bytes())
        after = json.loads((FULL / 'after.json').read_bytes())
        full_result = json.loads((FULL / 'result.json').read_bytes())
        assert before == after and full_result['frozen_checkout'] is True and full_result['exit_code'] == 0
        assert full_result['raw_wait_status'] == 0 and full_result['source_sha256'] == EXPECTED_SOURCES
        owner_verdict = json.loads(owner_verdict_path.read_bytes())
        assert owner_verdict['schema'] == 'ariadna-e47-root-final-read-only-validation-v2'
        assert all(owner_verdict[k] is True for k in ('passed', 'frozen_checkout',
            'permanent_claims_unchanged', 'original_observer_exited', 'same_pytest_generation'))
        assert owner_verdict['source_sha256'] == EXPECTED_SOURCES
        assert owner_verdict['make_result'] == full_result and owner_verdict['observer_child_returncode'] == 0
        assert owner_verdict['observer_launchctl_returncode'] in (0, 113)
        assert owner_verdict['claims_consumed'] == owner_verdict['checkout_writes'] == 0
        assert owner_verdict['scientific_imports'] == [] and owner_verdict['native_collection_repeated'] is False
        for name, sha in full_result['log_sha256'].items():
            assert pin(FULL / name)['sha256'] == sha
    artifacts = {}

    def add(path, group, label=None):
        path = Path(path)
        if not path.is_file() or path.is_symlink():
            return
        assert not any(p.is_symlink() for p in path.parents)
        label = label or str(path.relative_to(ROOT)).replace('/', '__')
        if len(label.encode('utf-8')) > 220:
            label = label[:140] + '__sha256_' + hashlib.sha256(label.encode()).hexdigest()
        assert '/' not in label and '/' not in group
        value = {'group': group, 'label': label, 'source': pin(path)}
        assert (group, label) not in artifacts or artifacts[(group, label)] == value
        artifacts[(group, label)] = value

    def tree(path, group):
        excluded_generated_caches = (
            ORIGINAL_FULL / 'pre-freeze-focused-01/cache',
            ORIGINAL_FULL / 'pre-freeze-focused-02/cache',
            ORIGINAL_FAILED_RETRY / 'pre-freeze-focused-01/cache',
            ORIGINAL_FAILED_RETRY / 'fixture-output-fix-01/checks/cache',
        )
        for p in sorted(path.rglob('*')):
            if any(p.is_relative_to(cache) for cache in excluded_generated_caches):
                continue
            fixtures = any(name.startswith(('test_', 'ignition-qualified-template', 'e47-native-entry'))
                           for name in p.parent.relative_to(path).parts)
            if not fixtures and not {'__pycache__', '.pytest_cache', 'pytest', 'pytest-cache', 'basetemp'} & set(p.parts):
                add(p, group)

    # All three actual-OS episodes, failed common audit, prototypes, documentation,
    # synthetic client bytes, complete streams and cleanup records remain exact.
    tree(ROOT / 'lifecycle', 'owner')
    for name in ('model/focused-attempt-summary.json', 'model/saved-response-check.json',
                 'model/saved-response-check.py', 'native-entry-attempt-summary.json',
                 'native-owner-smoke/verdict.json'):
        add(ROOT / name, 'focused')
    for name in ('focused-final-01.stdout', 'focused-final-01.stderr', 'focused-final-02.stdout',
                 'focused-final-02.stderr', 'assemble-real-seed.py', 'prepare-full-owner.py',
                 'owner-preparation.json', 'owner-context.json', 'owner-focused-results.json',
                 'real-seed-02.stdout', 'real-seed-02.stderr', 'real-seed-03.stdout',
                 'real-seed-03.stderr', 'actual-remote-before.txt', 'first-experiment-static-plan.json',
                 'custody-independent-final-review.json', 'retain-e47.py',
                 'prepare-retention-config.py.prepared-01', 'prepare-retention-config.py.prepared-03',
                 'reference-script-review.json', 'actual-remote-during-full.json',
                 'first-experiment-report-factual-review-v6.json', 'record-process.py',
                 'record-process.md', 'record-process-static-validation.json',
                 'continuous-campaign-extension-design.json',
                 'prepare-retention-config.py.pre-authorization'):
        add(FULL / name, 'focused')
    for name in ('real-seed-01.stdout', 'real-seed-01.stderr'):
        add(FULL / name, 'failure')
    tree(FULL / 'real-seed-01', 'failure')
    tree(FULL / 'real-seed-02', 'focused')
    tree(FULL / 'first-experiment-report-draft', 'focused')
    tree(FULL / 'first-experiment-report-final', 'focused')
    tree(FULL / 'authorization-update', 'focused')
    tree(FULL / 'sleep-inhibitor-full-01', 'runtime')
    tree(FULL / 'ci-745-746-provenance', 'focused')
    tree(FULL / 'campaign-steering-review-01', 'focused')
    tree(FULL / 'learning-policy-benchmark-01', 'focused')
    tree(FULL / 'continuous-bridge-independent-review-01', 'focused')
    tree(ROOT / 'continuous-development/delivery-01', 'focused')
    for version in ('01', '02'):
        tree(ROOT / ('optimization/cold-final-' + version), 'cold')
    for p in sorted((ROOT / 'optimization').iterdir()):
        if p.is_file():
            add(p, 'cold')
    for name in ('audit-guard.py', 'preparation.json', 'reusable-input-preparation.json',
                 'reusable-input-static-check.json', 'prepare-reusable-inputs.py',
                 'static-input-integrity.json', 'static-input-integrity-v2.json',
                 'historical-observation-cost.json', 'historical-observation-cost-v2.json',
                 'independent-component-review.json', 'native-receipt-static-check.json',
                 'host-and-remote.json', 'ci-evidence-authentication.json', 'prefix-check-result.json',
                 'prefix-summary.json'):
        add(ROOT / 'custody' / name, 'failure' if name in {
            'static-input-integrity.json', 'historical-observation-cost.json'} else 'focused')
    tree(ROOT / 'custody/default-parity', 'focused')
    tree(ROOT / 'custody/default-parity-02', 'focused')
    add(ROOT / 'lifecycle/qualified-03/runtime.json', 'runtime', 'final-lifecycle-runtime.json')
    add(FULL / 'owner-context.json', 'runtime', 'full-owner-context.json')
    add(Path(__file__).resolve(), 'focused', 'prepare-retention-config.py')
    if args.final:
        tree(FULL / 'supervisor', 'runtime')
        add(owner_verdict_path, 'runtime', 'root-final-read-only-verdict.json')
    # Keep exact API fixes and RED cases. Huge old manufactured pytest trees
    # remain external; native Q packages come from one final full generation.
    tree(CANDIDATE / 'qualification', 'focused')
    # Entire interrupted generation is history only; final native packs use FULL.
    tree(ORIGINAL_FULL, 'failure')
    tree(ORIGINAL_FAILED_RETRY, 'failure')
    tree(ROOT / 'continuous-development/delivery-02', 'focused')
    tree(FULL / 'prior-retention', 'focused')
    for path in sorted(FULL.iterdir()):
        if path.is_file():
            add(path, 'focused')
        elif path.name.startswith(('pre-freeze-', 'fixture-fix-', 'source-review-', 'wrapper-review-', 'remote-',
                                   'model-validation-cold-')):
            tree(path, 'failure' if path.name == 'pre-freeze-focused-01' else 'focused')
        elif args.final and path.name.startswith(('sleep-inhibitor', 'monitor', 'final-validation')):
            tree(path, 'runtime')
    for path in sorted(PRIOR.iterdir()):
        if path.is_dir() and (path.name.startswith(('continuous-', 'root-terminal-', 'native-entry-'))
                             or path.name == 'validation-entry'):
            tree(path, 'focused')
    for name in ('reference-script-review.json', 'root-docs-factual-review-final.json',
                 'first-actual-t2-comparison-01/comparison.json',
                 'first-actual-t2-comparison-01/verification.json'):
        add(PRIOR / name, 'focused')
    tree(PRIOR / 'ci-745-746-provenance', 'focused')
    # Explicit labels admit this small genuine publication proof outside WORK.
    publication = Path('/Users/agrudin/ariadna/e47-science-20261230/first-01/result-stage-publication-01')
    assert publication.is_dir() and not publication.is_symlink()
    for path in sorted(publication.rglob('*')):
        if path.is_file():
            add(path, 'focused', 'first-result-publication__'
                + path.relative_to(publication).as_posix().replace('/', '__'))
    attempts = [
        {'name': 'model-initial-1', 'result': '9 passed, 2 failed', 'cause': 'Manufactured SI arithmetic oracle and incorrect profile filename.', 'evidence': 'model/focused-attempt-summary.json', 'raw_stdout_retained': False},
        {'name': 'model-initial-2', 'result': '10 passed, 1 failed', 'cause': 'Manufactured profile object key was incorrect.', 'evidence': 'model/focused-attempt-summary.json', 'raw_stdout_retained': False},
        {'name': 'native-entry-01', 'result': '13 passed, 1 failed', 'cause': 'Stale generated test guard refused legitimate run-only NumPy SVD; inventory/qualify/preflight had passed.', 'evidence': 'native-entry-attempt-summary.json', 'raw_stdout_retained': False},
        {'name': 'native-entry-02', 'result': 'SIGINT, exit2, zero tests', 'cause': 'Accidental duplicate pytest interrupted during manufactured fixture build.', 'evidence': 'native-entry-attempt-summary.json', 'raw_stdout_retained': False},
        {'name': 'historical-current-guard', 'result': '2 failed', 'cause': 'Test expectations missed saved source validation and E37 error prefix; corrected run passed2.', 'evidence': 'native-entry-attempt-summary.json', 'raw_stdout_retained': False},
        {'name': 'real-seed-01', 'result': 'cold assembly refused', 'cause': 'Persisted JSON arrays and reconstructed nested tuples were compared as Python containers; fixed canonical byte equality, no scientific tolerance change.', 'evidence': 'qualification/real-seed-01.stderr', 'raw_stdout_retained': True},
        {'name': 'owner-manufactured-first', 'result': '7 passed, 1 failed', 'cause': 'Manufactured cleanup encoded print absence3; final validator correctly demanded observed113 with exact stderr. Corrected helper passed8.', 'evidence': 'qualification/owner-focused-results.json', 'raw_stdout_retained': False},
        {'name': 'lifecycle-qualified-02', 'result': 'actual six OS cases passed; common cold audit failed', 'cause': 'Validator initially expected print absence3, while actual113 and bootout3 have distinct meanings. Final03 reran all cases and passed common audit.', 'evidence': 'lifecycle/qualified-02/cold-audit.stderr', 'raw_stdout_retained': True},
        {'name': 'static-input-integrity-first', 'result': 'diagnostic comparison rejected', 'cause': 'Naive comparison did not account for explicitly hashed omitted huge model evidence maps; v2 separately verified the compact projection.', 'evidence': 'custody/static-input-integrity.json', 'raw_stdout_retained': True},
        {'name': 'historical-observation-cost-first', 'result': 'diagnostic identity comparison false', 'cause': 'Compared physical resource fingerprint against per-process CPU/RSS receipt; v2 distinguishes them.', 'evidence': 'custody/historical-observation-cost.json', 'raw_stdout_retained': True},
        {'name': 'lifecycle-01', 'result': 'six actual OS cases passed, prototype only', 'cause': 'External prototype compact JSON was incompatible with project canonical read; no common qualification was attempted. Old helper bytes retained.', 'evidence': 'lifecycle/run-01/proof.json', 'raw_stdout_retained': True},
        {'name': 'documentation-fetches', 'result': 'DNS/API403/TLSEOF attempts; pinned public header curl succeeded', 'cause': 'Local/primary documentation evidence records network failures; no science or authority.', 'evidence': 'lifecycle/primary-documentation.json', 'raw_stdout_retained': False},
    ]
    attempts.append({
        'name': 'continuous-full-original-interrupted-alias-fixture',
        'result': 'INTERRUPTED_UNSUCCESSFUL:2182PASS42FAIL4ERROR10skip532deselected; no live suite',
        'cause': 'All46 actual tracebacks show unresolved Python alias rejected by strict old-check descriptor in manufactured E47Parent setup. Root deliberately sent one identity-checked SIGINT to failed pytest to correct the proven fixture and rerun full Make; not a duration quota or science stop. Make and observer returned2; frozen source183/runtime remained unchanged. No complete/PASS qualification.',
        'evidence': 'continuous-qualification-20261230/fixture-alias-readonly-03/review.json',
        'raw_stdout_retained': True})
    attempts.append({
        'name': 'continuous-full-retry01-interrupted-output-collision',
        'result': 'INTERRUPTED_UNSUCCESSFUL:2063PASS1FAIL10skip532deselected; no errors or live suite',
        'cause': 'Actual FileExistsError: cold-entry fixture reused a permanent inventory filename derived only from pytest-0 and repeated test basename, colliding with originalfull inventory c81de960. Exclusive publication correctly refused overwrite. Root deliberately identity-SIGINT-interrupted this proven failed qualification for a unique fixture-output fix and full rerun. Not duration quota or scientific stop; Make2/raw512/frozen source1839e. Original file preserved; never complete/PASS/Q.',
        'evidence': 'continuous-qualification-20261230-retry01/result.json',
        'raw_stdout_retained': True})
    for extra in (
        {'name': 'prospective-continuous-bridge-focused-01', 'result': '36 passed, 1 failed on future candidate, not frozen first181', 'cause': 'Artificial analytic fixture reached represented burn-duration domain; test-only duration/epoch correction preceded focused03 with41passes. Future bridge remains unqualified with explicit parent-check/validation/terminal blockers.', 'evidence': 'continuous-development/delivery-01/failure-manifest.json', 'raw_stdout_retained': True},
        {'name': 'learning-policy-benchmark-first-priority-request', 'result': 'Finite saved-only benchmark completed, requested nice19 was not applied', 'cause': 'Sandbox reported nice: setpriority: Operation not permitted; initial process remained nice0. Independently retained escalated read-only run02 verified nice19 and identical12policy scores. This was not an approval rejection or a scientific run.', 'evidence': 'qualification/learning-policy-benchmark-01/replay.stderr', 'raw_stdout_retained': True},
    ):
        if (ROOT / extra['evidence']).is_file():
            attempts.append(extra)
    for name, evidence, result, cause in (
        ('imported-scope-refresh-intentional-RED', 'continuous-validation-development/qualification/imported-scope-refresh/review.json',
         'Intentional2F1P then129P5deselected', 'Regression exposed missing current-response hook; production rejected-T2 already stops. Artificial continuing-transition test is labelled as such.'),
        ('native-entry-cold-old-fixture', 'qualification/native-entry-cold-complete-attempt-01/result.json',
         '11PASS/1FAIL; source_unchanged=false; not a frozen qualification', 'Historical external fixture lacked0455 recovery qualification JSON. During that development run policy.py and continuation.py changed for R5; both facts remain in its raw before/after maps. Fixture copy correction is separate from production qualification.'),
        ('canonical-pre-freeze-focused', 'continuous-qualification-20261230/pre-freeze-focused-01/result.json',
         '92PASS/5FAIL', 'Five parent-custody tests passed an invalid empty proposal and reached KeyError before intended guard; two test callsites corrected to seven zero offsets without weakening tamper assertions.'),
        ('root-terminal-fixture-03', 'qualification/root-terminal-03/result.json',
         'Failed fixture retained before corrected04/05', 'The manufactured prior baseline was accidentally already closed; correction makes old anchor genuinely open, so the regression covers deferred old predictor rather than a trivial closed prior.'),
        ('source-review-assembly-first', 'continuous-validation-development/qualification/source-api-root-01/review-assembly-attempt-01.json',
         'External report generator failed; source snapshot correct', 'Report assumed170total historical E46 sources; actual171=170unchanged+controller. Corrected report count only.'),
    ):
        if (ROOT / evidence).is_file():
            attempts.append({'name': name, 'evidence': evidence, 'result': result,
                             'cause': cause, 'raw_stdout_retained': name != 'source-review-assembly-first'})
    for attempt in attempts:
        path = ROOT / attempt['evidence']
        attempt['descriptor'] = pin(path)
    index = {'schema': 'ariadna-e47-retention-failure-evidence-index-v1',
        'scope': 'Known retained development/diagnostic attempts; summaries are explicitly distinguished from verbatim process logs. This is not a universal conversation transcript.',
        'source_provenance': 'Final source measured in dirty worktree based on full/before.json head; no claim that implementation existed in that base commit.',
        'attempts': attempts, 'full_result': full_result, 'full_make_pending': not args.final,
        'root_owner_verdict': pin(owner_verdict_path) if args.final else None,
        'power_cleanup': power_cleanup,
        'original_failed_retry': {'path': str(ORIGINAL_FAILED_RETRY), 'result': pin(ORIGINAL_FAILED_RETRY / 'result.json'),
            'completion_status': 'INTERRUPTED_UNSUCCESSFUL', 'used_as_native_qualification': False},
        'original_interrupted_full': {'path': str(ORIGINAL_FULL), 'result': pin(ORIGINAL_FULL / 'result.json'),
            'completion_status': 'INTERRUPTED_UNSUCCESSFUL', 'used_as_native_qualification': False},
        'historical_qualification_not_relabelled': pin(REPO / 'docs/adr/experiments/0460-qualification.json'),
        'genuine_first_parent_producer': pin(Path('/Users/agrudin/ariadna/e47-science-20261230/first-01/parent-check-01/receipt.json')),
        'genuine_first_parent_countersign': pin(Path('/Users/agrudin/ariadna/e47-science-20261230/first-01/parent-check-independent-review-01/countersign.json')),
        'genuine_first_archive_reference': pin(Path('/Users/agrudin/ariadna/e47-science-20261230/first-01/archive-01/custody.json')),
        'historical_raw_archives_duplicated': False,
        'historical_manufactured_pytest_trees_copied': False,
        'deferred_supervisor_stream_retention': not args.final,
        'lifecycle_original_absolute_paths_preserved': True,
        'restoration': 'Retained artifact manifest records each original absolute path and exact SHA. Lifecycle case plan/argv/plist paths are historical operands; restore exact bytes to those original locations for raw cold replay. Do not rewrite or relabel them.',
        'raw_historical_E46_prefix': {'descriptor': pin(ROOT / 'custody/prefix-verdict.json'),
            'git_compressed_custody': 'docs/adr/experiments/0460/custody/', 'duplicated_by_retainer': False},
        'artifact_count': len(artifacts), 'artifact_bytes': sum(Path(a['source']['path']).stat().st_size for a in artifacts.values()),
        'artifacts': list(artifacts.values()), 'retainer_executed': False,
        'native_collection_repeated': False, 'claims_consumed': 0, 'retained_mission_dispatch': False}
    save(index_path, index)
    add(index_path, 'failure', index_path.name)
    def maybe(path):
        return pin(path) if path.is_file() else {'path': str(path), 'sha256': None}
    config = {'schema': 'ariadna-e47-continuous-retention-config-v1',
        'repo': str(REPO), 'full': str(FULL), 'ready_for_retention': args.final,
        'initial_action': 'model-validation', 'parent_run': seed_result['lineage']['parent_run'],
        'owner_verdict': maybe(owner_verdict_path), 'power_cleanup': power_cleanup,
        'retainer': pin(FULL / 'retain-e47.py'), 'standing_grant': pin(grant),
        'proposal': pin(proposal),
        'root_make_exit_and_frozen_verdict_confirmed': args.final,
        'pending_external_inputs': blockers,
        'output_relative': 'docs/adr/experiments/0462-qualification',
        'qualification_relative': 'docs/adr/experiments/0462-qualification.json',
        'inventory': maybe(inventory_path), 'source_review': maybe(review_path),
        'cold_saved_root': str(cold), 'cold_seed_root': str(seeded),
        'lifecycle_proof': pin(lifecycle), 'prefix': pin(prefix),
        'seed': pin(seed),
        'seed_review': pin(seed_review), 'artifacts': list(artifacts.values()),
        'notes': ['Only final mode prepares executable retainer configuration, after explicit root frozen-verdict acknowledgement.',
            'This producer never executes the retainer or writes checkout files.',
            'Retainer independently rechecks full success, exact snapshot/runtime/source/native/owner evidence before its first checkout mutation.',
            'Full native packages come from one completed pytest generation; no native recollection.',
            'The current183-source complete cold-saved atomic ledger is retained byte-for-byte as historical E46 regression/parity; it is not the next scientific proposal.',
            'Continuous Q binds the genuine E47 accepted seed exactly as proposal_input and lineage.seed, the selected admitted13point starting-validation-plan as proposal, and the standing full-campaign grant.',
            'The authentic current-source common-store reopening is saved-only13point static admission, not physical validation; earlier and final attempts remain separate.',
            'Continuous API/source fixes, intentional RED cases and fixture failures retain raw streams where available. Huge historical manufactured pytest trees remain at original paths; Q native packages come only from the final same full generation.',
            'Owner proof keeps exact historical absolute paths; all raw lifecycle bytes are retained with original-path hashes.',
            'The later explicit full-campaign request SHA2560ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa authorizes physical launch after passed qualification/publication/preflight and successive correctly qualified E47 episodes without another user prompt. A concrete pinned confirmation/launch-plan binding may be derived directly from that standing authorization; it is not another approval flow. Q remains pre-execution evidence with retained_executed=false.',
            'The qualified first-pair durable stop is a campaign checkpoint, not overall completion; any successor executable still needs correct source/runtime/seed qualification and a distinct unconsumed execution right.']}
    save(config_path, config)
    print(json.dumps({'configuration': pin(config_path), 'evidence_index': pin(index_path),
        'artifact_count': len(artifacts), 'pending': blockers, 'ready_for_retention': args.final,
        'retainer_executed': False}, indent=2))


if __name__ == '__main__':
    main()

"""Prepare external E47 retention operands; never run the retainer or edit repo.

Draft mode is safe during Make. Final mode requires the root's explicit frozen
verdict acknowledgement and completed successful same-directory Make evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
FULL = ROOT / 'qualification'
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
    args = parser.parse_args()
    assert not args.final or args.root_frozen_verdict_confirmed
    suffix = args.label or ('final' if args.final else 'prepared')
    assert suffix and suffix.replace('-', '').replace('_', '').isalnum()
    index_path = FULL / ('failure-evidence-index-' + suffix + '.json')
    config_path = FULL / ('retention-config-' + suffix + '.json')
    assert not index_path.exists() and not config_path.exists()
    inventory_path = FULL / 'inventory-final.json'
    review_path = FULL / 'source-api-review.json'
    cold = ROOT / 'optimization/cold-final-03'
    seeded = FULL / 'real-seed-03'
    lifecycle = ROOT / 'lifecycle/qualified-03/proof.json'
    cold_result = json.loads((cold / 'result.json').read_bytes())
    seed_result = json.loads((seeded / 'result.json').read_bytes())
    assert cold_result['passed'] is seed_result['passed'] is True
    assert seed_result['proposal'] == pin(cold / 'proposal/proposal.json')
    blockers = []
    for path in (inventory_path, review_path, FULL / 'result.json', FULL / 'after.json'):
        if not path.is_file():
            blockers.append(str(path))
    sleep_started = FULL / 'sleep-inhibitor-full-01/started.json'
    sleep_finished = FULL / 'sleep-inhibitor-full-01/finished/result.json'
    if sleep_started.is_file() and not sleep_finished.is_file():
        blockers.append(str(sleep_finished))
    full_result = None
    if args.final:
        assert not blockers, blockers
        before = json.loads((FULL / 'before.json').read_bytes())
        after = json.loads((FULL / 'after.json').read_bytes())
        full_result = json.loads((FULL / 'result.json').read_bytes())
        assert before == after and full_result['frozen_checkout'] is True and full_result['exit_code'] == 0
        for name, sha in full_result['log_sha256'].items():
            assert pin(FULL / name)['sha256'] == sha
    artifacts = {}

    def add(path, group, label=None):
        path = Path(path)
        if not path.is_file() or path.is_symlink():
            return
        assert not any(p.is_symlink() for p in path.parents)
        label = label or str(path.relative_to(ROOT)).replace('/', '__')
        assert '/' not in label and '/' not in group
        value = {'group': group, 'label': label, 'source': pin(path)}
        assert (group, label) not in artifacts or artifacts[(group, label)] == value
        artifacts[(group, label)] = value

    def tree(path, group):
        for p in sorted(path.rglob('*')):
            if '__pycache__' not in p.parts and '.pytest_cache' not in p.parts:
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
    for extra in (
        {'name': 'prospective-continuous-bridge-focused-01', 'result': '36 passed, 1 failed on future candidate, not frozen first181', 'cause': 'Artificial analytic fixture reached represented burn-duration domain; test-only duration/epoch correction preceded focused03 with41passes. Future bridge remains unqualified with explicit parent-check/validation/terminal blockers.', 'evidence': 'continuous-development/delivery-01/failure-manifest.json', 'raw_stdout_retained': True},
        {'name': 'learning-policy-benchmark-first-priority-request', 'result': 'Finite saved-only benchmark completed, requested nice19 was not applied', 'cause': 'Sandbox reported nice: setpriority: Operation not permitted; initial process remained nice0. Independently retained escalated read-only run02 verified nice19 and identical12policy scores. This was not an approval rejection or a scientific run.', 'evidence': 'qualification/learning-policy-benchmark-01/replay.stderr', 'raw_stdout_retained': True},
    ):
        if (ROOT / extra['evidence']).is_file():
            attempts.append(extra)
    for attempt in attempts:
        path = ROOT / attempt['evidence']
        attempt['descriptor'] = pin(path)
    index = {'schema': 'ariadna-e47-retention-failure-evidence-index-v1',
        'scope': 'Known retained development/diagnostic attempts; summaries are explicitly distinguished from verbatim process logs. This is not a universal conversation transcript.',
        'source_provenance': 'Final source measured in dirty worktree based on full/before.json head; no claim that implementation existed in that base commit.',
        'attempts': attempts, 'full_result': full_result, 'full_make_pending': not args.final,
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
    config = {'repo': str(REPO), 'full': str(FULL), 'ready_for_retention': args.final,
        'root_make_exit_and_frozen_verdict_confirmed': args.final,
        'pending_external_inputs': blockers,
        'output_relative': 'docs/adr/experiments/0460-qualification',
        'qualification_relative': 'docs/adr/experiments/0460-qualification.json',
        'inventory': maybe(inventory_path), 'source_review': maybe(review_path),
        'cold_saved_root': str(cold), 'cold_seed_root': str(seeded),
        'lifecycle_proof': pin(lifecycle), 'prefix': pin(ROOT / 'custody/prefix-verdict.json'),
        'seed': pin(REPO / 'docs/adr/experiments/0460/observed-e46.json'),
        'seed_review': pin(seeded / 'seed-review.json'), 'artifacts': list(artifacts.values()),
        'notes': ['Only final mode prepares executable retainer configuration, after explicit root frozen-verdict acknowledgement.',
            'This producer never executes the retainer or writes checkout files.',
            'Retainer independently rechecks full success, exact snapshot/runtime/source/native/owner evidence before its first checkout mutation.',
            'Full native packages come from one completed pytest generation; no native recollection.',
            'Complete cold-final03 atomic ledger is retained byte-for-byte.',
            'Owner proof keeps exact historical absolute paths; all raw lifecycle bytes are retained with original-path hashes.',
            'The later explicit full-campaign request SHA2560ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa authorizes physical launch after passed qualification/publication/preflight and successive correctly qualified E47 episodes without another user prompt. A concrete pinned confirmation/launch-plan binding may be derived directly from that standing authorization; it is not another approval flow. Q remains pre-execution evidence with retained_executed=false.',
            'The qualified first-pair durable stop is a campaign checkpoint, not overall completion; any successor executable still needs correct source/runtime/seed qualification and a distinct unconsumed execution right.']}
    save(config_path, config)
    print(json.dumps({'configuration': pin(config_path), 'evidence_index': pin(index_path),
        'artifact_count': len(artifacts), 'pending': blockers, 'ready_for_retention': args.final,
        'retainer_executed': False}, indent=2))


if __name__ == '__main__':
    main()

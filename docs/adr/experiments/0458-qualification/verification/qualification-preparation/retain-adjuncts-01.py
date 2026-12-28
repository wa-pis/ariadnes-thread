"""Retain completed ADR0458 verification facts; never replay a receipt or science."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil

BASE = Path('/Users/agrudin/ariadna/e46-recovery-20261228')
REPO = Path('/Users/agrudin/dev/my/ariadna')
OUT = REPO / 'docs/adr/experiments/0458-qualification'
Q = REPO / 'docs/adr/experiments/0458-qualification.json'
PIN = 'af71f3cfbc70b3737cc8e80daaa3b0a12034e70a0d7b69dadf8baa0a9520928d'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def descriptor(path: Path) -> dict[str, object]:
    return {'path': str(path.relative_to(REPO)), 'bytes': path.stat().st_size,
            'sha256': sha(path)}


def main() -> None:
    assert sha(Q) == PIN
    replay = json.loads((BASE / 'qualification-replay-01.json').read_bytes())
    assert replay['qualified'] is replay['artifact_valid'] is True
    assert replay['qualification_sha256'] == PIN
    assert replay['claims_unchanged'] is True and replay['scientific_imports'] == 0
    assert replay['retained_mission_dispatch'] is False
    assert replay['retained_audit_claim_consumed'] is False
    assert (BASE / 'qualification-replay-01.stderr').stat().st_size == 0
    summary = json.loads((OUT / 'suite-summary.json').read_bytes())
    assert summary['raw_make_result']['checkout_and_index_identical'] is True
    assert summary['same_full_make_and_live_pytest_generation'] is True
    target = OUT / 'verification'
    assert not target.exists()
    selected: list[tuple[Path, Path]] = []
    for name in ('qualification-replay-01.json', 'qualification-replay-01.stdout',
                 'qualification-replay-01.stderr', 'retainer-02.stdout',
                 'retainer-02.stderr', 'full-launch-02.json',
                 'full-observer-02.stdout', 'full-observer-02.stderr'):
        selected.append((BASE / name, target / name))
    for name in ('source-api-review.md', 'all-production-sources.json', 'review-descriptor.json'):
        selected.append((BASE / 'independent-source-review' / name, target / name))
    for folder in ('qualification-preparation', 'qualification-metadata-review'):
        for source in sorted((BASE / folder).rglob('*')):
            assert not source.is_symlink()
            if source.is_file():
                selected.append((source, target / folder / source.relative_to(BASE / folder)))
    public = REPO / 'docs/adr/experiments/0458-recovery-public-evidence'
    assert not public.exists()
    for name in ('scientific-loss-assessment.md', 'inventory-summary.json',
                 'accepted-corrections-log-table.json', 'accepted-pair-and-backup-observation.json',
                 'last-monitor-excerpt.json', 'controller-event-excerpts-v2.json',
                 'observation-excerpts-v2.json', 'claim-path-excerpts.json',
                 'public-evidence-manifest.json', 'public-adjunct-manifest.json',
                 'inventory-file-manifest-final.json'):
        selected.append((BASE / 'evidence_inventory' / name, public / name))
    for source in sorted((BASE / 'host').iterdir()):
        selected.append((source, public / 'host' / source.name))
    registry = Path('/Users/agrudin/ariadna/e46-state/claims')
    selected.append((registry / '0baecce3d373af8842fda44e741c18a8cfe40d852a9fca50f3a327a9a993f71d-run.claim',
                     public / 'consumed-parent-run-claim.json'))
    records = []
    for source, dest in selected:
        assert source.is_file() and not source.is_symlink() and not dest.exists()
        pin = sha(source)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        assert sha(dest) == pin == sha(source)
        records.append({'original_path': str(source), **descriptor(dest)})
    result = {'schema': 'ariadna-e46-implementation-verification-index-v1',
        'qualification': descriptor(Q), 'suite_summary': descriptor(OUT / 'suite-summary.json'),
        'source_review': descriptor(OUT / 'source-api-review.json'),
        'focused_artifact_manifest': descriptor(OUT / 'focused-artifacts.json'),
        'full_make_passed': True, 'guarded_receipt_qualified': True,
        'outer_guarded_replay_exit_code': 0,
        'outer_exit_scope': 'Actual completed subprocess wrapper, recorded in caller tool result',
        'claims_unchanged_in_replay': True, 'scientific_imports_in_replay': 0,
        'native_packages_recollected': False, 'replay_repeated': False,
        'qualification_rewritten': False, 'retained_mission_dispatched': False,
        'physical_validation': False, 'target_closure': False,
        'qualification_checkout': 'Frozen dirty worktree based at16c64a2; exact source pins qualified',
        'resources': {'full_make': summary['aggregate_make_resources'],
                      'guarded_replay': {k: replay[k] for k in ('elapsed_s', 'cpu_s',
                          'maximum_resident_set_size_bytes', 'rss_definition')},
                      'retention': 'Not separately measured; no metric inferred'},
        'public_evidence_scope': 'Selected public reconstruction and immutable manifests; filtered public exports remain at their permanent origin. No original lost physical raw files are reconstructed.',
        'supplementary_files': records}
    with (OUT / 'verification-index.json').open('x') as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True) + '\n')
    assert sha(Q) == PIN
    print(json.dumps({'retained_files': len(records), 'qualification_sha256': PIN,
                      'replayed': False, 'native_calls': 0}))


if __name__ == '__main__':
    main()

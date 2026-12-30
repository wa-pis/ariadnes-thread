"""Copy completed first E47 evidence; no scientific dispatch or checkout edits."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess

ROOT = Path('/Users/agrudin/ariadna/e47-science-20261230/first-01')
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
OUT = ROOT / 'publication/docs/adr/experiments/0461-first-correction'
ORIGINS: dict[str, str] = {}

def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def read(path: Path) -> dict:
    return json.loads(path.read_bytes())

def put(path: Path, value: object) -> None:
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')

def copy(source: Path, target: Path) -> None:
    assert not target.exists()
    for path in ([source] if source.is_file() else [source, *source.rglob('*')]):
        assert not any(p.is_symlink() for p in (path, *path.parents))
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, target)
    else:
        shutil.copyfile(source, target)
    for original in ([source] if source.is_file() else source.rglob('*')):
        if original.is_file():
            copied = target if source.is_file() else target / original.relative_to(source)
            ORIGINS[str(copied.relative_to(OUT))] = str(original)

def main() -> None:
    assert not OUT.exists()
    assert subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD']).strip() == b'a2a52af1c1c937c28312ec55d1be302c961b2bcc'
    assert not subprocess.check_output(['git', '-C', str(REPO), 'status', '--porcelain=v1', '--untracked-files=all'])
    producer = WORK / 'continuous-development/delivery-02/src/space_nav/research_e47/parent_check.py'
    receipt = ROOT / 'parent-check-01/receipt.json'
    assert sha(receipt) == '69adec6852817d1a5c7d309b79527bb859959b9bc9517dac579d19bbaa26883c'
    checked = runpy.run_path(str(producer), run_name='retention_definitions_only')['validate'](read(receipt), parent=ROOT / 'run')
    countersign = ROOT / 'parent-check-independent-review-01/countersign.json'
    assert sha(countersign) == '9bfadd2496e892b010d3e578d1018c2194e0a6099bb793a967b1c17c85c5ae8c'
    review = read(countersign)
    assert review['verdict'] == 'PASS' and all(review['checks'].values())
    assert checked['summary']['accepted_steps'] == 1 and not checked['summary']['orbit_closure']
    assert read(ROOT / 'exit-verification-01/result.json')['returncode'] == 113
    OUT.mkdir(parents=True)
    for name in ('archive-01', 'parent-check-01', 'parent-check-independent-review-01', 'archive-independent-review-02', 'supervisor', 'sleep-inhibitor-01', 'monitoring', 'exit-verification-01'):
        copy(ROOT / name, OUT / name)
    for path in sorted(ROOT.iterdir()):
        if path.is_file():
            copy(path, OUT / 'execution-scripts-and-streams' / path.name)
    copy(producer, OUT / 'scripts/parent_check.py')
    copy(WORK / 'release-01', OUT / 'publication-and-preflight')
    for name in ('first-t2-endpoint-defect-01', 'first-actual-t2-comparison-01'):
        copy(WORK / 'qualification' / name, OUT / 'diagnostics' / name)
    for name in ('request.json', 'qualification.json', 'base.json', 'initial.json', 'result.json', 'process.json', 'events'):
        copy(ROOT / 'run' / name, OUT / 'selected-native' / name)
    for case in ('case-00000000', 'case-00000001'):
        for name in ('case.json', 'observation.json', 'resources.json'):
            copy(ROOT / 'run/observations' / case / name, OUT / 'selected-native/observations' / case / name)
    q = read(ROOT / 'run/qualification.json')
    seed = read(REPO / q['lineage']['seed']['path'])
    event = read(ROOT / 'run/events/event-00000000.json')
    observer = read(ROOT / 'supervisor/observer-exit.json')
    spawn = read(ROOT / 'supervisor/worker-spawn.json')
    before = {'T2': seed['baseline']['residual'], 'T3': seed['t3']['residual']}
    report = {'schema': 'ariadna-e47-first-correction-result-v1',
        'measured_revision': review['original_head'], 'qualification_sha256': review['qualification_sha256'],
        'source_count': 181, 'source_digest': review['original_sources_digest'],
        'original_run': str(ROOT / 'run'), 'accepted_corrections': 1, 'rejected_corrections': 0,
        'T2_count': 1, 'T3_count': 1, 'new_attempted_native_arcs': 8798, 'reused_native_arcs': 0,
        'full_refresh_count': 0, 'partial_refresh_count': 0, 'before': before,
        'actual_pair': review['actual_pair'], 'trust_transition': event['transition'],
        'actual_scalar_gains': {role: {unit: before[role][unit] - review['actual_pair'][role]['residual'][unit]
            for unit in ('position_m', 'speed_m_s')} for role in ('T2', 'T3')},
        'fine_forecast': {'position_m': event['proposal']['fine_norms'][0] * 10.0,
                          'speed_m_s': event['proposal']['fine_norms'][1] * 0.0001},
        'model_status': review['model_status'], 'resources': review['resource_receipts'] | {
            'observations': {role: read(ROOT / 'run/observations' / case / 'resources.json')
                for role, case in (('T2', 'case-00000000'), ('T3', 'case-00000001'))},
            'observation_RSS_scope': 'Process-lifetime high-water marks; not separate observation peaks.',
            'full_worker': {'wall_s_between_spawn_and_observer_exit': (observer['time_ns'] - spawn['time_ns']) / 1e9,
                'user_cpu_s': observer['user_cpu_s'], 'system_cpu_s': observer['system_cpu_s'],
                'maximum_rss_bytes': observer['max_rss_bytes'], 'returncode': observer['returncode']}},
        'seam_closed': False, 'actual_unreset_performed': False, 'physical_validation': False,
        'campaign_complete': False, 'continuous_source_qualified': False, 'runtime_suites_rerun': False,
        'archive': read(ROOT / 'archive-01/custody.json'),
        'independent_countersign_sha256': sha(countersign), 'limitations': review['limits'],
        'next_action': 'Qualify a scoped arrival-only measured response before further native work.',
        'producer_sha256': sha(Path(__file__))}
    put(OUT / 'result.json', report)
    members = {}
    for path in sorted(OUT.rglob('*')):
        if path.is_file():
            name = str(path.relative_to(OUT))
            pin = sha(path)
            if name in ORIGINS:
                assert sha(Path(ORIGINS[name])) == pin
            members[name] = {'bytes': path.stat().st_size, 'sha256': pin,
                             'original': ORIGINS.get(name)}
    put(OUT / 'members.json', members)
    for path in OUT.rglob('*'):
        if path.is_file():
            with path.open('rb') as stream:
                os.fsync(stream.fileno())
    for path in [*sorted((p for p in OUT.rglob('*') if p.is_dir()), reverse=True), OUT, *OUT.parents]:
        descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    print(json.dumps({'output': str(OUT), 'members': len(members), 'result_sha256': sha(OUT / 'result.json')}))

if __name__ == '__main__':
    main()

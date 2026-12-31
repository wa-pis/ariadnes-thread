"""Retain immutable independent arithmetic and interruption, never qualification."""
from pathlib import Path
import hashlib
import json
import os
import re

REPO = Path('/Users/agrudin/dev/my/ariadna')
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
OUT = REPO / 'docs/adr/experiments/0465/baseline-evidence'
assert not OUT.exists()
members = []


def copy(source: Path, relative: str) -> None:
    assert source.is_file() and not source.is_symlink()
    raw = source.read_bytes()
    assert not re.search(rb'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|X-Amz-Signature=[a-f0-9]{32,}|[?&](?:sig|token|access_token)=[A-Za-z0-9_%.-]{16,})', raw, re.I), source
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    sha = hashlib.sha256(raw).hexdigest()
    assert target.read_bytes() == raw
    members.append({'path': relative, 'original_path': str(source),
                    'bytes': len(raw), 'sha256': sha})


for folder in ('published-step-independent-check-02', 'published-step-independent-check-03',
               'qualification-stop-independent-review-01', 'qualification-interruption-01'):
    for path in sorted((WORK / folder).iterdir()):
        if folder == 'qualification-stop-independent-review-01' and path.name not in {
                'review.md', 'findings.json', 'report-pins.json', 'launchd-targeted-events.json',
                'launchd-threads.raw.json', 'launchd-threads.stderr', 'launchctl-current.json',
                'launchctl-current.stdout', 'launchctl-current.stderr'}:
            continue
        if path.is_file():
            copy(path, folder + '/' + path.name)
full = WORK / 'numerical-ci-qualification-20261230-02'
for name in ('make.stdout', 'make.stderr', 'before.json', 'started.json', 'child.json',
             'owner-context.json', 'run-full.py', 'supervisor/plan.json',
             'supervisor/observer-start.json', 'supervisor/observer-exit.json',
             'supervisor/cancel-request.json', 'sleep-inhibitor-full-01/started.json'):
    copy(full / name, 'interrupted-full/' + name)
for path in sorted((full / 'sleep-inhibitor-full-01/finished').iterdir()):
    if path.is_file():
        copy(path, 'interrupted-full/sleep-inhibitor-full-01/finished/' + path.name)
for folder, names in {
    'qualification-lifecycle-recovery-design-01': ['design.md', 'report-pins.json', 'input-pins.json'],
    'hosted-ci-and-performance-independent-review-01': ['review.md', 'summary.json', 'report-pins.json',
        'compatible-code-tests-docs-v1.diff', 'compatible-apply-check.json',
        'actual-dev.tool-result.body.parsed.json', 'actual-fix-ci-performance.tool-result.body.parsed.json',
        'jobs-52577645212.tool-result.parsed.json', 'jobs-52577678747.tool-result.parsed.json',
        'jobs-52735143805.tool-result.parsed.json'],
}.items():
    for name in names:
        path = WORK / folder / name
        if path.exists():
            copy(path, folder + '/' + name)
copy(Path(__file__), 'retention-script.py')
index = {'schema': 'ariadna-e47-pareto-baseline-evidence-v1',
         'scope': 'Independent saved-model arithmetic and preserved interrupted qualification; not new Q.',
         'members': sorted(members, key=lambda member: member['path']),
         'physical_integrations': 0, 'claims_consumed': 0,
         'new_selector_qualified': False, 'full_qualification_passed': False}
with (OUT / 'members.json').open('x') as stream:
    json.dump(index, stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write('\n')
print(json.dumps({'files': len(members), 'bytes': sum(member['bytes'] for member in members),
                  'manifest_sha256': hashlib.sha256((OUT / 'members.json').read_bytes()).hexdigest()}))

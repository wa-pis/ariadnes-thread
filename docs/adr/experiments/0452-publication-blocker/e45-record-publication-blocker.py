"""Preserve a rejected Git publication without changing scientific authority."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess

R=Path('/Users/agrudin/dev/my/ariadna')
E=R/'docs/adr/experiments/0452-publication-blocker'
BASE='f78e1ef4ab3d77a6c9d65244a49dd88256b2321e'


def git(*args):
    return subprocess.check_output(['git',*args],cwd=R)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


head=git('rev-parse','HEAD').decode().strip()
remote=git('rev-parse','origin/dev').decode().strip()
assert head=='1bd6e326dcaab3326e6d553d6c5a297d26bb785d'
assert not git('status','--porcelain=v1','--untracked-files=all')
local_paths=set(git('diff','--name-only',BASE,'HEAD').decode().splitlines())
remote_paths=set(git('diff','--name-only',BASE,'origin/dev').decode().splitlines())
q=json.loads((R/'docs/adr/experiments/0452-ignition-qualification.json').read_bytes())
runtime={}
for path in sorted(remote_paths):
    if path.startswith('src/'):
        runtime[path]={'qualified_sha256':q['inputs']['sources'][path],
                       'remote_sha256':sha(git('show',f'{remote}:{path}')),
                       'outside_original_E45_permitted_delta':True}
assert len(runtime)==4
E.mkdir()
for name in ('e45-qualified-push.stdout','e45-qualified-push.stderr','e45-qualified-fetch.stdout',
             'e45-qualified-fetch.stderr','e45-final-staging-verification.json',
             'e45-remote-divergence-independent-review.json'):
    shutil.copyfile(Path('/private/tmp')/name,E/name)
record={
    'schema':'ariadna-e45-qualified-publication-blocker-v1',
    'qualified_local_commit':head,'qualified_snapshot_base':BASE,'fetched_remote_dev':remote,
    'local_only_commits':int(git('rev-list','--count','origin/dev..HEAD')),
    'remote_only_commits':int(git('rev-list','--count','HEAD..origin/dev')),
    'push':{'exit_code':1,'reason':'non-fast-forward; fetch first',
            'stdout_sha256':sha((E/'e45-qualified-push.stdout').read_bytes()),
            'stderr_sha256':sha((E/'e45-qualified-push.stderr').read_bytes())},
    'overlapping_paths':sorted(local_paths&remote_paths),
    'textual_merge_conflicts_proven':False,'merge_attempted':False,
    'remote_runtime_changes':runtime,
    'remote_checkpoint_collector_sha256':sha(git('show',f'{remote}:tests/test_research_checkpoint_native.py')),
    'qualified_checkpoint_collector_sha256':q['collector_source_sha256']['tests/test_research_checkpoint_native.py'],
    'qualification_sha256':sha((R/'docs/adr/experiments/0452-ignition-qualification.json').read_bytes()),
    'qualification_valid_for_local_runtime':True,'qualification_valid_for_combined_tree':False,
    'qualified_publication_complete':False,'source_authority_widened':False,
    'force_push_or_history_rewrite':False,'remote_or_main_changed':False,
    'scientific_model_or_tolerances_changed':False,'E45_3_started':False,
    'automation_status':'PAUSED','decision_needed':
        'Integrate both histories and qualify a new explicitly reviewed four-path compatibility extension; never reuse old qualification as merged-tree authority.',
    'proposed_integration_steps':[
        'Preserve both histories and all prior qualification evidence; integrate current origin/dev without force or history rewrite.',
        'Review the three overlapping paths; preserve remote CI work, existing payload prototype and E45 tests without starting deferred milestone work.',
        'Design a narrow explicit source/API compatibility extension for the four production paths; no wildcard or ignored hash/context gate.',
        'Run relevant focused checks and freeze the actual integrated tree for full portable/live qualification with new collector/runtime pins and manufactured native package.',
        'Create fresh reviewed qualification and separate guarded receipt replay; normal push, actual remote hash verification and merged CI precede reserved E45.3.'
    ]}
with (E/'publication-blocker.json').open('xb') as f:
    f.write((json.dumps(record,indent=2,sort_keys=True,allow_nan=False)+'\n').encode('ascii'))

p=R/'CURRENT_STATE.md';s=p.read_text()
s=s.replace('## Current: E45.2 qualified; E45.3 reserved','## Current: E45.2 locally qualified; publication blocked',1)
s=s.replace('Automation is PAUSED at the E45.3 authorization boundary. The explicit reactivation during E45.2 superseded stale PAUSED wording inside preserved frozen snapshots; this is a new pause.',
'''Publication is blocked: local `1bd6e32` was rejected by `origin/dev`; fetched `0e860d8` contains 30 other commits and four changed runtime modules outside the current narrow source authority. [Blocker/review](docs/adr/experiments/0452-publication-blocker/publication-blocker.json) preserve the refusal and pins. No merge, force push or history rewrite occurred. Automation is PAUSED pending the integration/qualification decision.''',1)
s=s.replace('Next action is the reserved E45.3 decision, not a claim that the trajectory meets its target.',
    'Next action is a reviewed integration and fresh combined-tree qualification decision; E45.3 stays reserved.',1)
p.write_text(s);assert len(s.splitlines())<60

p=R/'openspec/changes/refine-physical-trajectory/tasks.md';s=p.read_text()
s=s.replace('- [x] E45.2:','- [ ] E45.2:',1)
s=s.replace('No E45.3 retained execution during qualification.',
    'Local qualification is complete at `1bd6e32`, but required publication is blocked: origin/dev advanced by 30 commits, including four executable sources outside current compatibility. Preserve this qualification for its exact local tree; integrate and freshly qualify the combined tree under a separately reviewed narrow extension before marking E45.2 complete. No E45.3 retained execution during qualification.',1)
p.write_text(s)

p=R/'openspec/ROADMAP.md';s=p.read_text()
s=s.replace('E45.1 was published at `f78e1ef`. E45.2 is qualified on the frozen working tree:',
    'E45.1 was published at `f78e1ef`. E45.2 is locally qualified on the frozen working tree:',1)
s=s.replace('E45.3 remains reserved/unstarted after qualified publication, requiring its\nseparate execution authorization and preflight; automation pauses here.',
'''Publication of local `1bd6e32` is blocked by 30 newer origin/dev commits,
including four runtime changes outside the current exact source authority.
See [publication blocker](../docs/adr/experiments/0452-publication-blocker/publication-blocker.json).
The combined tree needs explicit compatibility review and fresh qualification;
existing evidence qualifies only its measured local tree. Automation is PAUSED.
E45.3 remains reserved/unstarted and still requires qualified publication,
separate execution authorization and preflight.''',1)
p.write_text(s)

p=R/'docs/adr/0452-design-accepted-ignition-rebaseline.md';s=p.read_text()
s=s.replace('E45.2 qualified on the frozen working tree based at that revision, with the fresh receipt and independent reviews below.',
    'E45.2 locally qualified on the frozen working tree based at that revision; local commit `1bd6e32` is preserved, but publication is blocked by advanced origin/dev and does not qualify a merged tree.',1)
s+='''

### Publication blocker — 2026-12-24

Local qualified commit `1bd6e326dcaab3326e6d553d6c5a297d26bb785d` was
created with a clean worktree, but normal push to existing `origin/dev` was
rejected (`fetch first`). Fetch found remote
`0e860d850690db991dd342afef86ff899a315836`, 30 commits beyond the shared
`f78e1ef` base. [Original refusal and exact inventories](experiments/0452-publication-blocker/publication-blocker.json)
and [independent static review](experiments/0452-publication-blocker/e45-remote-divergence-independent-review.json)
preserve the distinction between local numerical qualification and publication.

Remote changes affect four production files: central response/trial deadlines
and portable campaign locking. They all fall outside the four original E45
compatibility paths. The checkpoint collector and CI/test inventory also
differ. No physical-formula change was observed in those four diffs, but that
does not establish exact-source qualification. The existing receipt must
refuse a combined tree, and its pins or review flags must not be silently
rewritten to make it pass. Three overlapping changed paths are potential
merge conflicts, not proven conflicts: no merge has been attempted.

E45.2 therefore remains open at its required publication gate. Automation
stays PAUSED. The proposed next decision is coordinated integration preserving
both histories, explicit narrow compatibility review for the four production
paths and changed collector, focused checks, new frozen full qualification and
current manufactured evidence, then a fresh receipt, ordinary push and actual
remote/merged-CI verification. Preserve both old evidence and remote work;
do not force-push, rewrite history, replay consumed phases or start E45.3.
This proposal changes no physical model, tolerances or mission target and
does not itself authorize integration or retained scientific execution.
'''
p.write_text(s)

p=R/'docs/adr/README.md';s=p.read_text()
s=s.replace('E45.2 qualified: frozen full suites and full-volume manufactured native package, guarded receipt replay and source/API review pass; E45.3 retained run reserved/unstarted.',
    'E45.2 locally qualified; publication blocked by advanced origin/dev with different executable pins. Combined-tree integration/qualification needs review; E45.3 reserved/unstarted.',1)
p.write_text(s)

p=R/'AGENTS.md';s=p.read_text()
needle='## Git\n\n'
assert needle in s
s=s.replace(needle,needle+'- Before expensive qualification, query the actual remote branch read-only and record its hash; cached `origin/dev` alone is not evidence that the remote is current. Recheck before publication. If it advanced, preserve both histories and qualify the integrated executable tree rather than carrying an old receipt across changed source pins.\n',1)
p.write_text(s)
print(json.dumps({'publication_blocker_recorded':True,'local_qualified_commit':head,'remote_dev':remote,
                  'remote_only_commits':record['remote_only_commits'],'runtime_paths':len(runtime)}))

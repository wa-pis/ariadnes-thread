"""Update current project documents only after successful cold receipt replay."""
from __future__ import annotations

import json
from pathlib import Path
import shutil

r = Path('/Users/agrudin/dev/my/ariadna')
e = r/'docs/adr/experiments/0452-qualification'
replay = json.loads(Path('/private/tmp/e45-final-qualification-replay-result.json').read_bytes())
assert replay['qualified'] and replay['science_imports'] == 0 and replay['claims_unchanged']
for name in ('e45-final-qualification-replay-result.json', 'e45-final-qualification-replay.stdout',
             'e45-final-qualification-replay.stderr'):
    shutil.copyfile(Path('/private/tmp')/name, e/name)

p = r/'docs/adr/0452-design-accepted-ignition-rebaseline.md'
s = p.read_text()
old = '- Implementation/verification: E45.1 design published at `f78e1ef`; E45.2 implementation/qualification in progress, not qualified. E45.3 retained execution remains unstarted/reserved. This record supplies no dispatch authority.'
new = '- Implementation/verification: E45.1 design published at `f78e1ef`; E45.2 qualified on the frozen working tree based at that revision, with the fresh receipt and independent reviews below. E45.3 retained execution remains unstarted/reserved and requires its separate execution authorization. This record supplies no dispatch authority.'
assert old in s
s = s.replace(old, new)
s += '''

### E45.2 implementation and qualification — 2026-12-24

The maintained optional `--ignition-rebaseline` entry now uses typed plan-bound
accounting at the original dispatch boundaries, an explicitly admitted immutable
origin3, bounded per-ordinal capture and streaming independent audit. Legacy
defaults, authorities, scientific helpers, model, profiles and gates remain
unchanged. The [pinned source/API review](experiments/0452-qualification/source-api-review.json)
binds all 164 current runtime sources and the narrow four-file legacy delta;
152 old sources remain unchanged and eight ignition modules are new.

Both required full lanes passed on the same frozen working tree based at
`f78e1ef`, including its then-uncommitted E45.2 implementation. Portable:
**11,755 passed, 45 opt-in historical-environment checks skipped, 531 deselected**.
Live: **531 passed, 11,800 deselected**, no skips. Both exited zero without
interruption. All four snapshots match across **3,884 nonignored files**,
Git status and HEAD; independent review confirms all 571 runtime/test files
still match the tested bytes. [Original logs, snapshots and resources](experiments/0452-qualification/full)
and the [suite summary](experiments/0452-qualification/suite-summary.json) retain
the measured worktree provenance. Live elapsed/CPU: 1,268.90 / 1,220.25 s,
maximum RSS 1,266,319,360 bytes; portable: 5,947.09 / 5,894.49 s,
maximum RSS 1,847,443,456 bytes (Darwin `wait4` usage).

The live lane executed the full manufactured controller **once** in the actual
pinned native engine: 8,796 controller arcs, 17,590 primitive controls and nine
origin lifecycle challenges. Both profiles completed their 4,398 arcs;
first error is null. Maximum segment ballistic discrepancy is
0.00021316487702076358 m. Maximum T2/T3 profile differences are
0.009088955585391823 m, 2.0618730823235526e-11 m/s and
9.094947017729282e-13 kg. These are manufactured qualification measurements,
not real-mission errors. Native collection elapsed/CPU: 367.763 / 362.629 s,
maximum process RSS 1,053,458,432 bytes. SPICE query counts were not measured.

The [controlled archive descriptor](experiments/0452-qualification/controlled-evidence.json)
retains the original 884,274,695 compressed bytes in 14 lossless parts, with
SHA256 `9fafe125159d44e61a9352cb1f11f9b437c04f075af921d76a6db09eb34c35ec`.
Its authenticated manifest indexes 211,107 files. The archive is not re-tarred.
The [fresh E45 qualification](experiments/0452-ignition-qualification.json)
binds this evidence, current executable/runtime inventories, frozen inputs,
raw prior-E43 conditional bridge, full-test flags and reviewed source delta.
An [isolated guarded receipt replay](experiments/0452-qualification/e45-final-qualification-replay-result.json)
authenticates all parts/members and independently reconstructs the controlled
verdict through the maintained receipt API. All four scientific import roots
are forbidden; no scientific imports, native run, SPICE query, retained audit
claim, preflight or mission dispatch occurs. Existing E45 claims stay unchanged.

All 17 available focused-attempt logs, including earlier failures, are retained
under [focused](experiments/0452-qualification/focused). The last pre-full failure
was an artificial missing-proof fixture retaining three records for four
attempts; its `EpochCaptureError` handler now preserves the fourth attempt.
Production flight already retained it. The corrected targeted refusal/static
admission passed (2 tests, 480.85 s); full-lane success subsequently covers the
corrected code. Earlier pytest-708/724 temporary trees were no longer present
before retention; their original logs remain, and absent raw trees are not
claimed as archived. Unmeasured earlier CPU/RSS remain unknown.

[Independent full-suite review](experiments/0452-qualification/reviews/e45-full-suite-independent-review-01.json),
[source review](experiments/0452-qualification/reviews/e45-independent-source-review-02.json)
and [publication verification](experiments/0452-qualification-verification.json)
keep artifact validity, process success and scientific limitations separate.
Documentation/evidence publication changes no qualified runtime/test bytes;
successful full lanes and the native controlled package were not rerun.

**E45.3 remains reserved/unstarted.** Qualified commit/push and actual remote
verification must precede its separate execution authorization and exact
preflight. Automation is paused at that authorization boundary; the earlier
PAUSED text preserved in test snapshots was historical, superseded by explicit
reactivation during qualification. This new pause does not rewrite it.
`physical_validation=false`, `target_closure=false`; M3/task 3.9 remains open.
The last accepted case30 seam is unchanged at
14,393,288,539.423601 m / 978.8658704760733 m/s.
'''
p.write_text(s)

p = r/'openspec/changes/refine-physical-trajectory/tasks.md'
s = p.read_text(); assert '- [ ] E45.2:' in s
s = s.replace('- [ ] E45.2:', '- [x] E45.2:', 1)
s = s.replace('No E45.3 retained execution during qualification.',
    'Verified: portable 11,755 passed / 45 historical skips; live 531 passed; all 3,884 frozen files/status/HEAD unchanged; 8,796 manufactured controller arcs, 17,590 primitive and nine origin controls; separate guarded receipt replay and independent source/suite reviews passed. Fresh receipt and immutable logs/parts retained under ADR0452. No E45.3 retained execution during qualification.', 1)
p.write_text(s)

p = r/'openspec/ROADMAP.md'
s = p.read_text().replace('Updated: 2026-12-23.', 'Updated: 2026-12-24.', 1)
old = '''E45.1 was published at `f78e1ef`. E45.2 implementation/qualification is in progress,
including separate plan-bound research accounting beyond unchanged legacy
32-arcs/evaluation and 228-total limits, immutable slot3 reuse and bounded
ordinal evidence. Full-volume cold/controlled qualification and both frozen
full lanes are still required before any reserved retained run. No new reverse,
arrival burn, optimizer or resumed E41 is selected. M3/task 3.9 remains open.'''
new = '''E45.1 was published at `f78e1ef`. E45.2 is qualified on the frozen working tree:
11,755 portable passes (45 opt-in historical skips), 531 live passes and all
3,884 files/status/HEAD unchanged. Separate plan-bound accounting preserves
legacy 32-arcs/evaluation and 228-total limits. The full manufactured native
package has 8,796 controller arcs, 17,590 primitives and nine origin controls;
its authenticated lossless archive and fresh source/API receipt pass separate
guarded cold replay. See [qualification](../docs/adr/experiments/0452-ignition-qualification.json)
and [verification](../docs/adr/experiments/0452-qualification-verification.json).
E45.3 remains reserved/unstarted after qualified publication, requiring its
separate execution authorization and preflight; automation pauses here.
No new reverse, arrival burn, optimizer or resumed E41 is selected.
This establishes implementation qualification, not physical accuracy or
target closure. M3/task 3.9 remains open.'''
assert old in s; p.write_text(s.replace(old, new))

p = r/'docs/adr/README.md'
s = p.read_text(); old = 'E45 design reviewed: fresh case30/31 forward halves, unchanged gates, explicit full-scale qualification prerequisites; implementation and retained run unstarted.'
assert old in s; p.write_text(s.replace(old, 'E45.2 qualified: frozen full suites and full-volume manufactured native package, guarded receipt replay and source/API review pass; E45.3 retained run reserved/unstarted.', 1))

p = r/'CURRENT_STATE.md'
s = p.read_text()
start = s.index('## Current:'); end = s.index('## Prior: E40.3')
current = '''## Current: E45.2 qualified; E45.3 reserved

[ADR0452](docs/adr/0452-design-accepted-ignition-rebaseline.md) qualifies the optional maintained ignition-rebaseline entry, plan-bound accounting, immutable origin3 and bounded capture/cold audit. Accepted case30 T2/case31 T3, d0004-t0001, 2000/500 kg, original forces/kernels, commands, dates, target, profiles, TNW and all gates stay fixed.
The [plan](docs/adr/experiments/0452-ignition-plan.json.gz) has 4,398 arcs/profile (8,796 if both complete): original burn, origin1 day ladder, then the original logical transition using each fresh SSB7 into immutable origin3 and a fixed hour ladder. Counts are topology, not quotas. Same-profile burn-prefix/native/domain/carry/mass gates and 10 m / 0.0001 m/s / 1e-6 kg comparisons remain mandatory.
Both full lanes passed on the frozen worktree based at `f78e1ef`: portable 11,755 passed, 45 opt-in historical skips; live 531 passed. All four snapshots agree on 3,884 files/status/HEAD. Qualified runtime/test bytes remain unchanged during publication.
The full manufactured native package executed once: 8,796 controller arcs, 17,590 primitives, nine origin controls; no first error. Maximum T2/T3: 0.009088955585391823 m / 2.0618730823235526e-11 m/s / 9.094947017729282e-13 kg. This is native-engine qualification with artificial dynamics, not real-mission accuracy.
The [fresh qualification](docs/adr/experiments/0452-ignition-qualification.json), 14-part raw controlled archive, prior failures/resources and independent reviews are retained. Separate guarded receipt replay reconstructs the verdict without science imports or consuming retained run/audit claims. [Publication verification](docs/adr/experiments/0452-qualification-verification.json) records final integrity/checks.
E45.3 remains RESERVED/UNSTARTED: after qualified push and actual remote verification, it needs separate execution authorization and exact preflight. No retained mission/SPICE propagation, fit, reverse/arrival or resumed E41 occurred. Prior E41–E44 consumed authorities and evidence remain immutable.
Automation is PAUSED at the E45.3 authorization boundary. The explicit reactivation during E45.2 superseded stale PAUSED wording inside preserved frozen snapshots; this is a new pause.
`physical_validation=false`, `target_closure=false`; M3/task 3.9 remains open. Last accepted case30 seam: 14,393,288.539 km / 978.865870 m/s. Next action is the reserved E45.3 decision, not a claim that the trajectory meets its target.

'''
p.write_text(s[:start]+current+s[end:])
assert len(p.read_text().splitlines()) < 60
print('Updated ADR0452, roadmap, tasks, ADR index and CURRENT_STATE after guarded replay.')

# 0452 — Rebaseline the accepted ignition seam with fixed commands

- Date: 2026-12-23 (Europe/Samara).
- Decision status: accepted under standing in-scope continuation authorization.
- Implementation/verification: E45.1 design published at `f78e1ef`; E45.2 locally qualified on the frozen working tree based at that revision; local commit `1bd6e32` is preserved, but publication is blocked by advanced origin/dev and does not qualify a merged tree. E45.3 retained execution remains unstarted/reserved and requires its separate execution authorization. This record supplies no dispatch authority.
- Scope: E45, M3/task 3.9; fixed `d0004-t0001`, 2000/500 kg, original forces/kernels, TNW, commands, dates, target and scientific tolerances.
- Base revision: `684f8f5a97c3ad73d42d0c178634a27d6c39f77e`, clean and remotely verified before these documentation changes.
- Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e45--rebaseline-the-accepted-ignition-seam), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-rebaseline-the-accepted-ignition-seam-with-fixed-commands), [design](../../openspec/changes/refine-physical-trajectory/design.md#e45--rebaseline-the-accepted-ignition-seam-with-fixed-commands).
- Supersedes: none. Consumed E41–E44 phases, their refusals and their authorities remain immutable.

## Context and constraints

[ADR0451](0451-retain-exact-hour-checkpoint-coast.md) verifies a new one-day
numerical construction for case39: 50 actual arcs, original exact gates and
independent cold audit pass, with maximum T2/T3 position disagreement
0.0044823975240341 m. That is neither a universal native fix nor physical
validation. Case39 was an unaccepted stencil probe; it must not replace the
last accepted control point from [ADR0445](0445-retain-adaptive-seam-correction.md).

The falsifiable question is: **can accepted case30 T2 / case31 T3 provide a
numerically consistent forward ignition baseline using fixed hour checkpoints,
while preserving all exact gates and agreeing with their authenticated
same-profile archived day and ignition states?**

The accepted case30 seam remains 14,393,288,539.423601 m / 978.8658704760733 m/s;
no new propagated value, improved command, mission closure or physical-accuracy
claim is produced here. A trustworthy baseline is a prerequisite to another
response/optimization recipe, not an optimization step itself.

The [design inventory](experiments/0452-ignition-rebaseline-design.json) pins
18 original case30/31 files against ADR0445 retention, full source/context,
profile settings with binary64 words, commands, phase, five epochs and copied
historical state7 references. Their shared trial SHA256 is
`e8a980c426dc52d546cb2ad65c8777d3a643532020dddd027523a344d9d60f78`.
The [compressed static plan](experiments/0452-ignition-plan.json.gz) has SHA256
`1933c97fa912f3f46831abad0c8d7d8de26cd888a133a7f63aa7f40b2e49581d`;
its canonical uncompressed SHA256 is
`dbff439062c31509fc693f2377a61b4736448020b18f11efd1382c0d475da8cb`.
It is a schedule and copied reference inventory, not a trajectory prediction.

## Options considered

- Resume consumed E41 from case39 or another failed native state: rejected;
  it would combine an unaccepted control point, consumed authority and an
  unqualified extended numerical topology.
- Run a long transit directly from a saved day state: smaller dispatch but
  introduces saved-prefix resume and origin/mass lineage machinery. It would
  not qualify a fresh whole-forward baseline for later targeting.
- Recompute the reverse Mars branch or arrival burn: unnecessary to test the
  forward numerical construction; retain their authenticated endpoint as a
  conditional oracle and refuse reuse when its inputs differ.
- Change profiles, forces, target, endpoint words or scientific thresholds:
  outside the fixed contract and not selected.
- Fresh accepted forward halves with a predeclared hour ladder: selected.
  Reuse original propagation/guard/capture machinery, qualify its extended
  lifecycle once and compare full vectors rather than only seam norms.

## Decision and rationale

### Frozen topology and numerical domain

Each profile has one original departure burn, 24 day-coast segments and
4,373 transit-coast segments: **4,398 native attempts/profile, 8,796 only if
both profiles complete**. There are 4,395 whole-hour and two same-hour partial
coast endpoints/profile. These are intrinsic topology counts, not resource
quotas. No artificial wall-time, iteration, memory or disk ceiling is added;
retain cancellation and actual elapsed/CPU/RSS/disk/attempt/return accounting.
SPICE query counts remain unknown unless actually measured.

The original day endpoint is native `(272576, 0x1.2dabd6ab00000p+11)`.
The original ignition is absolute `0x1.db69bbe53b553p+29` TDB seconds since
J2000, native `(276948, 0x1.1e53b55300000p+9)`. The ignition absolute word has
an odd low bit, but its normalized within-hour remainder has an **even**
significand. Static Fraction/bit arithmetic independently confirms every
constructor, segment and contiguous boundary. No generic odd-target extension
is required by these frozen partial endpoints.

Before every further dispatch, the original constructor-equality, native-zero
and projected-word gates remain authoritative. After the original decision
and sealed witness, require the pinned source-domain proof on the actual
saved predecessor: an exact-hour target `(H+1,+0)` has predecessor `(H,p)` where `p==0`
or `binary64(1e-5)<=p<3600`; a partial target `(H,s)` has the same hour,
`0<=p<=s` and the exact even normalized s word. Retain actual adjacent native
keys, rows, ordering and the qualified conditional copy/rollback bridge.
Minimum-step settings alone prove no predecessor domain. Tiny-positive and
generic odd-target counterexamples remain honest refusals. No snap, relabel,
interpolation, time reset, adaptive checkpoint, retry or endpoint shift.

### Fresh state and the original logical origin transition

Start each profile from the original mission initial state, with the original
full-span environment setup, force inventory, guards, TNW and profile words.
Require exact same-profile archived scientific burn-prefix parity before
coasting: name/settings/entry/attempted/complete/native_epochs/end/origin/
checks/history/last_admissible/first_rejected/termination_samples. Bind new
capture/authority metadata separately; do not make changed source metadata
appear byte-identical to the historical engine.

The burn uses original slot0. Install the day origin1 once and reuse it for
all 24 numerical day segments. At the **original logical day boundary**, use
that profile's fresh SSB position as original transit origin3, set new local
position to positive zero3 and carry fresh velocity/mass words unchanged.
This preserves original E37 logical-arc construction, not a saved-state reset.
Require exact actual last/first native key equality and first restored SSB7
word parity, including signed zeros. Install slot3 once; never mutate origin1
into origin3. Within each logical coast, carry prior raw local6 plus mass
word-for-word without subtracting SSB positions, resetting or rebasing.

Bind immutable original position3/zero-velocity3, SSB/J2000 frame, environment,
body and constant-ephemeris identities at installation and before each reuse;
no recreate/replace/update. Qualify any relied-upon native wrapper identity.
All coast mass words stay constant. The helper currently admits only slot1:
new narrow slot3 admission must leave every legacy/default path unchanged.

### Comparisons and conditional saved-right reuse

Require unchanged inclusive **10 m / 0.0001 m/s / 1e-6 kg** T2/T3 agreement
at cutoff and every common checkpoint. At the original day and ignition,
compare each fresh full Cartesian state7 against its own archived case30 or
case31 state with those same gates. Restarting adaptive integration is a
new numerical method; equality of parameter words does not establish equality
of the old uninterrupted coast. No byte-identical coast-history claim.

The saved reverse endpoint is an oracle only after exact controls, phase,
epochs, vehicle/force/kernel context, profile, target and common **frozen T2
cutoff7/coupled mass** admission. Both saved right entries use the same T2
cutoff7, including mass `0x1.58a03268b120ap+9`; T3 must not rebuild its target
from its own forward mass. Fresh T2 burn/mass parity and the unchanged original
mass law must reproduce that common entry7 word-for-word before reuse; T3
keeps its independently propagated forward mass. Original mass-seam and fuel
eligibility checks remain mandatory. Refusal does not trigger a reverse run
or target regeneration.

Historical `_same_context` source hashes differ after legitimate new code.
Authenticate each archive under its original authority, and require a fresh,
explicitly reviewed narrow source/API compatibility receipt binding old and
new inventories, unchanged scientific helpers/settings and permitted capture/
controller changes. An engine-hash whitelist, ignored context mismatch or
E44 qualification substitution does not admit E45.

At actual native ignition, require the fresh coepoch body ephemeris words to
match the corresponding saved right context before reuse. An independent
stdlib-only cold audit reconstructs signed position/velocity seam vectors,
norms, mass seam, reserve and eligibility from actual saved operands, and
compares the old and new same-profile left states. No scientific imports or
native/SPICE/integration in this audit. Preserve the old accepted point;
report a numerical baseline difference, not improvement or target closure.

### Maintained entry, accounting and evidence at full scale

Add a mutually exclusive `--ignition-rebaseline` selector to the maintained
`space_nav.research_native_epoch` saved/inventory/preflight/run/audit entry.
Use fresh E45 method/schema/qualification/claims and current source authority;
leave E42 default, E43 terminal and E44 ladder modes unchanged. E44's fixed
25-segment authority cannot be widened or relabeled.

Legacy `_RefinementBudget` allows at most 32 arcs/evaluation and 228 native
arcs overall. Leave those defaults and tests intact. Introduce explicit typed
plan-bound research accounting at the **same original guard/native dispatch
boundaries**: one control/evaluation per profile, every attempted arc counted
monotonically even on failure, exact admitted ordinal/identity/order, and
rejection of duplicates, omissions, reordered dispatch or attempt N+1. No
counter reset, batching under old caps, monkeypatch or boundary bypass.

Source review identifies scaling defects in literal E44 reuse: filename lexical
order fails from ordinal100; endpoint witness lookup and cold grouping rescan
all previous receipts; `session.evidence()` deep-copies accumulated ledgers at
every arc; all bind scopes and eagerly loaded raw histories accumulate.
E45 must use one active scope and bounded sealed per-ordinal receipt access,
plan-driven numeric ordering and a single-pass cold audit. Keep lossless raw
histories on disk, a compact authenticated T2 endpoint index, and a sealed
ordinal/path/digest/decision/attempt index. The index is an acceleration
structure, not authority without actual files. Validate publication digests
before admission and independently reconstruct the exact index/file set in
the cold audit. Do not retain repeated full ledgers in qualification JSON;
use compact manifests and authenticated compressed raw evidence.

Preserve original decision order: original start/end gates and witness sealing,
then auxiliary proof/capsule/raw publication and endpoint decision, then
cancellation/acceptance before any next dispatch. Preserve the first original
exception through cleanup/publication errors and honest incomplete prefixes,
including absent/null receipts. Indexing must not authorize work after failure.

### One campaign with qualification before reserved execution

E45.1 is saved-byte/source/static design only, reviewed here; no runtime changes
or tests, native imports/calls, SPICE, integration, optimizer or state predictions.

E45.2 must first pass cheap authenticated retained-domain/schedule admission
and an independent exact-rational oracle. Through the actual maintained cold
entry and injected evaluator/data boundary, exercise all 4,398 ordinals/profile:
correct order across 99/100 and larger boundaries, origin transition/carry/mass,
legacy-cap crossing without resets, N+1/duplicate/reorder refusal, constant
active-scope count, bounded receipt copies/reads, exact file/index sets and
failure/cancellation/tamper/custody/source/oracle-coupling prefixes.
Qualify actual pinned Time and both origin lifecycles in controlled native
fixtures, with original source-domain/epoch gates. Full-controller manufactured
thrust/mass-law burn and analytic force-free coasts must remain distinct from
the primitive zero ODE, preserve TNW dependencies and capture native Moon6
against original keys. Freeze these inputs prospectively; never substitute
manufactured physics in the retained mission. The [E45 controlled inputs](experiments/0452-ignition-controlled-inputs.json)
were fixed before native qualification (SHA256
`a00b662a38fd43d11917c1a3075a6c871a38859949383ba620ed55984578c8b1`).
The full controller has 4,398 arcs per profile. Separate Time and auxiliary
zero-ODE controls cover all 4,397 coast segments for each profile, followed
by the original two expected refusals and nine origin lifecycle challenges.
The independent uniform-motion check uses each actual accepted segment's
entry state, exact rational elapsed time, the existing 1 mm / 1e-9 m/s
fixture tolerances and exact coast mass words. It measures the segment
integrator without treating accumulated prior error as its initial condition
error; the unchanged global T2/T3 and saved-reference gates still apply.
Lossless raw operands are stored separately, with bounded ordinal reads and
one manifest-first authenticated archive rather than repeated full ledgers.
Collector source and installed dependency pins remain part of fresh authority. Then focused, frozen complete
portable/live suites, Ruff, strict and independent reviews must pass. Freeze
all nonignored files/status/HEAD through full lanes; retain all failures/logs
outside the checkout until they finish. Commit, push and independently verify
fresh E45 qualification before scientific dispatch.

E45.3 remains **unstarted/reserved**. Only after qualified publication, required
execution authorization and exact input/runtime/resource preflight: one fresh
T2 forward half, then fresh T3 only after complete accepted T2. Stop at original
ignition or first native/domain/guard/prefix/carry/origin/comparison/custody/
compatibility/oracle/cancellation refusal. Run one separate isolated guarded
cold audit. Preserve complete or partial raw evidence, source/claim/resource
receipts and unknown metrics honestly. No retry/resume, new response matrix,
fit, reverse/arrival propagation, target change or consumed-phase replay.

## Consequences and revisit conditions

This measures the accepted command's numerical forward baseline and tests
whether the known endpoint construction scales through the declared transit.
It adds a plan-specific accounting/evidence path, not physical controls. The
hourly schedule's cost is unknown until measured; no runtime estimate is
inferred from E44's 50 arcs. Full fixed-model physical validation, independent
dynamics, continuous safety and target closure remain separate obligations.
M3/task3.9 remains open.

If any exact domain, original predicate, reference compatibility or scientific
comparison fails, preserve that first result and explain the failure before
accepting another recipe. No tolerance relaxation, ad-hoc checkpoint or
automatic repeat. A changed schedule, right-oracle lineage, initial state,
control, profile or physical target requires separately reviewed design.

## Evidence and verification

- Independent [saved-input/Fraction schedule review](experiments/0452-design/static-independent-review.txt): PASS for 18 pins, copied state/context/profile words, common T2 cutoff and all 4,398 segments; actual observed predecessor admission remains prospective.
- Independent [source/API/scale review](experiments/0452-design/source-independent-review.txt): source-feasible with fresh authority, declared slot3 lifecycle, new plan-bound accounting and bounded evidence access; not implementation readiness.
- The original static inventory, review harness/result/stdout/stderr and later display-only path-typo receipt are retained under [0452-design](experiments/0452-design). The reviewer harness passed first time; the later display typo changed no data or calculation.
- The [publication verification](experiments/0452-design-verification.json) records saved/settings/plan pins, independent final reviews, local links/anchors, finite JSON, all 156 unchanged qualified runtime pins, protected history, Ruff/diff and strict OpenSpec. The root publication-check v1 path-key mismatch is retained alongside corrected v2; it was a documentary checker failure with no project-data or scientific mutation. Runtime suites are not rerun for this design-only change. Original frozen E44 qualification remains evidence for its own unchanged implementation only.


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

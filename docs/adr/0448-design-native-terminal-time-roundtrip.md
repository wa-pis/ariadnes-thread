# 0448 — Identify the native terminal-time round trip before a repair

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted under standing in-scope continuation authorization.
- Implementation: E43.1 verified; E43.2 implementation and qualification verified; E43.3 consumed and independently audited in [ADR0449](0449-retain-native-terminal-time-roundtrip.md).
- Scope: E43, M3/task 3.9, fixed `d0004-t0001`, 2000/500 kg and two burns.
- Base revision: `5368cb050cb2be0e905cca6c0f3b22ae09632a50`.
- Related: [ADR0447](0447-retain-native-epoch-refusal-witness.md), [E43 tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e43--identify-the-native-terminal-time-round-trip).
- Supersedes: none. Consumed E41/E42 evidence and exact epoch gates stay intact.

## Context and constraints

E42 captured a day-end native operand +2⁻⁴¹ s above its scheduled
constructor, while both absolute float labels agree. Its subtraction was
exact; that operation did not create the discrepancy. The native predecessor
and terminal-step intermediates are absent. An equality relaxation or another
unchanged endpoint-only run cannot answer where the extra component ULP arose.

Two independent source reviews and selected pinned-kernel disassembly locate
a specific construction path, retained with hashes in the
[design inventory](experiments/0448-terminal-time-design.json):

1. The binding instantiates a native `Time` independent variable and a
   `long double` step. On this qualified osx-arm64 ABI both floating scalar
   types have 53 significand bits; the name implies no extra precision.
2. The fixed-time exact branch computes a scalar final step from the double
   scheduled stop minus the native rollback predecessor, rolls back, performs
   that step and reads the resulting native time. It does not subsequently
   compare that time with the scheduled native constructor.
3. Subtraction constructs and normalizes a split interval, then collapses it
   to a scalar duration. Accepted RK stepping reconstructs a split Time from
   that scalar, adds its components and normalizes again.
4. Exact termination disables step-size control for this final replay. The
   existing adaptive error/min/max validator therefore does not run during
   that replay. This is a backend fact, not a proposed change to the profile.

The falsifiable hypothesis is that **this rounded split-difference → scalar
step → split reconstruction/add-back does not recover the scheduled Time**
for the newly captured predecessor. It is supported by source and binary
structure, not yet by those missing operands. The installed binding's note
also allows minor final deviations; its “exact” option is not a native
component-equality guarantee. Neither observation relaxes Ariadna's gate.

## Options considered

- Accept the shared float label, snap a key/time or reset integration time:
  rejected; this relabels or admits the state instead of constructing it at
  an independently admitted native epoch.
- Change profiles/dependencies or add checkpoints immediately: deferred.
  A short same-hour final segment is a conditional future option, but the
  checkpoint must itself pass the unchanged gate and numerical agreement
  must be requalified. It is not a proven repair. No exposed one-option
  Python setting was found that guarantees the current native target.
- Capture the missing adjacent native keys and independently reconstruct the
  existing terminal sequence: selected as one coherent E43 campaign, reusing
  the maintained entry/recorder/audit rather than a new wrapper chain.

## Decision and rationale

### Preserve original decisions; add the missing witness

E43 keeps all commands, five scheduled words, state/mass carry, full-span
setup order, forces/kernels, TNW, constant origins, T2 settings, sampled guards
and scientific tolerances. It changes no termination branch or integrator.
The last accepted optimization point remains E41 case30. No repair, resumed
fit, optimizer, T3, long transit or reverse Mars branch is part of E43.

Extend the existing optional native-epoch facility, off by default. Stage
references to the last two **actual adjacent native saved keys**, their
ordinals/count, direction and corresponding seven-component row words.
Never look them up through projected float labels or reconstruct a missing
key from such a label. Bind the capsule to current sources/ABI, arc/profile,
origin, incoming state/mass, scheduled stop and exact raw scientific history.
Each scalar snapshot requires the existing native reconstruction equality,
native-zero equality and zero projection. Missing, lossy, changed or
unavailable data remains incomplete.

Additional native proof/replay operations must occur only after that arc's
original end-epoch decision and first witness are sealed. Staging references
must not clone/mutate keys, insert checks, reorder the gate or replace the
original error. Capture/publication errors remain separate and prevent any
later scientific arc. First guard/native/custody failure and cancellation
retain partial evidence and stop. No incomplete endpoint becomes accepted.

Read actual processing settings before dispatch: save frequency must be the
literal integer 1 and seconds-based saving disabled (retain its typed NaN
status without nonfinite JSON). The installed integrator binding has no
minor-step flag getter ([source evidence](experiments/0448-verification/settings-observability.json)).
Keep this flag false and retain a separate **source-pinned builder-argument**
receipt: original full settings, literal false, same returned integrator,
and unchanged factory source that forwards the native keyword. Label native
readback unavailable; do not present this constructor receipt as a getter.
This observation refinement changes no setting or scientific gate. The installed
source saves each accepted step and replaces the final overshoot entry with
the computed end. Qualify this order/count invariant, including colliding
float labels. The penultimate **saved key** is not automatically a directly
observed internal rollback argument: map insertion, getters, by-value parameters,
assignment and copy normalization can differ. Preserve that distinction and
qualify the identity bridge before claiming an internal-operand attribution.

### Reconstruct the source sequence independently

Retain separately the saved native keys and a source-modeled sequence:
scheduled constructor, internal split subtraction, scalar final step,
reconstructed step Time, in-place addition and normalization. Model each
rounding with exact rational nearest/even arithmetic under pinned integer,
ABI and binary assumptions, including the pinned fused multiply-add with
one rounding rather than a rounded multiply followed by an add. Reuse
qualified scalar primitives, but **do not
reuse E42's Python-return-copy subtraction as the internal C++ expression**.
The pinned internal branch and Python-bound return have different copy paths.
Modeled intermediates must never be labeled as native internal observations.

Use the installed Time binding for controlled native comparisons. A fresh
clone's explicit `__iadd__(scalar)` call can exercise the bound in-place
operation; record its mutated object, actual return type and identity
separately. Never mutate a retained history key or assume the return value is
the updated Time. Qualify double/long-double equivalence on this 53-bit ABI
and all constructor/return-copy differences; unavailable parity refuses the
claim. No compiler, new dependency or installed-library modification is
selected. If this path cannot establish the needed semantics, preserve that
limitation and revisit the design before adding another adapter.

The audit reports exact component matches/deltas for each stage and the
observed terminal value, separately from the original gate and the
saved-key/internal-operand bridge. Exact reconstruction matching the last
saved key is source-sequence consistency. Stronger attribution requires the
qualified identity bridge; disagreement or unavailable operands is an honest
unresolved outcome, not grounds for changing a formula or retrying.

### Qualify and execute one new observational recipe

E43.2 extends the actual cold entry and separate stdlib-only auditor with
fresh stage/schema/qualification authority; consumed E42's receipt is only
historical authority and must not be relabeled. Preserve explicit old/new
source identities and `_same_context` checks. Freeze the exact manufactured
challenge inputs before their native execution.

The [manufactured inputs](experiments/0448-native-control-inputs.json) freeze
18 Time and nine zero-derivative terminal controls before native execution.
Qualification covers same-hour and rollover arithmetic, both directions,
near-zero/3,600 boundaries, signed/exact zero, sub-ULP aliases, scalarization,
in-place return behavior, copy normalization, exact and missed add-backs,
missing/ambiguous predecessors, altered saving settings, labels that collide,
original guard/error priority, first-witness exclusivity, custody, cancellation
and tampering. An independent rational oracle checks all source-modeled words.
Controlled native Time challenges and manufactured zero-derivative RKDP87
arcs exercise the installed terminal branch with no ephemeris-backed mission
setup: force the first step to overshoot a prescribed stop so rollback to the
known initial Time is unambiguous. Constant state words must remain exact.
Check the saved/internal bridge and distinguish binding-return copies from
internal arithmetic. These controls are not retained mission trials.

#### Qualification backend refinement after the first controlled refusal

The [first controlled attempt](experiments/0448-qualification/controlled-first/retention.json)
completed all 18 Time controls, then refused the first custom-state simulator
construction before integration. The original RuntimeError and every partial
artifact remain immutable. Installed feasibility code casts custom settings
without `TimeType`, although the binding constructs `<double, Time>`; its
normal constructor invokes that check unconditionally. Deferred integration
or a variational wrapper does not remove it. This is a qualification adapter
failure, not evidence about the mission's missing predecessor.

Two source reviews select a supported realization of the **same frozen
seven-vector zero ODE**, not a feasibility bypass or installed-library patch.
The [v2 manifest](experiments/0448-native-control-inputs-v2.json) preserves all
27 original controls, signed state words, RKDP87, native Time, prescribed
overshoots and exact gates. It pins the old inputs, failed attempt, reviews
and backend sources before any v2 native execution. All controls construct
`propagator.mass` settings for seven explicitly named artificial auxiliary
coordinates and an empty rate-model map; only the nine zero-ODE controls
execute a simulator. Signed coordinates have no physical mass interpretation.
The derivative initializes all seven entries to zero and identity conversions
preserve their words. Normal dimension/finite/feasibility checks stay active.

Retain source-bound literal names/empty-rate arguments, the actual native
settings class and initial-state getter words, and both actual processing
flags false. Names/rates and the state-processor flag have no exposed getter;
do not fabricate one. Pinned defaults imply no result processor. Empty body
settings request no celestial models. The independent pinned-binary
[empty-map review](experiments/0448-qualification/e43-auxiliary-empty-map-binary.txt)
confirms no model query on that selected branch; this is a source reachability
finding, not measured query-count telemetry. The
[independent review](experiments/0448-qualification/e43-auxiliary-independent-review.txt)
conditions acceptance on successful v2 native qualification. Missing or
inconsistent evidence still stops; the failed v1 path is never relabeled.

First perform saved-only admission against authenticated E42 inputs. Then
qualify the actual cold path, controlled native cases, frozen complete
portable/live suites, Ruff and strict OpenSpec. Commit/push the qualified
sources and verify remote HEAD before E43.3. Qualification does not dispatch
retained case39. A failed prerequisite stops; no historical gate is bypassed.

After fresh exact-input/runtime/resource preflight, E43.3 performs one new
original T2 departure and its conditional day coast in the same full-span
environment/order. Exact scientific burn-prefix parity with the authenticated
case39 archive is mandatory before the coast; carry the fresh native state
and mass, never a saved replacement or case30. The new measurement is the
missing native predecessor and terminal sequence, not a second E42 endpoint-only
attempt. Stop after the first original refusal/capture failure or valid day
endpoint. No automatic retry or subsequent correction is authorized.

A single cold audit uses saved JSON only: verify old/new source and input
custody, prefix/carry, raw guard/history, adjacent-key identity and proofs,
source replay and first error, and all partial results. Distinguish process
success, artifact validity, capture completeness, conditional reconstruction,
internal attribution and native gate acceptance. Preserve nonreproduction or
inconsistency honestly. No result admits a failed endpoint or closes M3.

There is no artificial time, iteration, native-arc or storage quota. The two
mission arcs define the question's path, not a resource ceiling. Retain wall,
CPU, RSS, disk/bytes/files and actual control/mission arc counts, separate
stdout/stderr and cancellation. Unknown native ephemeris query counts remain
explicitly unavailable, never inferred from arc counts or filled by a replay.

## Consequences and revisit conditions

This measures the missing saved predecessor and tests an identified upstream
arithmetic mechanism without modifying the physical problem. It can still
fail the identity bridge or fail to reproduce the discrepancy. Such outcomes
remain useful negative evidence. Native endpoint repair, a same-hour checkpoint
or application-owned terminal-step control requires a separate prospective
method and fresh qualification based on the result; neither is adopted here.
The backend's public Python surface exposes whole-simulator integration and
histories, not mutable integrator rollback/final-step hooks. Do not silently
fork forces/RK arithmetic or invoke a reset-time API to bypass that limitation.

E41/E42 remain consumed, and strict seam/orbit closure, full forward T2/T3
confirmation and external physical validation remain open. Standing authority
covers ordinary in-scope implementation and qualified execution of this whole
recipe; pause for required user access/data or a fixed scientific-contract
change, not routine reversible work.

## Evidence and verification

The [design inventory](experiments/0448-terminal-time-design.json) pins saved
inputs, current sources, 13 installed source/binary files, two source reviews
and [selected binary evidence](experiments/0448-source/binary-evidence.txt).
The [native-path review](experiments/0448-source/native-path-review.txt) and
[Time-path review](experiments/0448-source/time-path-review.txt) distinguish
facts, hypotheses, API limits and candidate future repairs.
E43.1 reads sources/binary/data bytes only: zero native imports, SPICE,
integration, optimizer or runtime tests. The [document checks](experiments/0448-verification/checks.json)
verify pins, local file targets, JSON/diff and unchanged runtime sources;
[strict OpenSpec](experiments/0448-verification/strict.stdout) passes.
Independent [design](experiments/0448-verification/independent-design-review.txt)
and [numerical](experiments/0448-verification/independent-numerical-review.txt)
reviews pass, including the saved/internal distinction and fused operation.
The [draft correction record](experiments/0448-verification/document-attempts.json)
preserves the non-scientific line-count failure before any deferred writes.
Runtime suites were not repeated for E43.1. E43.2 is now qualified at the
exact source inventory in its [fresh receipt](experiments/0448-native-terminal-qualification.json),
measured on base `b6d86c637e77c6fb9ffd2410bbc7c8dece285e86` plus the retained
implementation diff. Final artificial checks passed 155 cases; retained
static admission authenticated 151 runtime sources and 27 installed pins
without native/scientific imports. The first custom-state qualification
refusal remains preserved separately; it was not retried or erased.

Supported v2 controls passed all 27 independent checks (18 Time controls,
nine manufactured zero-ODE simulator arcs). The separate cold audit of the
full-suite raw bridge passes with no TudatPy, SPICE, SciPy or NumPy imports.
Its identity bridge is **conditional-lossless-saved-domain**, never direct
internal observation. Each zero-ODE simulator was attempted and returned
once in that qualification lane; the earlier focused v2 lane is separately
retained, not silently counted as zero additional work.

Frozen complete portable qualification passed **11,241** tests, with 42
unchanged opt-in historical skips and 530 live tests deselected; full live
qualification passed **530**, with 11,283 deselected and no skips. All 3,486
nonignored checkout files, Git status and HEAD stayed identical across both
lanes. Outer portable wall/CPU were 3,813.315599/3,773.811725 s, maximum RSS
1,875,460,096 bytes; live wall/CPU were 620.589606/618.843885 s, maximum RSS
1,153,204,224 bytes (Darwin wait4 for each directly awaited pytest process).
[Raw results and snapshots](experiments/0448-qualification/verification/full-complete.json)
and [development failures/reviews](experiments/0448-qualification/development-and-reviews/e43-v2-final-entry-review.txt)
are retained without replacing earlier evidence. Ruff and strict OpenSpec
pass. No successful full lane was repeated on unchanged code.

The recorder remains default-off, and the original witness/error precedes
extra replay. A clone's mutation and `__iadd__` return are separate facts;
actual saved keys are never mutated. Actual save-step/seconds getters are
distinct from source-bound minor-step constructor arguments. Internal
arithmetic and Python-return-copy arithmetic remain separate. This qualification preceded commit/push and independent remote verification.
E43.3 subsequently ran once after fresh preflight; [ADR0449](0449-retain-native-terminal-time-roundtrip.md)
retains its complete source-consistent reconstruction and unchanged refusal. There is no source-sequence attribution, epoch
repair, accepted failed endpoint or M3 closure at qualification completion.

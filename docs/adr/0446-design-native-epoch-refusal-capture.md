# 0446 — Capture the operands behind the exact native epoch refusal

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted under standing in-scope continuation authorization.
- Implementation: not started; E42.2 qualification and E42.3 capture are pending.
- Scope: E42, M3/task 3.9, fixed `d0004-t0001`, 2000/500 kg and two burns.
- Base revision: `15c743fe9530d9d737d5263fbca9b7ff67612946`.
- Related: [ADR0444](0444-design-adaptive-seam-correction.md), [ADR0445](0445-retain-adaptive-seam-correction.md), [E42 tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e42--diagnose-the-exact-native-epoch-refusal).
- Supersedes: none. E41 remains consumed; no repair or continuation is adopted here.

## Context and constraints

E41 accepted `case-00000030`, with a passing current T3 comparison, before
`case-00000039` stopped during the next stencil's T2 day coast. Its
[raw profile](experiments/0445/campaign/observations/case-00000039/pair/left/profile.json)
retains `ValueError: actual native boundary differs from the scheduled constructor`.
The successful departure prefix is preserved, including exact constructor
receipts and the actual seven-component state carried into the coast.
The projected coast endpoint matches its scheduled word. Actual rejected
native operands, difference and individual predicate outcomes are absent.
The exact failed start/end check and underlying cause cannot be attributed
from these saved float labels alone.

The falsifiable question is: **does the selected two-arc invocation reproduce
an exact native epoch refusal, and which original predicate fails for which
losslessly recorded native operands?** The outcome may be nonreproduction
or unavailable capture; neither permits an automatic retry.

Keep the original candidate, lunar initial state, all five scheduled epochs,
vehicle, forces, kernels, TNW law, fixed origins, T2 settings, sampled guards
and scientific tolerances. The archived case39 command and phase, not the
last accepted case30 command, select the diagnostic path. Case30 and its T3
remain the last accepted reference. Do not complete E41's partial response,
create an optimization node or treat this probe as a new accepted trajectory.
Public values remain SI, SSB/J2000, TDB seconds since J2000.

## Options considered

- Relax equality to a rounded label or an offset tolerance: rejected;
  it changes an integrity gate without establishing the hidden discrepancy.
- Restart only the coast from the archived burn endpoint: less native work,
  but changes environment/setup history and cannot alone reproduce the
  original two-arc invocation. Not selected; no fallback to this path.
- Instrument the same departure-then-day-coast invocation: selected, with
  an exact prefix comparison before the coast and first-discrepancy stop.
  This is a new observational recipe justified by missing operands, not an
  extension of the consumed E41 optimization or an attempt to fit the target.

## Decision and rationale

### Preserve the original gate and capture its operands

Use one maintained, private diagnostic recorder at the shared
[exact native epoch check](../../src/space_nav/research_propagation.py).
Default behavior and successful legacy receipts remain unchanged. Preserve
the original constructor, equality, native subtraction, projection, operation
order and exception. The original decision remains authoritative: reject
unless equality is literally `True`, the native difference projects to zero,
the projected epoch is a Python float and its hex word equals the scheduled
word. No epsilon, epoch snapping, key replacement, rescheduling or profile
change is permitted.

Bind each observation to invocation, arc, start/end role, ordinal, scheduled
word, exact command/profile/source/resource identity and incoming state,
mass and origin. Retain the actual and constructed expected native objects'
scalar components, native subtraction object, result types, evaluated values
and each original predicate. Include signed zero and nonfinite/unavailable
status explicitly. Capture earlier shared-engine native-key/start checks
when reached. Preserve an operation exception with reached stages and absent
operands distinguished from a witnessed inequality; do not evaluate native
operations the original path never reached merely to fill a report.

The pinned installed binding exposes `Time.__getstate__()` as full hours
and seconds into the hour. Its C++ member is `long double`; a Python tuple
or pickle comment does not prove losslessness. The existing
[pinned clock qualification](../../tests/test_research_departure_grid_time.py)
checks the osx-arm64 53-bit ABI. Require the current ABI/source identity and,
for each actual, expected and native-difference object, a scalar-component
round trip with `(reconstructed == original) is True` and
`((reconstructed - original) == type(original)(0.0)) is True` before
its zero float projection. Missing, invalid or lossy
components are `capture-incomplete`, never a certified exact time. Use only
validated JSON scalars; do not unpickle untrusted data or change bindings.

A separate stdlib-only cold auditor reconstructs represented component
values using exact rational arithmetic and checks each raw predicate and
binding against the receipt. Check native equality componentwise under the
pinned operator, not through an absolute float label or a mathematical total
alone; this certifies numeric comparison operands, not C++ memory bytes.
Keep the mathematical difference of represented operands distinct from the separately rounded native subtraction object and
its projected value. Never substitute one for the other. Qualify native
rounding/normalization against the pinned source and controlled live oracles;
component equality alone is not evidence that native subtraction is exact.
Any unsupported representation or inconsistent witness refuses admission.

Publish immutable sidecars outside the checkout; no file output on the
unarmed path. Save the first available witness before the original failure
escapes. Capture or publication failures preserve the original error and
separate custody failure, and prevent any scientific-success claim or next
arc. Earlier passing checks and partial raw histories remain available.
No capture error may turn a failed check into success or hide its first error.

### Qualify the actual cold path before scientific dispatch

Implement one reusable diagnostic entry and independent auditor, reusing the
shared native force/integrator/guard engine. Do not fork another propagation
model or build a chain of archive-specific wrappers. First perform saved-only
admission against the [pinned design inputs](experiments/0446-native-epoch-design.json).
Existing E41 engine hashes remain historical identities: instrumentation
changes source identity. Record old and new hashes and an explicit reviewed
observability-only diff; never bypass `_same_context`, rewrite old manifests
or claim the modified engine has the old hash. Force/profile/TNW/native-arc
arithmetic and resource bytes remain unchanged.

Artificial qualification must cover passing checks; equal projected labels
with distinct native values; exact zero and signed zero; differing equality
result types; native difference/projection mismatch; constructor/operation
errors; invalid, missing, lossy and nonfinite components; normalization near
hour boundaries; earlier refusal; first-witness exclusivity; write failure,
cancellation and tampering. Use an independent exact-rational oracle and
controlled pinned native Time challenges. Exercise the real isolated entry,
recorder, original shared gate and separate audit, including prefix mismatch
preventing the coast and no later work after a captured failure. Verify
unarmed behavior and the unchanged scientific payload on artificial native
arcs. Run focused, frozen complete portable/live, Ruff and strict OpenSpec;
retain qualification pins and commit/push before E42.3. Qualification may
use manufactured live arcs, not a new retained case39 capture.

### One selected diagnostic path, then stop

After qualified pushed sources, exact-input/resource preflight and current
ABI/capture admission, execute one new T2 departure and its conditional day
coast in the same full-span fresh environment and original order. Carry the
fresh burn state, mass and native epoch; the archived burn is a comparator,
never a reset. Before coast dispatch, all original gates must pass and the
fresh burn's scheduled/receipt words, local and canonical boundary states,
mass, origins and ordered saved scientific history/guard fields must match
the authenticated case39 prefix exactly. A mismatch stops with both records
preserved. Keep optional capture metadata separate from legacy payloads.

Only then continue to the scheduled day epoch with the same coast settings,
force selection, constant origin rule and no-thrust mass law. Stop at the
first diagnostic/custody/native failure or at the valid day endpoint. No
T3, long coast, reverse Mars branch, Jacobian, optimizer, correction, direct
arrival confirmation or automatic retry is part of E42. Two arcs describe
this question's path, not a campaign resource quota. There is no artificial
wall-time, iteration or storage limit; retain cancellation and actual elapsed,
CPU, disk, query and arc counts, stderr and every attempted partial result.

The independent cold audit distinguishes `epoch-refusal-captured`,
`diagnostic-not-reproduced`, `earlier-native-refused`, `prefix-mismatch`,
`capture-incomplete`, cancellation and process/custody failure. A passing
process/audit attests the record, not epoch acceptance or target closure.
A complete witness can attribute this new occurrence's failed predicate;
nonreproduction does not explain the old refusal. No outcome establishes
harmless rounding, mission infeasibility or a safe repair by itself.

## Consequences and revisit conditions

This can resolve the missing native arithmetic evidence without weakening
integrity or spending a full trajectory on another fit. It repeats only the
selected prefix under a justified new observational recipe. Observation can
still affect execution or the failure may not recur; keep that limitation.
Any repair or resumed correction from case30 requires a prospective design
based on the captured evidence, new qualification and unchanged scientific
gates. The standing authorization covers routine work in this scope; pause
for a change to the fixed scientific contract, unavailable user access/data
or the agreed goal. E42 itself cannot close M3/task 3.9.

## Evidence and verification

E42.1 is documentation and authenticated saved/source inspection only: no
new SPICE, native import, integration, optimizer or runtime test. The
[design record](experiments/0446-native-epoch-design.json) pins selected
case30/31/39 evidence, source/header observations and the consumed result.
Check claims, local links, JSON/diff and strict OpenSpec before design commit.
E42.2 implementation/qualification and E42.3 diagnostic capture remain
unperformed. Source comments are API evidence, not proof of installed binary
behavior or of the cause of the historical refusal.

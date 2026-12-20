# 0425 — Capture TNW operands at the first refusal

Date: 2026-12-20 (Europe/Samara)
Decision status: accepted — design for opt-in research capture
Implementation: E31.9 qualified (focused, portable and full live suites)
Scope / milestone: M3, E31; first-refusal evidence and independent offline diagnosis
Base revision: `c00426243e650292dac791ffc593ca8a67027b54`, clean on `dev`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [capture requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-capture-the-first-tnw-basis-refusal)
Supersedes / Superseded by: none; extends [ADR0423](0423-design-tnw-failure-attribution.md) and leaves [ADR0424](0424-design-synthetic-tnw-stability-screen.md) separate

## Context and constraints

[ADR0422](0422-retain-e31-450-kg-result.md) retained the T2 probe's arrival
orthogonality refusal, but no operands from the failing callback. The two
cutoff controls are different observations. The [saved-only diagnostic](../../src/space_nav/research_e31/tnw.py)
can classify an authenticated snapshot; its v1 envelope pins the old full
guidance source hash. The artificial screen recovers one construction
witness but cannot identify which branch failed in E31.3.

Can we preserve the causal operand chain from one future TNW basis refusal
and reproduce it independently, while leaving its numerical result and
original error intact? Keep the existing norm, separation, unit, dot and
handedness predicates, operation order, thresholds and messages. The two
separately named binary64 tolerances both remain `1e-12`. No alternate
basis from ADR0424, fallback, retiming or continued propagation on failure.

## Options considered

- Re-read bodies or reconstruct the failure from history. A callback can
  see a trial stage absent from accepted history; equal projected epochs do
  not prove identical state or invocation. Reject reconstructed captures.
- Log every evaluation or export a memory-only snapshot after the native
  call returns. Full logging changes cost and evidence volume; waiting for
  unwind can lose the record on native abort. Neither is needed.
- Observe the existing computations in a private, explicitly armed
  callback and publish only its first basis refusal before it propagates.
  Selected: the record preserves evaluated words and remains available to
  offline diagnosis even if the native caller never returns normally.

## Decision and rationale

**Observe once.** Add a private optional recorder to the maintained
[guidance callback and builder](../../src/space_nav/trajectory.py), sharing
one arithmetic path. Arm it only for one admitted research process and
one declared evaluation/powered arc, with its own immutable context.
Ordinary guidance remains disarmed and allocates no trace or output.
On an armed call, take the two existing getter reads exactly once and use
the already validated binary64 six-word tuples and the six actual rounded
subtractions. A small callback-local trace receives the actual norms,
normalized inputs, scaled cross, separation, constructed axes as reached
and short-circuited validation values. Use the same scalar each predicate
already evaluates, for `unit_T/N/W`, `dot_TN/TW/NW` and handedness in
that order; record the first refusal and no later predicate. Do not
recompute a guard for capture or re-run the builder in an exception handler.
Ordinary observation errors invalidate only the trace, never the guidance
result. Successful calls discard the trace and do no file I/O. Count armed
callback invocations per arc from zero, including successful calls; no
state history or persistent per-call log.

The first implementation covers the original **basis builder** refusal
once both finite six-word inputs and six finite relative words exist:
invalid norms, separation, axis unit, pairwise dot and handedness.
Unavailable or invalid getters, nonfinite relative words, an unarmed
setup failure, or a later thrust-map refusal do not qualify as a reproduced
basis refusal. Preserve their original errors and leave evidence absent or
explicitly incomplete. Do not synthesize missing words. If a reached
norm overflows despite finite inputs, preserve its actual nonfinite outcome
as a typed stage value; never admit it as a finite state word. Declare both
position and velocity norms reached before checking either, as in the
original builder.

**Identify the invocation.** Use a distinct `ariadna-tnw-refusal-capture-v1`
envelope carrying the trusted admission ID and digest, run and evaluation
IDs, candidate, canonical command digest and role, actual integrator
profile, arc/burn, central body, callback ordinal, and the callback's TDB
seconds-from-J2000 binary64 label. Record a native time key only if supplied
at that callback; otherwise require `null`. Neither time label claims an
accepted integration step. Bind the readbacks to that same identity, with
separate spacecraft and central-body roles, observed SSB/J2000 in m and
m/s, and actual integration origin and add-back mapping from arc setup.
Verify or keep the recorder disarmed if those roles are not established;
never add back an origin to an already SSB getter. The finite inputs,
relative words and reached arithmetic use canonical binary64 hex including
signed zero. Record the two threshold words, failing predicate and original
exception type and message. Bind the actual instrumented source and pinned
runtime to the trusted admission and the legacy reference/compatibility
qualification. Do not reuse the historical v1 source hash for new code.

**Publish once and fail as before.** Use a fresh run directory and one
exclusive final sidecar of at most 16 KiB, with bounded metadata and a
fixed trace shape. On the first eligible failure only, consume the slot
before attempting the write. Publish complete bytes atomically without
overwriting (exclusive temporary file in the same directory, then a
no-replace publication). The size limit bounds the evidence, not the
propagation budget. A partial temp file is never admissible. Preserve
the original exception type, message and cause through the existing
callback error path even if encoding, I/O or publication fails. No retry,
second capture or continuation. Keep capture status separate from the
trajectory error. If no committed file is available, a normal completion
can attest `not-observed`; interruption or loss before publication leaves
the capture unresolved. The enclosing runner retains its original exit or
signal and stderr and binds a committed sidecar by external SHA-256; a
self-declared digest or a non-admitted file is insufficient.

**Verify offline.** Admit the new envelope independently against trusted
run/source/command/arc identity and its external digest. Reuse the
ADR0423 arithmetic by admitting this envelope separately and passing its
validated words to that diagnostic and its already independent reference.
Leave the legacy v1 admission and archives intact. The cold verifier must
check subtraction, trace prefix, first refusal and exact classifications
without importing the recorder, native path or comparison producer. A
malformed or unexpected record is refused; missing words/stages are
insufficient; unequal reproduced words or guards imply replay mismatch,
never a causal finding. A reproduced refusal can separate represented
geometry, subtraction, construction and evaluation as in ADR0423; it
cannot certify upstream state error, physical closure or mission safety.

## Consequences and revisit conditions

Qualification first uses only artificial getter doubles through the
actual instrumented callback, plus cold independent verification. Require
bitwise identical successful thrust directions with capture off/on; equal
original error type/message/cause on refusals even if the sink fails;
exactly one getter read per body per call; one capture across repeated
labels or failures in an armed process; zero capture before a refusal;
no overwrite or accepted partial file. Cover the two preregistered artificial
T/W witnesses (construction and guard rounding), radial/zero-norm
controls, early stop order, signed zero, missing native time, overlapping
projected labels, stale/swapped identity and edited operands/trace. A
simulated process that exits immediately after the callback refusal must
still leave an auditable committed sidecar after successful publication. Verify immutable historical
receipts plus the required full suites, with live scoped separately and
no capture on the live propagation path during qualification.

A live activation requires a separate, explicit decision after qualification:
name one new diagnostic-only invocation with pinned inputs, source,
profile/burn and a fresh output directory, and audit the result even if
no refusal is observed. No such input is selected or run here. E31.3 is
consumed, remains unattributed, and is excluded from that future activation.
M3/task 3.9 stays open. Automation pauses when an activation decision is needed.

## Evidence and verification

E31.8 reviewed the current callback, validator order, arc origin setup,
ADR0422's documented missing operands and the existing saved-only
admission. Checked local links, diff and strict OpenSpec. Design only:
no source change, runtime test, SPICE, integration, new capture or E31.3
repeat. The design commit skips CI because workflow setup loads SPICE.

### E31.9 offline verification

On 2026-12-20 the maintained callback was exercised with artificial SSB/J2000
body getters. The [offline qualification receipt](experiments/0425-e31-9-offline-qualification.json)
binds the implementation, tests, legacy evidence, both witness outcomes
and the exact admission, sidecar and cold audit from the abrupt-exit test.
The recorder is private, disarmed by default and has no native adapter or
retained-run wiring. The cold entry is
`python -m space_nav.research_e31.tnw_refusal_audit`; it requires a trusted
admission and external digests for that admission and the sidecar. Each
getter repeats the admission digest along with the invocation fields, so
the audit refuses a different run's readback even at the same ordinal and
projected epoch. The current artificial entry admits only SSB with no
add-back; a live arc would require an independently verified arc binding.

| Artificial check | Observed outcome |
| --- | --- |
| Armed/disarmed callback | Identical direction words on success and original exception type, message and cause on refusal. One original read per getter on each call with both inputs available. No output on success. |
| Construction and guard rounding | Both captured their first T/W refusal. The exact dot exceeds the unchanged threshold on the construction witness and stays within it on the rounding witness. The independent audit classifies the two cases separately. |
| Custody and failure | A committed sidecar remained readable after `os._exit(73)` in an artificial child. Failed or occupied publication did not overwrite evidence or mask the original exception. The cold audit withheld attribution for incomplete or mismatched replays and refused untrusted files. |

All 24 focused tests and 109 guidance/legacy checks passed. The full
offline suite passed 10,773 tests with 42 historical skips, matching
its exact collected identities on a frozen checkout. Ruff, link and diff
checks and strict OpenSpec passed. No SPICE, trajectory integration,
real callback capture or E31.3 repeat in the offline verification.
No physical or historical attribution follows.

### E31.9 full live qualification

On 2026-12-20, the complete `make test-live` suite passed: 508 tests, zero
failures or skips, on revision `8d74dae1482461fc551d43f63957a1530bbe647f` in pinned Conda.
The [live qualification receipt](experiments/0425-e31-9-live-qualification.json) binds the
exact collection and JUnit identities, frozen checkout and the same source
and evidence hashes as at offline qualification. The 24 focused and
10,773 portable passes stand without another offline run. The two
direct TudatPy checks of the production TNW basis passed with capture
disarmed, at `rtol=0`, `atol=1e-12` for direction cosines.

SPICE and trajectory integration were used only within the full live
test suite. Real capture was not wired or enabled, E31.3 was not repeated,
and its original refusal remains unattributed. The result qualifies
E31.9; it does not close M3/task 3.9. A distinct diagnostic activation
still needs separate selection and a pinned invocation.

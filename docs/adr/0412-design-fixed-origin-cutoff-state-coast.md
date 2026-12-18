# 0412 — Isolate the departure-cutoff state with a fixed-origin T3 pair

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted design; no retained run authorized
Implementation: E29.43 software-qualified; E29.44 observation pending
Scope / milestone: M3, E29; numerical sensitivity of one unpowered coast
Base revision: `301eaaf4b5c5341a561dd81194d2ff772e5aace9`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [fixed-origin cutoff requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-isolate-the-departure-cutoff-state-at-one-fixed-origin)
Supersedes / Superseded by: none; follows [ADR0411](0411-retain-common-entry-t2-t3-coast-result.md)

## Context and saved observations

The 20.6 m was the distance between two calculated positions at arrival
ignition, after a scheduled 291.287-day coast. It was neither a miss against
Mars nor an error measured against a reference trajectory. The original
[ADR0407](0407-retain-contracting-constant-origin-observations.md) T2 and
[ADR0409](0409-retain-step-only-precision-observations.md) T3 runs changed
the step recipe on the burns and coast. They entered their coasts with
different states and different origins derived from those states.

Use `S2` and `S3` for the canonical archived arrival-ignition states and
`C2` and `C3` for the [ADR0411](0411-retain-common-entry-t2-t3-coast-result.md)
endpoints after both recipes used the archived T2 entry and origin `O2`.
Recomputed from the original binary64 operands:

| Signed comparison | Position norm (m) | Velocity norm (m/s) | Mass difference (kg) |
| --- | ---: | ---: | ---: |
| T3 − T2 at departure cutoff | 0.000611732827313 | 4.59733928144e-07 | −1.14596332423e-10 |
| S3 − S2, old coast endpoint gap | 20.617568826223 | 0.000978752813306 | −1.14596332423e-10 |
| R = C2 − S2, T2 replay | 0 | 0 | 0 |
| D = C3 − C2, change of coast recipe at T2 entry | 0.127734865835 | 6.10216014072e-06 | 0 |
| H = S3 − C3, remainder to archived T3 | 20.744876434483 | 0.000984843887821 | −1.14596332423e-10 |

The seven signed components obey `S3 − S2 = R + D + H` exactly; norms
cannot be added or subtracted to assign contributions. R reproduces the
archived T2 endpoint words, and D passed the numerical agreement gates.
H compares T3 with T3 but still mixes the entry, origin and execution
history. The saved labels match; the historical raw Tudat Time keys are
not retained. These data identify where the disagreement is observed and
rule out a 20.6 m recipe difference **at the tested common entry**. They
do not say how much of H follows from the small difference at cutoff.

## Decision and rationale

Use `fixed-profile-cutoff-state-coast-v1` in the existing research campaign
and independent audit. Hold the T3 coast recipe and O2 fixed. Change only
the archived seven-component cutoff state, including mass. This measures
their joint endpoint effect at that operating point. Each coast has zero
thrust and retains its own mass word; the force model still uses that mass.
Do not reset mass or vary the three input groups separately.

Using saved C3 as the only control would save a coast but would not provide
two fresh native terminal keys or check restart drift. Using the original
T3 origin with the T3 entry changes the coordinate translation at the same
time. Defer an origin-only comparison unless the fixed-origin pair leaves
an unresolved remainder. No new profile, fitting, burn or segment is needed.

### Select the inputs without native work

Authenticate the original 0407 and 0409 outcomes, capsules, selected rows
and repeats with [ADR0410's literal pins](0410-design-common-entry-t2-t3-coast.md#bind-one-immutable-entry-and-both-reference-ends).
Also authenticate the successful 0411 process and independent review, whole
member inventory and digest joins, and the original common-entry rows and
native-time receipt. New SHA-256 pins:

| Retained input | SHA-256 |
| --- | --- |
| [0411 outcome](experiments/0411-common-entry-coast-outcome.json) | `166c070086ba6739bcfc2786337752170245ee74d0de61f655c54a8173677cef` |
| [0411 capsule](experiments/0411-common-entry-coast-evidence.zip) | `84241362d4472b6bd9157ac2df1627c2eff582483acedda68fefb4918e69193a` |
| 0411 `run/records/000000000001.json`, C2 row ID 0 | `0fdc8b48257baedd298cec001d641e1c3961f13f6d61f156efd691139bcd3ce2` |
| 0411 `run/records/000000000003.json`, C3 row ID 1 | `6d0e9bd1d2ec69a7d968cd00fb89d2ec4615bf1347e52fa7f0799036d31b7bd9` |
| 0411 `run/records/000000000004.json`, native-time receipt | `0aa1b336ef42f48086be5af3d8f07cc653625fa62367b88c56119cf7db906954` |

Join candidate, commands, phase, resource/environment inventory, source
and qualification ancestry across the three parents. Recover each cutoff
from the actual departure terminal add-back, canonical boundary 1 and
coast constructor ledger. Bind the archived arrival-ignition reference from
boundary 2, the scheduled end and the projected terminal labels separately.
Never manufacture a past raw Time key from a float label.

| Role | Constant origin | Initial local position (binary64 SI hex, x/y/z) | Velocity and mass |
| --- | --- | --- | --- |
| A, replay control | Archived T2 O2, `origin_ledger.arcs[1]` | `0x0.0p+0` on all axes | T2 cutoff words exactly |
| B, switched entry | Same O2, same origin name and index | `-0x1.a800000000000p-12`, `-0x1.6000000000000p-13`, `-0x1.c000000000000p-12` | T3 cutoff words exactly |

Both schedules use constructor words `0x1.d2d2d78a79c38p+29` (start) and
`0x1.ded3028017aa6p+29` (end), in TDB seconds from J2000. For B, compute
the translation `(O3 + local3) − O2` component by component from exact
binary64 values before encoding the local SI words. The saved `local3`
position is all positive zero. The exact coordinates are representable,
so encoding introduces zero residual; adding O2 back reconstructs the
archived T3 canonical position words. This check is about the saved
handoff, not the earlier rounding when it was written. Preserve the
literal entry words, exact translation/residual and round-trip receipt.
Reject an unexpected operand, epoch, residual, or reconstructed word before
native work. Keep the existing positive-zero rule for the E29.41 method;
only the separate fixed-origin method may admit the authenticated B words.

### Collect only the two coasts after qualification and authorization

Use `precision-fixed-origin-rkdp87-t3-v1` in both roles: initial/max
9.375/2700 s, min 1e-5 s, rtol 1e-14 and original atols
`[1e-6,1e-6,1e-6,1e-9,1e-9,1e-9,1e-12]` SI. Reuse the same fresh
full-span environment per role and shared single-arc machinery with
`burn_id=None`, fixed SSB/J2000 origin O2 and unchanged model, kernels,
native step policy, sampled trajectory guards, and 1e-6 s completion guard.
Check each actual native initial state/mass and start key against the
declared entry. Retain every accepted full-step native-Time difference,
coverage, cap activity, exact local and canonical endpoints, and start/end
offsets. Mass must remain constant in each role.

Attempt A once. Require exact replay of retained C3's local and canonical
endpoint words including mass, projected epoch labels and native start/end
offset words. This is a consistency check against a saved receipt. If A is
invalid or fails replay, preserve the first complete/partial outcome and
stop before B. Otherwise attempt B once. Compare both start and terminal
native Time keys directly in the fresh pair before float conversion. If
they disagree, retain both valid endpoints without a cutoff-effect gate
verdict. There is no terminal interpolation, repeat, retry, extra arc or
research wall-time quota; ordinary native process containment is unchanged.

### Audit the response and remaining discrepancy separately

Let A and B be the fresh canonical endpoints. Compute `K = A − C3`
(replay drift), `P = B − A` (fresh cutoff response) and `J = S3 − B`
(archival residual). From the seven original binary64 SI words, a separate
saved-only audit checks the exact component identities `H = K + P + J`
and `S3 − S2 = R + D + K + P + J`. Report signed component differences
and norms, not a fraction based on subtracting scalar distances. Report
P in both fixed-local and canonical coordinates so that output add-back
rounding is visible. The audit also verifies source pins, role/entry and
replay checks, native comparison receipts, guards, telemetry, attempt
counts and complete/partial process status without invoking the producer's
propagation or verdict functions.

Apply the unchanged inclusive 10 m / 0.0001 m/s / 1e-6 kg gates
independently to P (after the native coepoch check) and to J (only if P
is eligible and the authenticated historical and fresh projected
endpoint labels match). Use the existing exact comparison convention:
square the position/velocity norms from the original words, compare to
the squared existing binary64 thresholds with exact fractions, and use
absolute mass difference. An archival epoch-label mismatch makes J
bookkeeping only. If J passes every group, switching the cutoff reproduces
the archival endpoint within the gates in this setup; a failing J means
the cutoff change alone is insufficient in this setup, even if P is
material. Neither says the cutoff was the sole cause or establishes an
error bound. Separate numerical verdicts from guard and process failures.

## Consequences and verification

E29.43 must first qualify offline admission on the actual archives with
zero native work. Cold artificial and independent-audit tests must cover
exact nonzero translation and round-trip, tampered sources and roles,
control-replay failure that stops before B, incomplete attempts, unchanged
legacy entry enforcement, gate edges, and a native coepoch mismatch
hidden by float rounding. Native artificial oracles cover fixed-origin
nonzero initial state, forces, guards, mass, time and every-step telemetry.
Pin and push the frozen required portable/live tests, Ruff and strict
OpenSpec before separate explicit retained authorization and fresh pinned
admission to E29.44. Preserve all prior evidence and the first outcome.

For this design, a standard-library archive check verified 253 ZIP members
including manifests, six selected/repeat rows, the direct native-time
receipt, binary64 handoff/schedule joins, exact translation and signed
difference identities. Independent read-only reviews checked the archive
operands and [shared propagation path](../../src/space_nav/research_propagation.py).
No SPICE, integration, or runtime changes were made. M3/task 3.9 remain
open, automation stays paused, and the original 1000 m / 0.01 m/s closure
gates and non-adoption flags are unchanged. The pair does not establish
global convergence, a physical truth bound, target closure or mission safety.

## E29.43 implementation and verification

The shared coast machinery now returns the native start and terminal keys
for both fixed-origin T3 roles. The legacy E29.41 path still requires a
zero local starting position and returns only its terminal key. The
existing campaign authenticates all three parent archives, stops before B
on a non-exact A replay, and preserves both endpoints but withholds a gate
verdict if the native epochs disagree. The independent saved-only audit
reconstructs the switch from the original ledgers and reports the cutoff
response and archival residual separately. No dependency, model or gate
changed.

- **Actual archive admission:** the campaign and independent checker passed
  over 104 pinned paths, with no scientific imports, calls or retained
  evaluations. The translated position is exact with zero round-trip
  residual. Both checks also admitted the final qualification capsule
  without native work.
- **Artificial verification:** 134 focused portable tests passed. The full
  lanes include eleven cold cutoff/audit tests, an artificial ordered fresh
  environment check, and three live native artificial cases. They cover
  exact A replay, movement of B, legacy guards, a wrong replay stopping
  before B, a failed B preserving A, exact gate edges, and a forged
  coepoch receipt rejected by independently checking native-time offsets.
- **Required suite:** 10556 portable passed, 42 existing historical
  skips, 493 live passed. The portable shards cover the exact unsharded
  collection; 2319 checkout files, 72 runtime modules and 104 static protected paths stayed pinned. Required execution time was
  852.650 s including any serial retry. Ruff, link/diff checks, and strict
  OpenSpec passed.

The first portable attempt stopped in pytest setup because the requested temporary
parent directory did not exist. Its log is retained; the focused rerun created
that directory and passed without changing test code.

In the initial grouped suite the legacy E28 timeout test exhausted its
0.1 s launch allowance before spawning its worker under contention.
Its original failure, lane report and process receipt are retained. The
same test passed in isolation on the same frozen checkout. The final
counts use that one retry, with the original complete case inventory and
no changed timeout, test, model or scientific tolerance.

[Qualification receipt](experiments/0412-cutoff-state-coast-qualification.json) and
[immutable evidence capsule](experiments/0412-cutoff-state-coast-qualification-evidence.zip) bind the measured
sources, run records, logs and frozen receipts to base
`b0d5253edf8a33634b3746ee228eda7576807ebf` plus the measured implementation changes.

E29.44 was not started. The tests qualify the method, with no new
retained cutoff effect or archival residual measured. Separate explicit
authorization and fresh pinned admission remain required. M3/task 3.9
and the mission verdict remain open; automation is paused.

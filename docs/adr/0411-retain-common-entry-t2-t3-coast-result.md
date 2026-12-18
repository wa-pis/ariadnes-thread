# 0411 — Retain the common-entry T2/T3 coast result

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted — retain the measured local agreement
Implementation: E29.41 complete; retained process, independent evidence audit and local gates passed
Scope / milestone: M3, E29.41; two unpowered coasts at one saved T2 departure cutoff
Base revision: `3265c2542bc2ba49951fbfd6421ee6c1fa9fdc01`, clean and frozen
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [common-entry requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-compare-t2-and-t3-on-one-common-entry-coast)
Supersedes / Superseded by: none; records execution of [ADR0410](0410-design-common-entry-t2-t3-coast.md)

## Context and constraints

After the qualified push and explicit authorization, fresh static admission
verified the original 0407 and 0409 archived inputs and 105 protected
paths without science. The one authorized run used the same authenticated
T2 cutoff: SI mass/state, SSB/J2000 constant origin, scheduled TDB epochs,
force model, resource inventory and tolerance policy. The RKDP87 initial
and maximum steps were 18.75/5400 s (T2) and 9.375/2700 s (T3). There were
no burns, repeats, retries or changed gates.

## Observations

Two evaluations and two completed coast arcs, zero control attempts, five
chained records, and no process error. Duration: 55.369452 s owner /
53.790518 s campaign. The 106 protected paths (including
request) and 2314 checkout files remained unchanged. Final resource
verification passed. Both runs had zero native end offset and zero signed
native end-time difference. Their archive endpoint labels matched; the
historical raw native Time was not retained.

| Difference at arrival ignition | Position norm (m) | Velocity norm (m/s) | Mass difference magnitude (kg) | Gate |
| --- | ---: | ---: | ---: | --- |
| Restart: fresh T2 − archived T2 (R) | 0 | 0 | 0 | Pass, exact local and SSB endpoint words |
| Common entry: fresh T3 − fresh T2 (D) | 0.127734865835 | 6.10216014072e-06 | 0 | Pass, same native end epoch |
| Archival remainder: archived T3 − fresh T3 (H) | 20.744876434 | 0.000984843887821 | 1.14596332423e-10 | Diagnostic only |

D meets the inclusive 10 m / 0.0001 m/s / 1e-6 kg gates. The independent
saved-only check confirms S3 − S2 = R + D + H component by component before
rounding. The norms are reported separately and are not additive. Mass stayed
at the exact input word `0x1.df7b89aef6cfcp+9` (~958.965139266 kg). Every full
step was saved. T2/T3 accepted 5214/9880 steps and attained 5400/2700 s caps;
this telemetry does not establish a causal or accuracy bound.

The old whole-route T2/T3 disagreement at arrival ignition was
20.617568826 m / 0.000978752813306 m/s ([ADR0409](0409-retain-step-only-precision-observations.md)).
The common-entry comparison is much smaller. The archival remainder
can include differences in the departure cutoff, coast origin or execution
history. It does not isolate a sensitivity to any one of those factors.

## Options considered

- Adopt T3 or extend the precision ladder automatically: the isolated
  comparison does not establish which recipe is closer to physical truth
  or resolve the whole-route disagreement.
- Retain the local result and use it to scope any later departure handoff
  diagnosis: it reproduces the saved T2 coast and resolves the declared
  fixed-entry comparison without adding profiles or changing the mission.

## Decision and rationale

Retain the complete process and local gate success. A difference of about
0.13 m at this common entry does not reproduce the archived 20.6 m gap.
That observation narrows a possible follow-up to the departure handoff and
propagation history; no new run, fit or segmentation is authorized here.

## Consequences and revisit conditions

This one-point result establishes neither global numerical convergence nor
an error bound, physical accuracy, target closure or mission safety. These
coasts do not measure T3 repeatability. Do not assign the remainder to one
cause or alter the approach until a separate test can distinguish it. The
original 1000 m / 0.01 m/s closure gates, M3/task 3.9, existing model and
acceptance flags remain unchanged. Automation remains PAUSED.

## Evidence and verification

- [Outcome](experiments/0411-common-entry-coast-outcome.json) and
  [immutable evidence capsule](experiments/0411-common-entry-coast-evidence.zip) retain the
  one owner claim and completion, request and static admission, original
  run/journal/step receipts, frozen files, pins, and two saved-only checks.
- The maintained independent audit was reproduced in a separate cold
  process with scientific imports blocked; all 17 run files were unchanged.
  The separate standard-library audit passed 15628 checks:
  exact parent endpoints, native time receipts, step telemetry, signed SI
  vectors and gate arithmetic
  without rerunning the trajectory.
- No runtime files changed. Verified the evidence hashes and contents,
  local links, diff and strict OpenSpec. Pytest was not repeated for this
  evidence and documentation stage; qualification remains ADR0410.

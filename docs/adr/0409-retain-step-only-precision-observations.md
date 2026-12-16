# 0409 — Retain step-only precision observations

Date: 2026-12-17 (Europe/Samara)
Decision status: accepted — retain the measured negative result without numerical adoption
Implementation: complete E29.38 observation campaign; verification complete; consistency and contraction gates failed
Scope / milestone: M3, E29.38; same commands, delivered phase and T2 tolerances
Base revision: `b9f0f367c8d2c3aabfa0e48af649ffd599f12337`, clean and frozen
Related OpenSpec: [tasks E29.38](../../openspec/changes/refine-physical-trajectory/tasks.md), [research requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes / Superseded by: none; completes the observation question in [ADR0408](0408-design-step-only-precision-continuation.md), preserving [ADR0407](0407-retain-contracting-constant-origin-observations.md)

## Context and constraints

ADR0407's T0/T1/T2 differences contracted, but coast/arrival velocity disagreement
still failed 0.0001 m/s. ADR0408 qualified one distinct step-only T3 recipe:
half T2 initial/maximum steps with identical T2 relative/component absolute
tolerances, physical inputs, candidate, q/control words, epochs, delivered phase,
three constant-origin arcs, exact state/native-epoch/mass carries and canonical
SSB/J2000 SI outputs. The original 1e-6 s native-time guard is unchanged.

After qualified push and fresh admission, the user authorized T3/repeat once.
Only two new evaluations/six arcs were declared. Four authenticated saved
T1/T2/repeat rows import with zero new native calls; their twelve historical arcs
are separate from ADR0407's source work of six evaluations/eighteen arcs.
No retained T0/T1/T2 replay, new SSB calculation, optimizer, initializer,
extra physical burn, changed resource pin or research quota.
Numerical gates remain 10 m / 0.0001 m/s / 1e-6 kg at all four boundaries.
Closure remains 1000 m / 0.01 m/s, separate from numerical agreement.

## Observations

The owner and maintained independent audit complete successfully with no error:
two evaluations/two control attempts/six attempted and completed arcs, five journal
records, 227.582980 s owner and 225.735448 s campaign time. T3 repeats exactly,
including canonical states, mass, native epoch, settings and origins. All 108
protected paths and 2305 checkout files remain unchanged; final resources verify.
Fresh admission verified 107 protected paths; the run inventory adds the actual
request for 108. The separate saved-only Fraction review independently corroborates
the result with 65216 checks and verifies all 24 original run files unchanged,
including exact canonical and accepted-step-trace repeats.

Here d1 is saved T1–T2 and d2 is T2–T3 at identical commands. These differences
are between calculations, not distance from the mission target.

| Boundary | d1 position (m) | d2 position (m) | d1 velocity (m/s) | d2 velocity (m/s) | d2 gates |
| --- | ---: | ---: | ---: | ---: | --- |
| Departure ignition | 0.000000000 | 0.000000000 | 0 | 0 | Pass |
| Departure cutoff | 0.000246513 | 0.000611733 | 1.16674935425e-07 | 4.59733928144e-07 | Pass |
| Arrival ignition, after coast | 5.274428736 | 20.617568826 | 0.000247731142269 | 0.000978752813306 | Position and velocity fail |
| Arrival cutoff | 5.671821101 | 22.255485185 | 0.000143216444069 | 0.000574279304411 | Position and velocity fail |

All mass gates pass; maximum d2 mass difference is 1.16074261314e-10 kg.
Previously within-gate coast/arrival position groups now exceed 10 m; previously
above-gate velocity groups increase instead of strictly decreasing. The declared
trend fails. Termination is `noncontraction`, and point consistency remains false.

T3 reaches the 0.9375 / 2700 / 0.9375 s maximum step in departure/coast/arrival,
in both repeats. Accepted interval counts per repeat are 19362 / 9875 / 2168
(total 31405). This confirms observed ceiling attainment, not that halving the
ceilings caused the larger disagreement. The initial steps changed at the same
time; local error and inherited departure effects are not independently isolated.

Against `plan.target_state_si`, the actual delivered-phase target, T3 misses by
7353552.439346024 m / 20.46132250040211 m/s. Final mass is 500.00204677135 kg,
about 2.047 g above the 500 kg dry mass. The older fixed-target native residual
is not used for this reported miss. No command was optimized and target closure
remains false; a different numerical endpoint is not a trajectory-design solution.

## Options considered

- Automatically extend the ladder or tighten old P3: not selected. This one
  qualified step-only observation is consumed and has lost contraction; no
  successor profile or automatic retry is authorized.
- Introduce shorter coast segments immediately: defer. Whole-route comparisons
  inherit different departure endpoints and cannot isolate local coast error.
- Prospectively design one fixed-entry coast comparison: the smallest next
  question, using an identical saved incoming state, native epoch and mass before
  deciding whether segmentation is justified. This record launches no such run.

## Decision and rationale

Retain the complete process/integrity success and the negative gate decision
separately. E29.38's declared observation question is complete; its expected
numerical improvement was not observed. Do not replay the consumed T3/repeat or
T0/T1/T2 observations, weaken tolerances or infer a new automatic calculation.

Before segmentation, formulate a fixed-entry coast diagnosis. It must compare
propagation from exactly the same saved incoming state, native epoch and mass,
rather than independently generated burn cutoffs. A computational node carries
the actual previous endpoint; it cannot reset to a desired state or restore fuel.
Its design/qualification/execution are separate prospective work.

## Consequences and revisit conditions

This result establishes neither an arithmetic floor, error order/bound, physical
accuracy, derivative adequacy, global infeasibility, model adoption nor mission
safety. Attained step ceilings do not isolate causality. Same-profile repeatability
is not independent physical propagation. M3/task 3.9 and target closure stay open.
The scientific/model/safety adoption flags remain false; the original mission,
resources and gates are unchanged. Automation ariadna-m3 remains PAUSED.
No automatic T4/P3, optimizer, new search, physical correction or coast subdivision.

## Evidence and verification

- [Outcome](experiments/0409-step-refinement-outcome.json) and [exact evidence capsule](experiments/0409-step-refinement-evidence.zip) retain owner/request/admission, input/plan/result/audit, original journal, frozen/resources, current sources, qualification and independent saved review.
- The maintained independent checker verifies source/resource ancestry, saved-row
  roles/import accounting, exact repeats, all-four-boundary d1/d2 decisions and
  native-Time interval progress/count/extrema/coverage/ceilings. A separate
  saved-row exact Fraction review checks the operands before display rounding,
  delivered-target misses and ceiling observations without scientific replay.
- Qualification remains [ADR0408](0408-design-step-only-precision-continuation.md):
  10521 portable / 42 historical skips / 486 live PASS, global Ruff and strict OpenSpec.
  Runtime/tests are unchanged since that successful qualification. This
  evidence-only stage checks facts, exact JSON/ZIP/member bytes, local links,
  diff and strict validation; pytest is not repeated for unchanged code.

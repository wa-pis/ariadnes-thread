# 0391 — Record a verified orbit restart and step stagnation

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted as complete research evidence, not target success
Implementation / verification: actual native and independent audit processes PASS; nominal closure false
Scope / milestone: M3; fixed Moon-to-Mars free-arrival-phase problem
Measured revision: `87250e0b1f127c61435d033b3923f51d40c44fea`, clean frozen dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting)
Supersedes / Superseded by: none; [ADR0390](0390-continue-from-an-audited-orbit-return.md) governs this restart under [ADR0388](0388-renew-calculation-without-a-global-compute-cap.md)

## Context and observations

One distinct actual restart authenticated ADR0389's genuine returned136/repeat151
and reproduced the saved physical state/mass exactly. All original inputs, forces,
kernels, bounds, h/u16 secants, solver settings and scientific gates stayed fixed.
Fresh phase initialization and Jacobians were used; no SciPy internal state was
claimed restored. Both native and independent audit children, parent and external
owner exited0; all tracked files/Git status stayed frozen. Owner381.130268917s.

| Paired observation | Shared Mars phase (rad) | Position miss (m) | Velocity miss (m/s) | Final mass (kg) |
| --- | ---: | ---: | ---: | ---: |
| Fresh seed0 | 2.1747019402317176 | 19405981.925308183 | 48.87653391657683 | 500.64144458997504 |
| Returned111 / repeat125 | 2.294748499975626 | 16339941.134813989 | 40.29486890388888 | 500.1423899754011 |

Both blocks improve across the paired run with its allowed common free phase.
Phase selection alone also changes the seed residual from ADR0389's prior phase;
this is not fixed-phase physical-command attribution. Original F0 still misses
19414975.24019853m/4990.785437623216m/s.

There are128 completed evaluations/384 completed arcs,16 objectives/nine fresh
Jacobians. Genuine selected111, exact returned-repeat125, center94/126 and
seed0/127 replay exactly. Final resource verification passes. Complete independent
numerical audit and a separate saved-only source/process/data review pass.

## Why more allowed runtime did not prevent this stop

SciPy returns status3/success=true: `xtol` step stagnation at16 requests, before
the18 outer request cap. Collection372.40s and owner381.13s do not exhaust their
wall envelopes. Raising those outer caps would not bypass this termination.
Success=true is a solver stop classification, not arrival success or stationarity.
The saved gradient/optimality is large; no global infeasibility follows.

Nominal closure is false against1000m/0.01m/s. No tighter-profile confirmation was
dispatched. Final local joint/command progress is false: the accepted step lowers
position from16346269.429278364m but increases velocity from40.04186588617496m/s.
Quality ratios0.22811476942401368/0.2280972421816535 also fail the0.25 threshold.

All active_mask entries are0. Axis2 is only6.32975908243516e-7, or0.0067847672h,
below the **solver inset** upper bound, while1.0067847672h below the original
physical chart upper bound. Distinguish these bounds. The plus probe remains
physical with mass500.002449458224kg; returned headroom is0.1423899754011kg above
500kg dry. None of these observations proves exhausted reachability.

## Same-data diagnosis and next falsifiable question

The latest accepted physical displacement has maximum absolute offset0.00359590595h;
last rejected124 reaches0.00039484982h. Full-h velocity forward/backward asymmetry
is46.6–52.9% on axes0/2/5. These finite-span diagnostics justify checking locality;
they do not prove derivative error, identify inner LSMR as the cause or establish
that a smaller span will solve the problem. Frozen predictions are not instrumented
SciPy trust-region ratios.

Do not chain unchanged restarts after observed step stagnation. Next specify a
fixed-center/fixed-delivered-phase comparison of two numerical profiles and seven
quarter-span levels1 through1/4096. That ladder brackets the observed late physical
step scales. Measure actual-offset secants and consistency/noise without adopting
a new span, changing the immutable inputs/h/bounds or fitting commands. Continued
compute authority remains active; no physical-input choice is inferred.

## Preserved non-scientific refusals and review correction

An earlier external preflight classified another repository's Python3.14 pytest
as competing Ariadna work. It stopped before request/native/SPICE dispatch.
Its before/after/owner evidence remains in the archive. The corrected external
owner checks pytest working directories; the unrelated process was not stopped.
Product code/qualified physics were unchanged; exactly one real restart executed.

A supplemental reviewer initially assumed the audit child's local declared cap
must precede the parent's earlier cap. The maintained contract enforces actual
finish before both. The raw reviewer assertion and its correction are preserved;
the actual campaign and maintained audit did not fail this condition.

## Evidence and verification

[Outcome and exact returned commands](experiments/0391-restart-outcome.json) and
[closed native evidence](experiments/0391-audited-restart-evidence.zip) retain623
members: complete raw rows,580 snapshots, receipts/stdout/stderr, request/bundle,
source bytes, owner freeze, earlier preflight refusal and independent review.
Archive SHA256: `d11ba62faff1005f270c16c9568873ebc341f03e35407413dd1c65d6cb1df5f4`.
[ADR0390 qualification](experiments/0390-qualification.json) remains130targeted/
9507portable/413live/Ruff/strict with2172 frozen files; runtime unchanged here.
No repeated full suite for this evidence-only stage. Check archive inventory,
facts, local links, protected history/source, diff and strict validation.
Numerical evidence/process success is not independent physical dynamics, mission
safety, M3/task3.9 completion or a probability-of-success statement.

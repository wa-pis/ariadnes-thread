# 0392 — Measure local Jacobian response at the stagnated return

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted within renewed fixed-problem compute authority
Implementation / verification: qualified as recorded below; actual measurement completed in [ADR0393](0393-retain-fixed-state-locality-and-profile-disagreement.md), empirical profile disagreement retained
Scope / milestone: M3; empirical numerical locality, not command fitting
Base revision: `dacda10fbc079c8dfb6d0cebaf848da1531b9e15`, clean dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes / Superseded by: none; follows [ADR0391](0391-record-orbit-restart-step-stagnation.md) under [ADR0388](0388-renew-calculation-without-a-global-compute-cap.md)

## Physical question and fixed conditions

At the genuine returned111/exact repeat125, do measured physical secants change
materially when sampled near the observed late command-step scales, and how do
those changes compare between the existing nominal/tighter numerical profiles?
This diagnoses locality/numerical sensitivity before another optimization. It
does not assume that derivative bias caused stagnation or that a smaller step
will remedy it. Inner LSMR adequacy and global feasibility remain unproved.

Use the exact original canonical inputs, candidate d0001-t0035, lunar initial
state, all epochs/forces/kernels/vehicle/mass guards, orbit and1000m/0.01m/s gates.
Center is ADR0391 returned-repeat125, independently authenticated by the maintained
restart admission; keep its actual delivered phase2.294748499975626rad/hex word.
No phase initializer, optimizer, new command selection or later-milestone work.
Original h/u16 and physical/solver inset bounds remain immutable. SI/TDB/J2000/SSB
contracts are unchanged; label derivative coordinate units (angles rad; burn
chart fractions dimensionless) explicitly.

## Options and decision

Do not raise outer max_nfev after status3/xtol or chain unchanged restarts. Reusing
E22 unchanged would measure its original model.x0 rather than this return; changing
x0/h inside its authenticated original inputs is rejected. Reuse its pattern in
one explicit locality method in the existing orbit producer/checker/entry.
Use the unchanged authoritative prepare_trial/evaluate/verify_final boundary and
native row ledger. No new adapter module, solver-injection trick or integrator.

Seven half levels through1/64 do not reach the latest rejected maximum physical
step0.00039484982h. Nine half levels through1/256 remain9.89times coarser. Select
seven **quarter** levels [1,1/4,1/16,1/64,1/256,1/1024,1/4096]; they bracket the
latest accepted0.00359590595h and rejected dominant scales while screening a broad
range without assuming asymptotic convergence or selecting an adopted span.

## Frozen plan and scientific evidence

Before loading the native factory, construct and persist the entire immutable
172-row plan. For nominal then tighter profile, use first center, six physical
axes each with seven factors and signed [+,-] pair, then last center:86 rows per
profile/172 evaluations/516 arcs. Each requested point is exact rational
center + signed factor × original h, followed by one binary64 rounding. Retain
factor, axis/sign/profile, actual signed offsets, parameter/control hex words and
source-row identities. Validate noncollapse, original domains/inset and mass
controls before dispatch. Both profiles use identical parameter words and the
same frozen delivered phase/target words. Bind the plan and all source/evidence
identities; preserve every partial row and first failure without substitution.

Retain original F0 physical rows unchanged. Separate locality observations refer
to the frozen free-phase target. Compute from retained final-state binary64
operands and exact actual offsets: forward/backward/central secant vectors,
one-sided asymmetry, successive-level differences and nominal/tighter contrasts
for position and velocity separately. Preserve operands and vector values/words.
Undefined relative ratios, including exact-zero references, use null plus an
explicit reason; never NaN/infinity, hidden epsilon or a weakened acceptance test.
Include the fixed analytic target-phase column without phase probes.

Nominal first center must pass existing replay criteria against saved125; first/
last centers repeat in each profile. Report nominal/tighter differences at all
four state/mass boundaries, using the existing10m/0.0001m/s/1e-6kg agreement gates
as numerical diagnostics. A profile discrepancy must remain visible. Center
repeatability alone does not bound derivative noise; measuring both complete
profile ladders provides empirical derivative-profile comparisons, still not
an independent dynamics proof or rigorous derivative-error bound.

The independent checker reconstructs the plan, physical rows/profiles, clocks,
actual-offset arithmetic and diagnostics without producer helpers. Use separate
exact/high-precision arithmetic as the oracle. Complete evidence can pass even
when locality/precision appears unresolved; do not emit target closure, mission
safety, a probability, reachability proof or an automatically adopted step.

## Resources and maintained dispatch

This fixed172/516 measurement is not a new global time budget. Measured nominal
128-row collection took372.40s (about2.91s/row). Real full tighter cost is not
measured; artificial timing cannot prove1320s fit. Give this new method a generous
explicit operational envelope:120s original preparation,7080s collection,7200s
native,60s independent audit and7500s parent. Allowing30s per planned row gives
5160s before preparation/audit/serialization margin; this is a conservative
allowance, not a proved runtime upper bound. User compute authority has no global
cap; preserve any actual resource failure and review it rather than replay blindly.
Legacy targeting method1320/1500s caps and its numerical recipe are unchanged.

Add an explicit locality method/input/result/audit identity, selected under the
original120s admission watchdog before untrusted reads. Enter its enclosing full
watchdog and immediately re-arm the **original** preparation deadline; never
reset preparation on method selection. Keep the existing orbit-native/orbit-audit
transport, checkpoints, exclusive claims, source checks, logs and final receipts.
Shared supervision selects only validated fixed-method ceilings. Existing
smaller-only test-cap injection cannot expand an envelope. Retain current byte
ceilings and qualify the actual full172-row evidence/plan volume before use.

## Qualification, execution and stop criteria

Artificial qualification must exercise actual cold entry/parent/checker at full
172/516 volume, both actual numerical settings, identical frozen phase, no
initializer/optimizer invocation, and analytic affine/nonlinear/noise/zero-response
oracles. Cover changed/collapsed/out-of-bound plans, wrong profile/phase/seed,
resource drift, time/byte limits, partial-row first-failure preservation, exact
ratios and legacy request/targeting compatibility. Run targeted plus frozen
mandatory portable/live/Ruff/strict checks; retain original failures and commit/
push verified implementation before one actual execution.

Then perform one identified actual measurement at the fixed point/phase, audit
its complete/partial evidence independently, retain raw observations and update
ADR/OpenSpec/CURRENT with a verified commit/push. No optimizer, new seed search,
physical change or automatic span adoption. Inspect consistency/contrasts before
specifying a separately qualified next numerical policy. Work is authorized now;
no additional compute-permission question is needed within this contract.

## Implementation and qualification

The maintained producer, independent checker, admission entry and supervisor now
implement this method. Legacy requests/solver recipe and1320/1500s ceilings remain
unchanged; optional test reductions cannot enlarge them. Retained locality admission
binds the exact ADR0391 capsule/result/row125/phase, including direct collector use.
The complete plan is persisted before evaluator loading; exact actual offsets,
endpoint secants, high-precision diagnostic norms and exact squared four-boundary
agreement decisions are independently checked. No initializer or optimizer runs.

[Qualification](experiments/0392-qualification.json) records285 selected cases
covered green:155 producer/CLI/legacy cases (154 initially passed; one corrected
legacy read-count assertion passed its focused rerun),51 new checker cases,
61 legacy checker cases and18 supervisor cases. Frozen required `make test` passed
9603 portable tests/42 existing archive skips/413 live tests
in1398.345472s with2184 files and Git status unchanged.
Whole source/tests Ruff, strict OpenSpec and diff checks pass. The original44
physical sources, h/bounds, scientific gates, environment and educational model
remain unchanged. Real SPICE work was only the existing mandatory live lane;
no retained locality or optimizer campaign was executed during qualification.

[Closed qualification evidence](experiments/0392-locality-qualification-evidence.zip) retains the full frozen
invocation/logs, full-volume cold172/516 success and partial first-failure paths,
fixed plan/receipts, artificial source data, source bytes and focused results.
It is23570221bytes/1562members, SHA256`1dfd28518cce69c181d7d588ea146f441f7616016c9284ebb30cff6b5976a1f4`.
Earlier artificial fixture assumptions, the legacy read-count failure, an unequal-
offset oracle's initial symmetric fixture and routine lint failures are preserved;
their corrections did not relax a physical gate or hide a real campaign failure.
Independent affine/nonlinear/noise/zero/tiny/unequal-offset oracles and exact
threshold-edge tests pass. No empirical derivative span is adopted by qualification.

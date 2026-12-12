# 0370 — Validate one fixed central response model before command fitting

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted within the user's six-hour campaign
Implementation: not started; qualification precedes the single retained evaluation
Scope / milestone: M3; E23 retrospective predictive-response screen
Base revision: `355d5666c4802edf24defe8548fc0ea26bde8c25`, clean pushed dev
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e23-fixed-central-model-challenge), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-validate-a-fixed-central-model-against-excluded-command-responses)
Supersedes / Superseded by: none; no old experiment or acceptance is rewritten

## Context and constraints

[ADR0369](0369-record-derived-sensitivity-result.md) verifies the complete E22
comparison. Profile differences are small compared with the largest old-B velocity
contrasts, but that does not establish a useful predictor. The next falsifiable
question is whether one fixed complete central matrix predicts an excluded saved
multiaxis response better than the old matrix. The user authorizes useful research
within six hours, ending2026-12-12 18:05:31 Europe/Samara. No new permission loop is
needed for this bounded unchanged-physics successor.

## Options considered

- Return immediately to the old optimizer: reject before validating its model.
- Pick the best span/profile/column after comparing predictions: reject as leakage.
- Freeze all six nominal full-span columns and challenge the complete matrix:
  select. Other spans/profiles remain diagnostics; no extrapolation or refitting.

## Fixed inputs and free diagnostic operations

| Item | Fixed rule |
| --- | --- |
| Original E22 observations | ADR0363 capsule SHA256 `14f52942f981c84139cbc5a9c3bb44cec61c37ebcb69767e7f48c2ebb10bc375`. |
| Independently verified comparison | ADR0369 capsule SHA256 `6aacaea3faff6f03c96aabed40a480f602a78349172a28788ae1e7b0f6dcedba`; report/audit and request joins. |
| Excluded mixed response | ADR0360 capsule SHA256 `b0a714ee613a71474ac3b3688c96f6f12bffcf3df0491052bc6ad93df1708025`; original proposal actual rounded parameter words and all3 trial rows. |
| Model | All nominal/full-span central columns from authenticated raw row differences, exact actual span. No cherry-picked columns or new model fitting. |
| Reference/comparator | Same x0 and old B, target/terminal epoch, physics/scenario/kernels/profile, masses and units. |
| Excluded rows | All12 nominal half-span signed rows, plus the single E21.9 saved half-step; fixed before predictions. Require mixed controls differ from every full-span fitting control. |
| Scaling | Residuals divided by1000m/0.01m/s; model parameters are rad/rad/fraction/rad/rad/fraction. No600-second duration scaling. |

Use exact binary64 operand values. Central column i is
`(r_plus-r_minus)/(x_plus_i-x_minus_i)`. Predict each response as `J*(x-x0)`
and residual as `r0+response`, using exact rational intermediates and one output
rounding. The independent checker uses Decimal90 from raw operand words, without
importing producer arithmetic. Preserve response components, SI position/velocity
norms, prediction defects, defect/observed-response norm (null plus reason for
exact zero), actual and predicted weighted-cost reductions, ratio, and individual
block predictions. Show old-B predictions alongside the single central model.

For mixed E21.9 use the original proposal's rounded parameter words; verify exact
actual_delta words and mapped controls, model/baseline/target/source identities,
three-row audit binding, baseline replay, final mass and units. Never reconstruct
parameters approximately from burn durations. For half-span rows use their saved
parameter words. Reject aliasing/corruption before arithmetic. Evidence validity
and predictive usefulness are separate statuses; finite ratios and negative or
zero predicted reduction must be handled explicitly, never hidden with epsilon.

## Measurable criterion and stopping boundary

The implementation is complete only after independent artificial affine/nonlinear/
coupled/cancellation/zero cases, exact source/capsule/cross-context rejection,
actual cold producer/auditor commands and required full regressions pass.
One retained offline attempt may then run under the current six-hour grant.

The primary mixed-row screen preserves the existing rules: positive predicted
reduction, actual reduction>0.001 against both baselines, actual/predicted ratio
>=0.25, and both actual SI miss blocks nonregressing. Record exact vector defects
and all12 excluded half-span outcomes, including failures; do not introduce a new
arbitrary derivative-percentage adoption threshold. This screen is retrospective:
the saved mixed result has already been seen, although it was excluded from the
new matrix's construction. Its old-B failure remains failed.

A passed screen permits specification of one prospective frozen mixed-direction
trial within the remaining campaign, not automatic model adoption or a native
launch. Commands/method/resource limits and an independent response criterion must
be fixed before that trial. A failed screen requires diagnosis from saved data;
no new optimizer, matrix selection or changed physics/gates follows automatically.
All target closure thresholds remain1000m/0.01m/s; no accuracy/safety claim follows.

## Budget and maintained path

Use small maintained pure arithmetic/admission and independent-check modules,
with an isolated private command; reuse closed-ZIP authentication, JSON and process
watchdog utilities. No dependencies, public API or new generic framework.
Two cold offline processes (producer and independent audit), each<=60s including
startup/readback, and<=150s total. One canonical output path is frozen before
retained execution, exclusive claims preserve failures, no overwrite/retry.
Maximum13 excluded responses,6 fitting columns,0optimizer/native/SPICE/integration.
Input reads authenticate all closed member inventories without executing archives.
Qualification uses full-shape artificial capsules and the actual cold path.

The six-hour deadline includes this work and limits optional successors. Existing
failed attempts and evidence are never overwritten. Runtime tests freeze checkout;
one complete implementation qualification is followed by evidence-only checks
when sources are unchanged. Each verified stage is committed and pushed.

## Consequences and revisit conditions

This can directly test whether the sensitivity repair explains the previous weak
improvement. It cannot prove the true Jacobian, future convergence or physical
accuracy. Stop for a user decision if changed mission/force conditions or weakened
scientific thresholds would be needed. Old automation remains PAUSED; no background
schedule is implicitly resumed. Prefer a scientific negative result over more wrappers.

## Evidence and verification

Design derives from ADR0369's independently checked comparisons and source review
of the chart/evaluator. No E23 numerical predictions, optimizer or native launch
occurred during design. Strict OpenSpec and local document checks precede commit.
Qualification and the retained result will be recorded separately in this campaign.

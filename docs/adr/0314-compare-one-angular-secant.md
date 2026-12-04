# 0314 — Compare secants of one first-burn angle

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted under standing bounded research authority
Implementation: E10 design only; E11 qualification and E12 physical diagnostic pending
Verification: source/input identity and independent design review; no new execution
Scope / milestone: M3 exploratory finite-difference diagnosis, not optimization
Base revision: `007f0f58c07f39a065cb5949e129c7cf74763f7d`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-compare-fixed-first-burn-angular-secants), [design](../../openspec/changes/refine-physical-trajectory/design.md#first-burn-angular-secants-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

[ADR0313](0313-read-back-saved-column-contributions.md) verifies the saved
prediction's assembly. Its first-burn angular terms dominate and partially oppose
in position/velocity vectors, while their signed cost terms are both negative.
Their finite-difference increments exceed the corresponding coordinates of the
observed81-to88 step. Neither observation establishes a bad column or mechanism.
The next observable question is whether the measured signed one-sided and centered secants of axis1 change
between its saved increment H and H/4, with all other chart coordinates fixed.
A preregistered one-column substitution illustrates the effect on the saved E6
prediction; it is not an accuracy or cause test.
This comparison cannot separate physical nonlinearity from deterministic numerical
integration error while the force model and integrator remain fixed.

## Options considered

- Retune solver steps or run another optimizer: defer; no derivative replacement
  has been independently qualified or selected.
- Probe axis1 with six objectives: selected; it is the largest saved signed
  cost contributor, and one axis gives a complete finite-response comparison.
  Two baseline controls plus four fixed endpoints reuse the existing limits.
- Probe both first-burn angles with ten objectives: coherent for a joint angular
  question, but defer the extra four calls until a named unresolved question
  justifies axis0. Vector cancellation alone does not require measuring both now.
- Recompute all six columns or add adaptive scales: defer; unnecessary for this
  single-axis question. Other five saved columns remain unchanged.

## Decision and rationale

Freeze exact ADR0306 trial81 parameters x0, archived81 residual, model/context/
target and exact one-coordinate trial83. Fix j=1, the second first-burn angle.
Its signed H is actual saved binary64 x83,1 minus x0,1, approximately
+7.205356965456211e-5rad. This reuses a diagnostic span, not a new solver diff_step.
Reuse factors1 and1/4; do not normalize H or use a rounded printed value.
Selection is based on E9's prediction contribution, not evidence of column error.

| Order | Fixed parameters | Purpose |
| --- | --- | --- |
| 0 | exact x0 | baseline81 replay and r0 binding |
| 1 | exact saved83 | axis1 +H endpoint and replay |
| 2 | x0 minus H along axis1 | axis1 -H endpoint |
| 3 | x0 plus H/4 along axis1 | axis1 +quarter endpoint |
| 4 | x0 minus H/4 along axis1 | axis1 -quarter endpoint |
| 5 | exact x0 | baseline81 replay and observed repeat drift |

The plus/minus labels refer to the signed saved H, not increasing/decreasing
numeric angle. Each non-baseline endpoint changes only axis1. Preserve
all other words, including signed zeros. E11 must freeze the actual six rows,
controls and hex words before native admission. Reject nonfinite/bool/out-of-bound
or collapsed/ambiguous offsets or controls before native work; never clip, wrap,
substitute an ideal span or add a replacement probe. Full-scale positive rows
must be copied exactly from83, not reconstructed by x0+H. The unchanged chart
maps this angular change directly to the second first-burn angle; duration fractions,
second-burn angles and all physical/scientific settings stay fixed.

Use the existing three-arc full-force path from ADR0310: same SSB/J2000, SI,
TDB,13kernels, force settings, spacecraft/mass, epochs, initial/target states,
phase/plane constraints, profiles and integration/solver tolerances. No search,
optimizer, ephemeris fallback or production/F18 adoption occurs. E11 reuses the
existing native adapter and watchdog rather than introducing a new controller.

### Observable comparisons and arithmetic

For fixed j=1 and a=1 or1/4, retain actual rounded offsets
u=x_plus,j-x0,j and v=x_minus,j-x0,j, residual differences and span q=u-v.
Both offsets and q must be finite/nonzero with the expected opposing signs;
use exact saved binary64 subtraction, never ideal2aH. With scaled residuals r,
report signed one-sided secants P=(r_plus-r0)/u and M=(r_minus-r0)/v, and the
cross-baseline secant D=(r_plus-r_minus)/q. D is the slope over the actual span,
not an independently known centered derivative under rounded asymmetric offsets.
Retain J81's old column; report P-J81, M-J81, D-J81 and D_quarter-D_full for
all components. Report the rounding-corrected interpolation remainder
E=[u*(r_minus-r0)-v*(r_plus-r0)]/(u-v). It is zero for an affine response even
with asymmetric rounded offsets, without relying on the old column being tested.
For exactly symmetric offsets it is half the usual even residual difference;
it is an observed finite-response contrast, not a curvature or second derivative.

Bind r0 only to the first new baseline, requiring its archived81 replay.
The final baseline reports repeat drift and never replaces or averages r0.
Store scaled vectors and SI secants in m/rad and(m/s)/rad. Multiply derivative
contrasts by the fixed signed p_j from88-minus81 to also show m and m/s response
contrasts; report E in scaled and SI residual units. Keep
positions and velocities separate; no mixed-unit physical norm or hidden weight.

As a preregistered descriptive readback, replace ONLY column1 by D_quarter
in the existing E6 prediction at s=1 and1/4. Use E6's actual stored q_s and
sum C1=D_quarter*q_s,1/(2s) plus the unchanged five saved J81 terms. Report old/new prediction, measured E6 response, signed discrepancy,
separate position/velocity discrepancy norms and r0 dot predicted response.
No new physical directional evaluation is made. E6/E9 informed the axis selection, so this
is reuse of an explanatory data set, not held-out or independent validation.
Reduced discrepancy would show that this substitution describes that data better;
it would not select a solver Jacobian or prove true derivatives. Persistent
mismatch would show this substitution alone is insufficient, not infeasibility.

Optional ratios require finite nonzero denominators; otherwise null plus reason.
A zero response/column is valid; retain it without floors or omission. No
Richardson extrapolation, step recommendation or optimizer setting is produced.

### Gates, interpretation and budgets

First/final baseline must reproduce archived81, the positive full row must reproduce
archived83, and final must reproduce the first baseline under unchanged
10m/0.0001m/s/1e-6kg same-input replay gates. Stop at first failed replay,
incomplete/invalid propagation, changed identity or exhausted budget; preserve
full first error and partial evidence without retry. Replay gates compare
observations, not secant uncertainty or deterministic-error bounds.

No new physical derivative-accuracy threshold is invented. This is a
comparison-only experiment: completion requires six complete fixed rows, the
replay gates, correct signed metrics and an independent arithmetic audit even
when all differences remain large. Secant differences and hybrid discrepancy
changes are reported descriptively with exact values, not passed as accuracy.
The existing1000m/0.01m/s mission closure remains separate and unchanged.

One E12 episode reuses the existing limits: at most6 objectives/18 attempted
arcs, shared120s physical deadline and180s external native process-group backstop,
including preparation/final result. The earlier six-objective E6 took15.086549s
physical/15.245671s external; about15s is a planning estimate, not a guarantee.
No budget increase is needed. The generous120s/180s guard catches runaway work,
not derivative uncertainty. Counters/time cover baselines and partial attempts;
no per-case reset, hidden retry, extra
scale or administrative preparation-wall gate. E11 must qualify the adapter,
counts, first-error and cleanup/finalization seams under these exact limits.
A separate saved-only audit has a60s child process guard, full logs/argv and
actual elapsed/cleanup checks; parent OS finalization is not preemptible, as
recorded in ADR0312/0313. Do not introduce the unsafe nested outer-kill observer.

The independently written Decimal60 auditor uses exact binary64 operands,
actual rounded offsets, hex/context/source identities and no producer/shared
arithmetic helper or scientific import. Existing scaled arithmetic predicate
abs(actual-expected)<=1e-7+1e-12*abs(expected) applies before SI conversion;
scaled-cost readback0.001. These are readback tolerances, not physical gates.
Preserve raw endpoint/SI state/mass ledger and audit dimensional units, full
counter/time evidence, source/resource hashes and actual cleanup separately.

## Consequences and revisit conditions

This bounds a concrete test of the selected influential angular secant. Finite
scale sensitivity may be consistent with truncation, nonlinearity or deterministic
integration error; this fixed-profile experiment cannot distinguish those causes.
Even agreement at both spans does not prove a true derivative or noise bound.
No command selection, optimizer restart, new candidate, independent dynamics,
physical accuracy, minimum/infeasibility,99% or mission safety claim follows.
If ambiguous, record that before designing another question. New scales,
settings or physical calls require a separately justified contract, not an
automatic extension. No model/tolerance/phase/date/spacecraft choice is revised.

## Evidence and verification

Current E10 is design only: authenticated prior archives and named source pins,
independent design review, links/protected history/diff and strict OpenSpec.
No plan arithmetic, artificial execution, new scientific import, SPICE query,
propagation, physical objective or optimizer is run in this stage. No kernel
resource read/rehash is needed for document preparation. Runtime/tests/CI/
dependencies and earlier evidence remain unchanged; full pytest/E5/E6/E8/E9
are not repeated. [Input identity](experiments/0314-angular-secant-input-pins.json)
and [design verification](experiments/0314-design-verification.json) retain checks.

E11 qualifies the minimal adapted worksheet/native seam and independent saved
auditor on affine, quadratic, cubic, cross-coupled/cancelling, zero-response,
rounded asymmetric spans, signed-zero/word/context/ordering/domain/zero-span,
replay/mass failure and6-call/18-arc/120s/180s/audit60s refusal cases. Use exact
rational/independent oracles, full logs and frozen source/six-row pins; applicable
Ruff/strict and independent review, then commit/push. No physical E12 in E11;
runtime/tests/CI/dependency changes additionally require both make test lanes.

E12 is one bounded physical diagnostic and one independent saved audit only
after E11 qualification commit/push and fresh exact archive/source/context,
Conda/kernel/resource/environment/model admission. Reuse ADR0310's retained
admission/resource set unchanged and verify before propagation; preserve raw
states/words/mass/logs/first error and all actual counter/time/cleanup receipts.
Standing authority covers bounded preparation; pause for genuine user decisions.

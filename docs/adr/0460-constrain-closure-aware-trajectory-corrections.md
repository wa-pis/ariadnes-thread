# 0460 — Constrain closure-aware trajectory corrections

Date: 2026-12-29 (Europe/Samara)
Decision status: accepted under the explicit E47 implementation authorization
Implementation: partial; focused verification in progress, complete qualification pending
Scope / milestone: E47 / M3 task3.9, fixed seven-control Moon-to-Mars transfer
Base revision: `d0609e00daed5fddeaf04560db345f81ba2d6558` (integrated CI history); prospective uncommitted E47 source is separately measured
Related OpenSpec: [proposal](../../openspec/changes/refine-physical-trajectory/proposal.md), [design](../../openspec/changes/refine-physical-trajectory/design.md#e47--closure-aware-constrained-correction), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e47--implement-and-qualify-closure-aware-corrections), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-align-e47-optimization-with-open-and-closed-physical-blocks)
Supersedes: [ADR0457](0457-balance-proposal-blocks-with-strict-physical-gates.md), prospective E47 proposal policy only; original E41–E46 recipes and receipts remain reproducible
Superseded by: none

## Context and constraints

The independent retained investigation at
`/Users/agrudin/ariadna/e46-convergence-analysis-20261229/` supplies the
mathematical model, 328 offline comparisons and completed observed refresh5.
Reuse those results; do not repeat the cause investigation. The scalar
relative-block objective can spend position progress on an already closed
velocity block. At the authenticated case6 and radius0.03125 it predicts
position worsening by16,169,165 m although another compared affine direction
improves both blocks. This is objective disagreement, not proof of infeasibility.

The full measured case6 response exposes large Broyden errors: fine position
relative column errors3/4/5 are382.414/1015.052/7464.808. Fine/coarse surrogate
agreement alone does not authenticate derivatives. Arrival steering genuinely
influences reverse position, so hard-zeroing its residual position columns
would invent a physical dependency rule.

[ADR0459](0459-retain-coalition-terminated-recovery.md) retains six committed
events and37 complete observations, four accepted corrections and the full
refresh at accepted case6/7. T2 seam is8,918,743,382.35913 m /47.483507719436666
m/s, not closed speed. The historical8.262-billion-m closed-speed point lacks
raw custody; scalar logs cannot supply its matrix or a reusable physical center.
The original E46 tree and consumed claims stay immutable and are never resumed.

Keep `d0004-t0001`, seven controls, dates, engines/forces, TudatPy/SPICE,
2000/500 kg, positive fuel/time/domain margins, full T2 and independent T3,
seam/profile10 m /1e-4 m/s /1e-6 kg and final actual unreset orbit1000 m /
0.01 m/s. CI-performance changes and both Git histories are preserved. No
arbitrary campaign quotas, automatic scheduling or later-milestone behavior.

## Options considered

- Retain the balanced objective and repeatedly halve radius: rejected for E47;
  smaller nested boxes do not correct a conflicting objective or certify a
  failed numerical solve. Its historical recipe remains intact.
- Fine-only epsilon constraint: rejected; measured case6 radius2 predicts
  coarse speed0.005435 m/s while fine is near1e-4 m/s.
- Closure-aware convex constraints on both response resolutions, with
  independently checked numerical witnesses: selected within existing SciPy.
- Unrestricted residual Broyden or immediate full refresh: rejected as default;
  split exact endpoint dependencies, screen cumulative drift and identify the
  cheapest unresolved validation before purchasing physical integrations.

## Decision and rationale

### Explicit regimes and numerical evidence

Use the distinct `joint-closure-constrained-v1` recipe. When both blocks are
open, minimize the relative-block quadratic subject to useful fine/coarse
block reductions and all existing domain and trust-box inequalities. Once
speed closes, minimize position alone with explicit fine AND coarse speed
balls at an inner cap no larger than1e-4 m/s. Symmetrically minimize speed
alone while constraining both position predictions after position closes.
Closure classification uses the unchanged SI scalar gates before scaling.
Retain five-noise interior caps and screen closed-block directional uncertainty
from the independently observed endpoint column envelope. This is empirical
screening, not a rigorous physical curvature bound; insufficient margin refuses.

Keep the existing Conda NumPy/SciPy stack, analytic derivatives and SLSQP.
Separate closed-block normal/null directions and scale objective/constraints;
retain conditioning, raw returns, ftol, represented controls and every failure.
An independent standard-library Fraction calculation reconstructs the convex
supporting-hyperplane dual lower bound over the trust box, primal feasibility,
stationarity and complementarity. Require nonnegative dual multipliers and
gap no greater than1e-7 times max(1, dimensionless objective), with exact
rational feasibility. This is a quantified certificate for the represented
affine problem, not exact global trajectory optimality. Solver success alone
cannot admit a proposal; its failure alone cannot establish infeasibility.

### Structured learning and measured trust handling

Reconstruct separate left/right endpoint matrices from the complete saved
29-row stencil. Left dependencies are controls0,1,2,5; right dependencies
are2,3,4,5,6, including coupled departure-duration mass. Unsupported measured
dependencies must fit observation/roundoff noise before setting them to zero.
Apply H-to-H good Broyden only inside each endpoint's support, then subtract
endpoints to form the residual response. Screen directional secant defects,
actual/predicted endpoint error and cumulative column changes against the
last observed fine/coarse discrepancy plus retained observation/ULP noise.
Forced secant agreement never resets that original uncertainty envelope.

Rejected learning retains the actual accepted physical center and invalid
candidate evidence, sets validation_required and stops before another
proposal. A suspect axis requests its two-width signed column stencil, four
new observations with accepted-center reuse; unresolved represented secants
first request a zero-integration representability check. Only all seven
unresolved columns justify the full stencil. No validation plan dispatches
automatically, and rejected physical candidates never teach the model.

Retain radius for unsuitable directions, numerical uncertainty or untrusted
models. Preserve distinct physical inadmissibility and native/custody refusal.
For a complete physical response, retain signed forecast error, measured
movement, fine/coarse spread and noise. Strong accepted boundary agreement
may enlarge the radius; measured disagreement with a current observed model
may suggest contraction proportional to the measured error fraction. Label
nonlinearity attribution conditional and require directional validation rather
than a blind chain of halvings. Physical acceptance remains the original rule.

### One physical implementation and an explicit launch boundary

Use optional numerical-policy hooks in the existing durable E46 controller,
with historical defaults unchanged. Reuse its physical observation store,
atomic publications, committed events, actual T2 cutoff/mass, conditional T3
and actual unreset confirmation. Add a cold E47 static/propose/check entry;
inject data/evaluation boundaries in qualification, never preload substitute
module tables or duplicate native physics. Pure proposal/check operations
consume no retained run/audit claims and perform no propagation.

The maintained E47 native entry provides inventory/qualify/preflight/run/check.
It independently replays both actual raw native qualification packages, binds
the distinct authority to exact current sources/runtime and the frozen proposal,
and requires a clean pushed committed tree. The original case6/7 pair is read
through its original FullObservations identity; no cross-context native prefix
is imported. Exact source/resource compatibility and the full original profile
pair are checked before baseline aliases are admitted. A separate pinned
confirmation is mandatory before the first new run claim or retained integration.

The discriminating first experiment ends after its one proposed T2 and conditional
independent T3, with durable accepted state and an explicit experiment-stop event.
That stop defines the requested first experiment, not an arbitrary campaign quota.
It cannot claim actual unreset orbit closure; that unchanged gate remains required
for any later closure claim. Qualification exercises the actual cold entry through
the evaluator/data boundary, and separately assembles the real saved parent store,
seed and frozen proposal without scientific imports or dispatch authority.

Before the first new retained physical E47 integration, publish complete
qualification and a concrete authenticated-center proposal: exact controls,
predicted SI effects, independent certificate and static plan, acceptance
criteria, exact-reuse compatibility and measured/conditional cost. Obtain the
user's separately reserved confirmation at that point. Preparation and testing
continue autonomously; this decision grants no launch or consumed E46 retry.

## Consequences and revisit conditions

This removes the closed-block objective conflict and prevents unbounded
surrogate contamination, at the cost of conservative model-screen refusals.
Fine/coarse constraints and empirical envelopes can remove apparently useful
steps. A refusal requires retained numerical/model evidence, not weaker gates.
Revisit scaling or validation selection when measured certificates or actual
directional errors show the present policy inadequate. Seam improvement,
numerical qualification, unreset orbit closure and physical validation remain
different claims; M3/task3.9 and physical validation remain open.

## Evidence and verification

- Existing independent CONVERGENCE_ANALYSIS, RECOMMENDED_NEXT_STEP,
  FULL_REFRESH_ANALYSIS and MATHEMATICAL_MODEL, with immutable 328-result
  inputs, are external research sources, not new physical results.
- [Structured model](../../src/space_nav/research_e47/model.py),
  [optimizer](../../src/space_nav/research_e47/optimization.py),
  [trust](../../src/space_nav/research_e47/trust.py) and
  [policy adapter](../../src/space_nav/research_e47/policy.py) are prospective.
- Required verification: authenticated saved static domain; analytic independent
  convex/endpoint oracles; identical-input E46/E47 comparisons; tamper and cold
  replay; focused tests, Ruff and strict OpenSpec; complete frozen portable/live
  Make on the integrated tree, actual cold-process entry and independent review.
- Implementation and complete qualification are pending at this decision stage.
  No E47 retained integration, accepted correction or physical closure follows.

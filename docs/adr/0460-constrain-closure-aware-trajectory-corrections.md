# 0460 — Constrain closure-aware trajectory corrections

Date: 2026-12-29 (Europe/Samara)
Decision status: superseded for prospective joint-open selection by ADR0465; accepted closed-block, execution and historical contracts remain
Implementation: first181 qualified/published at `a2a52af1`, preflight passed, first correction accepted and genuine cold checkpoint complete; scoped continuous successor qualification remains pending
Scope / milestone: E47 / M3 task3.9, fixed seven-control Moon-to-Mars transfer
Base revision: `d0609e00daed5fddeaf04560db345f81ba2d6558` (integrated CI history); implementation measured in the exact dirty tree based on `6a08ca2d2bc2c85a9ae43b6b19fe7c1652d0d016`, not claimed to exist in that base commit
Related OpenSpec: [proposal](../../openspec/changes/refine-physical-trajectory/proposal.md), [design](../../openspec/changes/refine-physical-trajectory/design.md#e47--closure-aware-constrained-correction), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e47--implement-and-qualify-closure-aware-corrections), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-align-e47-optimization-with-open-and-closed-physical-blocks)
Supersedes: [ADR0457](0457-balance-proposal-blocks-with-strict-physical-gates.md), prospective E47 proposal policy only; original E41–E46 recipes and receipts remain reproducible
Superseded by: [ADR0465](0465-select-e47-pareto-gains-with-conic-certificates.md), prospective joint-open proposal selection only; original receipts and closed-block choices remain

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
The saved proposal's HEAD records the measured working-tree base, not a claim
that its uncommitted executable inventory already existed in that commit.
Standalone replay requires exact complete source/runtime pins and that base
commit in the current ancestry, allowing later documentation/Q publication
without a commit/proposal self-hash cycle. Changed executable bytes still refuse.

The maintained E47 native entry provides inventory/qualify/preflight/run/check.
It independently replays both actual raw native qualification packages, binds
the distinct authority to exact current sources/runtime and the frozen proposal,
and requires a clean pushed committed tree. The original case6/7 pair is read
through its original FullObservations identity; no cross-context native prefix
is imported. Exact source/resource compatibility and the full original profile
pair are checked before baseline aliases are admitted. A concrete pinned
runtime confirmation remains mandatory before the first new run claim or
retained integration. It may be derived directly from the user's later explicit
full-campaign authorization (request SHA256 `0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa`;
[retained request](experiments/0460/authorization-update/user-request.txt));
it does not require another user reply. Q remains an immutable pre-execution
qualification receipt with `retained_executed=false`.

ADR0459's known lifecycle failure remains an admission prerequisite. Qualify a
manually initiated transient one-shot worker/observer outside the interactive
application coalition on artificial application quit/relaunch, cancellation,
worker/observer death and duplicate ownership. Bind exact supervisor/template/
runtime proof in Q and a concrete launch plan in the runtime confirmation,
avoiding self-hash cycles. Validate actual ownership before a retained claim and
retain the facts for cold replay. No schedule, trigger, KeepAlive, automatic
restart or permanent LaunchAgent installation is introduced. The manually loaded
transient jobs are LaunchAgents; completed LaunchOnlyOnce jobs may remove themselves.
Retain exact job absence and actual observer wait status for each qualification job.

The discriminating first experiment ends after its one proposed T2 and conditional
independent T3, with durable accepted state and an explicit experiment-stop event.
That stop is the first source's durable checkpoint, not termination of the
newly authorized full campaign. Independently check the pair, classify rejection
or model defects and continue through the next correctly qualified episode;
never replay the consumed first claim or bypass missing successor admission.
No arbitrary iteration/refresh/time quota is introduced. The checkpoint cannot
claim actual unreset orbit closure; that unchanged gate remains required
for any later closure claim. Qualification exercises the actual cold entry through
the evaluator/data boundary, and separately assembles the real saved parent store,
seed and frozen proposal without scientific imports or dispatch authority.

Before the first new retained physical E47 integration, publish complete
qualification and a concrete authenticated-center proposal: exact controls,
predicted SI effects, independent certificate and static plan, acceptance
criteria, exact-reuse compatibility and measured/conditional cost. The later
explicit full-campaign user request supersedes the earlier reserved approval
step: after successful qualification/publication/preflight, derive the exact
Q/proposal/launch-plan binding and launch without asking again. Continue until
a scientific result or objective blocker under the unchanged physical scope.
Ordinary algorithm fixes/validation remain authorized but require appropriate
fresh qualification before changed execution. Old E46 claims/receipts remain
consumed and immutable; no periodic schedule or automatic retry is enabled.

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
  [policy adapter](../../src/space_nav/research_e47/policy.py) are implemented.
- [First-source Q](experiments/0460-qualification.json), SHA256
  `1cac46b48886640bb054ced68cbd1f08ad17d6b63e3fbeb18279688c2d541473`,
  binds all181 sources (inventory digest `5cf7123d737fd45e293f722a1b57cba6349876753cfeefbee50239e09565569e`).
  [Suite summary](experiments/0460-qualification/suite-summary.json):12,606 portable
  passes,53 existing archive skips;532 live passes/no skips. Full Make elapsed
  9,970.224581916002s, child CPU9,730.907339s, maximum child RSS1,956,102,144bytes.
  Per-lane CPU/RSS and total ephemeris queries were not measured.
- Authenticated saved static domain, analytic convex/endpoint oracles,16 same-input
  E46/E47 comparisons, seven radii, independent certificates, focused/cold/history
  and tamper checks passed. Raw controlled8796 arcs/17590 primitive calls/nine origins
  and dynamic50-arc prefix/four primitives/two zero-ODE controls were independently
  audited from the same completed live generation. They qualify native behavior;
  they are not retained E47 mission integrations.
- All1047 retained member hashes/1,008,945,482bytes, unchanged permanent claims,
  frozen before/after/current tree and full source inventory were checked. The
  maintained saved-only receipt replay passed before Q publication. No native
  controls were recollected. Prior failures and original absolute lifecycle paths
  remain in the [immutable member manifest](experiments/0460-qualification/members.json).
- [Concrete first proposal](experiments/0460-first-experiment-plan.md) preserves
  exact rho1.5 controls and affine forecasts, uncertainty limitations, physical
  acceptance and measured cost context. Exact first181 source/Q was published at
  `a2a52af1`, actual origin/dev verified; [native preflight](experiments/0461-first-correction/publication-and-preflight/native-preflight.json)
  and concrete scientific ownership admission passed before retained execution.
  Standing full-campaign authorization remains in force.
- [ADR0461](0461-first-correction-result.md) / [first correction result](experiments/0461-first-correction/result.json)
  retain one accepted full T2/conditional T3 pair with passing full profiles.
  T2 position8,847,136,868.446993 m /speed15.090393837281411 m/s; T3 position
  8,847,136,870.337421 m /speed15.090394134719013 m/s; reserve159.93371319719733 kg.
  Exactly8,798 new arcs, zero reused; measured-useful-progress leaves radius1.5.
  Seam/orbit closure, actual unreset arrival, physical rank and physical validation
  remain unestablished. The first-pair stop is the completed checkpoint, not the
  end of the authorized campaign.
- The [genuine original-generation cold receipt](experiments/0461-first-correction/parent-check-01/receipt.json)
  returned0 before source extension on original first181/runtime/Q/logical repo:
  953.633 s wall /928.679 CPU. The [independent countersign](experiments/0461-first-correction/parent-check-independent-review-01/countersign.json)
  passed after7.400 s with source/runtime, original owner, ordered events, accepted
  pair, process seal and raw archive custody bound. This evidence/documentation
  stage repeats no runtime suite and changes neither original Q nor source181.
- The accepted-center surrogate is refused by cumulative-column-drift and
  endpoint-secant-outside-measured-envelope; its saved plan leaves all seven
  columns unresolved and lists28 signed observations. That is not an automatic
  full-refresh selection. Next qualify cheaper explicitly scoped arrival-only
  measurement on axes3/4/6 with the other controls fixed and a measured-width
  local cap; unmeasured columns remain undefined and a scoped refusal cannot
  establish seven-control infeasibility. The external183-source candidate has
  focused evidence only; genuine E47-parent bridging, scoped execution/replay
  and imported closed-parent unreset paths still require their own full/source/
  native qualification and publication/preflight before science. This Q does
  not qualify that successor. No consumed claim or old observation cache is reused.

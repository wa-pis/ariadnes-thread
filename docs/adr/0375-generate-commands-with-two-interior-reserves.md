# 0375 — Generate commands with two interior reserves

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted within the user's six-hour campaign
Implementation: not started; artificial qualification precedes one new E25 solve
Scope / milestone: M3; stronger fixed generation, unchanged physical admission
Base revision: `3f93e2eb2e4439f28934a5d2b70324777c7f819a`
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e25-interior-generation-policy), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-generate-a-command-with-fixed-interior-block-reserves)
Supersedes / Superseded by: none; legacy E24 behavior/evidence remain unchanged

## Context, options and decision

[ADR0374](0374-record-strict-velocity-boundary-refusal.md) records one consumed
refusal with a tiny exact velocity regression at the solver's zero-slack boundary.
Relaxing the scientific gate or replaying E24 is rejected. Merely targeting and
requiring the same positive reserve could reproduce that boundary after rounding.
Choose one fixed two-block interior generation recipe, followed by unchanged
independent and native checks. Reuse the maintained entry; add no adapter chain.

The fixed method name is `central-slsqp-interior-two-block-v1`.

| Normalized squared-norm gain | Solver target | Exact delivered-word floor |
| --- | ---: | ---: |
| Position |2e-8|1e-8|
| Velocity |2e-5|1e-5|

Targets and floors are separate immutable literals, not user numeric options.
The2xgap leaves engineering slack for solver arithmetic/command rounding. It is
not a theorem bounding either error. At the saved5013.44m/s baseline, the velocity
floor represents about0.0251m/s predicted norm decrease, versus0.00721m/s mixed
velocity defect observed in ADR0372. This comparison is a planning heuristic,
not an uncertainty bound or forecast for a new direction. If a baseline block is
exactly zero, require its delivered prediction exactly zero; use no epsilon.

## Fixed method and unchanged conditions

Keep ADR0373's complete nominal/full central matrix, x0/r0, h/4 box, original
parameter-to-command mapping, all159novelty records, mass/coast/epoch checks,
zero start, one SLSQP call, analytic Jacobians,ftol1e-10,maxiter100 and objective.
Callbacks subtract the NEW solver targets. After one exact round to delivered
words, independently recompute gains and enforce the lower delivered floors.
The earlier position reserve remains the1e-8delivered floor; never silently
reinterpret legacy `position_reserve`. Record all four literals explicitly.

Add one recognized optional `generation_method` enum through authenticated request,
bundle and proposal. Its absence preserves legacy E24 bytes/behavior. Reject unknown
names or mismatched identities; never infer a method from a failed output. The new
method records its targets/floors and delivered floor flags. Constructor and
independent Decimal90 auditor implement their own fixed policy literals. The
collector binds method identity and otherwise preserves the same physical path.
Keep existing modules/public functions/phase entry; no dynamic reserve tuning,
new dependency, refused-z restart, clipping, second solve or radius sweep.

## Qualification, one execution and stop rule

Qualify legacy/new manufactured methods, exact target-versus-floor behavior,
near-target rounding with passing floor, below-floor refusal, zero/rank/cancellation,
unknown/mismatched policy, all provenance/domain/mass/count/clock guards and the
actual full cold3-objective/9-arc path. Then focused tests, both full portable/live
lanes,Ruff,strict OpenSpec, exact source evidence and qualified commit/push.

After fresh unchanged resource/input/canonical admission, the existing grant
ending2026-12-12 18:05:31 Europe/Samara authorizes ONE E25 constructor/proposal audit/
conditional nominal trial/result audit. Keep60/60/180/60/420s and60/120native subcaps,
max1optimizer/3objectives/9arcs. The new request/output/source/method identity
separates it from consumed E24. No extra closed refusal adapter is needed because
its operands are not used in the solve. Preserve every result; no fallback.

Final scientific gates stay weighted actual reductions>0.001 against BOTH
baselines, ratios>=0.25, both actual SI blocks nonregressing, original replay/
mass/resource/clock checks, with closure separately1000m/0.01m/s. Predictions are
frozen before native work; first native baseline must match saved words exactly.
No target/model/kernel/scenario change or global convergence claim is included.
A complete or refused E25 consumes this method episode. Another direction needs
a separately justified bounded question, not automatic small-step chaining.

## Consequences, verification and revisit conditions

This should permit an informative new physical trial while making no promise that
it is feasible inside the fixed box or that the final target is reachable. Both
independent read-only method reviewers accept the explicit2xtarget/floor design.
This design uses saved facts/analytic interpretation only: no E25 point, solver,
SPICE query or propagation. Verify links/facts/diff/strict and push before code.
Automation stays PAUSED; authorized current-chat work continues to the budget.

# 0338 — Seek joint terminal progress after the measured trade-off

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted
Implementation: not started; E18.1 design only
Verification: source and retained-summary interpretation; no numerical test or candidate
Scope / milestone: M3; prospective E18 command-proposal experiment
Base revision: `52c9eebbe332a03256bbcfec7d34b306ddea0ac4`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-seek-joint-terminal-progress-without-a-positionvelocity-trade-off), [recipe](../../openspec/changes/refine-physical-trajectory/design.md#joint-terminal-progress-after-e1715-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; adds a prospective policy and preserves historical E17 meanings

## Context and constraints

[ADR0337](0337-measure-admitted-candidate-comparison.md) verifies one same-model
weighted-cost improvement with position_worsened=true, velocity_worsened=false,
trade_off=true and nominal_closure=false. Its saved position errors are
115634569.63873115m ->116194298.964783m and velocity errors
5013.442148329756m/s ->5011.998984579478m/s. These values are copied, not recalculated.

The source minimizes `F = .5 * (||position_error/1000m||^2 +
||velocity_error/.01m/s||^2)`. These scales already reflect the target tolerances.
The sum permits a velocity contribution decrease to compensate for a position
contribution increase. Separate worsening flags are reported, but do not enter
the old improvement predicate. E17.15 therefore satisfied its declared cost gate;
the gate did not promise progress in each metric or joint target closure. No new
block contributions, ratios, sensitivities or causal force calculations are made.

The selection policy permits the observed trade-off; that observation alone does
not establish a force bug, wrong ephemerides or unavoidable physics. Five old forward columns plus
one H16 angular column remain an uncertain local proposal model. This observation
neither certifies those columns nor identifies another unique cause of nonclosure.

## Options considered

- Change weights until the position miss falls: changes preferences, but still
  permits one error to worsen; defer rather than tune weights from one outcome.
- Keep BVLS and reject trade-offs afterward: useful acceptance rule, but the same
  frozen solve may return the same measured point. A filter alone is not a new
  command-generation method.
- Preserve the cost and add two predicted-block constraints plus an actual joint
  progress gate: select. Use installed SciPy, the same six variables, local box,
  physical model and tolerances; no derivative campaign or new physical solver.

## Decision and rationale

The linked OpenSpec recipe specifies one future SLSQP solve of the saved affine
model with two block inequalities, analytic gradients and the original box. Keep
1000m/.01m/s residual scales, old strict .001 decrease/.25 agreement, command
mapping/mass/coast/novelty, source/runtime/kernel and replay/time gates unchanged.
The optimizer's numerical stopping tolerance is not an acceptance slack.

Prospectively add `joint_target_progress = improvement and not trade_off` using
the independently checked Decimal60 norm comparisons against each baseline. Keep
all old fields and their meanings; do not relabel E17.15. One block may be equal
if the other provides the old required strict cost decrease. No new per-block
epsilon, arbitrary progress percentage, cost weight or physical tolerance appears.

[The SciPy SLSQP API](https://docs.scipy.org/doc/scipy-1.17.0/reference/optimize.minimize-slsqp.html)
and [pinned 1.17.1 source](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_slsqp_py.py)
support bounds, inequality constraints and supplied Jacobians. The existing
[BVLS interface](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.optimize.lsq_linear.html)
provides variable bounds rather than those two block constraints. These sources
support the method interface, not feasibility, convergence or mission performance.

E18.2 must qualify the complete affected versioned producer/auditor/trial/caller
path on manufactured inputs. E18.3 is one later explicitly authorized conditional
pipeline: one saved proposal, independent admission, then only if admitted/novel
one baseline/candidate/baseline trial and conditional result audit. No extra
approval is required between already authorized conditional substeps. No execution
or automatic continuation is granted by this design or a scheduler restart.

## Consequences and revisit conditions

This directly prevents an accepted future joint-progress claim from sacrificing
position or velocity. It is intentionally more restrictive than old weighted
improvement, not a proof that such a step exists. Constraints on the affine
prediction can fail on the actual trajectory. A pre-native refusal stops dispatch.
Actual regression does not terminate baseline-last or suppress the one audit of a
complete timely three-row result; its joint=false classification then ends further
continuation. Preserve raw return/diagnostics with no retry, box expansion or physics
change. A future alternative model, free-variable set or objective needs a separate
reasoned decision; none is silently selected here.

Actual joint progress still is not the1000m/.01m/s target, independent physical
accuracy, strict M3 closure or safety. A monotone policy may eventually need revision
if a larger nonlinear route needs an intermediate trade-off; no global convergence
or global infeasibility claim is made. Automation stays PAUSED.

## Evidence and verification

[Source facts](experiments/0338-source-facts.json) and
[independent source interpretation](experiments/0338-source-review.json) authenticate
the retained capsule and exact objective/solver/policy texts.
[Independent exact-draft review](experiments/0338-draft-review.json) and
[document verification](experiments/0338-document-verification.json) check the exact
draft, WHEN/THEN scenarios, references/anchors, protected history/runtime/legacy,
diff and strict OpenSpec. Only E18.1 is completed. No model assembly, cost/norm/
prediction/audit/solver evaluation, tests, scientific imports, physical-resource
contents, SPICE or integration occur; implementation and all numerical claims are deferred.

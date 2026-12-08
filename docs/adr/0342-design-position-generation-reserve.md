# 0342 — Add a position reserve to command generation

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted for prospective E19 design only
Implementation: not started; no scientific calculations or tests performed
Verification: source facts and independent exact-draft review; numerical suitability unproved
Scope / milestone: M3; E19.1 generation-only position reserve
Base revision: `45f124f17c6512f97ce332de7d3d27ea7024f2a1`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-generate-with-a-position-reserve-without-relaxing-admission), [recipe](../../openspec/changes/refine-physical-trajectory/design.md#position-generation-reserve-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; extends ADR0338 for a future version, preserves qualified E18 sources and all historical results

## Context and constraints

The user requests a position-improvement reserve without weakening strict checks,
with design/documentation only and no new calculations. [ADR0341](0341-diagnose-saved-prediction-refusal.md)
already establishes one final-mapped predicted position increase of about14.45micrometres,
while velocity and weighted progress pass. Those observations are copied, not
recomputed. The remaining predicted position miss is about115635km; removing the
small admission failure would not establish target closure. Whether that small
violation arose in solver arithmetic or mapping remains unassigned.

## Options considered

- Reduce ftol or accept a small position regression: reject. Solver precision is
  not the final scientific rule; relaxing admission contradicts the request.
- Shift only the optimizer's position constraint inward by a fixed normalized
  reserve: select. Reuse the same objective, chart, model and installed solver.
- Require the same shifted threshold again after mapping: do not select. This
  would create another exact acceptance boundary and change the admission contract.
  A guaranteed retained reserve would instead need a separately chosen stronger
  policy, such as separated generation and retention levels; none is adopted here.

## Decision and rationale

The linked recipe changes only generation from gp(z)>=0 to gp(z)>=rho_p,
where rho_p is the exact decimal policy constant0.00000001. The installed solver
receives its recorded binary64 operand; the exact decimal and its float/hex forms
are authenticated together. The declared100*ftol headroom is a fixed engineering
choice alongside unchanged ftol1e-10, not a measured sufficient buffer, an error
bound, a physical tolerance or a new cost weight. It is fixed before qualification;
there is no adaptive tuning, target shrinking, second start or retry.

Keep velocity constraint gv>=0, all analytic Jacobians, weighted objective,
original81 center/six variables/hybrid B/box/four inputs, command mapping, mass,
epochs/target/runtime/kernels and all old tolerances/acceptance rules unchanged.
Use one SLSQP call from zero, maxiter100/dispFalse, under the existing60s producer
budget. Zero must remain inside the original box; it is intentionally outside
the new position inequality. No feasibility-restoration solve is added. A zero
or too-small position baseline cannot support this method's fixed reserve:
if the finite frozen producer quantity P0/Cp is below rho_solver, refuse this
proposal method before solving; equality is allowed, and no global or physical
infeasibility claim follows. Do not silently disable the position reserve.

After ordinary box construction and rounded command mapping, admission still
uses the old Decimal60 r0+B*actual_delta checks: both blocks nonincrease, strict
weighted decrease>.001, and every domain/novelty/source/receipt rule. There is
no new hard mapped-rho gate or strict-positive substitute for old equality.
Retain mapped normalized position gain and target-attainment diagnostics from
internal Decimal60 operands, never displayed float residuals. A point may pass
old admission while failing the generation target after rounding; it must then
say reserve_met=false and must not be called a retained positive reserve.

Preserve available final candidate/prediction and their diagnostics before any
refusal is raised, so the E18.3 missing-subrecord problem is not repeated. The
future v5 producer/auditor/trial/caller and diagnostics-v3/source-contract-v3 must
migrate together; model-v1 and old capsules stay immutable. No new public API or
dependency is needed. Implementation is limited to the affected archived research
cohort and its connected manufactured qualification.

## Consequences and revisit conditions

This targets the interior of the original predicted-position admissible region.
It neither guarantees a feasible point nor a retained quantitative reserve,
actual joint progress, local-model validity, physical accuracy or target/M3/safety
closure. The actual three-row audit keeps old strict rules against both baselines;
reserve diagnostics never promote joint_target_progress or nominal_closure.
If qualification or a separately authorized experiment fails, retain the result
and stop; changing rho, the objective, box or model is another explicit method
revision, not an automatic sweep. A demanded guaranteed retained margin would
require revisiting this generation-only choice.

## Evidence and verification

[Source facts](experiments/0342-source-facts.json),
[independent exact-draft review](experiments/0342-draft-review.json) and
[document verification](experiments/0342-document-verification.json) bind the
authenticated four source excerpts, copied saved observations, exact design and
WHEN/THEN scenarios, references/anchors, protected history/runtime/legacy, diff
and strict OpenSpec. The [SciPy SLSQP API](https://docs.scipy.org/doc/scipy-1.17.0/reference/optimize.minimize-slsqp.html)
describes inequalities/Jacobians and ftol's stopping role; the
[pinned wrapper](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_slsqp_py.py)
supports the chosen argument path, not feasibility, convergence or this buffer size.
No scientific modules are imported, no formulas, models, candidate/gate/solver
calculations or manufactured/live tests run, and no physical resources, SPICE or
integration are used. Automation stays PAUSED. E19.2 needs an implementation
instruction; E19.3 requires qualified commit/push and later explicit execution.
No new computation is authorized by this design or its commit.

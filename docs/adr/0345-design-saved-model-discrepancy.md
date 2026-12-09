# 0345 — Diagnose the saved prediction discrepancy before another command

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted for E20 design only
Implementation: not started; E20.2/E20.3 reserved for later instructions
Verification: source/saved-identity and independent draft review; no numerical evaluation
Scope / milestone: M3; saved E19.3 model discrepancy
Base revision: `811a3a83842e519703f37e56d559fbf8102d62ab`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-localize-the-saved-model-discrepancy-before-changing-the-search), [recipe](../../openspec/changes/refine-physical-trajectory/design.md#saved-two-leg-model-discrepancy-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; preserves ADR0342/0343/0344 and their consumed grants

## Context and constraints

The user requests explanation of E19.3's actual/predicted improvement ratio and a
next-step design without new calculations, followed by OpenSpec/ADR, commit and
push. Read retained data and authenticated source text only. No scientific formula,
model, candidate, norm, cost, ratio, derivative, solver, audit or test is evaluated
in this design stage; no scientific import, physical-resource read, SPICE or
integration occurs. File hashes, archive/word identities and document checks are
bookkeeping. Automation remains PAUSED.

[ADR0344](0344-record-position-reserve-comparison.md) already audited predicted
weighted reduction8493680.323873530354... and actual469703.940858661573...;
quality_ratio=0.05530040252850649 fails the unchanged0.25 gate. These values are
copied, not recomputed. Both actual miss norms decrease, the two replay differences
are zero, trade_off=false, but improvement/joint_target_progress/nominal_closure
remain false. The remaining position miss is about115634km. The ratio is a
local-model usefulness test, not accuracy or probability of mission success.

## What the sources establish

The affine response model is separate from the nominal force/integration model.
Its six columns use five saved one-sided forward probes at the fixed81 center
and one centered nominal H16 secant for chart axis1 (zero-based). The analytic
SLSQP Jacobians differentiate this affine surrogate. They do not prove that B is
the derivative of the integrated trajectory. Model-v1, original box, objective,
scales, epoch/state/spacecraft and physics remain unchanged through E19.3.

Final prediction uses B times the displacement of the emitted rounded commands,
not unrounded optimizer z or A*z. The actual row uses those exact parameter/control
words, and prediction is reanchored to baseline-first. Both independent audits
already checked these joins and the cost arithmetic. Thus the confirmed immediate
explanation is that this affine surrogate overpredicts the nominal-model cost
reduction at this command. A mapping substitution, baseline drift or unobserved
timeout is not needed to explain the recorded failure. Exact replay does not rule
out shared deterministic integration error. The numerical source of the response
discrepancy is still unassigned.

There is a useful exact saved anchor: candidate axis1 word
`0x1.70eaa523fed4ap-1` equals positive-sixteenth plan/trial index1; its stored
actual_delta[1] and model.u16 share `0x1.2e36ee6a20000p-18`.
The anchor's other five parameter words equal baseline words. All six candidate
feasibility actions were unchanged. These are bit/identity observations, without
scientific arithmetic. They permit a later decomposition into a measured pure
axis1 leg and a measured remaining-five-plus-interactions leg using saved data.

Prior [ADR0319](0319-measure-profile-sensitivity.md) and
[ADR0321](0321-measure-sixteenth-response.md) measured finite-span/profile
sensitivity; [ADR0322](0322-design-one-bounded-command-trial.md) explicitly treated
the hybrid B as experimental. Those results do not prove which column is wrong,
identify the accurate numerical profile or establish a true derivative.

## Options considered

- Lower0.25, loosen block/target tolerances or increase the reserve: reject.
  This would change acceptance or generation without diagnosing prediction quality.
- Increase SLSQP iterations or switch stacks: defer. The saved solve succeeded;
  solving the same surrogate more closely is not an evidenced repair of B.
- Immediately shrink the search region or rebuild derivatives: potentially useful
  later, but selecting a radius/step/column now would outrun the saved evidence.
- Diagnose the already measured command through the exact saved H16 anchor:
  select. It adds no trajectory evaluations or candidate search and can localize
  the discrepancy between two observable groups with existing data.

## Decision and rationale

The linked OpenSpec recipe is authoritative. E20.2 will be separately instructed
manufactured-only qualification of one small archived worksheet and its independent
verifier, reusing the existing60s offline guard. E20.3 will require its own explicit
instruction for one saved-data worksheet and one independent audit, each under60s
including readback/finalization, zero native objectives/arcs/SPICE calls. No new
public API, dependencies, optimizer or physical model is needed.

Use the exact frozen B, actual_delta, scaled baseline/candidate residuals and
positive-H16 anchor. Report each of the six predicted/observed residual changes,
two observed response legs, their model defects, and signed position/velocity
cost-gap terms. Separate exact-rational diagnostic identities from the existing
Decimal60 gate replay. Do not square displayed rounded predicted_residual floats.
The full algebraic identities and acceptance/qualification rules are in OpenSpec;
they are symbolic here and have not been evaluated on any inputs.

This selects a diagnostic, not a corrective model. The first leg compares the
centered-column prediction with the already observed positive-H16 response. The
second includes the other five changes AND their interactions at the shifted
axis1 anchor. Its error cannot uniquely blame one of those columns. Cost-gap
cross terms cannot be assigned uniquely to a control or physical force.

The general scientific response to a poorly predictive local model is to control
its use or improve its fidelity while retaining actual validation. The
[primary Ceres explanation](https://ceres-solver.readthedocs.io/latest/nnls_solving.html#trust-region-methods)
describes actual/predicted reduction as a model-quality measure; the
[pinned SciPy1.17.1 helper](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_lsq/common.py)
uses that ratio to control a trust-region radius. This supports a future option,
not adoption of Ceres, replacement of our SLSQP path, a prescribed radius or
permission to continue the search now.

## Consequences and revisit conditions

This can identify where the saved prediction loses agreement and which residual
block/cross term accounts for the cost gap. It cannot separate derivative error,
finite-span nonlinearity, coupled-control interactions and deterministic numerical
error into unique physical causes. Large residuals make a residual-error cross
term relevant algebraically; its measured magnitude is not yet known.

After an independently audited E20.3 result, choose a separately scoped remedy:
implementation/word inconsistency would require a correction and requalification;
a consistent discrepancy would motivate a bounded model-fidelity or smaller-step
design. Neither branch automatically selects a column, radius, profile, new
candidate, center or run. Do not refit B to this point, accept E19.3 retroactively,
continue D17/D18, or change .001/.25/block nonregression/1000m/.01m/s or physical
gates. Stop after any refusal, inconsistency or complete diagnostic outcome.
No true derivative, physical accuracy, convergence, target, M3,99% or safety claim
follows from diagnostic arithmetic agreement. Earlier evidence stays immutable.

## Evidence and verification

[Source facts and copied identities](experiments/0345-model-source-facts.json)
bind the0344 capsule/summary, raw proposal/audits/result, source excerpts, hybrid
model construction, exact delivered words and saved H16 anchor. The independent
[draft review](experiments/0345-draft-review.json) and
[document verification](experiments/0345-document-verification.json) check the
symbolic design, WHEN/THEN scenarios, exact draft/source identities, links/anchors,
protected history/runtime/tests/CI/dependencies/legacy, diff and strict OpenSpec.
E20.1 is documentation only; E20.2/E20.3 and all new arithmetic/tests remain
unstarted. The qualified194-test suite and public portable/live tests are not
repeated for prose changes. Automation remains PAUSED; commit/push grants no
scientific execution authority.

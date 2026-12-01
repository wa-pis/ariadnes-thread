# 0307 — Diagnose the saved xtol stop offline

Date: 2026-12-01 (Europe/Samara)
Decision status: accepted under resumed bounded research authority
Implementation: one saved-data analysis and independent arithmetic audit complete
Verification: artificial/source/saved-data checks pass; no new physical outcome
Scope / milestone: M3, interpretation of ADR0306, not a new mission experiment
Base revision: `bec064f`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-direct-physical-exploration-from-operational-qualification), [design](../../openspec/changes/refine-physical-trajectory/design.md#saved-xtol-diagnosis-2026-12-01), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; preserve ADR0305/0306 and all scientific settings

## Context and constraints

ADR0306 stopped by xtol with a large physical residual before reaching the larger
compute cap. The user resumed five-minute research automation. The next question
is what the saved objective trace and the pinned optimizer source actually show,
without another propagation or a changed tolerance.

## Options considered

- Raise max_nfev again: defer; the observed stop was not its limit.
- Change tolerances or infer a physical minimum: reject; neither is supported.
- Analyze the saved trace and actual SciPy stopping code first: selected.

## Decision and rationale

Freeze ADR0306 evidence ZIP SHA256
`8aa1def3091ad5bf5fc6ab0cb9837a46c5ba33c7d942c996868e26f51e9d4f1f`
and raw result SHA256
`9a145c3f895db18baefabacc977100f38c9305db40c1f373de5fc2b75073bdb6`.
Inspect pinned local SciPy1.17.1 primary source, not a recalled generic xtol rule.
Use one60s analyzer process budget to classify
saved six-probe Jacobian batches and other objective points, check the known
nfev/njev accounting, compute observed parameter/residual displacements and bound
distances, and compare actual residual changes with the previous saved finite-
difference linearization. Existing NumPy SVD may describe that saved matrix.
No scientific native imports, SPICE, integration, optimization, extra objective
calls, retuned parameters/tolerances or archive rewriting are permitted.

The analyzer must use actual stored coordinate changes, not presume ideal FD
increments. Require unambiguous six ordered one-coordinate probes before forming
a Jacobian; otherwise retain ambiguity. Compare recovered batch counts with12
Jacobians/22 base calls/94 total calls. Use manufactured affine and rejected-step
fixtures plus independent source/saved review. Preserve raw metrics and source
hashes. No offline linearization is an independent physical truth or a proof of
noise, instability, infeasibility or a global/local optimum.

## Consequences and revisit conditions

This can distinguish an observed small-step stop from budget exhaustion and show
whether saved trial directions predicted a decrease that actual trials missed.
Raw solver steps, trust radii, actual/predicted reductions and gradient internals
were not logged; do not reconstruct them as exact facts from rounded new x.
Any proposed new physical probes or algorithm change requires a separately
recorded hypothesis and scope, keeping model and scientific tolerances fixed.
Automation may continue ordinary reversible preparation; stop for a genuine user
choice, not merely because the next routine step needs documentation.

## Evidence and verification

[Result](experiments/0307-saved-xtol-diagnosis-result.json) and
[retained worksheet, logs, source pins and independent audit](experiments/0307-saved-xtol-diagnosis-evidence.zip)
preserve the original preparation contract and its amended pre-result version.
The analyzer ran once: seven artificial checks passed before saved-data analysis;
external runtime0.205058s/internal0.116846s, below the enforced60s timeout.
The separate stdlib Decimal60 audit passed in0.001907s, including three artificial
arithmetic identities. No new physical objectives, SPICE queries, propagations,
optimizer calls or TudatPy/SPICE imports occurred.

The unambiguous trace contains12 ordered six-probe Jacobian batches and22 other
objective points,94 total, matching SciPy's saved nfev22/njev12. All21 observed
objective displacements are compared against the preceding saved Jacobian base.
The last six trials88–93 use returned/base81. For all six, an ordinary saved
secant linearization predicts lower weighted cost while the measured cost rises.
For trial93 the predicted reduction is+27305.491119, measured reduction-28054.166809;
the norm of measured-minus-predicted scaled residual is0.22189688939. These are
scaled cost/residual diagnostics, not position in metres or velocity in m/s.

The observed parameter displacement81→93 has norm1.9577911772236235e-8,
smaller than the source xtol expression2.8901298937089657e-8 at81. Only93 of the
six tail points crosses this expression. Pinned SciPy1.17.1 uses
`norm(step) < xtol*(xtol+norm(x))` in `_lsq/common.py:705`; `_lsq/trf.py:359`
checks termination before accepting the trial. A rejected trial can therefore
stop the algorithm while it returns the earlier accepted81. `success=true`
means positive termination status (`_lsq/least_squares.py:1035`), not closure.
The observed saved delta is rounded `x_new-x_base`, not the exact raw internal
step. The ordinary secant model is not SciPy's augmented/reflected trust-region
quadratic model; its prediction must not be called the solver's logged reduction.
Source hashes and independently checked source claims are in the archive.

The saved returned point is interior to the parameter chart, with minimum relative
bound distance0.0670623; this does not remove physical constraints. Its reconstructed
scaled secant matrix has descriptive condition number3539.50 and rank6 at the
stated descriptive cutoff. SVD was not independently recomputed and establishes
neither a continuous derivative nor absence of ill-conditioning elsewhere.

The Decimal audit independently confirms grouping, previous-J accounting, all six
cost signs, residual predictions, observed delta norms and the source xtol RHS.
Maximum binary64/Decimal differences are1.852e-5 for predicted cost reductions,
1.010e-5 for measured reductions and2.534e-11 for residual discrepancy norms.
Arithmetic-check tolerances0.001 and1e-7 apply only to this saved readback, not to
scientific gates. The audit imports no NumPy/SciPy/TudatPy/project runtime.

The next hypothesis is inaccurate local finite-difference response along these
small trial directions. This evidence does not distinguish truncation,
nonlinearity or integration/numerical effects, prove a minimum or infeasibility,
or authorize changed tolerances. A separate local directional/probe diagnostic
is the useful next question; simply increasing max_nfev again is unsupported.
No physical probe or new optimizer episode was performed here. ADR0306 returned
residuals115634569.63873115m/5013.442148329756m/s remain unchanged and outside
1000m/0.01m/s. Physical qualification, independent dynamics and safety remain open.

Repository runtime/tests/CI/dependencies remain unchanged. Full src/tests and the
worksheet Ruff pass; portable/live pytest was not repeated for archived evidence.
[Documentation verification](experiments/0307-doc-verification.json) records pins,
links, protected history, diff and strict OpenSpec. Automation remains ACTIVE for
the next bounded preparation under the same model/inputs/scientific tolerances.

## Administrative budget correction before execution

Preparation exceeded the initial1800s source-work estimate before any analyzer
invocation or new scientific work. A filesystem wall-clock observation measured
4298s since the initial orientation receipt; this is not a continuous monotonic
measurement. Preserve the initial contract separately and do not claim its time
gate passed. Under the user's compute-first authority, remove this administrative
source-duration gate for the current offline diagnostic; retain the enforced60s
analyzer timeout and every data/scientific boundary. This changes neither the
scientific question nor numerical tolerances and does not retry an experiment.

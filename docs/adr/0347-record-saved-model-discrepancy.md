# 0347 — Localize the saved prediction gap in the velocity response

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted for retained diagnostic evidence
Implementation: E20.3 complete once; conditional independent audit complete once
Verification: exact rational identities and separate historical Decimal60 parity PASS
Scope / milestone: M3; E20.3 under ADR0345/0346
Base revision: `d9712d1c84532d7c061db97f1832462d4de4af4b`, clean pushed dev at admission
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-localize-the-saved-model-discrepancy-before-changing-the-search), [recipe](../../openspec/changes/refine-physical-trajectory/design.md#saved-two-leg-model-discrepancy-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; preserves every earlier result and consumed grant

## Context and constraints

The user's2026-12-09 continuation/automation instruction authorizes this one
conditional saved diagnosis after qualified ADR0346 commit/push. Fresh independent
metadata/source admission authenticates the fixed0344 capsule/summary, all13
qualified sources and15 staged source/input identities, pinned Conda3.12.14/-I/-B,
clean dev==origin/dev, fresh paths and no pending conflicting calculation.
Only the saved exact positive-H16 anchor and E19.3 command/B/residual words are used.
No SPICE/native/resource-content read, propagation, solver, probe, new candidate,
B refit, threshold or physical-model change occurs. Automation was enabled and
is now PAUSED after the independently verified outcome, as required by the recipe.

## Options considered, decision and rationale

Run the qualified fixed worksheet once and, only after complete timely consistent
readback, its independent verifier once. Another trajectory or optimizer solve is
unnecessary for this saved question. Keep exact rational diagnostic identities
separate from the original Decimal60 acceptance trace; neither replaces the other.
Retain signed terms and explicit interactions instead of assigning percentages or
an individual causal column. The second leg includes five control changes AND
their interactions with the shifted anchor.

## Observations

The six residual telescoping identities and position/velocity/total cost identities
close exactly, with no epsilon. Independent expanded algebra and separate Decimal60
trace agree. The following rounded values only display those exact output records;
all costs use the unchanged dimensionless weighted residual scales, not SI norms.

| Block | Predicted reduction | Actual reduction | Predicted minus actual |
| --- | ---: | ---: | ---: |
| position | +66.855311 | +78041.4072 | -77974.5519 |
| velocity | +8493613.47 | +391662.534 | +8101950.93 |
| total | +8493680.32 | +469703.941 | +8023976.38 |

The velocity block overpredicts improvement; the position block improves more
than predicted and partially offsets that positive gap. Both actual miss norms
still decrease. The saved quality_ratio remains0.05530040252850649<0.25;
improvement/joint_target_progress/nominal_closure remain false, trade_off=false,
and mapped_reserve_met=false. No E19.3 candidate is admitted retroactively.

The total signed five-term expansion is:

| Term | Weighted cost-gap units |
| --- | ---: |
| anchor_square | +7.35329431 |
| interaction | +101.762732 |
| model_anchor | +1064658.66 |
| model_other | +6958851.13 |
| other_square | +357.482503 |

Both observed legs have nonzero model defects. The signed linear term is
+8023509.78, quadratic term
+466.598529; their exact rational sum equals the
gap. A small residual defect can therefore matter through its product with the
large existing residual. These terms localize the saved discrepancy algebraically;
they do not identify a unique faulty derivative, force or numerical profile.

The descriptive model-versus-nominal residual discrepancy components are
`[-374.8352615478002, 271.53714957494435, -1108.8730911786047]`m and `[0.02253713102585382, -0.2858145844269319, 0.10477320063226853]`m/s in the frozen coordinate convention.
These are differences from the affine prediction, not true physical-error bounds
or target-miss norms. Shared deterministic integration error remains unexcluded.

## Consequences and revisit conditions

This completes the diagnostic question, not the mission goal. Increasing SLSQP
iterations on the same affine surrogate is not an evidenced repair. A reasonable
next design is a bounded test of local-model fidelity at a smaller displacement,
retaining actual physical validation and every strict gate. Rebuilding derivatives
is another possible remedy, not uniquely required by this observation.
The current recipe requires stopping before adopting a radius, new B/profile/rho,
new candidate or trajectory. A separately scoped scientific choice/design must
specify fixed inputs, comparison/oracle and budgets before such a run. Automation
is PAUSED; no repeat of the worksheet/audit or E19.3 is authorized.
No physical accuracy, feasible command pair, target closure, M3 or safety proof.

## Evidence and verification

[Result summary](experiments/0347-model-discrepancy-result.json),
[raw report, independent audit, identities, claims, complete logs and receipts](experiments/0347-model-discrepancy-evidence.zip)
and [document verification](experiments/0347-document-verification.json) retain
one worksheet and one independent audit, original60s guard each. Inclusive caller
times are 0.136347125s and
0.137689084s. Returned/stored payload/receipts/parents
match; late vetoes absent; both process groups absent;18 post source/input identities
match. Independent saved evidence review passes without rerunning scientific work.
Four new manufactured administrative entry checks and Ruff pass; the unchanged
83-method scientific qualification and public runtime/tests/CI/dependency suites
are reused by identity. Strict OpenSpec, local links/anchors, protected history,
legacy hash, archive manifests, CURRENT length and clean diff are checked separately.

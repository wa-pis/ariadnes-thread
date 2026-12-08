# 0344 — Record the position-reserve physical comparison

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted as bounded experimental evidence
Execution: E19.3 consumed once; complete proposal/audit/trial/audit pipeline
Verification: independent proposal and result audits PASS; strict progress gate fails
Scope / milestone: M3; fixed ADR0342/0343 command proposal
Base revision: `ae7b95b0861504fce25d97c092e8470fab933794`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-generate-with-a-position-reserve-without-relaxing-admission), [recipe/outcome](../../openspec/changes/refine-physical-trajectory/design.md#position-generation-reserve-real-outcome-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; preserves ADR0342/0343 and all historical evidence

## Context and constraints

The user explicitly authorizes one E19.3 after input/resource/budget checks,
with independent proposal/result audits, retained evidence, commit and push.
Reuse the qualified 35-source/two-metadata v5 cohort unchanged. Freeze four
input roles, model-v1, six variables, original box/zero start/objective/Jacobians,
rho policy0.00000001, ftol1e-10/maxiter100, physics, epochs, mass and tolerances.
The conditional grant includes native and audit substeps without another approval.
Automation stays PAUSED; no heartbeat or competing science job owns this episode.

## Options considered, decision and rationale

Run the authorized conditional pipeline once using existing qualified entries.
Do not tune rho, repeat the solve, accept a smaller quality ratio or change the
physical model after observing the result. A ready proposal must first pass its
independent audit; only then admit the exact physical resources and trial.
A complete timely result receives its one independent audit even when actual
progress is false. This preserves the difference between trustworthy evidence
and a successful command step.

Fresh staging verifies all41 initial files; native admission binds the two new
proposal/audit files separately (43 total). All44 package sources, scenario and
reference, four Conda records and15 resource hashes match the frozen identities.
Tudat version/two directory getters are checked without an extra environment
build; the unchanged first native row performs runtime/kernel/environment admission.
The trial makes exactly3 objectives/9 attempted and completed arcs. Postreadback
106 fixed identities match, four child process groups are absent, and no competing
job remains. Raw payloads, returned/stored receipts, argv, first-error fields and
readbacks agree; all deadlines pass. The native239-byte Tudat warning is retained
and is not an invented refusal gate.

## Observations

One SLSQP call returns success/status0 after10 iterations. The emitted rounded
proposal passes strict predicted-position and velocity nonincrease and the old
weighted decrease gate. Independent proposal audit passes. Normalized mapped
position gain is9.99978200048527723627001517862082616705024917081459525871915E-9,
below the exact1E-8 generation target: reserve_met=false under both the model
baseline and first-baseline reanchoring. This is diagnostic only under ADR0342;
no guaranteed retained margin or relaxed admission is claimed.

| Actual nominal-model miss | Baseline first/last | Candidate |
| --- | ---: | ---: |
| Position (m) | 115634569.63873115 | 115633894.73990835 |
| Velocity (m/s) | 5013.442148329756 | 5013.434336075674 |

Both misses decrease (about674.9m and0.0078123m/s). Both baseline replays have
exactly zero state/mass differences. Trade_off=false, position_worsened=false
and velocity_worsened=false. Nevertheless the strict old improvement test fails:
actual weighted decrease469703.94085866157... versus predicted8493680.32387353035...
gives quality_ratio0.05530040252850649, below the unchanged0.25 threshold.
Both actual decreases exceed0.001, but the quality margin is negative
(-1653716.1401097210...). Thus improvement=false and joint_target_progress=false.
Independent result audit passes the evidence with these negative decisions.
This ratio measures agreement of this local prediction with this nominal trial;
it is not a probability, trajectory accuracy percentage or mission success rate.

Physical wall time7.983899332990404s, native internal8.026131833990803s,
guard8.158902458992088s and caller/readback8.644761292001931s all satisfy their
original120/180s limits. Producer/proposal-audit/result-audit guards take
0.2943742089846637/0.07013354200171307/0.07461541600059718s under60s each.

## Consequences and revisit conditions

This version gets through the final predicted-position gate and records measured
nonregression in both actual blocks. It does not satisfy the accepted quality
gate or the1000m/.01m/s nominal target. The remaining miss is about115634km and
5.013km/s. There is no physical-accuracy, integration-convergence, independent
force-model, M3-completion or continuous-safety qualification here. No local or
global infeasibility is proved. The immediate observed blocker is local-model
prediction quality; its cause has not been isolated by this experiment.

Stop after this complete audited outcome with automation PAUSED. Any analysis
or method revision needs its own scoped instruction; this evidence does not
select new weights, derivatives, trust region, candidate, rho or retry.

## Evidence and verification

[Result summary](experiments/0344-position-reserve-result.json),
[immutable sources, raw data, receipts and reviews](experiments/0344-position-reserve-evidence.zip),
and [document verification](experiments/0344-document-verification.json) preserve
the one-use authority, fresh preparation/admission/resource records,56 synthetic
administrative checks, independent saved/source/pin/receipt/cleanup review,
all four scientific phase outputs and complete stdout/stderr. Native imports,
SPICE-backed physics and9 arcs occurred only within this conditional episode;
individual SPICE query count is not instrumented. No second solve/audit/trial ran.
The preliminary administrative file-existence check ran no child; all wrapper
repairs and synthetic checks preceded the frozen admission and scientific dispatch.

Ruff, strict OpenSpec, local links/anchors, archive manifest, protected history,
legacy hash and diff are verified for this evidence/documentation stage. Public
runtime/tests/CI/dependencies and the qualified scientific cohort remain unchanged;
the successful194-test/14-group manufactured qualification and public portable/live
suites are not replayed. No implementation or broader scientific completion is
inferred from retaining this experiment.

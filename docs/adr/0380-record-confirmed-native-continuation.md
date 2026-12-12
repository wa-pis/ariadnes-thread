# 0380 — Record the confirmed native continuation

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted as complete research evidence, not target success
Implementation / verification: E27.3 consumed once; complete independent audits PASS
Scope / milestone: M3; nominal returned-command verification, no model adoption
Measured revision: `d21775d5c67e0d36d7986f6268a77e57959487c3`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [design](../../openspec/changes/refine-physical-trajectory/design.md#e27-confirmed-native-continuation)
Supersedes / Superseded by: none; [ADR0379](0379-return-and-confirm-one-native-continuation.md) governs this consumed campaign

## Question and constraints

E27 asked whether one continuation from E26's final callback251 could produce
closure or a genuine returned and independently checked endpoint. Original M2
candidate, initial/target states and epochs, spacecraft, force/numerical models,
kernels and scientific tolerances remained fixed. The qualified fixed18-request
method followed fresh original44 source/15 resource/four Conda record admission
and exact seed replay. E26's failed episode was preserved, not promoted or rerun.

## Observations

One actual SciPy call returned normally with status0/success=false: the eighteen
function-evaluation limit, not a stationarity or closure stop. Ten complete fresh
central Jacobians,142 native observations and all426 attempted arcs completed.
The external caller returned0 and finalized in395.459233s inside1500s and the
original user window. Native final resource verification passed.

| Paired observation | Position miss (m) | Velocity miss (m/s) | Final mass (kg) |
| --- | ---: | ---: | ---: |
| Fresh callback251 seed | 93525837.70964593 | 4385.6402648667245 | 505.90933619794055 |
| Returned nonprobe126 | 78046376.66062681 | 4302.204226678428 | 500.4326106030531 |

Both actual SI blocks improve relative to the **new** first/last seed. This is
not a paired E25 comparison. The selected point is the actual returned nonprobe,
not the cheaper probe129. Returned-repeat139, prediction-center-last140 and
seed-last141 reproduce state and mass exactly; the initial seed replay also
matches saved words exactly. No tighter-profile run occurred because nominal
closure is false. All four boundary agreement across profiles remains untested.

Final local quality ratios are1.3217481288444746, with positive cost reductions
134994131.80432755 against both corresponding center baselines. **Local progress
is false:** velocity worsens from center113's4302.074008028106m/s to4302.204226678428m/s.
Position improves, but weighted cost usefulness does not override both-block
nonregression. The quality ratio is neither physical accuracy nor success probability.

## What the outcome establishes and does not establish

The maintained full native targeting path now returns, replays and independently
authenticates a real command and endpoint under the fixed nominal model.
The target is still missed by78046.377km and4302.204227m/s; the unchanged closure
limits remain1000m/0.01m/s. Process success, global improvement and evidence
validity do not imply convergence, local progress, physical accuracy or mission safety.

Stored active_mask is all zero and optimality is9266713573864.525. These are saved
solver diagnostics, not a stationarity certificate. The mass ledger is
[2000,961.2965975069707,961.2965975069707,500.4326106030531]kg, preserving coast mass
and remaining strictly above dry500kg. Near-ceiling total-burn fraction
0.9997115929255211 does not prove fixed-target infeasibility or exhausted reachability.
Later accepted points increased remaining mass while decreasing cost, so fuel
alone is not established as the cause of the residual miss.

## Options, decision and next substantive question

Retain the complete outcome and original limit status. Do not retry E27, choose
a cheaper probe, promote the failed local gate or relax any scientific threshold.
This was the final native continuation in the current six-hour window.

Saved trials14 and41–46 increased cost before smaller trials15 and47 improved it;
60 was rejected before61 improved. Later accepted cost predictions were useful.
This is consistent with rebuilding adaptive globalization in a curved neighborhood;
actual trust-radius history is absent, so the cause remains a hypothesis. The
trace does not establish a blanket central-Jacobian failure or an infeasible target.

Before another optimizer continuation, ask whether this near-dry endpoint has a
reliably measurable feasible direction toward full fixed-target closure within
the existing six-control chart, or whether basin exploration is needed. A future
bounded design must distinguish local model evidence from physical reachability,
retain exact solver/Jacobian/work accounting and avoid budget/restart chains.
Any changed target, dates, hardware or physical freedom needs user choice.
The original authority ends2026-12-12 18:05:31 Europe/Samara; it is not extended.

## Evidence and verification

[Outcome](experiments/0380-outcome.json),
[exact returned command/state](experiments/0380-returned-command.json) and
[closed native evidence](experiments/0380-native-continuation-evidence.zip) retain
all142 observations/ten Jacobians,320 immutable snapshots (92483153 bytes),
source/input pins, real phase/parent/caller/outer receipts and stdout/stderr.
The maintained independent Decimal90 auditor passes complete evidence. A separate
[saved-data review](experiments/0380-independent-review.json) confirms identities,
all rows/snapshots, exact replays and original-file preservation in4.869746s without
new optimizer/native/SPICE work. Separate read-only reviews checked scientific
classification, solver-limit meaning, fuel and trial-history interpretation.

[ADR0379 qualification](experiments/0379-qualification.json):189 targeted,
9043 portable/42 existing archive skips/413 live,Ruff PASS on frozen checkout.
Runtime is unchanged; no repeated full tests for this evidence-only stage.
[Document checks](experiments/0380-document-verification.json) cover facts, closed
inventory/pins, links, source/evidence/history preservation, diff and strict OpenSpec.
No independent physical dynamics, continuous safety or M3/task3.9 completion follows.

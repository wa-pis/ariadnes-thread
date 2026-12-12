# 0378 — Record bounded native central targeting

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted as a partial evidence record, not scientific success
Implementation / verification: E26.3 consumed once; independent partial evidence checks PASS
Scope / milestone: M3; no selected new command, model adoption or milestone closure
Measured revision: `3be1d47bbda51d3e22cbcc6584af019b958377cf`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [design](../../openspec/changes/refine-physical-trajectory/design.md#e26-native-central-relinearization)
Supersedes / Superseded by: none; [ADR0377](0377-relinearize-native-targeting-with-central-jacobians.md) governs this consumed campaign

## Context and constraints

E26 asked whether fresh central Jacobians in one full native TRF solve could
close the fixed E25 target. Candidate, epochs, initial/target states, spacecraft,
forces, kernels, numerical profiles and scientific tolerances remained fixed.
The qualified cold path and input/resource admission preceded one identified run.
No replay, second seed, fallback command or tolerance change occurred.

## Observations

The fixed twenty-central-batch cap stopped the solve: `ValueError: E26 twenty
central batches`. One solver call,24 objective requests,20 complete central
batches and265 native evaluations completed all795 attempted arcs. There was no
native propagation failure or incomplete observation. Inclusive caller elapsed
746.264032s was below1500s and inside the original user window. The outer caller
returned2; episode/caller success remains false. Both child artifact phases
completed, and the independent audit passes **partial evidence only**.

| Observation | Position miss (m) | Velocity miss (m/s) | Final mass (kg) |
| --- | ---: | ---: | ---: |
| Exact E25 seed replay | 115000040.25452517 | 5013.402742046909 | 600.5598007845747 |
| Best nonprobe, row264 | 94595810.59868459 | 4382.553498276101 | 505.9089308910707 |
| Best probe, row191 | 93114701.00126984 | 4385.278972715130 | 505.7697187322740 |

These are saved observations, not an adopted command pair. The last callback
records row251; row264 has no accepted callback record. No SciPy return exists,
so selected_row_id is null. Reserved returned/center/seed replays, conditional
tighter confirmation and final resource verification did not occur. No final
local or paired global progress classification is available; closure is false.
The last four diagnostic quality ratios are0.973192,0.912259,1.144635,1.050781
with positive measured cost reductions. They describe the recorded secant model,
not SciPy's unlogged internal ratio, physical accuracy or success probability.

## Options, decision and consequences

Retain the complete partial trace and the original failure. Do not select the
best trial/probe, call this a solver return, or repeat E26 with a larger cap.
The central model has useful late local predictions, unlike the saved sign
failures in ADR0307; exhausting an imposed work cap does not establish a
stationary point, target infeasibility or exhausted fuel. The observed mass
above500kg dry is a valid sampled ledger, not proof of remaining reachability.

A successor must first specify one substantive bounded question and fresh seed
admission. An accepted callback is distinct from a returned/confirmed endpoint;
using it prospectively needs its own declared method and fresh checks. Keep the
original fixed scientific contract and user deadline. No automatic h/4 chain,
blind old restart, production adoption or continuous-safety claim follows.

## Evidence and verification

[Outcome](experiments/0378-outcome.json) pins the
[closed evidence](experiments/0378-native-closure-evidence.zip): original request,
raw265-row trace,20 Jacobians, all593 immutable snapshots (308735495 bytes),
phase/parent/caller/outer receipts, exact launcher sources and stdout/stderr.
The maintained independent Decimal90 audit checks265 rows/20 batches and exact
seed replay; a separate [saved-data review](experiments/0378-independent-review.json)
checks original identities, receipts and snapshots without new optimizer/native/
SPICE calls. Original sources and inputs remain unchanged. The review does not
supply missing replays or independent physical dynamics.

[ADR0377 qualification](experiments/0377-qualification.json) remains127 targeted,
8981 portable/42 existing archive skips/413 live,Ruff PASS on frozen checkout.
Runtime is unchanged; full tests are not repeated for this evidence-only stage.
[Document checks](experiments/0378-document-verification.json) cover facts, closed
inventory/pins, links, history/legacy/runtime preservation, diff and strict OpenSpec.

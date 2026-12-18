## Current — locate the saved powered-departure separation on a common grid

[ADR0415](../../../docs/adr/0415-retain-powered-departure-comparison.md)
retained both exact cutoff replays, with no shared interior native keys.
[ADR0416](../../../docs/adr/0416-design-powered-departure-common-time-grid.md) designs an offline comparison on fixed common query times from
unchanged accepted steps. Estimate a threshold crossing only where time and
interpolation checks allow it; retain an unresolved result otherwise.
E29.49 is qualified ([full qualification](../../../docs/adr/experiments/0416-powered-departure-grid-full-qualification.json)).
[ADR0417](../../../docs/adr/0417-retain-powered-departure-common-grid.md) retains the one-shot E29.50 result: the first
sustained above-level run lacks a below-level anchor within 4 s. The
independent audit confirmed the unresolved localization; only the
native endpoint bracket stands. No SPICE or integration in E29.50.
[ADR0418](../../../docs/adr/0418-design-directional-screen-for-saved-departure-gap.md) designs a saved-only refinement of the 87
threshold overlaps while retaining the empirical allowance and the same
anchor rule. Artificial refinement, its independent audit and the full
live suite passed ([full qualification](../../../docs/adr/experiments/0418-directional-screen-full-qualification.json)).
[ADR0419](../../../docs/adr/0419-retain-directional-screen-result.md) retains the one-shot audit: all 87 screens narrowed, but none
resolved. [ADR0420](../../../docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md) designs attribution of the empirical allowance at
2694–2697 s. It cannot supply a below anchor with the saved directional
bounds. Artificial report and audit passed ([restricted qualification](../../../docs/adr/experiments/0420-empirical-allowance-qualification.json));
full-live qualification and E29.56 remain open. Keep the endpoint bracket.
Automation PAUSED; M3/task 3.9 open.

# Current goal — one verified finite-burn arrival on the specified Mars orbit

The selected free-arrival-phase goal and original physical inputs/vehicle/epochs/
forces/gates remain fixed; original fixed-point F0 stays separate. ADR0388 permits
continued local work without a global compute/block-count cap; automation is PAUSED.

[ADR0401](../../../docs/adr/0401-retain-padded-targeting-and-numerical-stop.md)
retains two complete padded-exact blocks: first gain0.0684%,7353658.298m/
20.457522m/s miss; second exact zero improvement and all17 trials rejected.
Its cap-limited ineligible stop is consumed; process success is not convergence.
All source/process/replays and2935 saved integrity checks pass. No nominal root
or tighter attempt. Original66 runtime sources remain unchanged; ADR0402
qualifies three new continuous modules under the same inputs, target/gates and
immutable0391/0393 anchor. That continuous calculation is now consumed in
ADR0403; ADR0404 retains its failed returned-point existing-profile comparison
and ADR0405 defines completion of the partial explicit-profile observations.
Eligible block1 may supply a new recipe; ineligible block2 cannot be continued
unchanged. Numerical profile disagreement, physical accuracy and mission safety
remain unresolved; M3/task3.9 stays open.

The sections below retain earlier proposal context; they do not replace the
current E29 tasks or queue consumed experiments for replay.

## E25 — generate a prospective command with interior reserves

[ADR0374](../../../docs/adr/0374-record-strict-velocity-boundary-refusal.md) consumes E24 at an exact velocity-boundary refusal before native work. [ADR0375](../../../docs/adr/0375-generate-commands-with-two-interior-reserves.md) defines the fixed interior successor. E25 is complete in ADR0376: one solve, three objectives/nine arcs and independent audits pass local progress; closure remains false. Its episode is consumed and must not be replayed.

E22 comparison and E23 retrospective response checks are complete in ADR0369 and
[ADR0372](../../../docs/adr/0372-record-fixed-central-response-result.md). The next
question is whether one genuinely new command delivers independently verified
physical progress. [ADR0373](../../../docs/adr/0373-test-one-prospective-central-command-pair.md)
fixes the complete bounded proposal/audit/trial/audit campaign; [active tasks](tasks.md)
and [design](design.md#e24-prospective-command-trial) define its qualified path.
Physics, initial/target states, mass, original scientific gates and closure stay fixed.
No automatic global convergence, physical accuracy or mission-safety claim follows.
The retained E22 formulation below preserves its old anchors and scope; it is not
the current work queue.

## E22 — qualify the response model before more command fitting

## E22 problem and intended change

E19 and E21 delivered about 5.53% and 5.52% of predicted weighted improvement.
The hybrid six-column response model has not been established as an accurate
local Jacobian. E21 also exposed a real isolated-process import failure missed
by artificial tests. Recovery then required multiple admission adapters.

Within M3, use one coherent sensitivity campaign and one maintained execution
path with a real cold-process qualification. Keep current instructions short;
preserve historical plans in exact snapshots and keep existing anchors working.
[ADR0361](../../../docs/adr/0361-consolidate-research-and-test-sensitivities.md)
defines the decision; [design](design.md#e22-campaign-recipe), [tasks](tasks.md),
and [requirements](specs/research-trajectory-experiment/spec.md#requirement-check-all-six-command-sensitivities-in-one-bounded-campaign)
are the active implementation contract.

## E22 deliverables and non-goals

Deliver a qualified full execution path, a frozen 52-evaluation diagnostic plan,
and eventually one complete or partial evidence record with independent analysis.
No optimizer, automatic model adoption, tolerance relaxation, new force model,
new kernel/stack, public UI, M4–M6, ML or proof of mission feasibility is included.
[ADR0363](../../../docs/adr/0363-record-sensitivity-audit-refusal.md) and
[ADR0365](../../../docs/adr/0365-record-saved-sensitivity-arithmetic-refusal.md)
retain the complete observations and both failed audits. The qualified producer
arithmetic repair in [ADR0366](../../../docs/adr/0366-round-diagnostic-contrasts-once.md)
led to the distinct report qualified in ADR0368. [ADR0369](../../../docs/adr/0369-record-derived-sensitivity-result.md)
records the single completed E22.8: corrected comparison and independent audit
PASS on52 saved observations, without new native/SPICE calls. This does not
promote either historical audit or establish model fitness/target closure.
The six-hour user grant permitted the separately specified response-model successor;
scientific conditions and strict gates stayed fixed. Automation was PAUSED at that
stage; the latest renewed authority is stated above.


<!-- historical-anchor-index -->

Historical section links below preserve existing bookmarks. They describe prior
episodes; current work is defined above. Old incomplete gates remain open.

### Historical E20 outcome

[Retained historical section](proposal.history-through-e21.md#historical-e20-outcome).

### Historical E20.2 qualification and grant

[Retained historical section](proposal.history-through-e21.md#historical-e202-qualification-and-grant).

### Historical E20.1 proposal

[Retained historical section](proposal.history-through-e21.md#historical-e201-proposal).

## Why

[Retained historical section](proposal.history-through-e21.md#why).

## What Changes

[Retained historical section](proposal.history-through-e21.md#what-changes).

### Current preparation result — artificial method qualified (2026-11-25)

[Retained historical section](proposal.history-through-e21.md#current-preparation-result--artificial-method-qualified-2026-11-25).

### F6 preparation contract — native analytic arc seam (2026-11-25)

[Retained historical section](proposal.history-through-e21.md#f6-preparation-contract--native-analytic-arc-seam-2026-11-25).

### F2 preparation contract — coupled artificial benchmark (2026-11-25)

[Retained historical section](proposal.history-through-e21.md#f2-preparation-contract--coupled-artificial-benchmark-2026-11-25).

### F1 planning decision — coupled problem formulation (2026-11-25)

[Retained historical section](proposal.history-through-e21.md#f1-planning-decision--coupled-problem-formulation-2026-11-25).

### Retained P1–P6 decision — terminal feasibility outcome

[Retained historical section](proposal.history-through-e21.md#retained-p1p6-decision--terminal-feasibility-outcome).

### Current priority — R1 mission-first demonstration

[Retained historical section](proposal.history-through-e21.md#current-priority--r1-mission-first-demonstration).

### Retained engineering and research scope — not the next-work schedule

[Retained historical section](proposal.history-through-e21.md#retained-engineering-and-research-scope--not-the-next-work-schedule).

## Non-goals

[Retained historical section](proposal.history-through-e21.md#non-goals).

## Capabilities

[Retained historical section](proposal.history-through-e21.md#capabilities).

### New Capabilities

[Retained historical section](proposal.history-through-e21.md#new-capabilities).

### Modified Capabilities

[Retained historical section](proposal.history-through-e21.md#modified-capabilities).

## Impact

[Retained historical section](proposal.history-through-e21.md#impact).

## Plan review — 2026-09-06

[Retained historical section](proposal.history-through-e21.md#plan-review--2026-09-06).

## R2.2 private verifier preparation (2026-10-31)

[Retained historical section](proposal.history-through-e21.md#r22-private-verifier-preparation-2026-10-31).

## R2.3 retained-reference result (2026-11-01)

[Retained historical section](proposal.history-through-e21.md#r23-retained-reference-result-2026-11-01).

## R3 omitted-gravity screening before physical refinement (2026-11-01)

[Retained historical section](proposal.history-through-e21.md#r3-omitted-gravity-screening-before-physical-refinement-2026-11-01).

## R3.2 verified private preparation (2026-11-01)

[Retained historical section](proposal.history-through-e21.md#r32-verified-private-preparation-2026-11-01).

## R5 restricted integrated sensitivity contract (2026-11-01)

[Retained historical section](proposal.history-through-e21.md#r5-restricted-integrated-sensitivity-contract-2026-11-01).

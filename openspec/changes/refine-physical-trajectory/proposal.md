# E22 — qualify the response model before more command fitting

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
was checked only on artificial data. The next design,
[ADR0367](../../../docs/adr/0367-design-derived-sensitivity-report.md), specifies a
separate corrected report and independent check directly against the retained
observations. Preserve original raw/diagnostics and failures; no native retry,
scientific gate change or implicit real execution. Design and artificial implementation qualification are complete in
[ADR0368](../../../docs/adr/0368-qualify-derived-sensitivity-evidence.md); the single
real-data episode remains separately reserved.
Automation stays PAUSED.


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

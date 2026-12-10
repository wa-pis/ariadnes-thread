# Current State

Updated: 2026-12-11 (Europe/Samara). Keep under 60 lines.

## Current implementation
[ADR0362](docs/adr/0362-qualify-maintained-sensitivity-campaign.md): E22.2 complete.
One maintained entry now admits the grid, collects both profiles, retains failures
and independently audits complete saved evidence. Artificial qualification uses
actual fresh -I -B subprocesses and full 52-evaluation/156-arc volume.
[ADR0361](docs/adr/0361-consolidate-research-and-test-sensitivities.md) remains the contract.

## Last measured scientific result
[ADR0360](docs/adr/0360-record-retained-physical-result.md): E21.9 observation/audit complete;
strict progress and closure fail. Ratio 0.055218845838880794 < 0.25;
terminal miss about 115,634 km / 5,013 m/s. The hybrid B is not a validated Jacobian.
Original failed chains, consumed claims and historical snapshots remain immutable.
M3/task 3.9, physical accuracy and mission safety remain open.

## Next work unit
E22.3 requires explicit authorization and fresh original input/resource admission.
Six axes, two spans, two existing profiles; at most 52 evaluations / 156 attempted arcs.
Preparation 120 s, shared physical 1200 s, native 1320 s from original campaign start,
audit 60 s and total 1800 s; no retries or per-profile clock reset.
[Recipe](openspec/changes/refine-physical-trajectory/design.md#e22-campaign-recipe)
and [tasks](openspec/changes/refine-physical-trajectory/tasks.md) define the fixed checks.
No real E22 input/grid, scientific campaign or solver adoption occurred in E22.2.
Automation ariadna-m3 remains PAUSED; no E21 restart or replay of old failures.

## Verification
125 focused tests; Ruff; portable 8400 passed / 42 existing archive skips;
live 413 passed. Frozen source/test identities and logs retained in ADR0362.
One incomplete regression attempt was stopped for a review fix. A later portable
lane completed; its incomplete live tail was repeated alone on unchanged source.
Strict OpenSpec, new local links, diff and historical/legacy identities checked.
Dependencies and original physical runtime unchanged. E22.3 was not run.

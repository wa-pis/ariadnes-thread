# Current State

Updated: 2026-12-21 (Europe/Samara). Keep under 60 lines.


## Current: E33 full-grid M2 comparison

[ADR0428](docs/adr/0428-retain-original-m2-grid-screen.md) retains the one
M2 replay and independent audit: 1,980 solved, 256 mass-feasible, exact
legacy 16-row front. With 50 kg ideal reserve, 212 remain; 39 of 55 rows
on the extended front were outside the legacy front.
The screen nominates `d0005-t0000` by worst angle; the first engineering
trial recommendation is `d0004-t0001` (smaller burn and higher ideal dry
margin). The user has not selected a trial. Off-front admission remains
an [ADR0427 design](docs/adr/0427-screen-original-m2-grid.md#consequences-and-revisit-conditions).
No M3 integration, real TNW capture or E31.3 repeat. Automation stays paused.

[ADR0425](docs/adr/0425-design-tnw-first-refusal-capture.md#e319-full-live-qualification)
qualifies the TNW capture and cold audit; real activation is deferred.
E31.3 remains consumed and unattributed.

[ADR0424](docs/adr/0424-design-synthetic-tnw-stability-screen.md#e317-full-live-qualification)
retains the qualified E31.7 artificial comparison and all 508 live passes.
The alternative W remains research only.

[ADR0423](docs/adr/0423-design-tnw-failure-attribution.md) remains fully
qualified. The [ADR0422](docs/adr/0422-retain-e31-450-kg-result.md) failure
has no same-callback operands and remains unattributed.

[ADR0419](docs/adr/0419-retain-directional-screen-result.md) keeps the
E29 endpoint bracket. [ADR0420](docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md)
remains artificial/portable verified only; full live and E29.56
deferred. M3/task 3.9 open. The scheduler is the source of automation status.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

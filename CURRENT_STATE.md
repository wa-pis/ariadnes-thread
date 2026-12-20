# Current State

Updated: 2026-12-20 (Europe/Samara). Keep under 60 lines.


## Current: first-refusal TNW capture designed

[ADR0425](docs/adr/0425-design-tnw-first-refusal-capture.md) specifies one opt-in
capture at the first basis refusal, before the original error propagates.
Next: implement and verify on artificial callbacks only. No live
activation or E31.3 repeat is authorized. Thresholds remain fixed.

[ADR0424](docs/adr/0424-design-synthetic-tnw-stability-screen.md#e317-full-live-qualification)
retains the qualified E31.7 artificial comparison and all 508 live passes.
The alternative W remains research only.

[ADR0423](docs/adr/0423-design-tnw-failure-attribution.md) remains fully
qualified. The [ADR0422](docs/adr/0422-retain-e31-450-kg-result.md) failure
has no same-callback operands and remains unattributed.

[ADR0419](docs/adr/0419-retain-directional-screen-result.md) keeps the
E29 endpoint bracket. [ADR0420](docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md)
remains artificial/portable verified only; full live and E29.56
deferred. Automation PAUSED; M3/task 3.9 open.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

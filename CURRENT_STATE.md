# Current State

Updated: 2026-12-19 (Europe/Samara). Keep under 60 lines.


## Current: E31.3 retained once; probe arrival guidance refused

[ADR0422](docs/adr/0422-retain-e31-450-kg-result.md) preserves the 450 kg real-ephemeris
trial. Both seed observations completed. On the T2 probe, Mars-relative
TNW axes failed the orthogonality guard during the arrival burn.
Independent saved-only audit passed for the partial record (7 records,
2 completed observations). No T3 probe, response verdict or optimizer.
E31.3 is consumed and incomplete; no replay is queued.

[ADR0419](docs/adr/0419-retain-directional-screen-result.md) keeps the
E29 endpoint bracket. [ADR0420](docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md)
remains artificial/portable verified only; full live and E29.56
deferred. Automation PAUSED; M3/task 3.9 open.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

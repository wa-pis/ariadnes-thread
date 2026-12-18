# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.


## Current: 450 kg E31 software qualified

[ADR0421](docs/adr/0421-design-450-kg-vehicle-variant.md) defines one
separate 450 kg dry-mass scenario at 2,000 kg initial mass. The
[E31.2 receipt](docs/adr/experiments/0421-e31-450-kg-qualification.json) binds sources,
runtime, saved static admission and 32 focused / 10696 portable /
508 live passes (42 historical skips). Ruff and strict
OpenSpec passed. SPICE and integration ran only in live regressions.
E31.3 awaits separate execution instruction. The qualification contains
no evidence of target closure under the new mass.

[ADR0419](docs/adr/0419-retain-directional-screen-result.md) keeps the
E29 endpoint bracket. [ADR0420](docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md)
remains artificial/portable verified only; full live and E29.56
deferred. Automation PAUSED; M3/task 3.9 open.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

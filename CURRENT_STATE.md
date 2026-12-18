# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.


## Current: 450 kg E31 variant designed; no run authorized

[ADR0421](docs/adr/0421-design-450-kg-vehicle-variant.md) selects one
separate 450 kg dry-mass scenario at 2,000 kg initial mass. Preserve
physical seed words, model and gates. E31.2 implementation and
qualification and E31.3 retained work are unstarted. No SPICE,
integration or optimizer ran for the design.

[ADR0419](docs/adr/0419-retain-directional-screen-result.md) keeps the
E29 endpoint bracket. [ADR0420](docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md)
remains artificial/portable verified only; full live and E29.56
deferred. Automation PAUSED; M3/task 3.9 open.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

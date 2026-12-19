# Current State

Updated: 2026-12-19 (Europe/Samara). Keep under 60 lines.


## Current: TNW diagnostic designed; E31.3 cause unassigned

[ADR0422](docs/adr/0422-retain-e31-450-kg-result.md) retains the partial
450 kg trial. The failing callback has no operands in the archive.
[ADR0423](docs/adr/0423-design-tnw-failure-attribution.md) separates exact represented geometry,
subtraction, axis construction and the rounded guard. Two seed-cutoff
pairs are controls only. E31.5 is unstarted; the next step is a pure
offline checker and independent audit. E31.3 will not be replayed.

[ADR0419](docs/adr/0419-retain-directional-screen-result.md) keeps the
E29 endpoint bracket. [ADR0420](docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md)
remains artificial/portable verified only; full live and E29.56
deferred. Automation PAUSED; M3/task 3.9 open.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

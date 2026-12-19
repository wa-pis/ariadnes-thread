# Current State

Updated: 2026-12-19 (Europe/Samara). Keep under 60 lines.


## Current: E31.5 qualified; E31.3 cause unassigned

[ADR0423](docs/adr/0423-design-tnw-failure-attribution.md) and its
[live qualification receipt](docs/adr/experiments/0423-e31-5-live-qualification.json)
record the full live suite passing on the same sources as the earlier
offline qualification. The [ADR0422](docs/adr/0422-retain-e31-450-kg-result.md)
failure remains unattributed because its same-callback operands are missing.
The two saved cutoff controls cannot supply them. No new capture or repeat
of E31.3; no new retained run is authorized.

[ADR0419](docs/adr/0419-retain-directional-screen-result.md) keeps the
E29 endpoint bracket. [ADR0420](docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md)
remains artificial/portable verified only; full live and E29.56
deferred. Automation PAUSED; M3/task 3.9 open.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

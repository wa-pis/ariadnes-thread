# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Current: empirical attribution implemented; full-live gate pending

[ADR0420](docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md) /
[restricted qualification](docs/adr/experiments/0420-empirical-allowance-qualification.json):
E29.55 cold artificial report and independent audit verified; 23
focused, 10664 portable passed and 42 historical skips.
The real archives passed static admission only. No SPICE, integration
or E29.56 ran. Full live checks and separate E29.56 authorization
remain required. The endpoint bracket is unchanged. Automation PAUSED;
M3/task 3.9 open.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Current: empirical allowance attribution designed; endpoint bracket unchanged

[ADR0419](docs/adr/0419-retain-directional-screen-result.md) retained the
audited E29.53 overlaps and the 88 s gap. [ADR0420](docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md)
reads 2694–2697 s: all four directional intervals lie above 0.10 mm
before the empirical expansion, so the allowance alone cannot give a
below-level anchor. E29.54 designs a four-row check of the saved
allowance contributions and strict above-side headroom. No new
computation, implementation or retained run. Original endpoint
bracket unchanged. Automation PAUSED; M3/task 3.9 open.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

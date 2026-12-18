# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Current: powered departure check designed from saved evidence

[ADR0414](docs/adr/0414-design-common-entry-powered-departure-check.md) completes E29.45.
T2/T3 ignition words and origin match. At the saved cutoff after 4594.079 s,
T3 − T2 is 0.607257409 mm locally, 0.611732827 mm in SSB, and 0.459733928 µm/s.
No paired interior states or historical native coepoch proof exist; cutoff
is the first saved difference. [Saved review](docs/adr/experiments/0414-departure-cutoff-archive-review.json)
was offline, with no SPICE or integration.

[ADR0413](docs/adr/0413-retain-fixed-origin-cutoff-state-result.md) remains the
retained coast result: switching the cutoff left 6.46 cm to archived T3.
Next: qualify the departure-only pair (E29.46). The retained E29.47 pair
requires separate authorization; T3 is conditional on exact T2 replay.
Model, tolerances and target status are unchanged. M3/task 3.9 remain
open and automation PAUSED.

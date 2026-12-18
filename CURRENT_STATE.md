# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Current: common-time departure diagnostic designed

[ADR0415](docs/adr/0415-retain-powered-departure-comparison.md) retained both
exact cutoff replays: T3 − T2 is 0.607257409 mm locally, with no shared
interior native keys. [ADR0416](docs/adr/0416-design-powered-departure-common-time-grid.md) designs E29.48's
successor check on a common one-second grid. Use the same saved steps with
time enclosures, local Hermite interpolation and hidden-node checks.
Diagnostic result can remain unresolved; the onset is not yet localized.

E29.48 is design only. No interpolation on retained data, SPICE or
integration ran. Next: E29.49 implementation and artificial qualification;
E29.50 retained offline work requires separate authorization. M3/task 3.9
remain open; model and gates unchanged; automation PAUSED.

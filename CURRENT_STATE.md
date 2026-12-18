# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Current: powered departure outcome retained

[ADR0415](docs/adr/0415-retain-powered-departure-comparison.md) consumes E29.47:
2 attempted / 2 completed, zero retries; offline evidence verified.
At the same scheduled native cutoff, T3 − T2 is 0.607257409 mm locally, 0.611732827 mm in SSB, and 0.459733928 µm/s. The canonical comparison passes all gates.
Both historical cutoffs replayed bitwise. This reproduces the saved difference at a common scheduled epoch; it does not supply raw historical native keys.
No shared interior keys; only the endpoint bracket is supported.

[Outcome](docs/adr/experiments/0415-powered-departure-outcome.json) retains the two audit receipts.
No physical model, tolerances or mission gates changed. M3/task 3.9 remain open.
Automation PAUSED. No automatic successor.

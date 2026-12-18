# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Current: saved powered-departure grid audited; narrow bracket unresolved

[ADR0417](docs/adr/0417-retain-powered-departure-common-grid.md) / [outcome](docs/adr/experiments/0417-powered-departure-grid-outcome.json):
E29.50 consumed once; independent audit checked all 4594 interior samples.
First sustained above 0.10 mm at 2698–2700 s elapsed TDB; last
prior below at 2610 s. The 88 s gap exceeds the fixed 4 s rule. The
original [ADR0415](docs/adr/0415-retain-powered-departure-comparison.md)
endpoint bracket stays in force. No SPICE, integration, model change,
tolerance change or retry. Automation PAUSED; M3/task 3.9 open.

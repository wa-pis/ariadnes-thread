# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Current: fixed-origin cutoff comparison complete

[ADR0413](docs/adr/0413-retain-fixed-origin-cutoff-state-result.md) retains the one
E29.44 run. A matched archived C3 bit for bit before B started. At fixed T3
recipe and origin the cutoff switch moved the arrival-ignition state by
20.681552020 m / 0.000981917095233 m/s. Against archived T3 the residual was
0.0645835399 m / 0.00000294035628 m/s, within all unchanged local gates.
Both saved-only audits passed; 108 pins and 2321 checkout files unchanged.
[Outcome](docs/adr/experiments/0413-cutoff-state-coast-outcome.json).

The result reproduces nearly all of the archival remainder in this held
setup. The origin of the cutoff difference, physical accuracy and Mars
orbit closure are still open. No model or tolerance changes. M3/task 3.9
remain open. Automation PAUSED; no repeat or automatic successor.

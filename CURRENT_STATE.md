# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Current: powered departure check qualified

[ADR0414](docs/adr/0414-design-common-entry-powered-departure-check.md) completes E29.46.
The departure-only campaign and separate saved audit passed 10571 portable
and 501 live tests (42 historical skips), Ruff and strict OpenSpec.
[Qualification](docs/adr/experiments/0414-powered-departure-qualification.json) binds the measured runtime.
Actual archives passed offline admission; powered execution and native key
collisions were tested only on artificial states for this method.

Archived T2/T3 still match at ignition and differ by 0.607257409 mm locally
at cutoff. E29.47 has not run. Next, only with separate authorization: a
single T2 replay and, if exact, a single T3 departure. Neither model nor
tolerances changed. M3/task 3.9 remain open. Automation PAUSED.

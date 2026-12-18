# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Latest result: two coasts agree from the same entry

[ADR0411](docs/adr/0411-retain-common-entry-t2-t3-coast-result.md) records the one authorized E29.41 run on `3265c25`:
two unpowered arcs, no retries. [Outcome](docs/adr/experiments/0411-common-entry-coast-outcome.json) and
[evidence](docs/adr/experiments/0411-common-entry-coast-evidence.zip) retain the successful process and independent audits.

The two fresh coasts ended at the same native epoch. On the common T2
entry, T3 − T2 was 0.127734865835 m / 6.10216014072e-06 m/s / 0 kg; all local gates passed.
T2 reproduced the archived local and SSB endpoint words, including mass.
T2 and T3 reached their 5400 s and 2700 s caps in 5214 and 9880 accepted steps.

[ADR0409](docs/adr/0409-retain-step-only-precision-observations.md) remains the
whole-route observation: coast disagreement 20.617568826 m /
0.000978752813306 m/s, no contraction or target closure. The newer comparison
uses identical incoming state, mass and origin. The remainder to the old
T3 endpoint can include handoff, origin or propagation-history effects.

This comparison establishes local agreement for the isolated coast at one
saved handoff. It does not validate the whole route, bound physical error,
or demonstrate target closure. No additional run is queued.
Automation PAUSED. M3/task 3.9 remain open. No changed resources, physics or gates.

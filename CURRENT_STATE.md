# Current State

Updated: 2026-12-12 (Europe/Samara). Keep under 60 lines.

## Current decision
[ADR0376](docs/adr/0376-record-first-prospective-central-command-progress.md): E25
delivers one admissible command pair under the fixed nominal model with independently
audited evidence. All four cold phases pass; one solve/25 iterations, 3 objectives/
9 arcs. Both bracketing baselines reproduce saved words exactly.

## Result and practical boundary
Terminal miss: 115000040.255 m/5013.402742 m/s; local progress=true, closure=false.
Improvement versus bracketing baseline: 634529.384 m/0.0394063 m/s; final 600.559801 kg
above 500 kg dry. Cost improvement is 99.3172% of this step's prediction, NOT 99% physical
accuracy or success probability. Continuous safety/independent dynamics unverified.
[Exact commands and endpoint](docs/adr/experiments/0376-command-pair.json) are retained
as research evidence; no production adoption or M3/task 3.9 closure.

## Active authorization and next work
After the E25 result, the user explicitly resumed five-minute automation on
2026-12-12. Automation ariadna-m3 is ACTIVE for the remaining original six-hour
window, ending 2026-12-12 18:05:31 Europe/Samara. No E25 replay.
[ADR0377](docs/adr/0377-relinearize-native-targeting-with-central-jacobians.md) fixes
E26: one nonlinear TRF with fresh twelve-probe central Jacobians at each center,
original physical chart inset, exact E25 seed and unchanged solver/native tolerances.
Next: E26.2 artificial cold/full285 qualification, full required checks and push;
then one E26.3 within285 evaluations/855 arcs and1500s inclusive. No h/4 chain.
Local prediction quality and confirmed two-profile terminal closure stay separate.
Keep the original candidate, initial/target states, physics, mass and scientific
thresholds fixed. Stop on independently audited closure, a required user decision,
access/conflict blocker or the deadline; set ariadna-m3 PAUSED and report why.

## Verified evidence
[ADR0375](docs/adr/0375-generate-commands-with-two-interior-reserves.md): 390 targeted,
8854 portable/42 existing archive skips/413 live, Ruff pass on frozen checkout.
Qualified c74a85d runtime unchanged for result retention; no repeated runtime tests.
E25 finalizes in 10.662106 s inside 420 s; Decimal90 review passes and preserves
original bytes. [Outcome](docs/adr/experiments/0376-outcome.json) links exact evidence.

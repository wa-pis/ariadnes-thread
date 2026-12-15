# Current State

Updated: 2026-12-15 (Europe/Samara). Keep under 60 lines.

## E29.4 prototype — qualification incomplete
[ADR0384](docs/adr/0384-design-one-free-arrival-phase-campaign.md) fixes the method.
[ADR0385](docs/adr/0385-record-incomplete-orbit-targeting-qualification.md) preserves
artificial checks and the blocking known-feasible benchmark result.
Implementation is in the working tree, UNCOMMITTED; retained E29.5 has not started.
58 root/goal cases, 42 auditor cases, 34 cold cases and legacy entry regressions
pass in targeted runs. Byte guards and the repaired original preparation cutoff
have 23 passing focused cases; independent patch review and Ruff pass.
The full frozen portable/live suite and final cold regression remain pending.
Known-feasible finite-burn case exhausted 18 requests/four Jacobians: position
0.131044967 m exceeds0.1 m; velocity4.839827e-6 m/s passes1e-5 m/s.
Independent saved-control RK4 confirms0.131041446 m, with all event/mesh parity
checks passing. This is artificial qualification, not a real Mars mission result.
One unchanged artificial diagnostic replay is consumed; 55 observer/auditor tests
pass. Its complete 61-event trace and independent saved-only audit identify
six rejected steps that both models already predicted would worsen the result.
After row48, bounded/exact TRF takes the m6<n7 rank branch despite a full-rank
augmented matrix, then inflates the first step7436x to its trust radius.
Same returned words, same strict failure; all budgets/physics/gates unchanged.
Next: design an algebraic reproduction and qualify a solver-side remedy;
no remedy is selected or proved sufficient. No repeat or retained E29.5.
E29.4 stays open; no retained run before qualified push and its separate instruction.

## Latest evidence and qualified runtime
[ADR0382](docs/adr/0382-record-the-saved-affine-box-exclusion.md): E28.3 consumed once;
exact L≈94643979134.9874>1 and separate audit/review PASS exclude only its fixed
rounded affine box, not nonlinear physical feasibility. No adopted command.
[ADR0380](docs/adr/0380-record-confirmed-native-continuation.md) remains last physical:
miss 78046376.661 m/4302.204227 m/s; mass 500.432611 kg above 500 kg dry, closure=false.
M3/task3.9 and original F0 remain open; all prior episodes stay consumed.
Qualified correction aa8c753:176 targeted/9195 portable/42 existing archive skips/
413 live/Ruff, frozen 2083-file full check 899.993 s and strict PASS (ADR0381).
Four failed full checks and the unexplained slider timeout remain preserved.
Last qualified runtime remains the reference; current prototype is unqualified.
No repeat of its successful full suite for this evidence-only checkpoint.

## Authority and automation
Automation ariadna-m3 stays PAUSED; no new timed window was requested.
The old six-hour grant ended 2026-12-12 18:05:31 Europe/Samara.
E31–E35 are conditional roadmap options, not a queue or blanket compute grant.
No changed vehicle, lunar phase, candidate/dates, physics, looser gates, ML, later
milestone or UI expansion is authorized by this method design.

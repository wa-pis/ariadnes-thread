# Current State

Updated: 2026-12-14 (Europe/Samara). Keep under 60 lines.

## Next campaign — designed, not implemented or run
[ADR0383](docs/adr/0383-allow-arrival-on-the-specified-mars-orbit.md): user selected
arrival at a chosen point on the same Mars orbit; old fixed-point F0 stays separate.
[ADR0384](docs/adr/0384-design-one-free-arrival-phase-campaign.md) specifies E29.3:
bounded 4096-phase saved initializer; one 7-variable hybrid central/analytic TRF;
239 native evaluations/717 arcs/1500 s, separate progress/closure and same-data E30.
Next: E29.4 implement and qualify independent artificial/full-volume cold cases,
targeted and frozen portable/live/Ruff/strict, retain evidence and commit/push.
E29.5 retained execution remains separately instructed after qualified admission.
Do not request the arrival-boundary choice again. No initializer, solver, SVD,
new SPICE or integration ran in this documentation stage.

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
Runtime unchanged; no repeat of the successful full suite for these documents.

## Authority and automation
Automation ariadna-m3 stays PAUSED; no new timed window was requested.
The old six-hour grant ended 2026-12-12 18:05:31 Europe/Samara.
E31–E35 are conditional roadmap options, not a queue or blanket compute grant.
No changed vehicle, lunar phase, candidate/dates, physics, looser gates, ML, later
milestone or UI expansion is authorized by this method design.

# Current State

Updated: 2026-12-13 (Europe/Samara). Keep under60 lines.

## Accepted next goal — arrival on the same Mars orbit
[ADR0383](docs/adr/0383-allow-arrival-on-the-specified-mars-orbit.md): on2026-12-13
user selected a chosen arrival point on the same specified orbit.
New research boundary f0-free-mars-phase-v1 adds only one arrival-phase variable;
all other inputs/tolerances stay fixed. Old fixed-point F0 stays separate.
Boundary accepted; implementation/method/trial unselected, no feasibility claim.
Next: specify ONE coherent bounded method/qualification/trial campaign for that
selected goal. Do not request the boundary choice again.
Zero new scientific calculations, native/SPICE/integration or optimizer calls.

## Latest evidence and qualified runtime
[ADR0382](docs/adr/0382-record-the-saved-affine-box-exclusion.md): E28.3 consumed once;
one BVLS call/3 iterations, exact L≈94643979134.9874>1, separate audit/review PASS.
Closure excluded only in the fixed rounded J9/row126 affine box; no nonlinear
infeasibility or adopted command. Final write0.555317625s<240s; zero native work.
[ADR0380](docs/adr/0380-record-confirmed-native-continuation.md) remains last physical:
miss78046376.661m/4302.204227m/s; mass500.432611kg above500kg dry, closure=false.
M3/task3.9 and original F0 remain open; all prior episodes stay consumed.
Qualified correction aa8c753:176 targeted/9195 portable/42 existing archive skips/
413 live/Ruff, frozen2083-file full check899.993s and strict PASS (ADR0381).
Four failed full checks and the unexplained slider timeout remain preserved.
Runtime unchanged; no repeat of the successful full suite for these documents.

## Authority and automation
Automation ariadna-m3 stays PAUSED; no new timed window was requested.
The old six-hour grant ended2026-12-12 18:05:31 Europe/Samara.
The arrival-boundary change alone is selected; no automatic native successor,
relaxed gates, ML, later milestone or UI expansion follows.

# Current State

Updated: 2026-12-17 (Europe/Samara). Keep under 60 lines.

## Latest result: step-only comparison does not contract
[ADR0409](docs/adr/0409-retain-step-only-precision-observations.md) completes E29.38 on clean `b9f0f36`.
Two fresh T3 evaluations / six arcs, five records, 227.582980 s owner;
four authenticated saved T1/T2/repeat rows imported with zero new native calls.
Exact T3 repeat, primary audit and 65216 independent saved-row Fraction checks PASS.
All 108 protected paths / 2305 checkout files unchanged; final resources verified.

T2–T3 coast disagreement 20.617568826 m / 0.000978752813306 m/s;
arrival 22.255485185 m / 0.000574279304411 m/s.
Both position and velocity fail original 10 m / 0.0001 m/s gates there;
all mass gates pass. Previous T1–T2 arrival was 5.671821101 m / 0.000143216444 m/s.
Termination `noncontraction`; point consistency remains false.
T3 reaches all three step ceilings in both repeats (0.9375 / 2700 / 0.9375 s).
This does not prove that the ceilings caused the disagreement or establish an error floor.
Actual delivered-target miss 7353552.439346024 m / 20.4613225004 m/s;
final mass 500.00204677135 kg, about 2.047 g above dry mass. Target closure is false.

## Evidence and retained qualification
[Outcome](docs/adr/experiments/0409-step-refinement-outcome.json) and
[exact evidence](docs/adr/experiments/0409-step-refinement-evidence.zip) retain the run and saved-only review.
[ADR0408](docs/adr/0408-design-step-only-precision-continuation.md) software
qualification remains 10521 portable / 42 historical skips / 486 live PASS; runtime/tests unchanged.
Evidence-only facts, exact bytes, links, diff and strict validation checked;
pytest not repeated for unchanged runtime. No optimizer, old-profile replay,
new candidate/physics, tolerance relaxation or automatic T4/P3.

## Next: qualify the designed common-entry coast comparison
[ADR0410](docs/adr/0410-design-common-entry-t2-t3-coast.md), E29.39, fixes both
inputs to the exact archived T2 cutoff constructor words. One T2 coast is
the restart control; one T3 coast changes only the initial/max steps.
Require equal fresh native terminal epochs and preserve all current gates.
Static archive/source, links, diff and strict checks pass; no code or science.
E29.40 implementation/qualification pending; E29.41 requires separate
retained authorization. No run queued. M3/task 3.9 remain open;
closure gates 1000 m / 0.01 m/s and science/model/safety flags unchanged.
Research quotas removed by user; automation ariadna-m3 PAUSED.

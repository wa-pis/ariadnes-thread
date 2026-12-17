# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Software qualification complete: common-entry coast

[ADR0410](docs/adr/0410-design-common-entry-t2-t3-coast.md), E29.40, qualifies one T2 restart control
and one T3 coast from the exact same archived T2 cutoff. One unpowered
arc per profile; the auditor requires equal fresh native end epochs before
applying the unchanged 10 m / 0.0001 m/s / 1e-6 kg gates. Restart drift,
common-entry disagreement and archival remainder are reported separately.

[Qualification](docs/adr/experiments/0410-common-entry-coast-qualification.json) and
[evidence](docs/adr/experiments/0410-common-entry-coast-qualification-evidence.zip): 10544 portable passed / 42 historical skips / 490 live passed;
2312 checkout files frozen, Ruff and strict OpenSpec PASS.
21 cold/artificial and saved-audit cases, 4 live common-entry cases, and 165 focused native regression cases passed. Actual archive admission required
zero scientific calls. E29.41 remains unrun.

## Latest measured result: step-only comparison does not contract

[ADR0409](docs/adr/0409-retain-step-only-precision-observations.md), E29.38, remains the latest retained result.
T2–T3 coast disagreement: 20.617568826 m / 0.000978752813306 m/s;
arrival: 22.255485185 m / 0.000574279304411 m/s. Position and velocity
failed at both boundaries; mass gates passed. T3 repeats were exact.
Step-cap activity does not establish a cause or an error floor.
Target miss: 7353552.439346024 m / 20.4613225004 m/s; target closure false.

## Next: retained E29.41 needs separate authorization

Automation PAUSED. No retained run queued. No old profile replay,
new tolerance/profile, fitting or physical model change.
M3/task 3.9 remain open; the numerical and mission claims are unchanged.

# Current State

Updated: 2026-12-03 (Europe/Samara). Keep under60lines.

## Current result
[ADR0309](docs/adr/0309-qualify-directional-worksheet.md): E5 worksheet and
independent Decimal60 saved auditor qualify on37 artificial tests(16+14+7).
Eight source pins unchanged throughout final tests; six exact input rows frozen.
Canonical plan SHA26ebe807dffd5ce73bb4d5be7d3f6b6e2e63bec1e3f9aa66d5c4e75475a7dd6e.
Tuple-control/JSON-scenario adapter mismatches corrected; actual-span/even
arithmetic, first-error retention and absolute/postreceipt deadline guards tested.
All native module/process seams are fabricated; no real native/SPICE/physical
objective or E6 ran. Saved arithmetic checks do not establish dynamics accuracy.
[Result](docs/adr/experiments/0309-directional-qualification-result.json),
[sources/tests/logs/frozen inputs](docs/adr/experiments/0309-directional-qualification-evidence.zip).

## Physical result remains unchanged
ADR0306 returned81:115634569.63873115m/5013.442148329756m/s,600.594786kg.
94 objectives/282arcs, xtol stop before budget; no1000m/0.01m/s closure.
ADR0307: six saved tail probes worsen despite plain-secant improvement predictions;
exact cause, true derivative, minimum/infeasibility and error bounds unproved.
Model,13kernels, spacecraft, epochs/states and scientific tolerances unchanged.

## Next boundary
[ADR0308](docs/adr/0308-check-a-fixed-directional-response.md) E6: admit exact
qualified sources and frozen rows/resources, then one fixed6-objective/18-arc
run x0,exact88,x0−p,x0+p/4,x0−p/4,x0 with p=88−81. No optimization.
120s shared/180s external; separate60s saved audit and actual watchdog readback.
First/positive/final replay gates unchanged. Stop on first failure, no retry/extra
scale/tolerance change. E6 not yet executed; standing authority permits next step.
Fullsrc/tests+worksheet Ruff and strict pass; runtime/tests/CI/deps unchanged.
Portable/live pytest not repeated for archived research qualification.
Old evidence and moon_to_mars.py unchanged. F18/strictM3, independent dynamics,
physical accuracy and mission safety remain open. No99% claim.
Automation ariadna-m3 ACTIVE every5min; pause for actual user decision/action.
Dev only; main/remotes/history unchanged. E5 measured base a9b6538.

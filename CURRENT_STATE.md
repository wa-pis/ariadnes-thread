# Current State

Updated: 2026-12-10 (Europe/Samara). Keep under 60 lines.

## Current decision
[ADR0361](docs/adr/0361-consolidate-research-and-test-sensitivities.md): E22.1 planning/process correction complete.
Active OpenSpec pages are compact; exact earlier snapshots and anchors remain.
One coherent implementation and one bounded campaign replace wrapper-by-wrapper planning.

## Last measured result
[ADR0360](docs/adr/0360-record-retained-physical-result.md): E21.9 observation/audit complete;
strict progress and closure fail. Ratio 0.055218845838880794 < 0.25;
terminal miss about 115,634 km / 5,013 m/s. The hybrid B is not a validated Jacobian.
E21.3 original parent failure and all consumed claims remain immutable.
M3/task 3.9, physical accuracy and mission safety remain open.

## Next work unit
E22.2: implement and qualify one maintained real-process path with manufactured
full-volume inputs, independent analysis and complete-artifact recovery.
E22.3 later requires explicit authorization: six axes, two spans, two existing
profiles, at most 52 evaluations / 156 attempted arcs; physical 1200 s,
native external 1320 s, preparation 120 s, audit 60 s, total 1800 s.
[Recipe](openspec/changes/refine-physical-trajectory/design.md#e22-campaign-recipe)
and [tasks](openspec/changes/refine-physical-trajectory/tasks.md) define the fixed grid and checks.
No grid arithmetic, native study or solver adoption occurred in E22.1.
Automation ariadna-m3 remains PAUSED; do not restart E21 or old incomplete episodes.

## Verification
Documentation-only: exact snapshots/anchors, unresolved statuses, scoped diff,
independent scientific/process review, local links and strict OpenSpec validation.
No runtime/tests/CI/dependency/kernel or legacy changes; pytest not rerun.
Future implementation requires targeted tests, full portable/live lanes and Ruff.

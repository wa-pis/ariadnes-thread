# Current State

Updated: 2026-12-11 (Europe/Samara). Keep under 60 lines.

## Current outcome
[ADR0365](docs/adr/0365-record-saved-sensitivity-arithmetic-refusal.md): corrected
saved-only audit consumed once on pushed9e3c8a6. Old frozen-plan metadata passes;
new refusal: diagnostics.span_contrasts[0].delta_si[0]. Exit2; no audit.json.
Outer elapsed0.132130s<60s; zero new native evaluations/SPICE queries.
Original52/156 observations, original failure and new failure are preserved.
Numerical diagnostic acceptance remains incomplete; no model/candidate adoption.

## Next bounded work
Test large-offset/cancellation arithmetic on manufactured observations. Producer
subtracts rounded secants; independent checker keeps exact fractions until final
rounding. This is a plausible explanation, not a measured error decomposition.
User authorized automation on 2026-12-11 for artificial reproduction and a minimal
diagnostic repair with unchanged tolerances and preserved old raw evidence.
A new real-data numerical audit, SPICE or propagation still needs a separate decision.
[Tasks](openspec/changes/refine-physical-trajectory/tasks.md): E22.4 qualification
passed, independent numerical verification failed; E22.3 historically failed.
Automation ariadna-m3 ACTIVE every 5 minutes; pause when user participation is needed
or before the reserved real-data boundary. Current prompt starts from ADR0365.

## Scientific boundary
[ADR0360](docs/adr/0360-record-retained-physical-result.md): strict progress/closure fail;
quality ratio0.055218845838880794<0.25; miss about115,634km /5013m/s.
M3/task3.9, physical accuracy and mission safety remain open.

## Verification
[ADR0364](docs/adr/0364-repair-saved-sensitivity-audit.md):139 targeted,8414 portable
passes/42 existing archive skips,413 live passes; Ruff/strict passed. Source bytes
unchanged since qualification; no test repeat for this evidence-only stage.
Closed capsules, current/original sources, logs/failure/clocks, legacy and history
verified; independent read-only review and documentation/strict checks retained.

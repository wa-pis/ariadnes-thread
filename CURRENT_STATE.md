# Current State

Updated: 2026-12-09 (Europe/Samara). Keep under 60 lines.

## Verified stage
[ADR0345](docs/adr/0345-design-saved-model-discrepancy.md): E20.1 interpretation/design only.
Confirmed source mechanism: frozen affine model overpredicts nominal-model cost reduction.
Five old forward columns plus centered H16 axis1; true derivative fidelity unproved.
Final B*actual_delta uses exact emitted commands; baseline replay/old audit already verified.
Exact saved positive-H16 anchor equals candidate axis1; other five anchor parameters=x0.
Select two-leg saved diagnostic: baseline->anchor, then anchor->candidate (five+interactions).
Specify signed residual/block/cross-term identities with exact rational operands;
keep independent original Decimal60 gate parity separate and all tolerances unchanged.
Source/raw/anchor identities, independent draft review, docs/links/history/strict verified.
Zero new scientific calculations/tests/audits/solve/resources/SPICE/integration.

## Next boundary
Automation ariadna-m3 remains PAUSED; E19.3 grant consumed, no continuation/retry.
E20.2 needs an implementation instruction: small archived worksheet/auditor, artificial only.
E20.3 needs later qualified commit/push and explicit one saved diagnosis/audit60s each.
No new native objectives/arcs, command/model/radius/profile/rho/search change.
No individual faulty-column/derivative/numerical-cause or physical/M3/safety proof.

## Retained observations
[ADR0344](docs/adr/0344-record-position-reserve-comparison.md): E19.3 once, both audits PASS.
Actual misses115634569.63873115->115633894.73990835m;
5013.442148329756->5013.434336075674m/s. Both baseline replays exact; trade_off=false.
Copied quality_ratio=.05530040252850649<.25; improvement/joint/closure=false.
Mapped reserve_met=false diagnostic only; old strict predicted gates passed.
[ADR0343](docs/adr/0343-qualify-position-generation-reserve.md):194 tests/14 groups qualified.
No scientific/public-code changes or repeated suites; old evidence/legacy preserved.
Base811a3a8 initially clean pushed dev; source of model discrepancy not yet isolated.

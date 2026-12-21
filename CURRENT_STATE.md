# Current State

Updated: 2026-12-22 (Europe/Samara). Keep under 60 lines.

## Current: E33.10 retained trial

[ADR0428](docs/adr/0428-retain-original-m2-grid-screen.md) retains the one
M2 replay and independent audit: 1,980 solved, 256 mass-feasible, exact
legacy 16-row front. With 50 kg ideal reserve, 212 remain; 39 of 55 rows
on the extended front were outside the legacy front.
The screen nominates `d0005-t0000` by worst angle; the user selected
the retained `d0004-t0001` for the first physical trial.

[ADR0429](docs/adr/0429-design-first-e33-physical-trial.md) fixes the
original model, tolerances and one seed in T2/T3. [ADR0430](docs/adr/0430-verify-e33-tnw-capture-offline.md)
verifies offline admission, optional native binding via a fake dispatch,
first TNW refusal capture and independent audit. The [full portable
regression](docs/adr/0430-verify-e33-tnw-capture-offline.md#full-portable-regression--2026-12-21)
passed on `4560cbf`: 10,830 passed and 42 historical skips. All 508
live regression tests passed on `b60421e`. The [controlled native
probe](docs/adr/0430-verify-e33-tnw-capture-offline.md#native-qualification--pre-dispatch-getter-refusal)
could not read current states before native dispatch. [ADR0431](docs/adr/0431-bind-e33-getters-at-native-ignition.md)
observed the first readable getter pair at ignition in all four disarmed
T2/T3 controls. [ADR0432](docs/adr/0432-qualify-e33-native-ignition-and-entry.md) qualifies the armed binding and
isolated entry: 10,835 portable passes and 42 historical skips; 517 live passes and 0 skips.
E33.10 next: one T2 and at most one conditional T3 on the exact archived
candidate, followed by separate offline audit. No retained trial yet.
Off-front admission remains design only.

[ADR0425](docs/adr/0425-design-tnw-first-refusal-capture.md#e319-full-live-qualification)
qualifies artificial capture and cold audit; live capture was disarmed.
E31.3 remains consumed and unattributed.

[ADR0424](docs/adr/0424-design-synthetic-tnw-stability-screen.md#e317-full-live-qualification)
retains the qualified E31.7 artificial comparison and all 508 live passes.
The alternative W remains research only.

[ADR0423](docs/adr/0423-design-tnw-failure-attribution.md) remains fully
qualified. The [ADR0422](docs/adr/0422-retain-e31-450-kg-result.md) failure
has no same-callback operands and remains unattributed.

[ADR0419](docs/adr/0419-retain-directional-screen-result.md) keeps the
E29 endpoint bracket. [ADR0420](docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md)
remains artificial/portable verified only; full live and E29.56
deferred. M3/task 3.9 open. The scheduler is the source of automation status.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

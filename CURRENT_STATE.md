# Current State

Updated: 2026-12-22 (Europe/Samara). Keep under 60 lines.

## Current: E36 qualified, retained run next

[ADR0434](docs/adr/0434-design-lunar-departure-seed-search.md) independently
reconstructs both signed excess branches at the fixed E33 ignition
point. Their future minimum altitudes are −51.410 and −1,090.093 km.
The prior command starts at −500.586 W/kg of specific thrust power;
the new prograde control starts at +816.752 W/kg. No retained native trial.
The [E36.2 checks](docs/adr/0434-design-lunar-departure-seed-search.md#e362-software-verification)
passed: 10,843 portable passes (42 skips), 520 live passes (0 skips).
Next: the authorized 18 T2 commands and at most one T3 finalist.

## Prior: E33.10 consumed, audited departure rejection

[ADR0428](docs/adr/0428-retain-original-m2-grid-screen.md) audited the
1,980-row M2 replay and exact legacy front. The selected `d0004-t0001`
trial used [ADR0429](docs/adr/0429-design-first-e33-physical-trial.md)
and [ADR0432](docs/adr/0432-qualify-e33-native-ignition-and-entry.md)
(10,835 portable passes, 42 historical skips; 517 live passes).
[ADR0433](docs/adr/0433-retain-e33-lunar-departure-rejection.md) verifies
the first sampled Moon-guard refusal 643.252 s after ignition and the
native ignition binding. No T3, TNW witness or terminal closure.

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

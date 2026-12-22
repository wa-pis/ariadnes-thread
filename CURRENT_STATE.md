# Current State

Updated: 2026-12-23 (Europe/Samara). Keep under 60 lines.

## Current: E40.1 seam baseline verified

[ADR0442](docs/adr/0442-design-a9-p06-a2-seam.md) pins A-9 / p06-a2 and the
E37/E39 T2 ignition seam: 17,106,240.982 km, 1,514.230601 m/s and
1.63e-10 kg. It defines one response and conditional correction campaign.
Implementation and qualification precede physical execution. M3/task 3.9 open.

## Prior: E39.3 consumed and independently audited

[ADR0441](docs/adr/0441-retain-mars-capture-screen.md): 35 native arcs,
23 locally eligible T2 rows; `p06-a2` confirmed locally.

## Prior: E38.3 consumed and independently audited

[ADR0439](docs/adr/0439-retain-backward-mars-approach-check.md) preserves
4 native arc attempts, numerical round trip passed, guards
complete for both profiles, and local screen `not-incoming-positive-energy`.
Original E37 arrival command is prograde. No fit or follow-on is queued.

## Prior: E37.3 consumed

[ADR0437](docs/adr/0437-retain-first-a9-transfer-to-mars.md): both endpoints
measured at `2f26522`; numerical gates pass; orbit target not met.

## Prior: E36.3 consumed, confirmed lunar departure initializer

[ADR0435](docs/adr/0435-retain-lunar-departure-seed-campaign.md) retains
the E36 campaign at `7d44be7`: 18 T2, 1 T3 row records,
38 arc attempts in returned rows. Evidence status: independently audited.
No Mars propagation occurred in E36, and no repeat is queued.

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

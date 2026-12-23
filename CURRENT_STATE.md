# Current State

Updated: 2026-12-23 (Europe/Samara). Keep under 60 lines.

## Current: E42.2 qualified; retained epoch capture next

[ADR0445](docs/adr/0445-retain-adaptive-seam-correction.md): 154 new arcs, one accepted correction at `c00fe578b1a0`; independent audit passed.
Remaining seam: 14,393,288.539 km / 978.865870 m/s; current T2/T3 checks pass.
The next stencil refused exact native epoch equality. No closure/physical validation; no E41 replay.
[ADR0446](docs/adr/0446-design-native-epoch-refusal-capture.md) fixes lossless operand capture and an independent audit at the unchanged gate.
E42.2: 11,086 portable / 529 live passes, 40 final cold checks, Ruff/strict; checkout frozen.
[Qualification](docs/adr/experiments/0446-native-epoch-qualification.json) preserves old/new identities and first oracle failure.
Next: qualified push/preflight, then one E42.3 fresh T2 burn/day path; retained capture unrun.
No resumed fit or retained case39 dispatch occurred in qualification. No artificial quotas.

## Prior: E40.3 independently audited and pushed

[ADR0443](docs/adr/0443-retain-a9-p06-a2-seam.md): 120 native arcs,
`first-step-confirmed`; 8.44% position and 18.14% speed improvement.
Remaining seam: 15,663,230.378 km / 1239.542514 m/s. M3/task 3.9 open.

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

## Earlier reference evidence

[ADR0433](docs/adr/0433-retain-e33-lunar-departure-rejection.md) records
the first sampled Moon-guard refusal at 643.252 s. Preserve the earlier
[E31 TNW attribution gap](docs/adr/0422-retain-e31-450-kg-result.md) and
[E29 empirical bracket](docs/adr/0419-retain-directional-screen-result.md).
The scheduler is the source of automation status.

## Planned after M3

[Payload load planning](openspec/deferred/payload-load-planning/spec.md) is
scheduled for [M3.5](openspec/ROADMAP.md#m35-payload-load-planning). Open a
separate change after M3 archival. M4 follows M3.5 archival. Strict validation
of the draft and active change covers the planning update based on `a025f06`.

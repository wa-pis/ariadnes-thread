# Current State

Updated: 2026-12-23 (Europe/Samara). Keep under 60 lines.

## Current: E43.2 qualified; fresh terminal observation next

[ADR0448](docs/adr/0448-design-native-terminal-time-roundtrip.md) fixes one prospective missing-predecessor campaign; its recorder and cold audit are qualified. Native code converts a split Time difference to a scalar step and adds it back; upstream cause remains a hypothesis.
E43.2: 155 final artificial checks, native-free retained admission and all 27 v2 controls passed independent audit; nine zero-ODE arcs. Full suites: 11,241 portable / 530 live passes, unchanged 3,486-file checkout; Ruff/strict pass. Installed custom-state refusal stays immutable.
E43.3 remains unstarted. Preserve the [first control refusal](docs/adr/experiments/0448-qualification/controlled-first/retention.json); no mission replay, gate relaxation or installed-library edit.
[ADR0447](docs/adr/0447-retain-native-epoch-refusal-witness.md): E42.3 audited, exact burn prefix and six complete witnesses; day-end native difference +2⁻⁴¹ s.
A saved predecessor needs a qualified copy/rollback identity bridge; modeled intermediates are not observed native internals.
E41/E42 consumed. Last accepted case30 seam remains 14,393,288.539 km / 978.865870 m/s; M3/task 3.9 open.
The [fresh E43 receipt](docs/adr/experiments/0448-native-terminal-qualification.json) binds tested runtime/installed sources and conditional bridge. Next: qualified commit/push/remote verification, then one E43.3 preflight, fresh burn/conditional coast and cold audit. No endpoint repair.
Automation follows standing continuation authorization, without artificial quotas; scheduler is authoritative.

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

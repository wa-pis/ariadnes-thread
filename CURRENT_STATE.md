# Current State

Updated: 2026-12-23 (Europe/Samara). Keep under 60 lines.

## Current: E44 exact-hour coast implementation qualified; push pending

[ADR0450](docs/adr/0450-design-exact-hour-checkpoint-coast.md) qualifies the optional fixed hour-checkpoint ladder with actual case39 commands and unchanged model/T2/T3 words/gates. Independent source/API/arithmetic reviews support its restricted domains; no E44 retained endpoint result exists yet.
Keep the original fresh burn, then 23 hour endpoints and the original day endpoint; carry raw local7 and exact native identity, reuse one original logical-coast origin/profile. Restart topology remains a new numerical method, not a proven physical repair.
E44.2 verified: 11,514 portable passes (43 historical skips), 531 live passes (no skips), all 3,807 files/status/HEAD frozen; [fresh receipt](docs/adr/experiments/0450-checkpoint-qualification.json), [verification](docs/adr/experiments/0450-checkpoint-verification.json), [evidence index](docs/adr/experiments/0450-checkpoint-evidence-index.json). Fourth controlled qualification and cold audit pass all clock/origin controls and both 25-arc manufactured profiles; actual guarded receipt admission passes. Original controlled failures, interrupted lane and two complete portable refusals remain preserved. The historical E43 expectation and timer/veto test fixes change no runtime authority or gates; 57 focused cases, Ruff and independent review pass, while exact historical alarm timing remains unknown. All 156 runtime pins remain unchanged. Qualification commit/push and remote verification are next; E44.3 is unstarted and requires fresh preflight.
[ADR0449](docs/adr/0449-retain-native-terminal-time-roundtrip.md) preserves E43.3: two fresh arcs, exact prefix, two complete source-consistent capsules, passing cold audit. Original equality still refuses +2⁻⁴¹ s; conditional bridge, no direct hidden C++ observation.
E43.2: 11,241 portable / 530 live passes, 27 controlled challenges, frozen checkout; [receipt](docs/adr/experiments/0448-native-terminal-qualification.json). Those suites qualified E43; the separate E44 receipt supplies fresh implementation authority.
E41/E42/E43 consumed. Last accepted case30 seam: 14,393,288.539 km / 978.865870 m/s. M3/task 3.9 open; checkpoint exactness will not itself close the physical target.
Automation active under standing continuation authorization, without artificial quotas; scheduler authoritative. Stop for a required user decision/access or achieved goal.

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

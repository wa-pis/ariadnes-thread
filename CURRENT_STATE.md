# Current State

Updated: 2026-12-24 (Europe/Samara). Keep under 60 lines.
CI recovery and three production follow-ups are being integrated into `dev` from `f61b012`, preserving current upstream research and payload prototype. The branch qualified at `e1f75e2` (portable 11804/53, LIVE 484/47, exact Make; four original historical positives and four current artificial native checks). That result does not qualify the merge: full push CI must measure the merged revision. [Integration scope](docs/ci-followups/dev-integration.md), [prior evidence](docs/ci-followups/adoption.md).

## Current: E45 accepted ignition-seam rebaseline in design

[ADR0452](docs/adr/0452-design-accepted-ignition-rebaseline.md) designs a fixed-command numerical rebaseline of accepted case30 T2 / case31 T3 from [ADR0445](docs/adr/0445-retain-adaptive-seam-correction.md), not the unaccepted case39 diagnostic probe. Last published runtime/result stage: `684f8f5`. Original physics, goals, dates, masses, controls, profile words and tolerances stay fixed.
Each profile starts fresh: original burn, 24 day-coast segments with origin1, the original logical day transition from its own fresh SSB7 to origin3, then the fixed hour ladder to Mars ignition. The [static design](docs/adr/experiments/0452-ignition-rebaseline-design.json) and [plan](docs/adr/experiments/0452-ignition-plan.json.gz) specify 4,398 arcs/profile (8,796 if both complete), intrinsic topology rather than a quota.
Require exact same-profile old-burn prefix, original native/domain/carry/origin/scientific gates, 10 m / 0.0001 m/s / 1e-6 kg T2/T3 agreement at every checkpoint, and same-profile archived day/ignition comparisons. Authenticate saved-right oracle context and the common frozen T2 cutoff7/coupled mass before independent signed-seam reconstruction. No improvement or closure is claimed.
E45.1 is design-only: saved-byte/source/static constructor serialization, zero native/SPICE/integration/optimizer/runtime tests; independent source/math reviews, saved/settings pins, local links/anchors, finite JSON, unchanged runtime, Ruff/diff and strict checks pass. Runtime suites were not repeated. Implementation is unstarted. Plan-bound accounting beyond legacy 32-arcs/evaluation and 228-total limits, immutable slot3 reuse, actual cold entry/audit and full-volume/frozen full-suite qualification are prerequisites to reserved scientific execution.
[ADR0451](docs/adr/0451-retain-exact-hour-checkpoint-coast.md) retains completed E44: 50 native arcs, both profiles' 25 endpoints accepted, independent cold audit/review passed; maximum T2/T3 position difference 4.4824 mm. This establishes only the declared case39 day method. Prior failures and consumed E41/E42/E43/E44 episodes stay immutable; no reverse/arrival branch, optimizer or resumed E41 is selected.
`physical_validation=false`, `target_closure=false`; M3/task 3.9 remains open. Last accepted case30 seam: 14,393,288.539 km / 978.865870 m/s. E45 proposes measuring the numerical baseline again without changing that accepted point or physical target.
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

## M3.5 independent prototype · 2026-12-24

[Payload planner](examples/payload_planning/README.md) on `f78e1ef` passed 21 focused tests in normal and isolated Python plus Ruff.
The interrupted full suite had failures across checkouts. Repeat in a checkout-specific environment before integration.
The [requirements](openspec/deferred/payload-load-planning/spec.md) remain planned after M3 archival. No M3 physics changes.

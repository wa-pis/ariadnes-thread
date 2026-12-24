# Current State

Updated: 2026-12-24 (Europe/Samara). Keep under 60 lines.

## Current: E45.2 locally qualified; publication blocked

[ADR0452](docs/adr/0452-design-accepted-ignition-rebaseline.md) qualifies the optional maintained ignition-rebaseline entry, plan-bound accounting, immutable origin3 and bounded capture/cold audit. Accepted case30 T2/case31 T3, d0004-t0001, 2000/500 kg, original forces/kernels, commands, dates, target, profiles, TNW and all gates stay fixed.
The [plan](docs/adr/experiments/0452-ignition-plan.json.gz) has 4,398 arcs/profile (8,796 if both complete): original burn, origin1 day ladder, then the original logical transition using each fresh SSB7 into immutable origin3 and a fixed hour ladder. Counts are topology, not quotas. Same-profile burn-prefix/native/domain/carry/mass gates and 10 m / 0.0001 m/s / 1e-6 kg comparisons remain mandatory.
Both full lanes passed on the frozen worktree based at `f78e1ef`: portable 11,755 passed, 45 opt-in historical skips; live 531 passed. All four snapshots agree on 3,884 files/status/HEAD. Qualified runtime/test bytes remain unchanged during publication.
The full manufactured native package executed once: 8,796 controller arcs, 17,590 primitives, nine origin controls; no first error. Maximum T2/T3: 0.009088955585391823 m / 2.0618730823235526e-11 m/s / 9.094947017729282e-13 kg. This is native-engine qualification with artificial dynamics, not real-mission accuracy.
The [fresh qualification](docs/adr/experiments/0452-ignition-qualification.json), 14-part raw controlled archive, prior failures/resources and independent reviews are retained. Separate guarded receipt replay reconstructs the verdict without science imports or consuming retained run/audit claims. [Publication verification](docs/adr/experiments/0452-qualification-verification.json) records final integrity/checks.
E45.3 remains RESERVED/UNSTARTED: after qualified push and actual remote verification, it needs separate execution authorization and exact preflight. No retained mission/SPICE propagation, fit, reverse/arrival or resumed E41 occurred. Prior E41–E44 consumed authorities and evidence remain immutable.
Publication is blocked: local `1bd6e32` was rejected by `origin/dev`; fetched `0e860d8` contains 30 other commits and four changed runtime modules outside the current narrow source authority. [Blocker/review](docs/adr/experiments/0452-publication-blocker/publication-blocker.json) preserve the refusal and pins. No merge, force push or history rewrite occurred. Automation is PAUSED pending the integration/qualification decision.
`physical_validation=false`, `target_closure=false`; M3/task 3.9 remains open. Last accepted case30 seam: 14,393,288.539 km / 978.865870 m/s. Next action is a reviewed integration and fresh combined-tree qualification decision; E45.3 stays reserved.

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

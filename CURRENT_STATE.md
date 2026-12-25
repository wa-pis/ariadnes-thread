# Current State

Updated: 2026-12-25 (Europe/Samara). Keep under 60 lines.

## Current: CI/E45.2 integration qualified and published

[ADR0453](docs/adr/0453-integrate-ci-with-ignition-qualification.md) preserves both histories in published merge `380fbc5` (parents `dff8d3d` / `0e860d8`); actual origin/dev was verified.
[Fresh Q](docs/adr/experiments/0453-integrated-ignition-qualification.json) and all original ADR0452/0453 evidence remain immutable. Its 164 production sources, two collectors, physical helpers, commands, kernels, dates, masses, target, profiles, guards and tolerances remain unchanged.
Local complete Make passed: 12,101 portable / 53 historical skips, then 531 live / no skips, frozen 4,086 files/index/status. Manufactured native controls: 8,796 controller arcs, 17,590 primitives, nine origin controls; cold receipt/source reviews passed. This is numerical/artificial qualification, not mission validation.
[First merged CI](docs/adr/experiments/0453-merged-ci-attempt1/result.json) failed: portable 150-minute cancellation, 7,741 passed / one failed / 25 skipped, one interrupted and 4,386 unstarted; no complete portable result. Ruff passed; Ubuntu live completed 484 passes / 47 explicit platform skips with clean snapshots.
[ADR0454](docs/adr/0454-recover-merged-e45-ci.md) corrects the test's unconditional Darwin-prefix expectation using the actual original first-refusal guard; the pinned Mac positive remains mandatory. Only portable CI scheduling changes to 300/330 minutes; live 60/90 and all full/report/freeze/success gates remain.
Recovery checks passed: 43 focused / no skips, 27 full CI-infrastructure tests through parent Make, Ruff/strict; 164 sources/two collectors and Q unchanged. [Final CI](https://github.com/wa-pis/ariadnes-thread/actions/runs/51718719995) passed all four required jobs at `fafdaf5`: 12,100 portable passes / 54 explicit skips and 484 live passes / 47 explicit platform skips, both frozen at 4,241 files. [Independent verification](docs/adr/experiments/0454-merged-ci-result/independent-verification.json) confirms exact test order/completeness and source identity. E45.2/integration/recovery are complete; automation remains PAUSED.
E45.3 is RESERVED/UNSTARTED and excluded. `physical_validation=false`, `target_closure=false`; M3/task 3.9 remains open. Last accepted case30 seam: 14,393,288.539 km / 978.865870 m/s.
User-requested main-checkout sweep passed Ruff, installed CLI/native smoke, 43 saved-input checks, 27 parent-Make infrastructure tests and all six strict OpenSpec items. `ded19ba` fixes the explorer Purpose without changing requirements; its complete portable run returned 12,100 passes / one AppTest startup timeout / 53 historical skips, with live unstarted and all 4,241 files/index/status frozen. AppTest now declares one 60-second wait for startup and all seven widget reruns; all assertions remain and all 21 payload-planning tests pass. Complete Make requalification on the current dev descendant is pending; this explicit request for all ordinary local checks still excludes reserved E45.3.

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

## Deferred standalone prototype

[Payload planner](examples/payload_planning/README.md) remains deferred after M3 archival; its existing tests are included in the combined portable suite. No later milestone was adopted.

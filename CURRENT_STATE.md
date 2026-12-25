# Current State

Updated: 2026-12-25 (Europe/Samara). Keep under 60 lines.

## Current: E45.2 / CI locally qualified, publication pending

[ADR0453](docs/adr/0453-integrate-ci-with-ignition-qualification.md) integrates local `dff8d3d` and upstream `0e860d8` without rewriting either history. The exact four CI source replacements have an E45-only reviewed profile; physical helpers, commands, kernels, dates, masses, target, profiles, TNW, legacy authorities and all tolerances remain unchanged.
[Fresh Q](docs/adr/experiments/0453-integrated-ignition-qualification.json) binds 164 current sources and both collectors. The old ADR0452 Q/archive/blocker remain immutable evidence for their original tree.
Full Make check passed: 12,101 portable / 53 historical skips, then 531 live / no skips. All 4,086 files, status, HEAD/MERGE_HEAD and raw/semantic index identities remained frozen. [Suite evidence](docs/adr/experiments/0453-qualification/suite-summary.json).
Manufactured native controls: 8,796 controller arcs, 17,590 primitives, nine origin controls; first error null. Maximum T2/T3: 0.009088955585391823 m / 2.0618730823235526e-11 m/s / 9.094947017729282e-13 kg. These are native-engine artificial controls, not physical mission validation.
The passive observer failed on pytest's duplicate ori0/current names. [Separate saved verification](docs/adr/experiments/0453-qualification/full/completion-resolution.json) confirms one physical package and Make exit0; the observer refusal and both earlier partial attempts remain preserved. No successful full/native work was repeated.
[Guarded receipt replay](docs/adr/experiments/0453-qualification/replay/e45-integration-qualification-replay-result.json) independently passes with science imports zero and retained claims unchanged. Fresh source/API and Make reviews pass; the lossless archive has 13 parts / 863,601,262 bytes.
Next: final evidence/docs checks, ordinary merge commit, push, actual origin/dev and combined CI verification. Publication tasks remain open until those checks complete. Automation remains PAUSED.
E45.3 is RESERVED/UNSTARTED and explicitly excluded. No retained mission, optimizer, reverse/arrival or resumed E41 work occurred. `physical_validation=false`, `target_closure=false`; M3/task 3.9 remains open. Last accepted case30 seam: 14,393,288.539 km / 978.865870 m/s.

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

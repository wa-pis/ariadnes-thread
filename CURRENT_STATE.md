# Current State

Updated: 2026-12-25 (Europe/Samara). Keep under 60 lines.

## Current: restore practical M3 through fixed-command baseline recovery

[ADR0455](docs/adr/0455-retain-zero-arc-ignition-refusal.md) preserves the sole E45.3 process failure at `604e155`: preflight passed, then context admission refused before any native arc; the sole cold audit refused the incomplete process with zero scientific imports. Both claims are consumed; no retry/resume or T2/T3 result.
Exact requested `2a57e25` [CI51746786608](https://github.com/wa-pis/ariadnes-thread/actions/runs/51746786608) passed all four jobs on attempt 2 (12,100 portable / 54 explicit skips; 484 live / 47 platform skips). Attempt 1 Curl28 setup failure remains preserved. Ordinary fast-forward preserved `d9d9e8a`/`604e155` and independently verified their unchanged scientific sources/collectors/Q; their separate full-Make evidence remains distinct from hosted CI.
E45.4 now compares both filtered manifests through canonical encoding and applies the same admission in preflight; physical inputs/exclusions/gates stay fixed. Focused 41/11 checks and [full frozen qualification](docs/adr/experiments/0455-recovery-qualification/suite-summary.json) pass: 12,116 portable / 53 historical skips, then 531 live / no skips, 4,352 files/status/index unchanged on the repair worktree based at `7ba3fdf`. Aggregate wall/CPU 8,669.581969/8,569.788658 s; RSS 2,069,413,888 bytes. First 13 fixture failures remain preserved.
[Fresh Q](docs/adr/experiments/0455-recovery-qualification.json) (`fe1374f8…`) binds 13 new controlled-native chunks, 8,796 controller arcs / 17,590 primitives / nine origin controls; no duplicate collection. Guarded receipt replay passed with zero scientific imports and unchanged claims; independent final review passes 21/21; publication and exact preflight remain pending; retained E45.4 is unstarted. Its machine selector stays `E45.3`; new Q/claims/output identify the distinct episode. `7ba3fdf` restores two original HTTP CRLF blobs; all 81 old pins/history remain preserved.
After a successful numerical baseline, design/qualify/run a coherent continuation of the existing E41 optimizer using measured costs and exact reuse; no naive automatic 28-pair ladder batch. No consumed E41 restart, later milestone, UI or payload work.

## Accepted scientific point remains unchanged

Candidate `d0004-t0001`, [ADR0445](docs/adr/0445-retain-adaptive-seam-correction.md) case30 T2 / case31 T3. Independently authenticated all 399 saved files and raw endpoints: 14,393,288,539.423601 m / 978.8658704760733 m/s, reserve 189.25153835915376 kg. E41's single accepted step improved position/speed 8.10779% / 21.03007%; current full Jacobian rank is still unknown.
Seam gates remain 10 m / 0.0001 m/s / 1e-6 kg; final unreset orbit confirmation remains 1,000 m / 0.01 m/s. `physical_validation=false`, `target_closure=false`; M3/task 3.9 open.

## Preserved numerical qualification and prior results

[ADR0451](docs/adr/0451-retain-exact-hour-checkpoint-coast.md): consumed E44 day ladder, 50 native arcs, all endpoint/profile gates and independent cold audit passed; this is numerical construction evidence, not physical accuracy.
[ADR0452](docs/adr/0452-design-accepted-ignition-rebaseline.md), [ADR0453](docs/adr/0453-integrate-ci-with-ignition-qualification.md) and [ADR0454](docs/adr/0454-recover-merged-e45-ci.md) preserve original/integrated qualifications, merge history and all CI failures/recovery. Old Q is immutable and cannot qualify changed production sources.
Earlier E31 TNW, E29 brackets, E33 rejection and E36–E43 evidence remain in the ADR journal; no consumed replay is queued.

## Automation and scope

Automation remains PAUSED; the user explicitly forbids periodic restart for this task. Work is foreground, autonomous within fixed physics. [Payload planner](examples/payload_planning/README.md) remains deferred after M3 archival; no later milestone is adopted.

# Current State

Updated: 2026-12-25 (Europe/Samara). Keep under 60 lines.

## Current: numerical baseline confirmed; resume physical optimization

[ADR0455](docs/adr/0455-retain-zero-arc-ignition-refusal.md) and the [E45.4 result](docs/adr/experiments/0455-recovery-result/result.json) retain the distinct fixed-command recovery at qualified/published `6b3e7aa`: preflight, one run and one guarded cold audit pass; outcome `ignition-baseline-confirmed`. Both profiles complete 4,398 forward arcs: 8,796 arcs, 26,388 original epoch checks and 8,796 capsules; cold scientific imports zero.
Candidate `d0004-t0001`, same accepted case30/31 commands. E45.4 T2 seam is 14,393,288,539.23319 m / 978.8658704565202 m/s; T3 is 14,393,288,536.748672 m / 978.865870006911 m/s. Cutoff reserve remains 189.25153835915376 kg; accepted control changes zero. These numerical-method differences are not trajectory improvement.
Final T2/T3 forward-state differences pass: 2.585195633228574 m / 3.953004407604928e-7 m/s / 2.7966962079517543e-11 kg. Old same-profile positions differ by 0.210064923 / 0.125190933 m. [Independent endpoint review](docs/adr/experiments/0455-recovery-result/reviews/e45-recovery-scientific-endpoint-review-01.json) passes 32/32; its pre-audit note stays immutable and the final wrapper records full-audit success.
Outer retained run: 1,106.09 s, 1,019.72 + 73.35 CPU s, RSS 1,345,060,864 bytes; separate cold audit: 259.63 s, 220.77 + 35.86 CPU s, RSS 1,224,720,384 bytes. Inner collection: 911.553168458 s / 901.445552 CPU s. The sealed run has 52,791 files / 1,460,088,717 bytes, four lossless parts / 221,434,669 compressed bytes. Per-profile timing and ephemeris query counts remain unavailable.
The numerical-baseline phase is complete; retained-result publication is pending the current logical commit. Next coherent optimization-campaign design is authorized and underway: continue existing E41 math from the same accepted commands with measured costs, exact reuse and independent physical corrections. No consumed E41 replay, default full 28-point ladder stencil, arbitrary research quotas or later milestone/UI/payload work.

## Scientific acceptance remains open

Seam gates remain 10 m / 0.0001 m/s / 1e-6 kg; final unreset orbit confirmation remains 1,000 m / 0.01 m/s. `physical_validation=false`, `target_closure=false`; M3/task 3.9 open. The E41 prior-center full Jacobian had rank six / condition 682.18744; current full rank is unknown.

## Preserved qualification and failures

[Fresh Q](docs/adr/experiments/0455-recovery-qualification.json) (`fe1374f8…`) binds the canonical manifest/preflight repair, 41/11 focused passes and [full frozen qualification](docs/adr/experiments/0455-recovery-qualification/suite-summary.json): 12,116 portable / 53 historical skips, then 531 live / no skips, 4,352 files/status/index unchanged on the repair worktree based at `7ba3fdf`. Aggregate wall/CPU 8,669.581969/8,569.788658 s; RSS 2,069,413,888 bytes. Its 13-chunk manufactured package, guarded receipt replay and 21/21 final review pass. First 13 fixture failures remain preserved.
Original E45.3 at `604e155` remains a consumed zero-arc process failure and refused cold audit; its task stays unchecked and both claims immutable. External E45.4 retains machine selector `E45.3`, distinguished by fresh Q/claims/output. `7ba3fdf` restored two original HTTP CRLF blobs; all 81 old pins/history remain preserved. Exact `2a57e25` CI passed on attempt 2; its Curl28 setup failure and later preserved descendants remain distinct evidence in ADR0455.
E44's consumed day ladder and E31–E43 evidence remain in the ADR journal; no consumed replay is queued. Earlier qualifications remain scoped to their original source/runtime snapshots.

## Automation and scope

Automation remains PAUSED. Work is foreground, autonomous within fixed physics. [Payload planner](examples/payload_planning/README.md) remains deferred after M3 archival; no later milestone is adopted.

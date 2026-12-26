# Current State

Updated: 2026-12-26 (Europe/Samara). Keep under 60 lines.

## Current: measured E46 selection mismatch

[ADR0456](docs/adr/0456-continue-accepted-seam-with-verified-surrogate.md) / [audited partial execution](docs/adr/experiments/0456-cancelled-run/result.json): corrected authority published at `a0fdafa`; one run returned `cancelled` after three complete T2 sensitivity probes, separate cold audit passed with zero scientific imports. No accepted correction or completed current response; physical rank unknown. Original outputs/claims are consumed, never resumed.
Negative departure-azimuth probe (-0.25 degree) improves position by 100,364,384.015172 m and speed by 8.568515958943 m/s; actual mismatch 14,292,924,155.21802 m / 970.2973544975766 m/s. It is not a proposed/accepted T3-confirmed step. Initial surrogate already predicted robust joint progress; scalar SLSQP instead selected speed worsening because position dominates its squared objective. A fresh Jacobian may still help; remaining refresh is not proven useless.
Next: implement/qualify [ADR0457](docs/adr/0457-balance-proposal-blocks-with-strict-physical-gates.md) objective-only relative block weighting in existing SLSQP, preserving legacy default, explicit recipe/cold replay and every physical gate. Saved-model prototype predicts joint reductions 2,438,324,162.714 m / 428.543099097 m/s; this is not an actual correction. Fresh qualification/publication/preflight precede E46.5 distinct full-model execution. No new constraints/backend, mission/vehicle/gate change or arbitrary quota.
Actual work: 13,194 forward + three reverse arcs; controller wall/CPU 1677.377313 / 1668.578256 s, outer run wall 1855.67 s / RSS 1,331,658,752 B; cold audit wall 323.83 s / RSS 1,199,161,344 bytes. Archive 2,202,574,427 raw bytes / 79,201 files, 333,440,179 compressed bytes / five parts, all verified. Per-query SPICE count unknown; zero accepted corrections makes cost per accepted step unknown.

## Verified baseline and open scientific gates

[ADR0455](docs/adr/0455-retain-zero-arc-ignition-refusal.md) / [E45.4 result](docs/adr/experiments/0455-recovery-result/result.json): T2 seam 14,393,288,539.23319 m / 978.8658704565202 m/s; T3 seam 14,393,288,536.748672 m / 978.865870006911 m/s; reserve 189.25153835915376 kg. Accepted center and fuel unchanged by E46.
Profile differences pass 2.585195633228574 m / 3.953004407604928e-7 m/s / 2.7966962079517543e-11 kg. Seam/profile gates 10 m / 1e-4 m/s / 1e-6 kg; final actual unreset orbit 1000 m / .01 m/s. Fixed d0004-t0001, 2000/500 kg vehicle, forces/kernels/dates/profiles. M3/task 3.9 open; physical_validation=false, target_closure=false.

## Qualification and preserved history

[Corrected Q](docs/adr/experiments/0456-recovery-qualification.json), SHA `4b22f2858f25d5efdcd1bf4c4f630eef1b17df38b0f969721bac8c32c533a43d`: 12,289 portable passes / 53 historical skips, 532 live passes / no skips; 4,579 frozen entries/index/status/HEAD, same-generation fixed/dynamic native packages and guarded zero-import/unchanged-claims replay. Narrow expected-JSON-context repair qualified; all 169 other production sources unchanged. Successful full suites were not repeated for evidence/docs.
[Original consumed E46 refusal](docs/adr/experiments/0456-refused-run/result.json), published `231fece`, and [separate completed-probe review](docs/adr/experiments/0456-refused-run/reviews/e46-completed-probe-cold-review-01.json) remain immutable. Corrected first-probe scientific endpoint objects match all 4398 original endpoints; no whole-file-byte equality claim or relabeling of the old failed process.
Foreground autonomous practical M3 work only; automation PAUSED. No UI, payload, ML or later milestone. Local model/optimizer failure is not global mission infeasibility.

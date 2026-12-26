# Current State

Updated: 2026-12-26 (Europe/Samara). Keep under 60 lines.

## Current: qualified E46.4, next actual balanced continuation

[ADR0457](docs/adr/0457-balance-proposal-blocks-with-strict-physical-gates.md) / [new qualification](docs/adr/experiments/0457-qualification.json), SHA `0baecce3d373af8842fda44e741c18a8cfe40d852a9fca50f3a327a9a993f71d`: objective-only relative block normalization in existing SLSQP, exact legacy default, explicit recipe/cold policy and narrow current-source admission are qualified. Only three production files changed; 167 others and physical helpers/gates remain unchanged.
Complete frozen Make: 12,329 portable passes / 53 historical skips, 532 live passes / no skips; all 4,724 checkout entries/index/status/HEAD unchanged. Same live pytest-832 generation supplies fixed 8,796-arc and partial 50-arc native packages; both independent audits pass. Guarded actual receipt replay passes with zero scientific imports and 1,623 unchanged claims. Earlier focused failures/cache warning/partial interruption remain retained. [Verification](docs/adr/experiments/0457-qualification/verification-index.json).
Measured qualification Make wall/CPU 9108.576533 / 9040.582451 s, peak RSS 1,943,699,456 B; separate guarded replay 184.793511 / 181.469708 s, RSS 1,178,992,640 B. These are qualification costs, not mission progress; no full suite repeated after documentation.
Next: publish/verify qualified source/Q, then preflight and execute distinct E46.5 at `/private/tmp/ariadna-e46-balanced-retained-20261226` from the unchanged accepted center. Existing strict prediction, full T2/conditional T3, event-driven Broyden/refresh/exact reuse and actual unreset orbit checks decide. Saved forecast is not an accepted correction. Never resume consumed outputs/claims.

## Verified baseline and open scientific gates

[ADR0455 / E45.4 result](docs/adr/experiments/0455-recovery-result/result.json): T2 seam 14,393,288,539.23319 m / 978.8658704565202 m/s; T3 seam 14,393,288,536.748672 m / 978.865870006911 m/s; reserve 189.25153835915376 kg. Accepted center and fuel remain unchanged.
Profile differences pass 2.585195633228574 m / 3.953004407604928e-7 m/s / 2.7966962079517543e-11 kg. Seam/profile gates 10 m / 1e-4 m/s / 1e-6 kg; final actual unreset orbit 1000 m / .01 m/s. Fixed d0004-t0001, 2000/500 kg vehicle, forces/kernels/dates/profiles. M3/task 3.9 open; physical_validation=false, target_closure=false; current physical rank unknown.

## Preserved partial evidence

[Audited corrected E46 partial](docs/adr/experiments/0456-cancelled-run/result.json), published `7eb0a54`: three complete T2 sensitivity probes, zero accepted corrections, passing independent cold audit. Negative departure azimuth (-0.25 degree) improves position/speed by 100,364,384.015172 m / 8.568515958943 m/s; it is not a T3-confirmed proposal. Initial surrogate already predicted joint improvement, but scalar objective selected speed worsening. A fresh Jacobian may still help; remaining refresh is not proven useless.
13,194 forward + three reverse arcs; outer run wall 1855.67 s / RSS 1,331,658,752 B; cold audit wall 323.83 s. Archive retains 79,201 raw files / 2,202,574,427 bytes. Old refusal, JSON-context recovery and qualification remain immutable; no probe promotion or consumed resumption.
Foreground autonomous practical M3 work only; periodic automation PAUSED. No arbitrary research quotas, UI, payload, ML or later milestone. Local model/optimizer failure is not global mission infeasibility.

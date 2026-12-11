# Current State

Updated: 2026-12-12 (Europe/Samara). Keep under 60 lines.

## Current decision
[ADR0368](docs/adr/0368-qualify-derived-sensitivity-evidence.md) completes E22.7:
ADR0367's maintained derived report and independent cold audit are qualified on
artificial52 observations. Both old failures/raw/diagnostics stay immutable.
Canonical grants and phase/episode receipts enforce 60/60/150 s, including reads,
subprocess cleanup and finalization; no new native/SPICE experiment was run.

## Next step
[Tasks](openspec/changes/refine-physical-trajectory/tasks.md): E22.8 remains unchecked
and needs a separate explicit real-data instruction after this qualified push,
pinned canonical grant and fresh input/source/resource admission. No real E22
numerical admission, derived report or audit was produced by E22.7.
Automation ariadna-m3 remains PAUSED. E22.3/E22.4 and M3 remain incomplete.

## Verified implementation and evidence
208 targeted;8483 portable/42 existing archive skips;413 live;Ruff/strict pass.
The final complete check ran on frozen source; exact hashes and logs are in ADR0368.
Artificial cold pair checks all24 columns/12 span/12 profile contrasts, populated
history, cancellation, null/reason changes and two retained fake failures. Independent
review closed watchdog/replay/receipt-type/clock gaps. Existing live regressions
ran; no E22.8, real-data numerical work, optimizer or new physical campaign ran.
The private outer caller requires POSIX main thread without an existing real timer.

## Scientific boundary
[ADR0365](docs/adr/0365-record-saved-sensitivity-arithmetic-refusal.md) and ADR0363
retain both real failed audits; ADR0366 arithmetic and ADR0368 are artificial only.
[ADR0360](docs/adr/0360-record-retained-physical-result.md): strict progress/closure fail;
quality ratio0.055218845838880794<0.25; miss about115,634km /5013m/s.
No B/candidate adoption; M3/task3.9, physical accuracy and mission safety remain open.

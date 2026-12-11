# Current State

Updated: 2026-12-12 (Europe/Samara). Keep under 60 lines.

## Current outcome
[ADR0366](docs/adr/0366-round-diagnostic-contrasts-once.md): artificial rounding
failure reproduced and producer diagnostics repaired. Exact rational intermediates
now reach each final output conversion; reference norms preserve tiny nonzero values.
Independent auditor, display tolerance and scientific gates are unchanged.
Legacy artificial B/span/profile fields fail the rule; corrected full52 cold audit passes.

## Next boundary
Artificial qualification does not verify the saved real-data diagnostics.
[ADR0365](docs/adr/0365-record-saved-sensitivity-arithmetic-refusal.md) and its
failed audit remain unchanged. No real archive numerical readback, retry, SPICE
experiment or trajectory integration was run in this repair. A separate decision
must define any new derived real-data report while preserving both failed audits
and original52/156 observations. E22.3/E22.4 and M3 remain incomplete.
[Tasks](openspec/changes/refine-physical-trajectory/tasks.md): E22.5 complete.
Automation ariadna-m3 PAUSED at the reserved real-data boundary.

## Scientific boundary
[ADR0360](docs/adr/0360-record-retained-physical-result.md): strict progress/closure fail;
quality ratio0.055218845838880794<0.25; miss about115,634km /5013m/s.
No B/candidate adoption; M3/task3.9, physical accuracy and mission safety remain open.

## Verification
152 targeted, 8427 portable passes/42 existing archive skips,413 live passes;
Ruff passed; full-suite checkout freeze verified. Durable logs and manufactured
witness retained in ADR0366. Independent review, strict OpenSpec, links/diff and
protected-source/history/evidence checks passed before commit.

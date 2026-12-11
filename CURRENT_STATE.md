# Current State

Updated: 2026-12-11 (Europe/Samara). Keep under 60 lines.

## Current outcome
[ADR0364](docs/adr/0364-repair-saved-sensitivity-audit.md): saved-audit repair qualified.
Historical nominal observations are matched only to nominal rows; full artificial
cold chains include baseline, probe and duplicate history. The new audit-archive
entry authenticates original source/receipt bytes separately from the repaired checker.

## Next authorized step
One distinct 60 s offline audit of the fixed ADR0363 capsule, already authorized.
No saved real audit run yet; preserve its first outcome without native retry.
[ADR0363](docs/adr/0363-record-sensitivity-audit-refusal.md) retains complete
52/156 data and the failed original audit; E22.3 stays historically failed.
[Tasks](openspec/changes/refine-physical-trajectory/tasks.md): E22.4 qualification
passed; saved-data verification pending. No new B or candidate adoption.
Automation ariadna-m3 remains PAUSED.

## Scientific boundary
[ADR0360](docs/adr/0360-record-retained-physical-result.md): strict progress/closure fail;
quality ratio 0.055218845838880794 < 0.25; miss about 115,634 km / 5,013 m/s.
M3/task3.9, physical accuracy and mission safety remain open.

## Verification
139 targeted, 8414 portable passes / 42 existing archive skips, 413 live passes.
Only the interrupted live lane was repeated; its durable log and checkout freeze verified.
Ruff, strict OpenSpec and local links/diff checked before commit.
Original44 physical sources, legacy, historical snapshots and0363 evidence unchanged.

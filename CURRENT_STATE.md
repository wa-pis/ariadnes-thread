# Current State

Updated: 2026-12-12 (Europe/Samara). Keep under 60 lines.

## Current decision
[ADR0367](docs/adr/0367-design-derived-sensitivity-report.md) designs a separate
corrected report from the fixed ADR0363 observations and ADR0365 failure capsule.
Original raw/diagnostics and both failed audits remain immutable. A future audit
reconstructs original rows independently and checks only new derived diagnostics.
Canonical provenance and changed-leaf inventory distinguish the report from old output.
External caps: derivation60 s, independent audit60 s, full new episode150 s.
Implementation, artificial cold qualification and one real episode are reserved.

## Next step
[Tasks](openspec/changes/refine-physical-trajectory/tasks.md): E22.6 design complete;
E22.7 implementation/qualification awaits instruction, E22.8 real execution separately
reserved after qualification. No report was generated and no numerical real-data
admission/audit, runtime test, SPICE or integration ran in this design stage.
Automation ariadna-m3 remains PAUSED. E22.3/E22.4 and M3 remain incomplete.

## Existing evidence
[ADR0366](docs/adr/0366-round-diagnostic-contrasts-once.md): manufactured rounding
failure reproduced and exact-intermediate diagnostics qualified with unchanged
auditor/tolerances:152 targeted,8427 portable/42 archive skips,413 live passes.
These results do not validate the corrected real-data report, which does not exist yet.
[ADR0365](docs/adr/0365-record-saved-sensitivity-arithmetic-refusal.md) retains the
span-contrast audit refusal; ADR0363 retains the original metadata refusal and52/156 data.

## Scientific boundary and checks
[ADR0360](docs/adr/0360-record-retained-physical-result.md): strict progress/closure fail;
quality ratio0.055218845838880794<0.25; miss about115,634km /5013m/s.
No B/candidate adoption; M3/task3.9, physical accuracy and mission safety remain open.
This design checks sources/recorded outcomes/archive inventory and hashes, local
links, protected runtime/evidence/history, independent review, diff and strict OpenSpec.
Tests are reused by unchanged code identity, not rerun or claimed as new qualification.

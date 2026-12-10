# Current State

Updated: 2026-12-11 (Europe/Samara). Keep under 60 lines.

## Current outcome
[ADR0363](docs/adr/0363-record-sensitivity-audit-refusal.md): E22.3 native collection complete,
52 evaluations / 156 attempted and completed arcs, one dispatch, all original caps met.
The sole independent audit failed at `E22 audit: frozen plan`; no audit.json.
E22.3 remains incomplete. All observations, failed receipts and source bytes are retained.
The producer's numerical diagnostics are not independently verified.

## Localized failure and next work unit
Auditor historical_matches lacks the producer's nominal-only condition, creating
nine tighter-profile metadata mismatches. The cold fixture had empty history;
a standalone audit test manually encoded the same incorrect cross-profile matches.
Correct that auditor/test convention and qualify a full artificial cold chain with
nonempty history, then use a distinct saved-only audit preserving original source
identity and failed receipts. No repair or second audit has run yet.
The complete saved observations need no new SPICE queries or integration.
[Contract](openspec/changes/refine-physical-trajectory/design.md#e22-campaign-recipe)
and [tasks](openspec/changes/refine-physical-trajectory/tasks.md) retain the unchanged gates.
No native retry, model adoption, new optimizer or old consumed-episode replay is authorized.
Automation ariadna-m3 remains PAUSED.

## Scientific boundary
[ADR0360](docs/adr/0360-record-retained-physical-result.md): E21.9 strict progress/closure fail;
quality ratio 0.055218845838880794 < 0.25; miss about 115,634 km / 5,013 m/s.
The hybrid B is not validated. M3/task3.9, physical accuracy and mission safety stay open.

## Verification
Native0/audit2. Inclusive preparation 1.094 s; physical396.883 s; native return398.091 s;
audit return0.122 s; campaign398.215 s. Caps120/1200/1320/60/1800 s unchanged.
Independent saved identity/count/clock/failure review passed; no numerical audit replay.
All48 package sources,44 original physical sources,15 resources,4 Conda records and
2 repository inputs authenticated. Runtime/tests/dependencies unchanged; ADR0362's
125 focused,8400 portable/42 archive skips,413 live passes reused by source identity.
This stage checks closed capsule, protected history/legacy, links/diff and strict OpenSpec.

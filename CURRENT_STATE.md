# Current State

Updated: 2026-12-15 (Europe/Samara). Keep under60lines.

## E29.5 consumed at admission — no new scientific result
[ADR0387](docs/adr/0387-record-retained-arrival-phase-admission-refusal.md) retains
one instructed orbit-run on clean2153df1. Exit2 after0.942798334s;2154tracked
files/Git status frozen. Child: “E26 R1 scenario digest differs”. Parent refusal
and all original receipts/stdout/stderr preserved; no retry or scientific audit.
Initializer/optimizer/SVD/native/SPICE calls zero by code order: failure before
solve/factory; no admission marker, snapshot, result or audit claim.
Cause: raw hashes of two different TOML files compared, despite identical values.
They differ only in two comment lines; R1 identity maps correctly bind both.
Synthetic fixture invented equal hashes and missed this retained-data case.
Separate saved-only forensic review confirms the cause, not physical accuracy.
E29.5 remains incomplete and consumed. Next: repair role-specific authentication
and representative distinct-hash cold/refusal tests; requalify before a separately
instructed new retained episode. Do not silently repeat this request.

## Qualification and latest physical evidence
[ADR0386](docs/adr/0386-qualify-lsmr-for-free-arrival-phase-targeting.md) remains
artificial LSMR qualification:0.025441743203m/8.88909236e-7m/s;3objectives/3J,
346targeted/9442portable/42existing skips/413live/Ruff/strict PASS. No code change
or full-suite replay for the ADR0387 evidence/documentation stage.
[ADR0380](docs/adr/0380-record-confirmed-native-continuation.md) remains last physical:
miss78046376.661m/4302.204227m/s; mass500.432611kg above500kg dry, closure=false.
Original F0 and M3/task3.9 remain open. Artificial closure and admission checks
are not real-force accuracy or mission safety. Preserve all prior failures.

## Authority and automation
Automation ariadna-m3 stays PAUSED; no new timed window was requested.
The old six-hour grant ended2026-12-12 18:05:31 Europe/Samara.
E31–E35 remain conditional, not a queue or blanket compute grant.
No changed vehicle/lunar phase/candidate/dates/physics/gates, ML, later milestone
or UI expansion is authorized. The consumed one-shot is not a retry grant.

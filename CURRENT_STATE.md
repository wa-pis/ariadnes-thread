# Current State

Updated: 2026-12-06 (Europe/Samara). Keep under 60 lines.

## Current decision
[ADR0325](docs/adr/0325-design-refusal-diagnostics.md): E17.4 design only.
Future v2 packet retains the prepared model, actual solve arguments/bounds and
optimizer return before validation, with exact words and explicit availability.
One in-memory envelope and final strict JSON; no checkpoint/durability promise.
Core first_error stays primary; capture/write errors are separate. Missing
mandatory diagnostics refuse observability, never ready/native admission.
Independent diagnostic mode binds raw SHA even on failure; no proposal authority.
Static source/design review and documentation checks only; no numerical tests.

## Next boundary
E17.5 needs a later explicit implementation instruction and manufactured-only
qualification of capture/errors/encoding/auditor/schema/valid-ready integration.
No implementation or new scientific run is authorized by E17.4.
E17.3 remains consumed; do not retry, clip outputs, relax bounds or change physics.
Automation ariadna-m3 PAUSED; M3/F18 and mission goal remain open.

## Retained facts
ADR0324: one E17.3 BVLS attempt refused at exact output-box check; diagnostics lost.
Its independent non-ready rejection confirms non-admission, not numeric cause.
No native trial/SPICE/integration; historical offending coordinate/magnitude unknown.
ADR0323 qualified 52 manufactured methods; unchanged and not rerun here.
ADR0321 retained miss 115634569.639 m / 5013.442148 m/s; not recalculated.
Closure stays 1000 m / .01 m/s plus physical validity; no admissible pair established.
Earlier ADR/evidence, runtime/tests/CI/dependencies and moon_to_mars.py unchanged.
No model/box/result/solve/candidate/audit arithmetic or physical-resource reads.
Base 1ab3bd8, dev only. Runtime tests not rerun for this design-only stage.

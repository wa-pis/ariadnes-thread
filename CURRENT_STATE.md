# Current State

Updated: 2026-12-07 (Europe/Samara). Keep under 60 lines.

## Current design
[ADR0330](docs/adr/0330-design-strict-bound-candidate.md): E17.9 design only.
Prospective adjacent-boundary-projection-v1 keeps raw solver words immutable.
Only exact immediate outward-neighbor words may copy exact stored endpoints;
anything farther outside refuses atomically. Emitted closed-box checks have no margin.
Actual rounded commands/displacement and existing strict prediction gates are rechecked.
New v3 proposal/audit/trial/caller bindings distinguish raw and emitted vectors.
No guarantee of ready/useful commands, solver optimality or physical closure.

## Next steps
E17.10 implementation/manufactured qualification requires a separate instruction.
Run full affected checks; old85+25 proofs alone do not qualify changed semantics.
E17.11 real offline use needs a later explicit choice after qualified commit/push.
Automation ariadna-m3 PAUSED; no new calculation or old-grant reuse authorized.

## Retained facts
ADR0329 E17.8 consumed once: raw z[3] below lower; diagnostics audit PASS only.
No new projection/neighbor/model/solver/candidate/prediction/audit arithmetic here.
Runtime/tests/CI/dependencies, old ADR/evidence and moon_to_mars.py unchanged.
No scientific imports/resources/SPICE/native/integration or runtime tests this stage.
Closure1000m/.01m/s and .001/.25 gates unchanged; M3/mission goal/safety open.
Measured base20a81d6, initially clean dev; design verification recorded with ADR0330.

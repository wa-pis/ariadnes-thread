# Current State

Updated: 2026-12-16 (Europe/Samara). Keep under 60 lines.

## Next: E29.29 fixed-point integration precision
[ADR0404](docs/adr/0404-qualify-fixed-point-integration-precision.md) E29.28 is
implemented and qualified. After the qualified commit/push, fresh receipt-bound
admission must run the same exact returned q/controls/phase once: P0 saved-tighter
parity, P1 repeat, then P2 repeat. P3 is unqualified and must not be dispatched.
No retained explicit-profile ladder was executed during qualification; E29.29 is open.
No optimizer, initializer, physical/gate change or unchanged failed replay.

## Verified implementation qualification
[Receipt](docs/adr/experiments/0404-precision-qualification.json) and
[evidence](docs/adr/experiments/0404-precision-qualification-evidence.zip):
10349 portable / 42 existing skips / 434 live; frozen full exit0/first_error null;
Ruff, strict OpenSpec, cold paths, native oracles and retained static checks PASS.
Measured frozen working tree based on `29f0bdf`; exact 72 runtime pins are
in the receipt, including 42 unchanged original sources plus two numerical
extensions, a separate factory extension and three new modules. Old44/69 maps
remain literal; seven SciPy/15 resources/four Conda records are unchanged.
2261 static checks used zero science imports/SPICE/propagation/optimizer;
21 synthetic native checks qualify P0-P2 only. P3 no-clamp readback is
unavailable and its native minimum-step refusals remain preserved.

## Retained scientific result
[Existing-profile outcome](docs/adr/experiments/0404-profile-comparison-outcome.json)
remains negative: coast294.952m/0.01364015m/s and arrival315.317m/0.007320817m/s
exceed the original agreement gates; the tighter observation repeats exactly.
No target closure or truth is established. The continuous solve is consumed;
[ADR0403](docs/adr/0403-retain-continuous-stop-and-check-current-precision.md)
corrects returned-repeat prose to row106/record281, parent77; evidence is unchanged.

## Gates and authority
All-four10m/0.0001m/s/1e-6kg agreement and1000m/0.01m/s closure gates are unchanged.
Point consistency would not establish derivatives, physical accuracy, feasibility
or continuous safety. All science/model/safety flags remain false; M3/task3.9 open.
User removes research quotas; automation ariadna-m3 remains PAUSED. No paid compute,
new candidate, physical change, ML, later-milestone or UI expansion.
No pending user permission; commit/push verified stages and continue here.

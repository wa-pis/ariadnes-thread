# Current State

Updated: 2026-12-08 (Europe/Samara). Keep under 60 lines.

## Verified stage
[ADR0342](docs/adr/0342-design-position-generation-reserve.md): E19.1 design only.
Generation position constraint targets fixed exactdecimal rho='0.00000001'; velocity unchanged.
Same SLSQP/objective/6variables/B/box/four inputs/ftol1e-10/maxiter100/zero start.
Fixed headroom is engineering policy, not a demonstrated sufficient numerical/physical bound.
Strict Decimal60 final nonregression, old>.001/.25 and actual joint/closure meanings unchanged.
Mapped reserve attainment is diagnostic only; equality never claims positive retained reserve.
Available final candidate/prediction snapshots survive refusal; prospective coherentv5/diagv3.
Source facts/API/draft/WHEN-THEN/links/history/legacy/diff/strict verified.
Zero new scientific calculations/tests/inputs extraction/resources/SPICE/integration.

## Next boundary
Automation ariadna-m3 remains PAUSED; no implementation or experiment authorized now.
Next E19.2 needs separate manufactured-only implementation instruction, connected qualification.
E19.3 requires qualified commit/push and later explicit one conditional pipeline instruction.
No target tuning, restoration/restart, new box/weights/model/physics or automatic continuation.
No guaranteed reserve retention; a stronger retention promise needs a separate policy.

## Retained limits
[ADR0341](docs/adr/0341-diagnose-saved-prediction-refusal.md):only predicted position gate failed.
Copied +14.45micrometres worsening; remaining predicted miss~115635km; local model only.
[ADR0340](docs/adr/0340-record-joint-progress-refusal.md):original E18.3 one-solve refusal consumed.
[ADR0338](docs/adr/0338-design-joint-terminal-progress.md):old admission/actual policy unchanged.
Solver-versus-mapping cause, local feasibility/model validity/target/physical/M3/safety unproved.
Public runtime/tests/CI/dependencies, old evidence and moon_to_mars.py unchanged.
Base45f124f initially clean pushed dev.

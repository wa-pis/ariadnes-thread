# Current State

Updated: 2026-12-08 (Europe/Samara). Keep under 60 lines.

## Verified stage
[ADR0341](docs/adr/0341-diagnose-saved-prediction-refusal.md): E18.4 saved-point diagnosis complete.
One unchanged Decimal60 final-gate reconstruction and one independent Fraction audit PASS.
31 manufactured checks (10 primary/21 independent); exact rounded words/pins agree.
Only position_nonincrease fails; reduction>.001 and velocity_nonincrease pass.
Predicted position norm increases0.000014447396405743...m (~14.45micrometres).
Predicted velocity norm decreases0.169421018865350741...m/s.
Unnormalized predicted weighted decrease8493681.24884641432644...; joint ready=false.
Exact Fraction and Decimal60 signs agree; this is a local affine prediction only.
Source/payload/receipt/cleanup joins verified; no repeated real diagnosis/audit.
Guard/caller: diagnosis0.073126167/0.096502208s; audit0.038250583/0.060693208s, all<60s.
Ruff, strict/docs/archive/links/history/legacy/diff verified; full unchanged suites not repeated.
Zero new optimization/SPICE/resource reads/physical propagation or native admission.

## Next boundary
Automation ariadna-m3 remains PAUSED; E18.3 refusal is consumed and explained.
Next user decision: design an explicit interior reserve for generation while retaining
strict final nonregression and all original physics/box/scales/thresholds.
No reserve method, new command selection or additional experiment implemented/scheduled.
Solver-model versus final-mapping attribution remains unobserved (no A*z comparison).

## Retained limits
[ADR0340](docs/adr/0340-record-joint-progress-refusal.md) preserves the original one-solve refusal.
[ADR0339](docs/adr/0339-qualify-joint-terminal-progress.md):170 methods/12 groups qualified at942afab.
[ADR0337](docs/adr/0337-measure-admitted-candidate-comparison.md):old weighted gain/position penalty.
No local/global infeasibility, model-validity, target-closure, physical/M3/safety proof.
Public runtime/tests/CI/dependencies, old evidence and moon_to_mars.py unchanged.
Basea1a55d3 initially clean pushed dev.

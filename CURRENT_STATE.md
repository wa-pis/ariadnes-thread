# Current State

Updated: 2026-12-01 (Europe/Samara). Keep under60lines.

## Current result
[ADR0306](docs/adr/0306-continue-returned-command-point.md): one user-requested
continuation from exact ADR0305 optimizer-returned108, not bestprobe110.
Model,13kernels, spacecraft, dates/states, chart/method/tolerances unchanged.
Compute budgets increased20/140/1200s/1260s to100/700/2400s/2460s only.
Initial108 replay: exact zero state/mass difference.

## Measured progress and stopping condition
94 complete physical objectives,282/282 arcs,218.958414s external wall.
SciPy stopped byxtol atnfev22/njev12, status3/success=true; no limit/timeout.
Returnedpoint81:115634569.638731m/5013.442148330m/s,600.594786kg.
Startingpoint108:176075240.389287m/5795.202523977m/s.
BestweightedFDprobe62:118653882.598297m/5002.904955569m/s; separate observation.
Neither meets1000m/0.01m/s; solver success is not physical closure.
Reason beyond xtol remains undiagnosed; no infeasibility or accuracy proof.
[Result](docs/adr/experiments/0306-returned-point-continuation-result.json),
[raw worksheet/logs/states/audit](docs/adr/experiments/0306-returned-point-continuation-evidence.zip).

## Verification and next boundary
46+2+7 artificial checks and independent saved-only audit PASS:13kernel pins,
all94 endpoint words/norms/scores,282counts and mass error<=2.52204e-08kg.
The audit checks arithmetic/accounting; no independent dynamics/tighter replay.
Next useful question: why parameter steps shrink while residual remains large;
simply raising max_nfev did not prevent the observed xtol stop. No extra run yet.
Repository runtime/tests/CI/deps unchanged; src/tests+worksheet Ruff/strict pass.
Portable/live pytest not repeated for archived evidence. Previous artifacts and
moon_to_mars.py unchanged. F18 and strict M3/physical qualification/safety open.
Automation ariadna-m3 ACTIVE; resumed by user every5min after ADR0306. No M4–M6/ML/UI work.
Dev only; main/remotes/history unchanged. Measured based1682903c51d3f9320d215af69a681325f014595.

# Current State

Updated: 2026-12-02 (Europe/Samara). Keep under60lines.

## Current result
[ADR0307](docs/adr/0307-diagnose-saved-xtol-stop.md): saved-data/source diagnosis
of ADR0306 xtol stop, no new physical evaluations or changed model/tolerances.
12 ordered Jacobian batches/22 other objectives/94 total;21 observed steps.
All six tail88–93: plain secant predicts lower cost, measured cost increases.
Observed81→93 delta1.957791177e-8 < source xtol RHS2.890129894e-8.
Raw solver steps/trust radii/quadratic model were not logged; exact causal
attribution, minimum/infeasibility and numerical accuracy remain unproved.

## Physical result remains unchanged
[ADR0306](docs/adr/0306-continue-returned-command-point.md):94 physical trials,
282/282arcs in218.958414s, exact replay of prior returned108.
Returned81:115634569.63873115m/5013.442148329756m/s,600.594786kg.
SciPy status3/success=true, nfev22/njev12; not compute-budget exhaustion.
BestFDprobe62 remains separate. Neither passes1000m/0.01m/s.
Model,13kernels, spacecraft, epochs/states and scientific tolerances unchanged.

## Verification and next boundary
7 artificial checks plus3 independent arithmetic identities; saved Decimal60
audit PASS. Analyzer external0.205058s<60; no SPICE/integration/optimizer calls.
Initial1800s preparation estimate exceeded, removed before execution; original
and amended contracts retained. No claim that preparation met its estimate.
[Result](docs/adr/experiments/0307-saved-xtol-diagnosis-result.json),
[evidence](docs/adr/experiments/0307-saved-xtol-diagnosis-evidence.zip).
Next: minimal local directional/FD accuracy check contract and artificial checks;
no blind budget increase, tolerance relaxation or new physical run in ADR0307.
Runtime/tests/CI/deps unchanged; Ruff/strict pass, fullpytest not repeated.
Previous evidence and moon_to_mars.py unchanged. F18/strictM3, independent
dynamics, physical accuracy and mission safety remain open.
Automation ariadna-m3 ACTIVE every5min; pause for actual user decision/action.
Dev only; main/remotes/history unchanged. Offline measured base bec064f.

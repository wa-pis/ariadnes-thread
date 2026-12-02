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
[ADR0308](docs/adr/0308-check-a-fixed-directional-response.md): design fixed
six probes x0, exact88, x0−p, x0+p/4, x0−p/4, x0 with p=88−81.
Next E5: qualify minimal existing-path worksheet and independent saved auditor
on artificial data; E6 not yet executed. Six calls/18 arcs,120s shared/180s
external, audit60s; actual rounded spans and unchanged replay/science gates.
No optimizer, native/SPICE or artificial execution in this design stage.
Runtime/tests/CI/deps unchanged; Ruff/strict pass, fullpytest not repeated.
Previous evidence and moon_to_mars.py unchanged. F18/strictM3, independent
dynamics, physical accuracy and mission safety remain open.
Automation ariadna-m3 ACTIVE every5min; pause for actual user decision/action.
Dev only; main/remotes/history unchanged. Saved diagnosis base bec064f; design base d51d7c2.

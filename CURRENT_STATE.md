# Current State

Updated: 2026-12-05 (Europe/Samara). Keep under60lines.

## Current result
[ADR0310](docs/adr/0310-measure-fixed-directional-mismatch.md): E6 complete once,
6 physical objectives/18 arcs,15.086549s shared/15.245671s external, no errors.
One independent Decimal60 saved audit PASS,0.047789s external; actual watchdog,
cleanup and8qualified+physical source/15resource pins checked separately.
Baseline/81/88 replay differences zero; baseline endpoint words/mass bitwise equal.
Saved-J prediction and observed responses disagree at both scales1/1⁄4:
normalized velocity discrepancy1.157993/1.154535m/s,38.9968%/38.8803% of predicted
response norm. Predicted scaled-cost slope negative, measured finite slopes
positive. This identifies a poor local prediction, not its cause/true derivative.
[Result](docs/adr/experiments/0310-directional-response-result.json),
[evidence](docs/adr/experiments/0310-directional-response-evidence.zip).

## Physical result remains unchanged
Baseline returned81:115634569.63873115m/5013.442148329756m/s,600.594786kg.
No command selected or1000m/0.01m/s closure. Model,13kernels, spacecraft,
epochs/states and scientific/integration/solver tolerances unchanged.
Exact replay does not bound deterministic numerical error or physical accuracy.

## Next boundary
Design a bounded saved/source-only attribution of the six J81 column
contributions and actual finite-difference perturbations; check chart/control
conversion and optimizer-source conventions. No new physical probes/extra scales
or optimizer call before a separately justified contract and checks.
E5's37artificial checks remain valid,8qualified sources unchanged. Fullsrc/tests
and worksheets/summary Ruff, strict OpenSpec and documentation checks pass.
Runtime/tests/CI/deps unchanged; portable/live pytest and E5 not repeated.
Prior evidence and moon_to_mars.py unchanged. F18/strictM3, independent dynamics,
physical accuracy and mission safety remain open; no99% claim.
Automation ariadna-m3 ACTIVE every5min; pause for actual user decision/action.
Dev only; main/remotes/history unchanged. E6 measured base ceb4792.

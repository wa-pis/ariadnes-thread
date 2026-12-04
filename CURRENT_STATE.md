# Current State

Updated: 2026-12-05 (Europe/Samara). Keep under60lines.

## Current result
[ADR0311](docs/adr/0311-attribute-saved-prediction-by-column.md): E7 design complete.
Saved/source-only attribution freezes8prior/6E6 rows,6columns,2existing spans
and5named sources. Actual FD/control deltas, signed scaled/SI contributions and
cost sums; strict zero/context/rounding rules and independent arithmetic checks.
Design only: no attribution calculation, artificial execution or physical work.
[Input pins](docs/adr/experiments/0311-column-attribution-input-pins.json).

## Physical result remains unchanged
[ADR0310](docs/adr/0310-measure-fixed-directional-mismatch.md): E6 complete once,
6objectives/18arcs,15.086549s shared/15.245671s external, saved audit PASS.
Baseline/81/88 replay zero. Saved-J velocity prediction disagrees by~39% of its
predicted response norm at both existing scales; cost-slope signs oppose.
Cause/true derivative/accuracy remain unproved. Baseline residuals115634569.64m/
5013.442148m/s; no1000m/0.01m/s closure or command selection. Exact replay does
not bound deterministic numerical error. Scientific model/inputs/tolerances fixed.

## Next boundary
E8: minimal stdlib worksheet plus separate Decimal60 auditor, manufactured cases,
independent review, frozen sources and applicable Ruff/strict. No real saved run.
E9: only after E8/fresh input/source/context admission, one saved report and one
separate audit each under external60s including final writes. No SPICE/native/
propagation/optimizer/new scales or tolerance changes. Do not repeat E5/E6.
Runtime/tests/CI/deps unchanged; full pytest not repeated for this design.
Previous ADR/evidence and moon_to_mars.py unchanged. F18/strictM3, independent
dynamics, physical accuracy and mission safety remain open; no99% claim.
Automation ariadna-m3 ACTIVE every5min; pause for actual user decision/action.
Dev only; main/remotes/history unchanged. E7 design base a2e66f5.

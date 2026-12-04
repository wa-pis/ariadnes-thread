# Current State

Updated: 2026-12-05 (Europe/Samara). Keep under60lines.

## Current result
[ADR0313](docs/adr/0313-read-back-saved-column-contributions.md): E9 complete once.
One saved6column/2span report and independent Decimal60 saved audit PASS;
observed0.065782s/0.061542s, qualified child60s guards, actual groups absent and
9sources/inputs unchanged. First-burn angular columns dominate/partly oppose;
actual h/x0~1e-4, |h/p|>1. All six scaled cost contributions negative, sum~-25.63M.
This verifies saved prediction assembly, not erroneous columns/true derivative.
[Result](docs/adr/experiments/0313-saved-column-attribution-result.json),
[evidence](docs/adr/experiments/0313-saved-column-attribution-evidence.zip).

## Physical result remains unchanged
ADR0310 E6 complete once,6objectives/18arcs, replay differences zero, saved audit
PASS. Saved-J velocity prediction discrepancy~39% of its predicted response norm;
measured cost-slope signs oppose prediction. Cause/accuracy remain unproved.
Baseline115634569.64m/5013.442148m/s, no1000m/0.01m/s closure. No new physical work.
Model/inputs/tolerances fixed; exact replay does not bound numerical accuracy.

## Next boundary
Design a minimal bounded fidelity diagnostic for the first-burn angular prediction.
Record fixed operands, distinguish tested hypotheses, limits and independent checks
before implementation/qualification or new physical execution. Do not select a
new step/method or repeat E9/E8/E6 by default; no new optimizer/candidate search.
Parent cleanup/finalization not preemptible; measured observer never kills guard.
Admission/prelaunch corrections retained; no real report/audit retry occurred.
Documentation/manifest/720links/2anchors/history/diff/strict checks PASS.
Runtime/tests/CI/deps unchanged; full pytest/E5/E6/E8 not repeated. Earlier evidence
and moon_to_mars.py unchanged. F18/strictM3, independent dynamics, physical
accuracy and mission safety remain open; no99% claim.
Automation ariadna-m3 ACTIVE every5min; pause for actual user decision/action.
Dev only; main/remotes/history unchanged. E9 measured base189e459.

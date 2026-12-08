# Current State

Updated: 2026-12-08 (Europe/Samara). Keep under 60 lines.

## Verified stage
[ADR0340](docs/adr/0340-record-joint-progress-refusal.md): E18.3 consumed once, no-proposal.
One SLSQP dispatch/return; status0/success=true, nit/nfev/njev10/10/10.
Complete model/solve/return diagnostics; final combined prediction readiness refused.
Which of decrease>.001/position nonincrease/velocity nonincrease failed is unknown:
refusal packet omits final candidate/prediction; no reconstruction was run.
Solver normalized fun is not the final rounded-command acceptance calculation.
Guardexit1/no timeout0.4334275840083137s; caller readback0.4562810420175083s.
Independent saved/source/receipt/pin/noncontinuation review PASS, no scientific audit.
39 staged files and four inputs fixed; no public runtime/tests/CI/dependency change.
Administrative process-filter false positive repaired before science;16 artificial checks.
Zero proposal audits/physical preflights/SPICE/objectives/arcs/result audits.
Ruff, docs/artifact/history/legacy/diff/strict verified; unchanged full suites not repeated.

## Next boundary
Automation ariadna-m3 enabled then PAUSED on the terminal refusal, as instructed.
No retry, new candidate, independent prediction calculation or physical run authorized now.
Suggested user decision: reconstruct the final rounded candidate and three predicates
from saved operands once offline, independently checking the reason for refusal.
No new optimizer/SPICE/propagation is needed for that proposed diagnostic.
Original physics/scales/tolerances/hybrid model/box/command chart remain fixed.

## Retained limits
[ADR0339](docs/adr/0339-qualify-joint-terminal-progress.md):170 methods/12 groups qualified at942afab.
[ADR0338](docs/adr/0338-design-joint-terminal-progress.md):same-box joint-progress method.
[ADR0337](docs/adr/0337-measure-admitted-candidate-comparison.md):old weighted gain/position penalty.
Local/global infeasibility, model validity, target closure, physical accuracy/M3/safety unproved.
moon_to_mars.py and historical evidence unchanged. Base942afab initially clean pushed dev.

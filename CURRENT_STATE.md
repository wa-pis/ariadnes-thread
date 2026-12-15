# Current State

Updated: 2026-12-15 (Europe/Samara). Keep under60lines.

## Actual restart verified — step stagnation, not closure
[ADR0391](docs/adr/0391-record-orbit-restart-step-stagnation.md): clean87250e0
frozen128evaluations/384arcs,16objectives/9J. Genuine111/repeat125, center94/126
and seed0/127 exact; resources/native/audit/parent/owner processes PASS.
Miss16339941.134813989m/40.29486890388888m/s; mass500.142389975kg>500dry.
Nominal closure=false; no tighter confirmation. Strict local progress=false.
Status3 xtol step-stagnation occurs before18cap; owner381.130269s.
Original F0 miss19414975.240m/4990.785438m/s; phase is freely selected only on
same fixed Mars orbit. Old failures, external preflight refusal and independent
reviewer clock-assumption correction preserved in distinct closed evidence.

## Locality design accepted — implementation next
[ADR0392](docs/adr/0392-measure-jacobian-locality-at-stagnated-return.md) fixes
next implementation/qualification: fixed-center/fixed-phase derivative locality using
both numerical profiles and seven quarter levels1..1/4096 (172eval/516arcs).
Latest rejected displacement is0.00039485h; accepted0.00359591h; full-span velocity
asymmetry46.6–52.9% on axes0/2/5. These justify screening, not an adopted step,
derivative-error bound, changed inputs/h/bounds or proven reachability.
Do not chain unchanged restarts or merely raise max_nfev after xtol termination.
[ADR0390](docs/adr/0390-continue-from-an-audited-orbit-return.md) qualification:
130targeted/9507portable/42existing skips/413live/Ruff/strict;2172files frozen,
1295.700796s. Runtime/source unchanged since that qualified87250e0 commit.

## Authority and scientific status
[ADR0388](docs/adr/0388-renew-calculation-without-a-global-compute-cap.md) authorizes
continued fixed-problem computation without a global cap. Automation ariadna-m3
stays PAUSED; no new schedule requested. No paid external computation or changed
physical inputs/gates, ML/later milestone or UI expansion is authorized.
M3/task3.9 remains open;1000m/0.01m/s and physical/resource checks unchanged.
Numerical evidence/process success does not establish physical accuracy/safety.

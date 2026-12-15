# Current State

Updated: 2026-12-15 (Europe/Samara). Keep under60lines.

## Actual locality verified — numerical agreement fails
[ADR0393](docs/adr/0393-retain-fixed-state-locality-and-profile-disagreement.md):
clean ee942bf, frozen2188files,172evaluations/516arcs; native/audit/parent/owner
and independent saved-only review PASS. Source125 and each profile replay exactly.
All86 nominal/tighter pairs fail10m/0.0001m/s/1e-6kg agreement; center arrival
211.676922m/0.008577999m/s apart, maxima297.231412m/0.012134101m/s.
Full-h derivatives show locality effects; smallest spans are not uniformly better.
No optimizer/initializer/command/step adoption; owner1700.180606s.

## Target remains open; next numerical policy
[ADR0391](docs/adr/0391-record-orbit-restart-step-stagnation.md): last genuine
returned111/repeat125 misses16339941.134814m/40.294869m/s, mass500.142390kg.
Status3 xtol before18cap; closure/strict last-step progress false.
[ADR0394](docs/adr/0394-fit-with-measured-anisotropic-secants.md) now specifies
nonuniform effective h/new derived numerical inset and ftol/xtol1e-12 under a
separate method; original physical bounds/inputs/profiles/gates fixed. Next:
implement/qualify whole maintained path, then one real fit/audit. Old profile
agreement stays false; a nominal root must pass tighter closure/all four gates.
If that fails, qualify integration precision at the same candidate before retuning.
Original F0 distinct/unsatisfied; reachability and a remedy remain unproved.

## Verified implementation and authority
[ADR0392](docs/adr/0392-measure-jacobian-locality-at-stagnated-return.md):285 selected
cases covered green;9603portable/42existing skips/413live/Ruff/strict PASS;
frozen required run1398.345472s. Runtime unchanged by current evidence-only stage.
Original44 physical sources/inputs/h/environment/moon_to_mars.py unchanged.
[ADR0388](docs/adr/0388-renew-calculation-without-a-global-compute-cap.md) authorizes
continued fixed-problem computation without a global cap. Automation ariadna-m3
stays PAUSED; no new schedule requested. No paid external computation or changed
physical inputs/gates, ML/later milestone or UI expansion is authorized.
M3/task3.9 remains open;1000m/0.01m/s and physical/resource checks unchanged.
Numerical evidence/process success does not establish physical accuracy/safety.

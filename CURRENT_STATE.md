# Current State

Updated: 2026-12-15 (Europe/Samara). Keep under60lines.

## First real free-phase endpoint — not closure
[ADR0389](docs/adr/0389-retain-first-real-free-phase-endpoint.md): clean0adbb45
frozen native run154evaluations/462arcs,18objectives/11Jacobians.
Genuine returned136 repeats exactly151; center152 and seed153 also exact.
Miss19444239.452019036m/54.78740939690912m/s; mass500.641444590kg>500dry.
Nominal closure=false; no tighter run. Last-step joint/command progress=false.
Shared free phase changes; old fixed-F0 miss21946309.367m/4862.694881m/s.
Original episode exits2 at stale120s watchdog post-check; raw failure preserved.
Separate unchanged saved-only complete numerical audit PASS, process stays failed.

## Restart implementation qualified — actual continuation next
[ADR0390](docs/adr/0390-continue-from-an-audited-orbit-return.md): optional hash-
bound closed restart admission, independently re-audited genuine returned repeat,
fixed inputs/goal/source/process/resource joins, identical-seed rejection.
Both watchdog lifetimes repaired, initial120s alarm/readiness transition preserved.
130targeted/9507portable/42existing skips/413live/Ruff/strict PASS.
Mandatory check: all2172files/Git status frozen,1295.700796s within3000s.
Source pins/full evidence retained; original44 physical sources, core solver,
checker, goal and moon_to_mars.py unchanged. No actual restart at qualification.
Next: one distinct real restart from repeat151, fresh phase/Jacobians and audit.
Saved E30 shows late slowing/full-span asymmetry; neither proves derivative error
or infeasibility. If slowing repeats, qualify locality before unchanged chaining.

## Authority and scientific status
[ADR0388](docs/adr/0388-renew-calculation-without-a-global-compute-cap.md) authorizes
continued fixed-problem computation without a global cap. Automation ariadna-m3
stays PAUSED; no new schedule requested. No paid external computation or changed
physical inputs/gates, ML/later milestone or UI expansion is authorized.
M3/task3.9 remains open;1000m/0.01m/s and physical/resource checks unchanged.
Numerical evidence and process repair do not establish physical accuracy/safety.

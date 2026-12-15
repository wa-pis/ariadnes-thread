# Current State

Updated: 2026-12-15 (Europe/Samara). Keep under60lines.

## First real free-phase endpoint — not closure
[ADR0389](docs/adr/0389-retain-first-real-free-phase-endpoint.md) records clean
0adbb45 frozen native run:154 evaluations/462 arcs,18 objectives/11 Jacobians.
Genuine returned136 repeats exactly in151; center152 and seed153 also exact.
Miss19444239.452019036m/54.78740939690912m/s; mass500.641444590kg>500dry.
Nominal closure=false; no tighter run. Last-step joint/command progress=false.
Shared free Mars phase changes; old fixed-F0 miss is21946309.367m/4862.694881m/s.
Original process exited2 after complete data: stale120s watchdog post-yield check,
not1200/1320/1500s compute exhaustion. Original receipt/log/failure preserved.
Separate unchanged saved-only checker PASS complete evidence; no new propagation.
This does not promote original process, establish physical accuracy or mission safety.

## Next useful work
Repair/qualify both E29 watchdog lifetimes, keeping the initial120s alarm before
untrusted reads and authenticated readiness transition. Then specify/qualify
same-problem restart from the actual returned/repeated command; unchanged entry
would replay E27. Use fresh phase initialization/Jacobians; no stale/best-probe seed.
[ADR0388](docs/adr/0388-renew-calculation-without-a-global-compute-cap.md) authorizes
continued computation without a global cap; preserve science inputs and all gates.
Current prior runtime qualification:291targeted/9474portable/42existing skips/
413live/Ruff/strict (ADR0387). New software repair qualification pending.
M3/task3.9 stays open;1000m/0.01m/s and all physical/resource checks unchanged.

## Authority and automation
Automation ariadna-m3 stays PAUSED; no new schedule requested.
Old six-hour grant ended2026-12-12 18:05:31 Europe/Samara; ADR0388 renews fixed-
problem computation authority. No paid external computation, physical-input change,
ML/later milestone or UI expansion is authorized. Preserve every prior failure.

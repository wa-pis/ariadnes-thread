# Current State

Updated: 2026-12-15 (Europe/Samara). Keep under60lines.

## Actual restart verified — target remains open
[ADR0391](docs/adr/0391-record-orbit-restart-step-stagnation.md): clean87250e0
frozen128evaluations/384arcs,16objectives/9J. Genuine111/repeat125; all replays,
resources/processes/independent complete audit PASS. Miss16339941.134813989m/
40.29486890388888m/s; mass500.142389975kg>500dry. Nominal closure=false;
no tighter confirmation. Strict last-step progress=false; status3 xtol before18cap.
Original F0 remains distinct/unsatisfied. Old failures stay in closed evidence.

## Locality implementation qualified — actual measurement next
[ADR0392](docs/adr/0392-measure-jacobian-locality-at-stagnated-return.md): fixed
ADR0391row125/phase, two profiles/seven quarter levels1..1/4096,172eval/516arcs.
285selected cases covered green;9603portable/42existing skips/413live/Ruff/strict
PASS;2184files/Git frozen, full1398.345472s. Full-volume cold success/partial,
exact/high-precision independent oracles and threshold-edge tests pass. Prior
fixture/assertion/lint failures retained. Original44 physical sources, input h,
bounds, legacy solver recipe, gates/environment/moon_to_mars.py unchanged.
Next: one identified actual locality measurement at this fixed point/phase;
independent saved-data audit and honest profile/locality comparisons. No optimizer,
initializer, changed physical input or automatic span adoption. No unchanged
restart chain or merely raised max_nfev after xtol stagnation.

## Authority and scientific status
[ADR0388](docs/adr/0388-renew-calculation-without-a-global-compute-cap.md) authorizes
continued fixed-problem computation without a global cap. Automation ariadna-m3
stays PAUSED; no new schedule requested. No paid external computation or changed
physical inputs/gates, ML/later milestone or UI expansion is authorized.
M3/task3.9 remains open;1000m/0.01m/s and physical/resource checks unchanged.
Numerical evidence/process success does not establish physical accuracy/safety.

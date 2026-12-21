# 0428 — Retain the audited comparison of the original M2 grid

Date: 2026-12-21 (Europe/Samara)
Decision status: accepted — retain the measured ideal-model comparison; physical candidate selection pending
Implementation: complete grid and independent offline audit; off-front admission is design only
Scope / milestone: E33.6–E33.7 in M3
Measured revision: `d70b3558da6e2b0c0d9ba84d83533054b606e93f`, clean `dev`
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-screen-the-complete-original-m2-grid-before-a-physical-trial), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e33--screen-saved-m2-alternatives)
Supersedes / Superseded by: none; executes [ADR0427](0427-screen-original-m2-grid.md) and preserves the [ADR0426 nomination](0426-screen-saved-m2-alternatives.md#audited-comparison).

## Context and constraints

Does the original time/propellant Pareto filter hide useful geometry and
energy trade-offs? The single M2 replay used the original grid, scenario,
vehicle (2,000/500 kg, 1,000 N and 450 s Isp), ephemerides, solver and
constants. It attempted and solved all 1,980 cells. Zero failed; 256 met
`m_final >= 500 kg`. The legacy search result, including all numeric values
in the ordered 16 Pareto candidates, matches both ADR0119 copies bit for
bit. All ordered kernel identities and provenance passed. The search took
0.186 s; the collector took 1.162 s including input/source/kernel checks
on this host. There was no repeat, sampling or numerical propagation.

## Options considered

- Use only the historical front: retains the lowest energy and the
  readily admitted reference candidates, but hides other trade-offs.
- Use the minimum worst-angle row with 50 kg ideal reserve: the frozen
  fallback rule nominates `d0005-t0000`; this isolates the geometry gain
  at the cost of smaller fuel margin and a longer lunar burn.
- For a first engineering trial, prefer a row with near-best geometry,
  shorter lunar burn and more ideal fuel margin: `d0004-t0001` remains a
  simpler first trial to consider. Keep the off-front winner for a
  separate comparison if the user values its improved angles.

## Decision and rationale

The full grid exposes substantially more alternatives. The six exploratory
balance goals are unattainable together on this grid: even before applying
50 kg reserve, **no ideal mass-feasible row meets both 10° plane-angle
heuristics**. The rule therefore fell back to the smallest worst angle
in the reserve pool, as fixed before the calculation.

| Ideal dry-mass margin filter | Eligible | Four-objective front | Off legacy front | Both angles ≤10° | All six goals |
| --- | ---: | ---: | ---: | ---: | ---: |
| ≥0 kg | 256 | 58 | 42 | 0 | 0 |
| ≥50 kg | 212 | 55 | 39 | 0 | 0 |

The extra reserve drops 44 cells and changes the geometry leader:
`d0008-t0000` has a worst angle of 11.73° but carries just 39.75 kg above
dry mass. With the reserve, `d0005-t0000` leads at 12.03°. The mass-feasible
cells span 10 departure dates, the comparison eight, and the original
front two. The report retains the top five per group in both reserve
pools and all 1,980 cells, including the 1,724 that failed dry mass.

### Comparison table

In the paired columns, departure is first. Burn percentages divide
ideal max-thrust durations by the configured Moon/Mars orbit periods.
Margin is mass above the original 500 kg dry mass (before the separate
50 kg accounting requirement). These are proxies, not observed burns.

| Candidate (group) | Depart → Arrive (UTC) | Flight (d) | Δv (km/s) | Angles (°) | Cross-plane v∞ (m/s) | Burn/period (%) | Margin (kg) | Historic front |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `d0001-t0035` (energy) | 2031-01-09 → 2031-10-27 | 291.4 | 3.583 | 53.92 / 15.85 | 1974.5 / 1031.0 | 40.48 / 8.54 | 388.0 | yes |
| `d0004-t0000` (prior comparison) | 2031-02-03 → 2031-08-02 | 180.0 | 4.820 | 14.58 / 11.57 | 554.0 / 1159.9 | 37.14 / 13.53 | 170.9 | yes |
| `d0004-t0001` (prior comparison) | 2031-02-03 → 2031-08-06 | 183.2 | 4.644 | 11.86 / 12.41 | 450.2 / 1195.6 | 36.99 / 13.07 | 198.2 | yes |
| `d0004-t0006` (prior comparison) | 2031-02-03 → 2031-08-21 | 199.1 | 4.095 | 0.46 / 18.19 | 18.8 / 1462.7 | 38.76 / 10.84 | 290.8 | yes |
| `d0005-t0000` (balanced geometry, recommendation) | 2031-02-12 → 2031-08-11 | 180.0 | 5.428 | 9.45 / 12.03 | 583.2 / 1084.0 | 55.66 / 9.65 | 84.6 | no |
| `d0007-t0014` (lunar departure) | 2031-03-01 → 2031-10-11 | 224.5 | 4.671 | 0.01 / 24.71 | 0.7 / 1646.5 | 57.37 / 7.13 | 194.0 | no |
| `d0000-t0044` (mars arrival) | 2031-01-01 → 2031-11-17 | 320.0 | 5.315 | 66.73 / 7.57 | 3769.3 / 576.0 | 62.67 / 7.31 | 99.7 | no |
| `d0011-t0044` (date/direction diversity) | 2031-04-04 → 2032-02-18 | 320.0 | 5.247 | 85.35 / 10.48 | 2297.2 / 1134.8 | 38.56 / 14.25 | 109.1 | no |
| `d0002-t0040` (date/direction diversity) | 2031-01-17 → 2031-11-21 | 307.3 | 4.427 | 39.21 / 12.42 | 1929.0 / 938.0 | 48.92 / 8.90 | 233.5 | no |
| `d0008-t0044` (date/direction diversity) | 2031-03-09 → 2032-01-23 | 320.0 | 4.674 | 67.46 / 11.69 | 1821.7 / 1174.0 | 34.03 / 14.03 | 193.5 | no |

`d0005-t0000` improves the worst angle by **0.38°** relative to
`d0004-t0001` and shortens its ideal Mars burn, but requires **783.42 m/s**
more total ideal delta-v, leaves **113.57 kg** less ideal dry margin,
and raises the ideal lunar burn from **36.99%** to **55.66%** of one
parking-orbit period. Its lunar cross-plane speed is also larger, despite
the smaller lunar plane angle. It is a useful geometry control, not a
clearer first finite-thrust candidate. The `d0004` duration neighbors
`t0000`–`t0003` all preserve 50 kg and fall under the 40%/15% burn
heuristics. Adjacent `d0004-t0002` trades a 13.34° worst angle for 223.07 kg
of dry margin and 4.490 km/s. This is support along the sampled duration
axis on one date, not evidence of physical robustness or a wider viable
launch window.

Recommend **`d0004-t0001` for the first physical trial decision**, with
`d0005-t0000` as the separately reported geometric nomination. This is an
engineering interpretation of the audited table; the preregistered M2
ranking and ADR0426 nomination are unchanged. No candidate is authorized
for a physical run by this report.

### Launch-window heatmaps

All maps share departure date (UTC) and flight duration (days). The color
ranges cover all 1,980 cells, including mass-infeasible cells; use the dry
margin map with the geometry maps. Numbered marks match the shortlist,
and red denotes the frozen screen's geometry nomination.

| Metric | Heatmap |
| --- | --- |
| Total ideal delta-v | [km/s](experiments/0428/maps/total_delta_v_m_s.svg) |
| Departure plane mismatch | [degrees](experiments/0428/maps/departure_plane_mismatch_deg.svg) |
| Arrival plane mismatch | [degrees](experiments/0428/maps/arrival_plane_mismatch_deg.svg) |
| Ideal dry-mass margin | [kg](experiments/0428/maps/ideal_dry_margin_kg.svg) |
| Worst plane mismatch | [degrees](experiments/0428/maps/max_plane_mismatch_deg.svg) |
| Worst burn duration / period | [percent](experiments/0428/maps/worst_burn_period_ratio.svg) |

## Consequences and revisit conditions

The unchanged M3 handoff was exercised offline with its M2 result injected
from the exact captured legacy front. The four reference candidates passed
its candidate checks; all six new shortlisted rows, including `d0005-t0000`,
were refused by front membership. This check made no new SPICE calls and
ran no trajectory. The ADR0427 `research_grid_candidate` proposal is the
separate path for any later off-front trial: bind to the audited ledger and
scenario/model/kernel identities, independently check the reproducible cell
and existing field tolerances, then acquire new coepoch states and create a
fresh seed under separate authorization. It is not implemented. Direct
body-centre Lambert data do not constitute M3 boundaries or commands.

Stop here for a candidate decision. There was no M3 integration, optimizer,
real TNW capture, E31.3 repeat or change to physical gates. More resolution
or a physical trial needs a separate scope. M3/task 3.9 remains open.

## Evidence and verification

- [Full M2 ledger](experiments/0428/grid.json), SHA-256
  `a7f57d0bd6d0c17a8b37ded9309f82e080133813e64603ed9d3d17ca6e88c50d`.
- [Screen report](experiments/0428/report.json), SHA-256
  `a3b463a53365cd71aed7f0511ae025c8cce3bc08e3b4488b614bec65d7034196`.
- [Independent audit](experiments/0428/audit.json), SHA-256
  `4d25ebb1503f4cb85a6f0638c09bc2c343e601243540e6b2ee8cb333cc361c50`.
  The cold standard-library audit recomputed the classic and expanded
  fronts, all 1,980 impulse/mass/geometry rows, reserves, shortlist and
  all six chart data sets. Absolute comparisons included 1 µs grid epochs,
  1 nm/s patched-conic impulses and cross-plane speeds, 1e-9 kg mass,
  1e-10° angles and 1e-8 s burn durations. These bounds check arithmetic
  on saved operands, not independent Lambert solutions or mission accuracy.
- 96 focused portable checks and 13 isolated native M2 tests passed.
  The additional full-project portable run was stopped after 6,052 passes
  and 14 skips; no full portable qualification is claimed. The full live
  suite and CI would run native M3 tests and were not invoked. Ruff, link/diff checks and strict OpenSpec
  validation cover this work.

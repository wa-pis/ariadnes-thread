# 0441 — Retain the single E39 Mars capture screen

- Date: 2026-12-22 (Europe/Samara)
- Decision status: accepted; preserve the outcome and stop.
- Measured revision: `bd3ccbba3419eb011ffefdedca96f051d7fdc451`.
- Scope: E39.3, `d0004-t0001`, fixed A-9 departure and original force model.
- Related: [ADR0440](0440-design-mars-capture-seed-search.md), [OpenSpec E39](../../openspec/changes/refine-physical-trajectory/tasks.md#e39--screen-finite-burn-mars-capture-seeds).

## Observations

[Resource preflight](experiments/0441/preflight.json) admitted exact inputs
without a spacecraft arc. [Process](experiments/0441/process.json) ran for
521.801976 s and binds 40 files.
The [offline audit](experiments/0441/audit.json) replayed the exact screen,
guard observations, common-epoch comparison and conditional confirmation.
The run attempted **35 arcs** and recorded **29
unique T2 reverse cases**, of which **23** passed the local screen.
Arc records by status: {'complete': 35}.
Centers: p06, p05; shortlist: p06-a2, p06.
Finalist: **p06-a2**; disposition: **confirmed-local-initializer**.

The pure retrograde E37-phase control had disposition `complete`
and eligibility `True`. The archived M2 Mars excess speed
was 5563.649726211 m/s. All shortlist coasts were compared
against the original ideal arc at TDB 996926992.230390548706 s in SSB/J2000.
[Comparative table](experiments/0441/screen.csv);
[energy](experiments/0441/energy_j_kg.svg) and
[radial speed](experiments/0441/radial_m_s.svg) by cutoff phase.

| Case (azimuth, elevation) | Phase (deg) | Screen | Radial (m/s) | Energy (MJ/kg) | M2 asymptote angle (deg) | Coast M2 position / velocity miss |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| control (-180°, 0°) | 115.147 | eligible | -4174.611 | 11.20476 | 114.765 | — |
| p06-a2 (-180°, -15°) | 180 | eligible | -1413.648 | 5.445593 | 6.6023 | 205847.2 km / 2275.699 m/s |
| p06 (-180°, 0°) | 180 | eligible | -1511.031 | 5.885905 | 13.2563 | 211778.8 km / 2325.97 m/s |

Finalist `p06-a2` ignition: 14511.680299 km radius, 11122.180299 km altitude, -1413.6484 m/s radial and 4098.0231 m/s total speed; 5.4455929 MJ/kg, eccentricity 4.41589051, angular momentum (3262375325.2054667, -5858384152.079275, 55414627218.194405) m²/s, plane angle to goal 19.24813°, mass 1407.541200460 kg. Point-mass incoming J2000 velocity asymptote (-1384.3635453218767, -2986.6125020200507, -234.2415807969589) m/s. Power-on and coast minimum sampled Mars guard margins 9962497.7 m and 11115490 m. Osculating periapsis 13432.61 km radius.

- T2 round trip: 0.000180705555 m / 9.29528508e-08 m/s / 4.54747351e-13 kg (pass).
- T3 round trip: 0.000237002938 m / 1.24336466e-07 m/s / 1.13686838e-12 kg (pass).
- T2/T3 reverse, cutoff and coast pairs: 2.15791864e-05 m / 1.01020148e-08 m/s / 9.09494702e-13 kg (pass); 5.70931608e-05 m / 3.13885857e-08 m/s / 1.59161573e-12 kg (pass); 0.00128500528 m / 1.43862075e-08 m/s / 9.09494702e-13 kg (pass).

No guard, TNW or runtime refusal reached the retained records.

## Interpretation

Use this command and phase as a local right-side initializer. A later design must align the continuous A-9 transfer to the measured entry and carry mass and epoch continuously; the M2 distance and velocity errors above remain direct evidence about the ideal comparison. Do not replace an actual trajectory state with the right-side state.

Sampled guard margins are observations, not a continuous clearance bound.
Same-model parity and local positive energy do not establish reachability
from A-9 or end-to-end physical validation. No new lunar arc, alternative
candidate, mass change, retiming or optimization was executed. M3/task
3.9 remains open.

## Verification

A separate saved-state calculation reproduced local energy, radial speed,
angular momentum, eccentricity and the incoming velocity ray, coast residuals, row identities, and
the selected registered finalist. Byte custody, links, diff and strict
OpenSpec were checked. This evidence-only update does not repeat E39.2
software qualification.

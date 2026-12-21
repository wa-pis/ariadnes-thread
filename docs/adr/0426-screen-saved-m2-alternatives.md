# 0426 — Screen saved M2 alternatives before another physical trial

Date: 2026-12-21 (Europe/Samara)
Decision status: accepted — user selected E33 and deferred further TNW diagnosis
Implementation: E33 completed and independently verified offline; awaiting physical trial choice
Scope / milestone: M3, E33; one saved-only inventory, comparison and recommendation
Base revision: `a8367a8de1a9c8baaa751c685ade861167b79095`, clean published dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-screen-saved-m2-candidates-before-a-physical-trial), [design](../../openspec/changes/refine-physical-trajectory/design.md#current--screen-saved-m2-alternatives), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e33--screen-saved-m2-alternatives)
Supersedes / Superseded by: none; defers activation of [ADR0425](0425-design-tnw-first-refusal-capture.md)

## Context and constraints

Can a retained M2 candidate trade some of the ideal energy advantage of
`d0001-t0035` for more favorable encounter geometry or shorter relative
burns? [ADR0119](0119-positive-ideal-m2-reference.md) retained two equal
search outputs on the original 2,000/500 kg scenario. Each stores the same
16-row time/propellant Pareto front. The 1,980 evaluated and solved entries,
zero failures and 256 mass-feasible entries are counters; the other 1,964
rows and their operands are unavailable. [ADR0129](0129-reference-coast-verification-passes.md)
adds no alternatives. The sole admitted input is the
[ADR0119 archive](experiments/0119-m2-reference.json), SHA-256
`3606bb0a2af29a693a4c5192d88dcffd96a20a81b2d84771e916fbcdda7af8c0`.
Use the recorded J2000 excess vectors, TDB epochs, ideal maneuvers and
archived scenario/GM/radius data. Do not recover missing rows from counters.

The 450 kg experiment remains separate: [ADR0422](0422-retain-e31-450-kg-result.md)
consumed E31.3 at a TNW refusal before sensitivity or a fit. The cause
and energy reachability under that variant are both unassessed. The new
screen keeps 500 kg dry mass, both orbit shapes and orientations, free
Mars arrival phase, model and all physical tolerances. No SPICE, M2 rerun,
physical integration, M3 optimization, real TNW capture or E31.3 repeat.

## Options considered

- Continue optimizing or diagnosing the same physical candidate. Defer:
  arithmetic evidence from another arc would not select a different geometry.
- Rerun the whole M2 grid or assume the saved front represents the whole grid.
  Reject here: reruns need data access and authority; omitted rows might fare
  better on encounter geometry.
- Take a second Pareto front over the exact retained rows. Selected: expose
  energy/geometry/burn trade-offs without arbitrary weights or new trajectories.

## Decision and rationale

For each retained row report timestamps and flight time; departure, arrival
and total ideal delta-v; both excess vectors; fuel and dry-mass margin
`final_mass - 500 kg`. For each burn, compute the unsigned angle from
the planet-relative excess direction to the fixed orbit plane in J2000.
Use the normal `(sin(i)sin(RAAN), -sin(i)cos(RAAN), cos(i))` and
`atan2(abs(v_inf dot n), norm(v_inf cross n))` in degrees. It is an
asymptote proxy, not a local burn-vector angle or required plane change.

Estimate the burn durations at fixed maximum thrust: sequential ideal
post-burn masses follow the rocket equation at archived Isp and g0;
burn duration is mass lost times exhaust speed divided by thrust. Divide
the durations by the lunar circular period and the full target Mars
ellipse period respectively, derived from archived radii/GM and orbit
semimajor axes. Keep both ratios visible and minimize the worse as a
single objective. The global Mars period is a coarse scale for a
periapsis burn. These estimates omit actual pointing, gravity losses
and propagation, and are not executable commands or bounds on them.

Build an unweighted minimization front on total ideal delta-v, departure
angle, arrival angle, and worst period ratio. The control participates in
dominance comparisons but is reported separately. Select each of the
four minima over other nondominated rows in that order, breaking ties by
total delta-v then ID and omitting duplicate picks. Fill to at most five
by maximizing the minimum distance to the control and prior picks;
distance is the larger of the two J2000 excess-direction separations,
with the same ties. Report UTC dates so actual departure group coverage
is visible; diversity is limited by the retained input.

Nominate only a selected alternative with at least the archived 50 kg
ideal reserve over dry mass and a strictly smaller arrival plane angle
than control, then smallest angle, departure angle, worst ratio, total
delta-v, ID in that order. If none, apply the same rule with the angles
swapped and departure improvement required. If neither improves, make
no nomination. Arrival is first to investigate a different braking
geometry, not because the E31.3 refusal was attributed to geometry.
Report every cost and geometry trade-off. The archive reserve is a
screening heuristic, never a new or relaxed physical gate.

## Consequences and revisit conditions

Retain all 16 metrics, the frontier, control, shortlist and independent
audit. The auditor must read the raw archive and report without importing
the producer, independently recompute physics proxies and compare Pareto
membership, diversity, and nomination. M2 neither models the final burns
nor proves that the screened candidate closes on the target orbit. Do not
advance any candidate into a new physical run. Stop after the comparison
for the user's choice. Automation remains paused.

## Evidence and verification

Record the frozen input digest, exact row counts, source hashes and
command/evidence digests; verify synthetic comparison rules, cold I/O and
refusal paths, independent archive audit, local links, diff and strict
OpenSpec. No project runtime change is planned.

### Audited comparison

The second Pareto front retains all 16 saved rows: none dominates another
on the four E33 objectives. The shortlist covers both retained departure
dates. The orbital periods used as scales are 1.963 h
(Moon) and 6.655 h (Mars). Full timestamps
and unrounded operands for all rows are in the [report](experiments/0426-e33-screen.json).

| Candidate (role) | UTC departure → arrival, 2031 | Flight (d) | Δv depart/arrive/total (km/s) | Plane angles depart/arrive (°) | Est. burn depart/arrive (min) | Burn/period depart/arrive (%) | Ideal mass above dry (kg) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `d0001-t0035` (control) | 01-09 → 10-27 | 291.4 | 1.729 / 1.854 / 3.583 | 53.92 / 15.85 | 47.7 / 34.1 | 40.5 / 8.5 | 388.0 |
| `d0001-t0034` (lowest total Δv) | 01-09 → 10-24 | 288.2 | 1.763 / 1.828 / 3.591 | 51.64 / 17.00 | 48.4 / 33.5 | 41.1 / 8.4 | 386.4 |
| `d0004-t0006` (lowest departure angle) | 02-03 → 08-21 | 199.1 | 1.640 / 2.455 / 4.095 | 0.46 / 18.19 | 45.7 / 43.3 | 38.8 / 10.8 | 290.8 |
| `d0004-t0000` (lowest arrival angle) | 02-03 → 08-02 | 180.0 | 1.558 / 3.263 / 4.820 | 14.58 / 11.57 | 43.7 / 54.0 | 37.1 / 13.5 | 170.9 |
| `d0004-t0001` (lowest worst burn ratio) | 02-03 → 08-06 | 183.2 | 1.550 / 3.094 / 4.644 | 11.86 / 12.41 | 43.6 / 52.2 | 37.0 / 13.1 | 198.2 |
| `d0001-t0029` (directional diversity) | 01-09 → 10-08 | 272.3 | 2.155 / 1.827 / 3.982 | 41.52 / 24.49 | 56.8 / 30.6 | 48.3 / 7.7 | 311.2 |

**Nominate `d0004-t0000` under the declared arrival-first rule.**
Compared with the control, its departure and arrival angles are smaller by
39.35° and
4.29°. The trade is
+1.237 km/s ideal delta-v,
+19.9 min of estimated arrival thrust,
and -217.1 kg ideal dry margin.
It retains 120.9 kg beyond the
archived 50 kg ideal reserve. `d0004-t0001` is a comparison point: its
arrival angle is +0.84°
from the nominee, with 176.1 m/s
less ideal delta-v and +27.3 kg
dry margin. The maximum-duration ratio is still roughly 37% of a lunar
orbit for both. The ranking justifies evaluating a different geometry,
not replacing a full dynamics test or concluding that TNW will pass.

`d0004-t0006` gives the closest departure plane direction at the expense
of worse arrival alignment than the control. `d0001-t0034` is the
low-energy comparison (only 7.8 m/s
above control) but improves only departure alignment. `d0001-t0029`
preserves directional diversity and has the largest departure burn
fraction on the shortlist. The archived set is too narrow to reject
other dates or claim a global choice.

The [independent audit](experiments/0426-e33-audit.json) reconstructed
the exact selection with independent rotated-basis geometry and Decimal60
sequential mass/period arithmetic. All 16 rows, five shortlisted IDs
and the nomination matched. For verification tolerances see the audit
receipt; these are agreement checks for offline proxy arithmetic only.

From the repository root in the pinned Conda environment, use fresh outputs:

```sh
python -I -S -B docs/adr/experiments/0426/screen.py --archive docs/adr/experiments/0119-m2-reference.json --report /tmp/e33-new-report.json
python -I -S -B docs/adr/experiments/0426/audit.py --archive docs/adr/experiments/0119-m2-reference.json --report /tmp/e33-new-report.json --receipt /tmp/e33-new-audit.json
python -B -m unittest discover -s docs/adr/experiments/0426 -p test_screen.py
```

[Screen](experiments/0426/screen.py) SHA-256 `74e63f9850ed8b7313989ebf7a403db9e3edb4461fe2e878ae0a8ab51cc656ab`;
[auditor](experiments/0426/audit.py) `8d3d2b9782e56d4859fe05f6a87ac2d305149fd8431ce59a563b2d63032bf365`;
report `81c103f9f0aac97d2a00a7050d7f7bc93502cf44e881affc1daf490b7c1ee223`; audit `843e4ce8534a621c2283382de6109b37b1ebc5b0c1c9edd13069edf29c202de1`.
Eight dedicated artificial tests and 42 existing related offline tests
passed (13 native tests deselected). Ruff, local links, immutable-input
and diff checks and strict OpenSpec passed. The project runtime and its
tests are unchanged; the full project lanes were not repeated.
No new physical integrations or SPICE queries. M3/task 3.9 remains
open; stop for the choice of a first physical investigation.

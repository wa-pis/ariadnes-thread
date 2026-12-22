# 0437 — Retain the first A-9 transfer to the Mars window

- Date: 2026-12-22 (Europe/Samara)
- Decision status: accepted; preserve the consumed experiment and stop.
- Verification: both endpoints measured; numerical gates pass; orbit target not met.
- Scope: E37.3, candidate `d0004-t0001`, A-9 and original arrival command.
- Measured revision: `2f26522ec072cf00b852a52b4eac3dcee10b87be`.
- Related: [ADR0436](0436-design-one-a9-transfer-to-mars.md), [ADR0435](0435-retain-lunar-departure-seed-campaign.md), [OpenSpec E37](../../openspec/changes/refine-physical-trajectory/tasks.md#e37--follow-a-9-to-mars).

## Observations

The [original process receipt](experiments/0437/process.json) hashes 24
worker files. The worker's process disposition is `returned`. Its
wall time was 205.132 s. Frozen resources,
spacecraft, commands, phase policy and tolerances are from ADR0436.

[Exact admitted inputs](experiments/0437/inputs.json) include the saved E36 prefix, forces and M2 references.

[Independent offline audit](experiments/0437/audit.json) covers 2 profile(s) and 8 native arc attempts. The shared scoring phase is 2.00969734157 rad. It did not feed back into thrust.

| Profile | Outcome | Exact own E36 prefix | Sampled Mars minimum (km) | Mars at planned ignition (km / km/s) | Terminal target (km / m/s) |
| --- | --- | --- | ---: | ---: | ---: |
| T2 | complete | True | 17103174.595704 | 17103174.595704 / 3.192627 | 17090114.310780 / 5258.823397 |
| T3 | complete | True | 17103174.594513 | 17103174.594513 / 3.192627 | 17090114.309588 / 5258.823397 |

The minima refer to saved coast samples, with partial termination samples separately identified. No continuous minimum is asserted.

- T2 sampled minimum: TDB 997013392.230390549 s, relative speed 3192.63 m/s, radial speed -2824.06 m/s, specific energy 5.09393e+06 J/kg.
- T2 arrival-ignition: Mars-relative radial speed -2824.06 m/s, specific energy 5.09393e+06 J/kg, plane angle 1.9343256 rad, mass 1407.541200 kg. Same-epoch M2 differences 1.708822e+10 m and 2430.67 m/s.
- T2 arrival-cutoff: Mars-relative radial speed -3995.41 m/s, specific energy 1.70539e+07 J/kg, plane angle 1.685551 rad, mass 698.219697 kg. Same-epoch M2 differences 1.709248e+10 m and 2339.95 m/s.
- T3 sampled minimum: TDB 997013392.230390549 s, relative speed 3192.63 m/s, radial speed -2824.06 m/s, specific energy 5.09393e+06 J/kg.
- T3 arrival-ignition: Mars-relative radial speed -2824.06 m/s, specific energy 5.09393e+06 J/kg, plane angle 1.9343256 rad, mass 1407.541200 kg. Same-epoch M2 differences 1.708822e+10 m and 2430.67 m/s.
- T3 arrival-cutoff: Mars-relative radial speed -3995.41 m/s, specific energy 1.70539e+07 J/kg, plane angle 1.685551 rad, mass 698.219697 kg. Same-epoch M2 differences 1.709248e+10 m and 2339.95 m/s.

Exact coepoch T2/T3 differences (10 m, 0.0001 m/s, 0.000001 kg):

- departure-ignition: 0 m, 0 m/s, 0 kg; passes.
- departure-cutoff: 4.8252528e-05 m, 5.6943752e-08 m/s, 6.3664629e-12 kg; passes.
- one-day: 0.0057031395 m, 6.8055338e-08 m/s, 6.3664629e-12 kg; passes.
- arrival-ignition: 1.4105083 m, 1.3796011e-07 m/s, 6.3664629e-12 kg; passes.
- arrival-cutoff: 1.4107694 m, 1.8703357e-07 m/s, 5.3432814e-12 kg; passes.

[Sample table](experiments/0437/samples.csv). Plots: [mars-distance](experiments/0437/mars-distance.svg), [mass](experiments/0437/mass.svg), [profile-mass_kg](experiments/0437/profile-mass_kg.svg), [profile-position_m](experiments/0437/profile-position_m.svg), [profile-speed_m_s](experiments/0437/profile-speed_m_s.svg), [relative-speed](experiments/0437/relative-speed.svg), [trajectory](experiments/0437/trajectory.svg).

## Interpretation

T2 was 17,103,175 km from Mars before the fixed arrival burn. That was the closest point on the saved preburn coast, and radial velocity was still -2.824 km/s. The run did not bracket a closest approach. The original Mars-relative command was applied, but speed rose from 3.193 to 5.841 km/s, the point-mass energy stayed positive, and the vehicle ended at 698.220 kg. The terminal orbit test failed in both profiles. The observed spatial miss is already large before ignition, so the next navigation decision should focus on reaching the Mars approach state before tuning the capture burn. The matched E36 prefix and common-boundary agreement do not bound model error.

## Decision and revisit conditions

Retain the archived observation and its first error if present. No repeat,
optimizer, alternate candidate or phase/mass change was admitted. The
endpoint comparison under the same force model measures numerical
agreement and terminal miss; it does not establish independent physical
accuracy, mission safety or M3/task 3.9 completion. Choose any later
navigation work against the measured approach and retained limits.

## Verification

The result update verifies preserved bytes, links, diff and strict OpenSpec.
This evidence-only update does not rerun the qualified software regressions.

# 0439 — Retain the single backward Mars approach check

- Date: 2026-12-22 (Europe/Samara)
- Decision status: accepted; preserve the consumed result and stop.
- Measured revision: `ee65129f5ddc7aa2c44c929da46dfe2ff6cdf46e`.
- Scope: E38.3, `d0004-t0001`, original A-9/E37 command and cutoff phase.
- Related: [ADR0438](0438-design-a9-mars-approach-targeting.md), [OpenSpec E38](../../openspec/changes/refine-physical-trajectory/tasks.md#e38--target-the-mars-approach-from-a-9).

## Observations

[Resource-only preflight](experiments/0439/preflight.json) admitted exact
inputs with zero native arc attempts. [Process](experiments/0439/process.json)
returned in 80.569733 s and hashes 15 files.
The [offline audit](experiments/0439/audit.json) authenticated the E37 left
states, unchanged forces and native boundaries and verified
4 native arc attempts. The original common cutoff
phase was 2.0096973415706563 rad and the shared cutoff mass was
698.219697385 kg.

The archived E37 command has Mars TNW tangential fraction
**+0.856008110** and tangential force **+856.008110 N**.
At the saved T2 ignition, the thrust-only specific power was
**+1941.623122 W/kg**. The command accelerates
along the Mars-relative velocity at ignition. This quantity is independent
of reversing the integration time in E38, and does not include work by
gravity or other forces.

| Profile | Backward burn | Forward check | Round-trip position / speed / mass |
| --- | --- | --- | --- |
| T2 | complete | complete | 9.68061641e-05 m / 6.36449924e-08 m/s / 2.35331754e-11 kg (pass) |
| T3 | complete | complete | 0.000449264624 m / 2.90125991e-07 m/s / 1.07775122e-10 kg (pass) |

The unchanged gates are 10 m, 0.0001 m/s and 0.000001 kg. T3 reverse
parity versus the frozen T2 target:
0.000171279482 m / 6.92925118e-08 m/s / 9.66338121e-11 kg (pass).
T3/T2 forward endpoint parity: 0.000381321878 m / 2.46610701e-07 m/s / 1.31308298e-10 kg (pass).

No guard, TNW or runtime refusal was recorded.

- T2 reverse target at 997013392.230390548706 TDB s: 4841.179109 km radius; 1451.679109 km altitude above the orbit reference; 1757.73897 m/s total, 1299.2014 m/s radial; -7301859.62 J/kg point-mass specific energy; angular momentum (2400734598.638321, -2105467289.605665, 4759796356.912766) m²/s; plane angle 0.43260973108281847 rad; osculating eccentricity 0.859327722, periapsis radius 412.550056 km, inclination 0.5909061355415157 rad; minimum sampled Mars guard clearance 1444989.11 m. Local screen: `not-incoming-positive-energy`. The actual E37 preburn miss is 1.70992867e+10 m / 4309.26146 m/s / 2.5920599e-11 kg (fail).
- T3 reverse target at 997013392.230390548706 TDB s: 4841.179109 km radius; 1451.679109 km altitude above the orbit reference; 1757.73897 m/s total, 1299.2014 m/s radial; -7301859.62 J/kg point-mass specific energy; angular momentum (2400734598.712453, -2105467289.848527, 4759796357.470709) m²/s; plane angle 0.43260973105016254 rad; osculating eccentricity 0.859327722, periapsis radius 412.550056 km, inclination 0.5909061355185603 rad; minimum sampled Mars guard clearance 1444989.11 m. Local screen: `not-incoming-positive-energy`. The actual E37 preburn miss is 1.70992867e+10 m / 4309.26146 m/s / 1.16187948e-10 kg (fail).

## Interpretation

Numerical round trip: **passed**. Guarded completion:
**complete for both profiles**. Local approach screening: **not-incoming-positive-energy**. Sampled margins are
observations at the checked epochs. They do not bound continuous clearance.
The point-mass specific energy classifies an osculating local state, not the
full arrival trajectory. The exact E37 command and phase were preserved.
There was no new lunar or interplanetary coast calculation, command fit,
optimizer, alternate candidate or phase/mass adjustment.

Do not use this command as an approach initializer for a fit. The next design, if selected, should screen a retrograde Mars arrival initializer and its plane and coast geometry before authorizing another physical check. This result rules out neither alternative directions nor the full arrival family.

## Verification

The separate offline review reproduced the retained geometry and thrust
sign, compared exact input and output digests and checked the OpenSpec
contract. This evidence update does not repeat the E38.2 qualification.
M3/task 3.9 remains open; no new run is queued.

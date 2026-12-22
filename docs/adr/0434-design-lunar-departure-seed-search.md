# 0434 — Test a finite-burn initializer for lunar departure

- Date: 2026-12-22 (Europe/Samara)
- Decision status: accepted; the user authorized one campaign.
- Verification: analytical screen and E36.2 software qualification complete; physical campaign pending.
- Scope: E36 in M3, same legacy candidate `d0004-t0001`. E34 and E35 retain their roadmap meanings.
- Reviewed revision: `fd386c9`.
- Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-screen-finite-burn-lunar-departure-seeds), [design](../../openspec/changes/refine-physical-trajectory/design.md#e36-lunar-departure-seed-search), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e36--screen-finite-burn-lunar-departure-seeds).
- Supersedes: none. [ADR0433](0433-retain-e33-lunar-departure-rejection.md) remains the immutable negative control.

## Context and options

Can the same vehicle and starting phase leave the Moon with an outward,
positive lunar point-mass energy state at one day, and does the most
promising command agree on the existing T2/T3 numerical gates?
Reusing the old projected excess direction is uninformative after its
collision refusal. Using either exact two-body impulsive branch would
cross the lunar guard. Freeing the phase or fitting the whole mission
would change the question. Use one fixed prograde control and its
small, predefined angular and duration neighborhood without fitting.

## Saved-data diagnosis

The [geometry receipt](experiments/0434-lunar-departure-geometry.json)
pins the SHA-256 of the [ADR0433 seed](experiments/0433/seed.json).
Subtract the named Moon's archived SSB six-state from the archived
ignition six-state, both SI/J2000, at their one identical TDB epoch.
The radius is 1,837,400 m and speed 1,633.504135 m/s. In the archived
moving TNW command, the along-track thrust fraction is −0.612899
and the initial outward radial fraction is −0.762976; its initial
specific thrust power is −500.586377 W/kg. The constant along-track
fraction stays negative wherever the commanded TNW frame is defined.
The zero-angle control yields +816.752067 W/kg initially and zero
radial component. This is the thrust contribution, not the total
lunar two-body energy change under perturbed dynamics.

Translate the signed future excess (2,190.871178 m/s) using the
[ADR0207 equations](0207-design-fixed-command-seed.md). In the
independent 90-digit calculation solve instead for signed angular
momentum j using h_hat = unit(r × v_inf), b = h_hat × unit(r) and
j² − |r|(v_inf · b)j − μ|r|(1 − unit(r) · unit(v_inf)) = 0.
Recover v = v_inf + (μ/j) h_hat × (unit(r) − unit(v_inf)).
Reconstruct the signed vector at infinity from energy and the
eccentricity vector in each calculation; compare full velocities
within 1e-6 m/s and minimum future radii within 1 mm as in ADR0207.

| Signed transverse speed | Radial speed (m/s) | Δv (m/s) | Future minimum altitude (km) |
| --- | ---: | ---: | ---: |
| Positive | −1,094.643 | 4,697.417 | −51.410 |
| Negative | −2,767.812 | 2,816.204 | −1,090.093 |

Both solutions point inward at ignition; both pass below the
1,737,400 m spherical guard before reaching the outgoing asymptote.
The largest binary64 signed excess residual is 1.21e-12 m/s. The
fixed-point, instantaneous impulse is therefore excluded for this
point-mass model and prescribed vector. This is not an exclusion of
finite thrust, other commands or the candidate. The archived refusal's
own raw guard operands do not exist; its radius cannot be reconstructed.

## Decision and execution

1. Reuse ADR0429 authenticated scenario, candidate, kernels, forces,
   endpoints, phase, spacecraft, actuator and numerical settings.
   Require bitwise ignition and original arrival boundary identities
   against ADR0433, plus identical force resource, geometric and
   coverage evidence (new executable/qualification hashes are
   expected). Keep original arrival direction/duration words as a
   reservation, with no Mars dispatch. T2/T3 use the registered
   fixed-origin engine and no state reset.
2. Run T2 first at zero angles for the archived departure duration
   2,614.5162388828353 s. Then run the other eight rows for that duration,
   and all nine for 3,200 s, in elevation-major order (−15°, 0°, +15°),
   with azimuth minor (−20°, 0°, +20°). Azimuth −20° adds an initial
   outward component. All directions retain at least 0.907673 of their
   thrust along-track. Admission freezes all 18 unique command words;
   no repeat of the center or the E33 negative control. Reserve the
   archived arrival burn of 3,130.230473155384 s; the ideal dry-mass
   margins are 198.219697 and 65.546968 kg respectively. Check the
   reserve again against actual cutoff mass and the fixed scheduled
   arrival span. Preserve ADR0429 burn mass and coast drift limits.
3. Per row, run only the lunar burn and its unreset coast to
   t0 + 86,400 TDB s, passing the same terminal state and mass through
   the existing fixed-origin/coepoch check. Suppress the coast after a
   refusal. Observe the actual existing guards, preserving their order,
   exact predicate and original failure. Record raw sampled SSB vehicle
   and Moon states, mass, epoch and first failure, including last
   admissible and first rejected observations where available. Label
   callback TDB words separately from exact native history keys; no
   interpolated refusal or invented state for an exception before a
   readable sample. Reconstruct altitude and radial velocity and the
   sample-based TNW thrust direction from the saved evidence; label it
   separately from callback-level TNW failure operands. Reuse ADR0432's
   native TNW witness on the new powered rows with the new bindings,
   or fail qualification. Label observed minima with coverage and plot
   energy and height against elapsed TDB seconds.
4. Freeze the M2 reference before dispatch: archived Moon at t0,
   geometric Sun at t0 and t*, M2 solar GM, and archived departure
   excess. Propagate (r_Moon − r_Sun, v_Moon − v_Sun + v_inf) analytically
   by the maintained Kepler sampler for 86,400 s; add back the Sun at
   t*. Independently cross-check the **relative** six-state with a
   separate two-body method to 1 mm and 1 µm/s, and audit the raw
   reference/frame construction offline. This is an ideal scoring arc,
   not a physical handoff or a new Lambert solution.
5. For each completed row report horizon radial speed, point-mass
   specific energy, physical mass, arrival reserve, M2 position and
   speed miss and D = hypot(||Δr||, 86400 ||Δv||) in metres. Rank using
   (D, ||Δr||, ||Δv||, row id); report half/double time-scale ranks too.
   Eligibility requires clean history/joins/custody and mass gates, plus
   strictly positive radial speed and lunar point-mass energy at t*.
   Only the top eligible T2 row may run once on T3 with identical words.
   Require the same gates and exact paired native epochs with differences
   ≤ 10 m, ≤ 1e-4 m/s and ≤ 1e-6 kg at ignition, cutoff and t*. No
   substitution of the runner-up after a T3 refusal. Preserve original
   Mars closure gates if later work is approved; this campaign cannot
   exercise them.

## Evidence, verification and stopping

Qualify the real isolated entry and offline audit on artificial fixtures,
including TNW signs, first refusal and precedence, no extra getter, exact
coepoch gaps, no state reset, count and order, mass, M2 reference parity,
selection and tampering. Qualify observation parity and first refusal
on controlled live fixtures, and complete frozen portable and live
regressions, Ruff and strict OpenSpec. Test saved-input preflight without
native work. Reuse the maintained native and research boundaries.

The new one-shot entry and separate cold auditor preserve counters and
original errors. At most 18 T2 cases, one T3 case and 38 total arcs;
the first 24 hours only. These are experimental counts, not time quotas.
A scientific guard refusal disqualifies that row; missing evidence,
unexpected runtime failure, or an audit mismatch blocks advancement
and is retained. Publish the command table, height/energy plots and
independently audited finalist or bounded negative result. Do not retry
E33.10, E31.3, this campaign or another candidate; do not start a
full transfer, phase search or optimizer. A passing finalist is an
initializer candidate only, not a Mars solution or flight clearance.

### E36.2 software verification

The first offline qualification was interrupted at 5,130 passes and
21 setup errors. The older cold fixtures require exactly their
historical top-level runtime inventory; the first E36 layout added
three names to that inventory. E36 now lives in a separate private
package. The original source-identity gate and receipts were not changed.

The [qualification receipt](experiments/0434-lunar-departure-qualification.json)
pins the frozen executable source and runtime inventory. Eleven focused
tests passed, including artificial powered/coast T2 and T3 observations,
an actual artificial native lunar guard refusal with only one arc
attempted, an independently replayed witness and rejection of an
unqualified cold entry and changed native epoch receipt. Full regression:
10,843 portable passes (42 skips), 520 live passes (0 skips). Ruff and strict OpenSpec passed.

A resource-only real preflight reproduced the archived ignition, target
and force resources bit for bit. At one day, the separate elliptic
f/g method and the maintained M2 sampler agreed to 0.000250 m and
5.69e-11 m/s in SSB/J2000, within the reference comparison tolerances.
There were zero spacecraft arc dispatches in that preflight. The receipt
contains the frozen reference operands; the one retained native entry
must prepare and verify them before dispatch.

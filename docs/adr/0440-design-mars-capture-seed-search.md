# 0440 — Screen finite-burn Mars capture seeds

- Date: 2026-12-22 (Europe/Samara)
- Decision status: accepted.
- Implementation: complete and qualified; retained E39.3 not dispatched during qualification.
- Scope: E39, M3/task 3.9, `d0004-t0001`.
- Base revision: `1d9b05411685bf07c9f75cc9996b6423cfd13d9c`.
- Related: [OpenSpec design](../../openspec/changes/refine-physical-trajectory/design.md#e39--screen-finite-burn-mars-capture-seeds), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-screen-finite-burn-mars-capture-seeds), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e39--screen-finite-burn-mars-capture-seeds), [ADR0439](0439-retain-backward-mars-approach-check.md), [ADR0435](0435-retain-lunar-departure-seed-campaign.md), [ADR0383](0383-allow-arrival-on-the-specified-mars-orbit.md).
- Supersedes: none. ADR0438 remains the matching design; the original anchor is excluded from a fit.

## Context and options

E38's short return agreed to less than 0.45 mm. Its unchanged prograde
command produced an outgoing, bound preburn state. The measured E37 left side
misses it by 17.10 million km and 4.31 km/s. The osculating periapsis of that
reverse target lies below the Mars guard, although the powered arc passed.
These are findings about one command, phase and trajectory. They do not
establish that the local command explains the entire spatial miss or that
the chosen transfer is infeasible.

- Retain the projection of the ideal asymptotic velocity into the local TNW
  command. It provides reproducible trial controls, but the measured lunar
  and Mars trials show it does not ensure the required work sign or an
  admissible finite-burn branch.
- Fit all controls directly from the unsuccessful E38 anchor. It would
  entangle finding a capture geometry with closing the transfer seam.
- Screen a small set of finite-burn capture commands independently of the
  lunar coast. Selected. Reuse E38's audited signed-time burn and E36's
  screen-then-confirm structure.

## Decision and rationale

M2 supplies the ideal transfer window, velocities and energy reference.
M3 supplies physical departure and capture initializers under its own
finite-thrust, mass and guard checks. An ideal asymptote is a comparison
vector, not a local thrust law. Keep the same candidate, A-9 departure and
lunar phase, 2,000/500 kg vehicle, 1,000 N and 450 s engine, force model,
kernel order, integration profiles, guards, exact epochs and target orbit
shape, orientation and prograde sense. The cutoff phase remains free on
that orbit per ADR0383. Freeze the original duration word (about
3,130.230473 s) and use the exact represented span for mass flow. All cases
use E38's stored T2 ignition mass and derived cutoff mass; no variation of
mass, burn duration or epochs is part of this screen. Use SI, geometric
SSB/J2000, TDB seconds since J2000.

1. Authenticate E38.3's frozen context, evidence, and E37/A-9 ancestry.
   Run T2 reverse with canonical angles (-180°, 0°) at the E37 phase.
   Then run pure retrograde at 0°, 30°, ..., 330° cutoff true anomaly in
   that order. Form the cutoff state at the same epoch for each phase.
2. Select two completed grid phase rows. Order locally eligible rows
   first by incoming asymptote angle to the archived M2 arrival velocity,
   then absolute excess-speed difference, then grid index. If fewer than
   two are locally eligible, fill with completed rows ordered by the
   number of failed radial/energy/eccentricity predicates, then by
   nonnegative radial speed, energy shortfall, then grid index. These
   rows only admit angle probes. Guard/TNW and evaluator failures cannot
   be selected as phase centers. On each selected grid phase, in elevation
   order (-15°, 0°, +15°) and azimuth order (+160°, -180°, -160°), try the
   unique pairs; the central row is reused. Identity is the exact
   (phase, azimuth, elevation) words, so the complete screen can reach
   29 distinct T2 reverses, including the E37-phase control.
3. For each completed reverse, derive Mars-radius, reference altitude,
   total and radial speed, point-mass specific energy, angular momentum,
   eccentricity, plane angle, osculating periapsis and ignition mass.
   Admit a local candidate only for strict `u_T < 0`, `r_dot < 0`,
   `epsilon > 0`, `e > 1`, a defined angular momentum plane, and the
   original mass and powered guard checks. Compute the incoming **velocity**
   asymptote from the negative limiting true anomaly (see
   [JPL, §7.2.10](https://spsweb.fltops.jpl.nasa.gov/portaldataops/mpg/MPG_Docs/MPG%20Book/Release/Chapter7-OrbitalMechanics.pdf#page=22));
   do not compare the opposite ray. Report a hypothetical below-guard
   osculating periapsis separately; the actual guarded powered samples
   decide this arc's physical refusal.
4. Take up to two eligible T2 rows by asymptote angle, speed difference,
   then dispatch order. From each exact reverse ignition state carry
   mass unchanged for 86,400 s backward with the original no-thrust
   dynamics. At the common epoch `tI - 86400 s`, compare Cartesian
   position and velocity separately with the admitted M2 ideal
   heliocentric arc translated by the geometric Sun state, with
   independent analytic and direct-ephemeris parity. Report the approach
   plane, asymptote mismatch, energy and minimum sampled margin. The
   M2 arrival excess **vector** comes from the authenticated candidate
   and is a directional reference rather than the coepoch velocity.
   Guard/TNW refusals retain the first operands and exclude that row.
   Order completed coasts by position miss, velocity miss, local
   asymptote angle, then dispatch order. No weighted aggregate and no
   invented M2 acceptance threshold.
5. Freeze the first coasting finalist. Perform one T2 forward burn
   from its audited reverse-ignition state. An offline gate must verify
   the complete order and T2 result before one T3 reverse is allowed.
   Require local eligibility for T3 and exact coepochs and separate
   10 m / 0.0001 m/s / 0.000001 kg parity. Only then run one T3 forward
   from the frozen T2 target and one T3 backward coast from its own
   audited ignition state. The T2/T3 round trips and forward-cutoff
   parity use E38's unchanged gates; apply those same gates at the
   common coast epoch for confirmation. No replay of the screen
   reverse for the T2 finalist. No fallback finalist or retry on a
   failed confirmation.

Backward stepping changes the sign of the time step only. T2/T3 each
start a leg with a fresh force body system. All guards, exact receipts,
native guidance and first-refusal observations are kept. Native guard
and TNW evidence are row-local; an infrastructure, audit or custody
failure blocks further scientific dispatch. The maximum campaign shape
is 29 T2 reverse burns, two T2 backward coasts, one T2 forward burn,
and three conditional T3 arcs (35 native attempts in total). Preserve
every reached row, its digest, exact scope and cause for a missing
confirmation. Do not retry a consumed retained campaign.

## Consequences and revisit conditions

This is a local initializer for an incoming approach and a same-epoch
ranking against an ideal reference. It does not show reachability from
A-9, physical validation of the full force model, continuous clearance,
capture in a lunar-to-Mars replay, or M3 closure. Stop after the result
and independent audit. A positive result is a starting point for the
separate ADR0438 matching design; a negative result rules out only this
campaign. Do not start a fit, new lunar propagation, new candidate, mass
change or retiming.

## Evidence and verification

E39.1 checks saved facts, links, diff and strict OpenSpec; no native arc.
E39.2 qualifies unique plan ordering, analytic asymptote/score and epoch
oracles, original refusal conditions, handoff and conditional confirmation,
tampered evidence, cold execution and controlled native backward coasting.
Run focused and full pinned offline/live suites, Ruff and strict OpenSpec
before E39.3. Independently audit the one retained campaign, including
counts, digests, raw guards, coepochs, selection and final parity, and
publish a table and plots. Archive any negative outcome without translating
it into an affirmative finding.

### E39.2 qualification

The saved-only entry admitted the exact E38 inputs and command centers and
refused unqualified dispatch. Manufactured checks verified ordered
deduplication, the incoming velocity ray, the independent common-epoch M2
replay, the single-finalist/T3 sequence and refusal of altered cold gate
evidence. Both controlled native profiles ran the full E38 span and an
86,400-second backward coast with exact mass and native epochs. The
manufactured coasts agreed with their analytic position and velocity
invariants to below 0.0002 m and 0.000000004 m/s.

Complete frozen regression: 10,862 portable passes (42 skips) and 524 live passes (0 skips). Fifteen focused E39/E38 checks,
the historical compatibility regression, Ruff and strict OpenSpec passed. [Qualification](experiments/0440-mars-capture-qualification.json)
pins the executable/runtime inventory and saved E38 inputs. No retained
E39.3 arcs were attempted during qualification. The first portable attempt
exposed a native import in the manufactured test fixture. It was replaced
with an analytic circular state before the complete frozen rerun; the
qualification records the failed lane and its log digest. The next
portable attempt exposed a collision with the strict historical flat
runtime inventory. The E39 entry is now a subpackage: its recursive
qualification pins all E39 files and the historical inventory remains
unchanged. No real E39.3 arc was dispatched in either failed qualification.

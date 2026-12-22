# 0438 — Target the Mars approach from A-9

- Date: 2026-12-22 (Europe/Samara)
- Decision status: accepted.
- Implementation: isolated E38 entry and audit. Full qualification and the retained result are recorded separately.
- Scope: E38, `d0004-t0001`, M3; task 3.9 remains open.
- Base revision: `8e85f52af5c4a2185efd6e84e830a35a3fcb5f13`.
- Related: [OpenSpec design](../../openspec/changes/refine-physical-trajectory/design.md#e38--target-the-mars-approach-from-a-9), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-target-the-mars-approach-from-a-9), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e38--target-the-mars-approach-from-a-9), [ADR0383](0383-allow-arrival-on-the-specified-mars-orbit.md), [ADR0437](0437-retain-first-a9-transfer-to-mars.md).
- Supersedes: none. E36/E37 and the original fixed-point results remain immutable.

## Context and options

[ADR0437](0437-retain-first-a9-transfer-to-mars.md) measured both E37
endpoints. The scheduled arrival burn started about 17.10 million km from
Mars, at 3.193 km/s relative speed, and ended without capture. The retained
preburn sampled minimum was at ignition with negative radial velocity;
it did not bracket closest approach. T2/T3 differed by only 1.41 m at
cutoff; that agreement cannot explain the miss or validate the force model.

- **Target the ideal M2 coast or minimize planet-center distance.** Neither
  specifies the velocity, plane, epoch and mass needed for the finite burn.
- **Directly fit the final orbit from the far E37 endpoint.** It remains the
  final verification, but the wrong starting geometry and any arrival
  guidance refusal can obscure which half of the transfer fails.
- **Match a forward approach to a finite-burn entry state.** Selected. It
  exposes the six-component approach error before testing capture as a
  whole. A [NASA two-point shooting description](https://ntrs.nasa.gov/api/citations/20190028884/downloads/20190028884.pdf)
  provides the method precedent; its mission model and controls do not apply here.

## Decision and rationale

Freeze the original lunar parking state and ignition epoch, Mars cutoff
TDB epoch, goal orbit shape, orientation and prograde sense, and the original
2,000/500 kg vehicle, engine, force model, kernel/frame conventions, TNW law,
safety checks and T2/T3 settings. Keep the two existing positive-duration
burns. Use the exact A-9/E33 command pair and the single E37 scoring phase as
an anchor only. E37 chose that phase at a far endpoint; it is not evidence
of a favorable capture geometry, and it does not steer the spacecraft. The archived T2/T3
preburn states are the measured left sides for this unchanged anchor; do not
replay the coast or substitute the M2 position. Use the authenticated E37
[inputs](experiments/0437/inputs.json), [process](experiments/0437/process.json),
[audit](experiments/0437/audit.json), and original per-profile coast records.
Verify the worker digests, E36/E33 ancestry, profiles, epochs, state and mass
words before treating an archived state as the left side.

For one admissible trial with departure control `uD`, arrival control `uA`,
and common cutoff true anomaly `phi`, derive `tI = tF - duration(uA)`. Use the
actual left-side preburn state `(rL,vL,mL)` carried forward from the lunar
start, at that exact epoch. The right side starts at the same orbit-family
state `T(phi)` at `tF` (ADR0383, original named Mars ephemeris and target
conversion). Use `mF = mL - q*(tF-tI)` with the existing mass flow `q` and
native span convention. Preserve the existing analytic duration/propellant
admission and strict above-dry guards independently of this relation.

Integrate the right side backward on `[tI,tF]` with the same time-dependent
forces, instantaneous Mars-relative TNW steering and mass derivative as the
forward burn: step time backward, without negating velocity, thrust or the
physical derivative. Mass increases when moving backward because `dm/dt` is
negative in forward time. Stop on the first invalid guard or TNW evaluation;
retain the original witness, never clip the state or use a point-mass fallback.
Use exact native epoch receipts, common SI/SSB/J2000 with TDB seconds since
J2000, and a check of the Mars-relative operands on the same state and epoch.

The right-side result `(rR,vR,mR)` is a diagnostic **preburn target**, not a
new initial condition for the physical transfer. The signed difference is
`(rL-rR, vL-vR)`; save each Cartesian component and report separate norm and
mass checks at the same epoch. Match gates use the existing numerical limits:
`10 m`, `0.0001 m/s`, `0.000001 kg`. A closer position cannot substitute for a
velocity pass. A reverse burn is eligible as an anchor only after an
independent forward round trip from its target back to the same `T(phi),mF`
passes these same numerical limits and physical guards. This short round trip
checks the same model and evaluator in both directions. The transferred
spacecraft is represented by the unchanged E37 left side.

For the first later saved-anchor check, execute T2 reverse and forward once
only after a separate run instruction. Derive and freeze `mF` from the saved
T2 ignition mass and use the exact same cutoff state and mass for T3 reverse.
If T2 is audited, allow one T3 reverse with the same controls and phase; its
target must agree with the frozen T2 target before T3 returns forward from
that T2 target. Retain both profiles’ reverse and forward states and the first
refusal in traversal order. Use the original E37 left side for each profile;
no new lunar or interplanetary propagation. The left-to-right miss is an
output, not a gate on constructing the target. An invalid target or round
trip stops this attempt without changing phases, angles or the model as a
fallback. It does not show the entire arrival family unreachable.

For this anchor, independently recover the tangential TNW coefficient
`u_T = cos(azimuth) cos(elevation)` and the signed thrust-only specific
power `(F/m) u_T |v_Mars|` at the saved E37 ignition state. The original
command's positive coefficient means that thrust adds kinetic energy in the
Mars-relative frame at ignition; it does not imply the complete force model
has positive energy change throughout the burn. Keep that command even if
it does not produce a usable approach.

For an obtained preburn target, retain Mars-relative radius, altitude above
the pinned orbit reference radius, radial and total speed, geopotential
approximated by the Mars point mass for specific energy, angular momentum
vector and plane angle, and minimum sampled margin above the Mars collision
guard. Report the numerical round trip and guard outcomes separately from
the local screen of negative radial speed, positive point-mass energy and a
defined orbital plane. A screen pass is only a local observation; it does not
show the spacecraft can get there from A-9. A refusal or unsuitable geometry
shall be retained with no replacement command; consider a separately designed
retrograde initializer before any fit.

## Consequences and revisit conditions

After a verified anchor, the eventual fit starts from the A-9 departure and
original E33 arrival controls. At fixed lunar ignition and Mars cutoff,
allow only the existing six physical controls (two TNW angles and duration
per burn, using the existing admissibility and coupled propellant chart) and
one common cutoff phase. Varying arrival duration varies `tI`; recompute both
branches at that epoch, never compare to an archived state at another time.
A fixed preburn six-state plus three departure controls alone is generally
an overconstrained aim. The right-side family supplies the remaining control
options without an additional burn. A-9 is the initializer, so an adjusted
command need not reproduce the archived E36 state; every new propagation has
to carry its own physical state and mass continuously. This does not change
the fixed A-9 replay rule in E37.

Use the existing bounded trust-region least-squares approach for one local
fit, with the six seam components scaled by the stated position and velocity
limits and the phase kept in its existing continuous chart. Require validated
signed response above numerical variability before relying on a derivative.
Do not treat the weighted objective, lower cost, or optimizer success as seam
closure. Six residuals and seven parameters establish neither local rank nor
reachability. Define exact recipe, perturbation order, admissible seed/chart
checks and retained result selection in OpenSpec before future authorization.
On an unsafe branch, unusable response or nonclosure retain the first blocked
stage; no automatic continuation, wider search, retiming or extra maneuver.

Only an unreset lunar-to-Mars forward replay can check the returned command.
Use one frozen command pair and one frozen phase for T2 and confirmation T3.
Check both actual preburn states against the frozen T2 entry target, then
require separate terminal position `<= 1000 m` and speed `<= 0.01 m/s`
against the same cutoff target. Require existing epoch, state/mass joins,
coast mass, guard/TNW, profile agreement and resource/provenance checks at
all relevant boundaries. Retain the original fixed-point score separately.
Neither an anchor, a matched seam, nor same-model agreement closes M3 by itself.

## Evidence and verification

The design change read the retained record and updated OpenSpec, ADR and status
only. No live ephemeris query, inverse or forward integration, sensitivity
probe, optimizer or test execution. Check facts, links, staged diff and
strict OpenSpec; do not restart automation. Future qualification uses a
manufactured feasible model with an independent inverse/forward oracle,
known off-target initial states, wrong epoch/frame/phase, wrong mass-flow
sign, guard/TNW refusals, evidence tampering and conditional T3 coverage.
The real adapter must demonstrate the same force/burn/mass semantics on a
controlled live case and pass the project verification gate before any
separately authorized real anchor or fit. If reverse propagation cannot
preserve those semantics, stop and decide a forward inversion design separately.

### E38.2 qualification

The isolated entry revalidated exact E37 ancestry, cutoff phase/state,
kinematic conventions and mass on stored data, and refused unqualified
native dispatch. Independently computed from the E37 T2 ignition, the old
command has a tangential coefficient of approximately +0.856008 and
thrust-only specific power +1,941.623 W/kg. The latter is relative to Mars.

At both exact E38 epochs in a manufactured native environment (3,130.230 s
span), both pinned profiles carry mass in the right direction and recover
an independent constant-Isp, velocity-aligned thrust solution to less than
0.0001 m, 0.00000001 m/s and 0.00000001 kg. Changing the epoch, frame or
mass-flow sign fails audit. The original Mars guard refusal and TNW
first refusal both reproduce. T3 forward eligibility requires the frozen
T2 target and the unchanged component gates. The synthetic sources are
not a physical check of the actual transfer.

Complete frozen regression: 10,854 portable passes (42 skips) and 524 live passes (0 skips). Seven focused tests, Ruff and strict
OpenSpec passed. [Qualification](experiments/0438-e38-approach-qualification.json)
identifies the exact executable inventory, named environment and saved E37
pins. No retained E38 trajectory was evaluated during qualification.

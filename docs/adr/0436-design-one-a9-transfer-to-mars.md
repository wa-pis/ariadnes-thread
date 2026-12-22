# 0436 — Follow the confirmed A-9 departure to Mars

- Date: 2026-12-22 (Europe/Samara)
- Decision status: accepted; the user selected one fixed-command campaign.
- Verification: software and resource preflight qualified; physical campaign pending.
- Scope: E37, candidate `d0004-t0001`; M3/task 3.9 remains open.
- Base revision: `384fef9a8b4e829786ecf9897d6b96a33e732d68`.
- Related: [OpenSpec tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e37--follow-a-9-to-mars), [ADR0435](0435-retain-lunar-departure-seed-campaign.md), [ADR0429](0429-design-first-e33-physical-trial.md).

## Context and options

A-9 dominates all 17 other tested controls in both one-day M2 residuals.
This fixed grid does not locate a local optimum. The remaining one-day
miss is not a prediction of error at Mars. Prefer measuring the full
frozen trajectory before expanding the one-day grid or fitting a control.
An uninterrupted native coast would require an interior interpolation
contract to compare the E36 epoch. Use an exact checkpoint with state carry
instead, accepting a new integration step sequence after it.

## Decision and rationale

Authenticate the original E33 seed, archived model and candidate; pin the
original [E36 process](experiments/0435/process.json), [inputs](experiments/0435/inputs.json),
[audit](experiments/0435/audit.json), and both A-9 rows. Verify their hashes,
profile identities, controls, boundary records and confirmation without
re-running E36. Use the six numerical words in those rows: A-9 departure
and unchanged E33 arrival. Retain the 2,000/500 kg spacecraft, ignition
phase, fixed target orbit family, 1,000 N and 450 s engine, original
kernels, force settings, T2/T3 tolerances and numerical gates.

One trace per profile is continuous in the physical SSB/J2000 position,
velocity and mass. Divide it into four native integrations solely at
burn cutoffs/ignitions and the E36 checkpoint:

| Boundary | Exact scheduled TDB seconds since J2000 (display decimal) |
| --- | ---: |
| Departure ignition | 981189613.3699546 |
| Departure cutoff | 981192227.8861935 |
| One day | 981276013.3699546 |
| Planned arrival ignition | 997013392.2303905 |
| Planned arrival cutoff | 997016522.4608637 |

The first two arcs use the respective E36 profile, stationary-origin
rules and stop epochs. Require matching native epoch receipts and exact
SSB position/velocity/mass words at ignition, cutoff and one day against
the authenticated same-profile E36 result before continuing. This is a
same-profile replay check, separate from the unchanged T2/T3 10 m,
0.0001 m/s and 0.000001 kg agreement gates; apply those at all five shared
boundaries. Start the remaining coast with the exact returned day state
and mass, using a fresh stationary origin at that position, zero local
position and no physical reset, retiming or impulse.

At arrival ignition preserve the preburn state and report the sampled
approach before admitting the fixed arrival command. That command runs
only if the coast completed, the existing state/mass guard permits entry,
and the checked available propellant leaves positive reserve for its exact
span. Binding and Mars-relative TNW checks remain on the actual callback.
No extra distance cut-off is used: a burn far from the target is a fixed
command observation, not an actual capture. No state is placed on a target
orbit. Preserve the first rejected guard sample, original exception and
armed first TNW witness where present. Never continue a refused profile.

T2 runs once first. Only if its four arcs and audit pass and the existing
algebraic phase initializer returns a verified phase, freeze one phase and
target for both profiles and run T3 once. Phase is a scoring operand only;
it cannot alter thrust. A large miss alone does not skip T3. Separate
artifact integrity, completion, numerical agreement and terminal closure
(1,000 m, 0.01 m/s to the same target). There are at most eight native
dispatches. No elapsed-time quota, retention overwrite or automatic retry.

## Diagnostics and evidence

For the accepted native coast history up to planned ignition, retain
coeval spacecraft and Mars operands. Compute sampled minimum distance to
center (earliest saved epoch on ties), epoch, Mars-relative state, speed,
radial speed, point-mass specific energy and plane-normal angle to the goal
when angular momentum is nonzero. Report the same quantities at ignition
and cutoff when reached. If a coast refuses, report only covered samples
and the first physical witness; a sampled minimum is not a continuous
minimum. The preburn position/velocity differences are against the ideal
M2 heliocentric arc at the same epoch in SSB, with a second two-body formula
for parity. The true terminal error is scored only after the actual burn.
The ideal state is a diagnostic anchor, never an input to native flight.

Retain raw receipt/hash-bound histories, exact local plus restored
boundary words, mass, guard and capture evidence, and separate offline
review. Publish trajectory projection, Mars distance, relative speed,
mass and exact common-boundary profile differences (no profile
interpolation required). Check all joins, phase, settings, body/frame,
archive ancestry and computed metrics before reporting. Preserve partial
results and never label missing segments as complete. No new optimizer,
corrective manoeuvre, candidate, lunar phase, dry mass or physics change.

## Verification and revisit

Before native dispatch, exercise the actual cold invocation and separate
auditor on synthetic inputs, including full path, mismatch at one day,
coast and burn refusals, incorrect phase admission and corrupt telemetry.
Verify resource-only retained preflight with pinned Conda/SPICE, bounded
artificial live guards/capture as needed, frozen complete offline/live
regressions, Ruff, strict OpenSpec and a clean pushed source receipt.
Record each verified stage. Stop at an audited result or the first
substantive obstruction. Use measured arrival geometry to choose a later
navigation method; do not infer flight safety or close M3/task 3.9 here.

### E37.2 software qualification

The isolated saved-input path verified both A-9 rows and exact E33 ancestry.
Four-arc controlled native checks succeeded on T2/T3 and refused an altered
one-day checkpoint before the third arc. The first toy arrival test failed
because its synthetic force fixture had omitted Mars and the native body
getter therefore had no current state. The corrected synthetic fixture
includes both force bodies; production forces and guidance were unchanged.

The first full portable attempt was interrupted after 5,606 passes and
14 skips. Its 11 failures and 191 errors followed exhaustion of writable
scratch space; the original logs and their digests were preserved. No
retained scientific arc was attempted. With storage available again the
unchanged code was checked in a fresh test directory.

The complete frozen regression passed: 10,849 portable passes (42 skips) and 522 live passes (0 skips). The related
focused group passed 14 portable and 2 live checks; Ruff and strict
OpenSpec passed. [Qualification](experiments/0436-a9-transfer-qualification.json)
pins the tested source/runtime and original E36 inputs. Resource-only real
preflight covered the original full force interval and both analytic M2
Mars epochs. Independent f/g parity across those epochs reached maximum
position 0.000487659 m and speed 5.38525e-11 m/s; there were
zero retained spacecraft arc dispatches in qualification.

A separate interruption stopped the first live lane before its final report. Its partial log is preserved and identified in the receipt. The completed portable lane was reused byte for byte; only the live lane was repeated against the same frozen source/runtime inventory. No retained arc had started.

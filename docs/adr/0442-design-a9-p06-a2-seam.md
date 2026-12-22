# 0442 — Measure and test the A-9 / p06-a2 seam response

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted; E40.1 saved baseline verified, E40.2 qualified; E40.3 consumed ([result](0443-retain-a9-p06-a2-seam.md)).
- Scope: candidate `d0004-t0001`, M3/task 3.9, one sensitivity and first-correction campaign.
- Base: `a8690fb825e22cfa26fd6409890f69285c12b4ab`.
- Related: [ADR0438](0438-design-a9-mars-approach-targeting.md) and [ADR0441](0441-retain-mars-capture-screen.md), [E40 tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e40--measure-the-a-9--p06-a2-seam-response).

## Observed baseline

[Saved seam](experiments/0442-seam-baseline.json) binds the E37 and E39
archives and the exact native T2/T3 arc bytes. At identical TDB
`0x1.db69bc81d7d70p+29` (997013392.2303905 s since J2000), exact
Mars and other named body positions agree between the two histories.
States are geometric SI, SSB/J2000. For T2, forward minus reverse is:

| Block | X | Y | Z | Euclidean norm |
| --- | ---: | ---: | ---: | ---: |
| Position (m) | +12053063543.001677 | +8791918044.482758 | +8369546992.455963 | 17106240981.91845 |
| Velocity (m/s) | −695.1535930194259 | +1343.4713993887972 | −68.85051352608696 | 1514.2306006934073 |

Mass difference is −1.630269252927974e−10 kg. T3 independently gives
17106240980.726458 m and 1514.2306006087435 m/s. The computed mass
residual passes the existing 1e−6 kg gate; spatial and velocity residuals
do not pass the 10 m and 1e−4 m/s seam gates. Subtraction and norms
were cross-checked from the stored words with 100-digit decimal
arithmetic. This is the physical E37/E39 ignition difference, not
E39's one-day comparison to ideal M2. No native arc was executed.

## Decision

Use the audited A-9 and p06-a2 controls as an anchor, rather than treating
the local capture seed as the trajectory's actual state or trying additional
arrival seeds. Run a fresh local two-sided response measurement before any
iterative transfer fit. Use the same initial lunar state and phase, start
and Mars cutoff epochs, target orbit family, 2000/500 kg spacecraft,
1000 N / 450 s engine, force resources, TNW law, guards and T2/T3
profiles from ADR0438. The only variables are the two angles and duration
of each burn, plus Mars cutoff true anomaly. The exact starting words in
the saved baseline correspond to (+20°, +15°, 2614.516239 s,
−180°, −15°, 3130.230473 s, 180°).

For each evaluated trial, carry the physical lunar departure and coast
state to `tI = tF - tauA` using the existing one-day split and no state
reset. Derive `mF = mL - q * (tF - tI)` from the measured post-departure
mass, and integrate the Mars arc backward from the selected orbit state
and that cutoff mass to the same exact `tI`. Thus departure duration
changes both sides' masses; arrival duration moves both integration
endpoints at the seam. Use the existing coupled admissible propellant
domain and check represented burn spans, native state joins, and strictly
positive reserve independently; neither the coordinate chart nor a
successful solver can waive them. Wrap azimuth and phase only for the
physical evaluator. Keep a continuous local offset through the −π azimuth
seam and π phase; never divide a stencil by a wrapped difference.

### One campaign

1. Reproduce the baseline once in T2, within the original separate numerical
   gates per side versus E40.1. Use unwrapped local physical coordinates
   with scale vector `D=(1 deg,1 deg,10 s,1 deg,1 deg,10 s,1 deg)`.
   Set row scales to 10 m and 1e−4 m/s as in ADR0438. These scales do
   not change any science gate.
2. Use central stencils with normalized half-widths 1/4 and 1/8, in
   coordinate order and positive then negative at each width (28 trials).
   Freeze all coordinates except the probed axis. Reject inadmissible
   chart points, epoch collapse or physical refusal; preserve them, never
   clip or substitute a one-sided derivative. Stop before proposing a step
   if a column cannot be measured. Audit all signed columns and separately
   report position and velocity response by variable, including the two
   A-9 angles. Report margins and active control/fuel constraints. Reuse
   a branch only across identical physical controls, epoch, input words
   and profile, with a receipt that binds the reuse.
3. For each three-component block use the maximum of the weighted summed
   E37/E39 T2/T3 per-side spreads, the measured weighted baseline repeat
   difference, and a binary64 rounding floor. Report this empirical
   residual noise scale `n` separately from closure. Use the larger block
   scale for an empirical SVD floor:
   `eta = ||Jfine - Jcoarse||_2 + sqrt(7)*sqrt(2)*max(n)/(1/8)`.
   Report both Jacobians, singular values, effective rank (strictly above
   `eta`), and condition number on the resolved spectrum. Require rank
   six; require consistent signs for components resolved above the
   corresponding scaled stencil noise in both widths, and require a
   resolved response in each residual block. This is a local empirical
   screen, not an enclosure of numerical or physical uncertainty.
4. Only after independent audit of that response, solve the affine model
   once with bounded SciPy TRF, normalized offsets in `[-1,1]^7`,
   exact analytic constant Jacobian, and no integration inside the solver.
   Report active bounds. Require both predicted block norms to decrease
   by more than five empirical noise units and the competing coarse
   model to predict the same sign of improvement. Refuse an inadmissible
   proposal. Otherwise allow **one** T2 physical proposal at the exact
   selected commands, then independently compare predicted and observed
   changes by block. Confirm the step only when both actual reductions
   exceed five noise units and at least 25% of the respective fine
   predictions, the remaining mass is above dry, and the Mars branch is
   still inbound and hyperbolic, with a defined plane and unchanged
   guards. Record negative outcomes without another step.

This registers a finite experiment, not an open optimization loop:
one baseline, 28 probes and at most one proposal. At most four native
arcs per uncached pair (departure, two coasts, Mars reverse); at most
120 native attempts, with fewer possible via exact reuse. Estimate up
to about an hour of computation from the E37/E39 experiences, without
using elapsed time to relax scientific checks or expand the campaign.
Stop after the first tested step or a documented earlier refusal.
Intermediate misses are diagnostics. Existing closure and independent
validation remain open; only a future unreset forward replay in both
profiles can test Mars orbital closure (1000 m / 0.01 m/s, unchanged).

## Verification

E40.1 checks exact saved operands, signed residuals, named frame, epoch,
mass and resource ancestry, plus links, diff and strict OpenSpec.
E40.2 requires cold artificial and controlled native qualification of
actual shared adapters, including changed durations, epoch and mass ties,
wrapped angles, signed derivatives, ill-conditioning and refusals,
tampered data and the conditional single proposal. Verify the frozen
portable and live suites, Ruff and strict OpenSpec. E40.3 requires the
qualified committed entry, pinned resource preflight, independent
seam/SVD/step audit, and retained exact evidence. No optimizer or new
physical calculation occurred in E40.1.

### E40.2 qualification

The same native engines ran the manufactured three-arc forward prefix
and the backward burn at an altered common ignition boundary. The
departure mass carried into the cutoff computation, with
absolute mass error below 1e-8 kg. Cold offline checks exercised the
authenticated saved-only plan, early refusal, artifact custody, and
denial of a second pair after a refusal. Manufactured matrices check the
signed derivative, conditioning and both-block response. The final
offline audit recomputes predictions from the frozen proposal without
calling the solver again. The first manufactured orbit fixture lacked
the archived goal's epoch/frame/schema fields and was rejected by the
oracle. The fixture was corrected; the scientific contract was unchanged.

The complete frozen regression gave 10,870 portable passes (42 skips) and 524 live passes (0 skips). The 28 focused portable and 4 controlled live checks, Ruff,
and strict OpenSpec passed. [Qualification](experiments/0442-seam-qualification.json)
pins the executable/runtime inventory and saved operands. No retained
E40.3 arc was attempted during qualification.

The first publication wrapper stopped at a misspelled staging path after
qualification, before resource preflight or any E40.3 dispatch. The
[delivery recovery](experiments/0442-delivery-recovery.json) preserves its
first error and script/log hashes. Publication resumed with corrected
staging paths after rechecking the identical executable inventory and
full-suite evidence; neither runtime sources nor tests were rerun.

# 0444 — Continue the verified seam correction with adaptive local steps

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted under the user's standing continuation authorization.
- Implementation: E41.2 qualified; E41.3 consumed ([ADR0445](0445-retain-adaptive-seam-correction.md)).
- Scope: E41, M3/task 3.9, candidate `d0004-t0001`.
- Base revision: `f22d243a4813ba48596fd774b7bfca2afa9c5e3b`.
- Related: [ADR0438](0438-design-a9-mars-approach-targeting.md), [ADR0442](0442-design-a9-p06-a2-seam.md), [ADR0443](0443-retain-a9-p06-a2-seam.md), [E41 tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e41--continue-the-verified-seam-correction).
- Supersedes: none. E40 is consumed; its single-step recipe and raw evidence remain immutable.

## Context and constraints

E40 measured all seven controls and independently confirmed one physical
step: position miss fell from 17,106,240,981.91845 to
15,663,230,377.587221 m (8.4356%); speed miss fell from
1514.2306006934073 to 1239.5425136584613 m/s (18.1404%).
The actual reductions were 95.37% and 100.76% of prediction. Both local
Jacobians had resolved rank six: minimum fine singular value
131542.3236 versus empirical floor 1767.8965. Several proposed offsets
nearly exhausted the local box. Cutoff reserve remained 193.7836104 kg;
the backward arrival remained locally incoming and hyperbolic.

These are local observations, not evidence that a root is reachable.
The condition number 752.53 depends on the declared variable and row
scales. The current step has no same-command T3 confirmation. Its large
remaining error cannot be repaired by calling the E40 optimizer again
under the consumed recipe.

Keep the original lunar initial state, lunar ignition and Mars cutoff
epochs, goal orbit shape/plane/prograde sense, candidate, 2000/500 kg
spacecraft, engine, force model, kernels, TNW law, two burns, guards,
T2/T3 profiles and all scientific tolerances. The seven free quantities
remain two angles and one positive duration per burn, plus cutoff true
anomaly. No retiming of mission endpoints or extra maneuver is allowed.
Public states remain SI, SSB/J2000, TDB seconds since J2000.

## Options considered

- Repeat E40 or enlarge its frozen box: discards the consumed outcome and
  does not specify how to reject an inaccurate next prediction.
- Direct nonlinear optimization with an unaudited integration callback:
  hides physical failures and can trade a worse position for a better
  aggregate score, as earlier experiments showed.
- Adaptive differential correction with separate physical step admission:
  selected; reuse the native halves and audit every accepted center.

## Decision and rationale

The physical question is whether a sequence of independently checked
local corrections from E40's accepted endpoint can close both ignition
state blocks while retaining fuel and the same two-burn model.

### Exact anchor and numerical readiness

Authenticate E40's request, base, process ledger, audit and correction
trial, then bind the shared engine/resource lineage. The retained audit
SHA256 is `c6ebcf5d5aaea202a79b5c9938f954d6b4049b4066745772a208b202b85b7c47`;
the correction trial SHA256 is
`1b03af94d675f36cb945bdedcd329c9cacce1d76582dc7f5ab97eaadcd4abcd7`.
Use its exact command, phase, epochs and raw T2 histories as the initial
accepted center; an archived state is evidence, never a state reset.
Retain the continuous chart inherited from E40 rather than differentiating
wrapped angles.

At each accepted center, obtain one T3 paired observation with exactly
those commands and phase. Freeze the T2 right cutoff state and mass for
the profile comparison; carry T3's actual forward mass and check the
resulting ignition mass difference separately. Compare the available forward burnout, day-checkpoint and ignition
boundaries, the reverse joins and the two ignition sides at the unchanged
10 m / 0.0001 m/s / 0.000001 kg numerical gates. A profile refusal or
failure stops numerical qualification; do not silently tighten a profile.
Reuse an existing observation only if commands, epochs, state words,
profile, target and native resource/engine lineage match exactly.

### Fresh response and feasible affine subproblem

Use the existing physical scale vector
`D=(1 deg,1 deg,10 s,1 deg,1 deg,10 s,1 deg)` and six gate-scaled signed
Cartesian residuals. Start the new trust radius at one normalized unit.
At each accepted center that still needs a correction, measure shared
central widths 0.25 and 0.125 for all axes in the same fixed signed order.
Where any point is analytically inadmissible, halve both shared widths
for the entire stencil until all points are admissible or a required
axis has collapsed represented commands. Record the selected
widths and physical margins before any new native work. No one-sided
substitution or derivative through angular wrapping is allowed.

Use the current center's T2/T3 per-side spreads and binary64 floor for
noise. Recompute the E40 empirical SVD floor with the actual fine width,
signed-column agreement and separate resolved blocks. Require resolved
rank six before a correction. Unresolved response is a numerical finding,
not a proof of physical rank deficiency or mission infeasibility.

Solve the affine, gate-scaled quadratic subproblem inside the local trust
box with the actual linear control domain: elevation limits, positive
burns, ordered split/ignition epochs and the coupled total propellant
constraint. A rectangular duration box alone is insufficient near the
fuel boundary. Use pinned SciPy SLSQP with analytic objective and
constraint derivatives and a single positive common normalization of the
quadratic objective; no native evaluation occurs inside the solver.
[SciPy's SLSQP interface](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-slsqp.html)
provides explicit bounds, constraints and termination diagnostics; its
success flag is not an admission proof.

Retain raw optimizer returns, controls, gradients, status and constraint
values. If an internal iteration batch expires, continue the same cheap
affine subproblem from its saved iterate with a doubled batch only when
the finite iterate changes and either its maximum normalized linear
constraint violation decreases by more than 32 ULPs, or that violation
does not increase and its normalized quadratic value decreases by more
than 32 ULPs. Use the larger compared magnitude for each ULP comparison,
with a unit floor; retain the raw values and every return. This is not a new
physical experiment or a campaign iteration quota. A numerical failure,
nonfinite result or representable stall is a recorded stop. Do not mask
failed returns with a projected success. Independently check the emitted
point and exact represented-span fuel/epoch inequalities before dispatch.
If strict boundary rounding requires a shorter ray from the feasible
center, retain the original point and the explicit dyadic ray factor,
and audit the selected point and its predictions again.

### Independent step admission and globalization

Before a physical trial, a separate offline process reconstructs both
Jacobian predictions from the frozen proposal without calling an optimizer.
For each currently open position/speed block, the fine model must either
predict closure at its existing gate or a reduction above five current
empirical noise units; the coarse model must support closure or positive
reduction. A block already closed must be predicted to remain closed.
Actual commands, continuous offsets, mass and the moving ignition epoch
must agree with the receipt.

A physically completed proposal is accepted only with positive dry-mass
reserve, valid native joins/guards/TNW, an eligible incoming hyperbolic
arrival, the unchanged mass gate, and a passing test in each state block:
closure at the original gate, or (for a block still open) actual reduction
above five noise units and at least 25% of its fine prediction. Check
closure before the progress threshold: a 13 m to 8 m position change
passes the 10 m gate even though its 5 m reduction is below E40's 7.05 m
five-noise scale. Once a block closes it may vary within its same gate;
it may not reopen. This changes local step selection, not scientific
acceptance or tolerances.

After an accepted step, make that exact point the next center and check
its profile evidence. If both blocks already close, go directly to the
separate T3 seam and forward-confirmation gates before measuring another
Jacobian; otherwise refresh the response. Double the trust radius only when
all still-open blocks deliver at least 75% of prediction and the accepted
step uses at least 90% of the current box radius; otherwise retain it.
After a refused prediction, infeasible proposal or completed physical
non-improvement, halve the radius at the same accepted center and retain
the rejected evidence. A native exception/first TNW refusal stops the
campaign for diagnosis rather than treating an incomplete arc as a norm.
Never recompute an identical trial: exact reuse must carry its provenance.
Stop when input custody fails, response cannot be resolved, an exception
occurs, or the user requests it. During contraction, stop if the radius
ceases to decrease to a positive binary64 number, a required chart axis
can no longer express distinct center-plus/minus-radius commands, or
the affine solver returns zero/nonchanging represented commands without
a passing prediction. Label this a local numerical/selection stall, not
a proof that every continuous feasible direction has been excluded. Preserve the last accepted point and
first failure; none of these stops proves global infeasibility.

### Completion and resource policy

Strict seam success requires position <=10 m, speed <=0.0001 m/s and
mass <=0.000001 kg independently in both T2 and T3, with the original
physical guards. Per-side profile agreement alone does not establish
T3 seam closure. If T2 closes but T3 does not, retain a profile-dependent
closure refusal and stop this recipe without changing settings.
A closed seam only admits confirmation: continue each profile's actual forward
lunar/coast state through the physical Mars burn, without substituting
the backward target. Freeze one command pair and phase. Archived exact
prefixes may be reused with verified native lineage and continuous joins;
otherwise replay from the unchanged lunar initial state. Independently
check all original boundary/profile gates and terminal position <=1000 m
and speed <=0.01 m/s on the same orbit point. Keep the original fixed-point
score separate. A failed confirmation is retained, not relabeled as capture.
Stop this campaign on verified numerical orbit closure; independent
external physical validation and other M3 obligations remain separate.

There is no campaign wall-time, iteration, native-arc or storage quota.
Trust/stencil radii and contraction rules control model validity, not
resource consumption. Preserve cancellation, actual elapsed/CPU/disk and
arc/solver counts, first stderr and append-only receipts. Do not overlap
qualification with research or mutate the checkout during full tests.

## Consequences and revisit conditions

This can turn the validated first direction into an auditable trajectory
fit without a new force model or target. It costs fresh response and
profile checks at accepted centers. Nonlinearity, guards, fuel constraints
or numerical variability can still stop it; no general convergence
promise follows from local rank. A method change needs new rationale
and prospective evidence; a fixed scientific-contract change needs the
user's decision. Never consume a rejected probe as the next center.

## Evidence and verification

E41.1 checks E40's retained bytes/digests, measured values, links, clean
diff and strict OpenSpec; it runs no new SPICE, integration or optimizer.
E41.2 must qualify the complete cold entry and separate audit on known
linear/nonlinear artificial two-block problems, active coupled fuel,
periodic angles, moving epochs/mass, profile mismatch, contraction/growth,
closed-block transitions, retained failures, cancellation and tampering.
Exercise native shared-engine/profile semantics on manufactured states,
then run frozen full portable/live suites, Ruff and strict OpenSpec.
E41.3 may then execute with authenticated inputs and real resource preflight,
independently auditing all transitions and any final forward confirmation.
E41.2 is now qualified as recorded below. E41.3 is now consumed in [ADR0445](0445-retain-adaptive-seam-correction.md); no feasibility or closure claim follows.


### E41.2 implementation and qualification

The reusable [isolated entry](../../src/space_nav/research_e41/__main__.py)
uses the same parsing, qualification admission, controller and receipt checks
with either the native boundary or manufactured evaluator/data inputs.
`_gate` retains the affine solver result; a fresh `_prediction` process
reconstructs it without an optimizer before any candidate is dispatched.
Completed solver returns are published exclusively before the next batch;
physical observations are keyed by exact command/profile/frozen target.
The final audit reconstructs all decisions from raw evidence, with no solve
or propagation. Cancellation is checked between native arcs and confirmation
profiles; already published partial evidence survives interruption.

[The qualification receipt](experiments/0444-adaptive-qualification.json)
binds all 143 source files, pinned Conda runtime, E40 receipts and the exact
static plan. Its SHA256 is
`996ede32ff7304693221d2a77272f57b2b06d16d652fa816f2e3eaec62067342`.
[Retained logs and XML](experiments/0444-qualification/qualification-complete.json)
record the frozen qualification, independently checked against all 454
source/test files and current native inputs:

| Check | Verified result |
| --- | --- |
| Static retained-input admission | 29 distinct feasible trials; widths 0.25/0.125; zero native/SPICE/optimizer work |
| Combined focused portable checks | 93 passed; one live case deselected |
| Complete portable suite | 10,963 passed; 42 explicitly opt-in historical checks skipped; zero failures/errors |
| Complete live suite | 525 passed; zero skipped/failures/errors |
| Ruff and strict OpenSpec | Both passed |

Artificial evidence includes a known smooth quadratic two-block solution,
independent active-fuel optimum, exact binary64 gate-boundary oracles,
retained solver interruption, profile/geometry/mass refusals, radius changes,
closed-block behavior, custody tampering and cancellation. The cold harness
verifies separate optimizer and optimizer-free prediction process identities;
its final audit forbids optimization and imports no TudatPy/SPICE. A controlled
native adapter case verifies both profiles, frozen target mass, actual prefix
reuse, successful and wrong-phase failed forward arrivals. These qualify the
implementation; they do not establish feasibility of the real trajectory.

Use pinned isolated Python with `-m space_nav.research_e41` and one of
`saved`, `inventory`, `preflight`, `run`, or `audit`. Scientific `run`
requires an explicit committed qualification path and digest, a clean
pushed `dev` checkout and fresh resource verification. Output must be outside
the checkout and is append-only. The accepted E41.3 design and standing user
authorization permit execution after these prerequisites; no campaign quota
or scientific gate is changed by this qualification.

# E46 continuation: concrete minimal design recommendation

**Proceed with the existing E41 affine solver and a new continuation driver,
anchored at the confirmed E45.4 case30 baseline.** The first proposal costs
zero native model samples. Its predictor is saved-data Broyden, explicitly
approximate; acceptance uses fresh full-ladder T2 and conditional full T3.
Repeat accepted progress until strict closure/forward confirmation or a declared
scientific/representability stall. No initial 28-probe batch, new optimizer,
native backend, numerical physics, or authority framework is needed.

E45.4 and its independent cold audit now pass: 8,796 forward arcs, 26,388
original epoch checks and 8,796 terminal capsules. The audited baseline is
published at `d3a8121fd251e64a0c6e1d02a32bd97b9c57403c`. Existing E41 and E45
consumed invocations, fixed entries, receipt bytes and claims remain immutable.

## Fixed scientific contract

Preserve `d0004-t0001`, the original 2000 kg initial/500 kg dry spacecraft,
two finite TNW burns, force inventory, kernels/ephemerides, target orbit,
mission start/day/final epochs, T2/T3 profile words and every original guard.
The seven existing variables remain departure azimuth/elevation/duration,
arrival azimuth/elevation/duration, and target anomaly. Durations move their
represented burn boundaries within the same fixed mission dates; they do not
authorize another vehicle, thrust law, mission epoch or architecture.

Physical seam/profile gates remain 10 m / 1e-4 m/s / 1e-6 kg. Final forward
orbit gates remain 1000 m / 0.01 m/s. Numerical closure does not claim independent
physical validation, continuous safety or global feasibility.

## Predictor: choose ordinary good Broyden, with honest diagnostics

Use the existing normalized coordinates: controls divided by
`D=(1deg,1deg,10s,1deg,1deg,10s,1deg)` in its stored radian/second words;
signed Cartesian residual components divided by 10 m and 1e-4 m/s. All secants,
SVDs and noise use these units. The old empirical SVD floor 1701.314 is a
normalized response-resolution diagnostic, not meters or a physical noise.

For each authenticated old fine/coarse matrix B0, initialize

    s = (u_case30 - u_previous)/D
    y = scaled(F_L(case30)) - scaled(F_L(previous))
    B = B0 + ((y - B0*s) * transpose(s))/(transpose(s)*s).

Derive s from actual represented accepted node centers in the same continuous
angular chart, not wrapped trial-angle subtraction or merely nominal solver
offsets. Initial y must be L-to-L: an H-to-L difference would add the numerical
baseline offset to a derivative. Set the affine intercept to the measured
`scaled(F_H(case30))`. Subsequent updates use genuine accepted H-to-H secants
and re-anchor at each accepted H residual.

**Use complete current azimuth pairs as diagnostics, not replacement columns.**
Their four complete saved rows give current L fine/coarse column0. Record its
disagreement with the initial model, plus held-out complete elevation rows,
without generating a fake complete stencil. Plain Broyden followed by replacing
column0 destroys the historical secant; replacing it first destroys the exact
column under Broyden. Avoid this new constrained-update problem in the minimal
implementation. Do not retain a historical column lock after new H progress.

Preserve observed profile/replay/ULP uncertainty from `_noise`, using the actual
new H T2/T3 left spread and admitted right spread. Retain historical data/model
defects separately; do not zero them when fine/coarse fits agree. Both Broyden
matrices fit the same historical secant, so their agreement along s is imposed
and is not independent resolution evidence. The 0.2101 m anchor H/L agreement
does not bound derivative discrepancy away from the anchor.

Add an independently replayable surrogate-conditioning record: matrix
dimensions/finiteness, singular values/rank/condition, update denominator and
amplification, observed saved-column/held-out errors, physical noise and model
provenance. Reuse existing SVD tools; numerically unresolved updates refuse
surrogate admission instead of manufacturing finite confidence. Any admission
policy is explicitly an approximate-predictor policy. **Current physical rank
is unknown**; neither its model rank nor the old observed rank6 changes that.
Never synthesize `diagnostics` from 29 nonexistent current observations.

## Loop and event-driven refresh

1. Authenticate the published baseline and saved model data under their original
   authorities plus the new reviewed current-source bridge. Reuse the accepted
   center/profile row; do not rerun it or seed an integrator from its endpoint.
   Preserve the authenticated last accepted trust radius (2) as the initial
   chart radius, with the existing exact domain and represented-command checks.
2. Produce an affine SLSQP proposal using `numerics.solve`; separately replay
   its frozen raw returns with `audit_prediction`. Preserve both position and
   velocity prediction gates, coupled fuel/domain constraints and exact emitted
   controls. No native call occurs in the solver/prediction phase.
3. Before physical dispatch, freeze and hash that candidate's exact trial and
   checkpoint plan. Fresh T2 starts at the original mission initial state.
   All per-arc native/domain/guard/capture/origin/carry gates admit the next arc.
   The actual T2 seam uses its actual forward mass and a lineage-admitted right.
4. Apply unchanged `step_result` against the accepted H baseline: every open
   block closes or exceeds **5*noise** and achieves **at least 25%** of its
   positive predicted reduction; closed blocks may not reopen. Eligibility,
   positive reserve and mass gates remain mandatory. A merely valid but poor
   completed candidate is not an accepted center.
5. Only a passing T2 candidate earns fresh full T3. Freeze its exact T2 cutoff7
   into T3; compare every common forward checkpoint and both ignition sides at
   the original profile gates. Accept/re-anchor/update Broyden only after this
   full profile audit passes. The provisional T2 does not move the accepted node.
6. On accepted progress, use ordinary H-to-H good Broyden and existing
   `update_radius`; continue. On a completed poor prediction, contract by the
   existing rule and mark the model for current-response refresh before another
   expensive candidate. Do not learn from rejected candidates in this minimal
   recipe; optional rejected-secant learning would need a declared method.
7. Refresh is triggered by unresolved surrogate conditioning, absence of a
   robust two-block proposal, an actual completed prediction rejection, or a
   proposed change at closure scale that the approximate model cannot resolve.
   Refresh the actual current H response using the existing represented
   coarse/fine central stencil and exact dependency reuse. Its baseline row is
   the accepted H row, never a duplicate propagation. Buy only missing physical
   dependencies/rows; perform current `diagnostics` only on a complete real
   response. Do not start a whole response batch before one of these events.
8. A complete current refresh that still has unresolved response stops as a
   measured response stall; do not repeat it unchanged. With a resolved current
   model, existing contractions proceed until an admissible proposal or actual
   represented-radius/solver stall. First native/domain/guard/TNW/profile/custody
   failure or explicit cancellation stops immediately and preserves the partial
   attempt. No retries, implicit fast fallback or arbitrary time/iteration quota.

The existing four-arc path may be admitted in a later explicitly scoped model
refresh if measured need justifies it. It is not required for this first campaign
path, and a refused short-path row cannot supply a residual or trigger a fallback.

## Smallest maintained interfaces

Suggested names are implementation targets, not claims that these APIs exist.

| Existing location | Minimal adaptation |
|---|---|
| `research_e41/numerics.py` | Add pure saved-model initialization/Broyden/conditioning helpers; retain `solve`, `audit_prediction`, `step_result`, `update_radius` and gate constants. |
| `research_e41/campaign.py` plus one continuation leaf entry | Add `continue_drive`/saved audit using the above loop; leave consumed `drive`/E41 default behavior intact. Use existing append-only node/attempt/raw-solver receipts and observation protocol. |
| `research_e41/storage.py` / `branch.py` | Thin full-ladder observation adapter and pair audit returning existing residual/eligibility/reserve fields; bind method, trial, plan, source/context and frozen target in keys. Do not collide old L and new H cache identities. |
| `ignition_contract.py` | Add a pure campaign trial-plan builder/validator alongside untouched fixed `plan`/`validate_*`; trial includes all seven variables even though forward forces use six burn controls. |
| `ignition_flight.py` | Extract its existing loop into private `evaluate_plan(..., admitted_plan, budget, retain, endpoint_check, cancelled)`; frozen `evaluate` remains a wrapper. Derive origin installation from logical slot transitions, not indices1/25. |
| `ignition_budget.py` | Share its monotonic plan-prefix accounting internally; frozen E45 wrapper retains fixed validators, campaign wrapper admits its exact plan and compares each prepared/accepted row in constant work. No counter resets or legacy-budget bypass. |
| `ignition_audit.py` / `ignition_workflow.py` | Share existing validated-row arc/endpoint audit and streaming `collect_profile` core. Keep E45's case30 prefix/day24/reference/right-oracle policy in its frozen wrapper; campaign policy supplies actual trial and T2 checkpoint references. No second native loop or alternate audit authority. |
| `branch.py` confirmation | Add only a ladder-prefix adapter to the existing E38 forward arrival and terminal audit; the current E41 `_read_left` assumes three forward arcs and cannot read the ladder unchanged. |

The shared physical interface needs only the already admitted trial/plan,
profile, budget and existing publication/endpoint/cancellation callbacks.
Validate the plan before entry, then compare actual rows/ordinals against its
bound immutable rows. Keep original error priority, bounded per-arc views,
streaming raw publications, conditional bridge and independent cold replay.

## Trial clock, right branch and final confirmation

For each positive coast `(a,b)`, include whole hours strictly inside it and its
logical endpoint once. The count is `ceil(Fraction(b)/3600)-floor(Fraction(a)/3600)`;
first transit index is `1+Nday`, not25. A whole-hour logical endpoint is an
exact-hour endpoint, not a zero-length partial; a same-hour coast is one partial.
Every trial checks canonical words, constructor range/floor/lossless remainder,
strict ordering/continuity, and even partial remainder before any propagation.
Current mission epochs lie in `[2^29,2^30)`: their `2^-23` grid makes remainders
below3600 use at most35 significant bits, but retain explicit per-trial checks.
At runtime retain the actual predecessor source-domain check, including the
minimum-remainder condition. No generic odd-target extension, snapping or reset.

Use `branch.right_plan` with full T2's **actual** left mass and the existing E38
reverse engine/audit. T3 uses exactly the T2 target7, including mass, while its
own forward mass remains independently propagated. Saved same-profile reverse
reuse requires exact controls, anomaly, epochs, target7, context/source/profile
and ephemeris lineage; tolerance-level mass agreement is insufficient. Default
to a fresh right for a changed candidate. Exact dependency reuse during a
triggered stencil must prove the same facts, not assume the reverse independent.

When both full profiles close the seam, continue each authenticated **actual H
forward ignition state** through the original forward arrival burn, with exact
prefix bytes/epoch/state/mass joins and the common T2 cutoff target. Do not reset
to the reverse state or target mass. Compare both terminal closures and original
cross-profile boundaries. This is the existing E41 confirmation mathematics,
adapted to its ladder prefix; no final fresh whole-forward rerun is necessary
when its accepted exact prefix is properly authenticated.

## Qualification and meaningful counterexamples

All-source inventories change when any new/changed production helper is added.
The old E45 Q and fixed-plan native package cannot simply be relabeled. Qualify
the final current-source continuation once, using existing cold/portable/live
lanes and controlled fixture machinery. Retain the old fixed-path fixture as a
regression; add narrowly manufactured variable-plan/control cases. Retain the
fresh package already produced by the full live suite instead of collecting it
again. Authenticate historical data and current source compatibility separately.

There is a concrete fixture boundary: its current call to
`ignition_entry.inventory()` invokes the old E45 compatibility whitelist. A new
E41 continuation source or changed E41 math/driver is outside that frozen policy
and correctly refuses. Do not widen that whitelist. Separate the existing
controlled-fixture current source/runtime/collector/install/plan inventory from
mission-entry historical compatibility, and let the new campaign qualification
provide those current pins to the reused manufactured collector/audit. This is
an inventory-policy separation, not a second collector or an authority bypass;
old E45 entry compatibility remains restrictive. The new review explicitly
permits the declared predictor change while proving physical propagation,
profiles, target and numerical gates unchanged.

Meaningful qualification cases:

- Constant H/L offset must change the intercept, never create a derivative;
  wrapped-angle chart differences must not corrupt secants.
- Zero/tiny secants, overflow/nonfinite values, noise-amplifying updates and
  rank-changing Broyden must refuse or refresh honestly. Rank6 surrogate versus
  rank-deficient actual map must never create a physical-rank/infeasibility claim.
- Updating then overwriting a column must be detected as loss of the claimed
  secant; the chosen ordinary-update implementation instead retains that column
  only as diagnostic. Coarse/fine forced secant agreement cannot erase noise.
- Predicted two-block improvement with actual velocity deterioration rejects;
  exactly5*noise fails strict progress, exactly25% prediction passes if other
  gates pass; a closed block cannot reopen. T3/profile/fuel/mass/native failure
  never advances the accepted node or predictor.
- Manufactured nonlinear maps trigger rejection/refresh, accepted-node reuse
  and then resumed progress; a completed unresolved current refresh stops
  without repeated duplicate work. Independent audit reconstructs decisions
  without an optimizer or scientific imports.
- Dynamic same-hour/whole-hour endpoints, changed day-transition index, duration
  crossing an hour, constructor division/remainder boundaries, tiny predecessor
  and odd normalized target counterexamples preserve exact admission/refusal.
  Controlled native cases bind the changed origin lifecycle and common T2 mass.
- Duplicate/omitted/reordered/N+1 dispatch, cancellation, publication failure and
  incomplete native return preserve first-error evidence and prohibit the next
  dispatch. Forward confirmation must reject replacement of its actual endpoint
  by a reverse/target state even when a fabricated terminal result would pass.

Observed aggregate E45 forward cost was 911.553 s inner wall for both profiles;
its cold audit took 259.63 s outer wall. No individual-profile runtime was
measured. Use these measured aggregates for planning, not the 4-versus4399 arc
ratio. Begin with one zero-native-model proposal and its conditional physical
verification, then follow the declared events to completion/stall.

This file is a prospective design review only. Source inspection and pure
reasoning only; no project imports, tests, scientific/native calls, replay,
repository/index mutation or implementation patch was performed.

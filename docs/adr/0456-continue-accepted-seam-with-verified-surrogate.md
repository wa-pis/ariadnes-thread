# 0456 — Continue the accepted seam with verified surrogate proposals

Date: 2026-12-25
Decision status: accepted
Implementation: not started; qualification and execution pending
Scope / milestone: E46 / M3, coherent finite-burn Moon-to-Mars continuation
Base revision: d3a8121fd251e64a0c6e1d02a32bd97b9c57403c (clean published dev)
Related OpenSpec: [active design](../../openspec/changes/refine-physical-trajectory/design.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes / Superseded by: none; extends the verified construction, never resumes consumed E41/E45

## Context and constraints

[ADR0455](0455-retain-zero-arc-ignition-refusal.md) publishes the independently
audited fixed-command E45.4 baseline in `d3a8121`: T2 seam
14,393,288,539.23319 m / 978.8658704565202 m/s, T3 seam
14,393,288,536.748672 m / 978.865870006911 m/s, cutoff reserve
189.25153835915376 kg. Zero control corrections were accepted in E45.
Both original native gates and full profile agreement pass. This is a numerical
baseline, not a closed trajectory or physical validation.

The measured two-profile forward collection costs 911.553168458 s inner wall;
outer run/audit cost 1106.09/259.63 s. It contains 8796 arcs and 1,460,088,717
raw bytes. Per-profile timing and SPICE query counts were not measured.
A naive 28-times repetition of the measured two-forward-profile aggregate
would be about 7.09 hours / 40.9 GB before reverse/overheads: a conditional
work estimate, not the cost of a T2-only response stencil or an arc/time ratio.

The previous-center observed Jacobian had rank six / condition 682.18744;
current physical rank is unknown. The archived empirical singular-value floor
1701.314 is in gate-normalized derivative units, not meters or physical noise.
A complete current 29-row response does not exist. Current saved azimuth data
and seven completed probes cannot be presented as one.

User authorizes a coherent implementation, qualification and execution campaign
without arbitrary research time, iteration or resource quotas. Foreground work
continues until actual closure and confirmation or a measured scientific or
representability blocker. Periodic automation remains paused.

## Options considered

- Start with a complete full-model central response: directly observed local
  sensitivity, but repeats expensive work before testing the already available
  predictor. Retain as an event-driven refresh, not the default first action.
- Reuse the E41 affine solver and saved-data good Broyden predictor, verifying
  each correction with the full model: selected as the smallest useful path.
- Add variational propagation or a new optimizer: potentially efficient, but
  their TNW, mass, duration, phase and checkpoint derivatives are unqualified;
  defer until measured evidence justifies this cost.

## Decision and rationale

### Fixed mission and measured acceptance

Keep candidate `d0004-t0001`, 2000/500 kg vehicle, forces, kernels, target orbit,
mission start/day/final epochs, two finite TNW burns, profile words and guards.
Retain seven existing control variables: departure azimuth/elevation/duration,
arrival azimuth/elevation/duration and target anomaly. Durations move the actual
burn boundaries within fixed mission dates. No vehicle or mission change.

Reuse E41 `solve`, optimizer-free `audit_prediction`, `step_result` and
`update_radius`. Every open residual block must close or improve strictly by
more than five times observed noise and achieve at least 25% of its positive
forecast. A closed block cannot reopen. Require eligibility, positive reserve,
mass and exact represented domain before accepting anything. Initial trust
radius is the authenticated accepted radius two, not a newly invented bound.
Seam and profile gates stay 10 m / 1e-4 m/s / 1e-6 kg; final unreset orbit
confirmation stays 1000 m / 0.01 m/s. These are not probability claims.

### Approximate proposals, exact observations

Use control scales D=(1 degree,1 degree,10 s,1 degree,1 degree,10 s,1 degree)
in stored radian/second words. Normalize signed Cartesian residuals by
10 m / 1e-4 m/s. Initialize coarse and fine saved matrices independently:

    s = (u_accepted - u_previous) / D
    y = scaled(F_L(u_accepted)) - scaled(F_L(u_previous))
    B = B0 + (y - B0*s) * transpose(s) / dot(s,s)

Use actual continuous-chart node centers for s. The first secant is L-to-L,
never a mixed H-to-L derivative. Re-anchor the affine intercept at the newly
confirmed H baseline. Later updates use only accepted H-to-H secants.
The current saved azimuth column and held-out rows diagnose prediction error;
do not overwrite a column and then falsely claim exact Broyden secant identity.

Independently replay finiteness, dimensions, update denominator/amplification,
model singular values/rank/condition, uncertainty and provenance. Preserve
observed profile/replay/ULP noise and historical defects separately; forced
fine/coarse agreement along a secant is not evidence of physical resolution.
A surrogate rank is labeled surrogate; current physical rank remains unknown.
This explicitly revises proposal-response construction, not physical gates.

The first prediction uses zero native samples. Freeze/hash each proposed trial
and its dynamic checkpoint plan, then start full T2 at the original mission
initial state. Only a passing actual T2 correction earns full T3. Freeze actual
T2 coupled target cutoff7 into T3, compare every common forward checkpoint and
both ignition sides. Only a passing full pair updates the accepted center.
No observed checkpoint becomes a replacement mission initial state.

### Refresh and stop events

After accepted progress, update Broyden from the actual H-to-H secant and use
existing trust-radius rules. Completed poor prediction contracts the radius
and triggers current-response refresh before another expensive proposal.
Unresolved surrogate conditioning, absence of robust two-block prediction, or
unresolved closure-scale changes also trigger refresh. Use the existing actual
coarse/fine stencil, reuse the exact accepted center and only identical physical
dependencies, and label an observed model only after all real rows exist.
Do not learn from rejected candidates in this method.
A completed current refresh still unresolved is a measured response stall;
never repeat it unchanged. With a resolved response, continue existing radius
contractions until progress or a represented-domain/solver stall. First native,
guard, TNW, profile, source or custody refusal stops and retains partial evidence.
There is no automatic short-path fallback, failed-point retry or arbitrary quota.
Local failure does not prove global infeasibility.

### Reuse the maintained physical implementation

Extract a shared plan-driven loop behind the unchanged frozen E45 wrapper;
retain one native engine and independent audit. Add a pure trial-plan builder
with absolute native hour checkpoints, dynamic day transition and no zero-length
partials. Check exact constructor range/floor/remainder, ordering and even
normalized partial targets statically for authentic inputs and artificial
corners before SPICE; keep the actual predecessor-domain check at runtime.
Install immutable origins at logical slot transitions, not fixed indices1/25.
Use existing plan-prefix accounting without widening legacy/E45 policies.

Use existing E41 right-plan/E38 reverse machinery. Changed candidates normally
need a fresh same-profile right. Reuse requires exact command, phase, epoch,
profile, target7 including actual mass, context/source and ephemeris lineage;
tolerance agreement is insufficient. New H and old L observations have distinct
cache identities. Never rewrite another trial's metadata to make it reusable.
When both seams close, adapt the existing forward-arrival confirmation to the
actual authenticated full-ladder prefix; continue its actual ignition state and
mass, not a reverse state or target reset. Audit actual terminal orbit/profile
closure independently before claiming a complete example.

### Qualification and retention

A new source inventory requires fresh qualification and a new receipt. Do not
widen the frozen E45 historical compatibility whitelist. Separate controlled
fixture current-source inventory from historical mission admission and supply
current pins to the existing manufactured collector/auditor. Reuse its one full
live-suite package instead of collecting an identical package again.
Test the actual cold entry, artificial nonlinear rejection/refresh/progress,
independent decision replay, signed/typed/one-ULP tampering, clock/origin/mass
lineage, first refusal and arrival-reset counterexamples. Freeze all checkout
bytes/index/status/HEAD through full portable/live qualification. Preserve all
failed attempts and measured resources. Publish each coherent verified stage.
Record proposal/actual residuals, accepted corrections, fuel, timing/RSS/bytes,
conditioning, forecast ratios and stop reason. Scientific accuracy and M3/task
3.9 remain separate from process success and numerical closure.

## Consequences and revisit conditions

This spends full propagation on an independently reviewed candidate before
buying a complete response. A surrogate can fail; strict actual checks prevent
that from becoming an accepted correction. Refresh may still be expensive.
Actual accepted progress and error resolution determine the next action.
A measured unresolved response, depleted admissible control/fuel direction,
repeated represented-domain failure or unclosed unreset arrival is reported
with evidence. Changing mission or vehicle requires a user decision; no such
change is assumed. Additional authority layers, infrastructure, UI and later
milestones do not advance this goal and remain outside this campaign.

## Evidence and verification

- [Published baseline and raw evidence](experiments/0455-recovery-result/result.json).
- [Saved-model/cost review](experiments/0455-recovery-result/reviews/m3-multifidelity-strategy-review-01.md).
- [Measured-cost supplement](experiments/0455-recovery-result/reviews/m3-measured-baseline-supplement-01.md).
- Prospective independent design review retained alongside this ADR.
- Design checks: current actual remote/clean checkout/no active calculations,
  source-contract review, links/diff and strict OpenSpec. No new optimizer,
  native, SPICE or integration calls during design. Implementation, complete
  qualification, campaign and final physical validation are not yet completed.

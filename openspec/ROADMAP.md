# Ariadna — current roadmap

Updated: 2026-12-25. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.


## Current result and next step

[ADR0455](../docs/adr/0455-retain-zero-arc-ignition-refusal.md) now retains the successful distinct [E45.4 numerical baseline](../docs/adr/experiments/0455-recovery-result/result.json) at qualified/published `6b3e7aa`: preflight, one retained run and one guarded cold audit pass, outcome `ignition-baseline-confirmed`. Both profiles complete 4,398 forward arcs, 8,796 total, with 26,388 original epoch checks and 8,796 capsules; the cold audit imports no science. The original E45.3 zero-arc technical failure and both consumed claims remain immutable and unchecked; E45.4 keeps the existing machine selector `E45.3` with fresh Q/claims/output.

Fixed commands and all scientific inputs/gates remain unchanged. T2/T3 seam norms are 14,393,288,539.23319 / 14,393,288,536.748672 m and 978.8658704565202 / 978.865870006911 m/s; cutoff reserve is 189.25153835915376 kg, with zero accepted control changes. Profile differences pass at 2.585195633228574 m / 3.953004407604928e-7 m/s / 2.7966962079517543e-11 kg. [Independent endpoint review](../docs/adr/experiments/0455-recovery-result/reviews/e45-recovery-scientific-endpoint-review-01.json) passes 32/32. This is numerical-method confirmation, not trajectory improvement, physical validation or orbit closure.

The [fresh full qualification](../docs/adr/experiments/0455-recovery-qualification/suite-summary.json) passed 41/11 focused checks, 12,116 portable / 53 historical skips and 531 live / no skips; all 4,352 files/status/index stayed frozen on the repair worktree based at `7ba3fdf`. Its fresh 13-chunk native package and [new Q](../docs/adr/experiments/0455-recovery-qualification.json), guarded receipt replay and independent 21/21 review pass. Preserve the first 13 fixture failures, all 81 original evidence pins and restored HTTP CRLF bytes. Result publication is pending the current logical commit; no new runtime qualification is needed solely for retention.

Measured retained-run wall/CPU user+system are 1,106.09 / 1,019.72+73.35 s, RSS 1,345,060,864 bytes; separate cold audit is 259.63 / 220.77+35.86 s, RSS 1,224,720,384 bytes. The sealed lossless result contains 52,791 files / 1,460,088,717 bytes in four parts / 221,434,669 compressed bytes. Per-profile timing and ephemeris query counts are unavailable. The next coherent optimization-campaign design is authorized and underway, continuing existing E41 math using these costs, saved sensitivities and exact reuse. No default full 28-point ladder stencil, arbitrary research quotas, consumed E41 replay or periodic automation. M3/task 3.9, physical validation and target closure remain open.

[ADR0451](../docs/adr/0451-retain-exact-hour-checkpoint-coast.md) retains E44's
one-day numerical construction: 50 native arcs, all 25 endpoints accepted per
profile, unchanged original gates and passing independent cold audit/review.
Maximum T2/T3 position difference is 0.0044823975240341 m. This verifies the
fixed case39 day ladder, not a universal endpoint fix or physical accuracy.
E44's qualification, failed attempts and original E41/E42/E43 refusals remain
immutable; that historical verified stage is `684f8f5`.

[ADR0452](../docs/adr/0452-design-accepted-ignition-rebaseline.md) selects E45:
a fixed-command numerical ignition-seam rebaseline of the accepted case30 T2 /
case31 T3 point from [ADR0445](../docs/adr/0445-retain-adaptive-seam-correction.md).
Case39 is an unaccepted diagnostic probe, not the baseline. Preserve the same
physical model, goals, dates, masses, command/profile words and tolerances.
Start each forward half fresh: original burn, origin1 day ladder, the original
logical day transition using that profile's fresh SSB7, then an immutable
origin3 hour ladder to the fixed Mars ignition epoch. The
[static design](../docs/adr/experiments/0452-ignition-rebaseline-design.json) and
[plan](../docs/adr/experiments/0452-ignition-plan.json.gz) specify 4,398 arcs per
profile, 8,796 if both complete; these counts describe topology, not quotas.

Require exact same-profile old-burn prefix, original native/domain/carry/guard
gates, unchanged 10 m / 0.0001 m/s / 1e-6 kg agreement at every T2/T3 checkpoint
and archived same-profile day/ignition states. Saved right branches are oracles
only after exact context/phase/control/epoch/profile and common frozen T2
cutoff7/coupled-mass admission, plus native-ignition ephemeris-word comparison.
Independently reconstruct signed seam vectors against old references; no
improvement, target closure or physical validation is inferred.

E45.1 is design-only: source/saved-byte/static constructor work, zero native,
SPICE, integration, optimizer or runtime tests; independent source/math reviews pass.
E45.1 was published at `f78e1ef`. Original E45.2 at `1bd6e32` was qualified on its frozen tree:
11,755 portable passes (45 opt-in historical skips), 531 live passes and all
3,884 files/status/HEAD unchanged. Separate plan-bound accounting preserves
legacy 32-arcs/evaluation and 228-total limits. The full manufactured native
package has 8,796 controller arcs, 17,590 primitives and nine origin controls;
its authenticated lossless archive and fresh source/API receipt pass separate
guarded cold replay. See [qualification](../docs/adr/experiments/0452-ignition-qualification.json)
and [verification](../docs/adr/experiments/0452-qualification-verification.json).
The original publication of local `1bd6e32` was blocked by 30 newer origin/dev
commits; preserve that [blocker](../docs/adr/experiments/0452-publication-blocker/publication-blocker.json).
ADR0453 resolves the history/source integration with fresh local qualification
and ordinary published merge `380fbc5`. ADR0454 preserves the first hosted CI
failure and its minimal test/workflow recovery; both complete hosted lanes
now pass at `fafdaf5`. Each original qualification stays scoped to its own
measured tree; the successful Mac native package was not repeated for unchanged
production/collector bytes. Automation is PAUSED. Original E45.3 remains a consumed technical refusal; distinct E45.4's full/native qualification, fresh preflight, numerical baseline and separate cold audit are complete. Retained-result publication is pending the current logical commit.
No new reverse, arrival burn, optimizer or resumed E41 is selected.
This establishes implementation qualification, not physical accuracy or
target closure. M3/task 3.9 remains open.

[ADR0421](../docs/adr/0421-design-450-kg-vehicle-variant.md) designs one
separate 450 kg vehicle variant at fixed initial mass, geometry, dynamics
and scientific gates. First resolve a same-command T2/T3 fuel response;
only then consider one exploratory fit. [E31.2 qualification](../docs/adr/experiments/0421-e31-450-kg-qualification.json) passed.
[ADR0422](../docs/adr/0422-retain-e31-450-kg-result.md) retains the E31.3 partial run. The T2 probe
failed during arrival guidance; response and fit were not reached.
[ADR0423](../docs/adr/0423-design-tnw-failure-attribution.md) records completed
E31.5 qualification: the saved-only TNW diagnostic and cold audit passed
offline checks, and the same sources passed the full live suite. The original
callback still has no operands for attribution. No new capture, retained run
or E31.3 repeat is queued.
[ADR0424](../docs/adr/0424-design-synthetic-tnw-stability-screen.md) records
the implemented and independently audited E31.7 artificial comparison.
One alternate W construction recovers the artificial T/W construction
refusal at the same thresholds. The separate rounded-dot refusal remains
unchanged. Focused, portable and all 508 live tests passed on the same
sources. The screen does not explain the archived refusal.

[ADR0425](../docs/adr/0425-design-tnw-first-refusal-capture.md) records E31.9
capture and independent audit on artificial callbacks. Offline tests and
all 508 live tests passed; the live lane kept capture disarmed. A fresh
diagnostic activation requires a separate decision. Existing thresholds
and guidance decisions are preserved; E31.3 is excluded.

[ADR0419](../docs/adr/0419-retain-directional-screen-result.md) retains the
E29 endpoint bracket (88 s gap, 4 s rule). [ADR0420](../docs/adr/0420-design-empirical-allowance-check-for-departure-anchors.md)
cannot supply a below anchor through allowance alone. E29.55 passed
artificial and portable checks; its full live gate and E29.56 are deferred
with their criteria intact. M3/task 3.9 remains open.

## Conditional research direction — not an automatic experiment queue

| Stage | Trigger and deliverable | Authority / limit |
| --- | --- | --- |
| E29 | Selected goal: one qualified seven-variable local trial and honest result. | ADR0409 retains noncontraction; ADR0411 retains local common-entry agreement; ADR0414 designs the powered departure check. No automatic execution, new profile, fitting or physical/gate change. |
| E30 | Same E29 observations: scaled sensitivity, active-bound distances and endpoint geometry explain the outcome. | No extra native work/optimizer; counterfactual bound-removal studies deferred. |
| E31 | Selected design: one distinct 450 kg scenario, one fixed fuel probe and at most one fit. | E31.3 consumed once; audit verified only the partial record. No automatic mass continuation or global inference. |
| E32 | If departure geometry remains material: free lunar phase or actual waiting. | Distinct initial-state versus retiming choices; user's decision and new data contract required. |
| E33 | Audited grid and selected first candidate; E33.9 portable and live regressions pass (ADR0430). | Resolve the pre-dispatch getter refusal and qualify armed native capture before one separately authorized fixed-seed T2/T3 trial. |
| E34 | If measured conditioning or comparative qualification supports it: multiple shooting. | Same physical controls plus continuity-constrained nodes; separate bounded design/qualification, unreset replay. |
| E35 | First confirmed orbit-membership result: stop expanding search and verify independent dynamics, model sensitivity and existing M3 error/safety gates. | No automatic old-F0 or M3/task3.9 completion; shared-profile agreement alone is insufficient. |
| E36 | Complete: prograde lunar departure control and small fixed grid through 24 hours, one conditional T3 finalist. | Same E33 candidate, phase, vehicle, model and gates; 18 T2 and one T3 maximum. Stop before Mars propagation or fitting. |
| E37 | Consumed: fixed A-9 full transit and conditional Mars burn. | First day matches E36; up to one T2 and one admitted T3; independently audited approach, terminal miss and profile comparison. |
| E38 | Design: finite-burn preburn target and matching from A-9. | Audited short round trip before any fit; separate match and unreset terminal gates at unchanged tolerances. |

| Milestone | Status | Exit criterion |
| --- | --- | --- |
| M1 | Archived | Reproducible environment, scenario/time/frame/SPICE contract. |
| M2 | Archived | Impulsive search and Pareto selection; simplified UI delivered. |
| M3 | Open | Original physical refinement, numerical and end-to-end gates, including task 3.9. |
| M3.5 | Planned | [Payload load planning](#m35-payload-load-planning) after M3 archival. Verify placement, resource accounting and trajectory comparison for one carrier and one probe. |
| M4 | Deferred | Estimation and covariance after M3.5 archival. |
| M5 | Deferred | Measurement-aware corrections after M4 archival. |
| M6 | Deferred | Monte Carlo and independent mission comparison after M5 archival. |

## M3.5 Payload load planning

Close task 3.9 and archive M3 before opening a separate OpenSpec change for
the [payload requirements](deferred/payload-load-planning/spec.md). Use the
verified M3 trajectory as a baseline for comparing load plans. The first
release covers one carrier, one probe, instrument packages and a separate
propellant module. Keep fleet logistics and general supply networks out of scope.

| Step | Deliverable | Verification |
| --- | --- | --- |
| M3.5.1 | Material catalogue with density, state and storage conditions | Reject missing or inconsistent properties. |
| M3.5.2 | Nested cargo, tanks, containers and mounts | Count each mass and external envelope once. |
| M3.5.3 | Mass, density and volume accounting | Reproduce the [reference loads](deferred/payload-load-planning/spec.md#reference-case) of 95 kg for A and 100 kg each for B and C. |
| M3.5.4 | 3D placement within the usable bay | Check orientations, clearances and overlaps. Reject the 1.2 m item constrained to a 1.0 m axis. |
| M3.5.5 | Center of mass and configuration limits | Identify the failing phase, mount, compatibility rule or balance limit. |
| M3.5.6 | Transfer and consumption by mission phase | Conserve mass and distinguish carried propellant from the reserve available to the probe. |
| M3.5.7 | Multi-objective load optimization | Respect mandatory cargo and reserves, reproduce the reference rankings and explain infeasible requests and search limits. |
| M3.5.8 | Trajectory comparison and 3D visualization | Trace a selected placement and phase inventory to a new scenario. Compare its trajectory result with the unchanged baseline. |

**Exit criterion.** Pass all 14 business acceptance scenarios and demonstrate
one reproducible end-to-end comparison of load alternatives. Show placement
and mass margins, usable probe reserves and the trajectory outcome separately.
Record failed trajectory checks even when the cargo fits. Archive the change
before starting M4.

## Scope and history

Only refine-physical-trajectory is active. ML, new search windows, UI expansion,
new dependencies/backends and full mission safety qualification are deferred.
Keep scientific gates and failed outcomes; use a bounded research campaign rather
than an ADR per wrapper or row. Replace the current summary when status changes.
[Exact previous roadmap](ROADMAP.history-through-e21.md) retains all earlier
research, extensions, milestone details and unresolved limitations.

<!-- historical-anchor-index -->

Historical section links below preserve existing bookmarks. They describe prior
episodes; current work is defined above. Old incomplete gates remain open.

# Ariadna Space Navigation Roadmap

[Retained historical section](ROADMAP.history-through-e21.md#ariadna-space-navigation-roadmap).

## Retained R5 history — short-coast Earth-gravity sensitivity and follow-ups

[Retained historical section](ROADMAP.history-through-e21.md#retained-r5-history--short-coast-earth-gravity-sensitivity-and-follow-ups).

## Completed R4 — define finite-radius interfaces before new propagation

[Retained historical section](ROADMAP.history-through-e21.md#completed-r4--define-finite-radius-interfaces-before-new-propagation).

## Completed R3 — screen omitted gravity before propagation

[Retained historical section](ROADMAP.history-through-e21.md#completed-r3--screen-omitted-gravity-before-propagation).

## Delivered foundation — R1 mission-first demonstration (2026-10-29)

[Retained historical section](ROADMAP.history-through-e21.md#delivered-foundation--r1-mission-first-demonstration-2026-10-29).

## Completed R2 — retained ideal reference coast (verified2026-11-01)

[Retained historical section](ROADMAP.history-through-e21.md#completed-r2--retained-ideal-reference-coast-verified2026-11-01).

## Integrated verification after R2 (2026-11-01)

[Retained historical section](ROADMAP.history-through-e21.md#integrated-verification-after-r2-2026-11-01).

## Retained research history — not the current schedule

[Retained historical section](ROADMAP.history-through-e21.md#retained-research-history--not-the-current-schedule).

### Earlier bounded research sequence

[Retained historical section](ROADMAP.history-through-e21.md#earlier-bounded-research-sequence).

## Engineering milestones

[Retained historical section](ROADMAP.history-through-e21.md#engineering-milestones).

## Research and extensions

[Retained historical section](ROADMAP.history-through-e21.md#research-and-extensions).

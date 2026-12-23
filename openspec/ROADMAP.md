# Ariadna — current roadmap

Updated: 2026-12-23. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.


## Current result and next step

[ADR0428](../docs/adr/0428-retain-original-m2-grid-screen.md) retains
an independently audited replay of E33's original 44 × 45 grid. It
found 39 off-front choices on the 55-row four-objective front with 50 kg
ideal reserve. The user selected the retained legacy candidate
`d0004-t0001`. [ADR0429](../docs/adr/0429-design-first-e33-physical-trial.md) fixes one seed
for a T2/T3 comparison on the original M3 model and defines a first TNW
basis refusal witness. [ADR0430](../docs/adr/0430-verify-e33-tnw-capture-offline.md)
verifies the artificial path, cold audit and full portable and live
regressions. [ADR0431](../docs/adr/0431-bind-e33-getters-at-native-ignition.md) locates the
first readable getters at native ignition on controlled, disarmed arcs.
[ADR0432](../docs/adr/0432-qualify-e33-native-ignition-and-entry.md) qualifies the
armed binding and isolated entry. [ADR0433](../docs/adr/0433-retain-e33-lunar-departure-rejection.md) closes the
one-shot retained attempt: T2 hit the lunar guard and its first error
was independently audited from saved evidence. T3 and target closure
were not reached. No repeat is queued.

[ADR0434](../docs/adr/0434-design-lunar-departure-seed-search.md) verifies
that neither instantaneous fixed-point hyperbola can clear the Moon.
E36 screened finite-burn departure seeds on the same candidate through 24
hours. [ADR0435](../docs/adr/0435-retain-lunar-departure-seed-campaign.md)
retains the confirmed lunar departure initializer. [ADR0436](../docs/adr/0436-design-one-a9-transfer-to-mars.md)
defines E37. [ADR0437](../docs/adr/0437-retain-first-a9-transfer-to-mars.md)
retains the single fixed-command experiment: both endpoints measured; numerical gates pass; orbit target not met.
[ADR0438](../docs/adr/0438-design-a9-mars-approach-targeting.md) selects
E38 and qualifies the short reverse/forward approach check.
[ADR0439](../docs/adr/0439-retain-backward-mars-approach-check.md) retains
E38.3: numerical round trip passed; local screen `not-incoming-positive-energy`.
[ADR0440](../docs/adr/0440-design-mars-capture-seed-search.md) qualifies
the fixed local screen. [ADR0441](../docs/adr/0441-retain-mars-capture-screen.md)
retains E39.3: `confirmed-local-initializer`; 23 locally eligible T2 rows.
No transfer fit or lunar replay ran in E39.
[ADR0442](../docs/adr/0442-design-a9-p06-a2-seam.md) verifies the E40
saved physical seam and designs one local sensitivity and conditional
step campaign on A-9 / p06-a2. The E40.2 evaluator and audit are qualified.
[ADR0443](../docs/adr/0443-retain-a9-p06-a2-seam.md) retains the sole trial: E40.3 independently audited: 120 native arcs, `first-step-confirmed`.
[ADR0444](../docs/adr/0444-design-adaptive-seam-correction.md) designs E41: adaptive constrained corrections from the verified endpoint, with current numerical evidence, unchanged gates and conditional forward confirmation. E41.2 is qualified: 10,963 portable and 525 live passes; [ADR0445](../docs/adr/0445-retain-adaptive-seam-correction.md) retains E41.3: one accepted correction, 154 new arcs, then exact native epoch refusal; independent audit passed. [ADR0446](../docs/adr/0446-design-native-epoch-refusal-capture.md) selects E42: unchanged epoch gate, lossless operand capture and independent cold audit, qualified before one conditional two-arc diagnostic. E42.2 is qualified: 11,086 portable and 529 live passes, frozen checkout, Ruff and strict OpenSpec ([receipt](../docs/adr/experiments/0446-native-epoch-qualification.json)). [ADR0447](../docs/adr/0447-retain-native-epoch-refusal-witness.md) retains the single E42.3 diagnostic: exact burn prefix, two arcs, six complete witnesses; day-coast end equality refuses a +2⁻⁴¹ s native difference hidden by absolute float projection. The cold audit passes; no fit or gate change. [ADR0448](../docs/adr/0448-design-native-terminal-time-roundtrip.md) designs E43: lossless adjacent-key capture and separately qualified internal terminal-time reconstruction. E43.2 is qualified: 11,241 portable and 530 live passes, 27 controlled challenges and independent cold bridge audit ([receipt](../docs/adr/experiments/0448-native-terminal-qualification.json)). The first custom-state qualification refusal is retained. The gate and conditional identity limits stay unchanged; [ADR0449](../docs/adr/0449-retain-native-terminal-time-roundtrip.md) retains E43.3: two fresh arcs, exact prefix, two complete source-consistent terminal capsules and passing cold audit. Scalar terminal-step rounding reconstructs the +2⁻⁴¹ s endpoint difference under a conditional identity bridge. Original equality still refuses; no direct internal observation or repair. [ADR0450](../docs/adr/0450-design-exact-hour-checkpoint-coast.md) selects E44: fixed hour checkpoints with restricted source proofs, direct local7 carry and immutable logical-coast origin reuse. E44.1 design and E44.2 optional maintained implementation are verified: 11,514 portable passes (43 historical skips), 531 live passes (no skips), all 3,807 files/status/HEAD frozen and actual guarded receipt admission ([fresh authority](../docs/adr/experiments/0450-checkpoint-qualification.json), [verification](../docs/adr/experiments/0450-checkpoint-verification.json)). Fourth controlled qualification passes both 25-arc manufactured profiles, clock/origin controls and independent cold audit. All prior controlled failures, the interrupted lane and two complete portable refusals remain preserved; subsequent test-only corrections change no runtime authority or gate ([evidence index](../docs/adr/experiments/0450-checkpoint-evidence-index.json)). Qualification was committed, pushed and remote-verified at `238e523`. [ADR0451](../docs/adr/0451-retain-exact-hour-checkpoint-coast.md) records the sole E44.3 run and passing guarded cold audit: `checkpoint-profiles-confirmed`, 50 native arcs (25 per profile), all 25 endpoints accepted in both T2 and T3, exact original burn-prefix and unchanged native/domain/carry/origin/scientific gates. The [outcome](../docs/adr/experiments/0451-checkpoint-outcome.json) reports complete, valid captures and no first errors; independent saved-evidence review and complete member-digest archival pass; maximum T2/T3 position difference is 0.0044823975240341 m. Original commands/model/profile words/tolerances remain; fixed hour restarts are a new numerical method verified for this case, not a universal native fix. Physical validation and target closure remain false; M3/task 3.9 stays open. Next work is prospective design only, with no new transit, fit, resumed E41 or native phase admitted by this result.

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

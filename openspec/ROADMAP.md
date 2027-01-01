# Ariadna — current roadmap

Updated: 2027-01-01 (Europe/Samara). Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.


## Immediate priority — retain the checked pair and admit all-seven validation

[ADR0466](../docs/adr/0466-retain-pareto-pair-and-select-full-response-validation.md) retains the controller-accepted Pareto T2/T3 pair on published `6f523137`, unchanged 184-source `a2dbd04c…` and Q0465. T2 gains 12625.041199307208 m /0.3327600908377952 m/s; T3 gains 12625.041077225222 m /0.3327600973999426 m/s. Profiles pass; reserve 159.93371319719733 kg/radius 1.5 stay unchanged. Genuine parent cold 0c32 and independent 691,564-check countersign 482 pass. Campaign accounting: 22006 new arcs/two accepted corrections/zero physically rejected T2s/one scoped refresh/zero full refreshes.

The accepted-center response is invalidated. Root selected all seven coordinates: repeating 3/4/6 misses the undefined complement; complement-only probes cannot establish a coherent current matrix. Seed input review passed for 09af9f; starting plan 2dd197 is admitted through the maintained boundary: 28 signed observations, widths 0.25/0.125, local cap null and global radius 1.5. Complete-row conditional cost is 17×4398+28=74,794 new arcs; no old native-cache authority is transferred. Assembly and independent 275-check saved-output review pass; no validation episode has executed.

Full06/Q0467 and published `1b5dfd01…` retain their original scope; CI760 ended FAILURE after the portable inventory refused platform-dependent errno IDs. [ADR0469](../docs/adr/0469-stabilize-portable-errno-test-identities.md) retains the symbolic repair. [ADR0470](../docs/adr/0470-bound-artificial-test-consumer-lifetimes.md) records the actual-target ID regression and bounded successful artificial-clone lifetime. Focused 34/Ruff and the adopted 12957-node baseline's 190-check review remain valid for unchanged source/test/baseline bytes: 13489 all/12957 portable/532 live/53 archive nodes, all 359 weights/historical metadata unchanged and exact 4340/4304/4313 partition union.

[Full08 failed-freeze evidence](../docs/adr/experiments/0470-test-lifecycle/full08-failed-freeze-01/formal-release.json) records raw0/exit0: 12904 portable passes/53 historical skips/532 deselections in 10988.68 s, then 532 live passes/12957 deselections in 1298.81 s. Its final result nevertheless has `success=false` and `frozen_checkout=false`; the saved before/after comparison differs only in the Git index, with subtype and actor unknown. Passing suites do not admit this failed qualification. Natural failed-owner closeout and the maintained audit (`success=false`, `cleanup_complete=true`, raw0) are complete; all six recorded PIDs and both exact jobs are absent. Full07 never launched. Full09 completed 12904 portable passes/53 historical skips/532 deselections in 10872.46 s and 532 live passes/12957 deselections in 1279.29 s. Make returned raw0/exit0 in 12190.170201083994 s wall/11575.235544 s CPU with peak RSS 1,595,998,208 bytes, `success=true`, `frozen_checkout=true` and `diagnostic_lifecycle_frozen=true`; natural native cleanup and the maintained completion/root audits pass. Base [Q0470-base](../docs/adr/experiments/0470-base-qualification.json) `166cf5577f81f246b9c0b99e1c5b089cffbbbf718cf5d160719febf83f264273` is retained from the genuine `postfull-retention-readiness-09/retainer-process-03` raw0/empty-stderr completion (889.1799820830056 s); owned Git marker release then returned raw0 with unchanged index bytes. Distinct [derived Q0470](../docs/adr/experiments/0470-qualification.json) `d8ca00b5011896dce249fcd5d975d61967388fc663fc08f3c20a2aa06b22e760` retains the qualification-only selected all-seven route with `initial_action=model-validation`, `retained_executed=false`, `physical_validation=false` and `target_closure=false`. Current publication/hosted/preflight admission remains pending; no new all-seven physical episode is executed or consumed. Scientific source184 `a2dbd04c…`, workflow `4255118e…`, tests and baseline are unchanged.

The [added-metadata incident](../docs/adr/experiments/0470-test-lifecycle/full09-added-metadata-01/retention-map.json) preserves both failed base attempts01/02, quarantine01 refusal, quarantine02 success followed by seven recreated caches, and the unknown writer/mechanism. Combined source04/quarantine03 returned raw0: 61 added caches backed up (381,172 bytes), original scientific names restored, no scientific-member mutations or payload reads. Six scoped native open-file samples found no matching handles; that does not identify or exclude a writer. Three process/log samples at 18:45:57–18:46:01 UTC showed no active qualification or science in the diagnostic scope; the final same diagnostic found all 61 cache paths absent and four observation inventories canonical. No inventory guard was relaxed; actual base03 success and marker release are distinct from the preserved failures.

Ten authenticated cleanup stages emptied 26 closed artificial-copy roots and removed 221 additional synthetic archive leaves: 133,317,718,392 logical bytes. The sum of ten short observed `df` deltas is 87,299,354,624 bytes, neither exclusive physical reclamation nor a continuous free-space change. Thirteen completed current Full08 cold-preflight clone roots were observed empty, providing direct lifecycle evidence. Four original Full04/06 native-expanded recovery proofs and independent review `903cad35…` pass; no expanded-native deletion is admitted or executed. The [903 compact cleanup-evidence copies](../docs/adr/experiments/0470-test-lifecycle/cleanup-leaf-operations-01/retention-map.json), [45 Full09 index-freeze/prelaunch records](../docs/adr/experiments/0470-test-lifecycle/full09-index-freeze-01/retention-map.json) and [142 added-metadata incident files](../docs/adr/experiments/0470-test-lifecycle/full09-added-metadata-01/retention-map.json) are now retained through explicit maps after actual base03 success and owned-marker release.

Fixed receipts bound four disjoint Make UTC intervals to53,192.303 s (about14h46m) of the inspected24h, including24,495.684 s (about6h48m) of the last10h. Nested pytest/CPU/sleep figures use distinct or overlapping scopes and are not added again. Review, documentation and waiting totals are unknown; unallocated time is not classified as idle or waiting.

Original Q0465/6f, Q0466/Q0467, scientific custody and consumed rights stay immutable. Require publication/actual remote, all seven real successful exact-head hosted jobs and fresh zero-arc preflight before new all-seven measurements. No all-seven validation has executed. Continue automatically after actual gates without another confirmation or arbitrary quota; E47.7/f/g/h, physical validation, actual unreset closure and M3/task3.9 remain open. Schedules stay PAUSED.

The immutable [first Q](../docs/adr/experiments/0460-qualification.json)
SHA256 `1cac46b48886640bb054ced68cbd1f08ad17d6b63e3fbeb18279688c2d541473`
retains12,606 portable /53 historical skips and532 live /no skips, same-generation
native qualification and exact first181 sources/runtime. At ADR0461 result-only
publication, no runtime suite was repeated. Preserve that Q, genuine old
cold proof, raw evidence and consumed rights through any successor source change.

The [latest plan correction](../docs/adr/experiments/0465/baseline-evidence/qualification-interruption-01/user-plan-correction.txt)
and [standing full-campaign grant](../docs/adr/experiments/0460/authorization-update/user-request.txt)
authorize correctly qualified continuation without another confirmation or
arbitrary quota. Preserve failures and consumed rights, satisfy actual
publication/remote/final-head CI/preflight, then execute the selected full-response validation and continue full
T2/conditional T3 and actual unreset confirmation. Compare efficacy/model
adequacy/cost at each actual result; no automatic arrival-only micro loop. Mission, vehicle,
seven controls, physics and original gates remain; M3/task3.9/closure stay open
and periodic automation remains paused.

Completed CI-performance HEAD141a29f has two exact-HEAD normal successes,
[CI745](https://github.com/wa-pis/ariadnes-thread/actions/runs/52477183163) and
[CI746](https://github.com/wa-pis/ariadnes-thread/actions/runs/52477303733), and
was integrated/published by preserving merge `d0609e0`. Their Linux evidence
qualifies141a29, independently of the new first181 E47 qualification.

## Prior — checked interrupted E46.5

[ADR0459](../docs/adr/0459-retain-coalition-terminated-recovery.md) retains the independently checked interrupted
recovery: six events /37 complete observations /four accepted corrections.
macOS application-coalition cleanup killed worker and observer; separate
POSIX sessions did not provide independent lifecycle ownership. Original
process is incomplete; case37 and solver attempt6 remain unconsumed.
The full raw tree and lossless archive survive in permanent local storage;
Git retains the complete member manifest, selected metadata and proof.
The artificial application-independent owner prerequisite is now qualified for
the first181 E47 source; actual scientific ownership is checked again at launch.
Do not restart consumed episodes. Original E46 source/Q/physics/gates remain
historical and immutable; M3/task3.9/closure stay open.

## Historical qualified method — balanced E46 continuation

[ADR0457](../docs/adr/0457-balance-proposal-blocks-with-strict-physical-gates.md)
selects the smallest successful saved-model policy: relative block objective
only, existing SLSQP and unchanged physical gates. Prototype predicts joint
2,438,324,162.714 m / 428.543099097 m/s reductions, not an actual trajectory
result. E46.4 is qualified: [new Q](../docs/adr/experiments/0457-qualification.json) and [verification](../docs/adr/experiments/0457-qualification/verification-index.json) retain 12,329 portable / 532 live passes, 4,724 frozen entries/index/status/HEAD, same-generation native packages, independent source review and guarded zero-scientific-import receipt with 1,623 unchanged claims. The distinct recovery was executed from E45.4; its interrupted, independently
checked partial is retained in ADR0459. Full T2/conditional T3/unreset gates remain. No added
component/norm constraints, new optimizer, changed mission/vehicle/gates,
arbitrary quota or automation. Current physical rank remains unknown.

## Prior audited partial result and historical next step

[ADR0456](../docs/adr/0456-continue-accepted-seam-with-verified-surrogate.md) / [audited partial E46 result](../docs/adr/experiments/0456-cancelled-run/result.json):
corrected authority published/remote-verified at `a0fdafa`; one execution and
separate zero-scientific-import cold audit passed, outcome `cancelled` after
three complete T2 sensitivity probes. Zero accepted corrections; current
physical rank and full response remain unknown. The -0.25-degree azimuth
probe improves the actual seam by 100,364,384.015172 m / 8.568515958943 m/s,
but is not a T3-confirmed correction. Initial surrogate already predicts this
joint improvement; the scalar position-dominated optimizer selected speed
worsening. Prospectively adapt the existing SLSQP proposal objective/selection
before buying more full response rows; preserve every physical gate. A fresh
Jacobian may still help. No consumed replay, arbitrary quota or automation.

Measured partial work: 13,194 forward + three reverse arcs; outer run wall 1855.67 s,
RSS 1,331,658,752B; separate cold audit wall 323.83 s. All 79,201 raw files/
2,202,574,427 bytes are losslessly retained and verified. Published E45.4 remains
the accepted baseline 14,393,288,539.23319 m / 978.8658704565202 m/s,
reserve 189.25153835915376 kg. Seam/profile gates 10 m / 1e-4 m/s / 1e-6 kg;
final actual unreset orbit 1000 m / .01 m/s. No physical change or closure claim.
Corrected Q `4b22f285…` retains 12,289 portable / 532 live passes and frozen current
source/native/receipt evidence; unchanged successful suites were not repeated.
M3/task 3.9 and independent physical validation remain open.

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
production/collector bytes. Automation is PAUSED. Original E45.3 remains a consumed technical refusal; distinct E45.4's full/native qualification, fresh preflight, numerical baseline and separate cold audit are complete. Retained-result publication completed at `d3a8121`.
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

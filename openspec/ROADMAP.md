# Ariadna — current roadmap

Updated: 2026-12-15. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.

## Current result and next decision

[ADR0382](../docs/adr/0382-record-the-saved-affine-box-exclusion.md) retains
E28's exact saved affine-box exclusion, not nonlinear/physical infeasibility.
[ADR0380](../docs/adr/0380-record-confirmed-native-continuation.md) remains the
last physical result: 78046376.661 m / 4302.204227 m/s miss, closure=false.
Qualified correction aa8c753 has 176 targeted/9195 portable/413 live/Ruff,
frozen full and strict checks PASS; prior failures remain retained.

[ADR0383](../docs/adr/0383-allow-arrival-on-the-specified-mars-orbit.md) selects
free arrival phase; [ADR0384](../docs/adr/0384-design-one-free-arrival-phase-campaign.md)
fixes the original campaign. [ADR0385](../docs/adr/0385-record-incomplete-orbit-targeting-qualification.md)
preserves the failed exact-method benchmark and diagnosed step inflation.
[ADR0386](../docs/adr/0386-qualify-lsmr-for-free-arrival-phase-targeting.md) amends
only the numerical recipe to a new TRF+LSMR identity and completes E29.4:
independent artificial miss0.025441743m/8.889092e-7m/s with3objectives,346targeted/
9442portable/42existing archive skips/413live/Ruff/strict PASS; frozen2147-file
required run1178.898656s. Physics, scientific gates and work caps remain fixed.
The first algebra oracle mismatch is preserved with its justified test-contract
correction. This is artificial qualification, not real Moon-to-Mars closure.
[ADR0387](../docs/adr/0387-record-retained-arrival-phase-admission-refusal.md) consumes
the instructed E29.5 at admission: different raw TOML comment hashes were falsely
compared despite identical values; zero initializer/native/SPICE calls. Exact
refusal and separate saved-only forensic review retained; E29.5 incomplete.
ADR0387's routine E29.5a follow-up now qualifies role-specific identity joins and
distinct-hash/equal-value cold/refusal cases:291targeted/9474portable/413live/
Ruff/strict PASS; frozen2158-file required run1224.409291s. The original
refusal is immutable; no retained retry. A new retained episode needs its own
instruction and fresh admission after qualified push. [ADR0388](../docs/adr/0388-renew-calculation-without-a-global-compute-cap.md)
now records that instruction and continued fixed-problem compute authority: start
the qualified block immediately, qualify a longer recipe only if needed, retain
science gates and every outcome. No global user compute cap; automation PAUSED.
Original F0 and M3/task3.9 remain open. No real-mission closure claim follows.

## Conditional research direction — not an automatic experiment queue

| Stage | Trigger and deliverable | Authority / limit |
| --- | --- | --- |
| E29 | Selected goal: one qualified seven-variable local trial and honest result. | ADR0384/0386; retained refusal preserved in ADR0387; E29.5a admission repair qualified, no automatic retry. |
| E30 | Same E29 observations: scaled sensitivity, active-bound distances and endpoint geometry explain the outcome. | No extra native work/optimizer; counterfactual bound-removal studies deferred. |
| E31 | If evidence justifies an energy/branch question: separate vehicle-parameter continuation. | Different dry mass requires user choice/new identity/budget; branch loss is not a global mass bound. |
| E32 | If departure geometry remains material: free lunar phase or actual waiting. | Distinct initial-state versus retiming choices; user's decision and new data contract required. |
| E33 | If the candidate remains unsuitable: screen other existing M2 candidates using declared geometry metrics. | New candidate/epochs/coepoch states/provenance require choice; no blind full-model global search. |
| E34 | If measured conditioning or comparative qualification supports it: multiple shooting. | Same physical controls plus continuity-constrained nodes; separate bounded design/qualification, unreset replay. |
| E35 | First confirmed orbit-membership result: stop expanding search and verify independent dynamics, model sensitivity and existing M3 error/safety gates. | No automatic old-F0 or M3/task3.9 completion; shared-profile agreement alone is insufficient. |

| Milestone | Status | Exit criterion |
| --- | --- | --- |
| M1 | Archived | Reproducible environment, scenario/time/frame/SPICE contract. |
| M2 | Archived | Impulsive search and Pareto selection; simplified UI delivered. |
| M3 | Open | Original physical refinement, numerical and end-to-end gates, including task 3.9. |
| M4 | Deferred | Estimation and covariance after M3 archival. |
| M5 | Deferred | Measurement-aware corrections after M4 archival. |
| M6 | Deferred | Monte Carlo and independent mission comparison after M5 archival. |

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

# Ariadna — current roadmap

Updated: 2026-12-15. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.

## Current result and next decision

[ADR0389](../docs/adr/0389-retain-first-real-free-phase-endpoint.md) retains the
first real free-phase endpoint:19444239.452m/54.787409m/s, mass500.641445kg,
154 complete evaluations/462 arcs. Genuine returned136/repeat151 and separate
saved-only independent complete audit PASS; nominal closure and strict last-step
progress false. The original process failed after calculation because its fixed
watchdog still checked the120s preparation deadline. Preserve that failure;
[ADR0390](../docs/adr/0390-continue-from-an-audited-orbit-return.md) now qualifies both caller lifetimes and authenticated restart admission:130targeted/9507portable/413live/Ruff/strict, frozen mandatory check PASS.

[ADR0388](../docs/adr/0388-renew-calculation-without-a-global-compute-cap.md)
removes the global user compute cap and authorizes continued fixed-problem work.
Next: execute one useful restart from the genuine return, with fresh phase and
Jacobian data, then inspect progress/locality rather than replay the E27 seed.
No changed physical inputs/gates or implied exact physical truth. Automation PAUSED.

[ADR0383](../docs/adr/0383-allow-arrival-on-the-specified-mars-orbit.md) selects the
free common arrival phase. [ADR0386](../docs/adr/0386-qualify-lsmr-for-free-arrival-phase-targeting.md)
qualifies TRF+LSMR artificially; [ADR0387](../docs/adr/0387-record-retained-arrival-phase-admission-refusal.md)
preserves the original admission refusal and qualified role-specific correction.
[ADR0380](../docs/adr/0380-record-confirmed-native-continuation.md) remains the
last independently checked original-F0 run; its old fixed target is distinct.
Original F0 and M3/task3.9 remain open. No real-mission closure claim follows.

## Conditional research direction — not an automatic experiment queue

| Stage | Trigger and deliverable | Authority / limit |
| --- | --- | --- |
| E29 | Selected goal: one qualified seven-variable local trial and honest result. | ADR0388 continued compute authority; first real endpoint and process failure retained in ADR0389; restart implementation qualified in ADR0390; fresh actual block next. |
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

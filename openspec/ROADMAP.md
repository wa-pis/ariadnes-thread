# Ariadna — current roadmap

Updated: 2026-12-15. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.

## Current result and next decision

[ADR0391](../docs/adr/0391-record-orbit-restart-step-stagnation.md) records the
verified actual restart:16339941.135m/40.294869m/s miss, mass500.142390kg.
128evaluations/384arcs,16objectives/9J; genuine111/repeat125 and all replays,
resources, native/audit/parent/owner processes PASS. Closure=false; strict last-
step progress=false. Status3 xtol stops before18 requests, so more outer runtime
alone does not remove this stop. Original F0 remains distinct and unsatisfied.

[ADR0393](../docs/adr/0393-retain-fixed-state-locality-and-profile-disagreement.md)
retains the qualified actual fixed-state locality measurement:172evaluations/
516arcs, exact source/center replays, native/process/saved-only independent audits
PASS. All86 nominal/tighter pairs fail existing numerical agreement; center
arrival differs211.676922m/0.008577999m/s. Quarter spans initially improve locality,
but the smallest spans are not uniformly better. No optimizer or span adoption.
[ADR0394](../docs/adr/0394-fit-with-measured-anisotropic-secants.md) specifies
nonuniform effective h/new numerical inset and ftol/xtol1e-12, same physical
bounds/inputs/profiles/gates. Maintained path now qualified:209 selected/
9722portable/413live/Ruff/strict and frozen full PASS. Next one real
fit/audit; a nominal root must pass tighter closure/all four numerical gates or
trigger same-candidate integration-precision qualification before more retuning.
[ADR0392](../docs/adr/0392-measure-jacobian-locality-at-stagnated-return.md) remains
the preceding qualified locality implementation; its actual negative precision result stays unchanged.
[ADR0388](../docs/adr/0388-renew-calculation-without-a-global-compute-cap.md)
continues compute authority without a global cap; automation remains PAUSED.
Original F0 and M3/task3.9 remain open. No reachability/physical accuracy/safety claim.

## Conditional research direction — not an automatic experiment queue

| Stage | Trigger and deliverable | Authority / limit |
| --- | --- | --- |
| E29 | Selected goal: one qualified seven-variable local trial and honest result. | ADR0388 continued compute authority; actual restart in ADR0391; fixed-state locality/profile disagreement verified in ADR0393; ADR0394 measured-span fitting implementation qualified; next real fit/audit. |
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

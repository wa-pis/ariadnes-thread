# Ariadna — current roadmap

Updated: 2026-12-16. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.

## Current result and next step

[ADR0401](../docs/adr/0401-retain-padded-targeting-and-numerical-stop.md) retains
two complete padded-exact blocks on frozen6069729. First weighted-cost gain0.0684%,
returned miss7353658.298m/20.457522m/s. Second returns its first objective with
exact zero improvement; all17 proposals worsen cost. It correctly stops as
ineligible. Both18-cap/status0/successfalse, nominalfalse; tighter unattempted.
Process/frozen/source/replays and2935 saved integrity checks pass; process
passed=true is not target success. Extra review clock assumption/repair retained.

Saved evidence identifies a very large startup trust radius and small-step model
discrepancies. [ADR0402](../docs/adr/0402-run-one-continuous-centered-shooting-solve.md) now selects
one continuous translated-coordinate solve without18/239/time research quotas.
It is now qualified:10218portable/42existing archive skips/413live/Ruff/strict,
2257-file/Git frozen full,832 retained static guards and69 runtime pins. Actual
cold execution exceeds the old quotas in one solve; first failures are preserved.
Next E29.25 immediately executes the fixed problem after qualified push/fresh
admission. Separate globalization from precision; no infeasibility or fuel claim.
Successful block1 remains eligible, block2 does not. [ADR0400](../docs/adr/0400-qualify-padded-dense-trf-on-the-fixed-problem.md)
qualification10139portable/413live/frozen/Ruff/strict and66runtime pins remain;
no repeated full tests for the evidence-only result.
[ADR0393](../docs/adr/0393-retain-fixed-state-locality-and-profile-disagreement.md)
profile disagreement remains unresolved. A nominal root requires same-command/
phase tighter closure/all four numerical gates before any confirmed result.
[ADR0388](../docs/adr/0388-renew-calculation-without-a-global-compute-cap.md)
continues compute authority without global cap; automation PAUSED. M3/task3.9,
physical accuracy and mission safety remain open.

## Conditional research direction — not an automatic experiment queue

| Stage | Trigger and deliverable | Authority / limit |
| --- | --- | --- |
| E29 | Selected goal: one qualified seven-variable local trial and honest result. | ADR0388 continued compute authority; actual restart in ADR0391; fixed-state locality/profile disagreement verified in ADR0393; ADR0395 real static refusal retained; ADR0397 actual cap-limited return audited; ADR0398 serial continuation implemented/qualified (E29.18); ADR0399 retains six audited eligible blocks plus operator-interrupted7; E29.19 partial, ADR0400 padded dense TRF qualified in E29.21 (10139portable/413live/Ruff/strict,832static); E29.22 completed in ADR0401: two blocks, second exact zero improvement/ineligible; ADR0402 E29.24 qualified continuous centered execution without research quotas (10218portable/413live/frozen/Ruff/strict); E29.25 actual calculation next. |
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

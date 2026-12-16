# Ariadna — current roadmap

Updated: 2026-12-16. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.

## Current result and next step

[ADR0405](../docs/adr/0405-retain-partial-precision-and-complete-observations.md)
completes the fixed-point precision question with a negative scientific result:
freshP1/P1repeat/P2/P2repeat on frozenc148336,4evaluations/12arcs/303.840508s,
zero new native work for importedP0. Both repeats exact; qualified independent
audit and separate8996 saved checks PASS, all sources/resources/checkout frozen.
Original P0 process failure and two lost metadata fields remain unchanged.

Numerical convergence FAILS: d0 arrival81.520270m/0.001969709m/s becomes
P1-P2 arrival191.922975m/0.004949547m/s; coast178.480096m/0.008374748m/s.
P2 still misses the actual delivered-phase target by7353487.598m/20.463657264m/s.
This proves noncontraction for these recipes, not physical truth or infeasibility.

[ADR0406](../docs/adr/0406-test-constant-inertial-origins-for-precision.md)
accepts constant inertial per-arc translation through the same shared engine.
Corrected T0/T1/T2 qualification passed10435portable/462live, actual offset/add-back/force/history
oracles and2450saved-domain checks with honest40+3+1source transition; [evidence02](../docs/adr/experiments/0406-fixed-origin-qualification-02.json).
Both saved manifest shapes are covered; the first admission refusal and Q1 stay immutable.
Collect the declared six retained observations after qualified push/fresh admission. Keep
three arcs/exact handoffs and original science gates. Extra computational coast
checkpoints may follow if justified; they cannot correct state or reset fuel.
Software qualification is complete; retained consistency is unmeasured. No new
fitting, unchanged SSB replay or P3.
No research quotas, automation PAUSED; M3/task3.9 remain open.

## Conditional research direction — not an automatic experiment queue

| Stage | Trigger and deliverable | Authority / limit |
| --- | --- | --- |
| E29 | Selected goal: one qualified seven-variable local trial and honest result. | ADR0405 completes the fixed-point precision observations: exact repeats but noncontraction191.923m/0.00494955m/s at arrival;4fresh evaluations/12arcs, importedP0 zero new calls. E29.29 resolved by E29.32 without rewriting original failed process. Qualify a better numerical representation before fitting; no unchanged replay or physical/gate change. |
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

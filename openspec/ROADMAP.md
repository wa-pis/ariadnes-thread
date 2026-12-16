# Ariadna — current roadmap

Updated: 2026-12-16. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.

## Current result and next step

[ADR0407](../docs/adr/0407-retain-contracting-constant-origin-observations.md)
completes the fixed-command constant-origin precision campaign on clean632f7bf:
6evaluations/18arcs/327.927090s owner, exact repeats,105protected paths and2294
checkout files unchanged, qualified independent audit and separate saved review PASS.
T0–T1 to T1–T2 differences contract. Arrival position disagreement improves from
36.363615m to5.671821m, velocity from0.000947380m/s to0.000143216m/s. Coast
velocity0.000247731m/s and arrival velocity still fail0.0001m/s; all position/mass
gates pass. No numerical consistency, arithmetic floor or target closure claim.
Actual delivered-target miss remains7353563.766m/20.460915m/s.

[ADR0406](../docs/adr/0406-test-constant-inertial-origins-for-precision.md) retains
qualification02:10435portable/42existing skips/462live,2450static checks and exact
40+3+1source transition. FirstQ1/admission failure/software attempts stay immutable.
[ADR0405](../docs/adr/0405-retain-partial-precision-and-complete-observations.md)
preserves the older noncontracting SSB ladder; it is not replayed or a truth reference.

[ADR0408](../docs/adr/0408-design-step-only-precision-continuation.md) accepts
one step-only successor design: halve T2 initial/max steps while preserving all
T2 tolerances, physical inputs and gates. Import saved T1/T2/repeats without
replay; qualify explicit T3 dispatch, native-Time accepted-step ceilings, actual
saved-domain/cold/native/full paths before two fresh T3/repeat evaluations.
E29.36 is design only; E29.37 qualification and E29.38 actual use remain unstarted.
If unsupported/noncontracting/still failing, isolate one fixed-entry coast before
segmentation. No fitting, free state corrections, quotas or automatic T4/P3.
Automation PAUSED; M3/task3.9 remain open.

## Conditional research direction — not an automatic experiment queue

| Stage | Trigger and deliverable | Authority / limit |
| --- | --- | --- |
| E29 | Selected goal: one qualified seven-variable local trial and honest result. | ADR0407 completes translated precision observations:6evaluations/18arcs, exact repeats and contraction, but speed gate still fails at coast/arrival. ADR0408 specifies step-only T3; implementation/qualification and retained use remain unstarted. No consumed replay, fitting or physical/gate change. |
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

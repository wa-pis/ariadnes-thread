# Ariadna — current roadmap

Updated: 2026-12-16. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.

## Current result and next step

[ADR0408](../docs/adr/0408-design-step-only-precision-continuation.md), E29.37,
qualifies explicit step-only T3 through the existing engine/campaign/independent
checker/CLI. Initial and maximum steps are half T2; all T2 tolerances, physical
inputs, gates and legacy admission remain unchanged. Authenticated saved T1/T2
rows import without native calls. Artificial native-Time histories verify accepted
step coverage and ceilings; reports separate cap activity and delivered-target misses.
[Qualification](../docs/adr/experiments/0408-step-refinement-qualification.json):
10521 portable / 42 existing historical skips / 486 live PASS; 2302 checkout files frozen; 3963.623824 s.
Global Ruff / strict OpenSpec / diff, artificial cold/native and actual saved-domain
static admission PASS. All prior attempts/evidence remain identifiable.

The scientific result is still [ADR0407](../docs/adr/0407-retain-contracting-constant-origin-observations.md):
T0/T1/T2 exact repeats and contraction, but coast/arrival speed disagreement
0.000247731/0.000143216 m/s fails 0.0001 m/s. Actual delivered-target miss
7353563.766 m / 20.460915 m/s remains. No accuracy, arithmetic-floor or closure claim.
E29.38 is unstarted: after the qualified push, explicit authorization and fresh
pinned admission, its only future fresh work is T3/repeat, two evaluations/six arcs.
No retained T3 or T0/T1/T2 replay, fitting or physical/gate change in qualification.
Required live tests include existing real SPICE parity; this is software eligibility.
If unsupported/noncontracting/still failing, isolate one fixed-entry coast before
segmentation. No free state corrections, quotas or automatic T4/P3.
Automation PAUSED; M3/task 3.9 remain open.

## Conditional research direction — not an automatic experiment queue

| Stage | Trigger and deliverable | Authority / limit |
| --- | --- | --- |
| E29 | Selected goal: one qualified seven-variable local trial and honest result. | ADR0407 retains contracting T0/T1/T2 observations; speed gates still fail. ADR0408/E29.37 implements and qualifies step-only T3 with unchanged T2 tolerances; E29.38 retained use remains unstarted and requires explicit authorization. No consumed replay, fitting or physical/gate change. |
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

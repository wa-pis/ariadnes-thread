# Ariadna — current roadmap

Updated: 2026-12-12. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.
[ADR0360](../docs/adr/0360-record-retained-physical-result.md) records E21.9:
complete observation/audit, but strict progress fails (quality ratio 0.0552188 <
0.25); terminal miss remains about 115,634 km and 5,013 m/s. E21 is consumed.

## Current diagnostic outcome and next work unit

[ADR0367](../docs/adr/0367-design-derived-sensitivity-report.md): design a separately
identified corrected report from the fixed original52 observations, retaining
original diagnostics and both failed audits. Independent audit reconstructs the
original observations and checks only new derived diagnostics; caps60/60/150 s.
[ADR0368](../docs/adr/0368-qualify-derived-sensitivity-evidence.md): implementation
and artificial cold qualification complete (208 targeted/8483 portable/413 live).
E22.8 remains separately reserved; no real report or numerical real audit ran.
[ADR0366](../docs/adr/0366-round-diagnostic-contrasts-once.md) qualifies artificial
arithmetic only. E22 numerical verification/M3 remain open; automation stays PAUSED.
See [active tasks](changes/refine-physical-trajectory/tasks.md) and
[recipe](changes/refine-physical-trajectory/design.md#e22-campaign-recipe).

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

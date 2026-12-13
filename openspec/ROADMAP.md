# Ariadna — current roadmap

Updated: 2026-12-13. Decision: [ADR0361](../docs/adr/0361-consolidate-research-and-test-sensitivities.md).

## Current objective and evidence

Deliver one physically consistent Moon-to-Mars finite-burn example. M3 remains
open. The ideal R1/R2 reference and interchange demonstration are delivered;
independent agreement for an ideal coast does not validate finite burns.

## Current result and next decision

[ADR0376](../docs/adr/0376-record-first-prospective-central-command-progress.md)
records E25: one admissible command pair in the fixed nominal model, with independent
proposal/result audits and saved-only Decimal90 review. Both actual blocks improve:
634.529 km and 0.0394063 m/s versus exact bracketing baselines. Terminal miss remains
115000.040 km/5013.402742 m/s; closure is false. The 99.3172% weighted-cost prediction
ratio is local model usefulness, not physical accuracy or success probability.
One solve/25 iterations, 3 objectives/9 arcs; 10.662106 s inside 420 s.

The nearest selected goal is demonstrated. The user subsequently resumed
five-minute automation for the remaining six-hour window, until 2026-12-12
18:05:31 Europe/Samara. [ADR0377](../docs/adr/0377-relinearize-native-targeting-with-central-jacobians.md)
fixes one native TRF campaign with fresh measured central Jacobians, addressing
the historical [TRF failure](../docs/adr/0307-diagnose-saved-xtol-stop.md).
E26.2 is qualified:127 targeted/8981 portable/413 live,Ruff and frozen full checks.
[ADR0378](../docs/adr/0378-record-bounded-native-central-targeting.md) consumes E26.3:
20-J cap,265 complete observations/795 arcs; independent partial audit PASS.
No optimizer return/selected command, paired replays or final resource verification;
closure=false. Best nonprobe observation94595.811km/4382.553498m/s is not adopted.
[ADR0379](../docs/adr/0379-return-and-confirm-one-native-continuation.md) is qualified:
189 targeted/9043 portable/413 live,Ruff and frozen full check PASS.
[ADR0380](../docs/adr/0380-record-confirmed-native-continuation.md) consumes E27:
status0/18-request limit,142 observations/426 arcs; genuine returned command,
exact replays/resources and independent complete audit PASS. Miss78046.377km/
4302.204227m/s, final500.432611kg. Both paired-seed blocks improve, final local
progress=false and closure=false. No further native continuation this window;
only substantive saved-evidence interpretation/method design until the original
18:05:31 Europe/Samara deadline. No fixed scientific condition is relaxed.

[ADR0381](../docs/adr/0381-test-the-saved-affine-command-model.md) selects the next
methodical question: does saved J9 at returned row126 predict a closing point
inside the original box? One bounded linear solve and an independent exact lower
bound make no physical reachability claim. On2026-12-13 the user authorized E28.2
implementation/artificial qualification and commit/push. E28.2 is qualified:
338 targeted/9186 portable/413 live/Ruff and frozen full checks PASS.
E28.2a corrects real E27 receipt binding and timeout ownership, qualified176 targeted/
9195 portable/413 live/Ruff and frozen full checks; all four earlier qualification
failures are retained. The user authorized one E28.3 on 2026-12-13 after this
qualification is pushed. Retained use is still unstarted; automation remains PAUSED.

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

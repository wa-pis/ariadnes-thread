# 0407 — Retain contracting constant-origin precision observations

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted — retain the measured result without numerical adoption
Implementation: complete observation campaign; verification complete; consistency gate failed
Scope / milestone: M3, E29.35; same fixed commands and delivered arrival phase
Base revision: `632f7bf74d4835a8f7f20b360eae529f7b17a397`, clean and frozen
Related OpenSpec: [tasks E29.35](../../openspec/changes/refine-physical-trajectory/tasks.md), [research requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes / Superseded by: none; completes the observation question in [ADR0406](0406-test-constant-inertial-origins-for-precision.md)

## Context and constraints

ADR0405's saved SSB ladder did not contract. ADR0406 qualified constant inertial
origins at the existing three arc starts, with unchanged SSB forces, controls,
physical inputs, canonical outputs, state/time/mass carries and scientific gates.
Corrected [qualification02](experiments/0406-fixed-origin-qualification-02.json)
passed before verified push and fresh request02 admission. The original Q1,
manifest-admission refusal and all software failures remain immutable.

This episode consumes T0/repeat, T1/repeat and T2/repeat once. No optimizer,
initializer, new SSB calculation, T3/P3, additional physical burn or resource quota.
Numerical gates remain 10 m, 0.0001 m/s and 1e-6 kg at all four boundaries.
Closure remains 1000 m / 0.01 m/s, separately from numerical consistency.

## Observations

The owner and maintained independent audit completed successfully, with no error:
6 evaluations, 18 attempted/completed arcs, 13 journal records, 327.927090 s owner
and 325.870981 s campaign time. All three profiles repeat exactly, including
states, mass, epochs, settings and origin ledgers. All 105 protected paths and
2294 checkout files stayed unchanged; final resources were verified.

Here d0 compares T0–T1 and d1 compares T1–T2. Values are differences between
calculations at the same commands, not distance from the mission target.

| Boundary | d0 position (m) | d1 position (m) | d0 velocity (m/s) | d1 velocity (m/s) | d1 gates |
| --- | ---: | ---: | ---: | ---: | --- |
| Departure ignition | 0 | 0 | 0 | 0 | Pass |
| Departure cutoff | 0.001145553 | 0.000246513 | 8.162718e-7 | 1.166749e-7 | Pass |
| Arrival ignition, after coast | 33.669752646 | 5.274428736 | 0.001600096 | 0.000247731 | Velocity fails |
| Arrival cutoff | 36.363614893 | 5.671821101 | 0.000947380 | 0.000143216 | Velocity fails |

All mass differences pass; maximum d1 mass difference is 2.336264515e-11 kg.
The declared contraction rule passes, but the coast and arrival velocity gates
still fail. Termination is `qualified-floor`: the qualified ladder is exhausted,
not a demonstrated arithmetic floor. No point consistency is established.
For context, saved SSB P1–P2 arrival disagreement was 191.922975 m /
0.004949547 m/s. Saved SSB comparisons remain diagnostics, not truth references.

Against the actual delivered-phase target, T2 misses by 7353563.765909195 m /
20.460915293766792 m/s. Final mass is 500.0020467714661 kg, only about 2.047 g
above dry mass. The native residual's older fixed target is not used for this
reported miss. Numerical contraction has not solved the command-selection problem.

## Options considered

- Prospectively qualify one further supported precision level at the same three
  arcs, then test the unchanged gates: current contraction supports this question.
- Introduce shorter computational coast segments: may improve conditioning, but
  inherited departure discrepancies must first be separated from local coast error.
- Multiple shooting: jointly adjust auxiliary node states and commands with full
  continuity constraints; defer until reliable segment propagation/conditioning
  evidence justifies the extra solver variables.

## Decision and rationale

Retain the complete result and the negative gate decision. The next smallest
question is whether one further supported, independently qualified precision
level preserves contraction and meets the velocity gate. No existing P3 or T3
qualification is implied; a prospective design/qualification must precede use.
Do not repeat the consumed T0/T1/T2 observations.

The user's checkpoint proposal is a valid future numerical/navigation approach.
A computational node carries position, velocity, epoch and mass from the actual
preceding endpoint. It cannot reset the state to a desired point or restore fuel.
For a coast diagnosis, compared calculations need one identical saved incoming
state, epoch and mass: the present whole-route profiles inherit different burn
endpoints. The first failing coast boundary alone cannot isolate the cause.
Any subsequent segmentation must qualify whole-route convergence. Applied course
corrections additionally require fuel and, in navigation, an estimated observed
state; they are not introduced by this experiment.

## Consequences and revisit conditions

M3 and task 3.9 remain open. No target closure, physical accuracy, derivative
adequacy, global feasibility, model adoption or continuous safety is established.
If a further supported level cannot qualify or contraction is lost, stop extending
that ladder and isolate the fixed-entry coast before choosing subdivision. No
unchanged replay, tolerance relaxation or physical-condition change is authorized
by this result. The current three-arc method and production defaults stay unchanged.

## Evidence and verification

- [Outcome](experiments/0407-fixed-origin-precision-outcome.json) and [exact evidence capsule](experiments/0407-fixed-origin-precision-evidence.zip): original 32 run files, request/owner/admission, 72 runtime sources, qualification and independent saved-row review.
- The maintained independent audit passed complete provenance, resources, counts,
  exact repeats, all-boundary gates and contraction checks. A separate 90-line
  stdlib saved-row review corroborates exact Fraction arithmetic, delivered-target
  misses and origin/epoch carries without rerunning the audit or scientific work.
- Software qualification remains 10435 portable, 42 historical skips and 462 live
  tests, global Ruff and strict OpenSpec validation. Runtime/tests are unchanged
  since that successful full run; this evidence-only stage checks facts, exact
  bytes, links, diff and strict validation without repeating pytest.

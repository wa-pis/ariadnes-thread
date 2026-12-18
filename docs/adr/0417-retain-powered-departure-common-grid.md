# 0417 — Retain the single saved powered-departure grid evaluation

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted — preserve the independently audited result
Implementation: E29.50 consumed; comparison and audit complete, localization unresolved
Scope / milestone: M3, E29.50; common elapsed TDB seconds within the lunar departure burn
Base revision: `a3a0bf162e9d255b10ea0ed98d39db7e523db3ad`, measured on a clean checkout
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [common-grid requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-localize-saved-powered-disagreement-on-a-common-time-grid)
Supersedes / Superseded by: none; records the result under [ADR0416](0416-design-powered-departure-common-time-grid.md)

## Context and constraints

[ADR0415](0415-retain-powered-departure-comparison.md) retained both exact
cutoff replays with no shared native interior keys. The authorized
question was whether the fixed saved grid could narrow the
ignition-to-cutoff bracket for a sustained local position separation
above 0.10 mm, with unchanged time and interpolation checks. The
[full E29.49 qualification](experiments/0416-powered-departure-grid-full-qualification.json)
and all 31 source-archive entries authenticated before evaluation.
The two histories contained 21,970 and 19,363 states. No new profiles,
queries to SPICE, dynamics evaluations, integration, or tolerance changes.

## Observations

One comparison processed 4596 epochs including two copied
native endpoints. One independent audit checked both endpoints and all
4594 strictly interior seconds. Time axes were admitted. The localization
result is `unresolved / no-recent-interior-below`.

| Grid classification | Interior epochs |
| --- | ---: |
| Below 0.10 mm | 2597 |
| Above 0.10 mm | 1889 |
| Unresolved | 108 |

Of the unresolved epochs, 107 screened intervals
overlap 0.10 mm; one at 4594 s lacks a four-node stencil. For samples
with full stencils, the largest timing/arithmetic bound was
3.383354 µm (limit 10 µm) and the largest combined
empirical screen was 6.775974 µm (limit 20 µm).
Both maxima occurred at 2742 s. No sample with a full stencil failed
either of those limits.

| Elapsed TDB s since ignition | Classification | Screened local T3 − T2 position norm (mm) |
| ---: | --- | ---: |
| 2610 | below | 0.088664778–0.099677373 |
| 2698 | above | 0.102038529–0.111335426 |
| 2699 | above | 0.101147386–0.112544605 |
| 2700 | above | 0.100050788–0.113965903 |

The first run of three successive above-level samples starts at 2698 s.
The last prior below-level sample was at 2610 s, 88 s earlier; all
87 intervening integer seconds
straddled the threshold in their screening intervals. There were
100 unresolved samples before the run in total.
The observed separation is not an accepted 2610–2698 s localization
interval: the maximum anchor gap is 4 s.

## Decision and rationale

Preserve the audited result and the original endpoint bracket
`[0, 4594.079032660] s` (exact cutoff `19268964063/4194304 s`).
The sampled above-level signal exists, but the fixed rule cannot narrow
the bracket. The sparse native equality evidence remains the two
endpoints. Do not equate this result with a first sampled crossing, a
continuous onset, or a continuous interpolation error bound. No retuning,
alternate grid or retry is authorized by this result.

## Consequences and revisit conditions

This is evidence about the numerical histories of one fixed burn.
It establishes no physical accuracy, target closure, mission safety, or
M3/task 3.9 completion. A tighter justified uncertainty model or a new
continuous-output method would require a separate design and decision.
No successor is queued; automation remains paused.

## Evidence and verification

- [Outcome](experiments/0417-powered-departure-grid-outcome.json) and [immutable evidence capsule](experiments/0417-powered-departure-grid-evidence.zip)
  retain the input pins, unmodified qualification, raw comparison,
  independent audit and command receipts. The audit ran in a separate
  process with the producer module and scientific imports blocked; the
  comparison and static admission also blocked scientific imports,
  native loads via ctypes and network access. The clock check hashed the
  already installed TudatPy extension as a file; it did not import it.
- Both retained runs exited 0 in 12.625
  and 7.446 s respectively. The frozen
  2349-file inventory and all pinned input/source bytes
  matched after execution. Comparison and audit record zero SPICE calls
  and zero integrations. An initial static preflight wrapper invocation
  omitted the positional CLI command and was refused with exit 2; no grid
  was evaluated until after corrected preflight passed. The refusal is
  retained separately inside the capsule.
- Facts, links, diff and strict OpenSpec were checked. No runtime source
  changed and pytest was not repeated. The evidence push skips automatic
  CI because its scientific workflow is outside this saved-only scope.

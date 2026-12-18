# 0419 — Retain the audited directional screen result

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted — preserve the audited unresolved result
Implementation: E29.53 consumed once; independent audit passed; localization unresolved
Scope / milestone: M3, E29; the 87 saved T2/T3 threshold overlaps at 2611–2697 s elapsed TDB
Base revision: `c077cdd546338c1653e7e526aad1fc1c14a1e66d`, measured on a clean checkout
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [directional-screen requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-refine-the-saved-departure-gap-with-directional-position-bounds)
Supersedes / Superseded by: none; records the result of [ADR0418](0418-design-directional-screen-for-saved-departure-gap.md)

## Context and constraints

[ADR0417](0417-retain-powered-departure-common-grid.md) left an 88 s gap
from the last below-level point to the first sustained above-level run.
The authorized question was whether the audited Cartesian position boxes,
expanded by the original empirical allowance, could supply a qualifying
anchor. The admitted [full E29.52 qualification](experiments/0418-directional-screen-full-qualification.json)
and source evidence were unchanged. The 0.10 mm level, 10 µm
timing/arithmetic limit, 20 µm empirical limit and 4 s anchor rule
all stayed fixed.

## Observations

One cold refinement and one separate cold audit completed. The auditor
checked all 87 updated screens and 4594 merged labels with the producer
blocked from import. All 87 widths decreased by 0.180403–0.506492 µm.
All 87 still contain the threshold. In particular, none of 2694–2697 s
is certified below, so none can anchor the sustained above-level run at
2698–2700 s. The last below-level sample remains 2610 s; 88 s exceeds the
4 s limit. The merged labels are unchanged: 2597 below, 1889 above and
108 unresolved, of which 100 precede the first sustained run.

## Decision and consequences

Keep the original ignition-to-cutoff bracket
`[0, 19268964063/4194304]` elapsed TDB seconds.
The screen narrowed every targeted interval, but cannot localize the
crossing under the fixed rule. No sampled first crossing, continuous
onset, physical acceptance or safety claim follows. Do not retry,
retune, substitute a later run or queue a successor. M3/task 3.9
remains open; automation remains paused.

## Evidence and verification

The [outcome](experiments/0419-directional-screen-outcome.json) and
[immutable evidence capsule](experiments/0419-directional-screen-evidence.zip) bind the input
hashes, exact bounds, full classification sequence, witness, audit and
process records. The first static preflight exited during argument
parsing because its wrapper dropped the command word. The failure is
retained; the corrected static admission passed before the sole
refinement attempt. It ran no scientific evaluation.

No SPICE, integration, interpolation, runtime changes or tolerance
changes. Links, evidence, diff and strict OpenSpec were checked.
Pytest was not repeated because runtime and tests were unchanged.
CI was skipped for this evidence commit because the workflow loads SPICE.

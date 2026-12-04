# 0316 — Measure the fixed angular responses once

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted; executes the existing ADR0314 contract
Implementation: E12 completed once, with one independent saved audit
Verification: six objectives,18 arcs, replay and arithmetic gates pass
Scope / milestone: M3 exploratory finite responses; no optimizer or F18 adoption
Base revision: `cd77e7e67a152abca7285ad588915de27260a887`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-compare-fixed-first-burn-angular-secants), [design](../../openspec/changes/refine-physical-trajectory/design.md#first-burn-angular-secants-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

[ADR0315](0315-qualify-angular-secant-worksheet.md) qualified the fixed six-row
axis1 experiment on49 manufactured methods. The physical question from
[ADR0314](0314-compare-one-angular-secant.md) is whether its signed finite
responses differ between saved H and H/4, and how the preregistered quarter
column describes two retained E6 directional responses. It is not a test of
true derivative accuracy or a replacement optimizer run.

## Options considered

- Retune the solver or repeat E6: reject; neither is needed for this question.
- Execute the admitted six rows once and independently audit saved arithmetic:
  selected, with the qualified sources, fixed inputs and unchanged limits.
- Add another axis, scale or physical repeat: defer until a separately justified
  next contract; this result does not authorize an automatic extension.

## Decision and rationale

Fresh file-based admission authenticated the0315 manifest and sources,0306/0310
raw inputs, exact six-row plan/control/hex words, scenario/reference/all physical
sources, five named source pins, pinned Conda records and15 physical resources
(13 kernels and two harmonic files). Independent prelaunch review passed.
Qualified native runtime/environment equality was checked before propagation.
No initial/target state, epoch, vehicle, model, phase/plane or numerical tolerance
changed. The six fixed rows were executed once:81,83,-H,+H/4,-H/4,81, with only
axis1 varying. H=7.205356965456211e-05rad; actual signed offsets,
span words and all metrics are retained. The wrapper and observer preserve
cleanup ownership; parent OS finalization is not preemptible.

The episode completed6 objectives/18 attempted and completed arcs in
15.420748333s physical and15.613771917s observed external time,
below120s/180s. The separate Decimal60 audit ran once under the unchanged60s
guard, observed0.067271709s. All replay81/83 and first-to-last
position/velocity/mass differences were exactly zero. Native and audit process
groups were absent after return, first errors null, sources/inputs/resources
unchanged. Complete logs include the239-byte native stderr; it is retained,
not discarded. Independent result review verifies this saved evidence.

## Observations

At full H the positive one-sided secant exactly reproduces the saved forward
column, as expected from the exact83 replay. The backward and cross-baseline
secants differ. At H/4 even the positive one-sided secant differs from the old
column. The cross-baseline response contrast between H/4 and H, multiplied by
the fixed signed p1, is[-226.043,-752.730,1064.834]m and
[-0.132366,0.123208,0.077553]m/s. These are finite-response comparisons;
they are not derivative uncertainty or integration-error bounds.
The affine-zero remainder is nonzero at both spans; all signed scaled/SI
vectors, actual offsets, units and first-new-baseline cost bindings are saved.

The preregistered replacement of ONLY column1 by Dquarter improves both retained
E6 discrepancy norms, with the other five columns fixed:

| E6 scale | Position discrepancy, old → hybrid (m) | Velocity discrepancy, old → hybrid (m/s) |
| --- | --- | --- |
| 1 | 7782.914203 → 3499.600377 | 1.157993207 → 0.868991385 |
| 1/4 | 7470.939814 → 3708.410265 | 1.154535106 → 0.872549784 |

Its predicted scaled cost slope changes from-25627705.836464 to
29699816.665660 at scale1. This changes the earlier sign disagreement, but
the directional discrepancy remains substantial. E6/E9 informed the axis and
the same E6 observations are reused, so this is explanatory readback rather
than held-out validation or a selection of a solver Jacobian.

## Consequences and revisit conditions

This fixed comparison shows span-dependent finite responses and partial
explanatory improvement from one column. It does not distinguish nonlinearity,
truncation or deterministic integration error, prove a true derivative, identify
a faulty column, or establish a minimum/infeasibility. No optimizer continuation,
new command pair, independent dynamics, physical accuracy,99% or mission safety
claim follows. The baseline remains115634569.63873115m /
5013.442148329756m/s, mass600.5947859206228kg;
mission closure1000m/0.01m/s is still unmet.

Next, use saved results/source only to define the smallest remaining diagnostic
question and its measurable contract. No automatic second angle, scale or new
physical run follows. Keep model and scientific tolerances fixed; any genuine
user choice triggers an automation pause.

## Evidence and verification

[Result](experiments/0316-angular-response-result.json) and
[immutable raw inputs, sources, admission, logs, metrics, audits and reviews](experiments/0316-angular-response-evidence.zip)
retain the complete once-only episode. Independent Decimal60 saved arithmetic
passed under1e-7+1e-12*abs(expected) before SI, scaled-cost0.001 and unchanged
replay gates; it is independent arithmetic verification, not independent dynamics.
Actual receipt/cleanup and postrun hashes passed. [Documentation verification](experiments/0316-doc-verification.json)
records CRC/manifest/source/input pins, links/anchors, protected history, legacy,
diff and strict OpenSpec. Applicable Ruff passes; runtime/tests/CI/dependencies
are unchanged, so successful E11/earlier experiments and portable/live pytest
were not repeated. Automation remains ACTIVE; F18/strict M3 stay open.

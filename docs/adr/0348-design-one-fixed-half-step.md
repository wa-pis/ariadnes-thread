# 0348 — Test one fixed half-chart step before rebuilding the model

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted for E21 design
Implementation: not started; E21.1 source/metadata/documentation only
Verification: source facts, independent scientific and exact-draft review; no numerical test
Scope / milestone: M3; one fixed-step local-model-usefulness question
Base revision: `27674ed80aa1ee9792be0d7827cc112818c9613b`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-fixed-half-chart-step-without-changing-the-model-or-gates), [recipe](../../openspec/changes/refine-physical-trajectory/design.md#one-fixed-half-chart-step-comparison-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; extends ADR0347 without rewriting prior evidence/methods

## Context and constraints

The user requests the proposed next step and then re-enables automation. Select
a complete minimal design now, with routine manufactured implementation allowed
after verified commit/push; new real calculations remain reserved explicitly.
[ADR0347](0347-record-saved-model-discrepancy.md) already finds velocity improvement
overpredicted and opposite position gap, defects on both saved legs and unchanged
ratio0.05530040252850649<.25. These observations are copied. The unique derivative,
force, nonlinearity or deterministic numerical cause remains unassigned.
Do not repeat E20/E19, retune .001/.25/block/1000m/.01m/s or change physical inputs.

## Options considered

- Increase iterations on the same surrogate: reject as an evidenced remedy; the
  old solve already returned successfully while model/nominal agreement failed.
- Rebuild all derivatives or change numerical profiles: defer. Larger study;
  the saved discrepancy does not uniquely select a derivative or accurate profile.
- Adaptive backtracking/trust-region framework: defer; adds state and many new
  points before the simplest reduced-step observation is established.
- One fixed alpha1/2 chart midpoint, then unchanged actual validation: select.
  It needs no optimization or B refit and has a falsifiable existing-gate outcome.

## Decision and rationale

The linked recipe is authoritative. Freeze exact old x0/x1/B/box/Cp/context and
construct each midpoint with exact rational arithmetic and one nearest-even
binary64 rounding, preserving identical words and defining exact-zero behavior.
Regenerate coupled controls, recompute actual_delta from emitted words, and audit
strict domain/box/novelty including E19.3x1 and original Decimal60 prediction.
A half parameter displacement need not halve physical burn durations, remain
novel after rounding, or satisfy actual progress; no exemption or repair is added.
Alpha1/2 is a predeclared engineering probe, not an optimal radius/error bound.

[Primary Ceres explanation](https://ceres-solver.readthedocs.io/latest/nnls_solving.html#trust-region-methods)
uses actual-versus-predicted reduction to control step extent.
[Pinned SciPy1.17.1 helper](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_lsq/common.py#L205-L227)
likewise adjusts a radius from that ratio. These support examining step size when
local prediction is poor; they do not prove this half-step works, prescribe our
factor/old acceptance threshold or transfer convergence guarantees to frozen B.
No Ceres/new solver or adaptive radius policy is adopted.

Source inspection shows old v5 diagnostics/auditor/trial require a real SLSQP
return. A deterministic constructor must not fake that provenance. Use a distinct
small fixed-step-v1 method/schema path across connected consumers, while retaining
unchanged numerical/physical helpers where compatible and independent audits.
Do not introduce a generator framework or weaken historical v5 readers.

For the later step-only comparison, add an explicitly named exact SI+scaled
baseline-word comparability premise before candidate dispatch. A mismatch means
inconclusive after baseline-first only, not failure of unchanged physical replay
limits10m/.0001m/s/1e-6kg. Independent audit validity, nominal usefulness, actual
joint progress, nominal closure and physical accuracy/safety remain separate.
Preserve signed component/block differences; omit error-order/ratio-ordering or
per-column causal diagnostics that the one-point question does not need.

## Consequences and revisit conditions

This can falsify usefulness of one smaller command under the existing nominal
model. It cannot prove a true derivative, monotonic improvement, existence of a
mission solution, convergence, numerical order, physical accuracy or safety.
If rounded construction/domain/novelty/prediction/comparability fails, retain the
specific refusal/partial evidence and stop without another alpha. The ordinary
full-result audit only follows complete timely comparable three-row data.
A later real result or refusal requires a new scoped scientific choice before
another point/model/profile; no automatic quarter-step or repeated experiment.

Automation ariadna-m3 is ACTIVE every5min for routine design/manufactured work,
with foreground ownership and stop on required user participation. Exact real
execution is reserved after qualification commit/push and explicit authority.
OpenSpec config's stale dated paused-status sentence is replaced by a pointer to
CURRENT_STATE/latest user instruction; scientific execution gates are unchanged.

## Evidence and verification

[Source/word facts](experiments/0348-source-facts.json) retain25 source anchors,
complete0344 member identities and16 metadata/word joins; the
[independent scientific review](experiments/0348-scientific-review.json),
[independent exact-draft review](experiments/0348-draft-review.json) and
[document verification](experiments/0348-document-verification.json) bind the recipe,
WHEN/THEN scenarios, references/anchors, protected history/runtime/legacy/config,
sole active change, CURRENT length, diff and strict validation.
No genuine/model/midpoint/control/delta/cost/ratio/audit scientific arithmetic,
scientific imports, tests, resource-content reads, SPICE or integration occurs.
Runtime and old successful qualification suites are unchanged and not rerun.
E21.2 will qualify the complete affected artificial path under inherited60s
guards; later E21.3 retains constructor60/audit60/3objective9arc120physical180external/
complete-only result-audit60 budgets and every inclusive readback/late/cleanup gate.

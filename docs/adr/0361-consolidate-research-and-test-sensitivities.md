# 0361 — Consolidate research and test the full response model

Date: 2026-12-10 (Europe/Samara)
Decision status: accepted for prospective E22 planning and workflow
Implementation: documentation/process rules complete; E22.2 and E22.3 pending
Verification: documentation checks and independent design review; no scientific execution
Scope / milestone: M3; sensitivity diagnosis and maintainable research execution
Base revision: `b11a42e9bea90b462d30682a027a0338f9508a6b`, initially clean pushed dev
Related OpenSpec: [proposal](../../openspec/changes/refine-physical-trajectory/proposal.md), [design](../../openspec/changes/refine-physical-trajectory/design.md#e22-campaign-recipe), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-check-all-six-command-sensitivities-in-one-bounded-campaign)
Supersedes / Superseded by: none; completed experiment contracts/evidence remain historical; these workflow rules govern future E22 work

## Context and constraints

The user accepts the critical review and asks to correct the process through
OpenSpec and related project practices. [ADR0345](0345-design-saved-model-discrepancy.md)
identifies hybrid B as five forward columns plus one H/16 secant, not a verified
Jacobian. [ADR0344](0344-record-position-reserve-comparison.md) and
[ADR0360](0360-record-retained-physical-result.md) record quality ratios about
5.53% and 5.52%; halving the step did not meet the unchanged 25% policy.
[ADR0353](0353-record-fixed-step-parent-import-failure.md) records the real parent
import failure missed by artificial tests. Thirteen commits from half-step design
to result supported about 11.21 s of final physical work. This is evidence of
process overhead, not a measurement that all validation was unnecessary.

## Options considered

- Add another alpha probe and per-wrapper ADR chain: reject as the next work unit.
- Change stack, remove bounds or weaken scientific gates: unsupported by evidence.
- One all-six sensitivity study, shared execution/recovery path, short current
  plans and full cold-process qualification: select. More native evaluations than
  a single direction, but one coherent question about the complete matrix.

## Decision and rationale

The linked recipe freezes baseline, physical context, two existing numerical
profiles and all input-derived step sizes before native execution. It plans
26 rows/profile, 52 total/156 attempted arcs, two spans per axis. The nominal and
tighter profiles are compared rather than choosing a favourable result afterward.
Predeclare repeated historical controls as replay evidence. Report actual-offset
signed secants and span/profile/B differences with independent arithmetic checks.
No new B or candidate is accepted automatically; derivative truth, numerical
error bounds, physical accuracy and existence of a feasible mission remain open.

New physical/native/preparation/audit/total budgets are 1200/1320/120/60/1800 s.
The measured six-row tighter workload in [ADR0319](0319-measure-profile-sensitivity.md)
provides the planning basis, not a guaranteed bound. Consumed E21 budgets are not
changed. The current commit is planning-only; E22.3 is explicitly reserved after
complete E22.2 qualification. Automation remains PAUSED.

Consolidate administration into one maintained path. A future complete saved
artifact can be independently admitted after a later administrative failure only
with complete identity/count/clock evidence; the failed process remains failed.
Test this through the same actual cold subprocess path with synthetic evaluators.
Existing E21 chains and claims are never retroactively promoted or reused.
Routine repair within this contract does not need another scientific ADR/grant.

The [Ceres derivative guidance](https://ceres-solver.readthedocs.io/latest/derivatives.html)
explains the dependence of gradient methods on derivative quality; its
[trust-region description](https://ceres-solver.readthedocs.io/latest/nnls_solving.html#trust-region-methods)
uses actual/predicted reduction to control step extent. These motivate checking
sensitivities before a later iterative solver decision. They do not validate B,
our finite differences, E22 budgets, or a switch to Ceres.

## Consequences and revisit conditions

Working files contain the active plan and a historical-anchor index. Four exact
same-directory snapshots preserve all old text and relative links. All 37 old
unchecked tasks stay visible and unresolved; current task 3.9/M3 cannot disappear
through reorganization. Old current-status prose has historical scope only.
This shrinks the normal reading path without modifying scientific records.

The study can reveal scale/profile dependence without uniquely diagnosing it.
After evidence, specify a held-out response criterion before model/solver adoption;
no arbitrary 10% Jacobian gate or automatic iteration policy is invented here.
A refusal or failed run is retained once. Any change to the grid, physics, gates
or further native budget is a new scientific decision, not an administrative retry.

## Evidence and verification

Documentation-only: verify snapshots against base Git bytes, every historical
heading anchor, all unresolved task entries, local links, protected scientific
history/runtime/legacy, independent scientific/process review, diff and strict
OpenSpec. No pytest, scientific arithmetic, grid generation, resource query,
SPICE, propagation or optimization was run. Existing source/test qualification
is not repeated. [Verification record](experiments/0361-document-verification.json).

Snapshot SHA256 identities:
- `openspec/ROADMAP.history-through-e21.md`: `5a91589b8e31b739947c938355a8613a49362effbd2adf258617e28281f76689`
- `openspec/changes/refine-physical-trajectory/proposal.history-through-e21.md`: `7029de36f4090fa405c02d44d5ee07a707952165871d542373c281c13989341c`
- `openspec/changes/refine-physical-trajectory/design.history-through-e21.md`: `df7af888a386ab827e037959b4cea1f1804471cb349e8995ec8d5cc3c7f9b460`
- `openspec/changes/refine-physical-trajectory/tasks.history-through-e21.md`: `d01821b5298e6b74a90374e9c78db5e7924477961d7051cd1bb98b2dcf74b239`

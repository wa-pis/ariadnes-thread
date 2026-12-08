# 0343 — Qualify the position generation reserve on manufactured data

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted for manufactured qualification only
Implementation: E19.2 coherent v5/diagnostics-v3 source cohort complete
Verification: 194 manufactured tests in 14 groups PASS; no real-data run
Scope / milestone: M3; E19.2 under ADR0342
Base revision: `a2c69356c2004cf6abbd948292c6ec7aa308ab4c`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-generate-with-a-position-reserve-without-relaxing-admission), [recipe](../../openspec/changes/refine-physical-trajectory/design.md#position-generation-reserve-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; implements ADR0342, preserves all prior evidence

## Context and constraints

The user expressly authorizes E19.2 implementation and manufactured tests,
without SPICE, physical integration or E19.3. Reuse the authenticated E18.2
research cohort; extract only its 33 Python sources and two metadata files.
No saved real model, candidate, prediction or input trace is extracted or evaluated.
Public runtime/tests/CI/dependencies and moon_to_mars.py remain unchanged.

## Options considered, decision and rationale

Implement [ADR0342](0342-design-position-generation-reserve.md) in the existing
producer, independent auditor, trial and caller. A new search framework, new
physics, retuned objective or a relaxed final gate is unnecessary. The only
optimization change is subtraction of the fixed binary64 rho from the existing
normalized position callback, after its original block operation order. The exact
policy string is `0.00000001`; its float/hex and the two recipe identities are
source-bound. Objective, velocity and analytic Jacobians remain unchanged.

A finite original P0/Cp below rho refuses before dispatch, retaining solve-input
arguments; equality is allowed. The same guard protects direct solver and ready
readback paths. Zero starts inside the original box, intentionally outside the
new inequality. One SLSQP call retains ftol1e-10/maxiter100; no repair, restart,
target adjustment or additional iteration budget is introduced.

Final Decimal60 B*actual_delta readiness retains both block nonincrease and the
strict old decrease>.001, with every original word/box/domain/mass/novelty gate.
Mapped normalized position gain and target attainment use internal Decimal60
operands and frozen original Cp, including first-baseline reanchoring. They are
truthful diagnostics, not another admission threshold. A rounded command can
lose the target and still pass old gates; equality never claims positive reserve.

Capture bounded final_candidate before candidate validation, and final_prediction
before prediction readiness. Preserve available snapshots through later refusal;
missing stages stay explicit. Raw diagnostics completeness still means complete
model/arguments/return observation, which can truthfully coexist with refusal.
Ready additionally requires both final snapshots, exact readback and all old gates.
Independent audit checks the new fields and both baseline diagnostics separately.

The coherent cohort uses proposal/audit/trial-v5, diagnostics-v3 and source-contract-v3,
with model-v1 and all physical/scientific constants unchanged. Contract recipes,
source roles, callers and manufactured fixtures migrate together. The final
qualification binds all 35 Python sources and two metadata files; the contract
binds 32 core sources without a caller/hash cycle. No public API or dependency
was added.

## Consequences and revisit conditions

This qualifies the implementation on manufactured inputs, not the numerical
suitability of rho for the saved real problem, real feasibility, actual joint
progress, target closure, physical accuracy, M3 or safety. A priori headroom is
not a proven rounding bound or a guaranteed retained reserve. E19.3 remains
unstarted and needs its later explicit execution instruction after this
qualified commit/push; automation remains PAUSED. No threshold or method is
automatically changed after a failure.

## Evidence and verification

[Qualification result](experiments/0343-position-reserve-result.json),
[immutable sources, patch, logs and independent reviews](experiments/0343-position-reserve-evidence.zip)
and [document verification](experiments/0343-document-verification.json) retain:

| Group | Tests |
| --- | ---: |
| Independent proposal/result regression | 21 |
| Administrative caller and injected processes | 30 |
| Raw diagnostics producer / auditor | 12 / 22 |
| Word construction / independent feasibility | 21 / 11 |
| Joint-policy / constrained-proposal checks | 9 / 6 |
| Manufactured archive authentication | 5 |
| Proposal/model regression | 16 |
| New independent reserve producer / auditor | 10 / 9 |
| Trial mapping / injected physical boundary | 15 / 7 |
| **Total** | **194** |

One final source-frozen connected qualification passes under its unchanged 60 s
parent guard in 11.596289540990256 s; all 14 child groups pass their existing
60 s guards. Pre/post 35-source/two-metadata identities agree. Saved independent
review verifies counts, logs, receipts, argv, pins and the post-run observation
that all 15 parent/child process groups are absent. The unchanged successful
application/live suites are not repeated because public runtime/tests/CI and
dependencies are unchanged and this instruction excludes SPICE/integration.

Independent expanded rational polynomials verify the constant shift and unchanged
derivatives; a coupled strictly convex toy has the unique interior optimum
z=(-1/6)^6 and exercises installed SLSQP. Separate exact-rational signs and
ordered Decimal60 string oracles cover target attainment, target loss after
rounding, equality and one-word worsening. Forged rho/arguments/flags, old schemas,
unsupported/equality baselines, snapshots, source/caller/receipt/time/cleanup and
partial cases are covered. An import blocker denies actual mission/Tudat/SPICE
packages; physical adapters are fabricated.

Development observations are preserved rather than hidden: the old projection
refusal test's zero position baseline now correctly refuses before dispatch, so
a supported nonzero-baseline/zero-response toy restores its original later-path
purpose. The initial rational oracle rounded once instead of following mandated
intermediate Decimal60 rounding; its preimage/logs and exact-order correction are
retained. Source review found a missing supported-baseline check in standalone
ready validation; the guard and an explicit regression test fix it. No scientific
tolerance was relaxed. Source, focused and final qualification evidence remain
separate; no successful final qualification was repeated.

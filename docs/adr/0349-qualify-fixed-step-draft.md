# 0349 — Qualify the fixed half-step arithmetic draft

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted for this bounded artificial implementation unit
Implementation: arithmetic draft complete; full E21.2 integration incomplete
Verification: 40 artificial methods/3 groups PASS; source review/Ruff/strict/document checks
Scope / milestone: M3; E21.2 first bounded unit under ADR0348
Base revision: `845a7f29486821da858b210b0d080d964e1230e8`, pushed dev
Related OpenSpec: [recipe](../../openspec/changes/refine-physical-trajectory/design.md#one-fixed-half-chart-step-comparison-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and v5 readers unchanged

## Context and constraints

ADR0348 authorizes routine artificial implementation after its verified commit.
The fixed generator needs exact midpoint words and coupled commands before the
separate authenticated proposal/trial/caller path can be qualified. Build this
coherent arithmetic unit first; do not claim the entire E21.2 task is complete.
No saved-real-data midpoint/prediction/audit, resources, SPICE or propagation.

## Options considered

- Rewrite mapping/prediction in a new abstraction: reject; existing frozen helpers
  already encode their required operation order and policies.
- Pretend the old SLSQP proposal is a fixed constructor: reject false provenance.
- Small internal draft plus independent arithmetic verifier: select; no native
  entry point or solver framework, all subsequent authentication remains explicit.

## Decision and rationale

The archived constructor uses exact Fraction midpoints with one binary64 rounding,
preserves identical words/signed zero, regenerates controls using the pinned0344
command helper, computes actual_delta/z from emitted words and reuses the original
Decimal60 prediction. Strict box/domain/mass/novelty gates include both endpoints.
The separate verifier reconstructs midpoint rounding with integer quotient/remainder
and bit assembly, using only the pinned independent auditor for controls/prediction.
It imports no producer numerical helpers. Both arithmetic oracles operate only on
manufactured operands here. All draft packets explicitly have native_ready=false;
the exact draft schema rejects invented solver/authority fields. A draft does not
authenticate source inputs or substitute for a native-admissible audited proposal.

## Evidence and verification

[Result summary](experiments/0349-fixed-step-draft-result.json),
[evidence capsule](experiments/0349-fixed-step-draft-evidence.zip) and
[document verification](experiments/0349-document-verification.json) retain sources,
independent review, concrete remaining adapter plan, tests and both guarded attempts.
The final source-frozen suite passed40 methods: constructor16, independent verifier16,
connected8, including256 manufactured finite-word pairs and independent dyadic
controls/cost expectations. Ties-even/signed zero/subnormal/extreme/coupled durations,
actual-delta rounding, strict box/domain/mass/novelty, positive-cost block tradeoffs,
diagnostic-only rho, word/schema forgeries and source-pin failures are covered.
Nineteen sources frozen; inclusive qualification0.406242375029251s<60; raw returned/
stored receipts agree, readback/late veto and both process-group absence observations
pass. The scientific/native import blocker recorded zero attempts.

Attempt01 failed during isolated module loading before unittest execution; full
stderr/process and old wrapper/pin bytes remain. The corrected explicit preload
and missing-result readback handling were qualified in fresh attempt02. No physical
model, command input, scientific threshold or real experiment was changed/retried.
A source-review finding corrected a block test so its total reduction is positive
while the selected block worsens; this now independently tests the block gate.
Ruff uses --no-cache. Public runtime/tests/CI/dependencies remain unchanged, so old
successful public/archived cohorts were not repeated. Strict validation and local
links/history/legacy checks accompany this unit; no real command was computed.

## Consequences and revisit conditions

Full E21.2 remains unchecked: authenticated fixed-step proposal/diagnostics/audits,
raw/source identities, trial/caller method branches, pre-candidate exact-baseline
comparability stop, complete-result diagnostics and their full artificial guarded
qualification remain. Continue this ordinary scope under ACTIVE five-minute
automation without duplicating this qualified unit. E21.3 still requires its
explicit post-qualification execution boundary. No feasibility/convergence/target,
physical accuracy, M3 completion or safety result follows from these artificial tests.

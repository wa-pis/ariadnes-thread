# 0356 — Qualify retained-proposal audit admission

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted within ADR0355
Implementation: E21.5 complete; E21.6 not run or authorized
Verification: complete32-method artificial cohort PASS;34 frozen files; independent source and draft review
Scope / milestone: M3; retained E21.3 proposal, audit-only adapter
Base revision: `b6fdda3d1a122de569f323ee026e4d034a04a143`, clean pushed dev throughout qualification
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-fixed-half-chart-step-without-changing-the-model-or-gates), [design](../../openspec/changes/refine-physical-trajectory/design.md#retained-admission-qualification-outcome-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; implements [ADR0355](0355-design-retained-fixed-proposal-admission.md), preserves all earlier evidence

## Context and constraints

The user requests E21.5 implementation/artificial checks only, no E21.6, SPICE or
integration. Original0353 construction remains consumed and its failed parent,
claims, receipts and ready proposal remain immutable. No genuine proposal is
admitted or independently evaluated in this stage.28 legacy sources match0354.

## Options considered

- Change ordinary prior-completion/native readers or repeat construction: reject;
  outside ADR0355 and the user's scope.
- Add one metadata verifier and a narrow audit-only controller: select. Reuse
  unchanged phase entry, guard, caller predicates and independent auditor sources.

## Decision and rationale

retained_evidence.py authenticates the closed65-member capsule, strict JSON/types,
source28/scientific16/input12 maps and all original producer/claim/receipt/negative
completion/tool/summary joins. It follows fixed member mappings, never historical
absolute paths. It checks hashes and metadata only, not proposal mathematics.

retained_adapter.py separates prepare, audit and finalize. Explicit source checks
precede legacy helper imports; real execution requires pinned isolated Python,
clean pushed dev and exact31-source equality with this tracked qualification capsule.
Preparation preserves false producer completion/native/scientific-admission flags.
Audit re-authenticates the prepared record before atomically consuming its canonical
claim. Only unchanged fixed_entry proposal-audit under run_saved can be dispatched.
Its pending completion is not final admission. Finalize rechecks the exact57-pin
cohort, full claim/argv/raw/stdout/guard/source joins, actual process absence, closed
external tool observation/output and original audit deadline. An artificial-mode
clock cannot finalize a real record. Metadata preparation and audit retain separate
inclusive60s ceilings; the latter includes external finalization, with no reset.

Claim namespace is fixed across authorities and output roots. The real path also
checks reachable Git history, including deleted versions, for
`docs/adr/experiments/NNNN-retained-audit-result.json`, schema
`ariadna-retained-fixed-audit-outcome-v1`, keyed by capsule_sha256/proposal_sha256.
Any matching recorded outcome blocks another attempt even after local claim loss;
unknown matching-family schemas stop for review. A future E21.6 must retain such a
record for every attempted claim, including failures, plus actual finalizer outer
exit/output and any late/caller-error veto. This remains a local/Git replay guard,
not a distributed or deletion-resistant ledger. No such real outcome/claim exists here.

The new fixture contains artificial operands and archived source copies only.
A guarded byte writer substitutes the auditor; even a test packet with audit PASS
fields is manufactured metadata, not numerical admission. Fresh isolated workers
have no dependency preloads or workbook search-path insertion. Import/function/file
blockers report zero final forbidden attempts. No constructor, numerical auditor,
genuine operand/resource read, native objective, SPICE or integration runs.

## Evidence and verification

[Summary](experiments/0356-retained-admission-result.json),
[capsule](experiments/0356-retained-admission-evidence.zip),
[independent draft review](experiments/0356-draft-review.json) and
[document verification](experiments/0356-document-verification.json) retain the
31-file controller cohort, two fixture/test files and qualification driver:34 files
frozen before and after the final complete run.32 methods/3groups PASS in
13.532202958s; unchanged monotonic guard exits0 in13.591380458s<60, with identical
returned/stored receipt, final stdout and absent process group. Its budget covers
startup/imports, complete cohort, source readback, result write and final exit;
subsequent root retention/documentation is outside that test receipt.

Checks include resealed corruption/duplicate/nonfinite/boolean/source/raw/config/
authority/error-class failures, preserved negative completion, source mutation during
admission, forged prepared/final evidence, aliases, claim relocation/reuse, Git
history despite claim deletion, malformed receipts, failed/missing/partial/late
responses, actual outer exit/output, final deadline and cleanup. Cold workers retain
actual subprocess observations and explicitly false native flags.

Initial source review identified six admission/finalization boundary defects; all
are addressed and regression-tested, with independent final source review PASS.
Two development observations are retained: missing protocol dependency before the
manufactured denylist (fixed common bootstrap), and an overbroad test blocker on
the source-only measured-module loader (narrowed without allowing scientific calls).
Transient development case directories were cleaned by TemporaryDirectory; retained
notes are observations, not invented frozen receipts. The focused development32
passes and final complete frozen cohort are distinguished in the capsule.

Ruff on new sources and unchanged public src/tests, strict OpenSpec, local links,
scoped diff/protected history and legacy identity are checked. Public runtime/tests/
CI/dependencies remain unchanged; public portable/live and old mathematical suites
are not repeated under ADR0355's artificial-only scope. No scientific formula changes.

## Consequences and revisit conditions

E21.5 is qualified artificially; E21.6 needs a later explicit instruction and fresh
audit-only authority after this commit/push. No real grant, canonical claim,
preflight or saved proposal audit is created. Automation stays PAUSED; E21.3 remains
incomplete. An eventual audit PASS still proves proposal evidence only and grants
no native continuation, physical accuracy, target/M3 closure or mission safety.
Changed sources/inputs/failure class or a consumed audit need separate review.

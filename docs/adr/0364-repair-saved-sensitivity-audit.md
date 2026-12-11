# 0364 — Repair and separately audit saved sensitivity evidence

Date: 2026-12-11 (Europe/Samara)
Decision status: accepted
Implementation: complete and qualified; saved-data audit pending
Scope / milestone: M3; E22 saved evidence, no additional physical evaluation
Base revision: `010af72816add2a7f58f1358741993b760e48741`
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e22-saved-only-audit-repair), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-qualify-the-actual-execution-path-and-recover-persisted-artifacts)
Supersedes / Superseded by: none; original failed audit and consumed grants remain unchanged

## Context and constraints

[ADR0363](0363-record-sensitivity-audit-refusal.md) retained the complete native
52-row/156-arc collection and an independent audit refused at frozen-plan metadata.
The producer correctly assigns historical nominal observations only to nominal
rows; the auditor omitted that condition. The user now authorizes fixing the
checker, qualifying the actual populated-history path, then one saved-only audit,
with documentation, commit and push. No new propagation is needed or authorized.

## Options considered

- Repeat the physical collection: reject; all observations are saved and the
  localized defect is in audit metadata.
- Edit the original claim, source pins or clock and invoke the old audit again:
  reject; this would rewrite provenance and extend a consumed campaign.
- Correct the independent checker and introduce one explicit archive-audit entry:
  select. Shared receipt validation and the existing process watchdog avoid a
  second validation framework or another historical executable adapter.

## Decision and rationale

Fix only nominal-history matching. Use producer-generated plans in regression
fixtures with baseline, probe and duplicate historical observations, including
full cold affine, zero-response and nonlinear 52-row runs. Reject attribution of
nominal history to tighter-profile rows. Scientific arithmetic and tolerances stay
unchanged.

The private `audit-archive CAPSULE SHA256 OUTPUT` command uses a new exclusive
output directory and a fresh **60-second offline-only budget** beginning before
source pinning, archive authentication and cold worker startup. Its scope ends
at output/readback; the existing watchdog and post-return late veto apply. This
is not an extension or reset of the old 120/1200/1320/60/1800-second campaign.
Original collection/parent durations are checked within their original clock
records, never compared with the new monotonic start. No new physical calls,
SPICE queries, evaluator construction or historical code execution are permitted.

Authenticate the whole capsule and exact closed member inventory, including every
source snapshot, request, input hash, logs and receipt. Read the same authenticated
ZIP bytes without extraction. Original source/evaluator pins are checked against
archived bytes, not substituted with today's checkout. The corrected current
package inventory and hashes are pinned separately and checked in the cold worker
before and after analysis. Preserve the old failed audit claim, completion and
stderr hashes and failed status in the new report. The mathematical analyzer
continues to import no producer or native arithmetic.

After artificial and full regression qualification, execute exactly one new audit
of `0363-sensitivity-evidence.zip`, SHA256
`14f52942f981c84139cbc5a9c3bb44cec61c37ebcb69767e7f48c2ebb10bc375`.
The fixed original raw SHA256 is
`9b60b7faba507970ae6068332848e830b9411e1dc3620961f9c8f48618a61653`.
Retain its first complete or failed outcome. No automatic retry or changed
acceptance rule follows a new rejection. Success qualifies the saved comparison
arithmetic, not a new B, useful prediction, terminal closure or physical truth.

## Consequences and revisit conditions

This adds a small read-only archive admission module and CLI mode while reusing
receipt checks and process supervision. Existing `audit` keeps its current-source
and original-deadline semantics. E22.3's original failed audit remains failed;
a separately successful readback cannot make its historical execution successful.
Further failures need localization and their own stated remedy, not tolerance
changes or repropagation. Automation remains paused; M3/task3.9 remain open.

## Evidence and verification

[Qualification record](experiments/0364-qualification.json) and
[live regression log](experiments/0364-live-tests.log): 139 targeted passes,
8414 portable passes / 42 existing archive skips, and 413 live passes. Required
Ruff passed. Temporary targeted/portable logs were lost after an interruption;
their terminal success summaries were observed beforehand. Only the unfinished
live lane was repeated, now with a persistent log and verified checkout freeze.
Independent connected-code/test review found no blocker. All44 original physical
sources, legacy and historical snapshots remain unchanged. The archive cold path
was checked with populated history, different archived/current sources, execution
traps, missing empty stdout, corruption, native lateness, source/deadline guards
and exclusive output. Strict OpenSpec and local links/diff checked before commit.
No saved real-data numerical audit has run under this decision yet. Existing
live regressions qualify compatibility only; they do not authorize a new E22 run.

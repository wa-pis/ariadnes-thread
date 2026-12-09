# 0357 — Record the retained E21.3 proposal audit

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted within ADR0355
Implementation: E21.6 complete; E21.3 physical trial remains incomplete
Verification: one independent saved proposal audit PASS; external finalization and independent saved evidence review PASS
Scope / milestone: M3; retained E21.3 proposal evidence only
Base revision: `69f59094a73867d68ff08f8867a3a05b371bf482`, clean pushed dev throughout preparation/audit/finalization
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-fixed-half-chart-step-without-changing-the-model-or-gates), [design](../../openspec/changes/refine-physical-trajectory/design.md#retained-proposal-audit-outcome-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; executes [ADR0355](0355-design-retained-fixed-proposal-admission.md) with [ADR0356](0356-qualify-retained-proposal-admission.md); preserves all earlier evidence

## Context and constraints

The user explicitly authorizes one E21.6 independent audit after input/limit checks,
without repeating construction, SPICE or integration. The original0353 constructor
is consumed; its parent/tool exit1, fixed_audit import error, completionfalse and
ready proposal remain immutable. The new typed audit-only path cannot satisfy the
ordinary failed-producer completion check or grant physical execution authority.

## Options considered

- Repeat construction or promote0353's failed receipt: reject; violates the scope.
- Audit original saved bytes once through the qualified0356 adapter: select;
  preserves the failure while independently checking the existing proposal.

## Decision and rationale

Stage exactly31 production files from the tracked0356 qualification capsule into
a fresh root;28 legacy sources and the proposal's16-file scientific source map
are unchanged. Relocate all12 original inputs and proposal bytes without editing
them. Authenticate the closed0353 capsule/summary and source/raw/config/runtime/
authority/claim joins before dispatch. Independent pre-dispatch source review PASS.

Metadata preparation completes in 0.271565917s<60. One canonical
claim is consumed before unchanged fixed_entry proposal-audit under run_saved.
The unchanged independent Decimal60 auditor returns ready=true and
status=passed-proposal-evidence-only, with first_error=null and optimizer_calls=0.
Its construction_attempts=1 describes the original0353 proposal; this stage runs
zero constructors. The auditor checks authenticated source/input/model/word joins
and the original fixed-half-step candidate/prediction arithmetic and strict gates.
It does not re-integrate the dynamics or prove actual physical improvement.

The child audit reports 0.025605666s, guard 0.121773083s,
and parent through completion/readback 0.423513625s. The actual audit
and finalizer external tools both exit0. From the original observer start through
actual finalizer tool return/readback: 0.743s<60, with no reset.
The exact57-pin parent and60-pin verdict rejoin all protected sources/raws/claim/
receipts/stdout and actual external observations; all hashes match. The child
process group is absent; no late/caller-error veto exists. Later root retention and
independent metadata review are outside that audit timing observation. Tool-reported
wall durations are retained separately, not equated with the inclusive clocks.

## Evidence and verification

[Outcome](experiments/0357-retained-audit-result.json),
[closed capsule](experiments/0357-retained-audit-evidence.zip),
[independent document review](experiments/0357-draft-review.json) and
[document verification](experiments/0357-document-verification.json).
The capsule has 71 members including a closed hash manifest, all31 executed
sources,12 raw inputs, unchanged original0353 capsule/summary/proposal, new authority,
admission/preparation, canonical claim copy, audit payload/logs/guard, parent/completion,
actual audit/finalizer tool observations, verdict/readback, administrative scripts
and independent pre-dispatch/saved-evidence metadata reviews. Capsule SHA256:
`a13ec3e1681126c1cece372787b99d69efbc9563a65e0a68163f9cd25740d5c0`. Raw proposal remains
`9383ad10a042aac571dd71c535f16a0e25f65e69343829120b4b7f92df407343`.

Independent saved-evidence review verifies recorded facts and hashes without
rerunning numerical audits. Source/history/legacy/link/anchor/diff and strict
OpenSpec checks accompany retention. Public runtime/tests/CI/dependencies are
unchanged; successful artificial/public portable/live suites are not repeated.
No native preflight, SPICE, integration, objectives, arcs or result audit runs.

## Consequences and revisit conditions

E21.6 is complete as proposal evidence only. Preserve the canonical consumed claim
and keyed outcome-v1 file so reachable Git history blocks another audit even after
local claim loss. Original0353 parent/completion stay failed/ineligible; E21.3 and M3
remain incomplete, native_authorized=false and automation PAUSED. No actual-progress,
physical-accuracy, target-closure or mission-safety claim follows. A physical trial
requires separately scoped continuation/admission; no such authority is issued here.
Do not retry or edit the proposal, source cohort, data, tolerances or old receipts.

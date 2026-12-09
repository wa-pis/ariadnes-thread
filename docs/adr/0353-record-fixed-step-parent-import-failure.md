# 0353 — Retain the fixed-step parent import failure

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted for outcome retention
Implementation: E21.3 partial; one constructor consumed, parent blocked; no fix or retry
Verification: source/metadata admission and saved evidence review; no independent scientific proposal audit
Scope / milestone: M3; ADR0348 E21.3 fixed half-step
Base revision: `bf8cb473141763ab8f66effe7d3943a0a46df100`, clean pushed dev at dispatch
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-fixed-half-chart-step-without-changing-the-model-or-gates), [recipe](../../openspec/changes/refine-physical-trajectory/design.md#one-fixed-half-chart-step-comparison-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; records a newly observed qualification gap without changing earlier evidence

## Context and constraints

After ADR0352 was committed and pushed, the user explicitly authorized automation
and one E21.3 on 2026-12-09. Root exclusively staged the exact28 qualified production
source/meta files and12 original raw inputs, current clean revision, strict config
and a separate one-use phase authority. Independent prefix admission passed.
The real prefix is part of E21.3; its constructor cannot be repeated after failure.
No model, state, kernel, mass, command policy, tolerance or phase ceiling changed.

## Options considered

- Patch/restart the producer or promote its failed completion: reject; would replay
  a consumed scientific constructor or contradict the actual parent exit.
- Continue to proposal audit/native despite the parent failure: reject; prior
  timely external exit0 and eligible completion are mandatory, not optional metadata.
- Retain the ready child payload, stopped parent and first error; pause: select.
  A later bootstrap repair needs fresh-process artificial qualification and a
  separately specified continuation decision; no such continuation is claimed here.

## Decision and rationale

The one constructor child returned a ready fixed-step-v1 proposal with
construction_attempts=1 and optimizer_calls=0. Its raw SHA256 is
`9383ad10a042aac571dd71c535f16a0e25f65e69343829120b4b7f92df407343`.
The guard exited0 in0.127923834s, with no error/timeout; exact saved payload equals
child stdout. Both child stderr and guard stderr are empty. The parent retained
`ModuleNotFoundError: No module named 'fixed_audit'`, emitted that error in its
result JSON, exited1 and recorded eligible_to_advance=false. Monotonic completion
readback was0.260311583s; conservative observed external/tool final readback4.889s,
well within60s. The latter is a wall-clock observation in addition to the retained
monotonic guards, not a replacement for them. Process-group absence and unchanged
source/raw identities passed. All subsequent phase and physical output paths are absent.

Saved-source review locates a real bootstrap asymmetry: parent admission preloads
fixed_audit/fixed_protocol_audit only in its manufactured branch. In the fresh real
-I parent, caller.advances -> ready -> load(fixed_protocol_audit) reaches its
ordinary import of fixed_audit, which has not been published in parent sys.modules.
Child bootstrap runs in another process and cannot populate that module table.
The manufactured test module globally preloaded both dependencies; injected launchers
also selected the manufactured admission branch. Its launcher unit patched
subprocess.run rather than exercising this fresh real-mode parent bootstrap.
The prior39 artificial methods remain historical passes, but did not cover this seam.

No independent proposal audit, physical preflight, genuine resource read, native
SPICE query, objective, arc or result audit was dispatched. The ready child status
is retained producer evidence, not independently verified command admissibility.
There is no new observation of nominal trajectory improvement or target closure.

## Consequences and revisit conditions

ariadna-m3 was activated as requested, then PAUSED immediately on the inconsistency.
E21.3 stays incomplete. Keep failed claims, receipts, completion and first error
immutable; do not overwrite them, replay the constructor, invent an eligible exit,
or treat the parent defect as scientific rejection of the half-step.
The next bounded work should repair dependency loading and qualify the fresh isolated
real bootstrap on artificial inputs. Before any saved-data continuation, explicitly
specify how retained ineligible producer evidence is independently admitted without
repeating construction or rewriting the failed record. No continuation is authorized
by this ADR, and no scientific gate is relaxed. Original accuracy, physical validity,
M3 completion and mission safety remain unestablished.

## Evidence and verification

[Summary](experiments/0353-fixed-step-parent-failure-result.json),
[capsule](experiments/0353-fixed-step-parent-failure-evidence.zip),
[independent draft review](experiments/0353-draft-review.json) and
[document verification](experiments/0353-document-verification.json) retain the
exact qualified sources, twelve raw inputs, authority/config, child proposal,
full logs/receipts, actual outer exit and immutable completion, admission/source
reviews and independent saved evidence review. Reviews inspect bytes/metadata and
sources only; they do not call the scientific constructor or auditor again.
Documentation links/claims/history/legacy/diff and strict OpenSpec validation are
checked. Public runtime/tests/CI/dependencies and all qualified sources are unchanged;
no public portable/live suite or successful artificial cohort is rerun.

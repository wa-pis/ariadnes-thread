# 0337 — Measure the admitted candidate in the nominal model

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted
Implementation: complete bounded E17.15 trial and conditional result audit; no application change
Verification: nominal-model execution and independent saved arithmetic/provenance; physical accuracy and target closure remain open
Scope / milestone: M3; E17.15, consumed once
Base revision: `88e46c5c4812eadfc1562ff212785e7d5ed52ca5`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-compare-the-admitted-saved-candidate-in-the-fixed-physical-model), [design](../../openspec/changes/refine-physical-trajectory/design.md#admitted-candidate-physical-comparison-result-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and frozen scientific contract preserved

## Context and constraints

The user explicitly approved [ADR0335](0335-design-admitted-candidate-comparison.md)'s
single physical comparison after [ADR0336](0336-record-physical-comparison-preparation.md).
The question is whether the already admitted fixed E17.11 candidate improves the
actual propagated final-state residual in the same nominal model. Preserve the
candidate, epochs/states, force inventory, masses, source/runtime/resources,
nominal settings and all scientific/replay/time gates. No new solve or candidate.

## Options considered

- Treat the saved local prediction as actual progress: rejected; propagation is
  needed to measure the nonlinear result and any position/velocity trade-off.
- Execute the existing frozen three-row trial and one conditional audit: selected
  under the explicit instruction. Do not retry or continue optimization afterward.

## Decision and rationale

The [retained result](experiments/0337-admitted-candidate-comparison-result.json)
and [immutable evidence capsule](experiments/0337-admitted-candidate-comparison-evidence.zip)
contain the fresh admission, sole native trial, result audit, full logs/receipts,
pre/post identities and independent saved-evidence review.

Fresh preflight passed in 3.252464083 s: all36 staging,44 package source,two
scenario/reference,four Conda record and15 resource-content identities agree.
The package resolves to this repository; TudatPy version and the two native
resource-directory getters match. Those preflight imports/getters are recorded
separately; no kernel query or propagation occurs in that preflight. The unchanged
first row additionally checks actual runtime/kernel/environment before propagation.

One unchanged watcher/probe/trial episode completes baseline-first, candidate,
baseline-last:3objectives/9attempted and completed arcs. Shared physical time is
8.008040958 s <120 s; qualified native guard including finalization is8.204113292 s
<180 s. Native parent8.225163 s measures process return, not complete later
administrative readback. The single unchanged offline result-mode audit passes
in0.074912250 s; caller through mandatory readback0.095923958 s, with a separate
post-save deadline check under the same60 s window. Guards have exit0/no timeout/
no first_error, exact returned/stored receipts and absent process groups.

The independent Decimal60 auditor confirms all3rows/9arcs, replay/mass/word/time/
source/context gates and both raw proposal/earlier-audit bindings. Both baseline
replays have exactly zero saved position, velocity and mass differences.

| Final-state error, SI | Baseline first and last | Candidate |
| --- | ---: | ---: |
| Position, m | 115634569.63873115 | 116194298.964783 |
| Velocity, m/s | 5013.442148329756 | 5011.998984579478 |

Audited scaled-cost reduction against each baseline is
7461057.926353597613411939021005862436239364221535197430.
Actual reduction passes the unchanged strict progress and .25 prediction-agreement
gates. The observed actual/predicted reduction ratio0.7577154761876276 is a local
model-agreement measure, not an accuracy or success probability.
`improvement=true`, `position_worsened=true`, `velocity_worsened=false`,
`trade_off=true`, `nominal_closure=false`. The1000m/.01m/s target gate is not met.

### Administrative deviation and retained correction

I dispatched native execution before the final administrative source review
finished. The native watcher and trial succeeded, but my additional empty-stderr
condition falsely rejected a239-byte TudatPy deprecation warning about
`mass_rate.custom`. Original helper exit1 and `eligible_completed_episode=false`
remain unchanged in evidence. There was no native scientific/process error.

The separate independent operational review reconciles the already-authorized
conditional audit with the unchanged ADR0335 contract. It also corrects the reviewer's
overly strong initial interpretation of native parent timing: the qualified native
guard includes its own receipt-finalization deadline; a later administrative
readback is not a new native allowance. No complete-parent duration is invented.
The first helper also lacked exception-safe parent retention, though no such
exception occurred in this run. A minimal audit-only caller retains first errors,
complete readbacks and post-save deadline checks; exact-source review and four
manufactured caller tests pass before the sole result audit. Original sources,
receipts and review findings are preserved; no native retry or gate relaxation.

## Consequences and revisit conditions

This establishes a measured nominal-model cost improvement with a position penalty,
not target closure. Existing objective weighting permits that trade-off; do not
silently revise weights, candidate bounds or tolerances in response to the result.
Any next search, candidate, physical episode or objective change requires a separate
scoped decision. Stop here; automation remains PAUSED and this grant is consumed.
Use the existing qualified guards and await requested source review before future
execution; an extra administrative condition must not masquerade as a scientific gate.

## Evidence and verification

The capsule retains the full36-file cohort, source/operational/caller reviews,
four manufactured tests and their logs, all original failures/warnings, raw result/
audit bytes, independent saved review and final identities. All15resource/44source/
36staged/two input/four Conda identities remain unchanged after the audit.
[Document verification](experiments/0337-document-verification.json) covers links,
artifact/archive pins, protected history, legacy file, diff, Ruff and strict OpenSpec.
No application/CI/dependency change; full application tests and the unchanged
147-method qualification are not rerun. No new scientific formula is introduced.

The independent audit verifies arithmetic and provenance, not another propagator.
Physical/numerical accuracy, scientific/M3 closure and continuous-safety flags remain
false. A cost improvement does not establish a mission-ready Moon-to-Mars transfer.

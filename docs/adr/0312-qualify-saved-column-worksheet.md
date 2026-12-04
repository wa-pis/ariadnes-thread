# 0312 — Qualify the saved column worksheet

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted; implements ADR0311 without changing its science
Implementation: E8 worksheet, independent auditor and saved-process guard complete
Verification: 38 manufactured checks pass; E9 real saved attribution unexecuted
Scope / milestone: M3 archived research preparation, no runtime adoption
Base revision: `17f1cc13e288d534fe8660697d6035e3745460d9`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-direct-physical-exploration-from-operational-qualification), [design](../../openspec/changes/refine-physical-trajectory/design.md#saved-column-attribution-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

[ADR0311](0311-attribute-saved-prediction-by-column.md) freezes six saved J81
columns and two existing spans. The report and independent readback must pass
manufactured cases before computing any new attribution on real archived inputs.
No scientific runtime, SPICE, propagation, optimizer or changed settings are used.

## Options considered

- Add a general sensitivity framework or replay the optimizer: reject; neither
  is necessary to expose the six saved column terms.
- Reuse the qualified saved plan/Jacobian helpers in one stdlib worksheet,
  plus a separately written Decimal60 auditor: selected.

## Decision and rationale

The producer authenticates exact raw inputs at its CLI and reuses unchanged
probe.py/support_explore.py. It binds the frozen context/plan, first-baseline r0,
actual nonzero ordered FD increments, actual rounded spans and signed control
changes. It reports6x6x2 signed scaled/SI terms and cost contributions, retaining
zero columns without omission. The independent auditor imports no producer,
helper, project or scientific module and reconstructs arithmetic from exact
saved binary64 operands. Both reject changed words/context and undefined h.

Optional step ratios h/x0 and h/p retain null with a reason when undefined.
Optional column-cancellation ratios are omitted: signed terms/sums expose
cancellation without an unstable rounded-denominator diagnostic or new gate.
This is within ADR0311's optional-ratio scope, not a tolerance change.

Prequalification review fixed two auditor semantics: q uses actual binary64
subtraction, and SI fields are converted back to scaled components before the
existing dimensionless comparison. Manufactured cancellation cases catch both
mistakes. Signed-zero word validation and isolated-script imports were checked.
The arithmetic gate remains1e-7 absolute plus1e-12 relative to reconstructed
scaled values; cost readback remains0.001. No physical gate was changed.

The small saved-process launcher adapts the existing full-log watchdog to one
ordinary argv/one fresh directory with a fixed absolute60s deadline. It retains
first error, cleanup and late log/receipt failures. This is not a campaign or
optimizer controller. The child wait covers that child's final writes within
its remaining60s. Parent cleanup, final wait, log flush/fsync and receipt writes
cannot themselves be preempted; an overrun is rejected only after they return.
Artificial Popen/clock seams do not certify actual process-group cleanup or a
hard wall limit under blocked OS I/O. E9 needs actual argv, receipts, cleanup
and elapsed-time readback. Separate report/audit executions each get60s.

## Consequences and revisit conditions

Qualification tests a saved-data implementation, not real attribution or dynamics.
E9 remains unexecuted. Source text/hash/line excerpts retain the exact declared
1e-4 relative-step, wrapper, sign/zero/bounds and rounded-denominator path; no
source module is executed to infer a new derivative or step setting.
Attribution cannot establish an erroneous column, cause, true derivative, noise
bound, minimum, infeasibility, physical accuracy, mission safety or99% success.
ADR0310's baseline115634569.64m/5013.442148m/s remains outside1000m/0.01m/s.

Next E9 requires fresh exact ADR0311 archive/member/source/context admission and
these frozen qualified source hashes, then one saved report and one independent
saved audit, each under60s. Keep full logs/raw output/first error and actual
receipts; no new SPICE/native physics, integration, scales, optimizer or retry
of E6. Standing authority permits this bounded saved-only continuation.

## Evidence and verification

[Result](experiments/0312-column-qualification-result.json) and
[retained sources, manufactured tests, full logs, source notes and independent review](experiments/0312-column-qualification-evidence.zip)
contain9 frozen source hashes. Final qualification-01:16 producer,11 independent
auditor and11 launch-seam tests, all38 pass in0.122378/0.342275/0.070503s external,
each below60s, with all source hashes unchanged through the tests.
The retained qualifier source explicitly names the pinned interpreter and -I/-B
arguments. Historical group receipts omit argv and interpreter identity, so they
alone do not independently prove those flags or watchdog execution. The retained
qualifier text and full logs accompany the receipts; no receipt is rewritten.
Exact Fraction affine/diagonal cases, cancellation/zero columns/zero q, rounded
spans, signed zero, bool/nonfinite/ambiguous/zero-h/context/source/word/tamper
refusals, first errors, fresh files, unit conversion and deadlines are covered.
Test-only hash patches exercise manufactured CLI success and restore fixed
real-input pins; no test-mode flag is exposed by either real CLI.

Fullsrc/tests and worksheet Ruff pass with no cache. Runtime/tests/CI/dependencies
are unchanged; portable/live pytest and previous E5/E6 checks were not repeated.
[Documentation verification](experiments/0312-doc-verification.json) covers links,
archive manifest/pins, protected history, legacy file, diff and strict OpenSpec.
Automation remains ACTIVE. Earlier records/evidence and moon_to_mars.py are intact.

# 0366 — Round diagnostic contrasts only at their output boundary

Date: 2026-12-11 (Europe/Samara)
Decision status: accepted
Implementation: complete; artificial reproduction and regression qualification passed
Scope / milestone: M3; maintained E22 diagnostic arithmetic only
Base revision: `819d889ffc2d1177b4a5892cca8cc722f1290aa9`
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e22-diagnostic-rounding-repair), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-check-all-six-command-sensitivities-in-one-bounded-campaign)
Supersedes / Superseded by: none; earlier evidence and failed receipts stay immutable

## Context and constraints

[ADR0365](0365-record-saved-sensitivity-arithmetic-refusal.md) localized a failed
saved audit to a span-contrast SI component. Producer diagnostics subtract rounded
binary64 secants, whereas the independent analyzer subtracts exact rational
secants before final rounding. Cancellation is a hypothesis; its role in the real
saved failure remains unmeasured. The user authorizes reproduction on manufactured
data, correction, regression qualification, documentation and commit/push.

## Options considered

- Increase the display tolerance or make the independent auditor copy intermediate
  rounding: reject; neither addresses cancellation in the producer's derived result.
- Keep exact rational intermediates from stored binary64 observations through
  secants, B differences, span/profile differences and SI scaling: select. Python's
  existing Fraction dependency suffices; final JSON floats and schema stay stable.

## Decision and rationale

The numerical question is whether premature rounding of large close secants can
violate the existing `1e-7 + 1e-12*abs(expected)` display rule on a small contrast.
Manufacture full 52-row artificial data, compare with an independent Decimal90
oracle from the exact stored binary64 words, and retain a reproducible legacy
calculation that fails the unchanged rule. Include span, profile and B contrasts,
angular/fraction parameter units, exact zero and small norms. Test the actual cold
producer-to-auditor path with populated history; corrupt output must still fail.

Keep the current actual-offset calculation: decode endpoint words, compute the
binary64 u, v and q, then treat those words as exact rational operands. Treat
scaled residual and B words likewise. Do not recover information lost when
physical states were sampled or scaled. Carry rational intermediates until each
individual displayed field; never use displayed central columns as inputs to a
later contrast. Compute reference norms from the unrounded vectors, with finite
output and the existing zero/null classification. The independent analyzer stays
unchanged and imports no producer arithmetic. Preserve replay rules and the
original dimensionless display tolerance exactly.

This authorizes artificial work only: no numerical readback of real archives,
real audit retry, new physical collection, SPICE experiment, model adoption or
changed scientific gate. Existing live regressions are required compatibility
checks, not a new experiment. No new CLI, archive-repair adapter or dependency.
A future derived report must have its own identity without rewriting old raw data.

## Budget and completion criterion

At most one manufactured 52-row cold case per new fixture variant plus focused
regressions during iteration; original cold-entry time/evaluation caps remain.
Use a 30-second test timeout per cold invocation. Complete the existing portable
and live lanes once on the final frozen source, with durable logs outside checkout,
then Ruff, strict OpenSpec, links/protected-history checks and independent review.
Completion means legacy failure reproduced and corrected diagnostics accepted by
independent oracles under unchanged rules. No real-data success is inferred.

## Consequences and revisit conditions

Exact rational arithmetic costs more than float arithmetic, but the diagnostic
volume is fixed at 24 columns and 24 contrasts. Qualification records its cost.
The change affects newly generated diagnostic values only; physical row states,
commands, settings, epochs, schemas and all old evidence remain intact. Stop if
fixed limits cannot hold or a scientific gate change is needed. Automation is
paused during this foreground work and at the reserved real-data boundary.

## Evidence and verification

[Artificial witness](experiments/0366-artificial-witness.json),
[qualification](experiments/0366-qualification.json),
[targeted log](experiments/0366-targeted-tests.log) and
[full regression log](experiments/0366-required-tests.log) retain the results.
A manufactured affine response with gain 1e14 and an adjacent tighter-profile gain
reproduces the failure at nominal axis 0. Legacy B difference is -0.015625 versus
Decimal90 -0.0018684451106309998 (scaled/rad); span difference is 15.625 versus
-5.569188526048183 m/rad; profile difference is 31.25 versus 16.27604166666666 m/rad.
Their absolute errors exceed the unchanged display thresholds. Corrected fields
match final-rounded Decimal90 values, while substituting the old values fails
the unchanged independent analyzer. This confirms the manufactured failure, not
the cause of the saved real-data refusal.

152 targeted, 8427 portable passes / 42 existing archive skips,
and 413 live passes; Ruff passed. Checkout remained unchanged throughout
the complete required suites. The full 52/156 artificial cold chain has populated
history and a native-import prohibition; final audit passes. Tests also cover
B/span/profile cancellation, angular/fraction and SI fields, exact zero and a
minimum-subnormal nonzero norm. The producer uses local Decimal60 norms after
exact rational square sums so a tiny nonzero denominator is not prematurely
classified as null. No shared arithmetic helper was imported into the auditor.
[Independent connected-source/test review](experiments/0366-independent-review.json)
found no blocking issue. Qualification
completed on 2026-12-12 (Europe/Samara). All original physical kernels, legacy model, historical snapshots and prior evidence capsules
remain byte-identical. Strict OpenSpec and local links/diff checked before commit.
The arithmetic observation is about manufactured data and cannot establish the
cause or magnitude of ADR0365's real-data refusal or physical accuracy.

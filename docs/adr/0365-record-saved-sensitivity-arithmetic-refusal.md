# 0365 — Record the saved sensitivity arithmetic refusal

Date: 2026-12-11 (Europe/Samara)
Decision status: accepted as an evidence record; no new numerical method
Implementation: corrected saved-only audit executed once; numerical readback failed
Verification: source/capsule/process identities checked; complete diagnostic acceptance absent
Scope / milestone: M3; E22 saved comparison data, zero new physical evaluations
Base revision: `9e3c8a66144dfcb49099e77261dc0168779bdd11`, clean pushed dev at dispatch
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e22-saved-only-audit-repair), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; ADR0363 failure and original observations stay immutable

## Context and constraints

The user authorized the repair, its qualification and one separate saved-only
audit under [ADR0364](0364-repair-saved-sensitivity-audit.md). The corrected code
passed 139 targeted, 8414 portable and 413 live tests, Ruff and strict OpenSpec,
and was committed/pushed before dispatch. Current source/test identities matched
the qualification record; Git was clean and the fixed ADR0363 capsule hash matched.

## Options considered

- Treat correction of the metadata mismatch as successful numerical verification:
  reject; the actual independent checker must finish.
- Retain the first new audit result and localize any subsequent failure without
  changing evidence or retrying: selected, as specified by ADR0364.

## Execution and result

The maintained `audit-archive` entry was dispatched exactly once. It authenticated
the closed original capsule and source/input/log/receipt identities without
loading its executable sources. The original 52 observations and 156 completed
arcs were read only; **new native evaluations and SPICE queries: zero**.

The new child and parent returned exit2. The inclusive outer return/readback was
**0.13212975 s < 60 s**. It retained the failed completion and stderr; no audit.json
was produced. The exact rejection is:

`E22 audit: diagnostics.span_contrasts[0].delta_si[0]`

This is the first position component of the nominal axis0 half-span-minus-full-span
central-secant contrast, expressed in m/rad. The prior `frozen plan` refusal was
passed. Reaching this check also means the checker traversed its preceding plan,
row, replay and column checks; it is not a completed verification of the full
diagnostic object. Neither the remaining contrasts nor overall numerical
agreement may be claimed. Original native completion remains unchanged, and the
old failed audit is not promoted to success.

## Static localization and limits of inference

The producer first rounds each central secant to binary64, subtracts the two
rounded values, then multiplies the difference by its SI scale. The independent
checker retains exact fractions from the binary64 observations through secant
subtraction and SI scaling, rounding the final displayed value. These are different
rounding paths. Cancellation between large, nearly equal secants is a plausible
reason for a small contrast to disagree beyond the fixed display tolerance.

This is a source-level explanation to test, not a measured error decomposition:
no second arithmetic audit or diagnostic recalculation was run here, and the
failure receipt does not retain the expected value or discrepancy magnitude.
Do not infer a trajectory/integrator defect, physical inaccuracy or a dominant
sensitivity cause from this display-arithmetic refusal.

## Consequences and next bounded work

Preserve both failed audits and the original raw data. E22.4's independent numerical
verification and E22.3's historical execution remain incomplete; this offline
dispatch is consumed. No automatic retry, tolerance change, new B, new candidate
or trajectory replay occurred. Automation remains PAUSED; M3/task3.9 stays open.

The next useful repair is a manufactured large-offset/cancellation regression
that distinguishes the two rounding paths, followed by one consistent diagnostic
arithmetic contract using the same raw observations and unchanged tolerances.
Any corrected derived report must be new evidence, never an edit of ADR0363.
That repair and another saved audit were not performed or silently authorized here.

## Evidence and verification

[Outcome](experiments/0365-saved-audit-outcome.json) and
[closed audit capsule](experiments/0365-saved-audit-evidence.zip) retain the new
request, claim, failure, logs, outer dispatch/return and all49 measured package
sources. The capsule has58 members; SHA256:
`8685dba719952ebf930b513452fdcf8d0468b1bf5719c09ac4c97a015314c931`.
Original ADR0363 capsule SHA256 remains
`14f52942f981c84139cbc5a9c3bb44cec61c37ebcb69767e7f48c2ebb10bc375`;
original raw SHA256 remains
`9b60b7faba507970ae6068332848e830b9411e1dc3620961f9c8f48618a61653`.

[Independent read-only review](experiments/0365-independent-review.json) confirms saved provenance/failure and connected source
logic without repeating the numerical audit. Documentation-only finalization uses
source identity to reuse ADR0364's tests; links, artifact hashes, preserved history,
diff and strict OpenSpec are checked before commit/push. No physical or mission
accuracy conclusion follows from this result.

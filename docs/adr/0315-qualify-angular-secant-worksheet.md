# 0315 — Qualify the angular secant worksheet

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted; implements ADR0314 without revising its science
Implementation: E11 archived worksheet, native seam and independent auditor complete
Verification: 49 manufactured checks pass; E12 physical diagnostic unexecuted
Scope / milestone: M3 research preparation, no runtime or F18 adoption
Base revision: `2d4ad1bc0cf5b8a46e55f714b905a1a5e647d8c1`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-compare-fixed-first-burn-angular-secants), [design](../../openspec/changes/refine-physical-trajectory/design.md#first-burn-angular-secants-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

[ADR0314](0314-compare-one-angular-secant.md) freezes six axis1 probes around
saved81 using exact83 and the saved increment at factors1 and1/4. The selected
angle is the largest saved predicted cost contributor, not a proven faulty
column. E11 qualifies the implementation on manufactured data before any E12
physical objective. The force model,13kernels, initial/target states, epochs,
vehicle and all numerical/scientific gates remain unchanged.

## Options considered

- Build a new sensitivity or process-control framework: reject; existing paths
  already supply the three-arc adapter and bounded full-log execution.
- Minimally adapt the ADR0310 worksheet and reuse its native evaluation body,
  plus a separately written stdlib Decimal60 auditor: selected.
- Add a second angle, scales, optimizer restart or derivative-accuracy gate:
  defer; outside this comparison-only contract.

## Decision and rationale

The producer freezes exact81/83 and all six actual rounded parameter/control/hex
rows. Preflight compares immutable packet words and context before any callback;
numeric equality alone would accept a changed signed zero. Actual u,v,q drive
one-sided/cross-baseline secants and the independent affine-zero interpolation
remainder. First new baseline r0 alone anchors differences and hybrid costs;
the last baseline reports drift. Only column1 is replaced by the quarter-span
secant in both retained E6 directional predictions; the other five stay fixed.
Signed scaled/SI-per-rad metrics and response contrasts have separate position
and velocity units. No optional ratios or step-selection machinery are added.

The independently authored auditor imports no producer/shared arithmetic or
scientific module. Decimal60 reconstructs exact binary64 operands, actual spans,
words/context, residual/endpoint/mass ledgers, all secants/remainders, hybrid
terms, units, cost baseline and count/time/replay evidence. Arithmetic readback
remains1e-7+1e-12*abs(expected) in scaled components before SI, cost0.001.
Replay comparisons lift the producer's unchanged binary64 threshold literals
into Decimal:10m/0.0001m/s/1e-6kg. Artificial exact-boundary and nextafter cases
prevent a Decimal spelling from silently changing the inclusive replay gate.
This aligns representations, not scientific tolerances.

The native evaluate body is text-identical to the retained ADR0310 reference.
The180s wrapper adapts the already qualified ADR0312 first-error guard to the
fixed native argv and existing episode root. Earliest errors survive group/child
cleanup, each log flush/fsync/close and receipt-save failures; remaining cleanup
is attempted, and stdout retains a fallback receipt if disk saving fails.
The unchanged ADR0312 saved-audit child guard remains fixed at60s; its exact
source/archive pins are retained rather than rerunning its successful tests.
Observers must not kill a cleanup-owning guard. Parent OS cleanup, wait and
final writes are not preemptible; late returns are rejected after they return,
so artificial seams do not certify a hard wall limit under blocked OS I/O.

Prequalification fixture corrections are retained separately: a2ULP increment
collapsed the quarter offset and was replaced by6ULP for a distinct asymmetric
case; an even mixed quadratic cancelled in a symmetric directional response,
so an odd mixed cubic exercises the intended effect; nonlinear endpoint norms
were recomputed consistently. These were artificial fixture issues, not failed
physical experiments. No real residual diagnostics were computed during E11.

## Consequences and revisit conditions

This qualifies a bounded research implementation, not its physical output or
a true derivative. E6/E9 informed the angle, so the hybrid is explanatory reuse,
not held-out validation. Changes between spans cannot separate nonlinearity,
truncation and deterministic integration error. No cause, solver Jacobian choice,
minimum, infeasibility, independent dynamics,99% accuracy or mission safety is
established. The earlier baseline115634569.64m/5013.442148m/s still misses the
unchanged1000m/0.01m/s mission closure.

Next E12 requires this qualified commit/push and fresh exact archive/source/
context/Conda/kernel/resource/model admission inherited from ADR0310. Only then
one fixed six-row full-force episode and one independent saved audit may run:
6objectives/18attempted arcs/shared120s/external180s/audit60s, unchanged replay
gates, first-failure stop without retry, new scale, second axis or optimizer.

## Evidence and verification

[Result](experiments/0315-angular-qualification-result.json) and
[retained sources, frozen inputs, full logs and independent review](experiments/0315-angular-qualification-evidence.zip)
contain11 frozen Python source hashes and six actual input/control rows.
Final qualification-01:12+16+11+10=49 unittest methods pass;
external group times are0.202714/0.144606/0.143938/0.509894s,
each below60s, with actual argv, isolated pinned interpreter identity, full
stdout/stderr and source hashes unchanged before/after each group.

Independent Fraction polynomial oracles cover affine/quadratic/cubic/mixed,
cancelling and zero responses, rounded asymmetric/negative offsets and hybrid
one-column invariants. Manufactured refusal checks cover signed-zero/word/
context/order/domain/zero-span changes, malformed native-call shapes, kernel
identity, replay/mass, partial counts, first errors, shared deadlines and cleanup/
log/receipt failures. Native modules/Popen/clocks are injected fakes; no real
native process, SPICE query, propagation, physical objective or optimizer ran.
Plan-only preparation reads authenticated saved archives, not kernel resources.

Applicable fullsrc/tests plus worksheet Ruff and strict OpenSpec pass.
Runtime/tests/CI/dependencies are unchanged; portable/live pytest and successful
E5/E6/E8/E9 work were not repeated. [Documentation verification](experiments/0315-doc-verification.json)
checks links/anchors, archive CRC/manifest/pins, protected history, legacy file,
diff and strict validation. Automation remains ACTIVE; all earlier ADR/evidence
and moon_to_mars.py are intact. F18, strict M3 and physical qualification stay open.

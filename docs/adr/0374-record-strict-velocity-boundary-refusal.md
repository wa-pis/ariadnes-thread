# 0374 — Record the strict velocity-boundary refusal

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted evidence; E24 remains refused, not promoted
Implementation: qualified ADR0373 unchanged; no code change in this result
Verification: one constructor, independent saved-only Decimal90 diagnostic review
Scope / milestone: M3; E24.3 consumed without native work
Base revision: `3f93e2eb2e4439f28934a5d2b70324777c7f819a`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [E24 design](../../openspec/changes/refine-physical-trajectory/design.md#e24-prospective-command-trial)
Supersedes / Superseded by: none; earlier evidence and failed gates remain immutable

## Context and options

[ADR0373](0373-test-one-prospective-central-command-pair.md)'s actual cold path
qualified305 targeted/8769 portable/413 live checks before pushed execution.
Fresh admission verified four closed inputs, all159observed commands, original44
physical sources,15resources/fourConda records and exclusive output.
Options after a refused delivered point are to override the sign, repeat the same
solve, or preserve refusal and separately design an interior policy. Preserve the
refusal; neither display tolerance nor SLSQP success overrides exact sign gates.

## Observed result

The single SLSQP call reports success after26iterations/26function/26Jacobian
calls. Its delivered-word prediction has position squared-norm gain
0.011385771501376579 and weighted reduction76,121,588.92028007, but velocity gain
**-3.515891743623174e-15** is strictly negative. The constructor correctly refuses
before proposal audit, native dispatch or result audit. Zero new objectives/arcs,
SPICE queries or propagation occur. No actual physical improvement is established.
Caller finalization takes0.904336s inside420s; sources and
inputs stay unchanged. Caller process exit0 only means it returned the refusal;
the authoritative episode and caller `passed` fields are false.

[Independent saved-only review](experiments/0374-independent-review.json) reconstructs
only this already delivered point from original12row words with Decimal90. It
confirms the exact negative sign, saved displays, counts, actual stdout/receipt/
hash joins and unchanged original evidence. It does not rerun the optimizer,
change proposal status or turn this diagnostic into a proposal admission audit.
The original review suggests a1e-8velocity reserve to address roundoff. Subsequent
method review chooses a stronger explicit policy in ADR0375 to make the next
physical test useful; the original recommendation remains unchanged in evidence.

## Interpretation and practical horizon

The zero-slack solver constraint does not guarantee exact feasibility after its
floating-point solve and parameter rounding. This is a generation-boundary
failure, not a physical test of the new commands or evidence of mission
infeasibility. The unchanged native endpoint remains about115,634km/5013m/s from
its intended arrival-cutoff state. Fuel/conditioning/reachability remain unproved;
a local progress pass alone would not demonstrate eventual target closure.

## Evidence, consequences and revisit conditions

[Outcome](experiments/0374-outcome.json) and
[closed original receipts/proposal/launcher/review](experiments/0374-proposal-refusal-evidence.zip)
retain exact bytes, all failure fields and authentic caller stdout/stderr. Capsule
SHA256 `fec375a6c5d054acf2035ffb8253daca45262940e07cb06302e3502bf92a6c29`. E24 is consumed and must not be replayed.
[ADR0375](0375-generate-commands-with-two-interior-reserves.md) separately fixes the
next method prospectively within the remaining six-hour grant. Physics, kernels,
x0, initial/target states, mass, box and final thresholds remain fixed.
[Document checks](experiments/0374-0375-document-verification.json) cover facts,
links, evidence/source/history preservation, diff and strict OpenSpec. Runtime
checks are reused by unchanged qualified identity; no full-suite rerun here.

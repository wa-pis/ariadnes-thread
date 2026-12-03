# 0309 — Qualify the fixed directional worksheet

Date: 2026-12-03 (Europe/Samara)
Decision status: accepted; implements ADR0308 without changing its science
Implementation: E5 standalone worksheet and independent saved auditor complete
Verification: 37 artificial checks pass; E6 and physical response untested
Scope / milestone: M3 research preparation, no production adoption
Base revision: `a9b653823d45dd2cf7209c93b913ce0f7d127980`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-direct-physical-exploration-from-operational-qualification), [design](../../openspec/changes/refine-physical-trajectory/design.md#fixed-directional-response-2026-12-02), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier records and evidence remain immutable

## Context and constraints

[ADR0308](0308-check-a-fixed-directional-response.md) freezes six directional
probes around returned81. E5 must qualify collection and independent readback
before any new physical evaluation. No SPICE, integration or E6 is permitted
in this stage. Existing model, epochs, spacecraft and tolerances stay fixed.

## Options considered

- Change production targeting or add a new controller: reject; unnecessary.
- Reuse archived control/residual/save helpers and the existing three-arc native
  path in one separate worksheet, with manufactured callbacks: selected.
- Infer derivative quality from artificial tests: reject; these test arithmetic
  and adapter behavior, not physical directional response.

## Decision and rationale

The retained worksheet reuses unchanged ADR0306 helpers, lazy physical setup,
nominal propagation and a small process-group watchdog. Collection is fixed to
six rows/18 arcs, first/positive/last replay controls and120s shared/180s external
limits; an independent Decimal60 auditor has a separate60s external limit.
No optimizer is called. Actual rounded spans and an accurately summed linear
asymmetry correction preserve the signed even response, including exact zero.
Earliest failure is retained even when a later persistence operation fails.

Independent source review caught two native adapter mistakes before execution:
a list passed where canonical tuple controls are required, and direct scenario
comparison between tuple stations and archived JSON lists. Both were corrected
and exercised through fabricated module seams. Those tests import no actual
project or scientific runtime and launch no real native child. The watchdog uses
remaining time from one absolute deadline, retains launch/timeout errors, checks
late log/receipt finalization, and cleans the process group. Opaque native/I/O
preemption is not proven by a manufactured test; actual E6 timing and cleanup
still require its own retained receipt and admission.

## Consequences and revisit conditions

This qualifies a research worksheet on artificial data only. It establishes no
true derivative, integration accuracy, physical closure, feasible command pair,
probability99%, mission safety, F18 admission or full M3 completion.
The current physical residual remains ADR0306's115634569.63873115m and
5013.442148329756m/s, outside1000m/0.01m/s. No tolerance changed.

Next E6 may execute the already specified six probes only after committed E5
proof, exact source/input readback and fresh resource admission. Verify the
archive and all manifest members, restore authenticated prior0306 raw bytes,
compare regenerated rows with frozen-inputs.json and its plan hash, verify
physical sources/scenario/reference/runtime/13 kernels, and use a fresh directory.
Stop on first failure; no retry, optimizer, additional scale or changed model.
Then run the separate saved auditor under60s and independently check the actual
watchdog receipt; the arithmetic auditor explicitly does not certify that receipt.
Standing authority covers this next bounded stage without a new routine approval.

## Evidence and verification

[Result](experiments/0309-directional-qualification-result.json) and
[complete retained sources, manufactured tests, logs and frozen inputs](experiments/0309-directional-qualification-evidence.zip)
contain eight qualified source pins and final qualification-02:16 producer,
14 independent-auditor and7 native-seam/watchdog tests, all37 pass. Their external
runtimes are0.088234s,0.136407s and0.090182s, each below60s; sources remained
unchanged throughout. Source review independently confirmed all eight hashes.
Affine/quadratic Fraction oracles, rounded asymmetry, exact zero, invalid inputs,
replay/failure retention, call/arc/time limits and tampering are covered.

The first auditor-only invocation failed because the manufactured fixture lacked
required epochs/norm fields; its logs remain separate. Corrected auditor-only
checks and the earlier36-test qualification-01 also remain retained. Final37
includes the additional post-receipt deadline case. These are development checks,
not repeated physical experiments. The input-preparation helper's executed source
is retained separately from its later lambda-to-def lint-only correction.

The six real input rows were prepared without residual/force/state evaluation;
canonical plan SHA256 is
`26ebe807dffd5ce73bb4d5be7d3f6b6e2e63bec1e3f9aa66d5c4e75475a7dd6e`.
E6 has not run. Actual scientific imports/SPICE/propagations/new objectives are0.
Full src/tests and worksheet Ruff pass. Repository runtime/tests/CI/dependencies
are unchanged; portable/live pytest was not repeated for archived research code,
and no production implementation gate is claimed.
[Documentation verification](experiments/0309-doc-verification.json) covers links,
archive/source pins, previous evidence, legacy file, diff and strict OpenSpec.
Automation remains ACTIVE for E6 after its prerequisites.

# 0346 — Qualify the saved two-leg discrepancy diagnostic

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted
Implementation: complete for E20.2; E20.3 not started
Verification: 83 manufactured methods / 5 groups PASS; source-frozen guard 1.045574000s <60s
Scope / milestone: M3; E20.2 under ADR0345
Base revision: `333acf0be02b29281f8ad0df8dce1acd1e2d93aa`; initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-localize-the-saved-model-discrepancy-before-changing-the-search), [recipe](../../openspec/changes/refine-physical-trajectory/design.md#saved-two-leg-model-discrepancy-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; implements ADR0345 without rewriting history

## Context and constraints

The user on 2026-12-09 asks to continue, enable automation and work until a result.
This authorizes manufactured E20.2 and, after its qualified commit/push, one
conditional saved E20.3 worksheet/audit. This later instruction satisfies the
separate-instruction boundaries in ADR0345; no further permission ladder is needed.
Automation ariadna-m3 is ACTIVE every5min, with foreground ownership and a stop
after the E20.3 outcome/refusal/inconsistency or required user decision.
No saved-real-data scientific arithmetic, native/SPICE imports, resource-content
reads, integration, optimization, new candidate or gate change occurs in E20.2.

## Options considered, decision and rationale

Reuse the inherited byte-identical60s offline guard and add only an archived
stdlib input reader, rational worksheet, independent verifier and manufactured
checks. A public package/API, dependency, optimizer or execution framework adds
nothing to this fixed six-component saved question and is unnecessary.
Inputs authenticate immutable capsule/summary/manifest/raw/source/receipt/context/
word joins and the fixed positive-H16 anchor. Shared code handles metadata/types
only. The verifier imports no worksheet or numerical helper; it expands scalar
products independently. Both replay the original Decimal60 gates separately from
unrounded rational identities. Unit labels distinguish weighted residuals, cost
and descriptive m/m/s discrepancies. No diagnostic PASS grants command authority.

## Consequences and revisit conditions

Qualification covers manufactured analytic/two-leg/polynomial/cancellation/zero/
coupled-duration/large-residual/word-rounding examples and metadata/numerical/
policy forgeries, plus exclusive-output/first-error/partial/stderr/receipt/
readback/deadline/cleanup seams. It establishes implementation behavior only.
It does not establish a true derivative, numerical profile, physical accuracy,
feasible command, mission closure, safety or M3 completion.
The current user grant permits at most one authenticated saved worksheet and
conditional independent audit, each <60s including readback/finalization, after
this stage is committed and pushed. Stop/pause afterwards without another point,
new B/radius/profile/rho/search or weakened .001/.25/block/1000m/.01m/s criteria.

## Evidence and verification

[Qualification result](experiments/0346-model-discrepancy-result.json),
[complete source/log/receipt/development/review capsule](experiments/0346-model-discrepancy-evidence.zip)
and [document verification](experiments/0346-document-verification.json) retain
all 83 methods/5 groups and exact source identities. Public runtime/tests/CI/
dependencies and the legacy model are unchanged, so their successful suites are
not repeated under the explicit archived-only ADR0345 qualification scope.
Ruff, strict OpenSpec, local links/anchors, protected history, archive manifests,
CURRENT length and Git diff are checked separately before commit/push.

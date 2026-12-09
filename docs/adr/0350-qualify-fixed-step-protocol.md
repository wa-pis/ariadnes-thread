# 0350 — Qualify authenticated fixed-step proposals

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted for this bounded artificial implementation unit
Implementation: authenticated proposal/diagnostics/ready-audit unit complete; full E21.2 incomplete
Verification: 55 artificial methods/4 groups PASS; source review/Ruff/strict/document checks
Scope / milestone: M3; E21.2 under ADR0348/0349
Base revision: `835c68718dcda94098fbc384ae794f4b8cd44aeb`, pushed dev
Related OpenSpec: [recipe](../../openspec/changes/refine-physical-trajectory/design.md#one-fixed-half-chart-step-comparison-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and v5 readers unchanged

## Context and constraints

The qualified arithmetic draft needs authenticated original inputs and truthful
proposal evidence before it can enter the separately qualified trial pipeline.
This bounded unit adds that boundary using manufactured archives only. The existing
fixed midpoint and strict original scientific gates remain unchanged. No real
saved-data midpoint/prediction/audit, resources, SPICE or propagation is performed.

## Options considered

- Reuse the SLSQP proposal schema by inventing optimizer records: reject false provenance.
- Build a generic multi-method framework: reject unnecessary scope and new contracts.
- Add narrow raw-input, fixed-proposal and independent ready-audit adapters: select;
  reuse the qualified arithmetic and old helpers by exact identity.

## Decision and rationale

The reader accepts exactly eight pinned raw roles, rejects malformed/duplicate/
nonfinite JSON and malformed measured archives, captures observed hashes before
refusal and checks original context/units/model/word/source/audit joins. The producer
makes one deterministic construction attempt after admission, retaining reached
model/draft snapshots, first error and available input identities on refusal.
New fixed-step proposal/diagnostics schemas state zero optimizer calls and explicit
not-applicable solver/repair data. No successful SLSQP dispatch is fabricated.

The auditor shares strict raw bytes/metadata I/O, independently repeats input and
schema joins and uses the separately qualified integer/bit arithmetic verifier.
It never calls the producer constructor or its admitted-bundle reader. It binds
raw proposal/input/source bytes, endpoint/model/Cp/word/diagnostic snapshots and
rechecks identities after audit. A ready packet means proposal evidence only:
outer proposal/audit native_authorized=false, internal draft native_ready=false.
There is no native dispatcher or real execution authority in this unit.

Preserve original replay semantics: model.r0 is authenticated against its original
sixteenth baseline. No new exact historical full-first/full-last SI or residual
identity gate is imposed. The separate ADR0348 experiment-comparability premise
for a future new baseline-first versus0344 full-first remains pending, before any
candidate objective; existing physical replay tolerances remain unchanged.

## Evidence and verification

[Result summary](experiments/0350-fixed-step-protocol-result.json),
[evidence capsule](experiments/0350-fixed-step-protocol-evidence.zip) and
[document verification](experiments/0350-document-verification.json) retain the
frozen sources, independent initial/final review, development failure description,
full test logs, guard receipts and exact final caller stdout. Complete newly
introduced groups passed55 methods: raw-input21, producer12, independent audit14,
connected raw-authentication/constructor/audit8. They cover raw/source/model/word/
context/old-audit forgery, malformed/nonfinite input, truthful refusal/first-error
snapshots, strict schema discrimination, no invented solver/native authority,
independent manufactured dyadic midpoint/control oracle and late deadline vetoes.

Twenty-three source/meta files frozen;14 inherited files match0349 exactly. Child
suite1.5706691659870557s; inclusive caller1.6488004999700934s<60. Returned/stored
receipts, final readback/source equality, outer exit0 and process-group absence
pass. Provisional caller JSON alone cannot prove final success: retained stdout
follows fsync/final deadline assertion, and any outer failure vetoes acceptance.
Scientific/native import blocker recorded zero attempts. The old40-method cohort
and unchanged public portable/live suites were not repeated; public runtime/tests/
CI/dependencies remain unchanged. Ruff --no-cache and strict validation pass.

Initial source review identified inconsistent malformed-ZIP error normalization;
the reader and auditor now normalize this to ValueError. A focused artificial
run then passed13/14: one test wrongly required a particular layer's error prefix.
The retained development record identifies the first error; the corrected test
accepts the normalized error and separately injects BadZipFile to exercise the
auditor catch. Final14/14 and complete55/55 pass. No scientific threshold, model,
real input or failed real experiment was changed or retried.

## Consequences and revisit conditions

Full E21.2 remains unchecked. Next connect retained refusal/partial evidence,
fixed trial/caller schema branches, exact pre-candidate baseline-comparability
stop and independent complete-result diagnostics; then qualify all newly affected
connected artificial paths under the existing guards. Do not repeat this unchanged
successful cohort. ACTIVE five-minute automation may continue that ordinary scope.
E21.3 remains a separate explicit boundary after full qualification and commit/push.
These manufactured tests provide no new actual improvement, feasible command pair,
convergence, target closure, physical accuracy, M3 completion or safety evidence.

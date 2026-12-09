# 0355 — Admit the retained fixed proposal to an audit-only path

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted for design only
Implementation: not started; E21.5 and E21.6 remain pending
Verification: byte/source facts and independent contract/document review; no numerical evaluation
Scope / milestone: M3; E21.4 retained E21.3 proposal admission
Base revision: `b441e9c0dc5b0d6515da1be1fb31fc830e50e6f7`, clean pushed dev before this design
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-fixed-half-chart-step-without-changing-the-model-or-gates), [design](../../openspec/changes/refine-physical-trajectory/design.md#retained-fixed-proposal-audit-admission-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; preserves [ADR0353](0353-record-fixed-step-parent-import-failure.md) and [ADR0354](0354-fix-isolated-parent-bootstrap.md)

## Context and constraints

E21.3 consumed its sole constructor. Its child saved a ready proposal, but the
parent exited1 on missing fixed_audit and completion remains false. ADR0354 repairs
bootstrap on artificial metadata; it neither repairs that historical completion
nor independently verifies the proposal. The user now requests a design only.

Static source inspection confirms ordinary fixed_parent.prior_completion requires
eligible completion, no parent error and external exit0; run_phase applies it before
proposal-audit. The retained failure cannot pass. fixed_caller.ready recognizes
metadata only and cannot replace independent scientific admission. No pending phase
is considered successful or authorized merely because its child could be invoked.

## Options considered

- Repeat construction or rewrite the failed parent/completion: reject; destroys
  consumed-run provenance and is outside the request.
- Add a general skip-prior-completion switch: reject; would weaken every phase,
  including native admission, and accept failures beyond the observed defect.
- Add one narrow retained-evidence adapter for proposal-audit only: select. Reuse
  unchanged audit mathematics and guard, with a separate admission record.

## Decision and rationale

### Immutable input and failure proof

Pin the entire0353 capsule SHA256
`0ca04bf48032efbcc8ab564914060734fdfd36a72cc6037e0531611ae613288e`,
its closed manifest, summary and original ready proposal SHA256
`9383ad10a042aac571dd71c535f16a0e25f65e69343829120b4b7f92df407343`.
Read originals through a fixed archive-member map; no recursive file discovery,
reserialization, proposal regeneration or modification of0353 paths. A fresh copy
may relocate paths only; all original scientific input/proposal bytes remain exact.
Retain the original config and authority as historical proof, not a current grant.

Admission requires the complete closed28-source/12-input identity cohort, original
config/authority/producer claim, raw child stdout equal to proposal, returned receipt
equal to stored receipt, guard exit0/no timeout/no error, timely recorded guard and
parent/external readbacks, cleanup and absence of late/caller-error vetoes. Preserve
the actual parent first error exactly
`ModuleNotFoundError: No module named 'fixed_audit'`, parent/tool exit1 and completion
false, with exact cross-hashes. Verify the sealed post-observation and output member
set show zero later proposal-audit/native/result-audit dispatches. Capsule identity
is the authority for this finite evidence set; path absence in a fresh directory
alone proves nothing about prior executions. Unknown errors, missing evidence,
mutation, late/failed child, scientific refusal or another failure class refuse.

### Separate record, sources and authority

Use a distinct `ariadna-retained-fixed-proposal-admission-v1` record. Its closed
contract binds original capsule/summary/member hashes, proposal and original
authority/config/claim hashes, retained negative completion/tool facts, original
28-source/12-input cohort, current adapter/source/config/runtime/revision identities,
and the future audit-only authority/claim/output paths. Record
`eligible_for_independent_proposal_audit=true` only after metadata checks;
`producer_completion_eligible=false`, `proposal_scientifically_admitted=false` and
`native_authorized=false` remain explicit. A refusal retains its first error and
does not launch a child. This record is never an ordinary phase completion and is
not accepted by prior_completion or any native/result-audit reader.

Preserve the proposal's exact16-file workbook_source_sha256 map. Those sources do
not include fixed_parent.py and are byte-identical across0353/0354. The remaining
original production cohort is also unchanged except the qualified0354 parent;
bind that difference explicitly. Pin the new adapter separately; do not edit the
proposal's source map to make a new controller look like historical producer code.
No numerical helper, scientific input, command word, model or gate changes.

Implementation needs a thin audit-only caller, not a new phase framework. It must
bootstrap dependencies explicitly in a fresh pinned isolated Python process and
invoke unchanged fixed_entry in proposal-audit mode under unchanged run_saved.
Do not invoke fixed_parent.run_phase on a fabricated successful producer or add
a permissive fallback to its ordinary prior-completion checks. The new config
binds the same12 raw inputs and exact proposal at relocated paths plus a new
exclusive output; old config/authority/receipts are never overwritten.

This document grants no real execution. After separate artificial qualification,
commit/push and explicit audit instruction, a new audit-only authority must bind
the clean qualified revision, original episode/capsule/proposal identity, closed
current sources/runtime/config and output paths. Counts permit one proposal audit
and zero constructor/native/result-audit dispatches. Use one canonical authority-side
exclusive claim keyed by the original capsule/proposal, outside output directories
and outside immutable0353 evidence; atomically claim before launch. The fixed claim
location must be bound by the authority and checked on resume, even for a different
output directory. Its namespace is contract-fixed across grants and output roots,
never selectable by a new authority or config. Retained Git evidence plus that local claim prevent ordinary
replay; they are not a distributed or deletion-resistant execution ledger. A missing
or inconsistent previously recorded claim stops for review, never silent renewal.
An attempted audit consumes this grant on success, refusal, error or timeout.

### Independent audit and stopping conditions

Keep the original eight scientific raw roles and four supporting archive/summary
roles, original command coupling/domain/mass/novelty checks, exact word identities
and Decimal60 prediction gates. Reuse fixed_protocol_audit.audit_proposal unchanged;
metadata admission never evaluates its mathematics. The later numerical audit
checks the retained original proposal, not a reconstructed replacement.

Future metadata preparation has its own inclusive60s ceiling. The sole independent
proposal-audit retains its inclusive60s ceiling, measured by real monotonic parent
and child guards through imports, reads, computation, final stdout/receipt readback
and cleanup; exclude no post-processing and reset no deadline on resume. Recheck
all source/raw/config/admission/authority/claim identities after readback. Require
actual timely outer exit0, returned/stored receipt and payload/stdout identity,
first-error-free complete audit result, unchanged original source/input/proposal
bindings, no late veto and absent child process group. A late external observation
or failure refuses even if a saved payload says ready/passed. Preserve every outcome
and pause. At most one numerical audit; no rerun to repair a receipt.

An audit PASS means independently checked proposal evidence only. Keep
native_authorized=false; no physical preflight/resources/SPICE/objective/arc or
result-audit dispatch follows. Existing native prerequisites and all original
60/60/180/60s and3objective/9arc/120sphysical ceilings remain unchanged; this design
provides no alternate native continuation path. E21.3 remains incomplete.

## Consequences and revisit conditions

The saved proposal can later be checked without falsifying the failed producer or
repeating construction. This is specific to the pinned0353 import failure, not a
general recovery policy. Changed sources, inputs, receipts, failure class or a
consumed audit need a separate decision; no fallback or relaxed scientific gates.

E21.5 will qualify the narrow adapter with artificial archives and fresh isolated
processes: preserved failed completion, exact positive metadata case and independent
audit dispatch substitution; corrupt/missing/extra members, false/boolean counts,
wrong error/exit/source/raw/config/authority/aliases, duplicate/relocated claims,
mutations, late/error/partial responses, stdout/receipt mismatch and cleanup failures.
Assert zero constructor/native/scientific calls and no genuine resource reads.
Keep numerical auditor sources unchanged rather than repeat old mathematical suites.
E21.6 reserves one later explicitly instructed saved audit after qualification.
Both remain pending; automation stays PAUSED. No feasibility, nominal trajectory
improvement, physical accuracy, target closure, M3 completion or safety is established.

## Evidence and verification

[Source/byte facts](experiments/0355-retained-admission-source-facts.json) retain
original capsule/member and source identities, copied failure metadata and static
function locations. Both prior capsule manifests were byte-verified;16 scientific
sources match and only the parent differs among28 production sources. Source review
imports or executes no archived helper and performs no scientific arithmetic.
[Independent draft review](experiments/0355-draft-review.json) and
[document verification](experiments/0355-document-verification.json) bind this design
and its OpenSpec updates. Check links/anchors, scoped diff, protected history,
legacy identity and strict OpenSpec validation. Runtime/tests/CI/dependencies remain
unchanged; no tests, constructor, numerical audit, SPICE or integration run here.

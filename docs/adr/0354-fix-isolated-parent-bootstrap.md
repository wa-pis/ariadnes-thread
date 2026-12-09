# 0354 — Bootstrap the isolated fixed-step parent consistently

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted
Implementation: complete narrow archived parent repair; saved-real continuation not implemented
Verification: 16 new metadata-only methods PASS; fresh isolated real-branch startup, legacy control and independent source/evidence review
Scope / milestone: M3; E21.2a bootstrap regression repair
Base revision: `262b1181d0a14c762194df1cb6e2713ea044cf04`, clean pushed dev during qualification
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-fixed-half-chart-step-without-changing-the-model-or-gates), [repair](../../openspec/changes/refine-physical-trajectory/design.md#isolated-parent-bootstrap-repair-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; repairs the source gap recorded in [ADR0353](0353-record-fixed-step-parent-import-failure.md), preserving that outcome

## Context and constraints

The user requests a fixed_audit loading repair, fresh isolated artificial checks,
ADR/OpenSpec and commit/push, without repeating the constructor or scientific work.
ADR0353 consumed one real constructor: ready child, failed parent and ineligible
completion. That proposal and all failed receipts remain unchanged and cannot be
promoted by a code fix. This stage grants no saved-real-data continuation.

## Options considered

- Add the workbook to sys.path or rely on qualification preloads: reject; would
  mask the observed cold-start defect and weaken explicit local loading.
- Change scientific helpers or rerun construction: reject; unrelated and outside
  the user's scope. Scientific implementations and inputs are unchanged.
- Move the existing dependency bootstrap before the real/manufactured split: select.
  This is the entire production change; no loader framework or recovery mode is added.

## Decision and rationale

After existing authority/source/config/twelve-input identity checks, both parent
branches load missing local dependencies in order fixed_inputs, fixed_audit,
fixed_protocol_audit. The manufactured real-hash denylist remains inside its branch.
The real isolated interpreter check, original clocks, phase counts, ceilings,
claims, receipts, readback, cleanup and scientific gates are unchanged. Exactly
one of28 production source/meta files changes;27 helpers match0352 byte-for-byte.

One new test file runs16 methods in fresh pinned Python -I -B processes. Workers
start without those dependencies or a workbook search path and exercise actual
parent.main/run_phase/admission with launcher=None, caller.ready and protocol
metadata diagnostics. Only parent.launch's delegated scientific child command is
substituted: unchanged run_saved guards an actual child that copies manufactured
opaque JSON bytes. It never calls a constructor. Model/draft placeholders contain
no scientific operands. A separate manufactured-branch case checks common bootstrap.
Fixture authorities with mode=real exercise the actual branch but are fabricated
metadata, not real experiment/native execution grants. Metadata acceptance here
is explicitly not scientific proposal or domain admissibility.

The old parent control reproduces exactly ModuleNotFoundError fixed_audit after
an eligible opaque child response. The repaired real parent records eligible
completion. Refused/malformed diagnostics, invented solver, boolean counts, wrong
source/raw/revision/mode/limits, aliases, failed/missing child output and raw mutation
after child all stop. Exact stdout/receipt identity and process cleanup pass.
Import, function-call and file-open blockers report zero forbidden attempts in the
final16 cases; no numerical constructor, prediction, audit, resource, SPICE or
integration function runs. The real0353 proposal is neither read as an operand
nor evaluated. All checks use opaque metadata, counts, hashes and administrative time.

## Evidence and verification

[Summary](experiments/0354-parent-bootstrap-result.json),
[capsule](experiments/0354-parent-bootstrap-evidence.zip),
[independent draft review](experiments/0354-draft-review.json) and
[document verification](experiments/0354-document-verification.json) retain the
new parent, single regression file, original parent control,31 frozen sources,
all artificial cases/full logs/receipts, source reviews and initial/final outcomes.
Final16 methods PASS under the unchanged60s guard; inclusive4.735564833s, actual
outer exit0, returned/stored receipt identity, source freeze and process absence pass.
The production repair hash is
`70b4a35cc0d568372568c1adf986cffb848b1e78a86e09f811d33c3420ba646a`.

Initial artificial qualification failed16 methods because an overbroad test blocker
rejected measured.py module definitions eagerly loaded by fixed_inputs. It stopped
before child dispatch or scientific function bodies. That fixture and all failures
remain in superseded-attempt-01. The fixture now permits module definitions while
continuing to block their scientific functions, and saves its diagnostic result
before asserting blocker success. A fresh complete final cohort passes. The parent
repair itself did not change between these two artificial runs.

Ruff, strict OpenSpec, local links/anchors, scoped diff, protected history and legacy
identity are checked. Public runtime/tests/CI/dependencies remain unchanged. The
complete newly affected16-method metadata cohort is run; earlier mathematical
cohorts and the public portable/live suite are not repeated. In particular live
SPICE tests are outside the user's explicit no-scientific-work scope.

## Consequences and revisit conditions

This repairs and verifies the cold parent loading seam, not the numerical meaning
of the retained command pair. E21.3 remains incomplete and ariadna-m3 PAUSED.
Any future admission of the saved proposal requires a separately specified contract
that preserves the failed parent record, independently audits the original bytes
and never repeats construction or invents successful prior completion. No such
adapter, authority or run is created here. No physical/M3/target-closure/safety result.

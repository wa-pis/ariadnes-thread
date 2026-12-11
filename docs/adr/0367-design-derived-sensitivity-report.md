# 0367 — Derive a new report from the retained sensitivity observations

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted; design only
Implementation: not started; qualification and real-data execution reserved
Scope / milestone: M3; E22 derived comparison evidence, no physical evaluations
Base revision: `305064b78248880abf0535f7ff49bbf792333a11`, clean pushed dev
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e22-derived-report-contract), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-derive-a-distinct-report-without-rewriting-retained-observations)
Supersedes / Superseded by: none; both failed audit records and original data remain immutable

## Context and constraints

[ADR0363](0363-record-sensitivity-audit-refusal.md) retained the complete native
52-row/156-arc collection and a metadata audit refusal. The separate corrected
readback in [ADR0365](0365-record-saved-sensitivity-arithmetic-refusal.md) refused
a span-contrast SI component. [ADR0366](0366-round-diagnostic-contrasts-once.md)
reproduced premature-rounding errors on manufactured observations and qualified
corrected producer diagnostics under the unchanged independent analyzer.
No corrected report on the real observations exists yet.

The user requests a design and documentation only. This stage may read source,
recorded outcomes and archive inventories/hashes; it does not call admission,
derivation, the numerical analyzer, SPICE or integration on real data. Runtime,
physical commands/observations, scientific gates and consumed grants stay fixed.

## Options considered

- Replace diagnostics inside the original raw file, or re-run the old audit on
  that edited object as though it were historical output: reject; destroys lineage.
- Repeat native collection: reject; the original observations are complete.
- Produce a separately identified report, then independently check it against the
  authenticated original observations: select. Reuse the maintained admission,
  producer, mathematical analyzer and watchdog; no executable historical adapter.

## Fixed inputs and provenance joins

| Input | SHA256 / identity |
| --- | --- |
| Original closed capsule, 0363-sensitivity-evidence.zip | `14f52942f981c84139cbc5a9c3bb44cec61c37ebcb69767e7f48c2ebb10bc375` |
| Original raw member, episode/episode/raw.json | `9b60b7faba507970ae6068332848e830b9411e1dc3620961f9c8f48618a61653` |
| Second failed-audit capsule, 0365-saved-audit-evidence.zip | `8685dba719952ebf930b513452fdcf8d0468b1bf5719c09ac4c97a015314c931` |
| Original observation scope | Both existing profiles, 52 ordered rows, 156 attempted/completed arcs; SI, SSB/J2000, TDB seconds since J2000. |
| Arithmetic | Qualified ADR0366 producer; unchanged independent analyzer and `1e-7 + 1e-12*abs(expected)` display comparison. |

Authenticate the same bytes that are read: unique safe ZIP names, exact closed
manifest inventory and every member hash for both capsules. Do not execute or
extract archived sources. Reuse original request/input/source/evaluator/log/claim/
completion and timing admission. Original source pins bind archived source bytes;
current producer and checker inventories/hashes are recorded separately.

Join the second capsule's manifest and archive-request capsule pin to the first
capsule; join its claim to that archive request, its request source map to its
archived sources, and its stdout/return to its failed completion. Both original
audit completions must retain exit2, passed=false, null audit hash and absent
successful audit report, with their original claim/completion/stderr identities.
The original raw hash identifies the exact observations used by both attempts.
Never trust obsolete absolute paths, old PIDs or equality with today's sources.

## New report and maintained entry

Extend the existing private module entry with
`derive-archive CAPSULE SHA256 FAILED_AUDIT_CAPSULE FAILED_SHA256 OUTPUT` and
`audit-derived OUTPUT`. Reuse the existing ZIP authentication, receipt validation,
exclusive writes, source checks and process-group watchdog; preserve existing
`run`, `audit` and `audit-archive` behavior. No public API or dependency change.

For any later real episode, its separately accepted execution request fixes the
source-capsule pair, qualified method/source identity and one canonical output/claim
location before dispatch. The caller refuses relocation or an already consumed
claim; changing OUTPUT cannot create a fresh grant. Artificial qualification must
cover that guard without a new general registry/framework.

Derivation creates one exclusive new directory, request and consumed claim before
its cold worker. The worker emits `derived-report.json` with schema
`ariadna-e22-derived-diagnostics-v1`, status `derived-comparison-only`, fixed source
capsule/raw/request identities, original-diagnostics hash defined as
SHA256(cli._bytes(original_raw["diagnostics"])), both failed
claims/completions/stderr hashes and statuses, original/current source maps,
context/units/row identifiers and corrected diagnostics. No new or edited row
states, residual words, commands, settings, masses or original clocks are output
as replacement observations. Store the report hash in its completion receipt.
Scientific acceptance and model adoption remain false.

Diagnostics contain all 24 columns, 12 span contrasts, 12 profile contrasts and
both baseline-replay records, using the qualified exact-intermediate arithmetic.
Include a deterministic inventory of changed diagnostic leaves: path, unit,
original value and derived value. For two numeric values include absolute
difference and the existing display-tolerance comparison; for a null/reason change
use an explicit classification change with no fabricated numeric difference.
Traverse in fixed order; original values come only from the pinned old diagnostic
object. Require identical shape and profile/axis/factor/parameter-unit descriptors.
Recompute zero/null/reason classifications under the unchanged mathematical rules;
any changed classification must be recorded and independently verified. No changed gate, new sample,
selection of favorable fields or removal of a failed comparison is permitted.

## Independent acceptance

A separate fresh pinned Python -I -B audit process authenticates both original
capsules again, the new request/claim/completion/report hash, and current source
inventories before and after readback. It reconstructs the original rows/context
from the first capsule, not from copied producer observations. It verifies report
lineage, descriptors and changed-leaf inventory independently.

For mathematical checking, construct only an in-memory view of the authenticated
original raw object with its diagnostics field set to the new report diagnostics,
then invoke the unchanged independent `audit_result`. Every other original field
is retained exactly. Never serialize this view as a repaired raw file, mutate the
original object/file or import producer arithmetic into the audit path. This
verifies a newly derived comparison, not the old producer's diagnostic output.
Producer diagnostics are imported lazily inside derivation only; shared provenance
code must not import producer arithmetic into the audit process. Derivation has
its own receipt/status; an audit-only supervisor must not classify it as a pass.

The new audit.json identifies evidence_kind=derived-e22-comparison, the exact
report/raw hashes and both failed statuses. Only a timely complete mathematical
and provenance pass can set derived_diagnostics_verified=true; old diagnostics
accepted stays false. Process completion, derived-evidence acceptance, predictive
usefulness, target closure and physical accuracy remain separate fields/claims.
Neither a successful new report nor its audit promotes an old execution or audit.

## Time, work and failure budget

| New offline phase | Bound |
| --- | ---: |
| Derivation including authentication, cold bootstrap, output and external readback | 60 s |
| Independent audit including repeated authentication, bootstrap, output/readback | 60 s |
| Whole new episode through final parent receipt/readback and cleanup | 150 s |
| Input observation sets / rows / diagnostic columns | 1 / 52 / 24 |
| New evaluations, native arcs, SPICE queries, optimizers | 0 / 0 / 0 / 0 |

The qualified caller starts one monotonic episode clock and outer watchdog before
creating the cold CLI process or reading input/source bytes; pass its deadline
through the maintained parent/workers. Retain the actual outer exit/readback,
not just worker timestamps. Each phase also
has its own first-entry clock and is clipped by the original new episode deadline;
no row or recovery resets either. Original native/audit times are validated within
their retained clock records, never compared with the new monotonic start. They
are not extended. Hard watchdogs and post-return late veto include actual parent
exit/readback/cleanup; OS cleanup is not claimed to be preemptible.

The retained early-rejecting audit used 0.13213 s; the manufactured corrected 52-row witness
used about 0.00547 s. These are planning observations, not measured complete-analysis cost or real-report
bounds.
Keep the existing 60 s offline cap per phase; the additional 30 s total margin
covers orchestration, finalization and cleanup. Full-volume artificial cold
qualification must demonstrate these bounds with original and derived artifacts,
not just pure arithmetic timing, before any real-data authorization.

Audit starts only after complete timely derivation, actual exit0, no late veto,
unchanged sources and successful report/receipt/hash readback. A saved report alone
never promotes a failed process.
Preserve the first failure/partial result, stage/exit/logs/counters and deadlines
under exclusive paths. A missing, altered, late or inconsistent prerequisite
prevents acceptance; no repair in place, automatic retry, new namespace retry or
reset of consumed phases follows. A failed derivation is not passed to numeric
audit. Do not add recovery semantics in this implementation.

## Qualification and authorization boundary

Next implementation must test the actual cold pair on full artificial52 data
with populated history, cancellation, both prior refusals and independently
expected values. Cover capsule/lineage/source/row/report/inventory corruption,
missing/aliased evidence, duplicate keys/members, nonfinite values, empty optional
stdout, partial derivation, failed child, timeout/late receipt and existing-output
refusal; verify both old capsules remain byte-identical and no native import/call.
Run focused tests, complete portable/live regressions, Ruff and strict OpenSpec
on frozen source; pin the qualified revision and retain timing/evidence.

E22.3/E22.4 and both failed audits remain failed/incomplete even if the new derived
report is accepted; only its own task/report may pass.

Implementation, qualification and a later single real-data episode are separate
tasks. This design authorizes neither implementation nor execution today. Real
execution needs a separate user instruction after qualification and fresh input/
source/resource admission. No ephemeris resources are needed for this offline
report. Automation remains PAUSED. M3/task3.9, model adoption, target closure and
mission safety remain open even if the derived report later passes.

## Consequences and revisit conditions

This retains a reproducible corrected report without losing original failures.
It adds two private modes and a small provenance adapter, not another numerical
model or framework. If unchanged analysis rejects the new report, preserve that
result and localize it without relaxing tolerances. Revisit only for a demonstrated
contract, capacity or source-integrity problem; do not infer real success from
ADR0366's artificial qualification.

## Evidence and verification

Design-only source/outcome review and byte inventory: first capsule87 members,
449491 compressed /1855791 uncompressed bytes; second58 members,256388 /913087 bytes.
Only inventories, recorded metadata and hashes were inspected; no numerical real
admission/derivation/audit or runtime tests were run. [Independent design review](experiments/0367-independent-review.json) found no
blocking issue; its final status/claim notes were applied.
[Document verification](experiments/0367-document-verification.json) records local
links, historical obligations, protected runtime/evidence identities, diff and
strict OpenSpec. Existing ADR0366 tests are reused by unchanged code identity,
not rerun or treated as qualification of this unimplemented path.

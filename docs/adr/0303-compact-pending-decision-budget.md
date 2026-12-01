# 0303 — Compact pending decisions within the existing evidence budget

Date: 2026-12-01 (Europe/Samara)
Decision status: accepted (design only, requested by the user)
Implementation: not started; source/contract review only, no new qualification or native authority
Scope / milestone: M3, F18.32b; proposed F18.32c artificial correction
Base revision: 253550493854aac0745001da8b0d8b328d10f2fc
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-qualify-actual-owner-readback-on-a-fixed-analytic-fixture)
Supersedes / Superseded by: none; extends [0302](0302-preserve-connected-binding-capacity-refusal.md) and [0301](0301-bind-diagnostic-wrappers-to-fresh-cohort.md), preserving their evidence

## Context and constraints

The user requested design, OpenSpec/ADR, commit/push only: no implementation or
new runs. ADR0302 remains one failed frozen artificial invocation, seven passes
and one connected capacity refusal, not a completed native binding. Removing the
32634byte duplicate draft can clear its first refusal, but does not budget every
subsequent record or establish physical accuracy.

Read-only inspection found a second issue: supervisor-adapter.py:295 writes
`execution/runner-result.json` on both branches through its private65536byte
writer, outside the enclosing lock/quota. Only command-witness files are
artificial-only. The0302 outer accountant counts this copy after creation.
Its seven measured passes remain evidence for their tested boundaries; they do
not prove complete prospective native storage enforcement. Original sources and
all historical evidence remain immutable.

The [machine contract](experiments/0303-compact-decision-design.json) pins all18
retained sources and lists every writer, exact field projection, dependency chain,
conditional envelopes, unchanged limits and later focused checks. Source/design
review is bounded by1800s after repository orientation, with2MiB retained design
evidence; it executes no candidate or scientific code.

## Options considered

- Raise2MiB, reduce native/oracle allowances, truncate full reports or omit checks:
  reject; none preserves the existing contract.
- Compact the pending draft alone: insufficient; it clears one saved refusal but
  leaves the unguarded adapter copy and later records unresolved.
- Compact only duplicated pending metadata and route that one adapter copy through
  the existing shared writer: selected design. No new controller or dependency.

## Decision and rationale

### Compact pending wire and unchanged full decision

Use pending-only schema `ariadna.f18.full-owner-pending-decision.v1`, exact keys
`schema`, `stage`, `mode`, `status`, `base_revision`, `profile`, `execution_decision`.
The status is `PENDING_INDEPENDENT_REVIEW`; each pin is exactly `{path, bytes,
sha256}`. The raw record is at most1024bytes. Require existing strict JSON/type,
normalized fixed-path, symlink, nonfinite and duplicate-key refusals; reject bool
sizes, extra/missing fields, old full drafts, null/`$ref` and unresolved templates.

Construct the full final decision in memory, encode/hash it, construct and write
the profile with that prospective final pin, then write the compact draft pinning
the exact profile bytes and the same final pin. The profile never pins its draft;
the final decision never pins profile raw bytes, its own identity or the draft.
Keep the existing sorted JSON/default separators and escaping/UTF-8/newline encoder.

Retain the full v1 decision's exact9keys and8expected-pin groups. Project those
groups, base, contract SHA and gate/interpreter pins from the exact profile; native
and artificial stage/status selection remains fixed. For the same **new frozen
profile**, reconstruction must produce the existing full v1 construction's exact
bytes. New sources/root/base necessarily change historical0302 hashes; equality
with those historical bytes is not claimed.

The reviewer reconstructs independently rather than calling preparation as its
oracle. It retains all53source/10native/11resource/25ledger/86history/eight-control
checks, raw profile/draft readbacks, gate/interpreter observations and review
bindings. Both invoker branches recheck compact pins and reconstruct before
sealing the full decision. The unchanged separate gate still checks the full
v1 decision against the profile and rereads all required evidence. Preserve actual
proof/choice refusal before payload access or postpacket creation, successful
external reviewer-return observation, original clock, once/fsync and no-retry rules.

### Complete accounting and remaining records

Keep these disjoint reservations through terminal, even if a process-group leader
has exited or inactivity remains unknown:

| Fixed allowance | Bytes |
| --- | ---: |
| Original named inner files and shared inner logs | 1701978 |
| Two PGID records | 64 |
| Four shared outer log paths combined | 2048 |
| Existing direct marker/caller/launcher slots | 103424 |
| Existing terminal slot | 65536 |
| **Fixed total** | **1873050** |
| **Ordinary records available within2097152** | **224102** |

All copied sources, mapping/profile/draft/full decision, preflight/review seals,
dispatch/gate/admission records, runner-result and entry stdout, caller tool
output/observation, collector return/observation and postpacket records share
that224102byte pool. The contract enumerates success and preflight/timeout/
overflow/cleanup/preservation failure paths. There is no native operator-seal;
that record and artificial command witnesses belong to the separate fake path.
Operational-after is written then renamed, counted once. External reviewer-return
retention also uses this accounting, never an unbounded out-of-band file.

Extend the existing shared writer only for exact `root/execution/runner-result.json`
and route the adapter's full copy through its pre-open lock/quota with the original
packet deadline. Verify the pinned helper and regular fixed parent/leaf; retain
65536byte raw maximum, original inner runner, record contents and earliest-failure
precedence. No general nested-file writer is added. Entry stdout remains an
ordinary guarded2048byte stream, not another full prepaid allowance.

Every ordinary write is charged before opening against current usage plus all
fixed reserves. A quota error is a failure, never successful completion. The
prepaid terminal is the last coordinator record and consumes its slot once; no
later unreserved outer write is permitted. Retain all direct/inner/log reserves
if descendant inactivity is unknown. A post-terminal size/readback check must
not count the terminal twice or release reservations. No deadline is reset.

### Positive envelope is conditional, not a new cap or observed pass

Static0302 copied controls+gate total92935bytes; its native mapping is29690bytes
(the fake connected mapping was32528). A planning allocation is:

| Ordinary allocation | Bytes |
| --- | ---: |
| Frozen copied controls/gate + native mapping | 122625 |
| Profile | 34816 |
| Full final decision | 32768 |
| Compact pending record | 1024 |
| Start/preservation-before/preflight/review/observed-review success records | 6656 |
| Remaining positive records, individually listed in the contract | 24064 |
| **Conditional ordinary total** | **221953** |
| **Headroom for copied-source growth and envelope changes** | **2149** |

These are proposed success-shape proof obligations, not measured native sizes,
new raw caps or permission to truncate data. At future source freeze, independently
bound every serialized success object and dynamic field/cardinality, copied-source
growth, namespace and pin consequences. Reconcile all contributions within the
same224102byte pool. An unproved envelope or negative headroom is NOT_READY and
blocks a qualification/native dispatch; this design alone does not establish fit.

For the saved failed fake example only, replacing32634bytes with at most1024 saves
at least31610bytes: after its32637byte full decision, ordinary usage would be at
most197121bytes, leaving at least26981bytes **before later records**. This is
arithmetic on retained sizes, not a rerun or native prediction.

Arbitrary65536byte failure reports cannot all coexist. They keep their existing
raw maxima but may refuse before opening when the shared pool is exhausted.
Preserve the earliest failure/available original receipts, prepaid terminal and
UNKNOWN counts; never discard numerical fields, promote pending receipts, or
claim complete diagnostic copies when a write did not happen. Cleanup/detach/
preservation checks still execute and can fail; an allocation cannot bypass them.

### Minimal future change and verification boundary

Preparation/reviewer/invoker change only pending construction/readback; run-once
adds the exact runner-result guard and the adapter uses it. Propagate reader →
admission → entry/gate/reviewer pins, source/control pins, four-operator manifest,
templates/fixtures and exact18 external software proof. Keep the full NOT_ADMITTED
decision template's role; no nineteenth source role or self-referential proof.

Reserve fresh0304 candidate/artificial namespaces and proof/choice endpoints in
the contract without creating them. Nativev2 roots and reserved F18.33 stage remain
unchanged and absent. Negative0302 proof never admits changed sources. Later native
work still needs a distinct committed choice after complete software qualification.

Proposed F18.32c requires separate authorization:1800s preparation/source review,
then at most one120s cold/durable artificial invocation only after an exact frozen
budget is proven. Cover compact parity/shape/pin/1024–1025 boundaries, changed pin
chains, one connected fake path, runner-result pre-open/concurrency limits and
all remaining/terminal records. Retain0302's seven unchanged passes separately;
repeat only changed behavior. Keep preflight<600, packet60/producer45/audit10by55/
final5/failure-only65,2048+63488/65536logs,2MiB, all8/2oracle/count and SI gates.

## Consequences and revisit conditions

This design removes duplicate pending pin maps and closes a named writer gap in
the planned correction while retaining fail-closed quotas. Positive envelope
proof and all implementation/qualification remain pending. A need for a larger
pool, changed scientific input, generic writer or weakened check requires a new
explicit contract; it is not an implicit fallback. Automation remains PAUSED.

No new implementation, test, experiment, native/scientific import, SPICE query,
integration, mount or resource read occurred. F18.32/F18.27/native actual,
physicalF0/strictM3, admissible commands,99percent and mission safety remain open.
Consumed0295/0285 choices, old roots, runtime/tests/CI/dependencies, main/remotes,
moon_to_mars.py and historical artifacts are preserved.

## Evidence and verification

Source pins, full writer inventory and documentary arithmetic are in the design
contract; independent reviews and [documentary verification](experiments/0303-doc-verification.json)
record source/contract findings, protected history, links, diff and strict OpenSpec
validation. No candidate was imported or executed; runtime tests and Ruff were
not rerun for this documentation-only stage. Acceptance is design acceptance,
not implementation completion, successful full-budget qualification or authority.

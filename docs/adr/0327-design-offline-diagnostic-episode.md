# 0327 — Design one offline diagnostic episode

Date: 2026-12-06 (Europe/Samara)
Decision status: accepted for design and subsequent manufactured-only preparation
Implementation: E17.6 design complete; E17.7 caller not implemented
Verification: static source/contract and documentation checks only; no calculation
Scope / milestone: M3 archived diagnostic workflow; no public API or physical change
Base revision: `4f8705690587769352dc41e81aba8d18012f25db`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-observe-one-versioned-offline-diagnostic-episode), [complete contract](../../openspec/changes/refine-physical-trajectory/design.md#one-offline-diagnostic-episode-after-e175-2026-12-06), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and consumed E17.3 remain immutable

## Context and constraints

The user asks to resume automation and continue after [ADR0326](0326-qualify-refusal-diagnostics.md).
The five-minute heartbeat has been reactivated and its stale E17.1 prompt replaced.
Routine design and manufactured caller qualification may proceed. The reserved
new real attempt still requires a concrete qualified contract and an explicit
user decision; resuming automation does not silently grant E17.8 or native work.

E17.5 qualifies retained diagnostics on 85 manufactured methods. It delivers no
new real orchestrator. [ADR0324](0324-retain-bounded-proposal-refusal.md)'s old
controller stops on producer exit1 and opens proposal-mode admission only for
ready; that is the wrong routing for a diagnostic-only refusal study. The lost
historical result cannot be recovered. Another solve would be new evidence,
not recovery and not a rerun authorized by the previous E17.3 grant.

## Options considered, decision and rationale

Do not extend the physical trial route or create a generic workflow/guard service.
Select the smallest dedicated offline caller: one unchanged v2 producer followed,
only after bounded consistent completion, by one independent diagnostics-mode
readback. The complete contract is in the linked OpenSpec design. Reuse unchanged
guard/import blocker and all 24 qualified Python sources/policy; no solver, box,
model, tolerances, physical profile, dependencies or public interfaces change.

A normal child exit1 with a matched no-proposal packet may receive diagnostic
readback, while retaining the guard's actual failure rather than relabelling it
PASS. Timeout, late/missing/corrupt output or ambiguous process evidence stops.
Even ready plus verified diagnostics cannot dispatch native work or claim a valid
command. The old guard keeps only the first error; an expected CalledProcessError
cannot prove absence of all subsequent OS errors. Preserve this limitation rather
than inventing guarantees or modifying cleanup ownership.

No new kernel/resource checks or physical environment are needed for an offline
path that never invokes them. Administrative prechecks do not reconstruct model
or candidate arithmetic; the single qualified independent audit owns its readback.
Preserve fresh outputs, raw/source identities, original clocks and one-attempt
accounting. Existing physical gates remain binding and untested by this episode.

## Consequences and revisit conditions

This provides a bounded route to inspect the actual retained return of a future
attempt without confusing diagnostic integrity and command admissibility. It adds
only caller/fixture work in E17.7. Reuse the unchanged E17.5 qualification by exact
identity; a caller change does not justify another 85-test replay or live mission
suite. If a changed source affects that contract, run its affected checks normally.
Interrupted-process durability or complete secondary OS-error reporting would
need a separate named guard requirement; neither is promised here.

E17.6 is design only. E17.7 may continue on manufactured inputs under the user's
resumption; before any E17.8 real preparation/solve, pause the automation and ask
the reserved decision on the tested fixed contract. No real input payload,
SPICE/integration, physical resource read, new candidate, solver/audit arithmetic
or scientific experiment occurs here. Mission closure/M3/safety remain open.

## Evidence and verification

[Independent design review](experiments/0327-design-review.json) and
[design verification](experiments/0327-design-verification.json) bind exact drafts,
source/archive/policy/input-role identities, static routing/guard facts, measurable
scenarios, local links/anchors, legacy/history/diff and strict OpenSpec. Source
inspection reads only authenticated Python/text/metadata members in ADR0326 and
the old ADR0324 controller; it never extracts their real input payloads. Runtime
and manufactured numerical tests are not rerun for this design-only stage.

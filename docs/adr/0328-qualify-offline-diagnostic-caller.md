# 0328 — Qualify the offline diagnostic caller

Date: 2026-12-06 (Europe/Samara)
Decision status: accepted for manufactured caller qualification only
Implementation: E17.7 archived caller and manufactured checks complete
Verification: 25 new manufactured methods PASS; no real saved-data run
Scope / milestone: M3 diagnostic orchestration; no public API or physical change
Base revision: `430de9fc80e3277b0f887f5ac07f44783282b40e`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-observe-one-versioned-offline-diagnostic-episode), [contract](../../openspec/changes/refine-physical-trajectory/design.md#one-offline-diagnostic-episode-after-e175-2026-12-06), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and consumed E17.3 are immutable

## Context and constraints

The user's automation resumption authorizes E17.7's manufactured-only preparation
under [ADR0327](0327-design-offline-diagnostic-episode.md). E17.8 real preparation/
solve is reserved for a later explicit decision. [ADR0326](0326-qualify-refusal-diagnostics.md)
qualifies the existing producer/auditor on85 methods; none of those sources or
mathematical/physical policies is changed or rerun here.

## Options considered, decision and rationale

Add the minimal dedicated archived caller and its fabricated process/evidence
checks. Reuse unchanged run_saved.py, import blocker,24 qualified sources and
retained policy. No runtime package, guard, workflow service, retry system,
optimizer, public CLI, dependency or force-model change is needed. Extending the
physical trial route would introduce authority this diagnostic task does not have.

Only fixed producer and diagnostics-mode child argv exist, each under the original
60 s guard. Expected exit1 stays a failed producer with its original first_error;
a matching bounded no-proposal packet may receive diagnostic-only readback.
Timeout, signal, late/missing/corrupt output, mismatched identities or ambiguous
cleanup stop without another child. Ready never opens native admission. Source/
contract/interpreter/context/grant/destination/raw pins are administrative checks;
no model, solver, candidate or numeric audit function is called by the controller.

Manufactured work requires injected child execution and rejects known real input
roles before payload access. A real call requires a separately trusted explicit
authorization and the fixed real input identities; the standalone entry does not
provide a real-authorization flag. The exclusive local grant claim prevents reuse
at another destination; it is administrative one-attempt accounting, not an
authentication service or cryptographic proof of a user's decision. Future E17.8
must bind the actual approval record and qualified caller before preparation.

All diagnostic statuses terminate with ready/admissible/native and scientific/
physical/safety flags false. Process failure, observation integrity and diagnostic
verdict remain separate. The unchanged guard preserves only its first error;
readable logs/receipts, actual timing, pins and observed absent groups do not prove
absence of every later OS error or durable output after interruption/storage loss.

## Evidence and verification

[Qualification result](experiments/0328-offline-caller-result.json) and
[immutable sources, manufactured logs and independent reviews](experiments/0328-offline-caller-evidence.zip)
retain 25 methods, 27 frozen Python source pins, exact metadata pins,
the original60 s process receipt and full argv/cwd/stdout/stderr. Existing85
E17.5 methods are reused by source/evidence identity, not repeated. The complete
new caller suite uses fabricated files, injected guards/clocks/context/process-
group observations and administrative subprocess checks; no producer/solver or
numerical audit executes. Expected errors inside negative tests are not process
qualification failures. Development static/check repairs, if any, stay in the
new evidence; prior history is never overwritten.

Coverage verifies normal ready/refusal routing, all diagnostic verdicts, exact
raw/source/schema/exit/flag identities, preflight/grant/destination/real-role denial,
timeout/signal/partial/late/output errors, mismatched receipts/logs, source/input
mutation, cleanup and one-producer/one-auditor ceilings with zero native dispatch.
Independent exact-source/evidence review, applicable Ruff and
[documentation verification](experiments/0328-doc-verification.json) cover archive
CRC/pins, links/anchors, protected history, legacy file, diff and strict OpenSpec.
Runtime/tests/CI/dependencies remain unchanged; full portable/live pytest is not
rerun for this archived repair and the explicit no-SPICE scope remains.

## Consequences and next boundary

E17.7 qualifies only manufactured orchestration. It proves no real optimizer
outcome, command admissibility, physical accuracy, target closure, M3 or safety.
No real input payload, physical resource, SPICE/native/integration or real-data
solve is read or executed here. E17.3 remains consumed. Automation ariadna-m3 is
PAUSED at the reserved E17.8 decision: whether to allow one new fixed-input
offline producer attempt plus one diagnostics-mode audit,60 s each, with no
physical/native continuation even on ready. No retry or relaxed gates follows.

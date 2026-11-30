# 0299 — Diagnose the zero stderr capture budget

Date: 2026-11-30 (Europe/Samara)
Decision status: accepted (saved-record/source diagnosis only)
Implementation / verification: F18.29 complete; diagnostic repair proposed, not implemented; F18.27 incomplete
Scope / milestone: M3, diagnose the consumed synthetic native launch failure without another execution
Measured base revision: fdf687d91056e559e048ef259ad1b1780c1b6bec
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [design](../../openspec/changes/refine-physical-trajectory/design.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-qualify-actual-owner-readback-on-a-fixed-analytic-fixture)
Supersedes / Superseded by: none; continues [0298](0298-preserve-full-owner-native-failure.md) without altering its failed episode

## Context and constraints

The user selected saved-record/frozen-source diagnosis, without a new run. The
0295 native choice is consumed. The retained failure says `streamed log byte cap`,
producer output and stderr are empty, and the enclosing operator reported a
secondary JSONDecodeError. Empty output cannot establish the rejected message,
its emitter, its total size or how far native execution progressed.

## Options considered

- Interpret the cap refusal as a greater-than-64KiB flood or a numerical failure:
  rejected; those claims have no saved evidence.
- Retry the consumed episode, probe the interpreter/sandbox or change a cap now:
  rejected; outside the selected read-only scope.
- Inspect five pinned source files and eight selected saved records, independently
  review the causal chain and propose the smallest diagnostic repair: selected.

## Decision and rationale

The frozen launcher explicitly constructs `_Evidence(work, 0)` and gives
`producer.stderr.log` a per-file cap of zero. The watcher passes nonempty stderr
chunks to that writer, which keeps the allowed prefix before raising. At zero
capacity this retains zero bytes and raises `streamed log byte cap` for any
nonempty chunk. Under that pinned path the saved refusal is consistent with a
nonempty stderr read; it does not demonstrate a 64KiB overflow or silence.

The watched command spans sandbox-exec, the private interpreter and native-entry.
The rejected text and its originating component are lost. Native calls,
callbacks, outcomes, analytic arcs and whether numerical computation began stay
UNKNOWN. Parsing empty producer JSON then masks the first failure with a second
reporting error; it supplies no missing numerical evidence.

Budget review also found that the inner cap is63488bytes, collector stdout/stderr
copies share2048bytes, and caller stderr separately permits65536bytes. These
sites do not establish enforced shared accounting for all outer logs. The
independent review corrected the initial overly broad D5 wording in a separate
immutable clarification; both versions remain in evidence.

The proposed next software-only change is bounded nonzero stderr capture and
preservation of the first failure before parsing producer output. Explicitly
account every outer log/copy within the existing2048byte reserve, retaining the
inner63488/total65536byte and2MiB evidence limits. Use a fresh versioned candidate
cohort and artificial checks for one-byte stderr, exact boundary/overflow,
combined budgets, empty/malformed producer, UNKNOWN counters, cleanup and clocks.
This proposal is not implementation or execution authority. Do not patch the
frozen18 sources, consumed root, earlier proofs or historical evidence.

## Evidence and verification

- [Result](experiments/0299-saved-launch-diagnosis.json) and
  [evidence archive](experiments/0299-saved-launch-diagnosis-evidence.zip) pin the
  five source copies, eight selected members of0298, source findings, separate D5
  clarification and independent review PASS with no remaining findings.
- Source sites: archived launch-once.py76–102; owner-run.py97–139/193;
  invoke-once.py177–224; run-once.py62–66. The archive pins exact bytes, not only
  paths. Empty producer.json is deliberately retained as opaque empty evidence.
- The original source/saved review clock, including independent review and
  file/directory fsync closure, was371.521342542s<600. Actual tool observation is
  separate from the unchanged pending receipt. Documentary publication follows
  outside that closed source phase.
- [Documentary verification](experiments/0299-doc-verification.json) checks pins,
  protected history, links, diff and strict OpenSpec. No project/native import,
  test, SPICE query, integration, resource mount or new native run was performed.
  Runtime/tests/CI/dependencies are unchanged; fullsuite/live/Ruff were not rerun.

## Consequences and revisit conditions

We identified why diagnostics were discarded, not the underlying native error.
F18.27 remains incomplete and automation ariadna-m3 remains PAUSED. A separately
scoped software repair/artificial qualification can address these two reporting
seams; a native retry still needs a new explicit decision. PhysicalF0/strictM3,
an admissible command pair,99-percent probability and mission safety remain open.

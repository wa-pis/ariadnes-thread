# 0300 — Retain bounded launch diagnostics and the first failure

Date: 2026-11-30 (Europe/Samara)
Decision status: accepted (software-only repair, explicitly authorized by the user)
Implementation / verification: complete for three artificial diagnostic seams; independent reviews PASS; no native binding/adoption/run
Scope / milestone: M3, F18.30 artificial diagnostic qualification
Base revision: db687ffcde451e2fc5e266593359cd1b42247241
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-qualify-actual-owner-readback-on-a-fixed-analytic-fixture)
Supersedes / Superseded by: none; implements the proposal in [0299](0299-diagnose-zero-stderr-budget.md), preserving its diagnosis and [0298](0298-preserve-full-owner-native-failure.md)

## Context and constraints

A zero stderr cap discarded the original diagnostic, after which producer JSON
parsing masked the retained launch failure. The user authorized the minimal
software repair and artificial checks, keeping all limits and forbidding another
native run. Frozen0296/0297 sources, consumed roots and earlier evidence stay
immutable. No new native qualification or authority follows from this repair.

## Options considered

- Increase the total cap or retry to obtain the lost message: rejected.
- Give each wrapper a separate2048bytes: rejected; duplicates exceed the reserve.
- Reuse the existing writer and place shared accounting in the existing import-safe
  outer collector, with first-failure classification in invoke: selected.

## Decision and rationale

Prepare three versioned replacement candidates only: launch-once.py, run-once.py
and invoke-once.py. Keep the four outer log identities closed and count all
copies against one2048byte reserve; inner logs remain63488bytes, combined logs
65536bytes and all evidence2MiB. Each layer uses remaining capacity left by the
completed lower layer, retaining an exclusive bounded prefix before refusal.
Do not add a controller, dependency or new native entry. Make run-once import-safe
so the enclosing layers reuse its accounting without running a packet.

Read the bounded launcher receipt first. A failure wins immediately; after a
passed/unavailable receipt also inspect bounded caller-output for a later failure.
A failed lower result supplies the primary failure and UNKNOWN
counters; optional producer/audit parsing cannot replace it. Completed evidence
still needs the unchanged native eight-outcome/two-arc acceptance predicate.
This validates software predicates using synthetic words, not native outcomes.

Bound implementation/source review to1800s and one focused artificial invocation
to120s including external durability observation. Use disposable synthetic unit
fixtures with recorded raw-byte/count/hash assertions; cleanup them normally,
never historical/actual diagnostics. Retained root remains2MiB/64KiB. No project
runtime/test/dependency changes are planned; if any become necessary, complete
portable/live checks are additionally required before completion.

## Consequences and revisit conditions

A future separately admitted episode can retain a bounded diagnostic prefix.
This cannot reconstruct the lost message or complete F18.27. The three replacement
candidates are not an adopted/rebound native cohort; existing proof and consumed
choice cannot admit them. Automation remains PAUSED. Physical gates are unchanged.

## Evidence and verification

The first26-method artificial invocation completed in0.328345042s with18passes,
8failures and0errors; known-group cleanup passed. All eight failures occurred in
the test fixture's exact argv assertion, before substituting the harmless worker:
macOS resolved profile `/var/...` to `/private/var/...`. This is a harness-path
failure, not an observed wrapper or numerical failure. Preserve this failed run.

A fresh0300-correction namespace changes only that expected argument to
`str(path.resolve())`, its explicit test namespace and selection of the exact
eight blocked methods. The three replacement candidate bytes and all limits are
unchanged. The already successful18methods are not repeated. Re-review/freeze and
correction preparation share the original1800s implementation clock; one separate
<=120s artificial invocation checks only those eight cases. This routine software
test correction is within the user's F18.30 implementation instruction, and grants
no native/scientific retry. It does not relabel the first run as successful.

- [Readable three-file code diff](experiments/0300-diagnostic-seams.patch),
  [qualified result](experiments/0300-diagnostic-seams-qualification.json) and
  [immutable source/test/evidence archive](experiments/0300-diagnostic-seams-evidence.zip).
- The corrected eight methods passed with0failures/errors in0.207664292s after
  external file/directory fsync. Together with18 retained earlier passes, this
  qualifies26distinct cases across34executions; it is not one all-green26-run.
- Initial/corrected source preparation closed at896.124208416/1060.833506916s
  from the same original clock, below1800s. Both external invocations were below
  120s; pending disk receipts remain unchanged and separate actual tool returns
  supply final observations. Known-group cleanup left no remaining groups/errors.
- Exact7file freezes and unchanged3replacement candidate identities were checked
  independently. Source and saved review PASS confirm prefixes1/2048/2049->2048,
  combined budgets, primary failure/UNKNOWN, short writes, fsync/clock negatives,
  cleanup and the unchanged success predicate. Synthetic success words are not
  native outcomes. The failed first episode and all old18sources remain preserved.
- Targeted isolated/no-cache Ruff critical rules E9/F63/F7/F82 passed for temporary
  sources. [Documentary verification](experiments/0300-doc-verification.json)
  checks prior blobs, exact archive/diff/source pins, links and strict OpenSpec.
  Repository runtime/tests/CI/dependencies stayed unchanged; the full portable/live
  suite and full repository Ruff were not repeated. All verification used
  artificial fixtures or read-only static/saved data, with zero native/SPICE/
  integration/mount activity and no new scientific experiment.

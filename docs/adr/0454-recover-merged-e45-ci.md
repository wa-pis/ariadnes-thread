# 0454 — Recover merged E45 qualification on Ubuntu

Date: 2026-12-25
Decision status: accepted within the user's CI/E45.2 integration authorization.
Implementation: test/workflow recovery and focused verification complete; final complete hosted CI pending.
Scope / milestone: operational E45.2 qualification recovery, M3/task 3.9.
Base revision: published merge `380fbc5cbfe4c855c91471f5c5b50995cd1336b4`, preserving `dff8d3d` and `0e860d8`.
Related OpenSpec: [integration task](../../openspec/changes/refine-physical-trajectory/tasks.md#e45--rebaseline-the-accepted-ignition-seam), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-integrate-ci-repairs-with-exact-e45-source-authority).
Supersedes: none. Supplements [ADR0453](0453-integrate-ci-with-ignition-qualification.md); all original scientific authorities and qualification artifacts remain immutable.

## Context and constraints

The ordinary merge was pushed and actual origin/dev verified at `380fbc5`.
Its first [hosted CI](https://github.com/wa-pis/ariadnes-thread/actions/runs/51697084219)
failed. Ruff passed. Ubuntu live completed 484 passes / 47 explicit platform
skips, with 531 selected, no failures/errors and identical clean snapshots.
This differs from the retained Mac qualification's 531 passes / no skips.

Portable reached its 150-minute step cancellation. Saved events contain
12,154 selected, 7,768 started, 7,767 completed: 7,741 passed, 25 skipped and
one failed. One further test was interrupted mid-call and 4,386 were not
started. No completed portable JUnit/result/after-snapshot exists. The failed
assertion preceded cancellation: static E45 admission correctly refused the
Linux `tudatpy/kernel.so` digest, while the test unconditionally expected the
retained Darwin installed prefix. Its isolated child imported no science.
The original production guard is correct and must not be bypassed.

The partial event phases sum to 149.207 minutes; E45 artificial cold-entry
checks account for 67.509 minutes. The padded chain completed; cancellation
occurred during its following full-size cold test. Source inspection does
not support blaming repeated hashing of the newly retained mission archives:
these E45 fixtures copy sources/collectors and build their own manufactured
packs. They repeatedly authenticate those packs independently, as required.

## Options considered

- Retain 150/180-minute portable scheduling: it already cancelled a required
  incomplete suite and cannot establish compatibility.
- Cache or shard the independent large-pack checks: larger scope, with new
  isolation/completeness questions; defer optimization and preserve assertions.
- Correct the foreign-prefix test expectation and provide measured operational
  headroom, keeping every production source, collector, guard and test node.
  This is the selected minimal recovery.

## Decision and rationale

Keep the actual isolated, science-blocked static-admission child and every
original positive assertion. Require genuine positive admission on the pinned
current Darwin arm64 prefix. On a foreign prefix independently authenticate
all saved operands and predict the exact first original installed-file refusal;
require that actual refusal and zero scientific imports. Do not skip the test,
forge the prefix, repin installed binaries or patch production admission.

Set only portable pytest/job scheduling to 300/330 minutes; retain live 60/90
and all existing completion/order/JUnit/frozen-checkout/job-success gates.
Historical complete Ubuntu artifacts place the remaining matching nodes at
38.20–49.81 minutes, suggesting approximately 187–199 minutes total if those
rates recur. This is a conditional engineering estimate, not a measured total
or runtime bound. The selected cap adds conservative operational margin.
No scientific budget, force, profile, kernel, mass, command or tolerance changes.
The optional manually selected exact-Make job is not requested or dispatched.

Follow the [prospective recovery recipe](experiments/0454-merged-ci-recovery-plan.json):
focused static/CI tests and full-module Make transport, independent review,
Ruff, links/JSON/diff and strict OpenSpec; then commit/push and require both
complete frozen hosted lanes on the exact new commit. The retained successful
Mac full/native package remains evidence only for its own unchanged 164
production sources, two collectors and installed runtime. Do not relabel its
checkout snapshot as a new exact-Make run of modified test/workflow bytes,
or repeat that successful native package solely for this operational repair.

## Consequences and revisit conditions

This changes test expectation and operational scheduling, not scientific
acceptance. Retain the failed hosted run losslessly and keep E45.2/integration
open until final CI succeeds. An unexpected source/collector/input change or
new scientific failure invalidates carry-over claims and requires new review.
A new timeout would require fresh measurement, not a silent success or omitted
nodes. E45.3 remains unstarted and excluded; automation stays PAUSED.
Physical validation, target closure and M3/task 3.9 remain open.

## Evidence and verification

- [First merged CI result and lossless artifacts](experiments/0453-merged-ci-attempt1/result.json)
  preserve the original failure, partial events, live reports and exact per-file hashes.
- [Immutable Mac qualification](experiments/0453-integrated-ignition-qualification.json)
  remains unchanged; its source/API, collectors, numerical/native evidence and
  earlier infrastructure refusals are preserved in ADR0453.
- [Recovery verification](experiments/0454-ci-recovery/verification.json)
  records unchanged 164 production and two collector pins, the byte-identical
  original isolated child, unchanged test names/completion gates and local links.
- Focused static/current-entry/predictor checks: 43 passes / no skips in 5.61 s.
  Complete CI infrastructure module: 27 passes in 2.71 s through actual parent
  Make with CLI CONDA. Ruff and strict OpenSpec pass. V1 logs, its review
  correction, initial Ruff cache denial and a local link-parser refusal remain
  explicit; the corrected V2 checks pass.
- [Independent budget review](experiments/0454-ci-recovery/budget-review.json)
  preserves exact matched-node duration sums and conditional limitations.
  Final complete hosted portable/live qualification and recovery publication
  remain pending. No retained mission was executed.

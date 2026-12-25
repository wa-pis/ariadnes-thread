# 0454 — Recover merged E45 qualification on Ubuntu

Date: 2026-12-25
Decision status: accepted within the user's CI/E45.2 integration authorization.
Implementation: test/workflow recovery published at `fafdaf5`; complete frozen hosted CI and independent publication verification passed.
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
acceptance. Retain the failed hosted run losslessly. Completion requires both
final frozen CI lanes and remote verification; those gates are now satisfied
by the evidence below. An unexpected source/collector/input change or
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
  Complete hosted qualification and recovery publication now pass. No retained
  mission was executed.


## Final hosted result and publication

[CI51718719995](https://github.com/wa-pis/ariadnes-thread/actions/runs/51718719995)
measured exactly `fafdaf5e30372dbe53cc26d85ef24c84b3c50680` and completed all
four required jobs successfully. [Lossless result and artifact inventory](experiments/0454-merged-ci-result/result.json)
retain the actual runner reports, event streams, JUnit, environments, full
collections, source snapshots and GitHub metadata:

- Portable: 12,100 passes / 54 explicit skips, all 12,154 selected tests complete,
  zero failures/errors, pytest elapsed 12,006.803 s. Skips are 52 opt-in
  historical-environment checks, one pinned native Time ABI check and one
  unchanged SPK-inspection platform restriction.
- Ubuntu live: 484 passes / 47 explicit platform skips, all 531 selected tests
  complete, zero failures/errors, pytest elapsed 832.304 s. These 47 skips
  are not counted as executed tests or as the Mac qualification's 531 passes.
- Both jobs preserve identical clean before/after snapshots of 4,241 files;
  all 164 production sources, two collectors, immutable Q and reviewed recovery
  test/workflow bytes match their intended identities. Collection, actual start
  order, unique completed phase events and JUnit all agree exactly.

The [independent verifier](experiments/0454-merged-ci-result/independent-verifier.py)
and [passing review](experiments/0454-merged-ci-result/independent-verification.json)
read only saved reports and Git blobs, without tests, native calls or receipt
replay. Its earlier [V2 refusal](experiments/0454-merged-ci-result/prior-verification-v2.json)
is preserved: four class-method nodeids were incorrectly reconstructed as
directory paths from JUnit `classname`. V3 instead maps selected nodeids
forward to `(classname, name)` keys, preserving class/parameter components,
uniqueness and the original mandatory exact order. No completion gate is relaxed.

During CI, origin/dev advanced by documentation-only `ded19ba`, whose sole
parent is `fafdaf5`. Preserve that commit by fast-forward: its two changes are
the explorer Purpose description and a status note, with no requirement or
executable change. Saved actual-remote evidence, exact ancestry and unchanged
non-documentation bytes are verified separately. `ded19ba` and this final
documentation publication are not relabeled as measured CI heads. Original
Mac full Make/native evidence stays scoped to its own checkout/runtime; no
successful native package was repeated for this test/workflow recovery.

The default staged whitespace check flags five literal blank context lines,
including the final line, in the retained raw Git patch. Preserve its exact bytes
and indexed hash; read-only patch parsing reproduces the two original document
deltas. The standard staged whitespace check passes for every other path.
No authored source or document formatting exception is introduced.

E45.2, its integration and CI recovery are complete. E45.3 remains reserved,
unstarted and excluded; automation remains PAUSED. Separate execution
instruction and fresh input/runtime preflight still precede retained work.
No physical accuracy, target closure or M3/task 3.9 completion is claimed.

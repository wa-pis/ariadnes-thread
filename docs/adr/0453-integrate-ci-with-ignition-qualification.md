# 0453 — Integrate CI repairs with the E45 ignition implementation

Date: 2026-12-25
Decision status: accepted by explicit user integration authorization.
Implementation: integrated qualification complete; ordinary merge `380fbc5` and test/workflow recovery `fafdaf5` published, both required hosted lanes passed under ADR0454.
Scope / milestone: E45.2 integration and qualification, M3/task 3.9.
Base revisions: local `dff8d3d5e5ce3d30b54fb3cf3a27b97cbdc87ab8` and remote `0e860d850690db991dd342afef86ff899a315836`; common base `f78e1ef`.
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e45--rebaseline-the-accepted-ignition-seam), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-integrate-ci-repairs-with-exact-e45-source-authority).
Supersedes: none. Supplements [ADR0452](0452-design-accepted-ignition-rebaseline.md) with one exact source-compatibility profile; its physical contract and historical authorities remain unchanged.

## Context and constraints

E45.2 passed full portable/live and controlled-native qualification on its
original local source tree, retained in commit `1bd6e32`. Its normal publication
was rejected because origin/dev had advanced by 30 commits. The earlier
[blocker](experiments/0452-publication-blocker/publication-blocker.json) and
qualification remain immutable evidence for their original snapshots only.

Remote changes repair E23/E24 inward deadline rounding and portable campaign
locking, add CI observability and test admission, and retain an existing
payload prototype. Preserve those commits without adopting a later milestone.
Three overlapping paths require resolution: CURRENT_STATE.md and two native
test modules. Do not remove upstream CI tests or E45 tests to obtain a pass.
The full historical E44 controller stays archive-only; its portable static/
negative tests and current artificial native controls remain enabled.

The E45 source guard currently permits only its four capture/controller
changes. Four additional CI production paths differ; their exact old/new SHA
pairs are prospective inputs in the [integration plan](experiments/0453-ci-integration-plan.json).
No physical formula, force, kernel, command, target, mass, epoch, profile,
TNW, endpoint, domain, guard or tolerance is changed by this decision.

## Options considered

- Force-push or discard either history: rejected; would lose other work.
- Reuse the old qualification or allow arbitrary source changes: rejected;
  source/collector identity and actual tested tree differ.
- Preserve both histories with an ordinary merge, admit only the four reviewed
  CI replacements and freshly qualify the combined tree: selected.

## Decision and rationale

Use an explicit E45-only source-compatibility profile for exactly
`research_central_response_cli.py`, `research_central_trial_cli.py`,
`research_central_trial_native.py` and `research_orbit_campaign.py`, under
`src/space_nav/`. Each changed path must match its exact prospective old/new
SHA pair from the integration plan. Wrong old pin, wrong new pin, unknown
path, deletion and arbitrary unrelated source changes must refuse. Preserve
legacy E42/E43/E44 guards and the existing four E45 permitted paths. This
profile describes the reviewed CI repairs; it is not a wildcard/hash bypass.

Retain source compatibility in the fresh independently reviewed receipt and
inventory. Keep old E45 qualification and raw package unchanged; they must
not authenticate the combined tree. Use fresh output paths, source/collector
pins, a fresh controlled native package and a fresh qualification receipt.
No old retained run/audit claim may be consumed. Freeze all checkout files,
status, index and HEAD through both full lanes, including documentation.
Collect logs/resources outside the checkout; no artificial research quotas.

Before expensive qualification, compare actual remote dev read-only with the
pinned merge parent; recheck before publication. Run focused compatibility,
merge-resolution and complete small CI infrastructure tests first. Then run
both complete portable/live lanes, including one new full E45 manufactured
native package. Replay its final receipt separately in an isolated stdlib-only
process with all scientific roots blocked, and obtain independent source/API
and evidence reviews. Publish with normal push, preserving both parents;
verify actual remote hash and merged CI results. E45.3 remains unstarted and
explicitly outside this authorization.

## Consequences and revisit conditions

This repeats qualification because executable/test/collector bytes changed;
it does not repeat an unchanged scientific experiment. New evidence cannot
rewrite earlier failures or qualify a different tree by assertion. A newly
advanced remote, a different source replacement or any scientific change
requires an explicit new review and fresh matching evidence. No M4–M6, ML,
mission search, retained propagation or new payload work is selected.

## Evidence and verification

- [Fresh integrated qualification](experiments/0453-integrated-ignition-qualification.json),
  SHA256 `bee4c0399c2dca8c9d1ee38b062f4ebf01fa22c9d84275beef3352187079271c`,
  binds all 164 current sources, both collectors and the exact CI profile.
- [Full suites](experiments/0453-qualification/suite-summary.json): 12,101
  portable passes / 53 opt-in historical skips, then 531 live passes / no
  skips. All 4,086 checkout files, status, HEAD, MERGE_HEAD and raw/semantic
  index identities agree before/after. Portable pytest took 6,215.74 s;
  live took 1,258.13 s. Aggregate Make elapsed/CPU were 7,493.952/7,436.367 s;
  maximum reported RSS was 2,129,969,152 bytes. Per-lane CPU/RSS were not
  separately measured. CI timeouts were unchanged at that local stage; [ADR0454](0454-recover-merged-e45-ci.md) records the later hosted failure and prospective scheduling correction.
- The fresh manufactured native package completed 8,796 controller arcs,
  17,590 primitives and nine origin controls; first error is null. Maximum
  T2/T3 differences remain 0.009088955585391823 m,
  2.0618730823235526e-11 m/s and 9.094947017729282e-13 kg.
  This qualifies the maintained native engine with artificial dynamics.
- [Lossless archive descriptor](experiments/0453-qualification/controlled-evidence.json):
  13 parts, 863,601,262 bytes; joined SHA256
  `44c695f1b7069abae3c2c8441b2d90c13d41d3faf90111d9bf69878369ee8a18`.
  The manifest authenticates 211,107 files / 3,926,000,417 indexed bytes.
- [Independent source/API review](experiments/0453-qualification/source-api-review.json)
  and [Make regression review](experiments/0453-qualification/reviews/e45-integration-make-repair-review.json)
  pass. The [isolated receipt replay](experiments/0453-qualification/replay/e45-integration-qualification-replay-result.json)
  passes in 184.645 s, with scientific imports zero and retained run/audit
  claims unchanged. No preflight or retained mission was invoked.

Three infrastructure refusals remain explicit. The first partial full run
failed because nested Make inherited the parent's CLI CONDA override; its
failure and deliberate SIGINT after 3,444 passes are retained under
`prior-attempts/e45-integration-full-01`. The fixture now isolates Make
transport, preserves its deliberate CONDA-directory refusal and success,
and reproduces a real outer Make. Its complete module passes 27 tests
through the actual parent-Make command.

The second attempt inherited the observer's added `-x` into artificial
pytest, preventing its intended later-test observation. Original full
pytest behavior was restored; `prior-attempts/e45-integration-full-02`
retains that failure. No production change followed it.

The final Make itself exited 0, but its passive observer exited 1 after
counting `ori0` and pytest's `oricurrent` symlink as two fixture names.
[Separate append-only verification](experiments/0453-qualification/full/completion-resolution.json)
authenticates both raw names, one physical inode/package, all frozen
identities and both complete suites. The observer remains failed;
`result.json`, stderr and exit record are unchanged, and no fabricated
`complete.json` exists. Saved verification repairs bookkeeping only and
does not repeat Make, native controls or scientific work.

The first qualification assembler also refused a renamed summary key
before creating Q. Its original script/stderr are retained under
`assembly`; the corrected assembler uses the recorded `raw_make_result`.
The old ADR0452 qualification, raw archive and publication blocker are
immutable and qualify only their original tree.

The post-retention documentation copier reused an initially empty stdout
capture after the retention process completed. [Explicit correction](experiments/0453-qualification/assembly/post-retention-log-copy-correction.json)
preserves the completed log under a new filename and restores the original
capture from the unchanged external staging. The original retention index,
Q, source bytes and native archive are unchanged.

Normal merge publication and actual remote verification succeeded at `380fbc5`.
The first combined hosted CI failed; [ADR0454](0454-recover-merged-e45-ci.md)
preserves its incomplete portable lane and separate installed-prefix test
failure, and records the minimal recovery. Final [CI51718719995](https://github.com/wa-pis/ariadnes-thread/actions/runs/51718719995)
passed all four required jobs at `fafdaf5`: 12,100 portable passes / 54 explicit
skips, 484 live passes / 47 explicit platform skips, both clean and frozen at
4,241 files. [Independent publication verification](experiments/0454-merged-ci-result/independent-verification.json)
confirms exact order/completeness, unchanged sources/collectors/Q and preservation
of both histories. E45.2/integration are complete. E45.3 remains unstarted and excluded.
Physical validation and target closure remain false; M3/task 3.9 stays open.

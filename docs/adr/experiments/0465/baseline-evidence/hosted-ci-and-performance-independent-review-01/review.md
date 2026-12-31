# Read-only CI and performance-branch review

Latest observation: **2026-12-30 16:43:31 UTC**. The actual remote `dev` remains `ea9676c41b8e8c8bee094aca5467e86aaec9e5b4`; `fix/ci-performance` remains `0d3188bf856f3417eab2eda3fd959ca38db1fc0c`. No repository, workflow or process mutation was performed, and no tests were launched.

| Run | Exact HEAD | Fresh status |
| --- | --- | --- |
| [751 / 52577645212](https://github.com/wa-pis/ariadnes-thread/actions/runs/52577645212) | `0d3188bf…` | Completed, success; all four mandatory jobs succeeded. |
| [752 / 52577678747](https://github.com/wa-pis/ariadnes-thread/actions/runs/52577678747) | `0d3188bf…` | Completed, success; all four mandatory jobs succeeded. |
| [755 / 52645456580](https://github.com/wa-pis/ariadnes-thread/actions/runs/52645456580) | `9cc084f6…` | Completed, failure. |
| [756 / 52715125954](https://github.com/wa-pis/ariadnes-thread/actions/runs/52715125954) | `0c0adc26…` | Completed, failure. |
| [757 / 52735143805](https://github.com/wa-pis/ariadnes-thread/actions/runs/52735143805) | `ea9676c4…` | In progress. Python quality and live regression succeeded; portable required lane remains active. |

Run757's portable job `163248445908` started at 11:59:14 UTC; its required lane started at 12:05:35. The current workflow's 300-minute step bound corresponds approximately to 17:05:35 UTC, subject to GitHub runner scheduling/termination behavior. It is not a forecast of success. The fresh recent-dev collection contains no later dev run. No terminal result or partial-suite PASS is inferred.

The two completed performance-branch runs already provide genuine full-job success at their exact branch HEAD. Their portable required-lane steps lasted 189.2 and about 236.267 minutes; both mandatory completion/report checks succeeded. That is observed runtime variation, not evidence for a particular CPU, provider or hashing cause. Those runs do not qualify the seven later `dev` commits, the current numerical candidate, or the interrupted local Make run.

The previously retained CI755 report identifies the scale4096 norm assertion failure. The separate CI756 report authenticates one failed norm assertion plus **four additional setup errors** caused by manufactured runtime provenance disagreeing with the running Linux runtime. Preserve those reports and their original failed runs separately; do not collapse CI756 into the CI755 diagnosis. This read-only task did not attempt a repair or assume the current active CI757 outcome. [CI755 evidence](../ci755-scaling-rca-01/report.md), [CI756 evidence](../ci756-portable-failure-01/report.md).

## The two commits and compatibility with current dev

The remote comparison has common base `141a29fa6fbfc26d5bf1a7dbd809d7ea3e0e68e2`, with the performance branch **2 commits ahead and 7 behind** current dev:

1. `2dd0c11156c9d0b80ded46baf0cee7eca2f674c7` — observe portable variance and remaining checkout hashes.
2. `0d3188bf856f3417eab2eda3fd959ca38db1fc0c` — preserve diagnostic child signals and reporting boundaries.

The changes add passive process/host resource accounting, separate setup/call/teardown observations, a manual Linux portable-cost workflow, fixed-work calibration, continuous-CLI hash observation, and their infrastructure regressions. The signal correction limits the diagnostic driver's SIGTERM translation so instrumented children retain their original signal behavior. The test substitutions restore their real APIs before the active reporter executes.

There are **no production Python source changes, environment-specification changes, or changes to the mandatory `ci.yml` workflow** in these two commits. Existing scientific content checks remain in the measured source; the diagnostic workflow distinguishes two ordinary passes from a separate child-only instrumented pass and explicitly reports `full_lane_qualified=false`. It does not replace a full lane with timing observations.

Read-only `git apply --check` against external copies of the exact published dev files found conflicts only in `CURRENT_STATE.md` and `openspec/changes/refine-physical-trajectory/tasks.md`. The other ten changed files—including all code, tests, new workflow, ADR and measurement plan—passed the patch check. No code adaptation is currently required by the seven later dev commits. This is a textual compatibility result, not a merge or executed integrated test result.

The necessary integration adaptation is limited to reconciling those two documentation insertions with current E47 state. Preserve dev's current progress and qualification gates, retain the two commits' diagnostic scope, and record the actual successful751/752 receipts as historical branch qualification. Do not copy stale “pending”/old171-source state over the current183-source work, reopen superseded old milestones, or use those historical successes to mark the new E47 candidate qualified. Preserve the plan's exact historical subject revision unless intentionally commissioning a separately identified observation of another revision.

No merge, cherry-pick, fetch into canonical Git metadata, workflow dispatch, cancellation or retrigger was performed. The first generated check patch omitted Git's new-file marker and produced artificial `dev/null` errors; that generator defect was corrected in the retained v2 patch. Only v2 and the independently checked ten-file subset support the compatibility conclusion.

Raw connected GitHub GET results, request URLs and observation times are retained alongside `summary.json`. The API rejected two initial URL forms; accepted exact-SHA and repository-level collection URLs were then read successfully. `report-pins.json` authenticates the final report and evidence files. Any later CI757 terminal review must use a new observation, preserving this snapshot.

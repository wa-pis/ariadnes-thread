# CI757 timeout: independent operational review

This is a read-only review of the canonical checkout plus an external two-file
candidate. No canonical source, workflow, ref, process, claim or runtime was
changed. No full test or hosted workflow was launched.

The immutable CI757 portable log binds SHA256
`5c2c075251fb87797807e11959665853370d6cf2254b09e84280680a4d7d283a`.
It explicitly records the mandatory lane step being terminated at 300 minutes.
It is a failed, incomplete suite with four known runtime-fixture setup errors;
its successful quality/live jobs do not qualify the integrated new source.

The corrected independent start-line parser finds 8,442 starts. The last is
`test_research_orbit_span.py::test_full239_by717_and_all_confirmation_reserves_preserve_source_and_seed`.
The first parser found only 8,430 because twelve lines had text before the
`CI start:` marker; its original JSON remains preserved. The distinct v2 receipt
uses the complete marker pattern and agrees with root's count.

The start-to-next-start elapsed sums assign 4,344.053 seconds (72.401 minutes)
to E47 modules before interruption. All new node identifiers relative to the
prior complete run account for 4,361.837 seconds. The common-node start
intervals sum to 13,581.132 seconds; the prior run's corresponding setup/call/
teardown phases sum to 12,568.996 seconds. These are different measurement
scopes on different revisions and runners. They establish the substantial
additional coverage, not a causal hardware/CPU/BLAS/storage explanation.

The retained complete run52577678747 on `0d3188bf...` took14,128.591 seconds in
pytest, with12,562 selected nodes. Its actual events SHA is
`f9e72795f8e8f87fa3f498bd3f98bb806e830a6145ff9c8573df141886dd4cf1`.
Its4,315 nodes from the same cutoff onward account for1,155.744 phase seconds
(19.262 minutes). Adding this historical tail to the actual300-minute stop
gives319.262 minutes as a reference sum. It is not a forecast or duration
bound. The repaired four setup failures now execute more work, including two
cold persisted entry paths, whose final integrated Linux costs are unknown.
The18-test Mac fixture check is620.388 outer seconds and excludes those two
cold persisted paths; it cannot bound their Linux cost.

## Minimal proposal

The external `deadline-headroom-v1.patch` changes portable pytest300→345 minutes
and portable job330→360 minutes, plus the existing workflow regression's exact
expected values and the workflow comment. It preserves the same single
portable process, all selections, original test ordering, every native/audit
case, environment, runner type, live60/90 limits, quality checks, collection/
JUnit/source-identity gates and aggregate failure semantics. The45-minute
addition is operational headroom for the observed larger suite, not a research
quota, scientific tolerance, certified duration bound or guaranteed fix.

The360-minute job uses the published GitHub-hosted job ceiling and leaves15
minutes outside the lane step for environment preparation and evidence cleanup/
upload. CI757 itself spent about6.35 minutes before the lane; prior successful
uploads also took several minutes. This reserve is concrete operational
judgment, not a guarantee of artifact delivery after every possible failure.
See [GitHub Actions limits](https://docs.github.com/en/actions/reference/limits)
and [workflow timeout syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax),
consulted2026-12-30. An unavailable/incomplete future receipt still fails.

A parsed-YAML comparison confirms that only those two portable integer
operands differ. The exact proposed workflow regression passed in a distinct
external candidate:1 passed, actual raw0/exit0, empty stderr. `git apply --check`
passes against the concurrently maintained checkout. None of these focused
checks qualifies hosted execution.

No sharding, cache substitution, missing native proof, fixture bypass,
additional full lane, skip, fail-fast, concurrency modification or automatic
retry is introduced. Restructuring the full native qualification merely to
avoid this deadline would cost more verification and alter more contracts.
The integrated passive performance observers are useful for the next exact-head
run; they are instrumentation, not a claimed speedup.

Root must decide and integrate the exact patch, retain its rationale, rebind
any exact workflow pin in publication/preflight descriptors and require the
ordinary complete final integrated CI. If that still reaches its deadline,
the result remains failed and its new measured phase/resource evidence must
drive the next concrete optimization. The older branch green runs and the
interrupted local portable PASS cannot stand in for that gate.

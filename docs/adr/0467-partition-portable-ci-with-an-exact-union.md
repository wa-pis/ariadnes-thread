# 0467 — Partition portable CI with an exact union

Date: 2026-12-31
Decision status: accepted
Implementation: published Full06/base and derived Q0467 retained; Full08 frozen-checkout failure preserved; Full09 full/frozen/native-audit gates, base and distinct derived Q0470 retention pass; publication/hosted/preflight pending
Scope / milestone: E47.7 CI repair and subsequent authorized campaign continuation
Base revision: `0b47656641fd924956f07073c8f34a38424b8657`; subsequent reviewed auxiliary changes are not qualified by that revision alone
Related OpenSpec: [active requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-preserve-exact-e47-regression-coverage-across-portable-shards)
Supersedes / Superseded by: none; earlier scientific and CI evidence retains its original scope

## Context and constraints

[CI759](https://github.com/wa-pis/ariadnes-thread/actions/runs/52989392437)
failed on the exact base revision. Quality and live regression succeeded. The
portable required-lane step ran from 15:27:52 to 21:13:05 UTC on 2026-12-31,
345 min 13 s, then failed; mandatory completion verification was skipped.
Its uploaded artifact lacks the final pytest result, JUnit and after snapshot.
The final official job log explicitly records at21:13:05.1986138Z:
`The action 'Run complete required lane' has timed out after 345 minutes.`
This establishes the hosted step timeout; it does not establish an intrinsic
software deadlock or an exclusive cause of accumulated runtime.

The prior successful CI758 portable step took 292 min 06 s. These observations
show inadequate serial headroom; different runners and revisions do not establish
an exclusive cause or a measured speedup. A separate retained console snapshot
contains a two-million-character generated parameter ID. Seven explicit short
IDs preserve that test's exact inputs and assertions while bounding its labels.

The user authorizes integrated CI repair and the complete E47.7 campaign. Retain
all failures, genuine qualifications, accepted scientific states and consumed
claims. Keep original physics, source184 scientific implementation, solver and
physical gates unchanged. Required portable/live coverage remains complete.

## Options considered

- Keep one serial portable job: simplest execution, but its latest required
  step failed after 345 minutes. Raising limits does not establish reliable
  completion and is not the selected repair.
- Execute three deterministic whole-file portable partitions with an independent
  exact-union job: duplicates environment, collection and fixture overhead, but
  distributes independent work while retaining explicit complete coverage.

## Decision and rationale

Use three real portable jobs and one required union job. Retained CI758 phase
durations serve only as scheduling weights. Every shard recollects all four
inventories, executes genuine pytest through the existing recorder, verifies its
raw exit and exact completion, JUnit identities, checkout and actual Conda lock
replay, and uploads its own evidence. The union downloads three exact same-run
artifacts into separate directories, replays their evidence and proves disjoint
coverage of the reviewed complete portable inventory. Inventory updates require
explicit collection and review. A shorter parameter label requires an exact
old/new identity mapping, not removal of a case.

Quality, live regression, three portable jobs, union and aggregate are seven real
required jobs. Their final exact-revision admission must use the changed workflow
and actual job metadata. Old four-job gates and CI758 remain historical evidence.
Pin the download action to its verified immutable revision, retain its primary
source review, and keep the existing raw-exit/completion runner unchanged.

## Consequences and revisit conditions

Whole-file scheduling cannot split serial work inside one file. Three runner
environments and repeated session setup may increase total CPU. No reduction in
runtime or stable recovery is claimed before measured complete results. Revisit
assignment when an explicitly reviewed inventory changes or real phase timings
show an imbalanced shard. Missing, cancelled, substituted or incomplete artifacts
must fail the union; job success alone cannot establish scientific closure.

## Evidence and verification

The [lossless CI759 retention map](experiments/0467-ci-repair/ci759-terminal-01/retention-map.json)
and [supplement](experiments/0467-ci-repair/ci759-terminal-01/retention-supplement-01.json)
retain official ZIPs, final metadata, raw GET failures/successes, parsers and
[failed portable analysis](experiments/0467-ci-repair/ci759-terminal-01/portable/report.json).
The unsealed events contain8540 whole passes/25 skips and three partial tuples;
stdout contains8600 passes/25 skips and reaches66%. The streams differ and do
not establish a completed portable lane. No failed test phase is present in
the available prefix; absence of final seals prevents a global PASS claim.

The external preparation retains the first nonpassing independent review and its
manufactured raw-Conda/JUnit substitution witnesses. The repaired implementation
must reject these controls and pass the retained actual CI758 identity/lock replay.
The [preparation/failure review map](experiments/0467-ci-repair/sharding-preparation-01/retention-map.json)
and [actual baseline review](experiments/0467-ci-repair/baseline-review-01/retention-map.json)
retain the source review and exact collected extension. Integrated182 checks,
OEM88 checks, Ruff and strict OpenSpec pass. The actual four inventories contain
13466 all/12934 portable/532 live/53 archive nodes. Exactly36 new infrastructure
nodes and the seven IDs-only bijection preserve old coverage. Independently
reviewed portable partitions are3907/4473/4554; scheduling weights remain unchanged.
The first isolated-mode collection failed on a sibling-module import and is
preserved; the maintained ordinary script invocation then collected successfully.

Full05 subsequently ended naturally with a failed portable lane:12801 passed,
8 failed,72 errors,53 historical skips and532 deselected live tests. Live did
not run. Checkout snapshots remain byte-identical; this failure produces no Q.
[ADR0468](0468-preserve-independent-test-archives-with-cow.md) retains the
independent storage diagnosis, the test-only independent-copy fix and its actual
208-check integration. The new genuine inventories contain13481 all/12949
portable/532 live/53 archive nodes. The reviewed extension retains15 added copy
checks, all old identities and all359 weights; the new complete partitions are
3907/4488/4554. The earlier12934-node baseline above remains historical.

Full06 (`numerical-ci-qualification-20261231-06`) finished naturally with
raw0/exit0/success true. Portable passed12896 tests with53 historical skips and
532 deselections in11079.21s; live passed532 with12949 deselections in1234.93s.
Make took12350.609510208s wall/12270.404029s CPU with peak RSS1867415552 bytes.
Before and after snapshots match `36761fcf…`; the184 scientific sources
`a2dbd04c…` and workflow `4255118e…` remain unchanged. All six core births are
gone, native termination is reason1/status0, and the original power assertion
was released. The additional assertion owner also exited naturally with raw0.
The maintained audit passed raw0 with empty stderr in9.006948s, verifying
same-generation native packages, unchanged claims and zero scientific imports.

The [continuation source and operational map](experiments/0467-ci-repair/full06-continuation-preparation-01/retention-map.json)
retains the reviewed, unexecuted derived-Q/launch helpers and direct OS sleep
diagnostics. The [terminal evidence map](experiments/0468-ci-storage/full06-terminal-01/retention-map.json)
retains genuine completion/audit/retainer receipts, the633-check independent
terminal review and6269-check actual-copy/document review, including failed
reviewer attempts. Original descriptor paths and bytes remain unchanged.

Base [Q0467-base](experiments/0467-base-qualification.json) `3fd4bc47…` is
retained from the Full06 same-generation native fixtures. The retainer passed
raw0/empty stderr in575.620968792s wall/558.717343s CPU, replayed saved receipts
and consumed zero claims, with no scientific imports, native recollection or
mission dispatch. Its last frozen gate preceded the first canonical write.
Derived all-seven [Q0467](experiments/0467-qualification.json)
`a2353412c29161eed1aa8c62fb23fd95deeadf0b7453faf1b3c1a705e777fa52` is retained. The genuine producer returned raw0
in 1812.502956 s monotonic/1754.715088 s CPU. Independent candidate review
checked all 52807 parent files, 64 outer-owner files, five claim entries and ten
custody snapshots; actual-retention review checked17585 files with only nine
old Markdown documents changed. Original Q0465/6f accepted-parent, Q0466
and failed Full05 authority remain distinct.

Full06/Q0467 and published `1b5dfd01…` retain their original scope; CI760 ended FAILURE after the portable inventory refused platform-dependent errno IDs. [ADR0469](0469-stabilize-portable-errno-test-identities.md) retains the symbolic repair. [ADR0470](0470-bound-artificial-test-consumer-lifetimes.md) records the actual-target ID regression and bounded successful artificial-clone lifetime. Focused 34/Ruff and the adopted 12957-node baseline's 190-check review remain valid for unchanged source/test/baseline bytes: 13489 all/12957 portable/532 live/53 archive nodes, all 359 weights/historical metadata unchanged and exact 4340/4304/4313 partition union.

[Full08 failed-freeze evidence](experiments/0470-test-lifecycle/full08-failed-freeze-01/formal-release.json) records raw0/exit0: 12904 portable passes/53 historical skips/532 deselections in 10988.68 s, then 532 live passes/12957 deselections in 1298.81 s. Its final result nevertheless has `success=false` and `frozen_checkout=false`; the saved before/after comparison differs only in the Git index, with subtype and actor unknown. Passing suites do not admit this failed qualification. Natural failed-owner closeout and the maintained audit (`success=false`, `cleanup_complete=true`, raw0) are complete; all six recorded PIDs and both exact jobs are absent. Full07 never launched. Full09 completed 12904 portable passes/53 historical skips/532 deselections in 10872.46 s and 532 live passes/12957 deselections in 1279.29 s. Make returned raw0/exit0 in 12190.170201083994 s wall/11575.235544 s CPU with peak RSS 1,595,998,208 bytes, `success=true`, `frozen_checkout=true` and `diagnostic_lifecycle_frozen=true`; natural native cleanup and the maintained completion/root audits pass. Base [Q0470-base](experiments/0470-base-qualification.json) `166cf5577f81f246b9c0b99e1c5b089cffbbbf718cf5d160719febf83f264273` is retained from the genuine `postfull-retention-readiness-09/retainer-process-03` raw0/empty-stderr completion (889.1799820830056 s); owned Git marker release then returned raw0 with unchanged index bytes. Distinct [derived Q0470](experiments/0470-qualification.json) `d8ca00b5011896dce249fcd5d975d61967388fc663fc08f3c20a2aa06b22e760` retains the qualification-only selected all-seven route with `initial_action=model-validation`, `retained_executed=false`, `physical_validation=false` and `target_closure=false`. Current publication/hosted/preflight admission remains pending; no new all-seven physical episode is executed or consumed. Scientific source184 `a2dbd04c…`, workflow `4255118e…`, tests and baseline are unchanged.

The [added-metadata incident](experiments/0470-test-lifecycle/full09-added-metadata-01/retention-map.json) preserves both failed base attempts01/02, quarantine01 refusal, quarantine02 success followed by seven recreated caches, and the unknown writer/mechanism. Combined source04/quarantine03 returned raw0: 61 added caches backed up (381,172 bytes), original scientific names restored, no scientific-member mutations or payload reads. Six scoped native open-file samples found no matching handles; that does not identify or exclude a writer. Three process/log samples at 18:45:57–18:46:01 UTC showed no active qualification or science in the diagnostic scope; the final same diagnostic found all 61 cache paths absent and four observation inventories canonical. No inventory guard was relaxed; actual base03 success and marker release are distinct from the preserved failures.

Ten authenticated cleanup stages emptied 26 closed artificial-copy roots and removed 221 additional synthetic archive leaves: 133,317,718,392 logical bytes. The sum of ten short observed `df` deltas is 87,299,354,624 bytes, neither exclusive physical reclamation nor a continuous free-space change. Thirteen completed current Full08 cold-preflight clone roots were observed empty, providing direct lifecycle evidence. Four original Full04/06 native-expanded recovery proofs and independent review `903cad35…` pass; no expanded-native deletion is admitted or executed. The [903 compact cleanup-evidence copies](experiments/0470-test-lifecycle/cleanup-leaf-operations-01/retention-map.json), [45 Full09 index-freeze/prelaunch records](experiments/0470-test-lifecycle/full09-index-freeze-01/retention-map.json) and [142 added-metadata incident files](experiments/0470-test-lifecycle/full09-added-metadata-01/retention-map.json) are now retained through explicit maps after actual base03 success and owned-marker release.

Original Q0465/6f, Q0466/Q0467, scientific custody and consumed rights stay immutable. Require publication/actual remote, all seven real successful exact-head hosted jobs and fresh zero-arc preflight before new all-seven measurements. No all-seven validation has executed. Continue automatically after actual gates without another confirmation or arbitrary quota; E47.7/f/g/h, physical validation, actual unreset closure and M3/task3.9 remain open. Schedules stay PAUSED.

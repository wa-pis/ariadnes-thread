# 0468 — Preserve independent test archives with CoW

Date: 2027-01-01 (Europe/Samara)
Decision status: accepted
Implementation: published Full06/base and derived Q0467 retained; Full08 frozen-checkout failure preserved; Full09 full/frozen/native-audit gates, base and distinct derived Q0470 retention pass; publication/hosted/preflight pending
Scope / milestone: E47.7 qualification storage; artificial test fixtures only
Base revision: published `0b47656641fd924956f07073c8f34a38424b8657` with the reviewed, uncommitted ADR0467 CI repair
Related OpenSpec: [active requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; complements [ADR0467](0467-partition-portable-ci-with-an-exact-union.md)

## Context and constraints

Full05 ended naturally with Make exit2/raw512 after14462.648395667s. Its portable
lane reported12801 passed,8 failed,72 errors,53 historical skips and532 deselected
live tests in14445.60s. Live did not run. The complete checkout snapshots are
byte-identical and the184 scientific sources remain `a2dbd04c…`. Cold completion
replay passed with `cleanup_complete=true`, `success=false`, no cancellation and
the power assertion released. This failed run cannot produce a qualification Q.

The independent review found seven direct ZIP-write ENOSPC failures and one
direct mkdir ENOSPC failure. The72 setup errors exhausted pytest's temporary
directory retries, which suppress the underlying exception; their errno was not
retained. No independent assertion failure was observed. All80 saved failure
markers already existed4.002209s before the first bulk storage recovery began.
This local storage failure is distinct from CI759's proven hosted345min timeout.

Closed artificial Full02 and Full03 archives were subsequently converted to
independent APFS CoW files under separate reviewed controls. All logical bytes,
paths, permissions and held metadata were preserved. Only explicitly recorded
new-inode identities and OS-assigned provenance values changed. Their observed
capacity deltas occurred while Full05 allocated files and establish no exclusive
causal attribution. The archive contents remain available locally.

After Full05's natural failed completion, its own closed archives were also
processed under separately reviewed8+21 cohorts. Both fresh controls passed their
own256MiB minimum, with observed573440000 and532480000 bytes. Six recorded stages
made27 replacements; a final full SHA256 read verified all29 payloads, held
attributes, independent inodes and two unchanged anchors. All215 protected pins
and the absence of the six old owner births/three advisory PIDs were checked.
The independent actual review passed2057 checks, authenticating the recorded
full-payload read and directly checking current metadata and tiny private writes.
Observed available capacity afterward was39976960000 bytes; no exclusive causal
allocation or guaranteed future headroom follows from these concurrent counters.

Each new full test generation still needs its own fixtures. Physically copying
the same roughly552MB artificial `controls.tar.gz` into29 private consumers
can allocate roughly16GB before other fixtures and native qualification packages.
Sharing a mutable file or deleting evidence would violate the isolation and
retention requirements.

## Options considered

- Keep ordinary copies everywhere and provide more local storage: retains the
  existing behavior but repeats the large allocation in each qualification.
- Deduplicate closed fixtures manually using qualified CoW replacements: preserves
  evidence and recovered headroom, but acts too late to prevent a new generation
  from exhausting storage.
- Use independent CoW copies for the exact large artificial archive at consumer
  creation, retaining ordinary copying elsewhere: selects a bounded storage
  optimization while preserving mutable-consumer isolation.

## Decision and rationale

The test-template copy helper shall attempt Darwin `clonefile` only for an
independent regular `controls.tar.gz` of at least8MiB. The destination remains a
separate inode with private future writes. Existing tree inventories, immutable
parent teardown checks, disjoint-path checks and scientific audits remain intact.

Other files and platforms retain ordinary `copy2` behavior. A documented unsupported
filesystem/API condition may fall back to ordinary copying; ENOSPC, permission,
I/O and existing-destination failures must propagate without a second large copy.
Metadata preservation and real independent writes must be checked before adoption.
No numerical recipe, physical criterion, archive payload or execution claim changes.

## Consequences and revisit conditions

The optimization depends on actual filesystem support and makes no guaranteed
space or time promise. It introduces a narrow test-only Darwin adapter and keeps
Linux's ordinary-copy path. New tests require a genuine recollection and reviewed
CI partition baseline. Historical failures, snapshots and physical results retain
their original identities; successful Full04 does not qualify this change.

Revisit if fallback allocation again exceeds available storage, metadata/isolation
checks fail, or another platform offers an equally checked independent-copy API.
Before another full run, establish adequate headroom and monitor actual failure
markers as well as percentage and CPU progress. Full06 has now supplied the
successful frozen portable/live full run and its own same-generation native
checks recorded below. Base and derived Q0467 are retained and published;
Full06/Q0467 and published `1b5dfd01…` retain their original scope; CI760 ended FAILURE after the portable inventory refused platform-dependent errno IDs. [ADR0469](0469-stabilize-portable-errno-test-identities.md) retains the symbolic repair. [ADR0470](0470-bound-artificial-test-consumer-lifetimes.md) records the actual-target ID regression and bounded successful artificial-clone lifetime. Focused 34/Ruff and the adopted 12957-node baseline's 190-check review remain valid for unchanged source/test/baseline bytes: 13489 all/12957 portable/532 live/53 archive nodes, all 359 weights/historical metadata unchanged and exact 4340/4304/4313 partition union.

[Full08 failed-freeze evidence](experiments/0470-test-lifecycle/full08-failed-freeze-01/formal-release.json) records raw0/exit0: 12904 portable passes/53 historical skips/532 deselections in 10988.68 s, then 532 live passes/12957 deselections in 1298.81 s. Its final result nevertheless has `success=false` and `frozen_checkout=false`; the saved before/after comparison differs only in the Git index, with subtype and actor unknown. Passing suites do not admit this failed qualification. Natural failed-owner closeout and the maintained audit (`success=false`, `cleanup_complete=true`, raw0) are complete; all six recorded PIDs and both exact jobs are absent. Full07 never launched. Full09 completed 12904 portable passes/53 historical skips/532 deselections in 10872.46 s and 532 live passes/12957 deselections in 1279.29 s. Make returned raw0/exit0 in 12190.170201083994 s wall/11575.235544 s CPU with peak RSS 1,595,998,208 bytes, `success=true`, `frozen_checkout=true` and `diagnostic_lifecycle_frozen=true`; natural native cleanup and the maintained completion/root audits pass. Base [Q0470-base](experiments/0470-base-qualification.json) `166cf5577f81f246b9c0b99e1c5b089cffbbbf718cf5d160719febf83f264273` is retained from the genuine `postfull-retention-readiness-09/retainer-process-03` raw0/empty-stderr completion (889.1799820830056 s); owned Git marker release then returned raw0 with unchanged index bytes. Distinct [derived Q0470](experiments/0470-qualification.json) `d8ca00b5011896dce249fcd5d975d61967388fc663fc08f3c20a2aa06b22e760` retains the qualification-only selected all-seven route with `initial_action=model-validation`, `retained_executed=false`, `physical_validation=false` and `target_closure=false`. Current publication/hosted/preflight admission remains pending; no new all-seven physical episode is executed or consumed. Scientific source184 `a2dbd04c…`, workflow `4255118e…`, tests and baseline are unchanged.

The [added-metadata incident](experiments/0470-test-lifecycle/full09-added-metadata-01/retention-map.json) preserves both failed base attempts01/02, quarantine01 refusal, quarantine02 success followed by seven recreated caches, and the unknown writer/mechanism. Combined source04/quarantine03 returned raw0: 61 added caches backed up (381,172 bytes), original scientific names restored, no scientific-member mutations or payload reads. Six scoped native open-file samples found no matching handles; that does not identify or exclude a writer. Three process/log samples at 18:45:57–18:46:01 UTC showed no active qualification or science in the diagnostic scope; the final same diagnostic found all 61 cache paths absent and four observation inventories canonical. No inventory guard was relaxed; actual base03 success and marker release are distinct from the preserved failures.

Ten authenticated cleanup stages emptied 26 closed artificial-copy roots and removed 221 additional synthetic archive leaves: 133,317,718,392 logical bytes. The sum of ten short observed `df` deltas is 87,299,354,624 bytes, neither exclusive physical reclamation nor a continuous free-space change. Thirteen completed current Full08 cold-preflight clone roots were observed empty, providing direct lifecycle evidence. Four original Full04/06 native-expanded recovery proofs and independent review `903cad35…` pass; no expanded-native deletion is admitted or executed. The [903 compact cleanup-evidence copies](experiments/0470-test-lifecycle/cleanup-leaf-operations-01/retention-map.json), [45 Full09 index-freeze/prelaunch records](experiments/0470-test-lifecycle/full09-index-freeze-01/retention-map.json) and [142 added-metadata incident files](experiments/0470-test-lifecycle/full09-added-metadata-01/retention-map.json) are now retained through explicit maps after actual base03 success and owned-marker release.

Original Q0465/6f, Q0466/Q0467, scientific custody and consumed rights stay immutable. Require publication/actual remote, all seven real successful exact-head hosted jobs and fresh zero-arc preflight before new all-seven measurements. No all-seven validation has executed. Continue automatically after actual gates without another confirmation or arbitrary quota; E47.7/f/g/h, physical validation, actual unreset closure and M3/task3.9 remain open. Schedules stay PAUSED.

## Evidence and verification

- [Full06 terminal and independent evidence](experiments/0468-ci-storage/full06-terminal-01/retention-map.json) retains genuine completion/audit/base-retainer captures, the633-check terminal review and6269-check actual-retention/document review, including failed reviewer attempts. The [continuation preparation and operational map](experiments/0467-ci-repair/full06-continuation-preparation-01/retention-map.json) retains source-only future helpers and direct OS sleep diagnostics; no scientific execution follows from source preparation.
- [Full05 failure retention map](experiments/0468-ci-storage/full05-terminal-01/retention-map.json):121 exact source files/19564581 bytes, raw Make/owner records, before/after snapshots, original auxiliary source and independent reviews. Original descriptors are preserved without authority rebasing.
- [Independent failure report](experiments/0468-ci-storage/full05-terminal-01/reviews/full05-failure-independent-review-01/report.json):220 checks and all80 exact failed/error identities; eight direct ENOSPC failures and72 setup errors remain distinct.
- [Exact completed closed-fixture operations](experiments/0468-ci-storage/full05-closed-fixture-cow/retention-map.json) retain the source preparation, six genuine stage receipts, predecessor controls, guards, private-write probes and full-payload final map. Old fixture payloads remain at their original local paths.
- [Independent actual CoW review](experiments/0468-ci-storage/full05-closed-fixture-cow/independent-actual-review-01/report.json):2057 checks pass; recorded full-payload rehash and direct current metadata/private-write reads are distinguished.
- [Exact storage-copy evidence](experiments/0468-ci-storage/storage-copy-fix-01/retention-map.json) retains the external implementation, independent84-check review, actual two-copy APFS probe and three private-write payloads, and canonical integration receipts. External26 focused cases and canonical208 combined storage/CI checks pass. Ruff passes for the hosted scope `src tests scripts`; the first overbroad root invocation also scanned historical documentary scripts and its failure is retained.
- Genuine new collection passes:13481 all/12949 portable/532 live/53 archive nodes. [Independent baseline checks](experiments/0468-ci-storage/baseline-review-01/retention-map.json) preserve every prior node and all359 weights, retain the exact15 added independent-copy cases and verify disjoint complete partitions3907/4488/4554. This baseline belongs to Full06's original test bytes. Full06 passed the portable/live run and native checks below; CI760 later exposed platform-dependent errno labels; ADR0469's symbolic-ID fix and genuinely collected, independently reviewed baseline are now adopted. All 359 weights, reference/policy/assignments and 3907/4488/4554 partitions remain unchanged.
- [Full06 source and binding preparation](experiments/0468-ci-storage/full06-preparation-01/retention-map.json) retains the unchanged qualified owner launcher/support, fresh requester binding and independent62-check binder review. Passive-observer controls detect all80 actual Full05 failure markers and handle terminal empty process samples without an IndexError. No Full06 result or Q is inferred from preparation.
- Actual Full06 (`numerical-ci-qualification-20261231-06`) finished naturally with raw0/exit0/success true:12896 portable passes/53 historical skips/532 deselections in11079.21s;532 live passes/12949 deselections in1234.93s. Make used12350.609510208s wall/12270.404029s CPU with peak RSS1867415552 bytes. Before/after snapshots match `36761fcf…`;184 scientific sources `a2dbd04c…` and workflow `4255118e…` are unchanged. All six core births closed naturally, native reason1/status0 and original power release are recorded, and the extra assertion owner exited naturally with raw0. The maintained audit passed raw0/empty stderr in9.006948s for same-generation native packages and unchanged claims, with zero scientific imports. These measurements do not identify a sole cause of the earlier disk consumption.
- Base [Q0467-base](experiments/0467-base-qualification.json) `3fd4bc47…` and all-seven [Q0467](experiments/0467-qualification.json) `a2353412c29161eed1aa8c62fb23fd95deeadf0b7453faf1b3c1a705e777fa52` are retained after genuine producer and independent candidate/retention PASS. The base retainer passed raw0/empty stderr in 575.620968792 s wall/558.717343 s CPU, replaying saved native receipts without scientific imports, native recollection, claim consumption or mission dispatch. Successor `1b5dfd01…` was published/actual-remote verified; genuine Q0467 zero-arc preflight passed. CI760 shard3 then refused numeric errno IDs before pytest; [ADR0469](0469-stabilize-portable-errno-test-identities.md) records the historical symbolic-ID stage; [ADR0470](0470-bound-artificial-test-consumer-lifetimes.md) tracks its regression/lifecycle successor and fresh qualification. All seven exact-head hosted successes and fresh preflight remain required before new all-seven measurements. No new physical correction, unreset closure or physical-validation success follows; E47.7/E47.7h remain open under standing authorization.

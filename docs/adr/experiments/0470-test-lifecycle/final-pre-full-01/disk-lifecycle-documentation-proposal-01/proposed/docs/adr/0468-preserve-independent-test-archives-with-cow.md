# 0468 — Preserve independent test archives with CoW

Date: 2027-01-01 (Europe/Samara)
Decision status: accepted
Implementation: published with Full06/base and derived Q0467 retained; CI760 inventory refusal; identity/lifecycle successor awaits fresh Full08 qualification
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
CI760 subsequently refused platform-dependent test IDs before pytest.
[ADR0469](0469-stabilize-portable-errno-test-identities.md) records the
symbolic-ID fix. [ADR0470](0470-bound-artificial-test-consumer-lifetimes.md)
adds bounded successful artificial-copy payload cleanup after all test phases,
preserving failures and actual native packages. Measured disk use reflects
retained independent synthetic copies across distinct full-run temp roots,
not nested project/history archives. Full07 never launched and is superseded;
fresh Full08/Q0470, exact-head hosted success and fresh scientific preflight
remain mandatory before all-seven continuation.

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
- Base [Q0467-base](experiments/0467-base-qualification.json) `3fd4bc47…` and all-seven [Q0467](experiments/0467-qualification.json) `a2353412c29161eed1aa8c62fb23fd95deeadf0b7453faf1b3c1a705e777fa52` are retained after genuine producer and independent candidate/retention PASS. The base retainer passed raw0/empty stderr in 575.620968792 s wall/558.717343 s CPU, replaying saved native receipts without scientific imports, native recollection, claim consumption or mission dispatch. Successor `1b5dfd01…` was published/actual-remote verified; genuine Q0467 zero-arc preflight passed. CI760 shard3 then refused numeric errno IDs before pytest; [ADR0469](0469-stabilize-portable-errno-test-identities.md) records the symbolic-ID fix and pending fresh Full07/Q0469 qualification. All seven exact-head hosted successes and fresh preflight remain required before new all-seven measurements. No new physical correction, unreset closure or physical-validation success follows; E47.7/E47.7h remain open under standing authorization.

# 0470 — Bound artificial test-consumer lifetimes

Date: 2027-01-01
Decision status: accepted
Implementation: test-only lifecycle and 34 focused checks/Ruff pass; Full08 frozen-checkout failure preserved; Full09 full/frozen/native-audit gates, base and distinct derived Q0470 retention pass; publication/hosted/preflight pending
Scope / milestone: E47.7h qualification storage and portable identity regression; unchanged scientific scope
Base revision: published `1b5dfd0166abb38ab37a3045c886111d21beb6d3`; unchanged source/test/baseline bytes pass Full09 full/frozen/native-audit gates after the failed Full08 freeze; base and distinct derived Q0470 are retained; publication/hosted/preflight remains pending
Related OpenSpec: [exact portable coverage](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-preserve-exact-e47-regression-coverage-across-portable-shards)
Supersedes / Superseded by: none; extends [ADR0468](0468-preserve-independent-test-archives-with-cow.md) and [ADR0469](0469-stabilize-portable-errno-test-identities.md); supersedes only the unexecuted Full07 plan

## Context and constraints

The measured two-root disk scan found about 418 GiB logical/417 GiB allocated,
4,661,162 files and 191,818 directories. Distinct full-run pytest roots retain
many independent artificial `controls.tar.gz` copies; closed Full02/03/05
pytest cohorts occupied about 44/40/39 GiB allocated before the bounded cleanup. A separate
`PYTEST_DEBUG_TEMPROOT` per generation prevents pytest's ordinary recent-session
retention from pruning across generations. CoW reduces initial Darwin copy
allocation but does not bound retained mutable-copy lifetime or Linux copies.

Source/manifest review covers the current builders and named large historical
main-checks, CI-performance and CI756 cohorts. Exact Dec25 saved builder sources
match their frozen snapshot: copy only `src` and explicit collector files,
manufacture detached controls, then archive `manifest.json` plus its explicit
file list from a separate raw-controls root. No nested history/self-archive
growth is established. The two large CI-performance development checkouts do
separately contain docs/Git history and need their own custody/liveness review.
Unknown unique data and actual native qualification packages remain protected.

Blanket `tmp_path_retention_policy=failed` would remove the two passed formal
native collectors' fixed/dynamic package inputs before post-session qualification.
Failed tests and teardown diagnostics must survive. ENOSPC remains a failure;
resource cleanup cannot relax coverage, scientific gates or evidence custody.

## Options considered

- Keep every mutable artificial copy: simple diagnostics but measured repeated
  generations consume substantial disk despite independent CoW support.
- Globally discard passed pytest temp paths: simple, but destroys required
  passed native packages and unrelated outputs before their consumers run.
- Release only registered successful artificial-copy payloads after all phases:
  bounded ownership and lifetime while preserving diagnostics and native inputs.

## Decision and rationale

`copy_template` registers each successfully copied, resolved destination and
its device/inode. The existing conftest observes setup/call/teardown reports
without requesting an additional temp fixture. Only registered descendants of
the already-requested function `tmp_path` are eligible, and all three phases
must pass without xfail/XPASS. Failed, skipped and xfailed cases keep their
copies; partial failed copies were never registered and stay available.
Module/session parents and independently created outputs stay outside cleanup.

Before removing any clone payload, reject linked ancestors/root, open with
`O_NOFOLLOW|O_DIRECTORY`, and authenticate the opened device/inode against the
registration. Remove child entries relative to that descriptor using fd-safe
operations. Keep the tiny empty top directory: deleting its pathname after
an identity check would reintroduce a regular-directory replacement race.
Cleanup refusal becomes a teardown failure and preserves foreign contents.
The original independent-copy/metadata behavior and operational errno failures
remain unchanged; no scientific source, native fixture or acceptance change.

Add one actual-target collection regression for the ADR0469 fix. Two fresh
collect-only subprocesses import the actual fallback test under Darwin/Linux
errno constants; require four unique ordered IDs to agree. The original 26
cases/assertions and lowercase symbolic labels remain unchanged. Exact coverage
still needs genuine collection and reviewed baseline extension for new tests.

## Consequences and revisit conditions

Successful artificial payloads no longer accumulate once their whole function
test has completed. Small empty directories, shared parents and independent
outputs remain under pytest's normal ownership. Legacy maintenance is separate:
retain mandatory evidence first, authenticate explicit closed synthetic leaves,
recovery anchors, dependency exclusions and current ownership, then release only
unneeded payload. Preserve failures, parent diagnostics and scientific/native
inputs. The external guarded leaf runner has actual bounded operational checks;
it is not Full08 runtime qualification and performs no broad discovery or
directory deletion.

Ten completed authenticated stages emptied 26 closed synthetic clone roots and
removed 221 additional archive leaves: 133,317,718,392 logical bytes. The sum of
ten short observed native `df` deltas is 87,299,354,624 bytes, not exclusive
physical reclamation or a continuous free-space change. CoW sharing and concurrent
host/APFS activity explain why logical removal and observed free-space movement
cannot be equated. All selected recovery anchors, original diagnostics and named
protected inputs remain; no expanded native fixture payload was deleted.

Retention follows the inspected dependency graph, not a blanket historical-root
rule. The four protected scientific run namespaces contain 809,818 files and
23,090,491,726 logical bytes (25,478,397,952 allocated-reference bytes), not a
global unique/exclusive storage total. Preserve original science/claims, canonical
native archive parts and each of the four Full04/06 packages' exact five loader
operands. Read-only streamed recovery proof `4fbf8054…` and independent review
`903cad35…` pass for those four native-expanded scopes; deletion readiness remains
false and fresh ownership/protection admission is still required.

Measured retained Full06 fixture references occupy about 5.36 GiB; old failed
Full03/05 temp cohorts occupied about 40 GiB each. Successful clone cleanup bounds
that transient payload lifetime; templates, diagnostics and required native
packages still consume space. Record fresh free space at launch and monitor
actual growth/ENOSPC. Do not turn historical capacity snapshots into a peak bound.
A content-addressed archive store may reduce future repeated immutable payloads,
but migration is deferred: it needs separate recovery/metadata/ownership evidence
and a reviewed compatibility design. Full09 adds no CAS implementation or changed
scientific lineage.

For science, the accepted-pair whole external tree is about 4.34 GiB logical;
its sealed 52,807-file run is 1,562,649,526 bytes for 8,798 new arcs. The selected
all-seven plan conditionally requires 74,794 arcs. Keeping the same sealed
bytes/arc gives an illustrative 13.284 GB (12.372 GiB) incremental retained
payload; this is an extrapolation, not a bound for the complete episode.
Permanent retention also includes original science, qualification and custody.
A peak scenario with one simultaneous additional full-size copy alone is
about 24.744 GiB for those two new versions, before shared templates, archive
staging, logs and process scratch. Compression, output multiplicity and
trajectory histories can change these amounts. Record fresh actual free space
at launch and monitor growth/ENOSPC through qualification and science; a prior
free-space snapshot or permanent-size estimate is not a peak-capacity proof.

Full06/Q0467 and published `1b5dfd01…` retain their original scope; CI760 ended FAILURE after the portable inventory refused platform-dependent errno IDs. [ADR0469](0469-stabilize-portable-errno-test-identities.md) retains the symbolic repair. [ADR0470](0470-bound-artificial-test-consumer-lifetimes.md) records the actual-target ID regression and bounded successful artificial-clone lifetime. Focused 34/Ruff and the adopted 12957-node baseline's 190-check review remain valid for unchanged source/test/baseline bytes: 13489 all/12957 portable/532 live/53 archive nodes, all 359 weights/historical metadata unchanged and exact 4340/4304/4313 partition union.

[Full08 failed-freeze evidence](experiments/0470-test-lifecycle/full08-failed-freeze-01/formal-release.json) records raw0/exit0: 12904 portable passes/53 historical skips/532 deselections in 10988.68 s, then 532 live passes/12957 deselections in 1298.81 s. Its final result nevertheless has `success=false` and `frozen_checkout=false`; the saved before/after comparison differs only in the Git index, with subtype and actor unknown. Passing suites do not admit this failed qualification. Natural failed-owner closeout and the maintained audit (`success=false`, `cleanup_complete=true`, raw0) are complete; all six recorded PIDs and both exact jobs are absent. Full07 never launched. Full09 completed 12904 portable passes/53 historical skips/532 deselections in 10872.46 s and 532 live passes/12957 deselections in 1279.29 s. Make returned raw0/exit0 in 12190.170201083994 s wall/11575.235544 s CPU with peak RSS 1,595,998,208 bytes, `success=true`, `frozen_checkout=true` and `diagnostic_lifecycle_frozen=true`; natural native cleanup and the maintained completion/root audits pass. Base [Q0470-base](experiments/0470-base-qualification.json) `166cf5577f81f246b9c0b99e1c5b089cffbbbf718cf5d160719febf83f264273` is retained from the genuine `postfull-retention-readiness-09/retainer-process-03` raw0/empty-stderr completion (889.1799820830056 s); owned Git marker release then returned raw0 with unchanged index bytes. Distinct [derived Q0470](experiments/0470-qualification.json) `d8ca00b5011896dce249fcd5d975d61967388fc663fc08f3c20a2aa06b22e760` retains the qualification-only selected all-seven route with `initial_action=model-validation`, `retained_executed=false`, `physical_validation=false` and `target_closure=false`. Current publication/hosted/preflight admission remains pending; no new all-seven physical episode is executed or consumed. Scientific source184 `a2dbd04c…`, workflow `4255118e…`, tests and baseline are unchanged.

The [added-metadata incident](experiments/0470-test-lifecycle/full09-added-metadata-01/retention-map.json) preserves both failed base attempts01/02, quarantine01 refusal, quarantine02 success followed by seven recreated caches, and the unknown writer/mechanism. Combined source04/quarantine03 returned raw0: 61 added caches backed up (381,172 bytes), original scientific names restored, no scientific-member mutations or payload reads. Six scoped native open-file samples found no matching handles; that does not identify or exclude a writer. Three process/log samples at 18:45:57–18:46:01 UTC showed no active qualification or science in the diagnostic scope; the final same diagnostic found all 61 cache paths absent and four observation inventories canonical. No inventory guard was relaxed; actual base03 success and marker release are distinct from the preserved failures.

Ten authenticated cleanup stages emptied 26 closed artificial-copy roots and removed 221 additional synthetic archive leaves: 133,317,718,392 logical bytes. The sum of ten short observed `df` deltas is 87,299,354,624 bytes, neither exclusive physical reclamation nor a continuous free-space change. Thirteen completed current Full08 cold-preflight clone roots were observed empty, providing direct lifecycle evidence. Four original Full04/06 native-expanded recovery proofs and independent review `903cad35…` pass; no expanded-native deletion is admitted or executed. The [903 compact cleanup-evidence copies](experiments/0470-test-lifecycle/cleanup-leaf-operations-01/retention-map.json), [45 Full09 index-freeze/prelaunch records](experiments/0470-test-lifecycle/full09-index-freeze-01/retention-map.json) and [142 added-metadata incident files](experiments/0470-test-lifecycle/full09-added-metadata-01/retention-map.json) are now retained through explicit maps after actual base03 success and owned-marker release.

Fixed receipts bound four disjoint Make UTC intervals to53,192.303 s (about14h46m) of the inspected24h, including24,495.684 s (about6h48m) of the last10h. Nested pytest/CPU/sleep figures use distinct or overlapping scopes and are not added again. Review, documentation and waiting totals are unknown; unallocated time is not classified as idle or waiting.

Original Q0465/6f, Q0466/Q0467, scientific custody and consumed rights stay immutable. Require publication/actual remote, all seven real successful exact-head hosted jobs and fresh zero-arc preflight before new all-seven measurements. No all-seven validation has executed. Continue automatically after actual gates without another confirmation or arbitrary quota; E47.7/f/g/h, physical validation, actual unreset closure and M3/task3.9 remain open. Schedules stay PAUSED.

## Evidence and verification

The [compact lifecycle retention map](experiments/0470-test-lifecycle/retention-map.json)
retains exact sources, actual raw checks, expected-old-source failures,
independent review, genuine collections/baseline adoption and completed bounded
cleanup/unchanged guards. Large global scan/FD metadata stay in external originals.

The [copy helper](../../tests/immutable_test_template.py),
[conftest hook](../../tests/conftest.py),
[actual-target ID regression](../../tests/test_immutable_test_template.py) and
[session lifecycle regressions](../../tests/test_immutable_test_template_lifecycle.py)
are the maintained implementation. The original 26 cases, the ID regression and seven
lifecycle cases pass (34 total); Ruff passes. Fresh sessions verify success
after teardown, setup/call/teardown/skip/xfail/XPASS retention, independent
copies and parent, passed fixed/dynamic package-input analogues, outside/`..`
scope, root/ancestor symlinks, root inode replacement including an injected
open-boundary swap, and propagated ENOSPC with retained partial bytes.

Actual expected-old-source failures make both regressions meaningful: removing
only symbolic IDs fails the actual new ID test on exactly two node IDs; the
same complete-session lifecycle test fails against exact old helper/conftest
because a passed owned clone retains payload. Independent review also found
and reproduced a regular-directory swap defect in the first external cleanup
proposal; the fd-authenticated revision closes it and preserves the refusal
witness. All three official CI760 shard ZIPs match their official size/SHA,
CRC-verified inventories and each other; only the two diagnostic errno renames
recover the old baseline. These finite checks do not substitute for fresh
full portable/live/native qualification or hosted admission. Four genuine
collections now report 13489 all/12957 portable/532 live/53 archive nodes;
the reviewed 12957-node baseline is now adopted after 190 independent checks.
Only its count and sorted-node digest fields changed from the initial errno
repair; all 359 weights and historical metadata remain unchanged. Baseline-file
SHA256 is `961d6435aa4fdee3c7c1deb5df94f29c19185739d356678ce576ddf1e5fe71bf`;
portable sorted-node SHA256 is
`d1f8401011bc20eb4d361352d5f60c8b3e3bba886e1562af3589eb8c35753abc`.
The maintained greedy scheduler uses its existing default weight for the new
whole-file module and rebalances to 4340/4304/4313 nodes with an exact disjoint
union; these counts are not measured costs. Independent review report SHA256
is `9a998459f6ea37ef54c75609ab1d0330decaa03a5a16900747cccb8624a305a3`.
The unchanged source/test/baseline bytes preserve this actual collection and
190-check review; documentation-only closeout needs no new collection. Full08's
actual suites returned 12904 portable passes/53 historical skips/532 deselections
in 10988.68 s and 532 live passes/12957 deselections in 1298.81 s. Make returned
raw0/exit0, but its final `success=false`/`frozen_checkout=false` refuses
qualification. The saved comparison differs only in the Git index; subtype and
actor are unknown. Direct read-only observation also found all 13 completed
current cold-preflight clone roots empty, demonstrating payload lifecycle without
promoting suite progress to a qualified result. The 895 selected evidence files
plus eight controls, 45 passive Full09 index-freeze/prelaunch files and 142
added-metadata incident files are now retained through explicit maps. Actual
base03 returned raw0 with empty stderr after889.1799820830056 s, followed by
owned-marker release raw0 with unchanged index bytes. Full09 base Q0470 is
retained with distinct derived Q0470; hosted/scientific admission remains pending.

The formal failed-freeze release preserves the natural native-owner status2,
the original full-launch audit raw1 refusal and the compact passive projection
raw1; neither is replaced by a success record. The maintained failed-completion
audit returned raw0 with `success=false` and `cleanup_complete=true`; fresh saved `ps`
returned1 with no six recorded PIDs, and both exact launchctl job prints returned
113. The two 9.7MB snapshot originals remain external with pinned descriptors in
the compact failure comparison; only their index SHA differs. Equal semantic
index output does not identify the changed raw-index subtype or writer. Full09
passes strict whole-snapshot equality; its cooperative Git `index.lock`
can block cooperating index writers, without claiming protection from direct
noncooperating writes or waiving the original raw-index gate.

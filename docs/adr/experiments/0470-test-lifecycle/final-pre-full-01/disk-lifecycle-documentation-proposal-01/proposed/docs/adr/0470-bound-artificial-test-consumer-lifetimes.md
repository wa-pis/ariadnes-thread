# 0470 — Bound artificial test-consumer lifetimes

Date: 2027-01-01
Decision status: accepted
Implementation: test-only lifecycle implementation and 34 focused checks/Ruff pass; full qualification pending
Scope / milestone: E47.7h qualification storage and portable identity regression; unchanged scientific scope
Base revision: published `1b5dfd0166abb38ab37a3045c886111d21beb6d3`; current test/harness repair is uncommitted at this checkpoint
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
outputs remain under pytest's normal ownership. Legacy cleanup is separate:
authenticate closed synthetic duplicates, original descriptors and liveness,
preserve parent/failure logs and actual scientific/native evidence, and retain
actual deletion receipts. The completed bounded cleanup authenticated 26 closed
synthetic cold-preflight clone roots, removed 13,733,601,857 logical bytes and
left all 26 empty top directories. Original source184, two templates, protected
qualification/receipts and other diagnostics passed unchanged guards. Native
`df` increased from 31,093,780 to 44,531,152 KiB available: a net visible
13,759,868,928 bytes. The removal's `st_blocks` upper total was 13,744,553,984
bytes; the larger observed free-space delta includes concurrent host/APFS
activity and is not an exact causal attribution to deleted bytes.

Measured retained Full06 fixture references occupy about 5.36 GiB; failed
Full03/05 temp cohorts occupy about 40 GiB each. Successful clone-payload
cleanup reduces that transient component during tests; shared parents,
diagnostics and formal native packages still require space. The actual cleanup
checkpoint reports 45,599,899,648 bytes (42.468 GiB) available; a fresh launch
measurement is still required. No arbitrary
capacity quota replaces actual monitoring.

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

Full07 was frozen/cold-reviewed but no native/full workload launched. The latest
authorized regression/lifecycle repair supersedes its unexecuted intent; preserve
that plan and all earlier Full/Q evidence. Fresh Full08 and distinct Q0470
base/derived qualification are pending for the changed active tree. No future
qualification artifact, hash, commit or successful hosted run is asserted.
Publication/actual remote, all seven real successful exact-head hosted jobs and
fresh scientific preflight precede new all-seven measurements. Continue the
full campaign automatically after actual gates; E47.7/f/g/h, model validation,
physical validation, actual unreset closure and M3/task3.9 remain open. Schedules
stay PAUSED. Revisit only on measured retention, ownership, portability or
diagnostic failure; preserve the original mission, source184 and scientific gates.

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
This reviewed inventory does not provide full qualification or CI admission.

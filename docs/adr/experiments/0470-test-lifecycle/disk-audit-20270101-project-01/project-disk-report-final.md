# Project disk audit: actual read-only size accounting

One completed metadata traversal counted 4,661,162 files and 191,818 directories in both project trees: **418.05 GiB apparent; 417.43 GiB st_blocks allocation**. Visible hardlink-deduplicated allocation is 414.47 GiB. APFS shared COW extents mean these values do not guarantee physical reclaim. No files were deleted.

Initial native host free capacity: 32,927,244 KiB (31.40 GiB). Full traversal: 143.80 s; no errors. Scan own output excluded.

The following units do not overlap. Lifecycle and recoverability are separate from size; unknown ownership is preserved. `mtime` is not treated as last use.

|#|Path|Apparent GiB|st_blocks GiB|Purpose / current disposition|
|---:|---|---:|---:|---|
|1|/Users/agrudin/ariadna/e46-recovery-20261228|55.84|57.89|Recovery/interruption scientific evidence; PRESERVE|
|2|/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-02|45.08|44.29|Full Make qualification generation incl pytest fixtures; Only exact artificial consumer subtrees may be candidates|
|3|/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-03|41.57|40.36|Full Make qualification generation incl pytest fixtures; Only exact artificial consumer subtrees may be candidates|
|4|/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-05|40.59|39.39|Full Make qualification generation incl pytest fixtures; Only exact artificial consumer subtrees may be candidates|
|5|/Users/agrudin/ariadna/ci-performance-20261228|36.01|33.14|CI performance or fixture engineering checkout/test/env; Bounded historical source/provenance review in progress|
|6|/Users/agrudin/ariadna/main-checks-20261225T063000Z|28.24|28.63|CI performance or fixture engineering checkout/test/env; Bounded historical source/provenance review in progress|
|7|/Users/agrudin/ariadna/e47-implementation-20261229/ci756-runtime-fixture-repair-01|24.54|25.04|CI performance or fixture engineering checkout/test/env; Bounded historical source/provenance review in progress|
|8|/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230|17.91|17.84|Earlier qualification generation; UNCLASSIFIED: preserve until closure/provenance checked|
|9|/Users/agrudin/ariadna/e47-implementation-20261229/qualification|15.79|16.31|Scientific/qualification/provenance packet; PRESERVE pending exact dependency proof|
|10|/Users/agrudin/ariadna/e47-implementation-20261229/custody|16.04|16.06|Scientific/qualification/provenance packet; PRESERVE pending exact dependency proof|
|11|/Users/agrudin/dev/my/ariadna/docs|14.66|14.69|Canonical repository docs; PRESERVE|
|12|/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230-retry01|13.14|13.06|Earlier qualification generation; UNCLASSIFIED: preserve until closure/provenance checked|
|13|/Users/agrudin/dev/my/ariadna/.git|11.09|11.09|Canonical repository .git; PRESERVE|
|14|/Users/agrudin/ariadna/ariadnes-thread|10.31|10.32|Historical checkout or CI integration; UNCLASSIFIED: preserve until ownership/recovery checked|
|15|/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06|4.92|5.36|Full Make qualification generation incl pytest fixtures; Only exact artificial consumer subtrees may be candidates|
|16|/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04|4.92|5.36|Full Make qualification generation incl pytest fixtures; Only exact artificial consumer subtrees may be candidates|
|17|/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230-retry02|4.91|5.33|Earlier qualification generation; UNCLASSIFIED: preserve until closure/provenance checked|
|18|/Users/agrudin/ariadna/e47-science-20261230|4.34|4.68|Scientific/qualification/provenance packet; PRESERVE pending exact dependency proof|
|19|/Users/agrudin/ariadna/e46-interruption-20261229|3.25|3.26|Recovery/interruption scientific evidence; PRESERVE|
|20|/Users/agrudin/ariadna/ci-restore-validation-integration|2.73|2.74|Historical checkout or CI integration; UNCLASSIFIED: preserve until ownership/recovery checked|
|21|/Users/agrudin/ariadna/ci-dev-integration-20261224|2.71|2.72|Historical checkout or CI integration; UNCLASSIFIED: preserve until ownership/recovery checked|
|22|/Users/agrudin/ariadna/ci-production-followups-clock-fix|2.71|2.72|Historical checkout or CI integration; UNCLASSIFIED: preserve until ownership/recovery checked|
|23|/Users/agrudin/ariadna/ci-production-followups|2.70|2.71|Historical checkout or CI integration; UNCLASSIFIED: preserve until ownership/recovery checked|
|24|/Users/agrudin/ariadna/ci-restore-validation|2.62|2.63|Historical checkout or CI integration; UNCLASSIFIED: preserve until ownership/recovery checked|
|25|/Users/agrudin/ariadna/e47-implementation-20261229/pareto01-result-retention-preparation-01|1.85|1.97|Scientific/qualification/provenance packet; PRESERVE pending exact dependency proof|
|26|/Users/agrudin/ariadna/e47-implementation-20261229/ci755-scaling-rca-01|1.90|1.95|Historical checkout or CI integration; UNCLASSIFIED: preserve until ownership/recovery checked|
|27|/Users/agrudin/ariadna/e47-implementation-20261229/native-entry-01|1.61|1.63|Scientific/qualification/provenance packet; PRESERVE pending exact dependency proof|
|28|/Users/agrudin/ariadna/e47-implementation-20261229/native-entry-02|1.09|1.12|Scientific/qualification/provenance packet; PRESERVE pending exact dependency proof|
|29|/Users/agrudin/ariadna/e47-implementation-20261229/pareto01-result-publication-staging-01|0.63|0.63|Scientific/qualification/provenance packet; PRESERVE pending exact dependency proof|
|30|/Users/agrudin/ariadna/e47-implementation-20261229/historical-projection-check|0.51|0.51|Scientific/qualification/provenance packet; PRESERVE pending exact dependency proof|

The first bounded cleanup candidate has now been fully byte-verified: **26 artificial mutable cold-preflight consumer `repo` trees**, 13 under failed Full03 and13 under failed Full05. Combined size is **13,733,601,857 logical bytes /13,744,553,984 st_blocks bytes** (12.79/12.80GiB). These are separate from the already-COW27 archive leaves; no physical-reclaim guarantee is claimed.

Every one of5,200 consumer files was hashed and compared against its actual preserved generation-specific module template. Exact namespace comparison found no missing or surplus members. The only differing files are `fixture.json`, `qualification.json` and `committed-qualification.json`:40 differing files total18,678,978 logical bytes are preserved in a1,375,128-byte ZIP; every decompressed member was rehashed. All file/directory modes, mtimes, xattrs and original inode identities are recorded. Both complete live module templates are outside the candidate roots and must remain protected.

The source test is byte-identical to both frozen Full03/05 source fingerprints. Its artificial wrapper explicitly refuses before scientific imports/preparation; these cases are absent from all80 Full05 failure/error nodes. Parent `cold.py`, every outer case directory, all root failure logs/receipts/checkpoints, and all source templates stay. Successful Full04/06 native qualification fixtures, all science/recovery/custody/claims and canonical data are excluded.

A fresh actual host visible-FD snapshot after byte verification found zero candidate file/cwd/inode matches. Exact `ps` of10 saved Full03/05 owner identities returned empty output (allabsent). These are actual visible-process checks, not a privileged global visibility guarantee. Root must recheck current ownership and exact fingerprints immediately before its separately owned cleanup. **This audit performed no deletion or resource transformation.**

Exact review artifacts:

- `cold-preflight-exact-cleanup-plan-02.json` — full inventories, original metadata, namespace and restoration overlays.
- `cold-preflight-exact-recovery-overlays-02.zip` — preserved differing bytes, decompression verified.
- `exact-tree-verification-02.process.json` — natural raw0/return0, empty stderr,9.3048s wall/8.2361s CPU.
- `post-verification-fd-check.json`, `visible-open-files-post-verification-01.*`, `exact-old-owner-ps-01.*` — actual ownership observations.
- `top30-consumers.json` — disjoint consumers, trusted terminal receipts where known, visibleFD paths and explicit unknown lifecycle/recoverability elsewhere.

Earlier failed assessment attempts are retained: the first sidecar limit refused the2.45MB manufactured fixture metadata; the first complete verifier encountered this Conda Python's missing `os.listxattr`. The passing distinct02 verifier uses the native macOS xattr ABI, never changes original paths/bytes/metadata, and has before/after checks. No failed attempt is represented as success.

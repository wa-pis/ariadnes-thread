E46 recovery qualification metadata review

Metadata is consistent; no findings in this review scope.

Qualification SHA256: 4b22f2858f25d5efdcd1bf4c4f630eef1b17df38b0f969721bac8c32c533a43d. All 170 production source pins match current files, the accepted source review and both byte-identical frozen snapshots. Exactly one production file differs from the original E46 qualification: continuation_store.py; the other 169 sources and three collector sources remain exact. The original qualification itself is unchanged.

Full Make completed with 12,289 portable passes, 53 explicit historical-environment skips and 532 portable deselections; the live lane passed all 532 tests with 12,342 deselections. Both partitions reconcile to 12,874 nodes. The frozen checkout and index remained unchanged across both lanes. Aggregate elapsed time was 9115.03048891609 s, CPU 9040.534297 s and maximum RSS 1771257856 bytes; per-lane CPU/RSS were not measured.

The fixed native package has 14 parts totaling 887,306,493 bytes; the dynamic package has one 4,567,315-byte part. Files, sizes, declared descriptors and metadata agree. This review did not read or rehash archive/chunk contents. The fixed package covers 8,796 controller arcs and 17,590 primitive controls. The dynamic package covers 50 arcs, four primitive controls and two zero-ODE calls, with the declared prefix stop; it does not claim a full changed mission.

The sole separately guarded receipt reports qualified=true in 201.40714558400214 s, CPU 196.705589 s and maximum RSS 1187905536 bytes. Scientific imports: 0. Claim count stayed 1522 → 1522, with the same digest d4c14255c30e6740f1802f8a5258b75e6bb80d9287ad849ea27a44f57bcf4278. Its fixed and dynamic replay summaries exactly equal the new qualification metadata. Parent root observed outer exit 0; retained stderr contains the time resource footer.

The current_inventory hash is scoped to the base inventory. Entry inventory adds baseline_sha256, baseline_process_sha256, model_retention_sha256 and source_compatibility. Removing exactly these four fields from retained inventory reproduces the accepted review hash; the differing full inventory file hash is intentional scope separation.

Original full Make completion preceded retention of the new qualification. Copied observer metadata exactly equals its original files; copied file mtimes are retention timestamps. Source and collector hashes were rechecked without project imports.

No tests, native calls, scientific imports, raw replays, claims or repository/index mutations were performed by this metadata review. Only this JSON and Markdown review were written to temporary storage. This is qualification evidence, not physical mission validation, target closure or authorization for another scientific run. The original failed E46 run and original qualification remain unchanged.

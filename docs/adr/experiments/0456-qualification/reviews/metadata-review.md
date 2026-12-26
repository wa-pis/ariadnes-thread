# E46 retained qualification metadata review

No blocking metadata finding. Q `6cf7a1795b76b14a8584445d75231b8fc0703817bb36e8e9b4b8763b80c6fd59` binds the retained current inventory, source review, both packages and positive full snapshot.

- Positive full: 12,283 portable passes / 53 declared historical skips; 532 live passes / zero live skips. The two suites partition exactly, and all 4,460 snapshot entries, Git index, status and HEAD were frozen through both lanes.
- The initial failed full remains separate, including all seven original files and the actual live assertion failure/exit2. Only `CURRENT_STATE.md, docs/adr/0456-continue-accepted-seam-with-verified-surrogate.md, tests/test_native_epoch_workflow.py` changed between measured snapshots.
- Complete fixed controls cover 8,796 arcs; adjacent dynamic controls cover 50 prefix arcs plus four final primitives. The dynamic known stop is explicit and does not claim complete changed-mission propagation. Both packages belong to the same new live pytest generation.
- Fixed archive: 886,483,612 bytes in 14 parts; dynamic: 4,566,162 bytes in one part. Every part is at most 64 MiB and below Git's 100 MiB boundary. This review stat-checked parts and authenticated metadata; it did not reread archive/chunk bodies.
- Actual maintained guarded receipt replay now reports both audits qualified, zero scientific imports and all 1,423 claims unchanged. Its own wall/CPU/RSS are 187.302210s / 184.534824s / 1,174,028,288 bytes.
- Outer `/usr/bin/time -lp` returned1 because `sysctl kern.clockrate` was denied after the Python result was published. All logs preserve that distinction; an independently observed child exit code is not available. Do not describe the outer command as exit0 or repeat the replay.

Make-wide wait4 resources, individual fixture elapsed/CPU and process-to-date RSS, and replay RUSAGE_SELF describe different scopes. Per-lane CPU/RSS and SPICE query counts remain unavailable. This is implementation/qualification evidence; target closure and physical validation remain false.

No repository writes, tests, native calls, scientific imports, raw archive rereads, new claims or duplicate replay were performed for this review.

# Main checkout checks, 2026-12-25

All ordinary local checks passed in the main checkout on `d9d9e8a281a75b73a73731410da434a96e9b14cb`, after integration of the documentation-only E45.2 closure on dev `2a57e25cf0ce5ec83a9699c367845edfcb0dc3ff`. This records local engineering acceptance; reserved E45.3 remains unstarted and no new retained mission or physical mission validation is claimed.

| Check | Result |
| --- | --- |
| Complete Make portable lane | 12,101 passed, 53 explicit historical archive skips |
| Complete Make live lane, genuine macOS environment | 531 passed, 0 skipped |
| Saved-input checks | 43 passed, 0 skipped |
| Focused payload/UI checks | 21 passed, 0 skipped |
| Parent-Make infrastructure/observer proof | 27 passed; all 81 phases and JUnit order verified |
| Ruff, installed CLI/native smoke | Passed |
| OpenSpec, all items with strict validation | 6 passed |

The OpenSpec fix supplies the explorer's missing Purpose without changing requirements. The UI test now uses `AppTest.from_file(..., default_timeout=60).run()`, applying the same bounded wait to startup and all seven widget reruns while preserving every assertion.

The original complete portable attempt is preserved: 12,100 passed, one AppTest startup timeout at the old 15-second deadline, and 53 archive skips. Its live prerequisite never started (531 unstarted tests, not skips). The whole failed pytest call lasted 28.353 seconds; this is not a successful startup measurement and no blocked worker frame was captured. The old Darwin `/usr/bin/time` wrapper also failed its own `sysctl` query and returned 1; **the raw Make status for that attempt was not independently captured and remains unknown**. The preserved negative audit passed integrity checks and explicitly did not pass acceptance.

The successful repeat launches Make directly and records normal exit 0 with `os.wait4`, actual child PID, CPU usage and peak RSS. The parent interpreter's ordinary bytecode-cache policy was restored; explicit cold-child `-IB`/`-B` flags remain. No cache speedup or UI failure cause is inferred. The wrapper scopes its diagnostic caffeinate watcher to the actual Make child from launch; watcher diagnostics do not determine Make status.

The full repeat froze all 4,259 nonignored files, HEAD, status, raw/semantic index and nine external inputs. Before/after snapshots match. All 39 native files in the genuine task-owned environment copy and 61 protected files in the original environment match their pins; 164 production Python files, two native collectors and immutable Q are unchanged. Before/after collection inventories are identical in order and content.

Make ran from `2026-12-25T09:21:09.904577+00:00` to `2026-12-25T11:29:53.992366+00:00`. Recorded monotonic elapsed time is 7724.027 seconds; the UTC timestamp span is 7724.088 seconds. Actual wait4 resource data: user CPU 6831.206 seconds, system CPU 770.531 seconds, peak RSS 1,843,675,136 Darwin bytes. Clock bases are kept distinct, including the unexplained difference in the failed first attempt.

The [structured receipt](2026-12-25-main-checks.json) includes exact source identity, environment identity, phase/count coverage, resource data, inventory/snapshot/index/JUnit hashes and local evidence paths. Its SHA-256 is `859f5cbafe365ca37b7809d060beb002e6b4c0ab54f5ef3d790a233ccf97ed0b`. Positive audit SHA-256: `a9447f231253178de6bf1350029691284e5c4e7fcb84278045d4afb619605af0`. Preserved negative audit SHA-256: `8f849786a568fb8ca64905ad0665da3a4e838c4c51905ed053637f66160450f7`.

Raw evidence stays in `/Users/agrudin/ariadna/main-checks-20261225T063000Z`. Binaries, the copied environment, caches and bulk logs are not committed. These local results make no hosted-CI claim for the candidate.

The actual remote dev branch was independently queried again through GitHub before publication and still pointed to `2a57e25cf0ce5ec83a9699c367845edfcb0dc3ff`. Only this report and the current-state note follow the qualified revision; runtime tests were not repeated for those documentation-only additions.

# Paired Linux profile 52413056536

https://github.com/wa-pis/ariadnes-thread/actions/runs/52413056536

Baseline `9e74fa07831fad3b283495308df186c7b9173f86`; candidate `4d3f160ae5b8786f7326a174d3d975099cf57517`.
Artifact SHA256 recomputed and matches GitHub. All three explicit Conda inventories are byte-identical.
Both variants use the recorded pinned Python3.12.14 and one Conda prefix.

## Ordinary timing

| Pass | Node | Before call s | Outcome | After call s | Outcome | Ratio |
| --- | --- | ---: | --- | ---: | --- | ---: |
| 1 | test_actual_cold_entry_scientific_stops[success-point-consistency-6] | 30.037646 | failed (censored) | 0.349668 | passed | >85.90x |
| 1 | test_step_cold_only_two_fresh_rows[success-point-consistency] | 119.386246 | failed (censored) | 0.606957 | passed | >196.70x |
| 2 | test_actual_cold_entry_scientific_stops[success-point-consistency-6] | 30.037681 | failed (censored) | 0.338911 | passed | >88.63x |
| 2 | test_step_cold_only_two_fresh_rows[success-point-consistency] | 118.360951 | failed (censored) | 0.604275 | passed | >195.87x |

All setup/call/teardown durations and outcomes are retained by node in summary.json.
No portable/live qualification is inferred from this two-node timing sample.

## Ordinary resources

| Variant/pass | Wall s | CPU user+system s | wait4 maxRSS MiB | Sampled tree peakRSS MiB | Sampled rchar GiB | Sampled read_bytes GiB | Return code |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| before/pass-01 | 149.955323 | 45.086209 | 108.39 | 195.47 | 117.481354 | 108.674351 | 1 |
| before/pass-02 | 148.957969 | 44.577468 | 108.24 | 190.80 | 118.389910 | 107.988403 | 1 |
| after/pass-01 | 1.408411 | 1.215205 | 51.61 | 85.48 | 0.162175 | 0.003078 | 0 |
| after/pass-02 | 1.408509 | 1.242296 | 51.69 | 82.09 | 0.121494 | 0.000000 | 0 |

## Direct hashing and other costs

- before: 62,550,456,653 logical `_pin` bytes; 93,277 hash updates; 2 partial process profiles. Git: 18 subprocesses, 5.982370s aggregate observed lifetime.
  - `research_precision_audit.py:_pin`: 9373 calls/9372 completed; inclusive wall 35.005005s, inclusive CPU 9.695814s.
  - `research_precision_campaign.py:_freeze`: 6 calls/5 completed; inclusive wall 103.121408s, inclusive CPU 27.127430s.
  - `research_precision_campaign.py:_pin`: 29537 calls/29536 completed; inclusive wall 103.979816s, inclusive CPU 28.263987s.
  - `research_precision_campaign.py:_runtime_sources`: 5 calls/5 completed; inclusive wall 0.048617s, inclusive CPU 0.048612s.
- after: 67,949,625 logical `_pin` bytes; 3,281 hash updates; 0 partial process profiles. Git: 24 subprocesses, 0.579611s aggregate observed lifetime.
  - `research_precision_audit.py:_pin`: 1236 calls/1236 completed; inclusive wall 0.052622s, inclusive CPU 0.052673s.
  - `research_precision_campaign.py:_freeze`: 6 calls/6 completed; inclusive wall 0.388775s, inclusive CPU 0.377665s.
  - `research_precision_campaign.py:_pin`: 2045 calls/2045 completed; inclusive wall 0.090180s, inclusive CPU 0.090270s.
  - `research_precision_campaign.py:_runtime_sources`: 5 calls/5 completed; inclusive wall 0.047394s, inclusive CPU 0.047388s.

The six producer freeze calls remain present on both sides. The compact fixture removes unrelated retained bytes from artificial checkout scope while the original hash and independent auditor execute. Baseline `_pin` wall spans must not be added to `_freeze` spans, which include them.
cProfile preserves separate hash/import/subprocess rows in summary.json. Baseline partial snapshots omit unfinished frame time; no exact percentage attribution is inferred.

### Named cProfile costs

| Variant | Function | Retained calls | Exclusive wall s | Inclusive wall s | Processes with retained row |
| --- | --- | ---: | ---: | ---: | ---: |
| before | hash_update | 42,760 | 11.823272175 | 11.893503306 | 3/3 |
| before | sha256_constructor | 19,207 | 0.009107284 | 0.009107284 | 3/3 |
| before | buffered_reader_read | 61,258 | 34.404768859 | 34.486427863 | 2/3 |
| before | text_io_read | 0 | 0.000000000 | 0.000000000 | 0/3 |
| before | import_find_and_load | 115 | 0.000416048 | 0.278871463 | 3/3 |
| before | observer_redact | 184,833 | 10.407338612 | 77.882867743 | 3/3 |
| before | observer_snapshot | 99 | 0.154420442 | 119.896369325 | 3/3 |
| after | hash_update | 3,281 | 0.031418243 | 0.031418243 | 4/4 |
| after | sha256_constructor | 4,997 | 0.013363049 | 0.013363049 | 4/4 |
| after | buffered_reader_read | 7,511 | 0.012941342 | 0.012941342 | 3/4 |
| after | text_io_read | 12 | 0.016830153 | 0.016859467 | 3/4 |
| after | import_find_and_load | 162 | 0.000549869 | 0.345100900 | 4/4 |
| after | observer_redact | 5,207 | 0.293712583 | 2.135498523 | 4/4 |
| after | observer_snapshot | 2 | 0.000019831 | 0.038494439 | 1/4 |

Exclusive means cProfile self_s under its default wall-clock timer, including waits. It does not mean CPU seconds. These are sums of retained process rows, not disjoint shares of ordinary runtime. Buffered/text read rows missing from the top200 are unknown, not zero. `_find_and_load` is the outer import row; its inclusive time already includes nested import execution. Observer snapshot/redaction costs occur only in instrumented runs.

| Variant | Mode | Periodic observer warnings | Environment-iteration KeyError |
| --- | --- | --- | --- |
| both | all four modes | none | none |

### Selected file/read/write syscall counts

| Variant | Syscall | Retained calls | Errors | Strace reported s |
| --- | --- | ---: | ---: | ---: |
| before | lstat | 123,357 | 82 | 1.540516 |
| before | read | 107,138 | 0 | 1.469541 |
| before | stat | 84,487 | 1,212 | 0.337898 |
| before | openat | 39,304 | 3,642 | 0.176945 |
| before | getdents64 | 13,250 | 0 | 0.075157 |
| before | newfstatat | 126 | 102 | 0.000618 |
| before | total | 369,503 | 5,354 | 3.616651 |
| after | lstat | 20,622 | 332 | 0.093425 |
| after | stat | 18,565 | 1,416 | 0.077228 |
| after | read | 16,457 | 0 | 0.067709 |
| after | openat | 11,196 | 1,508 | 0.060485 |
| after | getdents64 | 1,585 | 0 | 0.010918 |
| after | newfstatat | 549 | 206 | 0.002975 |
| after | total | 75,145 | 4,661 | 0.375717 |

Totals cover the strace `%file,read,write,getdents64` filter, not every syscall. Baseline syscall passes time out, whereas candidate nodes finish; counts are censored baseline observations, not equal completed work. Strace system-call seconds are not a full accounting of ordinary process waiting or CPU.

## Focused original failure groups

115 selected nodes: {'setup:passed': 115, 'call:passed': 115, 'teardown:passed': 115}. Wall 44.236395s; complete focus result `True`.

| Module | Nodes | Setup s | Call s | Teardown s |
| --- | ---: | ---: | ---: | ---: |
| tests/test_research_precision_campaign.py | 44 | 0.015372 | 9.257105 | 0.004252 |
| tests/test_research_step_refinement_campaign.py | 27 | 0.011022 | 16.118567 | 0.002968 |
| tests/test_research_common_entry_coast_campaign.py | 20 | 0.655331 | 5.349936 | 0.002159 |
| tests/test_research_cutoff_state_coast.py | 11 | 0.942873 | 4.218844 | 0.001224 |
| tests/test_research_departure_campaign.py | 13 | 1.450289 | 4.938484 | 0.001876 |

## Pinned manufactured scaling

| Case | Variant | Pass | Bytes/phase | Files/phase | Three-phase wall s | Self CPU s | Git wall s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 00 | compact-package | first | 3,218,714 | 173 | 0.035523 | 0.016728 | 0.019494 |
| 00 | compact-package | repeat | 3,218,714 | 173 | 0.034005 | 0.016061 | 0.018646 |
| 00 | full-manufactured | first | 3,219,832 | 206 | 0.037406 | 0.018519 | 0.019566 |
| 00 | full-manufactured | repeat | 3,219,832 | 206 | 0.036990 | 0.018322 | 0.019334 |
| 01 | compact-package | first | 3,218,714 | 173 | 0.035011 | 0.016350 | 0.019382 |
| 01 | compact-package | repeat | 3,218,714 | 173 | 0.034269 | 0.016129 | 0.018779 |
| 01 | full-manufactured | first | 19,997,048 | 206 | 0.101197 | 0.044277 | 0.057654 |
| 01 | full-manufactured | repeat | 19,997,048 | 206 | 0.101016 | 0.043715 | 0.058004 |
| 02 | compact-package | first | 3,218,714 | 173 | 0.037491 | 0.017380 | 0.020813 |
| 02 | compact-package | repeat | 3,218,714 | 173 | 0.035699 | 0.016736 | 0.019640 |
| 02 | full-manufactured | first | 137,437,560 | 206 | 0.237899 | 0.227348 | 0.011963 |
| 02 | full-manufactured | repeat | 137,437,560 | 206 | 0.231513 | 0.223303 | 0.009056 |
| 03 | compact-package | first | 3,218,714 | 173 | 0.036393 | 0.016811 | 0.020302 |
| 03 | compact-package | repeat | 3,218,714 | 173 | 0.035868 | 0.016454 | 0.020114 |
| 03 | full-manufactured | first | 19,997,048 | 206 | 0.111225 | 0.043338 | 0.068587 |
| 03 | full-manufactured | repeat | 19,997,048 | 206 | 0.111710 | 0.043449 | 0.068967 |
| 04 | compact-package | first | 3,218,714 | 173 | 0.035142 | 0.016284 | 0.019587 |
| 04 | compact-package | repeat | 3,218,714 | 173 | 0.034079 | 0.016087 | 0.018638 |
| 04 | full-manufactured | first | 20,011,928 | 686 | 0.150000 | 0.075055 | 0.075771 |
| 04 | full-manufactured | repeat | 20,011,928 | 686 | 0.155022 | 0.073891 | 0.081896 |

## Limits

- Baseline precision call timeouts are censored; their candidate speedup is a lower bound, not completed baseline runtime.
- Ordinary passes measure two representative synthetic nodes, not a complete portable/live lane.
- Before always precedes after on one runner; cache state is observed only through available counters, never asserted cold/warm.
- Counter/cProfile/strace runs have overhead and cannot replace ordinary timing or full qualification.
- Partial baseline profiles are lower bounds and omit unfinished active frames; cProfile inclusive rows overlap.
- Named cProfile times use the default wall-clock timer, including waits; self_s is exclusive function time, not CPU time.
- The retained top-200 rows omit small functions; missing read/observer rows are unknown, not zero. Import/hash rows have their separate retained subset.
- Observer snapshot/redaction is instrumentation-only overhead. Any reported periodic-thread warnings further limit cProfile sampling completeness; warning status is recorded per pass.
- Strace totals cover only the selected %file,read,write,getdents64 filter; not every system call.
- Sampled /proc I/O sums can overlap through parent/child accounting and miss final child I/O; not unique physical reads.
- Counter logical hash bytes omit sha256(raw) constructors/archive member hashing outside named _pin routines.
- Scaling generation is outside timings and its files are generated/cached; Git timing varies independently of byte/file dimensions.
- Results describe only the recorded candidate revision; full portable/live and unchanged-revision qualification are separate hosted checks.

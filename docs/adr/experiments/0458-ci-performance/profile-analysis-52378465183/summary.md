# Paired Linux profile 52378465183

https://github.com/wa-pis/ariadnes-thread/actions/runs/52378465183

Baseline `7ab4ec64bf8cd1c2abcbbb391792894710b15055`; candidate `be8c0dd3413fc2f2eb96b91be83393f44749bd13`.
Artifact SHA256 recomputed and matches GitHub. All three explicit Conda inventories are byte-identical.
Both variants use the recorded pinned Python3.12.14 and one Conda prefix.

## Ordinary timing

| Pass | Node | Before call s | Outcome | After call s | Outcome | Ratio |
| --- | --- | ---: | --- | ---: | --- | ---: |
| 1 | test_actual_cold_entry_scientific_stops[success-point-consistency-6] | 30.038457 | failed (censored) | 0.361374 | passed | >83.12x |
| 1 | test_step_cold_only_two_fresh_rows[success-point-consistency] | 60.038486 | failed (censored) | 0.622069 | passed | >96.51x |
| 2 | test_actual_cold_entry_scientific_stops[success-point-consistency-6] | 30.038149 | failed (censored) | 0.350279 | passed | >85.75x |
| 2 | test_step_cold_only_two_fresh_rows[success-point-consistency] | 106.272170 | passed | 0.612682 | passed | 173.45x |

All setup/call/teardown durations and outcomes are retained by node in summary.json.
No portable/live qualification is inferred from this two-node timing sample.

## Ordinary resources

| Variant/pass | Wall s | CPU user+system s | wait4 maxRSS MiB | Sampled tree peakRSS MiB | Sampled rchar GiB | Sampled read_bytes GiB | Return code |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| before/pass-01 | 90.585933 | 24.304875 | 107.91 | 173.07 | 66.130262 | 65.379963 | 1 |
| before/pass-02 | 136.872274 | 40.052564 | 108.17 | 191.75 | 112.018708 | 100.995010 | 1 |
| after/pass-01 | 1.510123 | 1.297976 | 51.77 | 111.59 | 0.166618 | 0.006866 | 0 |
| after/pass-02 | 1.510196 | 1.287785 | 51.70 | 85.60 | 0.168963 | 0.000000 | 0 |

## Direct hashing and other costs

- before: 59,581,073,347 logical `_pin` bytes; 90,637 hash updates; 1 partial process profiles. Git: 18 subprocesses, 2.306964s aggregate observed lifetime.
  - `research_precision_audit.py:_pin`: 10134 calls/10134 completed; inclusive wall 36.797713s, inclusive CPU 10.600312s.
  - `research_precision_campaign.py:_freeze`: 6 calls/5 completed; inclusive wall 87.342078s, inclusive CPU 25.559533s.
  - `research_precision_campaign.py:_pin`: 28704 calls/28703 completed; inclusive wall 94.226862s, inclusive CPU 27.702613s.
  - `research_precision_campaign.py:_runtime_sources`: 5 calls/5 completed; inclusive wall 0.052057s, inclusive CPU 0.052051s.
- after: 67,794,876 logical `_pin` bytes; 3,272 hash updates; 0 partial process profiles. Git: 24 subprocesses, 0.624729s aggregate observed lifetime.
  - `research_precision_audit.py:_pin`: 1233 calls/1233 completed; inclusive wall 0.055729s, inclusive CPU 0.055774s.
  - `research_precision_campaign.py:_freeze`: 6 calls/6 completed; inclusive wall 0.410832s, inclusive CPU 0.390620s.
  - `research_precision_campaign.py:_pin`: 2039 calls/2039 completed; inclusive wall 0.096157s, inclusive CPU 0.096227s.
  - `research_precision_campaign.py:_runtime_sources`: 5 calls/5 completed; inclusive wall 0.050610s, inclusive CPU 0.050589s.

The six producer freeze calls remain present on both sides. The compact fixture removes unrelated retained bytes from artificial checkout scope while the original hash and independent auditor execute. Baseline `_pin` wall spans must not be added to `_freeze` spans, which include them.
cProfile preserves separate hash/import/subprocess rows in summary.json. Baseline partial snapshots omit unfinished frame time; no exact percentage attribution is inferred.

### Named cProfile costs

| Variant | Function | Retained calls | Exclusive wall s | Inclusive wall s | Processes with retained row |
| --- | --- | ---: | ---: | ---: | ---: |
| before | hash_update | 45,941 | 12.553015297 | 12.633025587 | 3/3 |
| before | sha256_constructor | 21,848 | 0.012011535 | 0.012011535 | 3/3 |
| before | buffered_reader_read | 67,079 | 33.300855475 | 33.391254772 | 2/3 |
| before | text_io_read | 8 | 1.007502115 | 1.007766227 | 2/3 |
| before | import_find_and_load | 124 | 0.000486068 | 0.313564322 | 3/3 |
| before | observer_redact | 183,801 | 10.679389386 | 80.890764801 | 3/3 |
| before | observer_snapshot | 95 | 0.145298886 | 91.894577819 | 3/3 |
| after | hash_update | 3,272 | 0.032220321 | 0.032220321 | 4/4 |
| after | sha256_constructor | 4,990 | 0.013696956 | 0.013696956 | 4/4 |
| after | buffered_reader_read | 7,496 | 0.015044183 | 0.015044183 | 3/4 |
| after | text_io_read | 8 | 0.012975340 | 0.013001020 | 2/4 |
| after | import_find_and_load | 174 | 0.000660444 | 0.403063768 | 4/4 |
| after | observer_redact | 5,339 | 0.298341168 | 3.460780722 | 4/4 |
| after | observer_snapshot | 0 | 0.000000000 | 0.000000000 | 0/4 |

Exclusive means cProfile self_s under its default wall-clock timer, including waits. It does not mean CPU seconds. These are sums of retained process rows, not disjoint shares of ordinary runtime. Buffered/text read rows missing from the top200 are unknown, not zero. `_find_and_load` is the outer import row; its inclusive time already includes nested import execution. Observer snapshot/redaction costs occur only in instrumented runs.

| Variant | Mode | Periodic observer warnings | Environment-iteration KeyError |
| --- | --- | --- | --- |
| both | all four modes | none | none |

### Selected file/read/write syscall counts

| Variant | Syscall | Retained calls | Errors | Strace reported s |
| --- | --- | ---: | ---: | ---: |
| before | read | 107,673 | 0 | 1.615397 |
| before | lstat | 122,001 | 82 | 1.449084 |
| before | stat | 84,128 | 1,208 | 0.347323 |
| before | openat | 38,527 | 3,501 | 0.188327 |
| before | getdents64 | 12,834 | 0 | 0.087801 |
| before | newfstatat | 126 | 102 | 0.000633 |
| before | total | 367,112 | 5,209 | 3.707625 |
| after | lstat | 20,557 | 332 | 0.097721 |
| after | stat | 18,517 | 1,412 | 0.077271 |
| after | read | 16,422 | 0 | 0.071964 |
| after | openat | 11,168 | 1,506 | 0.064743 |
| after | getdents64 | 1,577 | 0 | 0.010032 |
| after | newfstatat | 545 | 206 | 0.002386 |
| after | total | 74,930 | 4,651 | 0.384999 |

Totals cover the strace `%file,read,write,getdents64` filter, not every syscall. Baseline syscall passes time out, whereas candidate nodes finish; counts are censored baseline observations, not equal completed work. Strace system-call seconds are not a full accounting of ordinary process waiting or CPU.

## Focused original failure groups

115 selected nodes: {'setup:passed': 115, 'call:passed': 115, 'teardown:passed': 115}. Wall 46.129473s; complete focus result `True`.

| Module | Nodes | Setup s | Call s | Teardown s |
| --- | ---: | ---: | ---: | ---: |
| tests/test_research_precision_campaign.py | 44 | 0.018809 | 9.756486 | 0.005145 |
| tests/test_research_step_refinement_campaign.py | 27 | 0.012449 | 16.618079 | 0.003138 |
| tests/test_research_common_entry_coast_campaign.py | 20 | 0.669152 | 5.468445 | 0.002235 |
| tests/test_research_cutoff_state_coast.py | 11 | 1.062031 | 4.631622 | 0.001278 |
| tests/test_research_departure_campaign.py | 13 | 1.350331 | 5.227943 | 0.002000 |

## Pinned manufactured scaling

| Case | Variant | Pass | Bytes/phase | Files/phase | Three-phase wall s | Self CPU s | Git wall s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 00 | compact-package | first | 3,201,663 | 172 | 0.035918 | 0.017367 | 0.019183 |
| 00 | compact-package | repeat | 3,201,663 | 172 | 0.034798 | 0.016434 | 0.019002 |
| 00 | full-manufactured | first | 3,202,781 | 205 | 0.038742 | 0.019405 | 0.020058 |
| 00 | full-manufactured | repeat | 3,202,781 | 205 | 0.037191 | 0.018461 | 0.019387 |
| 01 | compact-package | first | 3,201,663 | 172 | 0.035415 | 0.016510 | 0.019707 |
| 01 | compact-package | repeat | 3,201,663 | 172 | 0.034705 | 0.016130 | 0.019291 |
| 01 | full-manufactured | first | 19,979,997 | 205 | 0.115397 | 0.045508 | 0.070714 |
| 01 | full-manufactured | repeat | 19,979,997 | 205 | 0.115194 | 0.044627 | 0.071412 |
| 02 | compact-package | first | 3,201,663 | 172 | 0.035628 | 0.016682 | 0.019806 |
| 02 | compact-package | repeat | 3,201,663 | 172 | 0.034840 | 0.016449 | 0.019064 |
| 02 | full-manufactured | first | 137,420,509 | 205 | 0.233983 | 0.225259 | 0.009576 |
| 02 | full-manufactured | repeat | 137,420,509 | 205 | 0.234662 | 0.225817 | 0.009869 |
| 03 | compact-package | first | 3,201,663 | 172 | 0.036734 | 0.017046 | 0.020488 |
| 03 | compact-package | repeat | 3,201,663 | 172 | 0.034664 | 0.016207 | 0.019111 |
| 03 | full-manufactured | first | 19,979,997 | 205 | 0.053440 | 0.045193 | 0.009104 |
| 03 | full-manufactured | repeat | 19,979,997 | 205 | 0.055007 | 0.046401 | 0.009419 |
| 04 | compact-package | first | 3,201,663 | 172 | 0.035491 | 0.016435 | 0.019803 |
| 04 | compact-package | repeat | 3,201,663 | 172 | 0.035277 | 0.016738 | 0.019225 |
| 04 | full-manufactured | first | 19,994,877 | 685 | 0.148720 | 0.073802 | 0.075749 |
| 04 | full-manufactured | repeat | 19,994,877 | 685 | 0.147206 | 0.073102 | 0.074908 |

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

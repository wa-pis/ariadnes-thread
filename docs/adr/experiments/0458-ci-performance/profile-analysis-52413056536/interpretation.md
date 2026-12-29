# 9e74 to 4d3 measured attribution

Run [52413056536](https://github.com/wa-pis/ariadnes-thread/actions/runs/52413056536); exact source heads `9e74fa07831fad3b283495308df186c7b9173f86` → `4d3f160ae5b8786f7326a174d3d975099cf57517`. All three Conda inventories are byte-equal (`dd5fa8f047192ee8dca8c8ed2c7cf12a5ec602d675a850eb1eb06fbd82ec2843`); Python 3.12.14. Successful byte comparisons cover both measured YAML files and the workflow workspace copy; setup used relative `environment-file: environment.yml`. Isolated editable imports and all expected historical Git object inventories are verified.

Runner GitHub Actions 1000066740, `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39`; guest lscpu reports 4 CPUs and AMD EPYC 9V45 96-Core Processor. This is guest-reported hardware, not an authenticated physical provider.

| Pass | Node | Baseline call s | Candidate call s | Strict speedup lower bound |
| --- | --- | ---: | ---: | ---: |
| 1 | tests/test_research_precision_campaign.py | 30.037646 (timeout) | 0.349668 | >85.90× |
| 1 | tests/test_research_step_refinement_campaign.py | 119.386246 (timeout) | 0.606957 | >196.70× |
| 2 | tests/test_research_precision_campaign.py | 30.037681 (timeout) | 0.338911 | >88.63× |
| 2 | tests/test_research_step_refinement_campaign.py | 118.360951 (timeout) | 0.604275 | >195.87× |

Both baseline nodes time out in both ordinary passes. The step call includes fixture work before its original subprocess timeout; its 118–119s observations are still censored. Candidate ordinary/counter/cProfile/syscall passes all succeed. Original setup/call/teardown assertions remain active.

Counter `_pin` input: **62,550,456,653 → 67,949,625 logical bytes (920.54× less)**; hash updates **93,277 → 3,281**. Producer `_freeze` still runs six times: baseline five complete plus one partial, candidate all six complete. Counter Git subprocess wall is **5.982370 → 0.579611s**; runtime source checks **0.048617 → 0.047394s**.

| Retained cProfile row | Baseline exclusive wall s | Candidate exclusive wall s |
| --- | ---: | ---: |
| hash_update | 11.823272175 | 0.031418243 |
| buffered_reader_read | 34.404768859 | 0.012941342 |
| import_find_and_load | 0.000416048 | 0.000549869 |

Outer import inclusive wall: **0.278871 → 0.345101s**. Baseline text read is absent from retained rows (unknown); candidate text-read self time is 0.016830s. Baseline cProfile has two partial children out of three processes; candidate has four complete processes. No periodic observer warnings or environment iteration KeyErrors occur in any pass. These default-timer wall rows include waits and overlap with instrumentation; they cannot establish an exact ordinary-runtime percentage.

Selected strace calls: **369,503 → 75,145**, including reads **107,138 → 16,457**, lstat **123,357 → 20,622**, stat **84,487 → 18,565**, openat **39,304 → 11,196**, getdents64 **13,250 → 1,585**. The baseline is censored, and the filter covers file/read/write/directory operations rather than all syscalls.

Ordinary process wall **149.955/148.958 → 1.408411/1.408509s**, CPU **45.086/44.577 → 1.215/1.242s**. The large wall/CPU gap and storage counters support read/wait cost in addition to digest CPU. Sampled parent/child I/O may overlap and is not unique physical-byte accounting.

**Focus:** 115 nodes, all 345 setup/call/teardown reports pass, 44.236395s; five formerly affected modules retain their complete focused coverage. All diagnostic checkout metadata inventories compare equal. This does not substitute for full portable/live bytewise snapshots.

**Coverage:** independently recomputed all eight collection-file hashes/byte counts and both partitions. No baseline node is removed or moved; all original order is retained. Portable 12,414 → 12,515 (+101 allowed CI/test-helper regressions); live remains exactly 532 and archive exactly 53, with identical ordered live/archive inventories.

**Scaling:** all 20 rows keep original checks and import no scientific modules. At 128MiB, full three-phase wall 0.237899/0.231513s versus compact 0.037491/0.035699s (6.35/6.49×). Adding 128MiB raises full self CPU 0.208829/0.204981s; 32→512 files at fixed 16MiB raises full self CPU 0.031717/0.030442s and Git wall 0.007183/0.012929s. Generation is outside timings; no cache is cleared.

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
- Ordinary baseline step calls include fixture construction before their original subprocess timeout; their 118–119s call durations remain censored lower bounds.
- Successful YAML cmp commands and setup records establish the relative environment.yml path; actual source heads and isolated imports are verified separately.
- Guest lscpu is reported as exposed to the VM, not authenticated physical CPU/provider. Provider inference from a kernel suffix remains only an inference.
- This diagnostic has metadata inventory equality; mandatory bytewise full checkout snapshots belong to separate full CI qualification.
- Current 9e74/4d3 tree byte volumes are in archive-byte-attribution-9e74-to-4d3.json. Byte shares are not runtime shares; later publication archives are not in measured4d3.

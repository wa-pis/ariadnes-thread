# Locked-environment Linux diagnostic attribution

Run [52471563542](https://github.com/wa-pis/ariadnes-thread/actions/runs/52471563542); `9e74fa07831fad3b283495308df186c7b9173f86` → `1a21a50587699667fc27c4cd90d242dfb11d8ae7`.

All five retained Conda inventories exactly match the original 389-package reference `dd5fa8f047192ee8dca8c8ed2c7cf12a5ec602d675a850eb1eb06fbd82ec2843`. All three source environment.yml copies match `c2948772bfbe09677354f803d9ba79e4c78eb44c5916c98b8d58126832c0e4b7`. Staging and pre-measurement verification succeed; the relative input `../../_temp/ariadna-ci-environment/environment.yml` resolves to the staged file outside all source checkouts. Source imports are isolated to the expected before/after checkout. These are diagnostic results, not full-lane qualification.

Runner GitHub Actions 1000066951; guest reports 4 CPUs, AMD EPYC 9V74 80-Core Processor; `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39`.

| Pass | Module | Before call s | Baseline state | After call s | Speedup |
| --- | --- | ---: | --- | ---: | ---: |
| 1 | tests/test_research_precision_campaign.py | 30.050621 | failed timeout/censored | 0.792873 | >37.90× |
| 1 | tests/test_research_step_refinement_campaign.py | 119.465498 | failed timeout/censored | 0.891615 | >133.99× |
| 2 | tests/test_research_precision_campaign.py | 30.051249 | failed timeout/censored | 0.394082 | >76.26× |
| 2 | tests/test_research_step_refinement_campaign.py | 119.349142 | failed timeout/censored | 0.737780 | >161.77× |

A baseline timeout is a censored bound rather than completed runtime. Setup and teardown phase outcomes remain in summary.json.

| Variant/pass | Process wall s | CPU user+system s | wait4 maxRSS MiB |
| --- | ---: | ---: | ---: |
| before/pass-01 | 150.208643 | 47.278239 | 55.16 |
| before/pass-02 | 150.115737 | 48.072996 | 55.20 |
| after/pass-01 | 2.318628 | 1.621425 | 51.57 |
| after/pass-02 | 1.713019 | 1.573851 | 51.54 |

Counter pin input: **36,987,742,497 → 67,949,569 bytes (544.34× reduction)**. Hash updates: 55,494 → 3,281. Aggregate counter Git subprocess wall: 0.435835 → 0.836858s. Freeze/source/auditor checks remain represented in the detailed counter function records.

| Retained cProfile row | Before exclusive wall s | After exclusive wall s |
| --- | ---: | ---: |
| hash_update | 10.655606658 | 0.038485775 |
| buffered_reader_read | 32.539805278 | 0.019812315 |
| import_find_and_load | 0.000454410 | 0.000741264 |

cProfile uses wall-clock time, including waits; self time is not CPU time. Partial baseline process profiles censor unfinished work. Missing retained rows remain unknown rather than zero. No exact ordinary-runtime percentage is inferred.

Focused formerly affected groups: **115 nodes**, phases {'call:passed': 115, 'setup:passed': 115, 'teardown:passed': 115}, 58.897186s; result all_passed=True. All 20 scaling cases retain original checks. No observer-thread warnings or environment-iteration KeyErrors appear.

| Lane | Before | After | Added | Removed | Order preserved |
| --- | ---: | ---: | ---: | ---: | --- |
| all | 12946 | 13073 | 127 | 0 | True |
| portable | 12414 | 12541 | 127 | 0 | True |
| live | 532 | 532 | 0 | 0 | True |
| archive | 53 | 53 | 0 | 0 | True |

Live/archive ordered inventories are identical. Full bytewise checkout snapshots and all portable/live runtime reports remain the responsibility of separate full CI runs.

| Scaling repetition | 128MiB full wall s | Compact wall s | Ratio | Extra full CPU s, 0→128MiB | Extra full CPU s, 32→512 files | Extra Git wall s, 32→512 files |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| first | 0.289275 | 0.039445 | 7.33× | 0.254694 | 0.039147 | 0.002549 |
| repeat | 0.289198 | 0.038781 | 7.46× | 0.254561 | 0.039124 | 0.002739 |

| Exact revision | Tracked logical bytes | Archive-class logical bytes | Archive byte share |
| --- | ---: | ---: | ---: |
| `9e74fa07831fad3b283495308df186c7b9173f86` | 8,898,754,001 | 8,388,291,532 | 94.263664% |
| `1a21a50587699667fc27c4cd90d242dfb11d8ae7` | 8,996,063,484 | 8,480,967,786 | 94.274210% |

These are exact immutable-tree Git size records, including the candidate publication evidence and environment lock/helper. No scientific/archive payload was opened. The 94% values describe bytes and do not assign an ordinary-runtime or CPU percentage. The prior 4d3 sizes are not relabeled as this candidate.

Scaling generation occurs outside timed phases; cache is not cleared. File count and byte volume are separately controlled. Git/read/wait/import evidence remains distinct from digest CPU; do not treat archive byte share as runtime share.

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
- Ordinary baseline step calls include fixture construction before their original subprocess timeout; current observed timeout durations remain censored lower bounds, not completed runtimes.
- Successful YAML cmp commands and setup records establish the relative environment.yml path; actual source heads and isolated imports are verified separately.
- Guest lscpu is reported as exposed to the VM, not authenticated physical CPU/provider. Provider inference from a kernel suffix remains only an inference.
- This diagnostic has metadata inventory equality; mandatory bytewise full checkout snapshots belong to separate full CI qualification.
- Earlier 9e74/4d3 archive-byte metadata describes its own source generation. Byte shares are not runtime shares; this candidate adds environment-staging helper/tests and previously published evidence.
- Current archive-class byte shares come from exact 9e74/1a21 Git tree size metadata. They are logical-byte shares, not wall-time/CPU fractions; censored counters and exclusive cProfile wall rows remain distinct observations.
- The metadata report triple-round byte value is only a hypothetical size calculation for three full-tree passes, not observed I/O or a pass count. The candidate artificial checkout intentionally excludes unrelated retained archives while preserving original producer/auditor checks.

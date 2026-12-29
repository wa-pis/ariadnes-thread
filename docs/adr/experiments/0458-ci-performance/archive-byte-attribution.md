# Retained archive-byte contribution

Baseline `7ab4ec64bf8cd1c2abcbbb391792894710b15055` is the recorded head of original run735. The retained recursive Git tree contains 4,830 tracked blobs and 7,944,802,287 logical blob bytes. Its metadata archive SHA256 was recomputed and matches its retained manifest; the tree is not truncated.

| Class | Blobs | Logical bytes | Fraction of tracked bytes |
| --- | ---: | ---: | ---: |
| All tracked files | 4,830 | 7,944,802,287 | 100% |
| Archives by explicit filename predicate | 634 | 7,488,132,656 | 94.252% |
| Split parts alone | 96 | 5,958,502,267 | 74.999% |

Predicate: `.part` occurs in the filename path, or path ends with `.zip`, `.gz`, `.xz`, `.tar` or `.bz2`. The complete selected metadata inventory is retained in the JSON file.

The unchanged producer `_freeze` hashes each tracked member twice and the independent auditor `_pin` hashes the frozen inventory once. Therefore three completed tracked inventory rounds stream at least 22,464,397,968 logical archive bytes per full artificial pattern, plus other files and explicit inputs. Actual counters in52374394374 retain two complete baseline step children with23,846,294,139 and23,851,233,042 logical `_pin` bytes; compact children retain20,326,906/20,329,675/23,290,211bytes while preserving all six original freeze calls across the selected workload.

This attributes data volume, not94.252% of runtime. It does not imply unique disk traffic or physical allocation. The SHA/read/Git/cProfile/syscall measurements have observer overhead, partial baseline snapshots, overlapping inclusive rows and cache effects; ordinary timing remains the speedup evidence. No scientific archive payload was opened or rehashed in this analysis.

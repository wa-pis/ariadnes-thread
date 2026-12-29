# Completed Actions preparation and lane intervals

Intervals below use retained API start/end timestamps at 1s granularity. Portable lane totals remain pending until completed. Checkout rows separate reporting tools from the full scientific source/history checkout.

| Run / revision | Lane | Reporting checkout s | Full source/history checkout s | Conda setup s | Editable install s | Environment/import/history record s | Native smoke s | Four collections s | Preparation to lane start s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [52374394365](https://github.com/wa-pis/ariadnes-thread/actions/runs/52374394365) / 63eb71c | portable | 566 | 112 | 87 | 2 | 2 | 2 | 55 | 828 |
| [52374394365](https://github.com/wa-pis/ariadnes-thread/actions/runs/52374394365) / 63eb71c | live | 400 | 103 | 88 | 1 | 3 | 1 | 52 | 650 |
| [52376340236](https://github.com/wa-pis/ariadnes-thread/actions/runs/52376340236) / d00ed18 | portable | 1 | 98 | 84 | 2 | 2 | 1 | 55 | 246 |
| [52376340236](https://github.com/wa-pis/ariadnes-thread/actions/runs/52376340236) / d00ed18 | live | 4 | 83 | 72 | 1 | 2 | 1 | 36 | 205 |
| [52377245184](https://github.com/wa-pis/ariadnes-thread/actions/runs/52377245184) / d00ed18 | portable | 2 | 101 | 101 | 1 | 2 | 1 | 47 | 257 |
| [52377245184](https://github.com/wa-pis/ariadnes-thread/actions/runs/52377245184) / d00ed18 | live | 1 | 85 | 86 | 1 | 2 | 1 | 36 | 214 |
| [52378517425](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378517425) / be8c0dd | portable | 4 | 131 | 77 | 1 | 2 | 1 | 36 | 256 |
| [52378517425](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378517425) / be8c0dd | live | 1 | 159 | 87 | 0 | 2 | 1 | 33 | 285 |
| [52378599911](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378599911) / be8c0dd | portable | 1 | 101 | 82 | 1 | 2 | 1 | 45 | 235 |
| [52378599911](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378599911) / be8c0dd | live | 4 | 147 | 75 | 1 | 2 | 1 | 35 | 271 |

## Lane envelope and mandatory full snapshots

| Run / revision | Lane | API lane state | Completed API lane s | Recorded pytest process s | Non-pytest lane envelope s | Full snapshot equality / members |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 52374394365 / 63eb71c | portable | completed success | 14326 | 14283.4 | 42.5874 | True / None,None |
| 52374394365 / 63eb71c | live | completed success | 1059 | 1016.71 | 42.2867 | True / None,None |
| 52376340236 / d00ed18 | portable | completed success | 13499 | 13460.8 | 38.1791 | True / None,None |
| 52376340236 / d00ed18 | live | completed success | 817 | 790.749 | 26.2514 | True / None,None |
| 52377245184 / d00ed18 | portable | completed success | 10849 | 10809.2 | 39.7997 | True / None,None |
| 52377245184 / d00ed18 | live | completed success | 655 | 628.172 | 26.8283 | True / None,None |
| 52378517425 / be8c0dd | portable | completed success | 9394 | 9367.96 | 26.0354 | True / None,None |
| 52378517425 / be8c0dd | live | completed success | 656 | 628.166 | 27.8338 | True / 4860,4860 |
| 52378599911 / be8c0dd | portable | completed success | 10593 | 10552.5 | 40.4719 | True / None,None |
| 52378599911 / be8c0dd | live | completed success | 816 | 789.81 | 26.1901 | True / 4860,4860 |

## Post-lane evidence handling

| Run / revision | Lane | Completed evidence sanitation s | Completed upload s | Job outside preparation and required lane s |
| --- | --- | ---: | ---: | ---: |
| 52374394365 / 63eb71c | portable | 111 | 3 | 121 |
| 52374394365 / 63eb71c | live | 21 | 2 | 29 |
| 52376340236 / d00ed18 | portable | 112 | 3 | 121 |
| 52376340236 / d00ed18 | live | 14 | 1 | 19 |
| 52377245184 / d00ed18 | portable | 84 | 3 | 97 |
| 52377245184 / d00ed18 | live | 12 | 1 | 18 |
| 52378517425 / be8c0dd | portable | 72 | 2 | 80 |
| 52378517425 / be8c0dd | live | 11 | 2 | 20 |
| 52378599911 / be8c0dd | portable | 80 | 2 | 90 |
| 52378599911 / be8c0dd | live | 14 | 2 | 22 |

Full snapshot equality reuses the independent immutable-artifact audit cache; member counts may be unretained. Full snapshot phases have no independent API/monotonic timing. The non-pytest lane envelope includes both full snapshots and other mandatory wrapper/validation work. It must not be reported as isolated hashing cost.

The JSON preserves every original timestamp, job/runner identity, step status and conclusion, plus SHA256 of each locally retained jobs.json used for this derived snapshot.

## Limits

- API timestamps have 1s granularity; small intervals and zeros are coarse, not precise microbenchmarks.
- All durations require completed start/end timestamps. In-progress lane/job totals remain null/pending.
- Hosted runners, hardware/load, storage/cache and network conditions differ; these are observed intervals, not isolated causal savings.
- Reporting-tool sparse checkout affects preparation, separately from scientific source, pytest and immutable-parent reuse.
- The measured-source checkout still obtains full source/history; environment/history recording and four test collections remain mandatory.
- There are no separate API snapshot steps. ci_runner.lane_run performs full snapshot.before and snapshot.after inside the lane step.
- Lane API elapsed minus recorded pytest process elapsed includes both snapshots, report validation and wrapper/scheduling overhead; it is not isolated SHA256 time.
- Regular lane artifacts do not record per-snapshot monotonic timers or actual CPU model/storage throughput.

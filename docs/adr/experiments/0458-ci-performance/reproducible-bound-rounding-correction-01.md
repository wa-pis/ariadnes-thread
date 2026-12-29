# Censored-duration ratio display correction

This correction applies to immutable diagnostic52471563542 at1a21a50.
Original raw measurements, JSON, derived text and diagnostic archive remain
unchanged. The adjacent JSON binds every original file digest and input value.

Some original derived text rounds a ratio upward beside a strict `>` sign.
The current report instead uses downward-rounded empirical ratios:

| Pass | Module | Recorded timeout-phase / successful-call ratio | Downward display |
| --- | --- | ---: | ---: |
| 1 | precision | 37.900937457237376 | 37.90 |
| 1 | step refinement | 133.98770139901166 | 133.98 |
| 2 | precision | 76.25636168897128 | 76.25 |
| 2 | step refinement | 161.76801217657606 | 161.76 |

These are ratios of observed elapsed phases with censored baseline failures.
Timeout cleanup/reporting overhead was not separately bounded; they are not
proved counterfactual completed-runtime speedup bounds. The table of actual
baseline timeouts and completed candidate calls remains the primary result.
All candidate pass/focus/scaling and exact environment/coverage results remain
unchanged. No test, integrity check or scientific criterion is relaxed.

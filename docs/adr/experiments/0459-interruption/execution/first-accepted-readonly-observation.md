# First accepted point in the distinct recovery episode

Observed at 2026-12-28 23:48:15 UTC. The actual newly published controller event `event-00000000.json` records acceptance, confirmed T2, both actual block passes and an admitted/passing T2–T3 profile pair. Accepted state references are T2 `case-00000000` and T3 `case-00000001`; case2 had started by that observation. This is a read-only observation, pending the separate independent saved-package check.

| Actual completed observation | Position residual (m) | Speed residual (m/s) | Mass gap (kg) | Cutoff reserve (kg) | New attempted arcs | Reused arcs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| T2 case0 | 12,380,917,919.913485 | 561.3083445085629 | 1.6484591469634324e-10 | 189.25153835914193 | 4,399 | 0 |
| T3 case1 | 12,380,917,918.296062 | 561.3083443193684 | 1.8144419300369918e-10 | 189.25153835914193 | 4,399 | 0 |

The first accepted pair therefore records **8,798 new attempted native arcs and zero reused arcs**. Native completion/capture validity and mass gates pass in both observation records; seam closure, target closure and physical validation remain false.

Arithmetic comparison to authenticated E45.4, using each profile's own published baseline:

| Profile | Position change (m) | Speed change (m/s) | Cutoff reserve change (kg) |
| --- | ---: | ---: | ---: |
| T2 | -2,012,370,619.319706 | -417.5575259479573 | -1.1823431123048067e-11 |
| T3 | -2,012,370,618.45261 | -417.5575256875426 | -1.1823431123048067e-11 |

The tiny reserve difference is floating-point scale, not evidence of meaningful fuel reduction. Candidate reserve differences do not measure experimental fuel consumption. All table residuals are SI observation fields. Event `actual_norms` and reductions are scaled by 10 m and 1e-4 m/s and must not be read directly as SI residuals.

The distinct episode uses qualification `af71f3cfbc70b3737cc8e80daaa3b0a12034e70a0d7b69dadf8baa0a9520928d`. The factual [JSON observation report](first-accepted-readonly-observation.json) has SHA256 `2839123774320ade0126f8691fe62bced872ae917eae634c3ec0e8417a148769`. It pins the two completed observation files and event bytes; it is not an independent campaign audit or execution authority. No source, index, docs, raw campaign files or claims were changed, and no scientific/native/optimizer/test/receipt/audit call was made by this watcher.

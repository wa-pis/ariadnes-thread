# Scientific loss assessment: interrupted E46.5 episode

The preserved public logs show substantial scientific work and 13 accepted corrections. They do not provide a reusable, independently authenticated post-reboot campaign state. This assessment summarizes existing immutable inventory and excerpts only; it performs no new search, propagation, optimization, test or scientific audit.

## Observed work and accounting limits

The last monitor, **2026-12-28 09:38:57.995183 UTC**, reported 312 completed observation files, 313 case directories and 40 controller event filenames (`0` through `39`). T2 `case-00000312` had started: its left directory existed, no segment index was yet published, and its right directory and completion marker were absent. The process was active and no outer result was recorded. Observed CPU time was 99,964.44s and elapsed time 165,115s; these are measurements at that monitor, not final resource totals.

Individual numeric excerpts survive for 291 completed observations: **at least 278 T2 and 13 T3**. Their new attempted native arcs total **at least822,717**; they separately report 457,392 reused native arcs. These are excerpt-based lower bounds, not a reconstruction of every integration or the final T2/T3 split. Reused arcs are not new integrations. Some T2 probes used only one new reverse arc with 4,398 reused forward arcs, so multiplying 312 by 4,399 would overstate new work.

## Accepted and refused proposals

Accepted corrections are explicitly logged at events **0,1,2,3,7,10,14,17,20,23,26,27,34**. All 13 have a logged T2/T3 pair and profile pass. Selected T2 milestones are below; values are rounded SI quantities, with the full table preserved separately.

| Logged accepted event | T2/T3 case numbers | Position residual (m) | Speed residual (m/s) | Cutoff reserve (kg) |
| --- | --- | ---: | ---: | ---: |
| 0 | 0 / 1 | 12,380,917,919.9135 | 561.308344509 | 189.251538359 |
| 3 | 6 / 7 | 8,918,743,382.35913 | 47.4835077194 | 159.933713197 |
| 26 | 225 / 226 | 8,262,019,184.55310 | 0.008572174642 | 151.292753676 |
| 27 | 227 / 228 | 8,261,978,915.70518 | 0.00002007488226 | 151.292545863 |
| 34 | 257 / 258 | 8,261,978,882.48796 | 0.0000001731212081 | 151.292544647 |

Relative to the published E45.4 T2 baseline, the last logged accepted correction reduced the position residual by 6,131,309,656.745234m (**42.5984%**) and speed residual by 978.865870283399m/s. Its cutoff reserve was **37.958993712223kg lower**. This compares different candidate trajectories; it is not accumulated fuel physically expended by running the experiment. Event34 improved position by only 33.21722221374512m and speed by 0.000019901761053598m/s versus accepted event27.

Physical rejection is logged at events **4,6,8,11,13,15,18,21,24**. Each retained its prior accepted center and contracted the search radius. Their local capture/mass checks passed in the saved summaries, but actual block acceptance failed: event6 worsened both blocks; the other eight improved position while failing the speed block. Event4 illustrates why a smaller position residual alone was insufficient: its T2 result was 6,648,578,385.846682m and 473.34598749349266m/s, with 141.71791990465454kg reserve, and T3 was not dispatched. These are known rejections, not a claim that every refusal is recovered.

Prediction-only contractions are logged at events **28,30,31,32,33,35** for `no-robust-two-block-prediction`, with no candidate dispatched in those excerpts. The surrogate predicted inadequate position improvement even while the speed block passed prediction. Logged admitted next models—the Broyden update evidence—are explicit at 12 accepted events **1,2,3,7,10,14,17,20,23,26,27,34**; event0's next-model record is unavailable. Event34 reports surrogate rank 6 and condition 408.3908701732319, while physical rank is null. This does not establish a physical Jacobian rank.

At least **eight completed 28-probe Jacobian refresh sequences** are inferred from case-number gaps through accepted case258. This is inference, not independently audited exact accounting. Refresh event rows exceeded the observer's 16MiB capture limit; later cases show further refresh work, but its final extent is unknown. Event filenames36–39 alone do not reveal their scientific decisions.

## Last logged state, lost state and unknown boundary

The last logged accepted pair is event34, T2 case257 and T3 case258. T3 reported 8,261,978,880.929122m position residual and 0.00000044829174548778793m/s speed residual, with the same 151.29254464693088kg reserve. The logged mass gaps were 1.6575540939811617e-10kg (T2) and 1.844000507844612e-10kg (T3). Both were native-audit complete in historical summaries; seam/target closure and physical validation remained false. A small speed residual did not establish target closure.

The newest individually logged completed probe, T2 case311, reported 8,261,955,475.337608m,1.7646574362937753m/s and151.00885860660514kg reserve, with 4,399 new attempted arcs. It is an observed probe, **not an accepted correction**. Case312 was in progress at the last monitor. Work may have continued after that monitor and before reboot; the exact last completed operation, process exit, stop cause and final accepted state are unavailable. Missing present-day PID, temporary directory or result does not prove that no later progress occurred.

Raw controls, capsules, case provenance and Jacobian/model bytes were not recovered. Therefore the event34 scalar record is the **last logged accepted state**, not a reusable confirmed scientific checkpoint. No post-reboot independent audit or promotion of that center is justified. The old run authority was consumed by its observed execution regardless of the lost temporary claim; no completed later audit is established.

All metrics above are historically **logged, not re-audited**. Event `actual_norms`, `initial_norms` and reductions are scaled: the position component is divided by 10m and the speed component by1e-4m/s. Those numbers must not be read directly as metres or metres per second. This report uses SI observation fields or their explicit conversions and keeps dimensionless prediction fractions separate.

Sources: [immutable inventory](inventory-summary.json), [accepted correction table](accepted-corrections-log-table.json), [accepted pair and baseline changes](accepted-pair-and-backup-observation.json), [last monitor](last-monitor-excerpt.json), [controller excerpts](controller-event-excerpts-v2.json). Each links back to preserved public call/result record provenance. No source evidence file was changed.

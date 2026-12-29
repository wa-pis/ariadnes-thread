# Recovery refresh progress — metadata snapshot 03

Observed **2026-12-29T06:51:06.976973+00:00**; canonical case/completion/event filename inventories were stable during this read. This is a read-only metadata report, not a saved-only replay or independent raw verification.

**12 completed observations: 8 T2 + 4 T3.** Markers record **52,788 new attempted arcs / 0 reused arcs**. Events: 4 accepted, 1 physical rejection, 0 prediction-only contraction, 0 committed refresh.

Refresh probe window after rejected event4: **3/28 completed** (expected cases9–36). No accepted center is advanced by these unconsumed probes. In-flight: T2 case-00000012 (3,653 forward indices at read; completion marker absent).

Latest event-backed accepted state: **event-00000003.json**, case-00000006 / case-00000007 — unchanged from pair6/7.

| Accepted role | Position residual (m) | Speed residual (m/s) | Reserve (kg) |
| --- | ---: | ---: | ---: |
| T2 case-00000006 | 8918743382.35913 | 47.4835077194367 | 159.933713197252 |
| T3 case-00000007 | 8918743383.94558 | 47.483507431944 | 159.933713197252 |

New completed probes, **not accepted**, compared to the same-role observation in pair6/7:

| Probe | Position (m) | Speed (m/s) | Reserve (kg) | Δposition (m) | Δspeed (m/s) | Δreserve (kg) | New / reused arcs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| case-00000009 | 8857296871.32076 | 53.1575705977476 | 159.933713197212 | -61446511.0383682 | +5.6740628783109 | -4.04725142288953e-11 | 4,399 / 0 |
| case-00000010 | 8981908086.14838 | 42.4103490792851 | 159.933713197157 | +63164703.7892494 | -5.07315864015156 | -9.54969436861575e-11 | 4,399 / 0 |
| case-00000011 | 8887804571.34784 | 50.2722727181388 | 159.933713197224 | -30938811.0112896 | +2.78876499870218 | -2.86490831058472e-11 | 4,399 / 0 |

Probe residuals and deltas above are SI observation fields and arithmetic, not an acceptance decision. Their custody has not been independently raw-verified by this report. Whole bounded observation-marker hashes and selected event metadata hashes are preserved in [progress-review-03.json](progress-review-03.json), SHA256 `254e22b01360ee93fd24c26c14d3e169d3a708e0035eba07b5787ca27051a7dd`. Large model/profile payloads were not decoded or copied; no check/audit/science/claims were invoked. Live counts may advance after the stated timestamp.

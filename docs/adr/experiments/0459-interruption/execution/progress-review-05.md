# Recovery refresh progress — metadata snapshot 05

Observed **2026-12-29T07:30:11.988100+00:00**; canonical case/completion/event filename inventories were stable during this read.

**17 completed = 13 T2 + 4 T3**, with **74,783 new attempted arcs / 0 reused arcs**. Refresh probes completed: **8/28**: case-00000009, case-00000010, case-00000011, case-00000012, case-00000013, case-00000014, case-00000015, case-00000016.

Events: 4 accepted, 1 physical rejection, 0 prediction-only contraction, 0 committed refresh. Last accepted remains **event-00000003.json / case-00000006–case-00000007**; pair6/7 marker bytes/SHA256 equal the pins in current-status-04.json.

In flight: T2 case-00000017 (3,090 forward indices; reverse present=False).

| New unconsumed T2 probe | Position residual (m) | Speed residual (m/s) | Reserve (kg) | Δposition vs case6 (m) | Δspeed (m/s) | Δreserve (kg) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| case-00000014 | 8939724552.05958 | 45.3910152325015 | 159.933713197174 | +20981169.7004452 | -2.09249248693517 | -7.79891706770286e-11 |
| case-00000015 | 8908804250.60429 | 48.4186042719936 | 159.933713197184 | -9939131.75484467 | +0.935096552556892 | -6.82121026329696e-11 |
| case-00000016 | 8929051881.8772 | 46.4744377152105 | 159.933713197183 | +10308499.5180721 | -1.00907000422618 | -6.91215973347425e-11 |

These signed SI differences are descriptive arithmetic, not acceptance decisions. These probes were **not independently raw-verified by this report**. Large model/profile payloads were not decoded or copied; no check/audit/science/claims were invoked. Live counters can advance after the timestamp. Origin paths, bytes, full completion-marker hashes, selected event metadata hashes and snapshot lists are retained in [progress-review-05.json](progress-review-05.json), SHA256 `6fe249fb4497840e0cb543490ef46b0297ad55581cead1b18fd8d1fe04d7c373`.

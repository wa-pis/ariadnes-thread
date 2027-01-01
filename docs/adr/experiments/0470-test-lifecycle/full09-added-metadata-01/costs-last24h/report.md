# Measured cost from fixed receipts

Window: 2026-12-31T18:39:24+00:00 through 2027-01-01T18:39:24+00:00. All times below are UTC.

| Full | Start | Workload exit | UTC control interval | Result monotonic seconds | Strict success |
|---|---|---|---:|---:|---|
| 05 | 2026-12-31T21:42:07.061714+00:00 | 2027-01-01T02:00:23.510152+00:00 | 15496.448s | 14462.648s | False |
| 06 | 2027-01-01T02:45:57.595439+00:00 | 2027-01-01T06:25:57.765684+00:00 | 13200.170s | 12350.610s | True |
| 08 | 2027-01-01T09:59:05.186304+00:00 | 2027-01-01T13:24:21.641890+00:00 | 12316.456s | 12327.835s | False |
| 09 | 2027-01-01T14:28:05.278862+00:00 | 2027-01-01T17:51:04.507279+00:00 | 12179.228s | 12190.170s | True |

The four disjoint Make UTC intervals cover 53192.303s (14.776h) of24h. Their result monotonic elapsed values total 51331.263s (14.259h).
Inside the last10h, Full08+09 account for 24495.684s (6.804h; 68.04%).
Seven nested pytest sessions report 51198.98s; these are already inside qualification and must not be added again.

The inspected first/scoped/Pareto scientific workers ended before this24h window. Their measured overlap is zero; that is not a host-wide process census.

Two saved OS sleep intervals total 1905.369958s and already lie inside full workload UTC time.

Full05 failed its portable suite; Full08 passed both suites but failed strict checkout freeze. Full09 genuinely passed and remains valid. Two base-retainer attempts failed namespace guards and are preserved; their measured durations are104.636831s and8.213142s. No scientific integration was repeated for those cold failures.

Independent-review and documentation totals are unknown. Mixed-purpose hash/copy/retention samples are listed individually in report.json; they have no absolute execution intervals in their recorder receipts and are not added into the wall union. Unallocated time is not labeled waiting or idle.

No new tests, scientific/native calls, source changes, retainer retry or cleanup was executed for this cost report.

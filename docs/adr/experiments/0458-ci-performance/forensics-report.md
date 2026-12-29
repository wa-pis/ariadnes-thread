Remote CI forensics, completed 2026-12-27T19:13:32.123354+00:00

The evidence confirms repeated subprocess timeouts and a separate 300-minute CI step timeout. The saved artifacts do not contain a numerical assertion failure behind the observed failing nodes. They do not measure where subprocess time was spent, so they cannot alone prove the proposed hashing/import/I/O mechanism.

| Run | Portable call passes | Call failures | Setup errors | Skips | Interrupted / never started | Final report |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| [#730](https://github.com/wa-pis/ariadnes-thread/actions/runs/51885310448) | 12,282 | 0 | 0 | 54 | 0 / 0 | complete, success |
| [#732](https://github.com/wa-pis/ariadnes-thread/actions/runs/51907366679) | 12,269 | 19 | 0 | 54 | 0 / 0 | complete, failure |
| [#734](https://github.com/wa-pis/ariadnes-thread/actions/runs/51917973634) | 12,288 | 0 | 0 | 54 | 0 / 0 | complete, success |
| [#735](https://github.com/wa-pis/ariadnes-thread/actions/runs/51942750368) | 8,644 | 26 | 13 | 25 | 1 / 3,673 | unfinished, failure |

These inventories come from each portable artifact's `pytest/events.jsonl`; completed runs also have consistent JUnit/results. Each live lane succeeded with 484 call passes and 48 skips from 532 selected nodes. All 209 portable E46 nodes selected and executed in #735 passed. #735 selected 12,382 portable nodes and started 8,709; 8,708 reached teardown. Counts do not treat the interrupted node as passed or failed.

All 19 #732 JUnit failures are `subprocess.TimeoutExpired` invoking `space_nav.research_precision_campaign`. #735 has 39 observed live failure blocks: all 26 call failures and all 13 setup errors show that same module and exception. The 25 precision-campaign calls hit approximately 30 seconds; the cutoff independent-audit call hit approximately 60 seconds. The 13 setup errors share byte-identical tracebacks after their per-node headers: `artificial_parent → step_request → artificial_request → _launch`, using `common-entry-history3/step/baseline/request.json` and the same 59.9339080209993-second timeout. They are one shared fixture failure propagated to 13 tests, not 13 independent scientific failures.

The saved #735 job log explicitly records at **2026-12-26T21:09:06.2468174Z**: “The action 'Run complete required lane' has timed out after 300 minutes.” GitHub step metadata is 16:08:53–21:09:06 UTC. The artifact ends at 70% during `test_step_cold_preserves_failure_tail[repeat-mismatch-2]`. `result.json`, `pytest.result.json`, `pytest/summary.json`, `snapshot.after.json`, and `junit.xml` are absent. The GitHub workflow/job conclusion is failure; this timeout is distinct from a workflow marked cancelled.

| Identical matched node group | #730 median call s | #732 | #734 | #735 |
| --- | ---: | ---: | ---: | ---: |
| The same 25 precision-campaign calls failing in #735 | 14.9101 | 30.0385 | 17.0791 | 30.0699 |
| Ten completed slow step-refinement campaign calls | 29.4669 | 80.5624 | 33.6581 | 98.6991 |

The exact selection and full node-level values are in `matched-target-timings.json` and the two corresponding matched CSVs. The ten step-refinement nodes are all fully reported campaign nodes with #730 call time greater than 10 seconds, matched across all four runs. Failed 30-second calls are censored observations, not successful completion times.

GitHub Git tree metadata independently verifies that #732 and #734 have identical complete `src/`, `tests/`, `scripts/`, and `.github/` trees; artifact file-hash snapshots agree. Their docs trees and some root documentation/attributes differ. The exact src tree is `4bd071b9d1f165247a245bc936e75236d8cd88de`, and tests tree is `fc97a0350634af43f2d30141c79f54430dd28629`. Completed artifact snapshots are unchanged before/after. #735 lacks its after snapshot, so no equivalent after claim is made for that interrupted portable lane.

Between #734 and #735, remote recursive Git tree metadata reports **891,978,578 added archive-part bytes** (891.979 MB decimal), **47,684,504 added manifest bytes**, and **944,950,595 added file bytes** total. Tracked blob totals grow from 6,999,842,127 to 7,944,802,287 bytes. These are repository blob sizes, not measured CI I/O or physical disk usage. No archive pack was downloaded or rehashed locally.

The same `environment.yml` and `pyproject.toml` hashes occur in all four artifacts, but actual solved packages are not identical: #732 portable has 389 explicit Conda packages against 399 in the other lanes, with 82 package URLs only in #732 and 92 only in the #730 baseline. Examples include Arrow 23 vs20 and Qt6 vs5. Core Python, NumPy, SciPy, pytest, tudatpy, tudat-resources and SPICE package builds are identical. #735 vs #734 differs only in turbohtml 1.18.1 vs1.17.5. Actual Python is 3.12.14 everywhere. The four portable jobs report identical runner image version 20261129.29.1 and runner version2.338.2. #732 portable uses an AWS kernel, while #734/#735 portable use the same Azure kernel; #730 portable is also Azure. This does not isolate a causal hardware or package difference. Hardware load and per-function CPU/I/O profiles are absent from these reports.

At the API inventory query, #735 is the latest run. Existing repair branch heads are `ci/restore-validation` → `82cef7e8fc122d08f5a0daf32c7bfdfc15dda7ff`, `ci/restore-validation-dev-684f8f5` → `a9745aca8930137c2560d862bf6be44592397681`, and `fix/ci-production-followups-65f4` → `f61b012acbe743af1c2b2918b9f33b37397da67b`; their head commits predate the measured runs. No `fix/ci-performance` branch exists in that inventory. All four measured runs share scripts tree `f3603ba1b88c53d69d642c6792b2c16284ee7500`.

Evidence is retained in this directory: original run/jobs/artifact-list API responses, root and recursive tree metadata, selected validation ZIPs and member indexes, existing job logs with query metadata, exact per-node timing CSVs, failure blocks, pin diffs, and derived analyses. `forensics-summary.json` is a compact summary of those existing results, not a substitute for raw stdout. All remote actions were reads. Local writes were confined to this fresh forensic directory; no E46/source/Git/environment/claim changes, tests, Conda installation, CI trigger/cancel, branch writes, push, or scientific archive-pack download/extraction occurred.

# Current State

Updated: 2027-01-02 (Europe/Samara). Keep under 60 lines.

## Current: measured all-seven response; rejected T2; autonomous continuation

[ADR0471](docs/adr/0471-retain-full-e47-response-and-physical-refusal.md) records the completed all-seven episode on frozen `66e605defd8887e36d1c6c7fdfee049734ef621a`, unchanged source 184 `a2dbd04c…`. All 28 signed probes completed: 74,794 new arcs/48,378 within-episode reused dependencies. The observed response is admitted, surrogate rank 6/condition 332.61178197943036, `physical_rank=null`; both independent signed 6×7 matrices match committed M exactly.

One full correction T2 then completed 4,399 new arcs. Fine prediction was 8470044068.233631 m /2.1712138621056012 m/s; actual was 8553122922.09143 m /15.99655582254505 m/s, reserve 155.77731671209085 kg. Position gained about 294001321.314 m; speed lost 1.238922076101435 m/s. It was physically rejected: no T3, accepted pair or next model. Fine/coarse agreement and affine certificates do not establish nonlinear physical accuracy.

The terminal transition recommends 0.7250250874058349, but drive/cold stops before applying it. Accepted state retains the [ADR0466 pair](docs/adr/0466-retain-pareto-pair-and-select-full-response-validation.md), center, observed admitted all-seven M and radius 1.5. Its T2 baseline remains 8847124243.405794 m /14.757633746443615 m/s, reserve 159.93371319719733 kg. Global accepted corrections remain two.

Episode accounting is 79,193 new arcs; cumulative E47 is 101,199 new arcs, two accepted corrections, one physically rejected T2, one scoped refresh and one full refresh. Scientific run process returned after 11741.821301040996 s elapsed /11377.626992 s CPU, peak RSS 4,127,162,368 B, retained 13,714,013,358 B. Separate preclaim 452.26318508398253 s /403.72043 s CPU is not added into an unverified total.

Finite owner completed naturally; worker 62033/owner 61985 are gone. The maintained process audit returned raw0/`success=true`/`cleanup_absent=true` in process scope only. The genuine [original-context cold receipt](docs/adr/experiments/0471/parent-cold/receipt.json) `2a43bb53ca5644bd56ce898f7fb3530161ab6e27941c510360b9aad760198299` passed raw0 with empty stderr and identical before/after snapshots (outer3519.948488916969 s wall/3047.220449 s CPU). The independent [counter report](docs/adr/experiments/0471/parent-cold/counter-report.json) and [countersign](docs/adr/experiments/0471/parent-cold/countersign.json) `27a5b8404831ce42f1f2698ea86775245ea8bd0dbe5f04700192f228109622bc` passed 6,183,535 recorded-byte/state checks (outer303.68922341702273 s wall/167.698015 s CPU). Inner/outer timings retain separate scopes and are not added; neither proof supplies physical validation or resumption/native-dispatch authority.

[ADR0470](docs/adr/0470-bound-artificial-test-consumer-lifetimes.md) retains Full09: 12,904 portable passes/53 historical skips and 532 live passes, frozen/native-audit success; Full08's index-only failure and prior metadata incidents remain preserved. [CI761](https://github.com/wa-pis/ariadnes-thread/actions/runs/53197126839) passed all seven real required exact-head jobs; [root verdict](docs/adr/experiments/0471/admission/ci761-root-verdict.json) has its own scope. No runtime suites were repeated for this result documentation.

The 985 s MaintenanceSleep incident despite `-i` is preserved. The external one-shot `caffeinate -s -w61985`/`KeepAlive=false` power repair auto-exited 0 and bootout returned 0; scientific source/HEAD remained unchanged.

After Y, the [actual Full04/06 cleanup](docs/adr/experiments/0471/cleanup/full04-full06-closeout.json) removed 423,192 files /8,521,733,374 logical bytes and retained 20 inputs. Its short observed `df` delta was −409,600,000 B. Eleven stages total 141,839,451,766 logical bytes; summed short `df` deltas are 86,889,754,624 B, neither exclusive reclamation nor a continuous free-space change. Archives, the 50 MB recovery sidecar and journal remain external.

Next: continue the autonomous campaign through the refusal-bound smaller-radius action contract in active external ADR0472 preparation. Root has started authorized external ADR0472 code preparation for the explicit refusal-bound physical-trial contract; the draft is unverified and new actual-source qualification follows integration. Existing preparation helpers bind an older parent; this is a concrete implementation gap, not new all-seven permission or a permanent scientific blocker. Qualify the actual successor and preserve consumed rights before dispatch. The Git commit containing the result record identifies publication; report its actual resulting SHA externally.

The standing campaign grant remains active without another confirmation or arbitrary quota. One active OpenSpec change is [refine-physical-trajectory](openspec/changes/refine-physical-trajectory/tasks.md). E47.7/f/g/h, target closure, physical validation, actual unreset arrival and M3/task3.9 remain open. Schedules remain PAUSED.

Keep d0004-t0001, mission dates, 2000/500 kg, seven controls, engines/forces/kernels/TudatPy/SPICE, exact gap 1e-7, original full T2/conditional T3, seam/profile 10 m /1e-4 m/s /1e-6 kg and actual unreset orbit 1000 m /.01 m/s. Sampled rank, affine forecasts, profile agreement and empirical envelopes are not physical error bounds.

[ADR0459](docs/adr/0459-retain-coalition-terminated-recovery.md) preserves incomplete E46 recovery, original raw custody, verified 46-part local archive and all consumed claims. Historical Q0465/6f, Q0466/Q0467 and Q0470 keep their original authority; publication or a new result never restores consumed rights.

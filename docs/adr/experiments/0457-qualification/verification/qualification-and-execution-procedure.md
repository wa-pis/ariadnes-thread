# ADR0457 qualification replay and distinct E46.5 execution

Prepared only: no qualification replay, preflight, optimizer, native call, test or claim was executed. Checkout remains frozen. All commands below are prospective for the parent after full Make completion and retained qualification assembly.

## One fresh guarded qualification replay

Script: `/private/tmp/e46-relative-qualification-replay-01.py`, adapted from the successfully used `/private/tmp/e46-recovery-qualification-replay-01.py`. It expects canonical `docs/adr/experiments/0457-qualification.json` and adjacent `0457-qualification/` evidence. It must not be pointed at either consumed ADR0456 qualification.

The script uses actual maintained `NativeBoundary.saved`, `entry.inventory` and `entry.receipt`, calls no dispatch/preflight/campaign-audit route, and checks exact current inventory before and after the one receipt replay. It refuses NumPy, SciPy, TudatPy and SPICE imports; no optimizer can load. Every Ariadna claim name and hash is captured before/after; none is written. Own wall/CPU/peak RSS, result/error, Q/review/bridge/script hashes and both real native qualification verdicts are recorded. Retained raw packages are audited, not recollected.

Before replay it verifies that Q binds the suite summary, both lanes completed/froze the checkout, portable/live counts partition consistently, and exactly one fixed plus one dynamic native fixture came from the same new live pytest generation, not a prior directory. `/var` and `/private/var` root aliases are normalized using the existing global pytest root; no original fixture needs recollection. The retainer remains responsible for the original physical directory/symlink/source/snapshot checks and producing the lossless package descriptors.

After the retainer succeeds, run this script exactly once with a fresh result path:

```sh
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB /private/tmp/e46-relative-qualification-replay-01.py /private/tmp/e46-relative-guarded-qualification-replay-01.json
```

Save stdout/stderr separately under matching unique names. Use authorized outer `/usr/bin/time -lp` if desired; the ordinary restricted wrapper previously failed its `sysctl kern.clockrate` query after a successful Python replay. Own resource metrics remain authoritative and wrapper/child outcomes must remain separate. Do not run this script now or duplicate it to obtain prettier timing. On failure retain output/logs; do not overwrite or automatically repeat.

## Supported actual sequence after qualified publication

First retain the new full suite evidence and source review, complete the one guarded Q replay, document the exact outcome, then commit/push the qualified source/Q/evidence and verify the actual remote dev hash. The current entry requires clean dev, HEAD equal to origin/dev, Q bytes committed at that HEAD, and exact current input/source/runtime/compatibility matches. An actual remote query is still required by project rules; cached origin/dev alone is insufficient.

Use a new campaign parent, for example `/private/tmp/ariadna-e46-balanced-retained-20261226`, distinct from both previous ADR0456 roots. Create only the parent, never `run`. Set `ARIADNA_E465_Q_PIN` to the explicitly recorded SHA-256 of the completed new Q; no pin is supplied or inferred as authority by this preparation. Verify the run/audit claim paths for this new pin are absent before dispatch; do not remove or overwrite prior claims.

The exact maintained CLI remains:

```sh
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB -m space_nav.research_e41.continuation_entry preflight /private/tmp/ariadna-e46-balanced-retained-20261226/preflight.json /Users/agrudin/dev/my/ariadna /Users/agrudin/dev/my/ariadna/docs/adr/experiments/0457-qualification.json "$ARIADNA_E465_Q_PIN"

/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB -m space_nav.research_e41.continuation_entry run /private/tmp/ariadna-e46-balanced-retained-20261226/run /Users/agrudin/dev/my/ariadna /Users/agrudin/dev/my/ariadna/docs/adr/experiments/0457-qualification.json "$ARIADNA_E465_Q_PIN"

/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB /private/tmp/e46-retained-cold-audit-guard.py /private/tmp/ariadna-e46-balanced-retained-20261226/run /Users/agrudin/dev/my/ariadna /private/tmp/ariadna-e46-balanced-retained-20261226/cold-audit-imports.json
```

Run preflight once and inspect its successful zero-arc result and real process exit before invoking run. Preflight deliberately loads actual kernels/resources but propagates no mission arc and consumes no run/audit claim. Run creates its absent output directory and exclusive new-Q run claim. It initializes from the unchanged published accepted center and inherited audited E45 H baseline; no sensitivity probe is promoted, and no consumed campaign is resumed.

The same `continuation_entry` driver now selects `_balanced_solve`; no new CLI selector or `--balance-blocks` flag exists. Current producer/cold replay require `objective_kind="relative-block-v1"` while physical forecasts and acceptance use unchanged operands. External episode **E46.5** intentionally retains the maintained internal request stage **E46.3**. Do not rewrite that stage or the historical driver schema to make labels agree.

After run ends, preserve its actual process/status, complete and partial observations, events, raw returns, first error and resources before the one independent guarded audit. The guard above uses the actual maintained audit route and creates the new-Q audit claim; audit reads Q/pin from the original run request. It writes `run-audit.json` beside `run`. No qualification/pin arguments are passed to audit. A process-error/interrupted run can yield an intended refusal; preserve it rather than retrying. Returned cancelled campaigns may have a valid partial audit; neither implies closure.

Use one BLAS thread for run as in the qualified numerical environment; record real outer exits/wall/CPU/RSS and own resources separately, retaining stderr. `authorize` internally replays both native qualification audits in preflight and run, and the final campaign audit also admits its archived Q. These are intrinsic authority checks, not new package collections or duplicated scientific propagation; do not bypass them.

No old `initial.json`, event, proposal, result, observation, `cancel.request` or claim is copied into the new run. Keep both original refused and cancelled episodes immutable. The existing event-driven refresh, exact forward reuse, full T2/conditional T3, actual coupled cutoff/mass and unreset confirmation remain in effect. Seam/profile gates remain 10 m / 1e-4 m/s / 1e-6 kg; final unreset orbit 1000 m / 0.01 m/s. Numerical closure remains separate from physical validation and M3/task 3.9.

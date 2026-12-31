# Portable variance and remaining full-checkout hashes

2026-12-29; continuation of CI ADR0458. Baseline: qualified
`141a29fa6fbfc26d5bf1a7dbd809d7ea3e0e68e2`, scientific source9e74 unchanged.
The two exact-head normal runs52477183163/52477303733 both passed portable,
live, Ruff and strict OpenSpec. Their independent terminal capsule stays outside
Git under `ci-performance-20261228/reproducible-environment-01/terminal-publication`.
This new instrumentation revision has not inherited that execution qualification.

Question: does portable's149.673/233.799-minute spread arise mainly in remaining
continuous CLI checkout hashing, or in broadly distributed compute/storage work?
Completion requires observed Linux hash wall/CPU/logical-byte attribution,
ordinary versus instrumented separation, runner/capacity evidence and full
portable/live plus Ruff/strict validation of the maintained passive observers.

Authenticated original events show74/75 modules taking at least5s are slower;
501 call phases at least1s have median repeat/first ratio1.5451. Continuous CLI
increases122.799s, only2.433% of the5047.553s total spread. All19 `_frozen` calls
lie within that module's399.233/441.306s call totals. Those totals bound their
inclusive cost, not their actual share or the sign of individual hash deltas.
Git metadata predicts19 ×9,010,357,784 =171,196,797,896 logical bytes if every
tracked-only pass completes. Untracked inventory and actual observed bytes must
still be checked. No historical CPU/RSS/model/pressure measurements exist to
identify the cause of the earlier runner difference.

The new diagnostic observes unchanged141a29 on two independent Linux runners.
Each runs the original13 continuous tests twice without profiling, then once
with child-only observation of real `_frozen`/`_pin` frames. The producer,
supervisor/worker routing, source maps, all19 freezes and every original assertion
remain intact. C-level read/hash spans are subsets of inclusive freeze time and
must not be added to it. Separate fixed-work Python/hash-memory/generated-file
controls record throughput before/after; generated files may be cached, and no
OS cache is cleared. Observer overhead is measured separately, never subtracted
as though its wall cost were an exact ordinary-run allocation.

Normal CI additionally records per-phase SELF/reaped-CHILDREN CPU and OS counters,
guest CPU/cgroup capacity, pressure, thread settings and cumulative RSS maxima.
Missing counters remain explicitly unavailable; lifetime maxima are not phase
peaks. OS/VM counters may include other runner work. No scheduling, thread count,
CPU affinity, cache, timeout or acceptance criterion is changed.

One-process compact routing is rejected for this diagnostic: the actual worker
uses `sys.executable -I -B -m`, which would reload the installed full checkout.
No `__file__`, hash scope or source-identity gate is spoofed. A separate genuine
Conda prefix would require additional identity qualification and is deferred
until measured benefit justifies it. The19 checks remain enabled.

Observer self-check correction: the inherited diagnostic driver installed a
SIGTERM-to-KeyboardInterrupt handler even in its instrumented child. A tiny
stdlib subprocess demonstrates original exit-15 versus observed-2; this would
invalidate the real continuous worker termination assertion. The handler now
applies only to driver operations. The child keeps Python's original signal
semantics and its real supervisor's forwarding handlers. Separate SIGTERM/SIGINT
regression checks pass without scientific imports. Initial2dd0c11 runs remain
retained as earlier tooling observations; corrected measurements and full
qualification remain separately required.

Initial normal runs also expose a new diagnostic test's process-global
`Path.open` monkeypatch leaking into the active outer CI reporter before fixture
teardown. Scope optional-counter and unavailable-resource substitutions to
their observations, then restore the real APIs before the CALL report. Verify
the small infrastructure suite with the actual reporting plugin enabled;
preserve both failed initial runs as incomplete observations, not full controls.

All observations live outside the measured source. Heavy execution is confined
to independent GitHub runners. The protected recovery checkout, metadata,
environment, processes, claims, results and resources are excluded; no push or
merge into dev. Raw failures/partial observations are retained. Normal timeout
values stay exactly those of141a29/ac81ce5. Results cannot certify a fixed future
portable duration or physical recovery outcome.

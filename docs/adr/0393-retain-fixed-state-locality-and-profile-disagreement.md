# 0393 — Retain fixed-state locality and profile disagreement

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted as empirical research evidence, not target success
Implementation / verification: complete172/516 measurement and independent saved-only audits PASS; profile agreement false
Scope / milestone: M3; fixed Moon-to-Mars free-arrival-phase problem
Measured revision: `ee942bf0eb6d2525ff4a634c58431b239a934245`, clean frozen dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes / Superseded by: none; completes [ADR0392](0392-measure-jacobian-locality-at-stagnated-return.md) under [ADR0388](0388-renew-calculation-without-a-global-compute-cap.md)

## Context and fixed conditions

One actual fixed-state measurement used ADR0391 genuine returned111/repeat125,
the exact delivered phase2.294748499975626rad (`0x1.25ba519ff85e1p+1`), original
physical inputs, forces, kernels, vehicle, epochs, h/u16, physical bounds and solver
inset. It performed172 evaluations/516 arcs: nominal then tighter, each with first
center, six signed axes at seven quarter levels1 through1/4096, and last center.
There was no phase initializer, optimizer, command adoption or trajectory change.

The native/audit children, enclosing parent and external owner succeeded. All
2188 tracked file hashes and Git status remained unchanged. Owner elapsed time
was1700.180605584s; native1697.486943709s and collection1694.740731625s.
Independent saved-only audit and43 separate process/source/plan/arithmetic checks
pass. Original resources and all complete rows are verified. The exact saved
source125 and both first/last profile centers replay bit for bit.

## Observations

| Same commands and phase | Position miss (m) | Velocity miss (m/s) |
| --- | ---: | ---: |
| Nominal center0/85 | 16339941.134813989 | 40.29486890388888 |
| Tighter center86/171 | 16339857.105185369 | 40.298265925426485 |

All86 paired nominal/tighter evaluations fail the existing four-boundary
10m/0.0001m/s/1e-6kg agreement requirement. At the center, the coast-end difference
is201.544006084m/0.003842017018m/s and the arrival difference is
211.676921779m/0.008577999288m/s. Across all paired boundaries the maxima are
297.231411538m,0.012134100566m/s and1.7337242753e-10kg. These are differences
between two numerical profiles, not measured physical errors or rigorous bounds.
Exact deterministic replay does not remove this discrepancy.

The full-span forward/backward velocity asymmetry at this returned center is
47.5294%,39.7195%,44.2088% for nominal axes0,2,5. Quartering reduces it initially;
at1/64 these values are0.8837%,0.7347%,0.8379%. The smallest span is not uniformly
better. At1/1024 the cross-profile central velocity differences on axes0/1 are
1.9465%/3.1933%, while at1/64 they are0.01040%/0.11706%.
Axes2/5 remain more consistent at smaller spans; axes3/4 are already locally much
less asymmetric at the original span. All84 columns,42 contrasts and344 boundary
comparisons, with exact actual offsets and separate undefined-zero reasons, are
retained. This is empirical locality evidence, not a derivative-error certificate.

Saved row timings exclude preparation/between-row work/serialization: nominal86
rows sum203.850665s, median2.356961s, max2.868663s; tighter86 sum1478.261781s,
median16.625600s, max68.743575s. No resource envelope was exhausted. A Tudat
mass-rate API deprecation warning remains in stderr and did not fail the process.

## Decision and next step

Do not repeat the stagnated search unchanged, blindly use the smallest span, or
claim that profile agreement passed. Increasing outer runtime alone does not
repair a coarse local derivative or establish numerical accuracy. The unchanged
physical target remains open; this measurement supplies no new fitted command.

Use these data to specify one coherent, separately qualified numerical precision
policy in the maintained entry/producer/checker. It must explicitly distinguish
original physical bounds from any span-derived numerical inset, preserve original
canonical inputs/h, and address profile disagreement before any closure claim.
Reduced derivative spans, derived numerical padding and numerical stopping rules
are candidates for that policy, not adopted by this result. Inner-solver adequacy,
causality, physical reachability and a successful remedy remain unproved.
No physical mission parameter, scientific tolerance or gate is relaxed. Continued
work within these conditions is authorized by ADR0388 without a global compute cap;
automation remains PAUSED. M3/task3.9 and original F0 remain open.

## Evidence and verification

[Outcome](experiments/0393-locality-outcome.json) and
[closed evidence](experiments/0393-fixed-state-locality-evidence.zip) retain the
request/canonical bundle, plan, all raw rows/checkpoints, child/parent/owner
receipts, frozen source ledgers, stderr/stdout, independent exact/high-precision
review/CSVs and measured source bytes. Archive: 6404597 bytes/738
members, SHA256 `e5f13f772f61c3a426bcc086b7dec3cd421580d112ba14b06301eba5f96b8d66`.

The first supplemental bundle-copy command used the wrong helper module and
raised AttributeError after saved-only admission. Its error note is preserved;
using the maintained serializer then reconstructed the exact canonical bundle
hash without native work, modified inputs or reset scientific clocks. This was
not a native campaign failure.

Runtime is unchanged from ADR0392's285 selected cases,9603 portable/42 existing
archive skips/413 live, Ruff/strict and frozen full qualification. No repeated
full suite for this evidence-only stage. Archive inventory/CRC/hashes, facts,
local links, protected original sources/history, diff and strict validation are
checked separately. Complete evidence/process success does not establish target
closure, independent physical accuracy, safety or a probability of success.

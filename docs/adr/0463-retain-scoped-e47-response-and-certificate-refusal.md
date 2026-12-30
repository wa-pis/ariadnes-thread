# 0463 — Retain the scoped E47 response and numerical certificate refusal

Date: 2026-12-30 (Europe/Samara)
Status: accepted result checkpoint; genuine original-generation cold check and independent custody review passed
Scope / milestone: E47 / M3 task 3.9; unchanged mission and physical gates
Measured source: published and actual-remote-verified `0c0adc26fe38b72b5de6f029a0ab75a600b87711`
Qualification: [ADR0462 Q](experiments/0462-qualification.json), SHA256 `26aeb75f091ff7a532ff3d423952ea6e45fb7cb151c5c4a965c93d23a363cc7b`
Related: [accepted pair](0461-first-correction-result.md), [scoped method](0462-measure-scoped-e47-response.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes: prospective execution status only; historical receipts, evidence and claims remain immutable
Implementation / verification: this result-only checkpoint changes no runtime source and repeats no runtime suites

## Context and actual result

Published-source/Q verification and a passing zero-arc [native preflight](experiments/0463-scoped-response/publication-and-preflight/native-preflight.json)
preceded `scoped-01`. It completed 12 signed T2 probes: 4,410 new arcs and
48,378 reused native dependencies. The historical accepted baseline plus these
12 rows forms the 13-point refresh. The [committed refresh](experiments/0463-scoped-response/run/events/event-00000000.json)
records an admitted `coordinate-observed` response on axes 3/4/6 at normalized
widths 0.25/0.125, local cap 0.125 and unchanged global radius 1.5. Complementary
controls 0/1/2/5 stayed exact; their derivatives remain undefined outside this
scope. The measured-width cap is empirical; no full-seven-control or physical
rank follows. Actual new-arc cost matches the conditional 4,410 estimate; the
conditional full-refresh estimate of 74,794 arcs was not executed or measured.

The [next numerical attempt](experiments/0463-scoped-response/run/events/event-00000001.json)
stopped with `numerical-error` / `uncertified-constrained-solution`. The represented
point was feasible, but its exact-rational gap 1.816236565887532e-7 exceeded the
unchanged 1e-7 tolerance. No correction candidate T2 or conditional T3 was
dispatched; no correction was accepted or physically rejected, and no
coverage-expansion condition was met. The [result](experiments/0463-scoped-response/run/result.json)
retains the first accepted center: position 8,847,136,868.446993 m, speed
15.090393837281411 m/s and reserve 159.93371319719733 kg. Across the first and
scoped E47 episodes: 13,208 new arcs, one accepted correction and zero physically
rejected correction T2s. Diagnostic probes are not accepted steps.

## Verification and interpretation

The [saved-data review](experiments/0463-scoped-response/reviews/actual-scoped-response-independent-review-01/report-v2.md)
and [85-check countersign](experiments/0463-scoped-response/reviews/actual-scoped-response-independent-review-01/countersign.json)
reconstructed represented controls/domain, endpoint columns, fine/coarse noise,
restricted constraints and the exact certificate. The fixed left endpoint
matched the baseline; genuine right-position columns were retained. These
arithmetic checks alone are not a raw-native audit or physical-success claim.
The failed gap is dominated by fine-position complementarity, not primal
violation. This numerical failure is neither a certified restricted-subspace
refusal nor seven-control infeasibility, a radius-shrink trigger or authority
to buy broader coverage.

The genuine [original-generation cold receipt](experiments/0463-scoped-response/parent-check-01/receipt.json),
SHA256 `047cb876637c5d084c2b9962361213467de39dced81d4a91363cb634f58189ad`,
was produced before source extension by the maintained producer on the original
logical repository and exact 183-source digest
`9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c`,
runtime, Q and ordered event/process custody. Actual outer wait4 returned raw 0 /
exit 0 with empty stderr; inner main check returned `artifact_valid=true`.
Before/after bytes are identical, SHA256
`e75d9abe91880cbbf4f5722c406fbd27e1940c6057b8086b715f994a0d10da25`.
The checked prefix has two committed events and `resume_authorized=false`;
its admitted coordinate model and accepted center/pair/radius are preserved.
The prefix-view `complete=false` is not a claim that the separately sealed
native process was interrupted.

An [independent static custody countersign](experiments/0463-scoped-response/reviews/scoped01-cold-independent-review-01/report.json),
SHA256 `5d0196d8c540925c0b32fa8fd76b11ac1c22e5a70e76995b71673dc80bdb82d5`,
passed 26,568 comparisons, including every 26,462 raw files / 831,172,291 bytes,
actual producer/driver/Python argv and original logical paths. It reran no
project auditor, solver, test or science. Prior producer/model implementation
authorship is disclosed. The saved cold driver guards TudatPy and SPICE only;
NumPy/SciPy absence was not measured and is not asserted.

## Decision, alternatives and next action

Retain this completed measurement and honest numerical refusal as a separate
result checkpoint. Repeating consumed `scoped-01`, silently widening scope,
shrinking the radius for a numerical error, accepting solver success without
the certificate, or loosening physical/gap gates are rejected alternatives.

Saved external replay isolates the open-block solver cushion: multiplier
1815.2316809251295 times its approximately 1e-10 cap slack accounts for almost
the entire failed gap. A prospective one-line `SOLVER_INTERIOR` change from
1e-10 to 1e-12 reports a genuine saved-input gap approximately 1.8173e-9; it
remains unqualified and unexecuted for science. Closed-block cushion 1e-8,
certificate tolerance 1e-7, measured scope/cap, objective and physical gates
remain unchanged. A larger-multiplier stress case still honestly refuses;
this change is not a universal convergence guarantee or physical progress.

The [latest explicit authorization](experiments/0463-scoped-response/authorization/user-request.txt),
SHA256 `55c44ca29d489b255cac35d05cee183d27ddfffa539d3bf9b958ce6bc22383b6`,
also requires CI755 diagnosis and autonomous continuation without another
confirmation or arbitrary research quota. The independent diagonal-fixture
oracle finds that the old 2e-12 norm-point tolerance is not implied by its
objective certificate. The proposed test checks exact analytic objective gap,
primal feasibility, independent weak-duality and affine-norm rounding instead;
it does not merely enlarge a tolerance. The original scale-4096 CI deviation
has not been reproduced by the saved Linux toy rerun; platform/root-cause
attribution remains open pending the full factual RCA.

Next combine the evidenced numerical repair and mathematically justified CI
oracle in one reviewed implementation stage: meaningful regressions and
independent arithmetic, complete frozen portable/live/source/native qualification,
new Q, publication and actual remote verification, then fresh zero-arc preflight
and a distinct correctly admitted E47 episode. Preserve the measured response
and accepted center; do not repeat its 12 probes without a measured reason.
The implementation/Q stage is separate from this result publication. Continue
the campaign after qualification; no further user approval is required.

## Resources and custody

| Recorded scope | Monotonic elapsed s | CPU s | Maximum RSS bytes |
| --- | ---: | ---: | ---: |
| Preclaim initial admission | 255.590636334 | 242.689929 | Not separately measured |
| Recorded native-run phase | 1122.409299333 | 1117.98843 | Not isolated to this phase |
| Observer wait4: worker lifetime | Not stated here | 1556.481162 | 1900380160 |
| Cold producer outer wait4 | 1295.43418225 | 1269.601233 | 1774796800 |
| Cold child: recorded internal process | 1289.761320667 | 1263.998918 | Not separately measured |
| Independent static custody review | 2.877759583 | Not separately measured | Not separately measured |

These scopes are not a measured partition or interchangeable episode totals.
The native worker returned 0; that process return does not make the numerical
certificate pass. Ephemeris query count is unavailable. The retained
[cold clock observation](experiments/0463-scoped-response/cold-clock-observation-01.json)
records a 1,593.900493792 s UTC-minus-monotonic interval difference with cause
undetermined; no uninterrupted-awake duration or manual-sleep cause is inferred.
[Targeted post-exit observations](experiments/0463-scoped-response/cold-sleep-inhibitor-01/cleanup-observation-01.json)
found the three known cold/power PIDs and the corresponding temporary power
assertion absent. Unrelated Apple assertions remained; no global-assertion or
application-independent cold-verifier ownership claim follows.

The [lossless archive report](experiments/0463-scoped-response/archive-report-01.json)
passed complete member/part/stream verification: 26,462 native-run files,
831,172,291 source bytes; three parts totaling 143,711,701 compressed bytes.
Joined archive SHA256 is `9675e968aa188af66b77b5ae00f9847a0d3dd4ff9cf8b5440f48a7ae5e0505c1`;
[custody](experiments/0463-scoped-response/archive-01/custody.json) SHA256 is
`53bb79703a3299a63ff69312fe10accfaff285f29446f46b7b3451c227b8d6f1`.
The [retained member manifest](experiments/0463-scoped-response/retained-members.json)
selects original metadata, probes, owner/raw logs, publication/preflight, full old
183-source snapshot, cold process/output, both independent reviews and latest
authorization. Original absolute identities are preserved. The full Q tree and
unrelated live monitoring/caches are not duplicated. No separate-host backup is
established by this local archive.

The [publication checks](experiments/0463-verification/result.json) retain exact
member/source verification, current local links, strict OpenSpec and the actual
pre-publication remote observation. Runtime suites were not repeated for this
result-only stage; the original 183-source qualification remains unchanged.

The scoped measurement and its original-generation checkpoint are complete.
Campaign/M3/task 3.9, successor correction, actual unreset arrival, closure,
physical validation and mission safety remain open. Revisit scope only on a
certified/measured scientific reason under the unchanged physical contract.
